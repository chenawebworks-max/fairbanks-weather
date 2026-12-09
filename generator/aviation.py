"""PAFA (Fairbanks International) aviation card data: METAR, TAF and NOTAMs.

Sources (all public, no key):
  METAR / TAF : NOAA Aviation Weather Center Data API  https://aviationweather.gov/api/data/
  NOTAMs      : FreeFlightMap public API (FAA NOTAM data, anonymous tier, free for non-commercial use,
                credit required)  https://api.freeflightmap.com/v1/airports/PAFA/notams
Runs from cron via refresh.py (every 15 minutes), so the page and apps read one cached copy in data.json.
Informational only: not for flight planning.
"""
import datetime as dt, json, os, re, time
from zoneinfo import ZoneInfo

AK = ZoneInfo("America/Anchorage")
ICAO = "PAFA"
AWC = "https://aviationweather.gov/api/data"
NOTAM_URL = "https://api.freeflightmap.com/v1/airports/PAFA/notams"
NOTAM_STALE_HOURS = 12

CAT_NAMES = {"VFR": "Visual", "MVFR": "Marginal VFR", "IFR": "Instrument", "LIFR": "Low IFR"}
COVER = {"SKC": "Clear", "CLR": "Clear", "FEW": "Few", "SCT": "Scattered", "BKN": "Broken", "OVC": "Overcast", "OVX": "Sky obscured", "VV": "Vertical visibility"}

# ---------------------------------------------------------------- helpers
def _ak(t):
    return t.astimezone(AK)

def _zone(t):
    return _ak(t).tzname() or "AKST"

def fmt_time(t, day=True, zone=True):
    a = _ak(t)
    s = a.strftime("%-I:%M %p")
    if day:
        s = a.strftime("%a %b %-d, ") + s
    if zone:
        s += " " + _zone(t)
    return s

def short_time(t, now):
    a = _ak(t)
    s = a.strftime("%-I:%M %p")
    if a.date() != _ak(now).date():
        s = a.strftime("%a ") + s
    return s

def from_epoch(v):
    try:
        return dt.datetime.fromtimestamp(int(v), dt.timezone.utc)
    except Exception:
        return None

def parse_iso(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None

def c2f(c):
    return None if c is None else c * 9 / 5 + 32

def _r(x):
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)

def temp_text(c):
    if c is None:
        return "—"
    return f"{_r(c2f(c))}°F ({_r(c)}°C)"

def compass(deg):
    pts = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return pts[int((deg % 360) / 22.5 + 0.5) % 16]

def wind_text(wdir, wspd, wgst):
    if wspd in (None, 0) and not wgst:
        return "Calm"
    if wdir == "VRB" or wdir is None:
        d = "Variable"
    else:
        try:
            d = f"{int(wdir):03d}° ({compass(int(wdir))})"
        except Exception:
            d = str(wdir)
    s = f"{d} at {wspd or 0} kt"
    if wgst:
        s += f", gusting {wgst} kt"
    return s

_FRAC = {0.25: "1/4", 0.5: "1/2", 0.75: "3/4"}
def vis_num(v):
    """AWC visibility value -> (float miles, text)"""
    if v is None:
        return None, "—"
    plus = False
    if isinstance(v, str):
        s = v.strip()
        plus = s.endswith("+")
        try:
            f = float(s.rstrip("+"))
        except Exception:
            return None, s
    else:
        f = float(v)
    whole = int(f)
    frac = round(f - whole, 2)
    if frac in _FRAC:
        txt = (f"{whole} " if whole else "") + _FRAC[frac]
    elif frac == 0:
        txt = str(whole)
    else:
        txt = f"{f:g}"
    return f, txt + ("+" if plus else "") + " SM"

def clouds_info(clouds, vert_vis=None):
    """-> (sky text, ceiling feet or None, ceiling text, short code string)"""
    clouds = [c for c in (clouds or []) if c]
    parts, short = [], []
    ceil = None
    for c in clouds:
        cov = (c.get("cover") or "").upper()
        base = c.get("base")
        name = COVER.get(cov, cov)
        if cov in ("SKC", "CLR") or base is None:
            parts.append(name)
            short.append(cov)
            continue
        parts.append(f"{name} {base:,} ft")
        short.append(f"{cov}{int(base / 100):03d}")
        if cov in ("BKN", "OVC", "OVX") and (ceil is None or base < ceil):
            ceil = base
    if vert_vis is not None and ceil is None:
        ceil = int(vert_vis) * 100 if vert_vis < 100 else int(vert_vis)
        parts.append(f"Vertical visibility {ceil:,} ft")
        short.append(f"VV{int(ceil / 100):03d}")
    if not parts:
        parts, short = ["Clear"], ["CLR"]
    sky = ", ".join(parts)
    cl = f"{ceil:,} ft" if ceil is not None else "None (no ceiling)"
    return sky, ceil, cl, " ".join(short)

def flight_category(vis_mi, ceil_ft):
    cat = "VFR"
    def worse(a, b):
        order = ["VFR", "MVFR", "IFR", "LIFR"]
        return a if order.index(a) > order.index(b) else b
    if vis_mi is not None:
        if vis_mi < 1: cat = worse(cat, "LIFR")
        elif vis_mi < 3: cat = worse(cat, "IFR")
        elif vis_mi <= 5: cat = worse(cat, "MVFR")
    if ceil_ft is not None:
        if ceil_ft < 500: cat = worse(cat, "LIFR")
        elif ceil_ft < 1000: cat = worse(cat, "IFR")
        elif ceil_ft <= 3000: cat = worse(cat, "MVFR")
    return cat

_INT = {"-": "light ", "+": "heavy "}
_DESC = {"MI": "shallow ", "PR": "partial ", "BC": "patchy ", "DR": "low drifting ", "BL": "blowing ", "FZ": "freezing "}
_PHEN = {"DZ": "drizzle", "RA": "rain", "SN": "snow", "SG": "snow grains", "IC": "ice crystals", "PL": "ice pellets", "GR": "hail",
         "GS": "small hail", "UP": "unknown precipitation", "BR": "mist", "FG": "fog", "FU": "smoke", "VA": "volcanic ash", "DU": "dust",
         "SA": "sand", "HZ": "haze", "PY": "spray", "PO": "dust whirls", "SQ": "squalls", "FC": "funnel cloud", "SS": "sandstorm", "DS": "duststorm"}

def decode_wx(wx):
    out = []
    for tok in (wx or "").split():
        t = tok
        pre = ""
        vc = False
        if t.startswith("VC"):
            vc = True; t = t[2:]
        elif t[:1] in "-+":
            pre = _INT[t[0]]; t = t[1:]
        desc = ""
        shower = thunder = False
        while t[:2] in _DESC or t[:2] in ("SH", "TS"):
            d = t[:2]
            if d == "SH": shower = True
            elif d == "TS": thunder = True
            else: desc += _DESC[d]
            t = t[2:]
        phen = []
        while len(t) >= 2 and t[:2] in _PHEN:
            phen.append(_PHEN[t[:2]]); t = t[2:]
        word = " and ".join(phen)
        if thunder:
            word = "thunderstorm" + (f" with {word}" if word else "")
        elif shower:
            word = (word + " showers") if word else "showers"
        text = (pre + desc + word).strip() or tok
        if vc:
            text += " in the vicinity"
        out.append(text)
    return out

def get_json(session, url, tries=2, log=None):
    for i in range(tries):
        try:
            r = session.get(url, timeout=25)
            if r.status_code == 200:
                return r.json()
            if log: log("HTTP", r.status_code, url)
            if r.status_code in (429, 403, 404):
                return None
        except Exception as e:
            if log: log("ERR", url, repr(e)[:160])
        time.sleep(2 + 3 * i)
    return None

# ---------------------------------------------------------------- METAR
def _metar_view(m):
    t = from_epoch(m.get("obsTime"))
    vis_f, vis_t = vis_num(m.get("visib"))
    sky, ceil, ceil_t, short = clouds_info(m.get("clouds"), m.get("vertVis"))
    cat = m.get("fltCat") or flight_category(vis_f, ceil)
    wx = decode_wx(m.get("wxString"))
    altim = m.get("altim")
    inhg = round(altim * 0.0295300, 2) if altim else None
    dew = m.get("dewp")
    v = {
        "raw": m.get("rawOb"), "type": m.get("metarType") or "METAR",
        "time": t.isoformat() if t else None,
        "time_ak": fmt_time(t, day=False) if t else None,
        "time_ak_full": fmt_time(t) if t else None,
        "category": cat,
        "wind": wind_text(m.get("wdir"), m.get("wspd"), m.get("wgst")),
        "visibility": vis_t, "visibility_mi": vis_f,
        "ceiling": ceil_t, "ceiling_ft": ceil,
        "sky": sky, "sky_code": short,
        "weather": ", ".join(wx) if wx else "None reported",
        "temp_c": m.get("temp"), "temp_f": None if m.get("temp") is None else _r(c2f(m["temp"])),
        "dewpoint_c": dew, "dewpoint_f": None if dew is None else _r(c2f(dew)),
        "temperature": temp_text(m.get("temp")), "dewpoint": temp_text(dew),
        "altimeter": (f"{inhg:.2f} inHg ({altim:.0f} hPa)" if inhg else "—"),
        "altimeter_inhg": inhg,
    }
    parts = [cat, v["wind"], v["visibility"], ("ceiling " + ceil_t) if ceil is not None else "no ceiling"]
    if wx: parts.append(", ".join(wx))
    parts.append(f"{v['temp_f']}°F" if v["temp_f"] is not None else "")
    v["summary"] = " · ".join(p for p in parts if p)
    return v

def metars(session, log=None, icao=ICAO):
    j = get_json(session, f"{AWC}/metar?ids={icao}&format=json&hours=6", log=log)
    if not j:
        return None, []
    rows = [m for m in j if m.get("obsTime")]
    rows.sort(key=lambda m: m["obsTime"], reverse=True)
    if not rows:
        return None, []
    views = [_metar_view(m) for m in rows]
    return views[0], views[1:7]

# ---------------------------------------------------------------- TAF
def _taf_period(p, now):
    t0, t1 = from_epoch(p.get("timeFrom")), from_epoch(p.get("timeTo"))
    vis_f, vis_t = vis_num(p.get("visib"))
    sky, ceil, ceil_t, short = clouds_info(p.get("clouds"), p.get("vertVis"))
    wx = decode_wx(p.get("wxString"))
    chg = (p.get("fcstChange") or "").upper()
    prob = p.get("probability")
    if chg == "FM": ctext = "From"
    elif chg == "BECMG": ctext = "Becoming"
    elif chg == "TEMPO": ctext = "Temporarily"
    elif chg == "PROB" or prob: ctext = f"{prob}% chance" if prob else "Probable"
    else: ctext = "Initial"
    if prob and chg in ("TEMPO",):
        ctext = f"{prob}% chance, temporarily"
    a, b = _ak(t0), _ak(t1)
    label = fmt_time(t0, day=True, zone=False) if True else ""
    label = a.strftime("%a %-I:%M %p") + " – " + (b.strftime("%-I:%M %p") if b.date() == a.date() else b.strftime("%a %-I:%M %p"))
    wind = wind_text(p.get("wdir"), p.get("wspd"), p.get("wgst"))
    if p.get("wshearHgt") is not None:
        wind += f"; wind shear at {int(p['wshearHgt']) * 100 if p['wshearHgt'] < 100 else p['wshearHgt']} ft"
    cat = flight_category(vis_f, ceil)
    return {
        "label": label, "change": ctext, "kind": chg or ("PROB" if prob else "INIT"),
        "from": t0.isoformat(), "to": t1.isoformat(),
        "category": cat, "wind": wind, "visibility": vis_t, "visibility_mi": vis_f,
        "weather": ", ".join(wx) if wx else "No significant weather",
        "sky": sky, "ceiling_ft": ceil, "sky_code": short,
        "_wx": wx, "_ceil": ceil,
    }

def taf_summary(periods, valid_to, now):
    live = [p for p in periods if parse_iso(p["to"]) > now]
    base = [p for p in live if p["kind"] in ("INIT", "FM", "BECMG")]
    if not base:
        return "TAF available; see details."
    runs = []
    for p in base:
        if runs and runs[-1]["category"] == p["category"]:
            runs[-1]["to"] = p["to"]
        else:
            runs.append({"category": p["category"], "to": p["to"]})
    segs = []
    for i, r in enumerate(runs[:3]):
        end = short_time(parse_iso(r["to"]), now)
        if len(runs) == 1:
            segs.append(f"{r['category']} through {end}")
        elif i == 0:
            segs.append(f"{r['category']} until {end}")
        elif i == len(runs) - 1 or i == 2:
            segs.append(f"then {r['category']} through {end}")
        else:
            segs.append(f"then {r['category']} until {end}")
    s = ", ".join(segs)
    wx = []
    for p in live:
        for w in p["_wx"]:
            if w not in wx: wx.append(w)
    if wx:
        s += " · " + ", ".join(wx[:3])
    ceils = [p["_ceil"] for p in base if p["_ceil"] is not None]
    if ceils:
        s += f" · lowest ceiling {min(ceils):,} ft"
    order = ["VFR", "MVFR", "IFR", "LIFR"]
    worst_base = max((order.index(p["category"]) for p in base), default=0)
    temp = [p for p in live if p["kind"] not in ("INIT", "FM", "BECMG") and order.index(p["category"]) > worst_base]
    if temp:
        s += f" · possible {temp[0]['category']} (TEMPO/PROB)"
    return s

def taf(session, now, log=None, icao=ICAO):
    j = get_json(session, f"{AWC}/taf?ids={icao}&format=json", log=log)
    if not j:
        return None
    j = sorted(j, key=lambda x: x.get("issueTime") or "", reverse=True)
    t = j[0]
    periods = [_taf_period(p, now) for p in (t.get("fcsts") or []) if p.get("timeFrom") and p.get("timeTo")]
    issued = parse_iso(t.get("issueTime"))
    vf, vt = from_epoch(t.get("validTimeFrom")), from_epoch(t.get("validTimeTo"))
    out = {
        "raw": t.get("rawTAF"),
        "issued": issued.isoformat() if issued else None,
        "issued_ak": fmt_time(issued) if issued else None,
        "valid_from": vf.isoformat() if vf else None, "valid_to": vt.isoformat() if vt else None,
        "valid_ak": (fmt_time(vf, zone=False) + " to " + fmt_time(vt)) if vf and vt else None,
        "summary": taf_summary(periods, vt, now),
        "periods": [{k: v for k, v in p.items() if not k.startswith("_")} for p in periods],
    }
    return out

# ---------------------------------------------------------------- NOTAMs
CLOSED_RE = re.compile(r"\b(CLSD|CLOSED)\b")
OUT_RE = re.compile(r"\b(U/S|OUT OF SERVICE|UNUSABLE|NOT AVBL|INOP|OTS|UNMONITORED|DECOMMISSIONED)\b")
NAV_RE = re.compile(r"\b(ILS|LOC|LOCALIZER|GS|GLIDESLOPE|GLIDE SLOPE|VOR|VORTAC|DME|TACAN|NDB|RNAV|GPS|ALS|MALSR|ALSF|PAPI|VASI|REIL|RCLL|ATIS|ASOS|AWOS|WX BCST|SYSTM|SYSTEM|MARKER|FAN MARKER)\b")
CATS = [("RWY", "Runway"), ("TWY", "Taxiway"), ("APRON", "Apron"), ("RAMP", "Apron"), ("SVC", "Service"), ("AD", "Aerodrome"),
        ("SID", "Procedure"), ("STAR", "Procedure"), ("IAP", "Procedure"), ("PROC", "Procedure"), ("AIRSPACE", "Airspace"), ("OBST", "Obstruction"), ("COM", "Communications"), ("NAV", "Navaid")]
KEYWORD_CAT = {"RWY": "Runway", "TWY": "Taxiway", "APRON": "Apron", "SVC": "Service", "AD": "Aerodrome", "SID": "Procedure", "STAR": "Procedure",
               "IAP": "Procedure", "AIRSPACE": "Airspace", "OBST": "Obstruction", "COM": "Communications", "NAV": "Navaid"}

def _norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().upper()

_TRAIL_RE = re.compile(r"\s*\d{10}\s*-\s*(\d{10}|PERM)\s*(EST|UTC)?(\s*(EST|UTC))?\s*$")

def _clean_text(text):
    return _TRAIL_RE.sub("", (text or "").strip()).strip()

def _dedupe_key(text):
    """FAA publishes many NOTAMs twice (domestic + international). Same words, different punctuation or a leading SID/IAP tag."""
    t = _norm(text)
    t = re.sub(r"^(SID|STAR|IAP|PROC)\s+", "", t)
    return re.sub(r"[^A-Z0-9]", "", t)

def classify_notam(n):
    text = _norm(n.get("text"))
    kw = (n.get("keyword") or "").upper()
    cat = None
    first = text.split(" ", 1)[0] if text else ""
    for pre, name in CATS:
        if first == pre:
            cat = name; break
    if cat is None:
        cat = KEYWORD_CAT.get(kw, "Other")
    is_ficon = "FICON" in text
    flag = None
    if CLOSED_RE.search(text) and not is_ficon and (
            cat in ("Runway", "Taxiway") or text.startswith("AD AP") or first == "AD"):
        flag = "closure"
    elif OUT_RE.search(text) and NAV_RE.search(text) and cat not in ("Runway", "Taxiway", "Apron") or (
            OUT_RE.search(text) and re.search(r"\b(ILS|LOC|GS|VOR|DME|PAPI|ALS|MALSR|REIL|RCLL)\b", text)):
        flag = "navaid"
    if flag == "closure": rank = 0
    elif flag == "navaid": rank = 1
    elif cat == "Runway": rank = 2
    elif cat in ("Service", "Airspace", "Aerodrome", "Obstruction", "Communications", "Navaid"): rank = 3
    elif cat == "Taxiway" and not is_ficon: rank = 3
    elif cat == "Apron": rank = 5
    else: rank = 4
    return cat, flag, rank

def build_notams(raw, now):
    items = {}
    for n in raw.get("notams") or []:
        text = _clean_text(n.get("text"))
        if not text:
            continue
        start, end = parse_iso(n.get("start")), parse_iso(n.get("end"))
        if end and end < now:
            continue
        key = _dedupe_key(text)
        cat, flag, rank = classify_notam(n)
        rec = {
            "number": n.get("number"), "numbers": [n.get("number")], "keyword": n.get("keyword"), "classification": n.get("classification"),
            "category": cat, "flag": flag, "rank": rank, "text": text[:2000],
            "start": start.isoformat() if start else None, "end": end.isoformat() if end else None,
            "start_ak": fmt_time(start) if start else None, "end_ak": fmt_time(end) if end else None,
            "end_estimated": bool(n.get("endEstimated")),
            "upcoming": bool(start and start > now),
            "_pref": (0 if (n.get("keyword") or "OTHER") != "OTHER" else 1, 0 if n.get("classification") == "DOM" else 1),
        }
        if key in items:
            old = items[key]
            nums = old["numbers"] + [x for x in rec["numbers"] if x not in old["numbers"]]
            if rec["_pref"] < old["_pref"]:
                rec["numbers"] = nums
                items[key] = rec
            else:
                old["numbers"] = nums
        else:
            items[key] = rec
    lst = list(items.values())
    lst.sort(key=lambda r: (r["rank"], r["upcoming"], -(parse_iso(r["start"]).timestamp() if r["start"] else 0)))
    for r in lst:
        r.pop("_pref", None)
    active = [r for r in lst if not r["upcoming"]]
    return {
        "count": len(active),
        "upcoming": len(lst) - len(active),
        "closures": sum(1 for r in active if r["flag"] == "closure"),
        "nav_outages": sum(1 for r in active if r["flag"] == "navaid"),
        "items": lst[:150],
    }

def notams(session, state_dir, now, log=None):
    path = os.path.join(state_dir, "notams-pafa.json")
    j = get_json(session, NOTAM_URL, tries=2, log=log)
    out = None
    if j and isinstance(j.get("notams"), list):
        out = build_notams(j, now)
        out.update({"ok": True, "stale": False, "fetched": now.isoformat(timespec="seconds"), "fetched_ak": fmt_time(now),
                    "source_updated": j.get("updated")})
        try:
            os.makedirs(state_dir, exist_ok=True)
            with open(path + ".tmp", "w") as fh:
                json.dump({"raw": j, "fetched": now.isoformat()}, fh)
            os.replace(path + ".tmp", path)
        except Exception as e:
            if log: log("notam save", repr(e))
        return out
    # fall back to the last good copy for a while
    try:
        prev = json.load(open(path))
        ft = parse_iso(prev.get("fetched"))
        if ft and (now - ft) < dt.timedelta(hours=NOTAM_STALE_HOURS):
            out = build_notams(prev["raw"], now)
            out.update({"ok": True, "stale": True, "fetched": ft.isoformat(timespec="seconds"), "fetched_ak": fmt_time(ft),
                        "source_updated": prev["raw"].get("updated")})
            return out
    except Exception:
        pass
    return {"ok": False, "count": None, "closures": 0, "nav_outages": 0, "upcoming": 0, "items": []}

# ---------------------------------------------------------------- entry
def fetch_aviation(state_dir, ua, now=None, log=None):
    import requests
    now = now or dt.datetime.now(dt.timezone.utc)
    s = requests.Session()
    s.headers["User-Agent"] = ua
    s.headers["Accept"] = "application/json"
    m, recent = metars(s, log=log)
    time.sleep(1)
    t = taf(s, now, log=log)
    n = notams(s, state_dir, now, log=log)
    if m is None and t is None and not n.get("ok"):
        return None
    cat = (m or {}).get("category")
    age_min = None
    if m and m.get("time"):
        age_min = int((now - parse_iso(m["time"])).total_seconds() / 60)
    return {
        "icao": ICAO, "name": "Fairbanks Intl", "updated": now.isoformat(timespec="seconds"), "updated_ak": fmt_time(now),
        "category": cat, "category_name": CAT_NAMES.get(cat, ""),
        "metar": m, "metar_age_min": age_min, "recent": recent, "taf": t, "notams": n,
        "disclaimer": "Not for flight planning; use official sources.",
        "sources": {
            "metar_taf": "NOAA Aviation Weather Center (aviationweather.gov)",
            "notam": "FreeFlightMap (freeflightmap.com), from FAA NOTAM data",
            "official": "https://www.aviationweather.gov/ and https://notams.aim.faa.gov/notamSearch/",
        },
    }
