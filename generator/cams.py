"""Fetch public Fairbanks-area webcam stills into the site cams/ folder (cron, not per-view hotlink).
Only government/university cameras whose imagery is published for public viewing.
explore.org and similar live-video hosts are linked, not copied.
"""
import io, os, time, datetime as dt
from urllib.parse import urlparse

CAM_UA = "AKAdventureWeather/1.1 (+https://akadventure.net/fairbanks-weather/)"

# FAA WeatherCams (public supplementary product). Images are not for regulatory use.
FAA_SITES = [
    {"site_id": 1085, "site": "Fairbanks Intl", "page": "https://weathercams.faa.gov/"},
    {"site_id": 1003, "site": "Eielson", "page": "https://weathercams.faa.gov/"},
]
# Prefer a short set of useful views (page stays light).
FAA_KEEP = {
    1085: ["NorthEast", "SouthWest"],
    1003: ["South", "West"],
}

GI_POKER = {
    "id": "poker-flat",
    "title": "Poker Flat all-sky camera",
    "credit": "UAF Geophysical Institute",
    "page": "https://allsky.gi.alaska.edu/",
    "src": "https://optics.gi.alaska.edu/realtime/latest/pkr_latest_rgb.jpg",
    "note": "Looks straight up from Poker Flat Research Range, about 30 miles north of Fairbanks. The camera runs when the sky is dark.",
}

# Link-only (no still cache): terms call for visiting or embedding the official player.
LINK_CAMS = [
    {
        "id": "explore-aurora",
        "title": "Fairbanks aurora cam",
        "credit": "explore.org",
        "page": "https://explore.org/livecams/aurora-borealis-northern-lights/fairbanks-northern-lights",
        "kind": "live-video",
        "note": "Live video on explore.org. Open their player for the stream; we do not copy those frames.",
    },
    {
        "id": "dot-511",
        "title": "Greater Fairbanks road cameras",
        "credit": "Alaska DOT&PF 511",
        "page": "https://roadweather.alaska.gov/areas/7/cameras",
        "kind": "link",
        "note": "Public stills of area highways and streets on Alaska 511 / Road Weather.",
    },
]


def _session(refresh_mod):
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = CAM_UA
    return s


def _write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def _shrink_jpeg(data, max_w=960, quality=80):
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        im = im.convert("RGB")
        if im.width > max_w:
            h = int(im.height * (max_w / im.width))
            im = im.resize((max_w, h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue()
    except Exception:
        return data


def _get(s, url, headers=None, timeout=25):
    h = {"Accept": "*/*"}
    if headers:
        h.update(headers)
    try:
        r = s.get(url, headers=h, timeout=timeout)
        if r.status_code == 200 and r.content:
            return r
    except Exception:
        return None
    return None


def _faa_cams(s, log=None):
    out = []
    for site in FAA_SITES:
        sid = site["site_id"]
        j = None
        try:
            r = s.get(
                f"https://weathercams.faa.gov/api/summary?siteId={sid}&related=true",
                headers={"Accept": "application/json", "Referer": "https://weathercams.faa.gov/"},
                timeout=25,
            )
            if r.status_code == 200:
                j = r.json()
        except Exception as e:
            if log:
                log("FAA summary", sid, repr(e))
        payload = (j or {}).get("payload") or {}
        site_obj = payload.get("site") or {}
        cams = site_obj.get("cameras") or payload.get("cameras") or []
        keep = FAA_KEEP.get(sid) or []
        for cam in cams:
            direction = cam.get("cameraDirection") or "View"
            if keep and direction not in keep:
                continue
            imgs = cam.get("currentImages") or []
            if not imgs:
                continue
            img = imgs[0]
            uri = img.get("imageUri")
            if not uri:
                continue
            out.append({
                "id": f"faa-{sid}-{cam.get('cameraId')}",
                "title": f"{site['site']}, looking {direction.lower()}",
                "credit": "FAA WeatherCams",
                "page": site["page"],
                "src": uri,
                "taken": img.get("imageDatetime"),
                "note": "Supplementary situational-awareness images; not for determining flight weather minimums.",
            })
    return out


def fetch_cams(out_dir, log=None):
    """Download stills into out_dir/cams and return metadata for data.json / the page."""
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = CAM_UA
    cam_dir = os.path.join(out_dir, "cams")
    os.makedirs(cam_dir, exist_ok=True)
    items = _faa_cams(s, log=log)
    items.append(dict(GI_POKER))
    results = []
    for cam in items:
        cid = cam["id"]
        dest = os.path.join(cam_dir, f"{cid}.jpg")
        rec = {
            "id": cid,
            "title": cam["title"],
            "credit": cam["credit"],
            "page": cam["page"],
            "kind": "still",
            "note": cam.get("note"),
            "local": f"cams/{cid}.jpg",
        }
        r = _get(s, cam["src"], headers={"Referer": cam["page"]})
        if r is not None and (r.headers.get("Content-Type") or "").startswith("image"):
            try:
                _write_bytes(dest, _shrink_jpeg(r.content))
                rec["ok"] = True
                rec["bytes"] = os.path.getsize(dest)
                rec["fetched"] = dt.datetime.now(dt.timezone.utc).isoformat()
                rec["taken"] = cam.get("taken") or r.headers.get("Last-Modified")
            except Exception as e:
                if log:
                    log("cam write", cid, repr(e))
        if not rec.get("ok"):
            if os.path.exists(dest):
                rec["ok"] = True
                rec["stale"] = True
                rec["bytes"] = os.path.getsize(dest)
                rec["fetched"] = dt.datetime.fromtimestamp(os.path.getmtime(dest), dt.timezone.utc).isoformat()
            else:
                rec["ok"] = False
        results.append(rec)
    results.extend(LINK_CAMS)
    return results
