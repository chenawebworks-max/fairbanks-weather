"""Home / citizen weather stations (CWOP = Citizen Weather Observer Program) near Fairbanks.

Source: NWS api.weather.gov, which redistributes MADIS surface observations. Stations whose
NWS provider is "APRSWXNET" are CWOP citizen/ham stations. This is public, keyless and
allowed for reuse (NOAA data, public domain; MADIS lists CWOP as "No restrictions").

Not used:
- findu.com: its terms forbid repetitive programmatic access / scraping.
- aprs.fi: API key required, and forbids background pre-caching.
- Synoptic / MesoWest API: token required (401 without one).
- Ambient Weather, WeatherLink v2: keys tied to a user's own account; no public area listing.
- Weather Underground PWS: API key / license required, scraping forbidden.
"""
import json, math, os, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor

CENTER = (64.8378, -147.7164)      # downtown Fairbanks
RADIUS_MI = 40.0
MAX_AGE = dt.timedelta(hours=2)
CATALOG_TTL = 24 * 3600
OUTLIER_ABS_F = 30.0               # vs median of official stations
TEMP_RANGE_F = (-90.0, 105.0)
SOURCE = "CWOP (citizen) via NWS/MADIS"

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

def build(jget, state_dir, official, now=None, log=print):
    now = now or dt.datetime.now(dt.timezone.utc)
    cat = catalog(jget, state_dir, log=log)
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(lambda s: _obs(jget, s, now), cat))
    off = [s["temp_f"] for s in (official or []) if s.get("temp_f") is not None]
    med = median(off)
    shown, excluded = [], []
    for r in rows:
        r["source"] = SOURCE
        r["kind"] = "citizen"
        tf = r.get("temp_f")
        if tf is None:
            excluded.append({"id": r["id"], "name": r["name"], "reason": r["status"]}); continue
        if not (TEMP_RANGE_F[0] <= tf <= TEMP_RANGE_F[1]):
            excluded.append({"id": r["id"], "name": r["name"], "reason": "implausible temperature"}); continue
        if med is not None and abs(tf - med) > OUTLIER_ABS_F:
            excluded.append({"id": r["id"], "name": r["name"], "reason": f"outlier ({tf:.1f}°F vs area median {med:.1f}°F)"}); continue
        shown.append(r)
    return {"stations": shown, "excluded": excluded, "catalog_count": len(cat),
            "source": SOURCE, "radius_mi": RADIUS_MI, "max_age_min": int(MAX_AGE.total_seconds() // 60),
            "fetched": now.isoformat(), "official_median_f": med}
