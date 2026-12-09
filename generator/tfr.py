"""Temporary Flight Restrictions from the FAA TFR site (tfr.faa.gov), cached on disk (v1.3.11).

  list     https://tfr.faa.gov/tfrapi/exportTfrList          (JSON: notam_id, type, state, description)
  detail   https://tfr.faa.gov/download/detail_<a>_<b>.xml   (per-TFR XNOTAM: areas, altitudes, schedules, polygons)
The list is refreshed every 10 minutes; each TFR's detail is cached for 6 hours. Requests are sequential with a
short pause and a descriptive User-Agent. Informational only; TFR data can lag, always check official sources.
"""
import datetime as dt, hashlib, json, math, os, re, time
import xml.etree.ElementTree as ET
import requests

STATE = os.environ.get("FBXW_BASE", "/opt/fbx-weather") + "/state"
CACHE = os.path.join(STATE, "avcache")
UA = "AKAdventureWeather/1.1 (+https://akadventure.net/fairbanks-weather/)"
LIST_URL = "https://tfr.faa.gov/tfrapi/exportTfrList"
DETAIL_URL = "https://tfr.faa.gov/download/detail_{a}_{b}.xml"
TTL_LIST, TTL_DETAIL = 600, 6 * 3600
NM_PER_DEG = 60.0

_sess = None
def sess():
    global _sess
    if _sess is None:
        _sess = requests.Session(); _sess.headers["User-Agent"] = UA
    return _sess

def _path(key):
    return os.path.join(CACHE, "tfr-" + hashlib.sha1(key.encode()).hexdigest()[:20] + ".json")

def _cached(key, ttl, fetch, stale_ok=6 * 3600):
    os.makedirs(CACHE, exist_ok=True)
    p = _path(key)
    def read():
        try:
            d = json.load(open(p)); return d["v"], time.time() - d["t"]
        except Exception:
            return None, None
    v, age = read()
    if v is not None and age < ttl:
        return v
    nv = None
    try:
        nv = fetch()
    except Exception:
        nv = None
    if nv is not None:
        tmp = p + ".tmp"
        json.dump({"t": time.time(), "v": nv}, open(tmp, "w"))
        os.replace(tmp, p)
        return nv
    if v is not None and age < stale_ok:
        return v
    return None

def _get(url, timeout=25):
    r = sess().get(url, timeout=timeout)
    return r.text if r.status_code == 200 else None

# ------------------------------------------------------------------ parsing
def _coord(s, is_lat):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*([NSEW])\s*$", s or "")
    if not m:
        return None
    v = float(m.group(1))
    return -v if m.group(2) in ("S", "W") else v

def _utc(s):
    try:
        return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None

def _alt(val, ref, uom):
    """'1500 ft AGL', 'FL430', 'SFC'."""
    try:
        v = float(val)
    except Exception:
        return None
    ref = (ref or "").upper(); uom = (uom or "FT").upper()
    if v == 0 and ref == "HEI":
        return "SFC"
    if uom == "FL" or (ref == "ALT" and v < 1000 and uom != "FT"):
        return f"FL{int(v):03d}"
    n = f"{int(v):,}"
    return f"{n} ft {'AGL' if ref == 'HEI' else 'MSL'}" if ref in ("HEI", "ALT") else f"{n} ft"

def parse_detail(xml_text, meta):
    r = ET.fromstring(xml_text)
    out = {"id": meta.get("notam_id"), "type": (meta.get("type") or "").strip(), "state": meta.get("state"),
           "facility": meta.get("facility"), "description": (meta.get("description") or "").strip()}
    raw = r.findtext(".//txtDescrTraditional") or ""
    out["notam_text"] = re.sub(r"\s+", " ", raw).strip()[:1800]
    cfr = r.findtext(".//TfrNot/codeType")
    if cfr:
        out["cfr"] = "14 CFR " + cfr.strip()
    areas = []
    for g in r.findall(".//TFRAreaGroup"):
        a = g.find("aseTFRArea")
        if a is None:
            continue
        lo = _alt(a.findtext("valDistVerLower"), a.findtext("codeDistVerLower"), a.findtext("uomDistVerLower"))
        hi = _alt(a.findtext("valDistVerUpper"), a.findtext("codeDistVerUpper"), a.findtext("uomDistVerUpper"))
        sched = [(_utc(s.findtext("dateEffective")), _utc(s.findtext("dateExpire"))) for s in a.iter("ScheduleGroup")]
        if not sched:
            sched = [(_utc(r.findtext(".//Not/dateEffective")), _utc(r.findtext(".//Not/dateExpire")))]
        polys = []
        m = g.find("abdMergedArea")
        if m is not None:
            pts = []
            for av in m.findall("Avx"):
                la, lo_ = _coord(av.findtext("geoLat"), True), _coord(av.findtext("geoLong"), False)
                if la is not None and lo_ is not None:
                    pts.append([round(la, 4), round(lo_, 4)])
            if len(pts) >= 3:
                polys.append(pts)
        areas.append({"name": (a.findtext("txtName") or "").strip(), "lower": lo, "upper": hi,
                      "windows": [[x.isoformat() if x else None, y.isoformat() if y else None] for x, y in sched],
                      "polys": polys})
    out["areas"] = areas
    out["has_geometry"] = any(a["polys"] for a in areas)
    return out

def load_all():
    """All TFRs in the FAA list with parsed details. Returns (list, ok)."""
    lst = _cached("list", TTL_LIST, lambda: json.loads(_get(LIST_URL) or "null"))
    if not isinstance(lst, list):
        return [], False
    out = []
    for meta in lst:
        nid = meta.get("notam_id") or ""
        if not re.match(r"^\d+/\d+$", nid):
            continue
        a, b = nid.split("/")
        def fetch(a=a, b=b, meta=meta):
            x = _get(DETAIL_URL.format(a=a, b=b))
            time.sleep(0.25)
            return parse_detail(x, meta) if x else None
        d = _cached("detail:" + nid, TTL_DETAIL, fetch, stale_ok=3 * 24 * 3600)
        if d:
            out.append(d)
    return out, True

# ------------------------------------------------------------------ geometry
def hav_nm(la1, lo1, la2, lo2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 3440.065 * math.asin(min(1, math.sqrt(a)))

def _pip(lat, lon, poly):
    inside, j = False, len(poly) - 1
    for i in range(len(poly)):
        yi, xi = poly[i]; yj, xj = poly[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside

def _seg_nm(lat, lon, a, b):
    k = math.cos(math.radians(lat))
    ax, ay, bx, by = a[1] * k * NM_PER_DEG, a[0] * NM_PER_DEG, b[1] * k * NM_PER_DEG, b[0] * NM_PER_DEG
    px, py = lon * k * NM_PER_DEG, lat * NM_PER_DEG
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def dist_to_poly_nm(lat, lon, poly):
    if _pip(lat, lon, poly):
        return 0.0
    return min(_seg_nm(lat, lon, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))

def route_dist_nm(pts, polys):
    best = None
    for poly in polys:
        for la, lo in pts:
            d = dist_to_poly_nm(la, lo, poly)
            if best is None or d < best:
                best = d
            if best == 0:
                return 0.0
    return best

# ------------------------------------------------------------------ selection
def _windows(t):
    ws = []
    for a in t.get("areas", []):
        for w in a.get("windows", []):
            f = dt.datetime.fromisoformat(w[0]) if w[0] else None
            e = dt.datetime.fromisoformat(w[1]) if w[1] else None
            ws.append((f, e))
    return ws

def status_in(t, t0, t1):
    """'active' if any window overlaps [t0,t1]; 'upcoming' if a window starts within 48 h after t1; else None."""
    up = None
    for f, e in _windows(t):
        if (f is None or f <= t1) and (e is None or e >= t0):
            return "active"
        if f is not None and t1 < f <= t1 + dt.timedelta(hours=48):
            up = "upcoming"
    return up

TYPE_LEVEL = {"VIP": "red", "SECURITY": "red", "HAZARDS": "red", "SPACE OPERATIONS": "red"}

def summarize(t, status, where, dist=None):
    areas = t.get("areas", [])
    alts = []
    for a in areas:
        s = " – ".join(x for x in (a.get("lower"), a.get("upper")) if x)
        if s and s not in alts:
            alts.append(s)
    wins = []
    for f, e in _windows(t):
        wins.append((f, e))
    f0 = min((f for f, _ in wins if f), default=None)
    e0 = max((e for _, e in wins if e), default=None)
    typ = t.get("type") or "TFR"
    lvl = "yellow" if status == "upcoming" else TYPE_LEVEL.get(typ.upper(), "yellow")
    polys = [p for a in areas for p in a.get("polys", [])]
    return {
        "id": t.get("id"), "type": typ, "cfr": t.get("cfr"), "status": status, "level": lvl, "where": where,
        "distance_nm": None if dist is None else round(dist, 1),
        "area": t.get("description") or "", "altitudes": "; ".join(alts[:4]),
        "effective": f0.isoformat() if f0 else None, "expires": e0.isoformat() if e0 else None,
        "effective_ak": _ak(f0), "expires_ak": _ak(e0),
        "text": (t.get("notam_text") or "")[:900],
        "has_geometry": bool(polys), "polys": polys[:6],
        "url": f"https://tfr.faa.gov/tfr3/?page=detail_{t.get('id','').replace('/', '_')}",
    }

def _ak(t):
    if not t:
        return None
    from zoneinfo import ZoneInfo
    a = t.astimezone(ZoneInfo("America/Anchorage"))
    return a.strftime("%a %b %-d, %-I:%M %p ") + (a.tzname() or "AKST")

def near_point(lat, lon, t0, t1, radius_nm=30.0, tfrs=None):
    if tfrs is None:
        tfrs, ok = load_all()
    res = []
    for t in tfrs:
        st = status_in(t, t0, t1)
        if not st:
            continue
        polys = [p for a in t.get("areas", []) for p in a.get("polys", [])]
        if not polys:
            continue
        d = min(dist_to_poly_nm(lat, lon, p) for p in polys)
        if d <= radius_nm:
            res.append(summarize(t, st, "covers this airport" if d == 0 else f"{d:.0f} nm away", d))
    res.sort(key=lambda x: (x["status"] != "active", x["distance_nm"] or 0))
    return res

def along_route(pts, ends, t0, t1, corridor_nm=20.0, end_radius_nm=30.0):
    """TFRs at the origin/destination (within 30 nm) or within 20 nm of the route, active or starting within 48 h."""
    tfrs, ok = load_all()
    if not ok:
        return {"ok": False, "items": [], "unmapped": []}
    found, unmapped = {}, []
    for t in tfrs:
        st = status_in(t, t0, t1)
        if not st:
            continue
        polys = [p for a in t.get("areas", []) for p in a.get("polys", [])]
        if not polys:
            unmapped.append({"id": t.get("id"), "type": t.get("type"), "area": t.get("description")})
            continue
        wheres = []
        for label, e in ends:
            d = min(dist_to_poly_nm(e["lat"], e["lon"], p) for p in polys)
            if d <= end_radius_nm:
                wheres.append(("covers " if d == 0 else f"{d:.0f} nm from ") + label)
        d_route = route_dist_nm(pts, polys)
        if d_route is not None and d_route <= corridor_nm:
            wheres.append("along the route" if d_route > 0 else "crosses the route")
        if wheres:
            s = summarize(t, st, "; ".join(dict.fromkeys(wheres)), d_route)
            found[t.get("id")] = s
    items = sorted(found.values(), key=lambda x: (x["status"] != "active", x["level"] != "red"))
    return {"ok": True, "items": items, "unmapped": unmapped[:10], "total_listed": len(tfrs)}
