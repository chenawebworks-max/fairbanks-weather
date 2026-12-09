"""On-demand aviation weather lookups and a simple flight-plan briefing (v1.3.9).

Called by web/api/av.php (Apache + PHP, no daemon): `python3 avapi.py '<json request>'` prints one JSON document.
Sources (all public, no key): NOAA Aviation Weather Center (METAR, TAF, PIREP, SIGMET, AIRMET, CWA),
FreeFlightMap (NOTAMs, FAA data, credit required, anonymous tier 6 requests per minute),
api.weather.gov (NWS alerts by point), OurAirports (airport list, public domain).
Everything is cached on disk (5 minutes weather, 10 minutes NOTAMs) so upstream traffic stays small.
Informational only: not for flight planning.
"""
import datetime as dt, fcntl, hashlib, json, math, os, re, sys, time
import requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aviation as av
import tfr as tfr_mod

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("FBXW_BASE", "/opt/fbx-weather") + "/state"
CACHE = os.path.join(STATE, "avcache")
UA = "AKAdventureWeather/1.1 (+https://akadventure.net/fairbanks-weather/)"
AWC = av.AWC
NOTAM_BASE = "https://api.freeflightmap.com/v1/airports/"
TTL_WX, TTL_NOTAM, TTL_NWS, TTL_HAZ = 300, 600, 300, 300
NOTAM_PER_MIN = 4          # shared with the 15-minute PAFA cron; the upstream tier allows 6 per minute
DISCLAIMER = "Not for flight planning; get an official briefing (1-800-WX-BRIEF / 1800wxbrief.com)."
ORDER = ["VFR", "MVFR", "IFR", "LIFR"]

_sess = None
def sess():
    global _sess
    if _sess is None:
        _sess = requests.Session()
        _sess.headers.update({"User-Agent": UA, "Accept": "application/json"})
    return _sess

# ------------------------------------------------------------------ cache
def _path(key):
    return os.path.join(CACHE, hashlib.sha1(key.encode()).hexdigest()[:24] + ".json")

def cached(key, ttl, fetch, stale_ok=3600 * 6):
    """Return (value, age_seconds, stale). One fetcher at a time per key; falls back to an older copy on failure."""
    os.makedirs(CACHE, exist_ok=True)
    p = _path(key)
    def read():
        try:
            d = json.load(open(p)); return d["v"], time.time() - d["t"]
        except Exception:
            return None, None
    v, age = read()
    if v is not None and age < ttl:
        return v, age, False
    lock = open(p + ".lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        v2, age2 = read()
        if v2 is not None and age2 < ttl:
            return v2, age2, False
        nv = None
        try:
            nv = fetch()
        except Exception:
            nv = None
        if nv is not None:
            tmp = p + ".%d.tmp" % os.getpid()
            json.dump({"t": time.time(), "v": nv}, open(tmp, "w"))
            os.replace(tmp, p)
            return nv, 0, False
        v3, age3 = read()
        if v3 is not None and age3 < stale_ok:
            return v3, age3, True
        return None, None, False
    finally:
        try: fcntl.flock(lock, fcntl.LOCK_UN)
        except Exception: pass
        lock.close()

def http_json(url, timeout=15):
    try:
        r = sess().get(url, timeout=timeout)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 204:
            return []
    except Exception:
        pass
    return None

def throttle_ok(name, per_min):
    """Global per-minute budget for an upstream (shared across requests)."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "throttle-" + name + ".json")
    with open(p + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try: ts = json.load(open(p))
        except Exception: ts = []
        now = time.time()
        ts = [t for t in ts if now - t < 60]
        if len(ts) >= per_min:
            json.dump(ts, open(p, "w")); return False
        ts.append(now); json.dump(ts, open(p, "w"))
        return True

# ------------------------------------------------------------------ airports
_DB = None
def db():
    global _DB
    if _DB is None:
        d = json.load(open(os.path.join(HERE, "airports.json")))
        f = d["fields"]
        _DB = [dict(zip(f, r)) for r in d["rows"]]
    return _DB

def ap_public(a):
    ident = a["icao"] or a["faa"]
    return {"id": ident, "icao": a["icao"], "faa": a["faa"], "iata": a["iata"], "name": a["name"], "city": a["city"],
            "state": a["state"], "lat": a["lat"], "lon": a["lon"], "elev_ft": a["elev"]}

def search(q, limit=8):
    q = (q or "").strip().upper()
    if len(q) < 2:
        return []
    ql = q.lower()
    scored = []
    for a in db():
        s = None
        ids = [a["icao"], a["faa"], a["iata"]]
        if q in ids: s = 0
        elif "K" + q in ids and len(q) == 3: s = 1
        elif any(i and i.startswith(q) for i in ids): s = 2
        else:
            nm, ct = a["name"].lower(), a["city"].lower()
            if ct == ql: s = 3
            elif ct.startswith(ql) or nm.startswith(ql): s = 4
            elif ql in ct or ql in nm: s = 5
            elif " " in ql and all(w in (nm + " " + ct) for w in ql.split()): s = 6
        if s is not None:
            scored.append((s, -a["sched"], -a["size"], a))
    scored.sort(key=lambda x: x[:3])
    return [ap_public(x[3]) for x in scored[:limit]]

ID_RE = re.compile(r"^[A-Z0-9]{2,5}$")

def find_airport(ident):
    ident = (ident or "").strip().upper()
    if not ID_RE.match(ident):
        return None
    best = None
    for a in db():
        if ident in (a["icao"], a["faa"], a["iata"]):
            if best is None or (ident == a["icao"] or ident == a["faa"]):
                best = a
                if ident in (a["icao"], a["faa"]): break
    if best is None and len(ident) == 3:
        for a in db():
            if a["icao"] == "K" + ident:
                best = a; break
    if best:
        return ap_public(best)
    # not in the list: ask the Aviation Weather Center
    j, _, _ = cached("apt:" + ident, 86400, lambda: http_json(f"{AWC}/airport?ids={ident}&format=json"), stale_ok=86400 * 30)
    if j:
        r = j[0]
        return {"id": r.get("icaoId") or r.get("faaId") or ident, "icao": r.get("icaoId") or "", "faa": r.get("faaId") or "",
                "iata": r.get("iataId") or "", "name": (r.get("name") or "").strip().title(), "city": "", "state": r.get("state") or "",
                "lat": r["lat"], "lon": r["lon"], "elev_ft": round((r.get("elev") or 0) * 3.28084)}
    return None

def wx_id(a):
    """Station id the Aviation Weather Center knows (ICAO). Lower-48 FAA ids map to K+id; others need an ICAO code."""
    if a.get("icao"):
        return a["icao"]
    f = a.get("faa") or ""
    if len(f) == 3 and f.isalpha() and a.get("state") not in ("AK", "HI", ""):
        return "K" + f
    return ""

# ------------------------------------------------------------------ geometry
def hav_nm(la1, lo1, la2, lo2):
    r = 3440.065
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1, math.sqrt(a)))

def bearing(la1, lo1, la2, lo2):
    p1, p2, dl = math.radians(la1), math.radians(la2), math.radians(lo2 - lo1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360

def gc_points(la1, lo1, la2, lo2, step_nm=10.0):
    d = hav_nm(la1, lo1, la2, lo2)
    n = max(1, int(math.ceil(d / step_nm)))
    p1, l1, p2, l2 = map(math.radians, (la1, lo1, la2, lo2))
    dd = d / 3440.065
    pts = []
    for i in range(n + 1):
        f = i / n
        if dd < 1e-9:
            pts.append((la1, lo1)); continue
        A, B = math.sin((1 - f) * dd) / math.sin(dd), math.sin(f * dd) / math.sin(dd)
        x = A * math.cos(p1) * math.cos(l1) + B * math.cos(p2) * math.cos(l2)
        y = A * math.cos(p1) * math.sin(l1) + B * math.cos(p2) * math.sin(l2)
        z = A * math.sin(p1) + B * math.sin(p2)
        pts.append((math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))))
    return pts

def compass16(b):
    return ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"][int((b + 11.25) % 360 // 22.5)]

def _pip(lat, lon, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        yi, xi = poly[i][0], poly[i][1]
        yj, xj = poly[j][0], poly[j][1]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside

def _seg_dist_nm(lat, lon, a, b):
    k = math.cos(math.radians(lat))
    ax, ay, bx, by = a[1] * k * 60, a[0] * 60, b[1] * k * 60, b[0] * 60
    px, py = lon * k * 60, lat * 60
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def near_poly(pts, poly, buf_nm):
    """True when any route point is inside the polygon or within buf_nm of its outline."""
    if len(poly) < 3:
        return False
    for la, lo in pts:
        if _pip(la, lo, poly):
            return True
    for la, lo in pts:
        for i in range(len(poly) - 1):
            if _seg_dist_nm(la, lo, poly[i], poly[i + 1]) <= buf_nm:
                return True
    return False

# ------------------------------------------------------------------ weather
def _awc_metar(ids):
    j = http_json(f"{AWC}/metar?ids={ids}&format=json&hours=6")
    return j

def metar_for(sid):
    j, age, stale = cached("metar:" + sid, TTL_WX, lambda: http_json(f"{AWC}/metar?ids={sid}&format=json&hours=6"))
    rows = [m for m in (j or []) if m.get("obsTime")]
    rows.sort(key=lambda m: m["obsTime"], reverse=True)
    views = [av._metar_view(m) for m in rows]
    return (views[0] if views else None), views[1:7]

def taf_for(sid, now):
    j, age, stale = cached("taf:" + sid, TTL_WX, lambda: http_json(f"{AWC}/taf?ids={sid}&format=json"))
    if not j:
        return None
    j = sorted(j, key=lambda x: x.get("issueTime") or "", reverse=True)
    t = j[0]
    periods = [av._taf_period(p, now) for p in (t.get("fcsts") or []) if p.get("timeFrom") and p.get("timeTo")]
    issued = av.parse_iso(t.get("issueTime"))
    vf, vt = av.from_epoch(t.get("validTimeFrom")), av.from_epoch(t.get("validTimeTo"))
    return {
        "raw": t.get("rawTAF"), "station": t.get("icaoId"),
        "issued": issued.isoformat() if issued else None, "issued_ak": av.fmt_time(issued) if issued else None,
        "valid_from": vf.isoformat() if vf else None, "valid_to": vt.isoformat() if vt else None,
        "valid_ak": (av.fmt_time(vf, zone=False) + " to " + av.fmt_time(vt)) if vf and vt else None,
        "summary": av.taf_summary(periods, vt, now),
        "periods": [{k: v for k, v in p.items() if not k.startswith("_")} for p in periods],
    }

def nearest_reporting(a, kind):
    """For airports without their own METAR/TAF: the nearest station that reports (within about 100 nm)."""
    dlat = 1.5
    dlon = min(8.0, 1.5 / max(0.2, math.cos(math.radians(a["lat"]))))
    bbox = f"{a['lat']-dlat:.2f},{a['lon']-dlon:.2f},{a['lat']+dlat:.2f},{a['lon']+dlon:.2f}"
    j, _, _ = cached(f"{kind}bbox:{bbox}", TTL_WX, lambda: http_json(f"{AWC}/{kind}?bbox={bbox}&format=json" + ("&hours=3" if kind == "metar" else "")))
    best = None
    for m in j or []:
        if m.get("lat") is None or m.get("lon") is None: continue
        d = hav_nm(a["lat"], a["lon"], float(m["lat"]), float(m["lon"]))
        if best is None or d < best[0]:
            best = (d, m.get("icaoId"), m.get("name"))
    if best and best[0] <= 100:
        return {"id": best[1], "name": best[2], "distance_nm": round(best[0], 1)}
    return None

def notams_for(a, now):
    ids = [x for x in (a.get("icao"), a.get("faa")) if x]
    if not ids:
        return {"ok": False, "reason": "no id", "count": None, "closures": 0, "nav_outages": 0, "upcoming": 0, "items": []}
    key = "notam:" + ids[0]
    def fetch():
        if not throttle_ok("freeflightmap", NOTAM_PER_MIN):
            return None
        for i in ids:
            r = sess().get(NOTAM_BASE + i + "/notams", timeout=20)
            if r.status_code == 200:
                j = r.json()
                if isinstance(j.get("notams"), list):
                    return j
            elif r.status_code == 404:
                continue
            else:
                return None
        return {"notams": [], "_none": True}
    j, age, stale = cached(key, TTL_NOTAM, fetch, stale_ok=3600 * 12)
    if j is None:
        return {"ok": False, "reason": "unavailable (rate limit or source down); try again in a minute", "count": None,
                "closures": 0, "nav_outages": 0, "upcoming": 0, "items": []}
    out = av.build_notams(j, now)
    ft = now - dt.timedelta(seconds=age or 0)
    out.update({"ok": True, "stale": bool(stale), "fetched": ft.isoformat(timespec="seconds"), "fetched_ak": av.fmt_time(ft),
                "source_updated": j.get("updated"), "no_data": bool(j.get("_none"))})
    return out

def nws_alerts(lat, lon, now):
    key = f"nws:{lat:.2f},{lon:.2f}"
    j, age, stale = cached(key, TTL_NWS, lambda: http_json(f"https://api.weather.gov/alerts/active?point={lat:.4f},{lon:.4f}"))
    if j is None:
        return {"ok": False, "items": []}
    items = []
    for f in j.get("features") or []:
        p = f.get("properties") or {}
        ends = av.parse_iso(p.get("ends") or p.get("expires"))
        items.append({"event": p.get("event"), "severity": p.get("severity"), "urgency": p.get("urgency"),
                      "headline": p.get("headline"), "area": p.get("areaDesc"),
                      "ends_ak": av.fmt_time(ends) if ends else None,
                      "description": (p.get("description") or "")[:600], "id": p.get("id")})
    rank = {"Extreme": 0, "Severe": 1, "Moderate": 2, "Minor": 3}
    items.sort(key=lambda x: rank.get(x["severity"], 4))
    return {"ok": True, "items": items}

def pireps_near(a, now, dist_nm=75, age_h=3):
    sid = wx_id(a)
    if not sid:
        near = [b for b in db() if b["icao"] and hav_nm(a["lat"], a["lon"], b["lat"], b["lon"]) < 40]
        near.sort(key=lambda b: hav_nm(a["lat"], a["lon"], b["lat"], b["lon"]))
        sid = near[0]["icao"] if near else ""
    if not sid:
        return []
    j, _, _ = cached(f"pirep:{sid}:{dist_nm}", TTL_WX, lambda: http_json(f"{AWC}/pirep?id={sid}&distance={dist_nm}&age={age_h}&format=json"))
    out, seen = [], set()
    for p in j or []:
        raw = (p.get("rawOb") or "").strip()
        if not raw or raw in seen: continue
        seen.add(raw)
        t = av.from_epoch(p.get("obsTime"))
        flags = []
        if p.get("pirepType") == "AIREP": flags.append("AIREP")
        if p.get("pirepType") == "PIREP" and re.search(r"\bUUA\b|\bUUA\b", raw): flags.append("URGENT")
        txt = raw.upper()
        if re.search(r"/TB[^/]*\b(MOD|SEV|EXTRM)", txt) or p.get("tbInt1") in ("MOD", "SEV", "MOD-SEV", "EXTM"): flags.append("TURB")
        if re.search(r"/IC[^/]*\b(MOD|SEV)", txt) or p.get("icgInt1") in ("MOD", "SEV", "LGT-MOD", "MOD-SEV"): flags.append("ICE")
        d = None
        if p.get("lat") is not None and p.get("lon") is not None:
            d = round(hav_nm(a["lat"], a["lon"], float(p["lat"]), float(p["lon"])))
        out.append({"raw": raw, "time_ak": av.fmt_time(t, day=False) if t else None, "t": t.isoformat() if t else None,
                    "distance_nm": d, "flags": flags, "type": p.get("pirepType") or "PIREP"})
    out.sort(key=lambda x: x["t"] or "", reverse=True)
    return out[:10]

# --- hazards (SIGMET, CWA, G-AIRMET, Alaska AIRMET regions)
def hazards(now):
    sig, _, _ = cached("airsigmet", TTL_HAZ, lambda: http_json(f"{AWC}/airsigmet?format=json"))
    cwa, _, _ = cached("cwa", TTL_HAZ, lambda: http_json(f"{AWC}/cwa?format=json"))
    gair, _, _ = cached("gairmet", TTL_HAZ, lambda: http_json(f"{AWC}/gairmet?format=json"))
    airm, _, _ = cached("airmet", TTL_HAZ, lambda: http_json(f"{AWC}/airmet?format=json"))
    return {"sigmet": sig, "cwa": cwa, "gairmet": gair, "airmet": airm}

def _poly(coords):
    out = []
    for c in coords or []:
        try: out.append((float(c["lat"]), float(c["lon"])))
        except Exception: pass
    return out

def _alt(lo, hi, unit=1):
    def f(x):
        return None if x is None else int(x)
    return f(lo), f(hi)

def hazards_along(pts, t0, t1, hz):
    """Hazards whose area is within 20 nm of the route (SIGMETs, CWAs, G-AIRMETs) valid during the flight."""
    out = []
    t0s, t1s = t0.timestamp(), t1.timestamp()
    for s in hz.get("sigmet") or []:
        if (s.get("validTimeTo") or 0) < t0s or (s.get("validTimeFrom") or 0) > t1s + 3600: continue
        if near_poly(pts, _poly(s.get("coords")), 20):
            out.append({"kind": "SIGMET", "level": "red", "title": f"SIGMET {s.get('seriesId') or ''}: {s.get('hazard') or ''}".strip(),
                        "text": (s.get("rawAirSigmet") or "").strip()[:700],
                        "valid_to_ak": av.fmt_time(av.from_epoch(s.get("validTimeTo"))) if s.get("validTimeTo") else None})
    for c in hz.get("cwa") or []:
        if (c.get("validTimeTo") or 0) < t0s or (c.get("validTimeFrom") or 0) > t1s + 3600: continue
        if near_poly(pts, _poly(c.get("coords")), 20):
            out.append({"kind": "CWA", "level": "yellow", "title": f"CWA {c.get('cwsu') or ''} {c.get('seriesId') or ''}: {c.get('hazard') or ''} {c.get('qualifier') or ''}".strip(),
                        "text": (c.get("rawText") or "").strip()[:700],
                        "valid_to_ak": av.fmt_time(av.from_epoch(c.get("validTimeTo"))) if c.get("validTimeTo") else None})
    seen = {}
    for g in hz.get("gairmet") or []:
        vt = av.parse_iso(g.get("validTime"))
        if not vt: continue
        # a G-AIRMET snapshot is valid for about 3 hours around its valid time
        if vt.timestamp() + 3 * 3600 < t0s or vt.timestamp() - 3 * 3600 > t1s: continue
        if g.get("hazard", "").startswith(("FZLVL", "M_FZLVL")): continue
        if not near_poly(pts, _poly(g.get("coords")), 10): continue
        key = (g.get("hazard"), g.get("tag"), g.get("severity"))
        if key in seen: continue
        seen[key] = 1
        sev = (g.get("severity") or "").upper()
        name = {"TURB-LO": "Turbulence (low levels)", "TURB-HI": "Turbulence (high levels)", "ICE": "Icing", "IFR": "IFR conditions",
                "MT_OBSC": "Mountain obscuration", "LLWS": "Low-level wind shear", "SFC_WND": "Strong surface winds"}.get(g.get("hazard"), g.get("hazard"))
        out.append({"kind": "G-AIRMET", "level": "yellow", "title": f"G-AIRMET {g.get('product') or ''}: {name}" + (f" ({sev})" if sev else ""),
                    "text": f"Base {g.get('base') or 'SFC'}, top {g.get('top') or '—'} (hundreds of ft MSL){'; due to ' + g['due_to'] if g.get('due_to') else ''}. Valid about {av.fmt_time(vt, zone=True)}."})
    return out

def alaska_airmets(hz, t0, t1):
    """The Aviation Weather Center feed lists Alaska AIRMETs without outlines, so we can only say they are active."""
    items = []
    for a in hz.get("airmet") or []:
        if a.get("region") != "AK": continue
        if (a.get("validTimeTo") or 0) < t0.timestamp() or (a.get("validTimeFrom") or 0) > t1.timestamp(): continue
        items.append(a.get("hazard") or "")
    items = sorted(set(i for i in items if i))
    return items

def in_alaska(lat, lon):
    return lat > 51 and (lon < -129.5 or lon > 170)


def _tfr_point(a, now):
    try:
        tfrs, ok = tfr_mod.load_all()
        if not ok:
            return {"ok": False, "items": []}
        return {"ok": True, "items": tfr_mod.near_point(a["lat"], a["lon"], now, now + dt.timedelta(hours=6), 30.0, tfrs)}
    except Exception:
        return {"ok": False, "items": []}

# ------------------------------------------------------------------ airport view
def airport_wx(ident, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    a = find_airport(ident)
    if not a:
        return {"ok": False, "error": "Airport not found. Try an ICAO or FAA id (PAFA, FAI, 2AK), or part of the name."}
    sid = wx_id(a)
    m, recent = (None, [])
    t = None
    note_m = note_t = None
    if sid:
        m, recent = metar_for(sid)
        t = taf_for(sid, now)
    if m is None:
        nr = nearest_reporting(a, "metar")
        if nr:
            m, recent = metar_for(nr["id"])
            note_m = nr
    if t is None:
        nt = nearest_reporting(a, "taf")
        if nt:
            t = taf_for(nt["id"], now)
            note_t = nt
    age = None
    if m and m.get("time"):
        age = int((now - av.parse_iso(m["time"])).total_seconds() / 60)
    cat = (m or {}).get("category")
    hz = hazards(now)
    pts = [(a["lat"], a["lon"])]
    haz = hazards_along(pts, now, now + dt.timedelta(hours=2), hz)
    ak = alaska_airmets(hz, now, now + dt.timedelta(hours=2)) if in_alaska(a["lat"], a["lon"]) else []
    return {
        "ok": True, "airport": a, "updated": now.isoformat(timespec="seconds"), "updated_ak": av.fmt_time(now),
        "category": cat, "category_name": av.CAT_NAMES.get(cat, ""), "metar": m, "metar_age_min": age, "recent": recent,
        "metar_from": note_m, "taf": t, "taf_from": note_t, "notams": notams_for(a, now), "pireps": pireps_near(a, now),
        "nws": nws_alerts(a["lat"], a["lon"], now), "hazards": haz, "alaska_airmets": ak,
        "tfrs": _tfr_point(a, now),
        "disclaimer": DISCLAIMER,
    }

# ------------------------------------------------------------------ flight plan
def parse_point(tok):
    tok = (tok or "").strip()
    m = re.match(r"^(-?\d{1,2}(?:\.\d+)?)\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)$", tok)
    if m:
        la, lo = float(m.group(1)), float(m.group(2))
        if abs(la) <= 90 and abs(lo) <= 180:
            return {"id": "", "name": f"{la:.3f}, {lo:.3f}", "lat": la, "lon": lo, "icao": "", "faa": "", "iata": "", "state": "", "city": "", "elev_ft": None, "fix": True}
    return None

def resolve(tok):
    p = parse_point(tok)
    if p: return p
    a = find_airport(tok)
    if a: return a
    s = search(tok, 1)
    return s[0] if s and len(tok) > 3 else None

def taf_at(taf, when):
    """TAF conditions applicable at `when` (UTC datetime): the governing base period plus any TEMPO/PROB periods overlapping it."""
    if not taf:
        return None
    ps = taf.get("periods") or []
    vf, vt = av.parse_iso(taf.get("valid_from")), av.parse_iso(taf.get("valid_to"))
    if not ps or not vf or not vt:
        return None
    if when < vf - dt.timedelta(minutes=30) or when > vt:
        return {"covered": False, "note": "Outside the TAF's valid period (" + (taf.get("valid_ak") or "") + ")."}
    base, extra = None, []
    for p in ps:
        f, t = av.parse_iso(p["from"]), av.parse_iso(p["to"])
        if f <= when < t:
            if p["kind"] in ("INIT", "FM", "BECMG"):
                if base is None or f >= av.parse_iso(base["from"]): base = p
            else:
                extra.append(p)
    if base is None and ps:
        base = ps[0] if when <= av.parse_iso(ps[0]["from"]) else None
    worst = base["category"] if base else None
    for p in extra:
        if worst is None or ORDER.index(p["category"]) > ORDER.index(worst): worst = p["category"]
    return {"covered": True, "base": base, "extra": extra, "worst_category": worst}

def _gust_level(m):
    if not m: return None, None
    w = m.get("wind") or ""
    mm = re.search(r"gusting (\d+)", w) or re.search(r"G(\d+)", w)
    mw = re.search(r"(\d+) kt", w)
    g = int(mm.group(1)) if mm else (int(mw.group(1)) if mw else 0)
    return g, w

def end_summary(label, a, when, now):
    sid = wx_id(a)
    m, recent = (None, [])
    t = None
    notes = []
    if sid:
        m, recent = metar_for(sid); t = taf_for(sid, now)
    if m is None:
        nr = nearest_reporting(a, "metar")
        if nr:
            m, recent = metar_for(nr["id"]); notes.append(f"No METAR at this airport; using {nr['id']} ({nr['distance_nm']} nm away).")
    if t is None:
        nt = nearest_reporting(a, "taf")
        if nt:
            t = taf_for(nt["id"], now); notes.append(f"No TAF at this airport; using {nt['id']} ({nt['distance_nm']} nm away).")
    n = notams_for(a, now)
    nws = nws_alerts(a["lat"], a["lon"], now)
    tf = taf_at(t, when)
    levels = []   # (level, text)
    cat = (m or {}).get("category")
    if m is None:
        levels.append(("yellow", "No current METAR found"))
    elif cat in ("IFR", "LIFR"):
        levels.append(("red", f"{cat} conditions reported now"))
    elif cat == "MVFR":
        levels.append(("yellow", "Marginal VFR conditions reported now"))
    g, w = _gust_level(m)
    if g and g >= 35: levels.append(("red", f"Strong winds reported now ({w})"))
    elif g and g >= 25: levels.append(("yellow", f"Windy now ({w})"))
    if tf and tf.get("covered") and tf.get("worst_category"):
        wc = tf["worst_category"]
        if wc in ("IFR", "LIFR"): levels.append(("red", f"TAF forecasts {wc} at the time of {label.lower()}"))
        elif wc == "MVFR": levels.append(("yellow", f"TAF forecasts Marginal VFR at the time of {label.lower()}"))
    elif t and tf and not tf.get("covered"):
        levels.append(("yellow", "Time is outside the TAF's valid period"))
    elif t is None:
        levels.append(("yellow", "No TAF available"))
    if n.get("ok"):
        act = [i for i in n.get("items", []) if i.get("flag") == "closure" and not i.get("upcoming")]
        ad = [i for i in act if i.get("category") == "Aerodrome" or re.search(r"\b(AD AP CLSD|AD CLSD|AIRPORT CLOSED|AP CLSD)\b", (i.get("text") or "").upper())]
        if ad: levels.append(("red", "Airport closure NOTAM (check the details)"))
        rest = len(act) - len(ad)
        if rest > 0: levels.append(("yellow", f"{rest} runway/taxiway closure NOTAM{'s' if rest > 1 else ''}"))
        if n["nav_outages"]: levels.append(("yellow", f"{n['nav_outages']} nav/equipment outage NOTAM{'s' if n['nav_outages'] > 1 else ''}"))
    else:
        levels.append(("yellow", "NOTAMs unavailable; check the FAA NOTAM Search"))
    for x in nws.get("items", []):
        ev = x["event"] or "NWS alert"
        if x["severity"] in ("Extreme", "Severe") or re.search(r"Warning", ev): levels.append(("red", ev))
        else: levels.append(("yellow", ev))
    top = "green"
    for l, _ in levels:
        if l == "red": top = "red"
        elif l == "yellow" and top != "red": top = "yellow"
    return {"label": label, "airport": a, "when": when.isoformat(), "when_ak": av.fmt_time(when), "level": top, "reasons": [{"level": l, "text": t_} for l, t_ in levels],
            "category": cat, "metar": m, "taf": t, "taf_at": tf, "notams": n, "nws": nws, "notes": notes}

def plan(req, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    pts_in = []
    o = resolve(req.get("from")); d = resolve(req.get("to"))
    if not o: return {"ok": False, "error": f"Origin not found: {str(req.get('from'))[:30]}"}
    if not d: return {"ok": False, "error": f"Destination not found: {str(req.get('to'))[:30]}"}
    wps = []
    for tok in (req.get("via") or [])[:6]:
        p = resolve(tok)
        if not p: return {"ok": False, "error": f"Waypoint not found: {str(tok)[:30]}"}
        wps.append(p)
    route = [o] + wps + [d]
    dep = now
    if req.get("depart"):
        try:
            dep = dt.datetime.fromtimestamp(float(req["depart"]), dt.timezone.utc)
        except Exception:
            dep = now
    if dep < now - dt.timedelta(hours=1): dep = now
    if dep > now + dt.timedelta(days=10): return {"ok": False, "error": "Departure time is more than 10 days out; forecasts don't reach that far."}
    spd = None
    try:
        spd = float(req.get("speed")) if req.get("speed") not in (None, "") else None
    except Exception:
        spd = None
    if spd is not None and not (30 <= spd <= 700): spd = None
    legs, total = [], 0.0
    allpts = []
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        dist = hav_nm(a["lat"], a["lon"], b["lat"], b["lon"])
        brg = bearing(a["lat"], a["lon"], b["lat"], b["lon"])
        legs.append({"from": a.get("id") or a["name"], "to": b.get("id") or b["name"], "distance_nm": round(dist, 1), "bearing": round(brg), "compass": compass16(brg)})
        total += dist
        allpts += gc_points(a["lat"], a["lon"], b["lat"], b["lon"])
    ete_min = round(total / spd * 60) if spd else None
    eta = dep + dt.timedelta(minutes=ete_min) if ete_min is not None else dep + dt.timedelta(hours=max(1, math.ceil(total / 120)))
    arr_when = dep + dt.timedelta(minutes=ete_min) if ete_min is not None else dep
    ends = [end_summary("Departure", o, dep, now), end_summary("Arrival", d, arr_when, now)]
    hz = hazards(now)
    along = hazards_along(allpts, dep, eta, hz)
    ak = alaska_airmets(hz, dep, eta) if any(in_alaska(p["lat"], p["lon"]) for p in route) else []
    # overall
    reasons = []
    for e in ends:
        for r in e["reasons"]:
            reasons.append({"level": r["level"], "text": f"{e['airport'].get('id') or e['airport']['name']} ({e['label'].lower()}): {r['text']}"})
    for h in along:
        reasons.append({"level": h["level"], "text": h["title"] + " near the route"})
    try:
        tfr_res = tfr_mod.along_route(allpts, [("the origin", o), ("the destination", d)], dep, eta + dt.timedelta(hours=1))
    except Exception:
        tfr_res = {"ok": False, "items": [], "unmapped": []}
    for t in tfr_res.get("items", []):
        reasons.append({"level": t["level"], "text": f"TFR {t['id']} ({t['type']}{', upcoming' if t['status'] == 'upcoming' else ''}): {t['where']}"})
    if not tfr_res.get("ok"):
        reasons.append({"level": "yellow", "text": "TFR data unavailable right now; check tfr.faa.gov"})
    if ak:
        reasons.append({"level": "yellow", "text": "Alaska AIRMETs active in the region (" + ", ".join(ak) + "); areas not available here, check AAWU"})
    top = "green"
    for r in reasons:
        if r["level"] == "red": top = "red"
        elif r["level"] == "yellow" and top != "red": top = "yellow"
    headline = {"green": "No significant issues found in the data checked", "yellow": "Caution: review the items below", "red": "Significant weather or airport issues found"}[top]
    brg_total = bearing(o["lat"], o["lon"], d["lat"], d["lon"])
    return {
        "ok": True, "updated": now.isoformat(timespec="seconds"), "updated_ak": av.fmt_time(now),
        "route": [{"id": p.get("id") or "", "name": p["name"] if p.get("fix") else (p.get("name") or ""), "lat": p["lat"], "lon": p["lon"], "fix": bool(p.get("fix"))} for p in route],
        "path": [[round(la, 4), round(lo, 4)] for la, lo in allpts],
        "legs": legs, "distance_nm": round(total, 1), "distance_sm": round(total * 1.15078, 1), "distance_km": round(total * 1.852, 1),
        "bearing": round(brg_total), "compass": compass16(brg_total),
        "speed_kt": spd, "ete_min": ete_min, "depart": dep.isoformat(timespec="minutes"), "depart_ak": av.fmt_time(dep),
        "arrive": arr_when.isoformat(timespec="minutes") if ete_min is not None else None,
        "arrive_ak": av.fmt_time(arr_when) if ete_min is not None else None,
        "overall": {"level": top, "headline": headline, "reasons": reasons},
        "ends": ends, "along": along, "alaska_airmets": ak, "tfrs": tfr_res,
        "disclaimer": DISCLAIMER,
    }

def main():
    try:
        req = json.loads(sys.argv[1])
        act = req.get("a")
        if act == "search":
            out = {"ok": True, "results": search(req.get("q"))}
        elif act == "wx":
            out = airport_wx(req.get("id"))
        elif act == "plan":
            out = plan(req)
        elif act == "ids":
            out = {"ok": True, "results": [x for x in (find_airport(i) for i in (req.get("ids") or [])[:12]) if x]}
        else:
            out = {"ok": False, "error": "unknown action"}
    except Exception as e:
        out = {"ok": False, "error": "Lookup failed: " + type(e).__name__}
    json.dump(out, sys.stdout, separators=(",", ":"), default=str)

if __name__ == "__main__":
    main()
