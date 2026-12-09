"""Fairbanks-area communities: nearest live observing station + NWS point forecast."""
import math

# Official community points (NWS relativeLocation city centers).
COMMUNITIES = [
    {"id": "goldstream", "name": "Goldstream", "lat": 64.9410, "lon": -147.8500, "elev_ft": 1143,
     "home": ["D1454"]},
    # elev_ft: ground elevation at the point (USGS 3DEP via the National Map elevation service), used to ignore ridge stations
    {"id": "fox", "name": "Fox", "lat": 64.9581, "lon": -147.6183, "elev_ft": 759, "home": []},
    {"id": "ester", "name": "Ester", "lat": 64.8472, "lon": -148.0142, "elev_ft": 721, "home": []},
    {"id": "salcha", "name": "Salcha", "lat": 64.5231, "lon": -146.9525, "elev_ft": 717, "home": ["SALA2"]},
    {"id": "two-rivers", "name": "Two Rivers", "lat": 64.8720, "lon": -147.0380, "elev_ft": 733, "home": []},
    {"id": "chena-hot-springs-rd", "name": "Chena Hot Springs Rd", "lat": 64.9270, "lon": -147.2200, "elev_ft": 567, "home": []},
    {"id": "chena-ridge", "name": "Chena Ridge", "lat": 64.8000, "lon": -148.0600, "elev_ft": 942, "home": []},
    {"id": "harding-lake", "name": "Harding Lake", "lat": 64.4158, "lon": -146.8761, "elev_ft": 715, "home": []},
]


def hav_mi(lat1, lon1, lat2, lon2):
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(a))


def _bearing_word(lat1, lon1, lat2, lon2):
    """Direction of the station from the community."""
    dlon = math.radians(lon2 - lon1)
    y = math.sin(dlon) * math.cos(math.radians(lat2))
    x = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - math.sin(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.cos(dlon)
    deg = (math.degrees(math.atan2(y, x)) + 360) % 360
    dirs = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
    return dirs[int((deg + 22.5) // 45) % 8]


def attach_stations(stations):
    """For each community, name the nearest live station (never silently relabel it)."""
    live = [s for s in stations if s.get("temp_f") is not None and s.get("lat") is not None]
    out = []
    for c in COMMUNITIES:
        rec = {"id": c["id"], "name": c["name"], "lat": c["lat"], "lon": c["lon"]}
        home_live = [s for s in live if s["id"] in c["home"] and hav_mi(c["lat"], c["lon"], s["lat"], s["lon"]) <= 8]
        if home_live:
            s = min(home_live, key=lambda x: hav_mi(c["lat"], c["lon"], x["lat"], x["lon"]))
            rec["station"] = _station_ref(c, s, local=True)
        else:
            rec["no_local_station"] = True
            if c["id"] == "salcha":
                rec["no_local_reason"] = (
                    "The Salcha River gauge (SALA2), 3.6 miles south of town, is not reporting air temperature."
                )
            if live:
                s = min(live, key=lambda x: hav_mi(c["lat"], c["lon"], x["lat"], x["lon"]))
                rec["station"] = _station_ref(c, s, local=False)
            else:
                rec["station"] = None
        # Useful extra for Fox: ridge station often much warmer in an inversion.
        if c["id"] == "fox":
            ridge = next((s for s in live if s["id"] == "CLRA2"), None)
            if ridge:
                rec["also"] = _station_ref(c, ridge, local=False)
                rec["also"]["role"] = "nearby ridge"
        out.append(rec)
    return out


def _station_ref(c, s, local):
    d = round(hav_mi(c["lat"], c["lon"], s["lat"], s["lon"]), 1)
    return {
        "id": s["id"],
        "name": s["name"],
        "temp_f": s["temp_f"],
        "time": s["time"],
        "elev_ft": s.get("elev_ft"),
        "distance_mi": d,
        "direction": _bearing_word(c["lat"], c["lon"], s["lat"], s["lon"]),
        "local": local,
    }


def fetch_forecasts(jget, log=None):
    """NWS point forecast for each community (first few periods)."""
    out = {}
    for c in COMMUNITIES:
        pts = jget(f"https://api.weather.gov/points/{c['lat']:.4f},{c['lon']:.4f}")
        props = (pts or {}).get("properties") or {}
        furl = props.get("forecast")
        fc = jget(furl) if furl else None
        periods = ((fc or {}).get("properties") or {}).get("periods") or []
        rows = []
        for p in periods[:4]:
            rows.append({
                "name": p.get("name"),
                "temp_f": p.get("temperature") if (p.get("temperatureUnit") or "F") == "F" else None,
                "short": p.get("shortForecast"),
                "detailed": p.get("detailedForecast"),
                "wind": " ".join(x for x in (p.get("windSpeed"), p.get("windDirection")) if x),
                "is_day": p.get("isDaytime"),
            })
        out[c["id"]] = {
            "periods": rows,
            "forecast_page": f"https://forecast.weather.gov/MapClick.php?lat={c['lat']}&lon={c['lon']}",
            "grid": f"{props.get('gridId')}/{props.get('gridX')},{props.get('gridY')}" if props.get("gridId") else None,
        }
        if not rows and log:
            log("community forecast empty", c["name"])
    return out


def build(stations, jget, log=None, home=None, now=None):
    """Communities with the nearest live station, a regional estimate (v1.3.10) and the NWS point forecast."""
    import datetime as dt
    import regional
    now = now or dt.datetime.now(dt.timezone.utc)
    rows = attach_stations(stations or [])
    fcs = fetch_forecasts(jget, log=log)
    pool = regional.build_pool(stations or [], home or [], now)
    by_id = {c["id"]: c for c in COMMUNITIES}
    for r in rows:
        fc = fcs.get(r["id"]) or {}
        r["forecast"] = fc.get("periods") or []
        r["forecast_page"] = fc.get("forecast_page")
        r["elev_ft"] = by_id[r["id"]].get("elev_ft")
        if r.get("no_local_station"):
            try:
                est = regional.estimate({"lat": r["lat"], "lon": r["lon"], "elev_ft": r["elev_ft"]}, pool, now)
            except Exception as e:
                est = {"ok": False, "reason": "estimate failed"}
                if log: log("regional estimate", r["name"], repr(e))
            if est.get("ok"):
                r["estimate"] = est
            else:
                r["estimate_unavailable"] = est.get("reason")
    return rows
