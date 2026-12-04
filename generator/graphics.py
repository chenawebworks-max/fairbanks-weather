"""Minimal, data-driven visuals for the Fairbanks weather page.
Clean bars, progress tracks and tiny wind arrows. No dials, gauges or illustrated scenes.
"""
import math, datetime as dt, re
from zoneinfo import ZoneInfo

AK = ZoneInfo("America/Anchorage")

def e(x):
    import html
    return html.escape("" if x is None else str(x), quote=True)

def _num(v):
    if v is None or v in ("T", "M", ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

COMPASS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5,
           "SE": 135, "SSE": 157.5, "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5,
           "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}

EXTRA_CSS = r"""
.viz{margin:12px 0 4px}
.track{position:relative;height:10px;border-radius:999px;background:var(--track);overflow:hidden}
.track.tall{height:14px}
.fill{position:absolute;left:0;top:0;bottom:0;border-radius:999px;background:var(--accent)}
.fill.new{background:var(--accent-2)}
.viz-cap{display:flex;justify-content:space-between;gap:8px;margin-top:6px;font-size:.85rem;color:var(--mut);font-variant-numeric:tabular-nums}
.stack{display:grid;gap:8px}
.stack .lab{display:flex;justify-content:space-between;font-size:.88rem;margin-bottom:3px}
.windrow{display:flex;gap:8px;overflow-x:auto;padding:4px 0 2px;-webkit-overflow-scrolling:touch}
.windrow .wa{flex:0 0 42px;text-align:center}
.windrow .arr{display:inline-flex;width:22px;height:22px;align-items:center;justify-content:center}
.windrow .arr svg{width:18px;height:18px;display:block}
.windrow .sp{font-size:.78rem;font-variant-numeric:tabular-nums;font-weight:650}
.windrow .tm{font-size:.72rem;color:var(--mut)}
.kp-row{display:flex;gap:4px;align-items:flex-end;min-height:72px;overflow-x:auto;padding:8px 0 2px}
.kp-row .b{flex:1 0 26px;min-width:26px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end}
.kp-row .col{width:100%;border-radius:6px 6px 3px 3px;min-height:6px}
.kp-row .bv{font-size:.72rem;font-weight:700;font-variant-numeric:tabular-nums;margin-top:3px}
.kp-row .bt{font-size:.66rem;opacity:.8;white-space:nowrap}
.daybar{position:relative;height:12px;border-radius:999px;background:var(--track);margin:8px 0 4px}
.daybar .lit{position:absolute;top:0;bottom:0;border-radius:999px;background:linear-gradient(90deg,#f6c453,#f08a3c)}
.daybar .now{position:absolute;top:-3px;width:3px;height:18px;border-radius:2px;background:var(--ink);transform:translateX(-50%)}
.hddbars{display:flex;gap:14px;align-items:flex-end;margin:8px 0 12px}
.hddbars .g{flex:1;display:flex;flex-direction:column;align-items:center;gap:4px}
.hddbars .cols{display:flex;align-items:flex-end;gap:3px;height:88px;width:100%;justify-content:center}
.hddbars .c{width:14px;border-radius:4px 4px 2px 2px;min-height:2px}
.hddbars .gl{font-size:.78rem;color:var(--mut)}
"""

def _meter(pct, label, right="", color=None, new_pct=None, new_from=None):
    pct = max(0, min(100, pct))
    style = f"width:{pct:.1f}%"
    if color:
        style += f";background:{color}"
    new = ""
    if new_pct and new_pct > 0 and new_from is not None:
        new = f'<div class="fill new" style="left:{max(0,new_from):.1f}%;width:{min(100-new_from, new_pct):.1f}%"></div>'
    return (
        f'<div class="viz" role="img" aria-label="{e(label)}">'
        f'<div class="track tall"><div class="fill" style="{style}"></div>{new}</div>'
        f'<div class="viz-cap"><span>{e(label)}</span><span>{e(right)}</span></div></div>'
    )

def snow_bar(depth, new_snow=None):
    d = _num(depth)
    if d is None:
        return ""
    news = 0.1 if new_snow == "T" else (_num(new_snow) or 0)
    news = max(0, min(news, d))
    scale = max(16, math.ceil((d + 2) / 4) * 4)
    pct = d / scale * 100
    old = max(0, d - news)
    old_pct = old / scale * 100
    new_pct = news / scale * 100
    label = f"Snow depth {d:g} in" + (f", new snow {news:g} in" if news else "")
    return _meter(old_pct if news else pct, label, f"scale 0–{scale:g} in", new_pct=new_pct if news else None, new_from=old_pct if news else None)

def precip_bar(obs, label="Liquid precipitation"):
    v = _num(obs.get("observed")) if isinstance(obs, dict) else _num(obs)
    if isinstance(obs, dict) and obs.get("observed") == "T":
        v = 0
    if v is None and not (isinstance(obs, dict) and obs.get("observed") == "T"):
        return ""
    if v is None:
        v = 0
    scale = 1.0
    if isinstance(obs, dict):
        scale = max(0.25, v, _num(obs.get("normal")) or 0, _num(obs.get("record")) or 0)
    scale = max(0.25, math.ceil(scale * 4) / 4)
    shown = "Trace" if isinstance(obs, dict) and obs.get("observed") == "T" else f"{v:.2f} in"
    return _meter(v / scale * 100, f"{label}: {shown}", f"scale 0–{scale:g} in", color="#5ccfe6")

def _parse_hm(s, day):
    if not s:
        return None
    for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %I %p"):
        try:
            return dt.datetime.strptime(f"{day.isoformat()} {s}", fmt).replace(tzinfo=AK)
        except Exception:
            continue
    return None

def daylight_bar(sunrise, sunset, now=None):
    now = now or dt.datetime.now(AK)
    day = now.date()
    rise = _parse_hm(sunrise, day)
    sett = _parse_hm(sunset, day)
    if not rise or not sett:
        return ""
    start = dt.datetime(day.year, day.month, day.day, tzinfo=AK)
    def frac(t):
        return max(0, min(1, (t - start).total_seconds() / 86400))
    a, b = frac(rise) * 100, frac(sett) * 100
    n = frac(now) * 100
    up = rise <= now <= sett
    label = f"Sunrise {sunrise}, sunset {sunset}. Sun is {'up' if up else 'below the horizon'}."
    return (
        f'<div class="viz" role="img" aria-label="{e(label)}">'
        f'<div class="daybar"><div class="lit" style="left:{a:.1f}%;width:{max(0,b-a):.1f}%"></div>'
        f'<div class="now" style="left:{n:.1f}%" title="Now"></div></div>'
        f'<div class="viz-cap"><span>12 AM</span><span>Sunrise {e(sunrise)}</span><span>Sunset {e(sunset)}</span><span>12 AM</span></div>'
        f'</div>'
    )

def aqi_color(cat):
    return {
        "Good": "#2fbf71",
        "Moderate": "#e0c12a",
        "Unhealthy for Sensitive Groups": "#f08a24",
        "Unhealthy": "#e23b3b",
        "Very Unhealthy": "#8f3f97",
        "Hazardous": "#7e0023",
    }.get(cat or "", "#6b7c8a")

def aqi_bar(aqi, category, pm25=None):
    if aqi is None:
        return ""
    pct = max(2, min(100, float(aqi) / 200 * 100))
    extra = f" · PM2.5 {pm25:g} µg/m³" if pm25 is not None else ""
    label = f"Air quality index {int(aqi)}, {category or ''}{extra}"
    return _meter(pct, label, "", color=aqi_color(category))

def inversion_bars(t3, t23, diff=None):
    vals = [v for v in (t3, t23) if v is not None]
    if not vals:
        return ""
    lo, hi = min(vals) - 6, max(vals) + 6
    if hi - lo < 8:
        hi = lo + 8
    def pct(v):
        return (v - lo) / (hi - lo) * 100
    rows = []
    for lab, v in (("3 m", t3), ("23 m", t23)):
        if v is None:
            continue
        rows.append(
            f'<div><div class="lab"><span>{lab}</span><span>{v:.1f}°F</span></div>'
            f'<div class="track"><div class="fill" style="width:{pct(v):.1f}%"></div></div></div>'
        )
    d = diff if diff is not None else ((t23 - t3) if t3 is not None and t23 is not None else None)
    cap = f"Difference {d:+.1f}°F" if d is not None else ""
    aria = "Tower temperatures" + (f", {cap}" if cap else "")
    return f'<div class="viz stack" role="img" aria-label="{e(aria)}">{"".join(rows)}<div class="viz-cap"><span>{e(cap)}</span></div></div>'

def humidity_bar(rh):
    if rh is None:
        return ""
    rh = max(0, min(100, float(rh)))
    return _meter(rh, f"Relative humidity {rh:.0f}%", "", color="#5ccfe6")

def pressure_line(pressure, trend=None):
    p = _num(pressure)
    if p is None:
        return ""
    tlabel = ""
    arrow = ""
    if trend is not None and abs(trend) >= 0.01:
        tlabel = "rising" if trend > 0 else "falling"
        arrow = "↑" if trend > 0 else "↓"
    label = f"Barometric pressure {p:.2f} inHg" + (f", {tlabel}" if tlabel else "")
    return f'<p class="viz" aria-label="{e(label)}"><b>{p:.2f} inHg</b> <span class="muted">{arrow} {e(tlabel)}</span></p>'

def wind_arrows(hours):
    pts = []
    for h in hours or []:
        spd = _num(h.get("wind_mph"))
        deg = h.get("wind_deg")
        if deg is None and h.get("wind_dir"):
            deg = COMPASS.get(str(h["wind_dir"]).upper())
        if spd is None and h.get("wind"):
            m = re.search(r"(\d+)", h["wind"])
            spd = float(m.group(1)) if m else 0
            dm = re.search(r"\b([NESW]{1,3})\b", h["wind"] or "")
            if dm:
                deg = COMPASS.get(dm.group(1))
        if spd is None:
            continue
        pts.append((h.get("t"), spd, deg))
    if len(pts) < 2:
        return ""
    pts = pts[-12:]
    cells = []
    for t, spd, deg in pts:
        try:
            ts = dt.datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(AK)
            lab = ts.strftime("%-I%p").lower().replace("am", "a").replace("pm", "p")
        except Exception:
            lab = ""
        rot = 0 if deg is None else float(deg)
        if not spd:
            arrow = '<span class="arr" aria-hidden="true">·</span>'
        else:
            # arrow points toward where the wind is coming from (meteorological)
            arrow = (
                f'<span class="arr" style="transform:rotate({rot:.0f}deg)" aria-hidden="true">'
                f'<svg viewBox="0 0 16 16"><path d="M8 2.2 L11.2 8.2 H9.1 V13.6 H6.9 V8.2 H4.8 Z" fill="currentColor"/></svg></span>'
            )
        cells.append(f'<div class="wa">{arrow}<div class="sp">{spd:g}</div><div class="tm">{e(lab)}</div></div>')
    return f'<div class="windrow" role="img" aria-label="Wind direction and speed by hour, miles per hour">{"".join(cells)}</div>'

def hdd_bars(hdd):
    if not hdd:
        return ""
    groups = [("Today", hdd.get("day") or {}), ("Month", hdd.get("mtd") or {}), ("Since Jul 1", hdd.get("season") or {})]
    cols_html = []
    aria = []
    for lab, row in groups:
        series = [
            (_num(row.get("observed")), "var(--accent)", "this period"),
            (_num(row.get("normal")), "var(--accent-2)", "normal"),
            (_num(row.get("last_year")), "var(--mut)", "last season"),
        ]
        nums = [v for v, _, _ in series if v is not None]
        if not nums:
            continue
        mx = max(nums) or 1
        cols = []
        for v, col, name in series:
            if v is None:
                continue
            h = max(3, v / mx * 80)
            cols.append(f'<div class="c" style="height:{h:.0f}px;background:{col}" title="{e(name)} {v:g}"></div>')
            aria.append(f"{lab} {name} {v:g}")
        cols_html.append(f'<div class="g"><div class="cols">{"".join(cols)}</div><div class="gl">{e(lab)}</div></div>')
    if not cols_html:
        return ""
    return (
        f'<div class="hddbars" role="img" aria-label="{e("Heating degree days: " + "; ".join(aria))}">'
        f'{"".join(cols_html)}</div>'
        f'<div class="legend"><span><i style="background:var(--accent)"></i>This period</span>'
        f'<span><i style="background:var(--accent-2)"></i>Normal</span>'
        f'<span><i style="background:var(--mut)"></i>Last season</span></div>'
    )

# Compatibility aliases so old call sites can be redirected cleanly.
def yardstick(depth, new_snow=None):
    return snow_bar(depth, new_snow)

def rain_gauge(obs, label="Liquid precipitation"):
    return precip_bar(obs, label)

def sun_arc(sunrise, sunset, now=None, day_min=None):
    return daylight_bar(sunrise, sunset, now=now)

def smokestack(aqi, category, pm25=None, name=""):
    return aqi_bar(aqi, category, pm25)

def inversion_tower(t3, t23, diff=None, site=""):
    return inversion_bars(t3, t23, diff)

def frost_gauge(temp_f, wind_chill_f):
    return ""  # text values already in the wind-chill section

def wind_rose(speed, deg, gust=None, direction=""):
    return ""

def humidity_drop(rh):
    return humidity_bar(rh)

def barometer(pressure, trend=None):
    return pressure_line(pressure, trend)

def furnace_hdd(hdd):
    return hdd_bars(hdd)

def wind_series(hours):
    return wind_arrows(hours)
