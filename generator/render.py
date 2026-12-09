"""Render the static Fairbanks Weather page from data.json contents."""
import html, json, math, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
from icons import svg

AK = ZoneInfo("America/Anchorage")
PAGE_URL = "https://akadventure.net/fairbanks-weather/"

def e(x): return html.escape("" if x is None else str(x), quote=True)
def t_ak(s):
    if not s: return None
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if t.tzinfo is None: t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(AK)
def hm(s):
    t = t_ak(s); return t.strftime("%-I %p").replace(" 0", " ") if t else ""
def hm_full(s):
    t = t_ak(s); return t.strftime("%-I:%M %p") if t else ""
def tzlab(s):
    t = t_ak(s); return ("AKDT" if t and t.dst() else "AKST")
def deg(x, plus=False):
    if x is None or x == "M": return "—"
    if isinstance(x, str): return x
    v = int(math.floor(abs(x) + 0.5))
    s = ("-" if x < 0 and v != 0 else ("+" if plus and x > 0 else "")) + str(v)
    return s + "°"
def num(x, d=1):
    if x is None: return "—"
    if isinstance(x, str): return x
    return f"{x:.{d}f}"
def hmday(minutes):
    if minutes is None: return "—"
    minutes = int(round(minutes)); return f"{minutes // 60} hr {minutes % 60:02d} min"
def dayname(iso):
    return dt.date.fromisoformat(iso).strftime("%a, %b %-d")

def alert_body_html(a):
    """Expanded alert details: paragraphs, instructions, areas, timing, source link (all escaped)."""
    def paras(t):
        return "".join(f"<p>{e(x)}</p>" for x in (t or "").split("\n\n") if x.strip())
    desc = a.get("description_text") or (a.get("description") or "")
    instr = a.get("instruction_text") or (a.get("instruction") or "")
    h = '<div class="al-body">' + paras(desc)
    if instr.strip(): h += '<h4>What to do</h4>' + paras(instr)
    meta = []
    if a.get("onset_ak"): meta.append(f'<b>Starts:</b> {e(a["onset_ak"])}')
    if a.get("ends_ak"): meta.append(f'<b>Until:</b> {e(a["ends_ak"])}')
    if a.get("expires_ak") and a.get("expires_ak") != a.get("ends_ak"): meta.append(f'<b>Statement expires:</b> {e(a["expires_ak"])}')
    if a.get("severity"): meta.append(f'<b>Severity:</b> {e(a["severity"])}')
    if a.get("sender"): meta.append(f'<b>Issued by:</b> {e(a["sender"])}')
    if meta: h += '<p class="al-meta">' + "<br>".join(meta) + "</p>"
    if a.get("areas"): h += f'<p class="al-areas"><b>Areas:</b> {e(a["areas"])}</p>'
    if a.get("url"): h += f'<p><a href="{e(a["url"])}" rel="noopener" target="_blank">Full alert on weather.gov</a></p>'
    return h + "</div>"

ALERT_CSS = ".al-body p{margin:6px 0;line-height:1.4}.al-body h4{margin:10px 0 4px;font-size:.95rem}.al-meta,.al-areas{font-size:.88rem;opacity:.9}.alert summary{cursor:pointer;font-weight:600;list-style-position:inside}.alert details[open] summary{margin-bottom:4px}.alert a{color:inherit;text-decoration:underline}"
CSS = r"""
:root{--night:#0a1016;--night2:#0f1820;--spruce:#0f2a38;--glacier:#5ccfe6;--amber:#ffb000;--amber-l:#ffd166;--ink:#14202a;--mut:#52616e;--line:#dde6ec;--paper:#f3f6f8;--card:#fff;--r:18px}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;font-size:16px;line-height:1.55}
a{color:#0a6a82}
.top{background:var(--night);color:#e8f3f7}
.top .in{max-width:1120px;margin:0 auto;padding:14px 16px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-weight:800;font-size:1.25rem;color:#fff;text-decoration:none;letter-spacing:.2px}
.top nav{display:flex;gap:14px;flex-wrap:wrap;font-size:.95rem}
.top nav a{color:#cfe3ec;text-decoration:none}
.top nav a:hover{color:var(--amber-l)}
main{max-width:1120px;margin:0 auto;padding:16px}
h1{font-size:1.6rem;margin:6px 0 2px;line-height:1.2}
.sub{color:var(--mut);margin:0 0 14px;font-size:.95rem}
h2{font-size:1.2rem;margin:0 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:16px;box-shadow:0 1px 2px rgba(10,16,22,.05),0 8px 24px rgba(10,16,22,.05)}
.grid{display:grid;gap:14px;grid-template-columns:1fr}
@media(min-width:760px){.grid.c2{grid-template-columns:1fr 1fr}.grid.c3{grid-template-columns:repeat(3,1fr)}}
section{margin:14px 0}
/* combined widget */
.widget{border-radius:22px;overflow:hidden;color:#f2f8fb;background:radial-gradient(1200px 400px at 85% -10%,rgba(92,207,230,.28),transparent 60%),radial-gradient(700px 300px at 0% 110%,rgba(255,176,0,.14),transparent 60%),linear-gradient(160deg,#0b1a2a 0%,#0f2a38 55%,#12384a 100%);box-shadow:0 10px 30px rgba(10,16,22,.25)}
.widget .cur{display:flex;flex-wrap:wrap;gap:10px 26px;padding:20px 20px 14px;align-items:center}
.widget .tl{display:flex;align-items:center;gap:14px}
.widget .big{font-size:4.6rem;font-weight:300;line-height:1;letter-spacing:-2px;font-variant-numeric:tabular-nums}
.widget .cond{font-size:1.3rem;font-weight:600}
.widget .place{font-size:.95rem;color:#b9d3df}
.widget .meta{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:8px;font-size:.95rem;color:#dbe9f0}
.widget .meta b{color:#fff;font-weight:600}
.widget svg.wx{width:76px;height:76px}
.hourly{position:relative;display:flex;gap:4px;overflow-x:auto;padding:10px 12px 16px;scroll-snap-type:x proximity;border-top:1px solid rgba(255,255,255,.12);-webkit-overflow-scrolling:touch}
.hourly .h{flex:0 0 68px;scroll-snap-align:start;text-align:center;padding:8px 4px;border-radius:12px}
.hourly .h.now{background:rgba(255,255,255,.1)}
.hourly .t{font-size:.85rem;color:#b9d3df}
.hourly svg.wx{width:34px;height:34px;display:block;margin:4px auto}
.hourly .v{font-size:1.15rem;font-weight:600;font-variant-numeric:tabular-nums}
.hourly .p{font-size:.78rem;color:#9fe3f5;min-height:1.1em}
.upd{font-size:.82rem;color:#a9c4d1;padding:0 20px 12px}
/* alerts */
.alert{border-left:6px solid #d97706;background:#fff7e6;border-radius:12px;padding:12px 14px;margin:8px 0}
.alert.sev{border-color:#b91c1c;background:#fdecec}
.alert h3{margin:0 0 4px;font-size:1.05rem}
.alert details{margin-top:6px}
.ok{color:#1f7a4d;font-weight:600}
/* daily */
.days .d{display:grid;grid-template-columns:120px 40px 1fr 110px;gap:10px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.days .d:first-child{border-top:0}
.days .nm{font-weight:600}
.days svg.wx{width:34px;height:34px}
.days .rng{display:flex;align-items:center;gap:8px;font-variant-numeric:tabular-nums;justify-self:end}
.bar{position:relative;height:8px;border-radius:6px;background:#e6eef3;min-width:90px;flex:1}
.bar i{position:absolute;top:0;bottom:0;border-radius:6px;background:linear-gradient(90deg,#5ccfe6,#ffb000)}
.days .det{grid-column:1/-1;color:var(--mut);font-size:.92rem;margin-top:-4px}
@media(max-width:560px){.widget .cur{padding:16px 16px 10px}.widget .big{font-size:3.8rem}.widget svg.wx{width:60px;height:60px}.widget .place{font-size:.85rem}
.hourly .h{flex-basis:62px}.card{padding:14px}th,td{padding:6px 5px;font-size:.88rem}
.days .d{grid-template-columns:auto 36px minmax(0,1fr) auto;gap:3px 10px}
.days .nm{grid-column:1;grid-row:1}.days .d>div:nth-child(2){grid-column:2;grid-row:1}.days .d>div:nth-child(3){grid-column:3;grid-row:1}.days .rng{grid-column:4;grid-row:1;justify-self:end}.days .det{grid-column:1/-1;grid-row:2}}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;text-align:right;border-top:1px solid var(--line);font-size:.95rem}
th:first-child,td:first-child{text-align:left}
thead th{border-top:0;color:var(--mut);font-weight:600;font-size:.85rem}
.kv{display:grid;grid-template-columns:1fr auto;gap:6px 12px}
.kv div:nth-child(even){font-weight:600;font-variant-numeric:tabular-nums}
.muted{color:var(--mut);font-size:.88rem}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-weight:600;font-size:.85rem}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
th[scope=row]{font-weight:400;text-align:left}
.chart{width:100%;height:auto;display:block}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:.85rem;color:var(--mut);margin-top:6px}
.legend i{display:inline-block;width:18px;height:4px;border-radius:3px;vertical-align:middle;margin-right:6px}
.jump{display:flex;gap:8px;overflow-x:auto;padding:4px 0 10px}
.jump a{flex:0 0 auto;background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 12px;text-decoration:none;color:var(--ink);font-size:.9rem}
.foot{background:var(--night);color:#cfe3ec;margin-top:30px}
.foot .in{max-width:1120px;margin:0 auto;padding:20px 16px;font-size:.9rem}
.foot a{color:#e8f3f7}
.foot .byline{margin:8px 0 0;font-size:.82rem;color:#9fb6c4}
.foot .byline a{color:#9fb6c4}
.aqi-good{background:#00e400;color:#062b06}.aqi-mod{background:#ffff00;color:#333}.aqi-usg{background:#ff7e00;color:#1b0d00}.aqi-unh{background:#ff0000;color:#fff}.aqi-vunh{background:#8f3f97;color:#fff}.aqi-haz{background:#7e0023;color:#fff}
.stat-hi td{color:#a33}.stat-lo td{color:#06a}
.small{font-size:.85rem}
details summary{cursor:pointer;color:#0a6a82}

/* Android app banner: height reserved; visibility decided in <head> before first paint (no CLS). */
.appban{display:flex;align-items:center;gap:10px 12px;background:#fff;border:1px solid var(--line);border-radius:14px;padding:10px 12px;margin:0 0 14px;box-shadow:0 1px 2px rgba(10,16,22,.05);min-height:64px}
html.wx-app-off .appban{display:none}
.appban .ico{flex:0 0 40px;width:40px;height:40px;display:block}
.appban .txt{flex:1;min-width:0}
.appban .txt strong{display:block;font-size:.98rem;line-height:1.25;font-weight:700}
.appban .hint{display:none;font-size:.82rem;color:var(--mut);margin-top:2px;line-height:1.35}
.appban .hint.alt{display:block}
.appban .t-and,.appban .t-ios{display:none}
.appban .t-alt{display:block}
html.wx-android .appban .hint.and{display:block}
html.wx-android .appban .hint.alt,html.wx-android .appban .hint.ios{display:none}
html.wx-android .appban .t-and{display:block}
html.wx-android .appban .t-alt,html.wx-android .appban .t-ios{display:none}
html.wx-ios .appban .hint.ios{display:block}
html.wx-ios .appban .hint.alt,html.wx-ios .appban .hint.and{display:none}
html.wx-ios .appban .t-ios{display:block}
html.wx-ios .appban .t-alt,html.wx-ios .appban .t-and{display:none}
.appban .dl{display:none;flex:0 0 auto;align-items:center;justify-content:center;background:#0a6a82;color:#fff;text-decoration:none;font-weight:700;font-size:.9rem;padding:8px 14px;border-radius:999px;white-space:nowrap;line-height:1.2}
html.wx-android .appban .dl.apk{display:inline-flex}
.appban .gh{flex:0 0 auto;font-size:.82rem;color:var(--mut);text-decoration:none;white-space:nowrap}
.appban .gh:hover{color:var(--ink);text-decoration:underline}
html.wx-ios .appban .dl.ios{display:inline-flex}
html.wx-standalone .appban,html.wx-app-off .appban{display:none}
.appban .dl:hover{background:#08586c;color:#fff}
.appban .x{flex:0 0 auto;background:transparent;border:0;color:var(--mut);font-size:1.35rem;line-height:1;width:32px;height:32px;padding:0;cursor:pointer;border-radius:8px}
.appban .x:hover{background:#e8f3f7;color:var(--ink)}
@media(max-width:560px){.appban{flex-wrap:wrap;padding:10px}.appban .dl{margin-left:52px}.appban .x{position:absolute;right:8px;top:8px}.appban{position:relative;padding-right:40px}}
"""

JS = r"""
(function(){
  var lastRef=Date.now();
  function refresh(){
    if(Date.now()-lastRef<5*60*1000) return; lastRef=Date.now();
    fetch('data.json',{cache:'no-cache'}).then(function(r){return r.json()}).then(function(d){
      var g=document.querySelector('meta[name="wx-generated"]');
      if(g && d.generated && g.content!==d.generated){ location.reload(); }
    }).catch(function(){});
  }
  setInterval(refresh,10*60*1000);
  document.addEventListener('visibilitychange',function(){ if(!document.hidden) refresh(); });

  var ban=document.getElementById('appban');
  var dis=document.getElementById('appban-x');
  if(dis){dis.addEventListener('click',function(){
    try{localStorage.setItem('fbxw-app-banner','off')}catch(e){}
    document.documentElement.classList.add('wx-app-off');
  });}
  var hs=document.querySelector('.hourly'); if(hs){ var n=hs.querySelector('.now'); if(n){ hs.scrollLeft=0;} }
})();
"""


from av_ui import sec_aviation, CSS as AV_CSS
from av_search import sec_avsearch, AVS_CSS
import av_prefs
from ui_extras import EXTRA_CSS, EXTRA_JS, sec_hero, sec_coldest, sec_areas, sec_cams, sec_hdd, sec_gauges
from ui_extras import HOME_CSS, HOME_JS, sec_home, t1
from ui_extras import sec_aurora as sec_aurora  # colorful aurora (overrides name if used below)
CSS = CSS + EXTRA_CSS
import graphics as G
CSS = CSS + G.EXTRA_CSS
CSS = CSS + (Path(__file__).with_name('theme.css')).read_text()
CSS = CSS + HOME_CSS
CSS = CSS + ALERT_CSS
CSS = CSS + AV_CSS + AVS_CSS + av_prefs.AV_CSS
JS = EXTRA_JS + HOME_JS

def icon_for(slug, night=None):
    return svg(slug, night)

# ---------------- charts ----------------
def line_chart(series, width=720, height=260, y_label="°F", bands=None, colors=None, bars=None, y_min=None, y_max=None, fmt=lambda v: f"{v:.0f}"):
    """series: list of (label, [(x_index, value)], color). x shared index 0..n-1 with tick labels in xticks."""
    return ""

def svg_lines(points_by_series, xticks, width=760, height=280, unit="°", hlines=None, ymin=None, ymax=None, fill_between=None, title=""):
    """points_by_series: list of dict(name, pts=[(i,val)], color, dash). xticks: list of (i,label)."""
    L, R, T, B = 44, 12, 14, 34
    W, H = width - L - R, height - T - B
    vals = [v for s in points_by_series for _, v in s["pts"] if v is not None]
    if hlines:
        vals += [h["v"] for h in hlines if h.get("v") is not None]
    if not vals: return ""
    lo = min(vals) if ymin is None else ymin; hi = max(vals) if ymax is None else ymax
    if hi - lo < 4: hi += 2; lo -= 2
    pad = (hi - lo) * 0.08; lo -= pad; hi += pad
    n = max([i for s in points_by_series for i, _ in s["pts"]] + [i for i, _ in xticks] + [1])
    def X(i): return L + (i / n) * W
    def Y(v): return T + (hi - v) / (hi - lo) * H
    out = [f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{e(title)}">']
    # y grid
    step = nice_step(hi - lo)
    v = math.ceil(lo / step) * step
    while v <= hi:
        y = Y(v)
        out.append(f'<line x1="{L}" x2="{L+W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e3ebf0"/>')
        out.append(f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end" font-size="12" fill="#52616e">{v:.0f}{unit}</text>')
        v += step
    if 32 >= lo and 32 <= hi and unit == "°":
        y = Y(32); out.append(f'<line x1="{L}" x2="{L+W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#9fb6c4" stroke-dasharray="2 4"/>')
    for h in hlines or []:
        if h.get("v") is None: continue
        y = Y(h["v"])
        out.append(f'<line x1="{L}" x2="{L+W}" y1="{y:.1f}" y2="{y:.1f}" stroke="{h["color"]}" stroke-dasharray="6 4" stroke-width="1.5"/>')
        lab = h["label"]
        if h.get("short"): lab = h["short"]
        out.append(f'<text x="{L+W-4}" y="{y-4:.1f}" text-anchor="end" font-size="12" fill="{h["color"]}">{e(lab)}</text>')
    for i, lab in xticks:
        x = X(i)
        out.append(f'<text x="{x:.1f}" y="{height-12}" text-anchor="middle" font-size="12" fill="#52616e">{e(lab)}</text>')
    if fill_between:
        a, b = fill_between
        pa = [(i, v) for i, v in a if v is not None]; pb = [(i, v) for i, v in b if v is not None]
        if pa and pb:
            d = "M" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in pa) + " L" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in reversed(pb)) + " Z"
            out.append(f'<path d="{d}" fill="#5ccfe6" opacity=".13"/>')
    for s in points_by_series:
        seg = []; d = ""
        for i, v in s["pts"]:
            if v is None:
                if seg: d += "M" + " L".join(seg); seg = []
                continue
            seg.append(f"{X(i):.1f},{Y(v):.1f}")
        if seg: d += "M" + " L".join(seg)
        dash = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
        out.append(f'<path d="{d}" fill="none" stroke="{s["color"]}" stroke-width="{s.get("w", 2.4)}"{dash} stroke-linejoin="round" stroke-linecap="round"/>')
        if s.get("dots"):
            for i, v in s["pts"]:
                if v is not None: out.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3.2" fill="#fff" stroke="{s["color"]}" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)

def nice_step(rng):
    for s in (1, 2, 5, 10, 20, 25, 50, 100):
        if rng / s <= 6: return s
    return 200

def svg_bars(items, width=760, height=250, unit='"', color="#5ccfe6", title="", line=None):
    """items: list of (label, value or 'T')."""
    L, R, T, B = 40, 12, 18, 34
    W, H = width - L - R, height - T - B
    vals = [0 if v in (None, "T", "M") else v for _, v in items]
    if line: vals += [0 if v in (None, "T", "M") else v for _, v in line]
    hi = max(vals + [1]) * 1.2
    n = len(items)
    bw = W / max(n, 1) * 0.62
    def Y(v): return T + (hi - v) / hi * H
    out = [f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" aria-label="{e(title)}">']
    step = nice_step(hi)
    v = 0
    while v <= hi:
        y = Y(v)
        out.append(f'<line x1="{L}" x2="{L+W}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e3ebf0"/>')
        out.append(f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end" font-size="12" fill="#52616e">{v:g}{unit}</text>')
        v += step
    for k, (lab, val) in enumerate(items):
        x = L + (k + 0.5) * W / n
        vv = 0 if val in (None, "T", "M") else val
        y = Y(vv)
        out.append(f'<rect x="{x-bw/2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{T+H-y:.1f}" rx="3" fill="{color}"/>')
        txt = "T" if val == "T" else ("—" if val is None else f"{val:g}")
        out.append(f'<text x="{x:.1f}" y="{y-4:.1f}" text-anchor="middle" font-size="12" fill="#14202a">{txt}</text>')
        out.append(f'<text x="{x:.1f}" y="{height-14}" text-anchor="middle" font-size="12" fill="#52616e">{e(lab)}</text>')
    if line:
        pts = []
        for k, (lab, val) in enumerate(line):
            if val in (None, "M"): continue
            x = L + (k + 0.5) * W / n
            pts.append(f"{x:.1f},{Y(0 if val == 'T' else val):.1f}")
        if pts: out.append(f'<path d="M{" L".join(pts)}" fill="none" stroke="#0b4f6c" stroke-width="2.4"/>')
    out.append("</svg>")
    return "".join(out)

# ---------------- page sections ----------------
NAV = [("https://akadventure.net/", "Home"), ("https://akadventure.net/aurora-viewing/", "Northern Lights"),
       ("https://akadventure.net/winter-activities/", "Winter Activities"), ("https://akridereport.akadventure.net/", "Ride Report"),
       ("https://akadventure.net/about/", "About")]

def sec_widget(d):
    c = d.get("current") or {}
    hrs = d.get("hourly") or []
    icon = icon_for(c.get("icon"), c.get("night"))
    feels = ""
    if c.get("heat_index_f") is not None and c.get("temp_f") is not None and c["temp_f"] >= 80:
        feels = f'<span>Heat index <b>{deg(c["heat_index_f"])}</b></span>'
    elif c.get("wind_chill_f") is not None:
        feels = f'<span>Feels like <b>{deg(c["wind_chill_f"])}</b></span>'
    wind = "Calm" if not c.get("wind_mph") else f'{c.get("wind_dir","")} {c["wind_mph"]} mph'.strip()
    if c.get("gust_mph"): wind += f', gusts {c["gust_mph"]}'
    obs = t_ak(c.get("time"))
    obs_s = obs.strftime("%-I:%M %p ") + tzlab(c.get("time")) if obs else ""
    cells = []
    for i, h in enumerate(hrs[:24]):
        pop = h.get("pop") or 0
        cells.append(f'<div class="h"><div class="t">{e(hm(h["t"]))}</div>{icon_for(h.get("icon"))}'
                     f'<div class="v">{deg(h.get("temp_f"))}</div><div class="p">{str(pop) + "%" if pop >= 10 else ""}</div></div>')
    w = d.get("widget") or {}
    hi, lo = w.get("today_high_f"), w.get("today_low_f")
    hi_l = w.get("hi_label") or "High"
    lo_l = w.get("lo_label") or "Low"
    hilo = ""
    if hi is not None or lo is not None:
        bits = []
        if hi is not None:
            bits.append(f'<span>H:{deg(hi)}</span>')
        if lo is not None:
            bits.append(f'<span>L:{deg(lo)}</span>')
        hilo = f'<div class="hilo" aria-label="High {deg(hi) if hi is not None else "unavailable"}, low {deg(lo) if lo is not None else "unavailable"}">{"  ".join(bits)}</div>'
    return f'''<section class="hero" id="now">
  <h1>Fairbanks</h1>
  <p class="hero-sub">Alaska · Fairbanks Intl Airport</p>
  <div class="hero-main">
    <div class="hero-icon">{icon}</div>
    <div class="big">{deg(c.get("temp_f"))}</div>
  </div>
  <div class="cond">{e(c.get("conditions") or "—")}</div>
  {hilo}
  <div class="meta">{feels}<span>{"" if wind == "Calm" else "Wind "}<b>{e(wind)}</b></span>{f'<span>Humidity <b>{c["humidity"]}%</b></span>' if c.get("humidity") is not None else ""}{f'<span>Pressure <b>{c["pressure_inhg"]:.2f} inHg</b></span>' if c.get("pressure_inhg") is not None else ""}</div>
  <div class="hourly" aria-label="Hourly forecast">{"".join(cells)}</div>
  <div class="upd">Observed {e(obs_s)} · Updated {e(d.get("generated_ak"))}</div>
</section>'''

def sec_alerts(d):
    al = d.get("alerts")
    if al is None: return ""
    if not al:
        return '<section id="alerts" class="card"><h2>NWS alerts</h2><p class="ok">No active watches, warnings or advisories for the Fairbanks Metro Area.</p><p class="muted">Source: <a href="https://www.weather.gov/afg/" rel="noopener">National Weather Service Fairbanks</a>.</p></section>'
    items = []
    for i, a in enumerate(al):
        sev = " sev" if (a.get("severity") in ("Extreme", "Severe")) else ""
        ends = t_ak(a.get("ends"))
        until = (f'<div class="muted">Until {e(ends.strftime("%a %-I:%M %p"))} {tzlab(a.get("ends"))}</div>' if ends else "")
        items.append(f'<div class="alert{sev}" id="alert-{i}"><h3>{e(a.get("event"))}</h3><div>{e(a.get("headline"))}</div>{until}'
                     + f'<details><summary>Details</summary>{alert_body_html(a)}</details></div>')
    return f'<section id="alerts" class="card"><h2>NWS alerts</h2>{"".join(items)}</section>'

def sec_daily(d):
    daily = d.get("daily") or []
    if not daily: return ""
    temps = [p["temp_f"] for p in daily if p.get("temp_f") is not None]
    lo, hi = min(temps), max(temps)
    rows = []
    for p in daily:
        st = t_ak(p["start"])
        left = ((p["temp_f"] - lo) / max(hi - lo, 1)) * 100
        pop = p.get("pop") or 0
        det = p.get("detail") or ""
        rows.append(f'<div class="d"><div class="nm">{e(p["name"])}</div><div>{icon_for(p.get("icon"))}</div>'
                    f'<div>{e(p["short"])}{f" · <span class=muted>{pop}% precip</span>" if pop >= 10 else ""}</div>'
                    f'<div class="rng"><b>{deg(p["temp_f"])}</b></div>'
                    f'{f'<div class="det">{e(det)}</div>' if det else ""}</div>')
    return f'<section id="forecast" class="card days"><h2>7-day forecast</h2>{"".join(rows)}<p class="muted">Source: <a href="https://forecast.weather.gov/MapClick.php?lat=64.8378&lon=-147.7164" rel="noopener">National Weather Service</a> forecast for Fairbanks.</p></section>'

def _row(label, obs, normal, record, year, dep=None):
    return f'<tr><th scope="row">{e(label)}</th><td>{deg(obs)}</td><td>{deg(normal)}</td><td>{deg(dep, plus=True) if dep is not None else "—"}</td><td>{deg(record)}{f" <span class=muted>({e(year)})</span>" if year else ""}</td></tr>'

def sec_climate(d):
    cl = d.get("climate") or {}
    today = cl.get("today"); yday = cl.get("yesterday"); tn = cl.get("today_normals") or {}
    blocks = []
    if today:
        rows = []
        for key, lab in (("maximum", "High"), ("minimum", "Low"), ("average", "Average")):
            x = today.get(key) or {}
            rows.append(_row(lab, x.get("observed"), x.get("normal"), x.get("record"), x.get("record_year"), x.get("departure")))
        tag = "so far today (preliminary, 4 PM report)" if today.get("preliminary") else "today"
        blocks.append(f'<h3 style="margin:.2em 0 .4em;font-size:1.02rem">Today, {e(dayname(today["summary_for"]))} <span class="muted">— {tag}</span></h3>'
                      '<table><thead><tr><th scope="col"><span class="sr">Measure</span></th><th>Observed</th><th>Normal</th><th>Departure</th><th>Record (year)</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>')
    elif tn:
        rows = []
        for key, lab in (("max", "High"), ("min", "Low")):
            x = tn.get(key) or {}
            rows.append(f'<tr><th scope="row">{lab}</th><td>—</td><td>{deg(x.get("normal"))}</td><td>{deg(x.get("record"))} <span class=muted>({e(x.get("record_year"))})</span></td></tr>')
        blocks.append('<h3 style="margin:.2em 0 .4em;font-size:1.02rem">Today</h3><table><thead><tr><th scope="col"><span class="sr">Measure</span></th><th>Observed</th><th>Normal</th><th>Record (year)</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>')
    if yday:
        rows = []
        for key, lab in (("maximum", "High"), ("minimum", "Low")):
            x = yday.get(key) or {}
            rows.append(f'<tr><th scope="row">{lab}</th><td>{deg(x.get("observed"))}</td><td>{deg(x.get("normal"))}</td><td>{deg(x.get("departure"), plus=True)}</td><td>{deg(x.get("record"))} <span class=muted>({e(x.get("record_year"))})</span></td></tr>')
        blocks.append(f'<h3 style="margin:1em 0 .4em;font-size:1.02rem">Yesterday, {e(dayname(yday["summary_for"]))}</h3><table><thead><tr><th scope="col"><span class="sr">Measure</span></th><th>Observed</th><th>Normal</th><th>Departure</th><th>Record (year)</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>')
    if today and "next_max" in today and today.get("normals_for") == "tomorrow":
        nx = today["next_max"]; nn = today.get("next_min") or {}
        blocks.append(f'<p class="muted" style="margin-top:.8em">Tomorrow: normal high {deg(nx.get("normal"))}, record {deg(nx.get("record"))} ({e(nx.get("record_year"))}); normal low {deg(nn.get("normal"))}, record {deg(nn.get("record"))} ({e(nn.get("record_year"))}).</p>')
    rp = (today or yday or {}).get("record_period", "")
    return f'<section id="records" class="card"><h2>Temperature vs normal and record</h2>{"".join(blocks)}<p class="muted">Source: NWS Fairbanks daily climate report (CLIFAI), Fairbanks Intl Airport. Normals 1991–2020{f"; records {e(rp)}" if rp else ""}.</p></section>'

def sec_daylight(d):
    dl = d.get("daylight") or {}
    ch = dl.get("change_min")
    if ch is None: chs = "—"
    elif ch < 0: chs = f"{abs(ch)} min less than yesterday"
    elif ch > 0: chs = f"{ch} min more than yesterday"
    else: chs = "same as yesterday"
    sol = dl.get("solstice") or {}
    rows = "".join(f'<tr><td>{e(dayname(x["date"]))}</td><td>{e(x["sunrise"])}</td><td>{e(x["sunset"])}</td><td>{hmday(x["min"])}</td></tr>' for x in (dl.get("days") or [])[:7])
    sun = ""
    try:
        import graphics as G
        sun = G.sun_arc(dl.get("sunrise"), dl.get("sunset"), day_min=dl.get("min") or dl.get("calc_min"))
    except Exception:
        sun = ""
    return f'''<section id="daylight" class="card"><h2>Daylight</h2>
{sun}
<div class="kv"><div>Sunrise</div><div>{e(dl.get("sunrise"))}</div><div>Sunset</div><div>{e(dl.get("sunset"))}</div>
<div>Daylight today</div><div>{hmday(dl.get("min"))}</div><div>Change</div><div>{e(chs)}</div>
{f'<div>Winter solstice ({e(dayname(sol["date"]))})</div><div>{hmday(sol.get("min"))}</div>' if sol else ""}</div>
<details style="margin-top:10px"><summary>Next 7 days</summary><table><thead><tr><th>Day</th><th>Sunrise</th><th>Sunset</th><th>Daylight</th></tr></thead><tbody>{rows}</tbody></table><p class="muted small">Sunrise and sunset in this table are from the NOAA solar calculation.</p></details>
<p class="muted">Sunrise, sunset and daylight: {e(dl.get("sun_source"))}; daylight amount: {e(dl.get("source"))}.</p></section>'''

def sec_snow(d):
    cl = d.get("climate") or {}
    today = cl.get("today"); yday = cl.get("yesterday")
    kv = []
    if today:
        lab = "Snowfall today (so far)" if today.get("preliminary") else "Snowfall today"
        kv.append((lab, today.get("snow_day")))
    if yday: kv.append(("Snowfall yesterday", yday.get("snow_day")))
    src = today or yday or {}
    if src:
        kv.append(("Snowfall month to date", src.get("snow_mtd")))
    ss = src.get("snow_season") or {}
    depth = (today or {}).get("snow_depth")
    if depth is None: depth = (yday or {}).get("snow_depth")
    def inch(v):
        if v is None: return "—"
        if v == "T": return "Trace"
        return f"{v:g} in"
    rows = "".join(f'<div>{e(k)}</div><div>{inch(v)}</div>' for k, v in kv)
    season = ""
    if ss:
        season = f'<div>Season snowfall (since Jul 1)</div><div>{inch(ss.get("observed"))}</div><div>Season normal</div><div>{inch(ss.get("normal"))}</div>'
    # last 7 days bars from daily history + CLI
    hist = [x for x in (d.get("daily_history") or [])]
    items = []
    cli_by_date = {}
    if today: cli_by_date[today["summary_for"]] = today.get("snow_day")
    if yday: cli_by_date[yday["summary_for"]] = yday.get("snow_day")
    for x in hist:
        v = x.get("snow_in")
        if v is None and x["date"] in cli_by_date: v = cli_by_date[x["date"]]
        items.append((dt.date.fromisoformat(x["date"]).strftime("%-m/%-d"), v))
    items = [x for x in items if x[1] is not None][-8:]
    chart = svg_bars(items, title="Daily snowfall, past days", unit='"') if items else ""
    stick = rain = ""
    try:
        import graphics as G
        new_snow = (today or {}).get("snow_day")
        if new_snow is None and yday:
            # if today's depth is in and yesterday's too, highlight the increase
            pass
        stick = G.yardstick(depth, new_snow)
        pday = (today or yday or {}).get("precip_day")
        if pday:
            rain = G.rain_gauge(pday, label="Liquid precipitation today" if today and pday is (today or {}).get("precip_day") else "Liquid precipitation")
    except Exception:
        stick = rain = ""
    return f'''<section id="snow" class="card"><h2>Snowfall and snow depth</h2>
<div class="wxg-row g2">{stick}{rain}</div>
<div class="kv">{rows}<div>Snow depth</div><div>{inch(depth)}</div>{season}</div>
{chart}<div class="legend"><span><i style="background:#5ccfe6"></i>Daily snowfall (in), T = trace</span></div>
<p class="muted">Source: NWS Fairbanks daily climate report; earlier days from NOAA RCCs ACIS. Snow depth is measured at 3 AM.</p></section>'''

def sec_windchill(d):
    c = d.get("current") or {}
    wc = c.get("wind_chill_f")
    wind = "Calm" if not c.get("wind_mph") else f'{c.get("wind_dir","")} {c["wind_mph"]} mph'.strip()
    note = ""
    if wc is not None:
        if wc <= -60: note = "Frostbite on exposed skin can occur in 5 minutes or less."
        elif wc <= -40: note = "Frostbite on exposed skin possible in 10 minutes. Dress in layers."
        elif wc <= -20: note = "Frostbite possible in 30 minutes on exposed skin."
        elif wc <= 0: note = "Dress warmly; cover exposed skin in wind."
    # next hours wind chill from hourly forecast temps + wind
    rows = []
    for h in (d.get("hourly") or [])[:12:2]:
        w = h.get("wind") or ""
        import re
        nums = [int(x) for x in re.findall(r"\d+", w)]
        mph = max(nums) if nums else 0
        tf = h.get("temp_f")
        val = tf
        if tf is not None and mph > 3 and tf <= 50:
            val = 35.74 + 0.6215*tf - 35.75*mph**0.16 + 0.4275*tf*mph**0.16
        rows.append(f'<tr><td>{e(hm(h["t"]))}</td><td>{deg(tf)}</td><td>{e(w)}</td><td>{deg(val)}</td></tr>')
    art = ""
    try:
        import graphics as G
        series = G.wind_series((d.get("hourly_history") or [])[-16:] or (d.get("hourly") or [])[:16])
        art = '<div class="wxg-row g2">' + G.frost_gauge(c.get("temp_f"), wc) + G.wind_rose(c.get("wind_mph"), c.get("wind_deg"), c.get("gust_mph"), c.get("wind_dir") or "") + "</div>" + series
    except Exception:
        art = ""
    return f'''<section id="windchill" class="card"><h2>Wind chill</h2>
{art}
<div style="display:flex;align-items:baseline;gap:12px"><div style="font-size:2.6rem;font-weight:300">{deg(wc)}</div><div class="muted">now · air {deg(c.get("temp_f"))} · {"wind " if wind != "Calm" else ""}{e(wind.lower() if wind == "Calm" else wind)}</div></div>
{f'<p>{e(note)}</p>' if note else ''}
<table><thead><tr><th>Hour</th><th>Temp</th><th>Wind</th><th>Wind chill</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p class="muted">NWS wind chill formula applied to the observed and forecast temperature and wind.</p></section>'''

AQI_CLASS = {"Good": "aqi-good", "Moderate": "aqi-mod", "Unhealthy for Sensitive Groups": "aqi-usg", "Unhealthy": "aqi-unh", "Very Unhealthy": "aqi-vunh", "Hazardous": "aqi-haz"}
def sec_air(d):
    aq = d.get("air_quality") or {}
    sites = aq.get("sites") or []
    rows = []
    for s in sites:
        t = t_ak(s["time"])
        rows.append(f'<tr><td>{e(s["name"])}</td><td>{num(s.get("pm25"))}</td><td>{num(s.get("nowcast"))}</td><td><span class="pill {AQI_CLASS.get(s.get("category"), "")}">{s.get("aqi") if s.get("aqi") is not None else "—"} · {e(s.get("category"))}</span></td><td class="muted">{e(t.strftime("%-I %p")) if t else ""}</td></tr>')
    inv = aq.get("inversion")
    inv_html = ""
    if inv:
        t = t_ak(inv["time"])
        inv_html = f'''<h3 style="margin:1em 0 .3em;font-size:1.02rem">Inversion</h3><div class="kv"><div>{e(inv["strength"])}</div><div>{inv["diff_f"]:+.1f}°F</div>
<div>3 m (10 ft) above ground</div><div>{inv["t3m_f"]:.1f}°F</div><div>23 m (75 ft) above ground</div><div>{inv["t23m_f"]:.1f}°F</div></div>
<p class="muted small">{e(inv["site"])}, {e(t.strftime("%-I %p")) if t else ""} {tzlab(inv["time"])}. Difference between 23 m and 3 m; a positive value means warmer air aloft (an inversion), which traps smoke and exhaust near the ground.</p>'''
    hist = aq.get("ncore_history") or []
    chart = ""
    if hist:
        pts = [(i, x["pm25"]) for i, x in enumerate(hist)]
        xt = []
        for i, x in enumerate(hist):
            t = t_ak(x["t"])
            if t.hour in (0, 12) and t.minute == 0: xt.append((i, t.strftime("%-m/%-d ") + t.strftime("%-I%p").lower()))
        chart = svg_lines([{"name": "PM2.5", "pts": pts, "color": "#0b4f6c"}], xt, height=220, unit="",
                          hlines=[{"v": 35, "label": "35 µg/m³ (24-hr standard)", "short": "35 µg/m³ std", "color": "#c2410c"}], ymin=0, title="Fairbanks NCore hourly PM2.5")
    art = ""
    try:
        import graphics as G
        site = next((s for s in sites if s.get("id") == "Ncore"), sites[0] if sites else None)
        stack = G.smokestack((site or {}).get("aqi"), (site or {}).get("category"), (site or {}).get("nowcast") or (site or {}).get("pm25"), (site or {}).get("name")) if site else ""
        tower = G.inversion_tower(inv["t3m_f"], inv["t23m_f"], inv.get("diff_f"), inv.get("site")) if inv else ""
        art = f'<div class="wxg-row g2">{stack}{tower}</div>'
    except Exception:
        art = ""
    return f'''<section id="air" class="card"><h2>Air quality and inversion</h2>
{art}
<table><thead><tr><th>Monitor</th><th>PM2.5 hourly µg/m³</th><th>NowCast</th><th>AQI (NowCast)</th><th>Hour</th></tr></thead><tbody>{"".join(rows) or '<tr><td colspan="5">No recent data</td></tr>'}</tbody></table>
{inv_html}{chart}
<p class="muted">Source: <a href="https://dec.alaska.gov/air/air-monitoring/" rel="noopener">Alaska DEC</a> preliminary monitoring data. AQI is calculated from the EPA PM2.5 NowCast; advisories: <a href="https://dec.alaska.gov/Applications/Air/airtoolsweb/Advisories/" rel="noopener">DEC air advisories</a>.</p></section>'''

def kp_label(kp):
    if kp is None: return ""
    if kp < 3: return "Quiet"
    if kp < 4: return "Unsettled"
    if kp < 5: return "Active"
    if kp < 6: return "G1 minor storm"
    if kp < 7: return "G2 moderate storm"
    if kp < 8: return "G3 strong storm"
    return "Severe storm"

def sec_aurora(d):
    au = d.get("aurora") or {}
    kp = au.get("kp_now")
    prob = au.get("ovation_prob")
    rows = []
    for x in au.get("kp_forecast") or []:
        t = t_ak(x["t"]); t2 = t + dt.timedelta(hours=3)
        kind = {"observed": "observed", "estimated": "estimated", "predicted": "forecast"}.get(x.get("kind"), x.get("kind"))
        rows.append(f'<tr><td>{e(t.strftime("%a %-I %p"))}–{e(t2.strftime("%-I %p"))}</td><td>{x["kp"]:.2f}'.rstrip("0").rstrip(".") + f'</td><td>{e(kp_label(x["kp"]))}{" (" + e(x["scale"]) + ")" if x.get("scale") and x.get("scale") not in kp_label(x["kp"]) else ""}</td><td class="muted">{e(kind)}</td></tr>')
    return f'''<section id="aurora" class="card"><h2>Aurora forecast</h2>
<div class="grid c2" style="gap:10px"><div class="kv"><div>Planetary Kp now</div><div>{(f"{kp:.2f}".rstrip("0").rstrip(".")) if kp is not None else "—"} <span class="muted">{e(kp_label(kp))}</span></div>
<div>OVATION aurora probability overhead</div><div>{f"{prob}%" if prob is not None else "—"}</div></div></div>
<details style="margin-top:8px"><summary>3-hour Kp, observed and forecast</summary><table><thead><tr><th>Period (AK)</th><th>Kp</th><th>Activity</th><th><span class="sr">Type</span></th></tr></thead><tbody>{"".join(rows)}</tbody></table></details>
<p class="muted">Source: <a href="https://www.swpc.noaa.gov/" rel="noopener">NOAA Space Weather Prediction Center</a>. Fairbanks sits under the auroral oval, so Kp 2–3 is often enough on a dark, clear night. More: <a href="https://akadventure.net/aurora-viewing/">Northern Lights viewing guide</a>.</p></section>'''

def sec_charts(d):
    hh = d.get("hourly_history") or []
    dh = d.get("daily_history") or []
    cl = d.get("climate") or {}
    tn = cl.get("today_normals") or {}
    out = []
    if hh:
        pts = [(i, x["temp_f"]) for i, x in enumerate(hh)]
        dew = [(i, x.get("dew_f")) for i, x in enumerate(hh)]
        xt = []
        for i, x in enumerate(hh):
            t = t_ak(x["t"])
            if t.hour == 0: xt.append((i, t.strftime("%a %-m/%-d")))
        hl = []
        if tn.get("max", {}).get("normal") is not None: hl.append({"v": tn["max"]["normal"], "label": f'Normal high {deg(tn["max"]["normal"])}', "color": "#c2410c"})
        if tn.get("min", {}).get("normal") is not None: hl.append({"v": tn["min"]["normal"], "label": f'Normal low {deg(tn["min"]["normal"])}', "color": "#0a6a82"})
        c = svg_lines([{"name": "Temp", "pts": pts, "color": "#ffb000", "w": 2.6}, {"name": "Dew point", "pts": dew, "color": "#5ccfe6", "dash": "5 4", "w": 1.8}], xt, hlines=hl, title="Hourly temperature at Fairbanks Intl Airport, past 7 days")
        out.append(f'<div><h3 style="margin:.2em 0 .4em;font-size:1.02rem">Hourly temperature, past 7 days</h3>{c}<div class="legend"><span><i style="background:#ffb000"></i>Temperature</span><span><i style="background:#5ccfe6"></i>Dew point</span></div></div>')
    rows = [x for x in dh if x.get("max_f") is not None]
    today = cl.get("today")
    if today and today.get("maximum", {}).get("observed") is not None and (not rows or rows[-1]["date"] < today["summary_for"]):
        rows = rows + [{"date": today["summary_for"], "max_f": today["maximum"].get("observed"), "min_f": today.get("minimum", {}).get("observed")}]
    if rows:
        trs = "".join(f'<tr><td>{e(dayname(x["date"]))}</td><td>{deg(x.get("max_f"))}</td><td>{deg(x.get("min_f"))}</td><td>{("T" if x.get("snow_in") == "T" else num(x.get("snow_in")))}</td><td>{num(x.get("snwd_in"), 0)}</td></tr>' for x in rows[-8:])
        out.append(f'<div><h3 style="margin:.2em 0 .4em;font-size:1.02rem">Daily highs and lows</h3><table><thead><tr><th>Day</th><th>High</th><th>Low</th><th>Snow (in)</th><th>Depth (in)</th></tr></thead><tbody>{trs}</tbody></table></div>')
    return f'<section id="history" class="card"><h2>Past 7 days</h2><div class="grid c2">{"".join(out)}</div><p class="muted">Hourly: NOAA Aviation Weather Center METARs, PAFA. Daily: NOAA RCCs ACIS and NWS climate report.</p></section>'

def sec_stations(d):
    st = d.get("stations") or []
    if not st: return ""
    temps = [s["temp_f"] for s in st]
    lo, hi = min(temps), max(temps)
    trs = []
    for s in sorted(st, key=lambda s: s["temp_f"]):
        t = t_ak(s["time"])
        cls = "stat-lo" if s["temp_f"] == lo else ("stat-hi" if s["temp_f"] == hi else "")
        trs.append(f'<tr class="{cls}"><td>{e(s["name"])} <span class="muted small">({e(s["id"])})</span></td><td>{t1(s["temp_f"])}°</td><td>{(s["temp_f"]-32)*5/9:.1f}°</td><td>{s["elev_ft"] or "—"}</td><td class="muted">{e(t.strftime("%-I:%M %p")) if t else ""}</td></tr>')
    spread = hi - lo
    return f'''<section id="stations" class="card"><h2>Fairbanks area station temperatures</h2>
<p class="muted">Coldest {t1(lo)}°F · warmest {t1(hi)}°F · spread {t1(spread)}°F. Hill and ridge stations often read warmer than the valley floor during inversions.</p>
<div style="overflow-x:auto"><table><thead><tr><th>Station</th><th>°F</th><th>°C</th><th>Elev (ft)</th><th>Time</th></tr></thead><tbody>{"".join(trs)}</tbody></table></div>
<p class="muted">Source: National Weather Service <a href="https://api.weather.gov/" rel="noopener">api.weather.gov</a> station observations (airports, cooperative, CWOP and road-weather stations reporting in the last 3 hours). For a wider station list, see <a href="https://swingleydev.com/weather/local_weather.php" rel="noopener">Swingley Development’s Fairbanks area temperatures</a>.</p></section>'''

def render_page(d):
    c = d.get("current") or {}
    title = "Fairbanks Weather: Current Conditions, Hourly & 7-Day Forecast, Snow, Daylight & Aurora"
    desc = "Live Fairbanks, Alaska weather: current temperature and hourly forecast, 7-day outlook, NWS alerts, temperature vs normal and record, daylight, snowfall and snow depth, wind chill, air quality, inversion and aurora forecast."
    gen = d.get("generated", "")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": PAGE_URL + "#webpage", "url": PAGE_URL, "name": "Fairbanks Weather", "description": desc,
         "inLanguage": "en-US", "dateModified": gen, "isPartOf": {"@type": "WebSite", "name": "AK Adventure", "url": "https://akadventure.net/"},
         "about": {"@type": "City", "name": "Fairbanks", "containedInPlace": {"@type": "State", "name": "Alaska"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "AK Adventure", "item": "https://akadventure.net/"},
            {"@type": "ListItem", "position": 2, "name": "Fairbanks Weather", "item": PAGE_URL}]},
        {"@type": "Place", "@id": PAGE_URL + "#place", "name": "Fairbanks, Alaska",
         "geo": {"@type": "GeoCoordinates", "latitude": 64.8378, "longitude": -147.7164},
         "containedInPlace": {"@type": "State", "name": "Alaska"}},
        {"@type": "Dataset", "@id": PAGE_URL + "#dataset", "name": "Fairbanks weather observations and forecasts",
         "description": desc, "url": PAGE_URL, "license": "https://www.weather.gov/disclaimer",
         "creator": {"@type": "Organization", "name": "AK Adventure", "url": "https://akadventure.net/"},
         "spatialCoverage": {"@id": PAGE_URL + "#place"},
         "distribution": [
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGE_URL + "data.json"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGE_URL + "widget.json"}]}]}
    jumps = [("#now", "Now"), ("#coldest", "Coldest now"), ("#home", "Home stations"), ("#areas", "Nearby"), ("#forecast", "7-day"), *([("#aviation", "Aviation")] if d.get("aviation") else []), ("#alerts", "Alerts"),
             ("#records", "Normals & records"), ("#daylight", "Daylight"), ("#hdd", "Degree days"), ("#snow", "Snow"),
             ("#windchill", "Wind chill"), ("#air", "Air quality"), ("#aurora", "Aurora"), ("#cams", "Webcams"),
             ("#history", "Past 7 days"), ("#stations", "Area stations")]
    body = "\n".join([
        sec_widget(d),
        sec_coldest(d),
        sec_home(d),
        sec_areas(d),
        '<nav class="jump" aria-label="Sections">' + "".join(f'<a href="{h}">{e(t)}</a>' for h, t in jumps) + '</nav>',
        sec_alerts(d),
        sec_daily(d),
        av_prefs.wrap(sec_aviation(d) + "\n" + sec_avsearch("")),  # v1.3.12: just below the 7-day forecast
        '<div class="grid c2">' + sec_climate(d) + sec_daylight(d) + '</div>',
        sec_hdd(d),
        '<div class="grid c2">' + sec_snow(d) + sec_windchill(d) + '</div>',
        sec_air(d),
        sec_aurora(d),
        sec_cams(d),
        sec_charts(d),
        sec_stations(d),
        av_prefs.switch_html(),
    ])
    nav = "".join(f'<a href="{u}">{e(t)}</a>' for u, t in NAV)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{PAGE_URL}">
<meta name="theme-color" content="#0a1016">
<meta name="wx-generated" content="{e(gen)}">
<meta property="og:type" content="website"><meta property="og:title" content="Fairbanks Weather"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{PAGE_URL}"><meta property="og:site_name" content="AK Adventure">
<meta property="og:image" content="https://akadventure.net/fairbanks-weather/og.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Fairbanks, Alaska weather">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Fairbanks Weather">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="https://akadventure.net/fairbanks-weather/og.jpg">
<link rel="icon" href="/fairbanks-weather/favicon.svg" type="image/svg+xml">
{av_prefs.AV_HEAD}
<script type="application/ld+json">{json.dumps(ld, separators=(",", ":"))}</script>
<style>{CSS}</style>
<script>(function(){{try{{if(localStorage.getItem('fbxw-app-banner')==='off')document.documentElement.classList.add('wx-app-off')}}catch(e){{}}var ua=navigator.userAgent||'';if(/Android/i.test(ua)&&!/Windows/i.test(ua))document.documentElement.classList.add('wx-android');else if(/iPhone|iPad|iPod/i.test(ua)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))document.documentElement.classList.add('wx-ios');if(window.navigator.standalone||(window.matchMedia&&window.matchMedia('({{display-mode: standalone}})').matches))document.documentElement.classList.add('wx-standalone','wx-app-off');try{{if(localStorage.getItem('fbxw-home-stations')==='on')document.documentElement.classList.add('home-on')}}catch(e){{}}}})();</script>
</head><body>
<header class="top"><div class="in"><a class="brand" href="https://akadventure.net/">AK Adventure</a><nav aria-label="Primary">{nav}</nav></div></header>
<main>
<aside class="appban" id="appban" aria-label="Fairbanks Weather app">
<svg class="ico" viewBox="0 0 40 40" aria-hidden="true" focusable="false"><rect x="10" y="2" width="20" height="36" rx="4.5" fill="#0f2a38"/><rect x="12.2" y="6" width="15.6" height="24" rx="1.6" fill="#163445"/><circle cx="24.2" cy="12.2" r="3.1" fill="#ffb000"/><path d="M14.2 24.2h10.2a3 3 0 0 0 .45-5.95 4.3 4.3 0 0 0-8.15-1.05A3.25 3.25 0 0 0 14.2 24.2z" fill="#c9d6e2"/><circle cx="20" cy="33.6" r="1.35" fill="#5ccfe6"/></svg>
<div class="txt"><strong class="t-and">Get the Fairbanks Weather app for Android</strong>
<strong class="t-ios">Add Fairbanks Weather to your iPhone</strong>
<strong class="t-alt">Get the Fairbanks Weather app</strong>
<span class="hint and">Install the APK, then add a widget from your home screen.</span>
<span class="hint ios">Opens like an app from your Home Screen. Tap Open app, then Share and Add to Home Screen. Works offline with the last update.</span>
<span class="hint alt">On iPhone, open the app in Safari and add it to your Home Screen. On Android, download the app for home-screen widgets.</span></div>
<a class="dl apk" href="https://akadventure.net/apps/fairbanks-weather.apk" rel="nofollow" download>Download</a>
<a class="dl ios" href="https://akadventure.net/fairbanks-weather/app/">Open app</a>
<a class="gh" href="https://github.com/chenawebworks-max/fairbanks-weather/releases/tag/v1.3.12">GitHub v1.3.12</a>
<button type="button" class="x" id="appban-x" aria-label="Dismiss">&times;</button>
</aside>
{body}
</main>
<footer class="foot"><div class="in">
<p>Data: National Weather Service (observations, forecasts, alerts and daily climate report), NOAA Aviation Weather Center (METAR and TAF), FreeFlightMap (PAFA NOTAMs, from FAA data), the Citizen Weather Observer Program, APRS-IS and Ambient Weather Network public stations (unofficial home stations), NOAA Regional Climate Centers ACIS, Alaska DEC air monitoring, and NOAA Space Weather Prediction Center. Observations are preliminary and may be revised.</p>
<p><a href="https://akadventure.net/">AK Adventure</a> · <a href="https://akadventure.net/aurora-viewing/">Northern Lights</a> · <a href="https://akridereport.akadventure.net/">Alaska Ride Report</a> · <a href="/fairbanks-weather/data.json">Weather data (JSON)</a> · <a href="https://github.com/chenawebworks-max/fairbanks-weather">GitHub</a></p>
<p class="byline"><a href="https://chenawebworks.com" rel="noopener">by Chena Web Works</a></p>
</div></footer>
<script>{av_prefs.AV_JS}</script>
<script>{JS}</script>
</body></html>'''

# Colorful aurora (must override the earlier plain sec_aurora).
from ui_extras import sec_aurora as sec_aurora
