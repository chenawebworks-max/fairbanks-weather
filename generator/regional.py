"""Estimated air temperature for outlying areas that have no live station of their own (v1.3.10).

Method (robust regional average of nearby stations, official and personal):
  1. Pool = official NWS stations + home stations (CWOP / APRS / Ambient), one reading per station id
     (official wins), newest reading only, age <= MAX_AGE_MIN (120 min).
  2. Search radius ladder: 8 mi, then 12 mi, then 15 mi from the area's center. The first radius that leaves at
     least MIN_USED (3) usable stations wins. If none does, there is no estimate and the nearest station is shown.
  3. Elevation: a station whose elevation is known and differs from the area's ground elevation (USGS 3DEP) by more
     than ELEV_TOL_FT (400 ft) is dropped (hills and ridges sit above the winter inversion). Stations with unknown
     elevation (most Ambient and some CWOP stations) are kept and counted as 'unknown elevation'.
  4. Outliers: modified z-score of the remaining readings, z = 0.6745 * (t - median) / MAD, dropped when |z| > 3.5.
     MAD is floored at MAD_FLOOR_F (1.0 F) so tightly clustered stations cannot make a normal reading look extreme.
     One pass (the median and MAD are recomputed on the survivors for the reported spread).
  5. Estimate = mean of the stations that remain; also reports the median, min, max and standard deviation.
  6. Confidence hint: good (>= 6 stations and sd <= 2.5 F), fair (>= 4 and sd <= 4.5 F), otherwise low.
     The widest radius (15 mi) with fewer than 6 stations is always low.
Informational estimate, not an official observation.
"""
import datetime as dt, math, statistics

RADII_MI = (8.0, 12.0, 15.0)
MIN_USED = 3
MAX_AGE_MIN = 120
ELEV_TOL_FT = 400
MAD_FLOOR_F = 1.0
Z_LIMIT = 3.5


def _hav_mi(lat1, lon1, lat2, lon2):
    dlat = math.radians(lat2 - lat1); dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(a))


def _age_min(s, now):
    if s.get("age_min") is not None and not s.get("time"):
        return s["age_min"]
    try:
        t = dt.datetime.fromisoformat(s["time"])
        return max(0, int((now - t).total_seconds() // 60))
    except Exception:
        return s.get("age_min")


def build_pool(official, home, now):
    """One record per station id, official first."""
    pool, seen = [], set()
    for kind, rows in (("official", official or []), ("home", home or [])):
        for s in rows:
            sid = s.get("id")
            if sid in seen or s.get("temp_f") is None or s.get("lat") is None or s.get("lon") is None:
                continue
            seen.add(sid)
            pool.append({"id": sid, "name": s.get("name") or sid, "temp_f": float(s["temp_f"]), "lat": s["lat"], "lon": s["lon"],
                         "elev_ft": s.get("elev_ft") or None, "age_min": _age_min(s, now), "time": s.get("time"), "kind": kind})
    return pool


def _mad(xs, med):
    return statistics.median([abs(x - med) for x in xs])


def _try(center, pool, radius, now):
    lat, lon, elev = center["lat"], center["lon"], center.get("elev_ft")
    within = [dict(s, dist=_hav_mi(lat, lon, s["lat"], s["lon"])) for s in pool]
    within = [s for s in within if s["dist"] <= radius]
    dropped, ok = [], []
    for s in within:
        if s["age_min"] is None or s["age_min"] > MAX_AGE_MIN:
            dropped.append((s, "stale")); continue
        if elev and s["elev_ft"] and abs(s["elev_ft"] - elev) > ELEV_TOL_FT:
            dropped.append((s, f"elevation {s['elev_ft']:,} ft vs {int(elev):,} ft here")); continue
        ok.append(s)
    n_elev = sum(1 for _, r in dropped if r.startswith("elevation"))
    n_stale = sum(1 for _, r in dropped if r == "stale")
    out = []
    if len(ok) >= MIN_USED:
        temps = [s["temp_f"] for s in ok]
        med = statistics.median(temps)
        mad = max(_mad(temps, med), MAD_FLOOR_F)
        keep = []
        for s in ok:
            z = 0.6745 * (s["temp_f"] - med) / mad
            if abs(z) > Z_LIMIT:
                out.append((s, f"outlier ({s['temp_f']:.1f}°F vs median {med:.1f}°F, z={z:+.1f})"))
            else:
                keep.append(s)
        ok = keep
    return {"radius": radius, "within": len(within), "used": ok, "outliers": out, "dropped": dropped,
            "n_elev": n_elev, "n_stale": n_stale}


def estimate(center, pool, now):
    """center: {'lat','lon','elev_ft'}. Returns an estimate dict, or {'ok': False, 'reason': ...}."""
    best = None
    for r in RADII_MI:
        t = _try(center, pool, r, now)
        best = t
        if len(t["used"]) >= MIN_USED:
            break
    used = best["used"]
    if len(used) < MIN_USED:
        return {"ok": False, "radius_mi": RADII_MI[-1], "n_found": best["within"], "n_used": len(used),
                "reason": f"only {len(used)} usable station{'s' if len(used) != 1 else ''} within {RADII_MI[-1]:.0f} mi (need {MIN_USED})"}
    temps = [s["temp_f"] for s in used]
    mean = sum(temps) / len(temps)
    sd = statistics.pstdev(temps) if len(temps) > 1 else 0.0
    n = len(temps)
    if n >= 6 and sd <= 2.5: conf = "good"
    elif n >= 4 and sd <= 4.5: conf = "fair"
    else: conf = "low"
    if best["radius"] >= RADII_MI[-1] and n < 6: conf = "low"
    times = sorted(s["time"] for s in used if s.get("time"))
    dropped = [{"id": s["id"], "name": s["name"], "temp_f": round(s["temp_f"], 1), "dist_mi": round(s["dist"], 1), "reason": why}
               for s, why in (best["outliers"] + best["dropped"])]
    unknown = sum(1 for s in used if not s["elev_ft"])
    return {
        "ok": True, "method": "robust-mean", "temp_f": round(mean, 1), "median_f": round(statistics.median(temps), 1),
        "min_f": round(min(temps), 1), "max_f": round(max(temps), 1), "sd_f": round(sd, 1),
        "n_used": n, "n_dropped": len(best["outliers"]) + len(best["dropped"]), "n_outliers": len(best["outliers"]),
        "n_elevation": best["n_elev"], "n_stale": best["n_stale"], "n_found": best["within"],
        "radius_mi": best["radius"], "n_unknown_elev": unknown, "n_official": sum(1 for s in used if s["kind"] == "official"),
        "confidence": conf, "elev_ft": center.get("elev_ft"),
        "time": times[len(times) // 2] if times else None,
        "dropped": dropped[:8],
        "note": "Estimate from nearby official and personal stations; not an official observation. Elevation is unknown for most personal stations.",
    }
