"""Display helpers for the regional temperature estimate of outlying areas (v1.3.10), shared by the web page and the iPhone web app."""
import html

EST_CSS = r"""
.est-badge{display:inline-block;margin-right:6px;font-size:.72rem;font-weight:700;color:#0b4a6e;background:#dcecf8;border:1px dashed #5b9cc4;border-radius:999px;padding:1px 8px;vertical-align:middle;white-space:nowrap}
.coldest li.est-row{border:1px dashed #5b9cc4}
.coldest li.est-row .tf{font-style:italic}
.area .est{margin:.2em 0}.area .est b{font-size:1.15em;font-style:italic}
.area .est-sub{font-size:.85rem;opacity:.85;margin:.1em 0 .3em}
.rowl.est-row .tf{font-style:italic}.rowl.est-row .nm{white-space:normal;overflow:visible;text-overflow:clip;line-height:1.35}
@media(prefers-color-scheme:dark){.est-badge{color:#bfe3f7;background:#12324a;border-color:#4b86ad}.coldest li.est-row{border-color:#4b86ad}}
"""

CONF = {"good": "good", "fair": "fair", "low": "low"}

def f1(v):
    return f"{v:.1f}".replace("-0.0", "0.0")

def tilde(est):
    return f"~{f1(est['temp_f'])}°F"

def short_label(est):
    """'est. from 6 nearby stations'"""
    n = est["n_used"]
    return f"est. from {n} nearby station{'s' if n != 1 else ''}"

def detail(est):
    n = est["n_used"]
    parts = [f"{n} station{'s' if n != 1 else ''} within {est['radius_mi']:.0f} mi"]
    if est.get("n_dropped"):
        bits = []
        if est.get("n_outliers"): bits.append(f"{est['n_outliers']} outlier{'s' if est['n_outliers'] != 1 else ''}")
        if est.get("n_elevation"): bits.append(f"{est['n_elevation']} at a different elevation")
        if est.get("n_stale"): bits.append(f"{est['n_stale']} stale")
        parts.append(f"{est['n_dropped']} dropped" + (f" ({', '.join(bits)})" if bits else ""))
    else:
        parts.append("none dropped")
    parts.append(f"range {f1(est['min_f'])} to {f1(est['max_f'])}°F, spread ±{f1(est['sd_f'])}")
    parts.append(f"confidence {CONF.get(est.get('confidence'), 'low')}")
    return " · ".join(parts)

def area_html(r):
    """Replacement for the 'No live station' paragraph when an estimate exists."""
    est = r["estimate"]; e = html.escape; s = r.get("station")
    near = ""
    if s:
        near = (f' Nearest reporting: {e(s["name"])} ({e(s["id"])}), {s["distance_mi"]:.1f} mi {e(s["direction"])}, '
                f'{f1(s["temp_f"])}°F.')
    return (f'<p class="obs est"><span class="est-badge">Estimate</span> <b>{tilde(est)}</b> '
            f'<span class="muted">({e(short_label(est))})</span></p>'
            f'<p class="est-sub">No live station in {e(r["name"])}. {e(detail(est))}.{near} Not an official reading.</p>')

def cold_row(r):
    est = r["estimate"]; e = html.escape
    return (est["temp_f"],
            f'<li class="est-row"><span class="nm">{e(r["name"])} <span class="est-badge">Estimate · {est["n_used"]} stations</span></span>'
            f'<span class="tf">{tilde(est)}</span><span class="tm">{f1(est["min_f"])} to {f1(est["max_f"])}°F</span></li>')

def cold_rows(d):
    return [cold_row(r) for r in (d.get("communities") or []) if r.get("estimate")]
