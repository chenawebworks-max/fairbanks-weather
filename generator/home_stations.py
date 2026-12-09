"""Home / citizen / unofficial weather stations near Fairbanks (about 70 km around downtown).

Sources (all keyless, no sign-up):
1. NWS api.weather.gov: CWOP (Citizen Weather Observer Program) stations that NOAA MADIS
   publishes (NWS provider "APRSWXNET"). NOAA data, public domain.
2. APRS-IS / CWOP server feed: a read-only listener (aprs_listener.py) keeps the latest weather
   report from every CWOP and amateur-radio APRS weather station inside the radius; this module
   reads its state file (STATE/aprs-wx.json).
3. Ambient Weather Network public stations: the keyless public-map service that ambientweather.net
   itself uses (owners chose to make these stations public). One request per refresh, bounding box
   only. Undocumented, so treated as optional; it is switched off for 2 h after any 403/429.

Not used:
- swingleydev.com (not a data source; looked at only to see which areas exist).
- Weather Underground PWS (KFAIRB* ids): scraping forbidden, API key tied to the owner's own station.
- findu.com (terms forbid programmatic access), aprs.fi (API key), Synoptic/MesoWest API (token),
  WeatherLink v2 and PurpleAir (API keys).
"""
import gzip, json, math, os, re, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor

CENTER = (64.8378, -147.7164)      # downtown Fairbanks
RADIUS_MI = 44.0
MAX_AGE = dt.timedelta(hours=2)
CATALOG_TTL = 24 * 3600
OUTLIER_ABS_F = 20.0               # beyond the official stations' min/max by this much
PEER_MI = 8.0                      # neighbour radius for the peer check
PEER_DELTA_F = 12.0                # max difference from the median of nearby stations
SOURCE = "CWOP via NOAA MADIS / NWS"
SRC_APRS_CWOP = "CWOP via APRS-IS"
SRC_APRS_HAM = "Amateur-radio APRS weather via APRS-IS"
SRC_AMBIENT = "Ambient Weather Network"
TEMP_RANGE_F = (-90.0, 105.0)


def miles(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1; dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(a))

def bearing(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2); dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    b = (math.degrees(math.atan2(y, x)) + 360) % 360
    return ["N","NE","E","SE","S","SW","W","NW"][int((b + 22.5) // 45) % 8]

def clean_name(sid, raw):
    n = (raw or "").strip()
    # "DW1454 Goldstream Creek;FBKS      AK US" -> "Goldstream Creek"
    parts = n.split(None, 1)
    if parts and parts[0].upper() in {("DW" + sid[1:]).upper(), ("GW" + sid[1:]).upper(), ("EW" + sid[1:]).upper(),
                                      ("CW" + sid[1:]).upper(), ("AW" + sid[1:]).upper(), ("FW" + sid[1:]).upper()} and len(parts) > 1:
        n = parts[1]
    n = n.split(";")[0].strip()
    if n.upper().endswith(" AK US"): n = n[:-6].strip()
    n = " ".join(n.split())
    words = n.split()
    call = None
    if words and len(words[0]) >= 4 and words[0][:2].isalpha() and any(ch.isdigit() for ch in words[0]) and len(words) > 1:
        call = words[0].upper()      # ham callsign (e.g. "KL4TQ FAIRBANKS")
        words = words[1:]
    n = " ".join(w if not w.isupper() or len(w) <= 2 else w.title() for w in words)
    if call:
        n = f"{n} ({call})"
    return n or sid

def catalog(jget, state_dir, log=print):
    path = os.path.join(state_dir, "home_catalog.json")
    try:
        c = json.load(open(path))
        if time.time() - c.get("fetched", 0) < CATALOG_TTL and c.get("stations"):
            return c["stations"]
    except Exception:
        c = None
    feats, url, seen = [], "https://api.weather.gov/stations?state=AK&limit=500", set()
    while url and url not in seen and len(seen) < 10:
        seen.add(url)
        j = jget(url)
        if not j: break
        feats.extend(j.get("features") or [])
        url = (j.get("pagination") or {}).get("next")
    out = []
    for f in feats:
        p = f.get("properties") or {}
        if (p.get("provider") or "") != "APRSWXNET": continue
        g = (f.get("geometry") or {}).get("coordinates") or [None, None]
        if g[0] is None or g[1] is None: continue
        d = miles(CENTER[0], CENTER[1], g[1], g[0])
        if d > RADIUS_MI: continue
        el = (p.get("elevation") or {}).get("value")
        out.append({"id": p.get("stationIdentifier"), "raw_name": p.get("name"),
                    "name": clean_name(p.get("stationIdentifier") or "", p.get("name")),
                    "lat": g[1], "lon": g[0], "distance_mi": round(d, 1),
                    "direction": bearing(CENTER[0], CENTER[1], g[1], g[0]),
                    "elev_ft": int(round(el * 3.28084)) if isinstance(el, (int, float)) else None})
    out.sort(key=lambda s: s["distance_mi"])
    if out:
        os.makedirs(state_dir, exist_ok=True)
        json.dump({"fetched": time.time(), "stations": out}, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
        return out
    if c and c.get("stations"):
        log("home catalog refresh failed; using cached")
        return c["stations"]
    return []

def _obs(jget, st, now):
    j = jget(f"https://api.weather.gov/stations/{st['id']}/observations?limit=12")
    r = dict(st)
    r.update({"temp_f": None, "time": None, "status": "no recent temperature"})
    for f in (j or {}).get("features", []):
        p = f.get("properties") or {}
        t = p.get("temperature") or {}
        v = t.get("value")
        ts = p.get("timestamp")
        if not ts: continue
        when = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if now - when > MAX_AGE:
            r["status"] = "stale (over 2 hours)"
            break
        if v is None or (t.get("qualityControl") in ("X", "Q")):
            continue
        r["temp_f"] = round(v * 9 / 5 + 32, 1)
        r["time"] = when.isoformat()
        r["status"] = "ok"
        break
    return r

def median(xs):
    xs = sorted(xs); n = len(xs)
    if not n: return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2

# Named places, used only to label stations that have no better name (nearest within 4 miles).
PLACES = [
    ("Fairbanks", 64.8378, -147.7164), ("College", 64.8567, -147.8028), ("Ester", 64.8472, -148.0142),
    ("Goldstream", 64.9410, -147.8500), ("Fox", 64.9581, -147.6183), ("Chatanika", 65.1197, -147.4650),
    ("Cleary Summit", 65.0470, -147.4465), ("North Pole", 64.7511, -147.3494), ("Badger", 64.8100, -147.4400),
    ("Moose Creek", 64.6900, -147.2917), ("Eielson AFB", 64.6667, -147.1000), ("Two Rivers", 64.8720, -147.0380),
    ("Chena Hot Springs Rd", 64.9270, -147.2200), ("Salcha", 64.5231, -146.9525), ("Harding Lake", 64.4158, -146.8761),
    ("Murphy Dome", 64.9500, -148.3400), ("Chena Ridge", 64.8000, -148.0600), ("Farmers Loop", 64.9000, -147.7500),
    ("Steese Hwy", 65.0000, -147.5500), ("Pleasant Valley", 65.0300, -147.4600), ("Skyline Dr", 64.9000, -147.9300),
    ("Old Nenana Hwy", 64.7700, -148.2000), ("Poker Flat", 65.1170, -147.4300), ("Ballaine Rd", 64.9000, -147.8300),
]

def place_for(lat, lon, maxd=4.0):
    best = None
    for n, a, o in PLACES:
        d = miles(a, o, lat, lon)
        if d <= maxd and (best is None or d < best[0]): best = (d, n)
    return best[1] if best else None

def _norm_id(i):
    """APRS CWOP ids carry a W (GW7843, DW1454); MADIS/NWS drop it (G7843, D1454)."""
    m = re.match(r"^([CDEFG])W(\d{3,5})$", i or "")
    return m.group(1) + m.group(2) if m else i

CWOP_ID = re.compile(r"^[A-Z]{1,2}\d{3,5}$")

def _age_min(when, now):
    return max(0, int((now - when).total_seconds() // 60))

def _geo_fields(lat, lon, prec=2):
    d = miles(CENTER[0], CENTER[1], lat, lon)
    return {"lat": round(lat, prec), "lon": round(lon, prec), "distance_mi": round(d, 1),
            "direction": bearing(CENTER[0], CENTER[1], lat, lon)}, d

# ---- APRS-IS / CWOP (state file written by aprs_listener.py) ----
def aprs_rows(state_dir, now, log=print):
    path = os.path.join(state_dir, "aprs-wx.json")
    try:
        j = json.load(open(path))
    except Exception:
        log("aprs-wx.json not available yet")
        return [], False
    live = (time.time() - j.get("written", 0)) < 1800
    rows = []
    for r in j.get("stations", []):
        sid = _norm_id(r["id"])
        d = miles(CENTER[0], CENTER[1], r["lat"], r["lon"])
        if d > RADIUS_MI: continue
        t = r.get("temp_time"); tf = r.get("temp_f")
        is_cwop = bool(CWOP_ID.match(sid)) or r.get("net") == "cwop"      # seen on the CWOP server = CWOP station
        row = {"id": sid, "raw_id": r["id"], "lat_full": r["lat"], "lon_full": r["lon"], "elev_ft": None,
               "network": "CWOP" if is_cwop else "APRS",
               "source": SRC_APRS_CWOP if is_cwop else SRC_APRS_HAM,
               "name": None, "temp_f": None, "time": None, "status": "no recent temperature"}
        seen = r.get("seen") or 0
        if t and tf is not None:
            when = dt.datetime.fromtimestamp(t, dt.timezone.utc)
            row["time"] = when.isoformat(); row["temp_f"] = float(tf)
            if now - when > MAX_AGE:
                row["status"] = "stale (over 2 hours)"; row["temp_f"] = None
            else:
                row["status"] = "ok"
        rows.append(row)
    return rows, live

# ---- Ambient Weather Network public stations ----
AMB_URL = ("https://lightning.ambientweather.net/devices?$publicBox[0][0]=%.3f&$publicBox[0][1]=%.3f"
           "&$publicBox[1][0]=%.3f&$publicBox[1][1]=%.3f&$limit=500")
GENERIC_NAMES = re.compile(r"^(my weather ?station|weather ?station|home|home station|ambient\s+weather ?station|"
                           r"weather|wx|ws|pws|backyard weather|cabin|the cabin|home weather)$", re.I)
PERSONAL = re.compile(r"[\u2019']s\b|s[\u2019']|\bhome\b|\bhouse\b|\bresidence\b|^wca[a-z0-9]+$|^wx?[- ]?\d+", re.I)
AIRPORT_NAMES = {"PAFA", "PAFB", "PAEI", "PANN", "PAFA ", "PAMR"}

def _http_json(url, ua, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/json", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(8_000_000)
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    return json.loads(raw)

def ambient_rows(state_dir, now, ua, log=print):
    flag = os.path.join(state_dir, "ambient-backoff.json")
    try:
        if time.time() < json.load(open(flag)).get("until", 0):
            log("ambient: backing off")
            return [], "backoff"
    except Exception:
        pass
    cache = os.path.join(state_dir, "ambient-cache.json")
    box = (CENTER[1] - 1.58, CENTER[0] - 0.66, CENTER[1] + 1.58, CENTER[0] + 0.66)
    try:
        j = _http_json(AMB_URL % box, ua)
        data = j.get("data") or []
        slim = []
        for x in data:
            info = x.get("info") or {}; c = (info.get("coords") or {}).get("coords") or {}
            ld = x.get("lastData") or {}
            slim.append({"slug": info.get("slug"), "name": info.get("name"), "lat": c.get("lat"), "lon": c.get("lon"),
                         "city": (info.get("coords") or {}).get("location"), "elev_m": (info.get("coords") or {}).get("elevation"),
                         "tempf": ld.get("tempf"), "dateutc": ld.get("dateutc")})
        json.dump({"fetched": time.time(), "rows": slim}, open(cache + ".tmp", "w")); os.replace(cache + ".tmp", cache)
    except urllib.error.HTTPError as e:
        log("ambient HTTP", e.code)
        if e.code in (403, 429):
            json.dump({"until": time.time() + 7200}, open(flag, "w"))
        slim = None
    except Exception as e:
        log("ambient", repr(e)[:120]); slim = None
    if slim is None:
        try:
            c = json.load(open(cache))
            if time.time() - c.get("fetched", 0) < 2400: slim = c["rows"]
        except Exception:
            pass
    if slim is None:
        return [], "unavailable"
    rows = []
    for x in slim:
        if not x.get("slug") or x.get("lat") is None or x.get("lon") is None: continue
        d = miles(CENTER[0], CENTER[1], x["lat"], x["lon"])
        if d > RADIUS_MI: continue
        nm = (x.get("name") or "").strip()
        if nm.upper() in AIRPORT_NAMES: continue                 # official METAR copies, already listed
        area = place_for(x["lat"], x["lon"]) or (x.get("city") or "").strip() or None
        if not nm or GENERIC_NAMES.match(nm) or PERSONAL.search(nm):
            label = "Ambient station"
        else:
            label = " ".join(nm.split())[:40]
        name = f"{label} · {area}" if area and area.lower() not in label.lower() else label
        row = {"id": "AWN-" + str(x["slug"])[:6], "name": name, "lat_full": x["lat"], "lon_full": x["lon"],
               "elev_ft": int(round(x["elev_m"] * 3.28084)) if x.get("elev_m") else None,
               "network": "Ambient", "source": SRC_AMBIENT, "temp_f": None, "time": None, "status": "no recent temperature"}
        tf, du = x.get("tempf"), x.get("dateutc")
        if isinstance(tf, (int, float)) and isinstance(du, (int, float)):
            when = dt.datetime.fromtimestamp(du / 1000.0, dt.timezone.utc)
            if now - when > MAX_AGE:
                row["status"] = "stale (over 2 hours)"
            else:
                row["temp_f"] = round(float(tf), 1); row["time"] = when.isoformat(); row["status"] = "ok"
        rows.append(row)
    return rows, "ok"

def _name_aprs(r):
    if r.get("name"): return r["name"]
    area = place_for(r["lat_full"], r["lon_full"]) or None
    call = r.get("raw_id") or r["id"]
    return f"{call} · {area}" if area else call

def build(jget, state_dir, official, now=None, log=print, ua="fairbanks-weather-app"):
    now = now or dt.datetime.now(dt.timezone.utc)
    cat = catalog(jget, state_dir, log=log)
    with ThreadPoolExecutor(4) as ex:
        nws = list(ex.map(lambda s: _obs(jget, s, now), cat))
    cands = {}                                   # normalised id -> row
    for r in nws:
        r.update({"lat_full": r["lat"], "lon_full": r["lon"], "network": "CWOP", "source": SOURCE})
        cands[r["id"]] = r
    n_nws = len(nws)
    ap, aprs_live = aprs_rows(state_dir, now, log=log)
    n_aprs = len(ap)
    for r in ap:
        old = cands.get(r["id"])
        r["name"] = old["name"] if old else _name_aprs(r)
        if old is None or (r["time"] and (not old.get("time") or r["time"] > old["time"])):
            cands[r["id"]] = r
    amb, amb_state = ambient_rows(state_dir, now, ua, log=log)
    n_amb = len(amb)
    for r in amb: cands[r["id"]] = r
    # ---- classify: stale / no temp / implausible ----
    shown, excluded, stale = [], [], 0
    pool = []
    for r in cands.values():
        r["age_min"] = _age_min(dt.datetime.fromisoformat(r["time"]), now) if r.get("time") else None
        tf = r.get("temp_f")
        if tf is None:
            if str(r.get("status", "")).startswith("stale") or r.get("status") == "no recent temperature":
                stale += 1
            continue
        if not (TEMP_RANGE_F[0] <= tf <= TEMP_RANGE_F[1]):
            excluded.append({"id": r["id"], "name": r["name"], "reason": "implausible temperature"}); continue
        pool.append(r)
    off = [s["temp_f"] for s in (official or []) if s.get("temp_f") is not None]
    omin, omax = (min(off), max(off)) if off else (None, None)
    med = median(off)
    official_pts = [(s["lat"], s["lon"], s["temp_f"], (s.get("elev_ft") or None)) for s in (official or [])
                    if s.get("temp_f") is not None and s.get("lat") is not None and s.get("lon") is not None]
    # ---- bad-reading checks ----
    bad = {}
    for r in pool:
        tf = r["temp_f"]
        if omin is not None and not (omin - OUTLIER_ABS_F <= tf <= omax + OUTLIER_ABS_F):
            bad[r["id"]] = f"outlier ({tf:.1f}°F vs official stations {omin:.0f} to {omax:.0f}°F)"
    for _pass in range(2):
        for r in pool:
            if r["id"] in bad: continue
            peers = []
            for q in pool:
                if q is r or q["id"] in bad: continue
                if miles(r["lat_full"], r["lon_full"], q["lat_full"], q["lon_full"]) <= PEER_MI:
                    peers.append((q["temp_f"], q.get("elev_ft")))
            for (la, lo, t, el) in official_pts:
                if miles(r["lat_full"], r["lon_full"], la, lo) <= PEER_MI: peers.append((t, el))
            if r.get("elev_ft"):
                # known elevation: only compare with stations at a similar height (inversions make
                # hills and valley floors differ by 20 degrees or more); too few of them = no check
                use = [t for t, el in peers if el and abs(el - r["elev_ft"]) <= 150]
                limit = PEER_DELTA_F
            else:
                use = [t for t, el in peers]
                limit = PEER_DELTA_F + 3
            if len(use) >= 4:
                m = median(use)
                if abs(r["temp_f"] - m) > limit:
                    bad[r["id"]] = f"outlier ({r['temp_f']:.1f}°F vs nearby median {m:.1f}°F)"
    keep = []
    for r in pool:
        if r["id"] in bad:
            excluded.append({"id": r["id"], "name": r["name"], "reason": bad[r["id"]]})
        else:
            keep.append(r)
    # ---- dedupe: same id handled above; same site reporting on two networks ----
    keep.sort(key=lambda r: (r.get("time") or ""), reverse=True)
    out, dup = [], 0
    pri = {"CWOP": 0, "APRS": 1, "Ambient": 2}
    keep.sort(key=lambda r: (pri.get(r["network"], 3), -(dt.datetime.fromisoformat(r["time"]).timestamp() if r.get("time") else 0)))
    for r in keep:
        same = [q for q in out if q["network"] != r["network"]
                and miles(r["lat_full"], r["lon_full"], q["lat_full"], q["lon_full"]) <= 0.07
                and abs(q["temp_f"] - r["temp_f"]) <= 4]
        if same:
            dup += 1; continue
        out.append(r)
    # official station already shown in "Area stations": keep in home list (flagged in UI), as before
    final = []
    for r in out:
        g, d = _geo_fields(r["lat_full"], r["lon_full"], 2 if r["network"] == "Ambient" else 3)
        row = {"id": r["id"], "name": r["name"], "temp_f": r["temp_f"] + 0.0, "time": r["time"], "age_min": r["age_min"],
               "source": r["source"], "network": r["network"], "kind": "citizen", "elev_ft": r.get("elev_ft")}
        row.update(g)
        final.append(row)
    final.sort(key=lambda s: s["distance_mi"])
    excluded = excluded[:8]
    by = {}
    for r in final: by[r["source"]] = by.get(r["source"], 0) + 1
    total = len(cands)
    return {"stations": final, "excluded": excluded, "catalog_count": total,
            "source": "CWOP / amateur APRS (NOAA MADIS, NWS, APRS-IS) and Ambient Weather Network public stations",
            "counts_by_source": by, "duplicates_dropped": dup, "no_recent_report": stale,
            "candidates": {"nws_madis_cwop": n_nws, "aprs_is": n_aprs, "ambient": n_amb},
            "feeds": {"aprs_listener": "ok" if aprs_live else "no data", "ambient": amb_state},
            "radius_mi": RADIUS_MI, "max_age_min": int(MAX_AGE.total_seconds() // 60),
            "fetched": now.isoformat(), "official_median_f": med}
