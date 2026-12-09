#!/usr/bin/env python3
"""Fairbanks Weather page (akadventure.net/fairbanks-weather/): pull public data, write data.json + index.html.
Sources: NWS api.weather.gov (observations, forecasts, alerts, CLI climate report), AviationWeather.gov METARs,
RCC ACIS (daily history), Alaska DEC public AQ feature service (PM2.5, tower temps), NOAA SWPC (Kp, OVATION aurora)."""
import json, os, re, sys, time, math, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sun_calc

AK = ZoneInfo("America/Anchorage")
UA = "AKAdventureWeather/1.1 (+https://akadventure.net/fairbanks-weather/)"
BASE = os.environ.get("FBXW_BASE", os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(BASE, "state")
OUT = os.environ.get("FBXW_OUT", os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out")))
PAGE_URL = "https://akadventure.net/fairbanks-weather/"
LAT, LON = 64.80309, -147.87606          # Fairbanks International Airport (NWS climate site)
GRID = "AFG/493,119"
ZONE = "AKZ844"                            # Fairbanks Metro Area
S = requests.Session(); S.headers["User-Agent"] = UA
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.astimezone(AK).date()
LOG = []
def log(*a): LOG.append(" ".join(str(x) for x in a))

def get(url, **kw):
    for i in range(3):
        try:
            r = S.get(url, timeout=30, **kw)
            if r.status_code == 200: return r
            log("HTTP", r.status_code, url)
        except Exception as e: log("ERR", url, repr(e))
        time.sleep(2 + 3 * i)
    return None
def jget(url, **kw):
    r = get(url, **kw)
    try: return r.json() if r is not None else None
    except Exception as e: log("JSON", url, repr(e)); return None
def sload(name, default):
    try: return json.load(open(os.path.join(STATE, name)))
    except Exception: return default
def ssave(name, obj):
    os.makedirs(STATE, exist_ok=True); p = os.path.join(STATE, name)
    json.dump(obj, open(p + ".tmp", "w")); os.replace(p + ".tmp", p)
def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh: fh.write(data)
    os.chmod(tmp, 0o644); os.replace(tmp, path)

def c2f(c): return None if c is None else c * 9 / 5 + 32
def r0(x): return None if x is None else int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))
def parse_t(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
def compass(deg):
    if deg is None: return ""
    return ["N","NNE","NE","ENE","E","ESE","SE","SSE","S","SSW","SW","WSW","W","WNW","NW","NNW"][int((deg % 360) / 22.5 + 0.5) % 16]
def wind_chill(tf, mph):
    if tf is None: return None
    if mph is None or mph <= 3 or tf > 50: return tf
    return 35.74 + 0.6215 * tf - 35.75 * mph ** 0.16 + 0.4275 * tf * mph ** 0.16
def heat_index(tf, rh):
    if tf is None or rh is None or tf < 80: return None
    T, R = tf, rh
    hi = (-42.379 + 2.04901523*T + 10.14333127*R - 0.22475541*T*R - 6.83783e-3*T*T - 5.481717e-2*R*R
          + 1.22874e-3*T*T*R + 8.5282e-4*T*R*R - 1.99e-6*T*T*R*R)
    return hi

COVER = {"SKC": "Clear", "CLR": "Clear", "NSC": "Clear", "NCD": "Clear", "FEW": "Mostly Clear", "SCT": "Partly Cloudy",
         "BKN": "Mostly Cloudy", "OVC": "Overcast", "OVX": "Overcast"}
COVER_ICON = {"SKC": "skc", "CLR": "skc", "NSC": "skc", "NCD": "skc", "FEW": "few", "SCT": "sct", "BKN": "bkn", "OVC": "ovc", "OVX": "ovc"}
WX = [("TS", "Thunderstorm"), ("FZRA", "Freezing Rain"), ("FZDZ", "Freezing Drizzle"), ("PL", "Ice Pellets"), ("SG", "Snow Grains"),
      ("SN", "Snow"), ("DZ", "Drizzle"), ("RA", "Rain"), ("IC", "Ice Crystals"), ("FG", "Fog"), ("BR", "Mist"), ("HZ", "Haze"),
      ("FU", "Smoke"), ("BLSN", "Blowing Snow")]
def metar_conditions(m):
    raw = m.get("rawOb") or ""
    body = raw.split(" RMK")[0]
    wx = []
    for tok in body.split():
        t = tok.lstrip("+-")
        if t.startswith("VC"): continue
        for code, name in WX:
            if t == code or (t.startswith(code) and len(t) <= len(code) + 2 and code in ("TSRA", "SHSN", "SHRA")):
                inten = "Light " if tok.startswith("-") else ("Heavy " if tok.startswith("+") else "")
                if name not in [w.strip("Light ").strip("Heavy ") for w in wx]: wx.append(inten + name)
                break
    cover = m.get("cover") or ""
    sky = COVER.get(cover, "")
    text = ", ".join(wx + ([sky] if sky and not wx else ([sky] if sky else [])))
    icon = COVER_ICON.get(cover, "ovc")
    if any("Thunder" in w for w in wx): icon = "tsra"
    elif any(w.endswith("Snow") for w in wx) and any(("Rain" in w or "Drizzle" in w) for w in wx): icon = "rain_snow"
    elif any(w.endswith("Snow") for w in wx): icon = "snow"
    elif any("Freezing" in w for w in wx): icon = "fzra"
    elif any(("Rain" in w or "Drizzle" in w) for w in wx): icon = "rain"
    elif any(w in ("Fog", "Mist", "Haze", "Smoke") for w in wx): icon = "fog"
    return text or sky or "", icon

# ---------------- current conditions: NWS 5-min obs + METAR ----------------
def current():
    obs = jget("https://api.weather.gov/stations/PAFA/observations?limit=24")
    feats = (obs or {}).get("features", [])
    latest = None; described = None
    for f in feats:
        p = f["properties"]
        if latest is None and (p.get("temperature") or {}).get("value") is not None: latest = p
        if described is None and p.get("textDescription"): described = p
    met = jget("https://aviationweather.gov/api/data/metar?ids=PAFA&format=json&hours=3") or []
    met = [m for m in met if m.get("metarType") == "METAR"] or met
    m0 = met[0] if met else None
    if not latest and not m0: return None
    g = lambda p, k: (p.get(k) or {}).get("value") if p else None
    if latest:
        t = parse_t(latest["timestamp"]); tc = g(latest, "temperature")
        wdc, wspd, gust = g(latest, "windDirection"), g(latest, "windSpeed"), g(latest, "windGust")
        rh, dew, bp, vis = g(latest, "relativeHumidity"), g(latest, "dewpoint"), g(latest, "barometricPressure"), g(latest, "visibility")
        src = "NWS observation"
    else:
        t = dt.datetime.fromtimestamp(m0["obsTime"], dt.timezone.utc); tc = m0.get("temp")
        wdc = m0.get("wdir") if isinstance(m0.get("wdir"), (int, float)) else None
        wspd = m0.get("wspd") * 1.852 if m0.get("wspd") is not None else None
        gust = m0.get("wgst") * 1.852 if m0.get("wgst") is not None else None
        rh = None; dew = m0.get("dewp"); bp = (m0.get("altim") or 0) * 100 or None; vis = None; src = "METAR"
    tf = c2f(tc)
    mph = wspd * 0.621371 if wspd is not None else None
    gmph = gust * 0.621371 if gust is not None else None
    # sky / conditions: prefer most recent NWS text, else METAR
    text, icon = "", ""
    if described and latest and (latest is described or (t - parse_t(described["timestamp"])) <= dt.timedelta(minutes=75)):
        text = described["textDescription"]; icon = (described.get("icon") or "").split("/land/")[-1].split("?")[0]
    if not text and m0:
        text, icon = metar_conditions(m0)
    night = not is_day(t)
    if icon and "/" not in icon: icon = ("night/" if night else "day/") + icon
    wc = wind_chill(tf, mph or 0)
    hi = heat_index(tf, rh)
    return {"time": t.isoformat(), "temp_f": r0(tf), "temp_c": round(tc, 1) if tc is not None else None,
            "conditions": text, "icon": icon or ("night/bkn" if night else "day/bkn"), "night": night,
            "wind_dir": compass(wdc) if mph else "", "wind_deg": wdc, "wind_mph": r0(mph), "gust_mph": r0(gmph),
            "wind_chill_f": r0(wc), "heat_index_f": r0(hi),
            "humidity": r0(rh), "dewpoint_f": r0(c2f(dew)),
            "pressure_inhg": round(bp / 3386.389, 2) if bp else None,
            "visibility_mi": round(vis / 1609.344, 1) if vis else (10 if m0 and str(m0.get("visib")).startswith("10") else None),
            "source": src, "station": "Fairbanks International Airport (PAFA)"}

def is_day(t):
    d = t.astimezone(AK).date(); s = sun_calc.sun(LAT, LON, d)
    if "polar" in s: return s["polar"] == "day"
    return s["sunrise"] <= t.astimezone(AK) <= s["sunset"]

# ---------------- forecasts ----------------
def forecasts():
    h = jget(f"https://api.weather.gov/gridpoints/{GRID}/forecast/hourly")
    f = jget(f"https://api.weather.gov/gridpoints/{GRID}/forecast")
    hourly = []
    for p in ((h or {}).get("properties") or {}).get("periods", []):
        st = parse_t(p["startTime"])
        if st + dt.timedelta(hours=1) <= NOW: continue
        hourly.append({"t": st.isoformat(), "temp_f": p["temperature"], "short": p["shortForecast"],
                       "icon": (p.get("icon") or "").split("/land/")[-1].split("?")[0], "night": not p.get("isDaytime"),
                       "pop": (p.get("probabilityOfPrecipitation") or {}).get("value") or 0,
                       "wind": (p.get("windDirection", "") + " " + p.get("windSpeed", "")).strip(),
                       "rh": (p.get("relativeHumidity") or {}).get("value")})
        if len(hourly) >= 24: break
    daily = []
    for p in ((f or {}).get("properties") or {}).get("periods", []):
        daily.append({"name": p["name"], "start": p["startTime"], "day": p["isDaytime"], "temp_f": p["temperature"],
                      "short": p["shortForecast"], "detail": p["detailedForecast"],
                      "icon": (p.get("icon") or "").split("/land/")[-1].split("?")[0],
                      "pop": (p.get("probabilityOfPrecipitation") or {}).get("value") or 0,
                      "wind": (p.get("windDirection", "") + " " + p.get("windSpeed", "")).strip()})
    upd = ((f or {}).get("properties") or {}).get("updateTime") or ((f or {}).get("properties") or {}).get("updated")
    return hourly, daily, upd

def _alert_paras(t):
    """Rejoin NWS hard-wrapped lines into paragraphs; keep blank-line and bullet breaks."""
    t = (t or "").replace("\r", "").strip()
    if not t: return ""
    out = []
    for block in re.split(r"\n\s*\n", t):
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        buf = ""
        for l in lines:
            if buf and (l.startswith("*") or l.startswith("-") or re.match(r"^[A-Z .]{3,}\.\.\.", l)):
                out.append(buf); buf = l
            else:
                buf = (buf + " " + l) if buf else l
        if buf: out.append(buf)
    return "\n\n".join(out)

def _ak_fmt(s):
    try:
        t = dt.datetime.fromisoformat(s).astimezone(ZoneInfo("America/Anchorage"))
        return t.strftime("%a %b %-d, %-I:%M %p ") + t.tzname()
    except Exception:
        return None

def alerts():
    j = jget(f"https://api.weather.gov/alerts/active?zone={ZONE}")
    out = []
    for f in (j or {}).get("features", []):
        p = f["properties"]
        if p.get("status") == "Test" or p.get("messageType") == "Cancel": continue
        onset = p.get("onset") or p.get("effective")
        ends = p.get("ends") or p.get("expires")
        ev = p.get("event") or "Alert"
        aid = p.get("id") or f.get("id") or ""
        out.append({"id": aid, "event": ev, "headline": p.get("headline"), "severity": p.get("severity"),
                    "urgency": p.get("urgency"), "certainty": p.get("certainty"),
                    "onset": onset, "ends": ends, "expires": p.get("expires"), "effective": p.get("effective"),
                    "onset_ak": _ak_fmt(onset), "ends_ak": _ak_fmt(ends), "expires_ak": _ak_fmt(p.get("expires")),
                    "description": p.get("description"), "description_text": _alert_paras(p.get("description")),
                    "instruction": p.get("instruction"), "instruction_text": _alert_paras(p.get("instruction")),
                    "areas": p.get("areaDesc"), "areaDesc": p.get("areaDesc"),
                    "sender": p.get("senderName"),
                    "api_url": f.get("id"),
                    "url": f"https://forecast.weather.gov/showsigwx.php?warnzone={ZONE}&warncounty=AKC090&firewxzone={ZONE}&local_place1=Fairbanks%20AK&product1=" + requests.utils.quote(ev).replace("%20", "+") + "&lat=64.8378&lon=-147.7164"})
    return out if j is not None else None

# ---------------- NWS CLI climate report (records, normals, snow, daylight) ----------------
def _num(s):
    s = (s or "").strip()
    if s in ("", "MM", "M"): return None
    if s == "T": return "T"
    try: return float(s)
    except Exception: return None
def parse_cli(t):
    out = {}
    m = re.search(r"CLIMATE SUMMARY FOR ([A-Z]+ \d+ \d{4})", t)
    if not m: return None
    out["summary_for"] = dt.datetime.strptime(m.group(1), "%B %d %Y").date().isoformat()
    m = re.search(r"^\s*(\d+ (?:AM|PM) AK[SD]T \w+ \w+ \d+ \d{4})", t, re.M); out["issued"] = m.group(1).strip() if m else None
    out["preliminary"] = "VALID TODAY AS OF" in t
    try:
        temp = t.split("TEMPERATURE (F)", 1)[1].split("PRECIPITATION")[0]
    except IndexError:
        return None
    for key in ("MAXIMUM", "MINIMUM", "AVERAGE"):
        m = re.search(r"^\s*" + key + r"\s+(.*)$", temp, re.M)
        if not m: continue
        toks = m.group(1).split(); d = {"observed": _num(toks[0])}; rest = toks[1:]
        if rest and (rest[0] == "MM" or (len(rest) > 1 and rest[1] in ("AM", "PM"))):
            if rest[0] == "MM": rest = rest[1:]
            else: d["time"] = rest[0] + " " + rest[1]; rest = rest[2:]
        if key != "AVERAGE" and len(rest) >= 2:
            d["record"] = _num(rest[0]); d["record_year"] = rest[1]; rest = rest[2:]
        if len(rest) >= 2:
            d["normal"] = _num(rest[0]); d["departure"] = _num(rest[1])
        if len(rest) >= 3: d["last_year"] = _num(rest[2])
        out[key.lower()] = d
    snow = t.split("SNOWFALL (IN)")[1].split("DEGREE DAYS")[0] if "SNOWFALL (IN)" in t else ""
    def row(sec, pat):
        m = re.search(r"^\s*(?:" + pat + r")\s+(.*)$", sec, re.M)
        return m.group(1).split() if m else []
    r = row(snow, "TODAY|YESTERDAY"); out["snow_day"] = _num(r[0]) if r else None
    r = row(snow, "MONTH TO DATE"); out["snow_mtd"] = _num(r[0]) if r else None
    r = row(snow, r"SINCE JUL 1")
    out["snow_season"] = {"observed": _num(r[0]), "normal": _num(r[1]) if len(r) > 1 else None, "departure": _num(r[2]) if len(r) > 2 else None} if r else None
    r = row(snow, "SNOW DEPTH"); out["snow_depth"] = _num(r[0]) if r else None
    def climate_row(sec, pat):
        r = row(sec, pat)
        if not r:
            return None
        d = {"observed": _num(r[0])}
        # TODAY often: obs, record, year, normal, departure, last year
        # MTD / season / HDD: obs, normal, departure, last year
        if len(r) >= 6:
            d["record"] = _num(r[1]); d["record_year"] = r[2]
            d["normal"], d["departure"], d["last_year"] = _num(r[3]), _num(r[4]), _num(r[5])
        elif len(r) >= 4:
            d["normal"], d["departure"], d["last_year"] = _num(r[1]), _num(r[2]), _num(r[3])
        elif len(r) >= 3:
            d["normal"], d["departure"] = _num(r[1]), _num(r[2])
        elif len(r) >= 2:
            d["normal"] = _num(r[1])
        return d
    if "PRECIPITATION (IN)" in t:
        prec = t.split("PRECIPITATION (IN)", 1)[1]
        if "SNOWFALL (IN)" in prec:
            prec = prec.split("SNOWFALL (IN)", 1)[0]
        out["precip_day"] = climate_row(prec, r"TODAY|YESTERDAY")
        out["precip_mtd"] = climate_row(prec, r"MONTH TO DATE")
        out["precip_ytd"] = climate_row(prec, r"SINCE JAN 1")
    if "DEGREE DAYS" in t:
        block = t.split("DEGREE DAYS", 1)[1]
        heat = block.split("HEATING", 1)[1] if "HEATING" in block else ""
        if "COOLING" in heat:
            heat = heat.split("COOLING", 1)[0]
        out["hdd"] = {
            "base": 65,
            "day": climate_row(heat, r"TODAY|YESTERDAY"),
            "mtd": climate_row(heat, r"MONTH TO DATE"),
            "season": climate_row(heat, r"SINCE JUL 1"),
        }
    if "NORMALS FOR " in t:
        tm = t.split("NORMALS FOR ")[1]
        out["normals_for"] = "tomorrow" if tm.startswith("TOMORROW") else "today"
        lines = tm.splitlines()
        for key, lab in (("next_max", "MAXIMUM TEMPERATURE"), ("next_min", "MINIMUM TEMPERATURE")):
            r = row(tm, re.escape(lab) + r"\s*\(F\)")
            for i, l in enumerate(lines):
                if lab in l and i + 1 < len(lines) and re.fullmatch(r"\s*\d{4}(\s+\d{4})*\s*", lines[i + 1]):
                    r = r + lines[i + 1].split()
            if len(r) >= 2:
                out[key] = {"normal": _num(r[0]), "record": _num(r[1]), "record_year": ", ".join(r[2:])}
        for s_ in out.get("sun", []): pass
    m = re.search(r"AMOUNT OF DAYLIGHT TODAY\s+\(HOUR:MIN\)\.*\s*(\d+):(\d+)\s+(LOSS|GAIN) SINCE YESTERDAY\.*\s*(\d+) MIN", t)
    if m: out["daylight"] = {"min": int(m.group(1)) * 60 + int(m.group(2)), "change": m.group(3).lower(), "change_min": int(m.group(4))}
    sr = re.findall(r"([A-Z]+ \d+ \d{4})\.*\s*SUNRISE\s+(\d+ [AP]M) AK[SD]T\s+SUNSET\s+(\d+ [AP]M)", t)
    def hm(x):
        tt = dt.datetime.strptime(x, "%I%M %p"); return tt.strftime("%-I:%M %p")
    out["sun"] = [{"date": dt.datetime.strptime(a, "%B %d %Y").date().isoformat(), "sunrise": hm(b), "sunset": hm(c)} for a, b, c in sr]
    m = re.search(r"CLIMATE RECORD PERIOD (\d{4}) TO (\d{4})", t)
    if m: out["record_period"] = f"{m.group(1)}–{m.group(2)}"
    return out

def climate():
    lst = jget("https://api.weather.gov/products/types/CLI/locations/FAI")
    reports = []
    for x in ((lst or {}).get("@graph") or [])[:4]:
        p = jget("https://api.weather.gov/products/" + x["id"])
        if not p: continue
        c = parse_cli(p.get("productText") or "")
        if c: c["issuance"] = x.get("issuanceTime"); reports.append(c)
    if not reports: return sload("climate.json", None)
    today = TODAY.isoformat(); yday = (TODAY - dt.timedelta(days=1)).isoformat()
    res = {"today": None, "yesterday": None}
    for c in reports:
        if c["summary_for"] == today and res["today"] is None: res["today"] = c
        if c["summary_for"] == yday and res["yesterday"] is None: res["yesterday"] = c
    # Today's normals/records: from today's report if present, else from the morning report for yesterday ("normals for today")
    tn = None
    if res["today"]:
        tn = {"max": {k: res["today"]["maximum"].get(k) for k in ("normal", "record", "record_year")},
              "min": {k: res["today"]["minimum"].get(k) for k in ("normal", "record", "record_year")}}
    elif res["yesterday"] and res["yesterday"].get("normals_for") == "today" and "next_max" in res["yesterday"]:
        tn = {"max": res["yesterday"]["next_max"], "min": res["yesterday"]["next_min"]}
    res["today_normals"] = tn
    latest = reports[0]
    # sunrise/sunset from CLI for today and tomorrow
    sun = {}
    for c in reports:
        for s in c.get("sun", []): sun.setdefault(s["date"], s)
    # daylight: the CLI "available daylight" block describes the issuance date (AK) of the report
    dl = None
    for c in reports:
        if not c.get("daylight") or not c.get("issuance"): continue
        if parse_t(c["issuance"]).astimezone(AK).date() == TODAY: dl = c["daylight"]; break
    res["daylight"] = dl
    res["latest_issued"] = latest.get("issued")
    ssave("climate.json", res)
    return res

# ---------------- daily history (ACIS) ----------------
def daily_history():
    end = TODAY; beg = end - dt.timedelta(days=8)
    try:
        r = S.post("https://data.rcc-acis.org/StnData", json={"sid": "PAFA", "sdate": beg.isoformat(), "edate": end.isoformat(),
                   "elems": [{"name": "maxt"}, {"name": "mint"}, {"name": "snow"}, {"name": "snwd"},
                              {"name": "hdd"}, {"name": "hdd", "normal": "1"}]}, timeout=30)
        j = r.json() if r.status_code == 200 else None
    except Exception as e: log("ACIS", repr(e)); j = None
    out = []
    for row in (j or {}).get("data", []):
        d = {"date": row[0]}
        for k, v in zip(("max_f", "min_f", "snow_in", "snwd_in", "hdd", "hdd_normal"), row[1:]):
            d[k] = v if v in ("T",) else (None if v in ("M", "", None) else float(v))
        out.append(d)
    return out

# ---------------- hourly history (METAR) ----------------
def hourly_history():
    met = jget("https://aviationweather.gov/api/data/metar?ids=PAFA&format=json&hours=170") or []
    pts = {}
    for m in met:
        if m.get("metarType") != "METAR" or m.get("temp") is None: continue
        t = dt.datetime.fromtimestamp(m["obsTime"], dt.timezone.utc)
        # snap to the hour (METARs are issued at :53)
        h = (t + dt.timedelta(minutes=10)).replace(minute=0, second=0, microsecond=0)
        wd = m.get("wdir") if isinstance(m.get("wdir"), (int, float)) else None
        ws = m.get("wspd") * 1.150779 if m.get("wspd") is not None else None
        alti = m.get("altim")
        inhg = round(float(alti) * 0.02952998, 2) if isinstance(alti, (int, float)) else None
        pts[h] = {"t": h.isoformat(), "temp_f": round(c2f(m["temp"]), 1), "dew_f": round(c2f(m["dewp"]), 1) if m.get("dewp") is not None else None,
                  "wind_mph": r0(ws), "wind_dir": compass(wd) if ws else "", "wind_deg": wd if ws else None,
                  "pressure_inhg": inhg}
    return [pts[k] for k in sorted(pts)]

# ---------------- local stations (NWS api.weather.gov only; no third-party station APIs) ----------------
STATIONS = [
    ("PAFA", "Fairbanks Intl Airport"), ("PAFB", "Fort Wainwright"), ("PAEI", "Eielson AFB"),
    ("D1454", "Goldstream Creek"), ("G7843", "Fairbanks (CWOP)"), ("FRBA2", "Fairbanks"),
    ("SCFA2", "Creamer's Field"), ("CLNA2", "Chena Lakes"),
    ("BREA2", "North Pole, Badger Rd"), ("AK902", "Chena Hot Springs Rd"), ("BONA2", "Bonanza Creek"),
    ("CHTA2", "Chatanika"), ("CLRA2", "Cleary Summit"), ("CPKA2", "Caribou Peak"), ("LCRA2", "Little Chena Ridge"),
    ("BDRA2", "Brigadier"), ("MANA2", "Manchu"),
    ("SALA2", "Salcha River near Salcha"),  # included only when air temperature is present
]
# Stations that sit in a named community (never tag a stand-in as if it were that community).
STATION_COMMUNITY = {"D1454": "Goldstream", "BREA2": "North Pole"}
ELEV = {}
def _station(sid_name):
    sid, name = sid_name
    j = jget(f"https://api.weather.gov/stations/{sid}/observations?limit=6")
    best = None
    for f in (j or {}).get("features", []):
        p = f["properties"]; v = (p.get("temperature") or {}).get("value")
        if v is None: continue
        t = parse_t(p["timestamp"])
        if NOW - t > dt.timedelta(hours=3): break
        g = (f.get("geometry") or {}).get("coordinates") or [None, None]
        lon, lat = (g[0], g[1]) if len(g) >= 2 else (None, None)
        best = {"id": sid, "name": name, "time": t.isoformat(), "temp_f": round(c2f(v), 1),
                "elev_ft": r0(((p.get("elevation") or {}).get("value") or 0) * 3.28084) or None,
                "lat": lat, "lon": lon}
        if sid in STATION_COMMUNITY:
            best["community"] = STATION_COMMUNITY[sid]
        break
    return best

def _communities(st, home=None):
    try:
        import communities as comm
        return comm.build(st, jget, log=log, home=((home or {}).get("stations") or []), now=NOW)
    except Exception as e:
        log("communities", repr(e))
        return []

def _fetch_cams():
    try:
        import cams
        return cams.fetch_cams(OUT, log=log)
    except Exception as e:
        log("cams", repr(e))
        return []

def _fetch_aviation():
    try:
        import aviation
        return aviation.fetch_aviation(STATE, UA, now=NOW, log=log)
    except Exception as e:
        log("aviation", repr(e))
        return None

def _home_stations(st):
    try:
        try:
            import aprs_listener
            aprs_listener.ensure_running(os.path.dirname(os.path.abspath(__file__)), STATE, log=log)
        except Exception as e:
            log("aprs_listener", repr(e))
        import home_stations as hs
        return hs.build(jget, STATE, st or [], now=NOW, log=log, ua=UA)
    except Exception as e:
        log("home_stations", repr(e))
        return None

def stations():
    with ThreadPoolExecutor(8) as ex:
        res = [x for x in ex.map(_station, STATIONS) if x]
    return res

# ---------------- air quality + inversion (Alaska DEC) ----------------
AQ = "https://services.arcgis.com/8MMg7skvEbOESlSM/arcgis/rest/services/AQ_72hr_Data_Public/FeatureServer/7/query"
PM_SITES = [("Ncore", "Fairbanks NCore"), ("A Street", "Fairbanks A Street"), ("Hurst Road", "North Pole Hurst Rd")]
def aqi_pm25(c):
    if c is None: return None, None
    c = math.floor(max(c, 0) * 10) / 10
    bp = [(0.0, 9.0, 0, 50, "Good"), (9.1, 35.4, 51, 100, "Moderate"), (35.5, 55.4, 101, 150, "Unhealthy for Sensitive Groups"),
          (55.5, 125.4, 151, 200, "Unhealthy"), (125.5, 225.4, 201, 300, "Very Unhealthy"), (225.5, 325.4, 301, 500, "Hazardous")]
    for lo, hi, ilo, ihi, name in bp:
        if lo <= c <= hi:
            return int(math.floor((ihi - ilo) / (hi - lo) * (c - lo) + ilo + 0.5)), name
    return 500, "Hazardous"
def nowcast(vals):
    """EPA PM2.5 NowCast from hourly values, newest first."""
    v = vals[:12]
    if len(v) < 2 or sum(1 for x in v if x is not None) < 2: return None
    xs = [x for x in v if x is not None]
    mx, mn = max(xs), max(min(xs), 0)
    w = max(1 - (mx - mn) / mx, 0.5) if mx > 0 else 1
    num = den = 0
    for i, x in enumerate(v):
        if x is None: continue
        num += x * w ** i; den += w ** i
    return num / den if den else None
def air_quality():
    sites = ",".join(f"'{s}'" for s, _ in PM_SITES)
    j = jget(AQ, params={"where": f"SiteName IN ({sites}) AND (ParameterName='PM25L' OR ParameterName LIKE 'AmbT%')",
                         "outFields": "SiteName,ParameterName,Date,FinalValue,IsValid", "orderByFields": "Date DESC",
                         "resultRecordCount": 1000, "returnGeometry": "false", "f": "json"})
    if not j or "features" not in j: return None
    pm, temps = {}, {}
    for f in j["features"]:
        a = f["attributes"]
        if a.get("IsValid") == 0 or a.get("FinalValue") is None or a.get("Date") is None: continue
        t = dt.datetime.fromtimestamp(a["Date"] / 1000, dt.timezone.utc)
        if a["ParameterName"] == "PM25L": pm.setdefault(a["SiteName"], {})[t] = a["FinalValue"]
        elif a["ParameterName"].startswith("AmbT_"): temps.setdefault(a["SiteName"], {}).setdefault(a["ParameterName"], {})[t] = a["FinalValue"]
    out = {"sites": []}
    for sid, label in PM_SITES:
        s = pm.get(sid)
        if not s: continue
        hours = sorted(s, reverse=True)
        latest_t = hours[0]
        if NOW - latest_t > dt.timedelta(hours=6): continue
        # hourly series newest first, aligned by hour (missing hours -> None)
        series = []
        for i in range(12):
            h = latest_t - dt.timedelta(hours=i)
            series.append(s.get(h))
        nc = nowcast(series)
        aqi, cat = aqi_pm25(nc if nc is not None else s[latest_t])
        out["sites"].append({"id": sid, "name": label, "time": latest_t.isoformat(), "pm25": round(s[latest_t], 1),
                             "nowcast": round(nc, 1) if nc is not None else None, "aqi": aqi, "category": cat})
    # inversion: Hurst Road tower 3 m vs 23 m
    hr = temps.get("Hurst Road", {})
    if "AmbT_3m" in hr and "AmbT_23m" in hr:
        common = sorted(set(hr["AmbT_3m"]) & set(hr["AmbT_23m"]), reverse=True)
        if common and NOW - common[0] <= dt.timedelta(hours=6):
            t = common[0]
            lo, hi = c2f(hr["AmbT_3m"][t]), c2f(hr["AmbT_23m"][t])
            diff = hi - lo
            strength = "No inversion" if diff < 1.8 else ("Weak inversion" if diff < 5.4 else ("Moderate inversion" if diff < 10.8 else "Strong inversion"))
            out["inversion"] = {"site": "North Pole Hurst Road tower", "time": t.isoformat(), "t3m_f": round(lo, 1), "t23m_f": round(hi, 1),
                                "diff_f": round(diff, 1), "strength": strength}
    hist = []
    s = pm.get("Ncore") or {}
    for t in sorted(s):
        hist.append({"t": t.isoformat(), "pm25": s[t]})
    out["ncore_history"] = hist[-72:]
    return out

# ---------------- aurora (NOAA SWPC) ----------------
def aurora():
    out = {}
    k = jget("https://services.swpc.noaa.gov/json/planetary_k_index_1m.json")
    if k:
        last = k[-1]
        out["kp_now"] = last.get("estimated_kp"); out["kp_now_time"] = last.get("time_tag")
    fc = jget("https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json")
    if fc:
        rows = []
        for x in fc:
            t = dt.datetime.fromisoformat(x["time_tag"]).replace(tzinfo=dt.timezone.utc)
            if t + dt.timedelta(hours=3) < NOW - dt.timedelta(hours=3): continue
            rows.append({"t": t.isoformat(), "kp": x.get("kp"), "kind": x.get("observed"), "scale": x.get("noaa_scale")})
        out["kp_forecast"] = rows[:28]
    ov = jget("https://services.swpc.noaa.gov/json/ovation_aurora_latest.json")
    if ov:
        glon = (LON + 360) % 360
        best = None
        for lon_, lat_, v in ov.get("coordinates", []):
            d = abs(lon_ - round(glon)) + abs(lat_ - round(LAT))
            if best is None or d < best[0]: best = (d, v)
        if best: out["ovation_prob"] = best[1]
        out["ovation_forecast_time"] = ov.get("Forecast Time")
    return out or None

# ---------------- daylight ----------------

def fmt_kp(kp):
    if kp is None:
        return None
    try:
        v = float(kp)
    except (TypeError, ValueError):
        return None
    t = f"{v:.1f}"
    return t[:-2] if t.endswith(".0") else t

def viewing_chance(kp):
    """Fairbanks viewing label: the oval is overhead, so Kp 2-3 is often enough."""
    if kp is None:
        return None
    try:
        v = float(kp)
    except (TypeError, ValueError):
        return None
    if v < 2:
        return "Low"
    if v < 3.5:
        return "Fair"
    if v < 5:
        return "Good"
    return "Great"

def enrich_aurora(au):
    """Add short-term outlook, tonight's peak, and viewing chance from SWPC kp_forecast."""
    if not au:
        return au
    now = NOW.astimezone(AK)
    rows = []
    for x in au.get("kp_forecast") or []:
        raw = x.get("t")
        if not raw:
            continue
        try:
            t = dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        tt = t.astimezone(AK)
        if tt + dt.timedelta(hours=3) < now:
            continue
        rows.append({**x, "_tt": tt})
    periods = []
    for x in rows[:6]:
        periods.append({
            "t": x.get("t"),
            "t_ak": x["_tt"].strftime("%-I %p"),
            "kp": x.get("kp"),
            "kind": x.get("kind"),
            "scale": x.get("scale"),
        })
    horizon = now + dt.timedelta(hours=24)
    dark = [x for x in rows if x["_tt"] <= horizon and (x["_tt"].hour >= 15 or x["_tt"].hour < 10)]
    pool = dark or [x for x in rows if x["_tt"] <= horizon]
    peak = max(pool, key=lambda x: (x.get("kp") is not None, x.get("kp") or -1)) if pool else None
    peak_kp = peak.get("kp") if peak else None
    peak_at = peak["_tt"].strftime("%-I %p") if peak else None
    au["chance"] = viewing_chance(peak_kp)
    au["chance_now"] = viewing_chance(au.get("kp_now"))
    au["peak_kp"] = peak_kp
    au["peak_at"] = peak_at
    au["peak_t"] = peak.get("t") if peak else None
    au["periods"] = periods
    if peak_kp is not None and peak_at:
        tonight = peak["_tt"].hour >= 15 or peak["_tt"].hour < 10
        au["outlook"] = f"{'Tonight peak' if tonight else 'Peak'} {fmt_kp(peak_kp)} at {peak_at}"
    else:
        au["outlook"] = None
    return au

def apply_aurora_widget(data):
    """Copy SWPC aurora outlook onto data['aurora'] and the compact widget payload."""
    au = data.get("aurora")
    if au:
        enrich_aurora(au)
    w = data.get("widget") or {}
    if au:
        w["kp"] = au.get("kp_now")
        w["aurora_chance"] = au.get("chance")
        w["aurora_chance_now"] = au.get("chance_now")
        w["aurora_peak_kp"] = au.get("peak_kp")
        w["aurora_peak_at"] = au.get("peak_at")
        w["aurora_outlook"] = au.get("outlook")
        w["aurora_periods"] = au.get("periods")
        if au.get("ovation_prob") is not None:
            w["ovation_prob"] = au.get("ovation_prob")
    data["widget"] = w
    return data

def daylight(clim):
    days = []
    for i in range(-1, 8):
        d = TODAY + dt.timedelta(days=i)
        s = sun_calc.sun(LAT, LON, d)
        if "polar" in s: continue
        days.append({"date": d.isoformat(), "sunrise": s["sunrise"], "sunset": s["sunset"], "min": s["daylight_min"],
                     "astro_dawn": s.get("astro_dawn"), "astro_dusk": s.get("astro_dusk")})
    by = {x["date"]: x for x in days}
    t = by.get(TODAY.isoformat()); y = by.get((TODAY - dt.timedelta(days=1)).isoformat())
    res = {}
    if t:
        res["calc_min"] = round(t["min"])
        res["sunrise"] = t["sunrise"].strftime("%-I:%M %p"); res["sunset"] = t["sunset"].strftime("%-I:%M %p")
        if t.get("astro_dusk") and t.get("astro_dawn"):
            dark = 1440 - ((t["astro_dusk"] - t["astro_dawn"]).total_seconds() / 60)
            # darkness = from dusk to next dawn; approximate with same-day span
            res["dark_min"] = round(dark)
    if t and y:
        res["calc_change_min"] = round(t["min"] - y["min"])
    cli_sun = {}
    for c in ((clim or {}).get("today"), (clim or {}).get("yesterday")):
        for x in (c or {}).get("sun", []): cli_sun.setdefault(x["date"], x)
    cs = cli_sun.get(TODAY.isoformat())
    if cs: res["sunrise"], res["sunset"], res["sun_source"] = cs["sunrise"], cs["sunset"], "NWS climate report"
    else: res["sun_source"] = "NOAA solar calculation"
    cd = (clim or {}).get("daylight")
    if cd:
        res["min"] = cd["min"]; res["change_min"] = -cd["change_min"] if cd["change"] == "loss" else cd["change_min"]; res["source"] = "NWS climate report"
    elif t:
        res["min"] = round(t["min"]); res["change_min"] = res.get("calc_change_min"); res["source"] = "NOAA solar calculation"
    # solstice
    y_ = TODAY.year
    sol = dt.date(y_, 12, 21)
    if TODAY > sol: sol = dt.date(y_ + 1, 12, 21)
    ss = sun_calc.sun(LAT, LON, sol)
    res["solstice"] = {"date": sol.isoformat(), "min": round(ss["daylight_min"])}
    res["days"] = [{"date": x["date"], "min": round(x["min"]), "sunrise": x["sunrise"].strftime("%-I:%M %p"), "sunset": x["sunset"].strftime("%-I:%M %p")} for x in days if x["date"] >= TODAY.isoformat()]
    return res

def build():
    with ThreadPoolExecutor(8) as ex:
        f_cur = ex.submit(current); f_fc = ex.submit(forecasts); f_al = ex.submit(alerts); f_cli = ex.submit(climate)
        f_dh = ex.submit(daily_history); f_hh = ex.submit(hourly_history); f_st = ex.submit(stations)
        f_cam = ex.submit(_fetch_cams); f_av = ex.submit(_fetch_aviation)
        f_aq = ex.submit(air_quality); f_au = ex.submit(aurora)
        def safe(f, name):
            try: return f.result()
            except Exception as e: log(name, "failed", repr(e)); return None
        cur = safe(f_cur, "current"); fc = safe(f_fc, "forecast") or ([], [], None); al = safe(f_al, "alerts")
        cli = safe(f_cli, "climate"); dh = safe(f_dh, "daily"); hh = safe(f_hh, "hourlyhist"); st = safe(f_st, "stations")
        cams = safe(f_cam, "cams"); av = safe(f_av, "aviation")
        aq = safe(f_aq, "aq"); au = safe(f_au, "aurora")
    hourly, daily, fupd = fc
    home_st = _home_stations(st)
    # today's observed high/low so far from hourly METAR history if CLI is preliminary/missing
    data = {"generated": NOW.isoformat(timespec="seconds"), "generated_ak": NOW.astimezone(AK).strftime("%a, %b %-d, %-I:%M %p ") + ("AKDT" if NOW.astimezone(AK).dst() else "AKST"),
            "today": TODAY.isoformat(), "location": {"name": "Fairbanks, Alaska", "lat": LAT, "lon": LON, "station": "PAFA"},
            "current": cur, "hourly": hourly, "daily": daily, "forecast_updated": fupd, "alerts": al,
            "climate": cli, "daily_history": dh, "hourly_history": hh, "stations": st,
            "communities": _communities(st, home_st), "cams": cams, "aviation": av,
            "home_stations": home_st,
            "air_quality": aq, "aurora": au,
            "daylight": daylight(cli),
            "sources": {
                "observations": "National Weather Service (api.weather.gov), Fairbanks Intl Airport (PAFA)",
                "metar": "NOAA Aviation Weather Center METAR, PAFA",
                "aviation": "NOAA Aviation Weather Center METAR and TAF; NOTAMs from FreeFlightMap (FAA NOTAM data)",
                "forecast": "National Weather Service forecast, Fairbanks Metro Area",
                "climate": "NWS Fairbanks daily climate report (CLIFAI)",
                "daily_history": "NOAA Regional Climate Centers ACIS, Fairbanks Intl AP",
                "air_quality": "Alaska DEC Air Quality, public 72-hour monitoring data",
                "aurora": "NOAA Space Weather Prediction Center",
                "stations": "National Weather Service api.weather.gov station observations",
                "home_stations": "Unofficial stations: CWOP via NOAA MADIS/NWS and APRS-IS; Ambient Weather Network public stations"}}
    # widget summary (small, stable schema for the Android widget)
    w = {"updated": data["generated"], "updated_ak": data["generated_ak"], "page": PAGE_URL}
    if cur:
        w.update({"temp_f": cur["temp_f"], "conditions": cur["conditions"], "icon": cur["icon"], "wind_chill_f": cur["wind_chill_f"],
                  "obs_time": cur["time"]})
    w["hourly"] = [{"t": h["t"], "temp_f": h["temp_f"], "icon": h["icon"], "pop": h["pop"], "short": h["short"]} for h in hourly[:8]]
    # hi/lo for the current period pair: first daytime and first nighttime forecast periods
    hi = lo = None
    for p in daily[:2]:
        if p["day"] and hi is None: hi = p["temp_f"]
        if not p["day"] and lo is None: lo = p["temp_f"]
    w["hi_label"] = next((p["name"] for p in daily[:2] if p["day"]), None)
    w["lo_label"] = next((p["name"] for p in daily[:2] if not p["day"]), None)
    w["today_high_f"], w["today_low_f"] = hi, lo
    w["alerts"] = len(al or [])
    w["alert_list"] = widget_alerts(al)
    data["widget"] = w
    apply_aurora_widget(data)
    return data

def widget_alerts(al):
    out = []
    for i, a in enumerate(al or []):
        ends = a.get("ends")
        try:
            t = dt.datetime.fromisoformat(ends).astimezone(ZoneInfo("America/Anchorage"))
            until = "until " + t.strftime("%a %-I:%M %p").replace(":00 ", " ")
        except Exception:
            until = ""
        out.append({"i": i, "id": a.get("id"), "event": a.get("event"), "severity": a.get("severity"),
                    "ends": ends, "expires": a.get("expires"), "until": until,
                    "headline": (a.get("headline") or "")[:140], "url": a.get("url")})
    return out

def main():
    data = build()
    if not data.get("current") and not data.get("hourly"):
        print("no current or forecast data; keeping previous files;", "; ".join(LOG[-6:])); return 2
    # keep previous sections when a source fails
    prev = None
    p = os.path.join(OUT, "data.json")
    if os.path.exists(p):
        try: prev = json.load(open(p))
        except Exception: prev = None
    if prev:
        for k in ("current", "climate", "air_quality", "aurora", "daily_history", "hourly_history", "stations", "communities", "cams", "home_stations", "aviation"):
            if not data.get(k) and prev.get(k):
                data[k] = prev[k]; data.setdefault("stale", []).append(k)
        if not data.get("hourly") and prev.get("hourly"): data["hourly"] = prev["hourly"]
        if not data.get("daily") and prev.get("daily"): data["daily"] = prev["daily"]
        if data.get("alerts") is None and prev.get("alerts") is not None:
            data["alerts"] = prev["alerts"]
            if data.get("widget") is not None:
                data["widget"]["alerts"] = len(prev["alerts"]); data["widget"]["alert_list"] = widget_alerts(prev["alerts"])
    apply_aurora_widget(data)
    from render import render_page
    from pwa import write_pwa
    write_atomic(os.path.join(OUT, "data.json"), json.dumps(data, separators=(",", ":"), default=str))
    write_atomic(os.path.join(OUT, "widget.json"), json.dumps(data["widget"], separators=(",", ":"), default=str))
    write_atomic(os.path.join(OUT, "index.html"), render_page(data))
    write_pwa(OUT, data)
    print("ok", data["generated_ak"], "cur", (data.get("current") or {}).get("temp_f"), "hourly", len(data["hourly"]), "daily", len(data["daily"]),
          "stations", len(data.get("stations") or []), "stale", data.get("stale", []), "; ".join(LOG[-6:]))
    return 0

if __name__ == "__main__":
    sys.exit(main())
