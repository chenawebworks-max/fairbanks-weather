"""Installable Fairbanks Weather home-screen web app (PWA) for iPhone and others."""
import html, json, os, shutil
from pathlib import Path
from av_ui import sec_aviation, CSS as AV_CSS, JS as _AV_JS
from av_search import sec_avsearch, AVS_CSS
import av_prefs
import est_ui
from home_cap import net_label, age_text, css as _cap_css, JS as _CAP_JS
from map_ui import MAP_CSS, MAP_JS, map_button, map_panel

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = ImageDraw = None

def e(x):
    return html.escape("" if x is None else str(x), quote=True)

def deg(v):
    if v is None:
        return "—"
    try:
        return f"{round(float(v))}°"
    except (TypeError, ValueError):
        return "—"

def deg1(v):
    if v is None:
        return "—"
    try:
        return f"{float(v):.1f}°"
    except (TypeError, ValueError):
        return "—"

def fmt_kp(kp):
    if kp is None:
        return "—"
    t = f"{float(kp):.1f}"
    return t[:-2] if t.endswith(".0") else t

def hour_label(iso):
    from render import t_ak
    t = t_ak(iso)
    return t.strftime("%-I%p").lower().replace("m", "") if t else ""

def write_icons(app_dir):
    bundled = Path(__file__).with_name("pwa-icons")
    names = ("icon-192.png", "icon-512.png", "apple-touch-icon.png")
    if all((bundled / n).is_file() for n in names):
        for n in names:
            src, dst = bundled / n, Path(app_dir) / n
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
        return
    if Image is None:
        raise RuntimeError("PWA icons missing and Pillow is not installed")
    def mark(size):
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = int(size * 0.22)
        d.rounded_rectangle((0, 0, size - 1, size - 1), radius=r, fill=(10, 16, 22, 255))
        # sun
        cx, cy = int(size * 0.64), int(size * 0.36)
        sr = int(size * 0.13)
        d.ellipse((cx - sr, cy - sr, cx + sr, cy + sr), fill=(255, 176, 0, 255))
        # cloud
        cy2, cr = int(size * 0.68), int(size * 0.14)
        d.ellipse((int(size * 0.22) - cr, cy2 - cr, int(size * 0.22) + cr, cy2 + cr), fill=(201, 214, 226, 255))
        d.ellipse((int(size * 0.42) - int(cr * 1.2), cy2 - int(cr * 1.35), int(size * 0.42) + int(cr * 1.2), cy2 + int(cr * 0.9)), fill=(201, 214, 226, 255))
        d.ellipse((int(size * 0.62) - cr, cy2 - cr, int(size * 0.62) + cr, cy2 + cr), fill=(201, 214, 226, 255))
        d.rounded_rectangle((int(size * 0.18), cy2 - int(cr * 0.2), int(size * 0.72), cy2 + int(cr * 0.85)), radius=int(cr * 0.5), fill=(201, 214, 226, 255))
        return im
    mark(192).save(os.path.join(app_dir, "icon-192.png"), "PNG")
    mark(512).save(os.path.join(app_dir, "icon-512.png"), "PNG")
    mark(180).save(os.path.join(app_dir, "apple-touch-icon.png"), "PNG")

def kp_dial_svg(kp, size=120):
    value = 0 if kp is None else max(0, min(9, float(kp)))
    cx, cy, r, stroke = size / 2, size * 0.58, size * 0.38, size * 0.11
    start, sweep = 150, 240
    def pt(ang_deg, rad):
        import math
        a = math.radians(ang_deg)
        return cx + rad * math.cos(a), cy + rad * math.sin(a)
    stops = [0, 2, 3, 3.5, 4, 5, 6, 7, 8, 9]
    colors = ["#22c55e", "#22c55e", "#4ade80", "#a3e635", "#facc15", "#f59e0b", "#f97316", "#ef4444", "#dc2626", "#c026d3"]
    arcs = []
    for i in range(len(stops) - 1):
        a0 = start + sweep * (stops[i] / 9)
        a1 = start + sweep * (stops[i + 1] / 9)
        x0, y0 = pt(a0, r)
        x1, y1 = pt(a1, r)
        large = 1 if (a1 - a0) > 180 else 0
        arcs.append(f'<path d="M {x0:.1f} {y0:.1f} A {r:.1f} {r:.1f} 0 {large} 1 {x1:.1f} {y1:.1f}" fill="none" stroke="{colors[i+1]}" stroke-width="{stroke:.1f}" stroke-linecap="butt"/>')
    needle = ""
    if kp is not None:
        ang = start + sweep * (value / 9)
        x1, y1 = pt(ang, r - stroke * 1.15)
        x2, y2 = pt(ang, r + stroke * 0.85)
        needle = f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#fff" stroke-width="{max(3, size*0.035):.1f}" stroke-linecap="round"/><circle cx="{x2:.1f}" cy="{y2:.1f}" r="{max(3, size*0.03):.1f}" fill="#fff"/>'
    num = fmt_kp(kp)
    return (
        f'<svg class="dial" viewBox="0 0 {size} {size}" width="{size}" height="{size}" aria-hidden="true">'
        f'<path d="M {pt(start, r)[0]:.1f} {pt(start, r)[1]:.1f} A {r:.1f} {r:.1f} 0 1 1 {pt(start+sweep, r)[0]:.1f} {pt(start+sweep, r)[1]:.1f}" fill="none" stroke="rgba(32,42,54,.4)" stroke-width="{stroke:.1f}" stroke-linecap="round"/>'
        + "".join(arcs) + needle +
        f'<text x="{cx}" y="{cy + size*0.02}" text-anchor="middle" fill="#fff" font-size="{size*0.28:.0f}" font-weight="700" font-family="system-ui,sans-serif">{e(num)}</text>'
        f'<text x="{cx}" y="{cy + size*0.18}" text-anchor="middle" fill="#d8e8f2" font-size="{size*0.11:.0f}" font-weight="700" font-family="system-ui,sans-serif">Kp</text>'
        "</svg>"
    )

def chance_color(ch):
    return {"Fair": "#b8ffc4", "Good": "#d4ff6a", "Great": "#ff9ae3"}.get(ch, "#c5d4e8")

def icon_slug(icon):
    s = (icon or "").lower().replace("-", "_")
    if "," in s:
        s = s.split(",", 1)[0]
    s = s.replace("/", "_")
    if s and not s.startswith("day_") and not s.startswith("night_"):
        s = "day_" + s
    slug = "wx_" + (s or "day_bkn")
    return slug

def icon_src(icon):
    slug = icon_slug(icon)
    bundled = Path(__file__).with_name("pwa-icons") / "wx" / (slug + ".png")
    if not bundled.is_file():
        slug = "wx_night_bkn" if "night" in slug else "wx_day_bkn"
        if not (Path(__file__).with_name("pwa-icons") / "wx" / (slug + ".png")).is_file():
            slug = "wx_default"
    return "wx/" + slug + ".png"

def pair_daily(daily):
    """Combine NWS day + night periods into one row per calendar day."""
    rows = []
    i = 0
    items = list(daily or [])
    while i < len(items):
        p = items[i] or {}
        daytime = bool(p.get("day", True))
        night = None
        if daytime and i + 1 < len(items) and not (items[i + 1] or {}).get("day", True):
            night = items[i + 1]
        name = (p.get("name") or "").strip()
        low = name.lower()
        if low in ("today", "this afternoon", "this morning"):
            label = "Today"
        elif low in ("tonight", "this evening", "overnight"):
            label = "Tonight"
        else:
            tt = None
            try:
                from render import t_ak
                tt = t_ak(p.get("start"))
            except Exception:
                tt = None
            label = tt.strftime("%a") if tt else (name.replace(" Night", "").replace(" Afternoon", "")[:3] or name)
        hi = p.get("temp_f") if daytime else None
        lo = (night or {}).get("temp_f") if night else (None if daytime else p.get("temp_f"))
        rows.append({"label": label, "short": p.get("short") or "", "icon": p.get("icon") or "", "hi": hi, "lo": lo})
        i += 2 if (daytime and night is not None) else 1
    return rows

CSS = r"""
:root{--bg:#0a1016;--card:#0f2a38;--ink:#f2f8fb;--mut:#8aa8b5;--acc:#5ccfe6;--line:#1c3a4a}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;-webkit-text-size-adjust:100%}
body{padding:0 0 calc(48px + env(safe-area-inset-bottom,0px))}
header{position:sticky;top:0;z-index:5;background:rgba(10,16,22,.92);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);padding:calc(10px + env(safe-area-inset-top,0px)) calc(16px + env(safe-area-inset-right,0px)) 10px calc(16px + env(safe-area-inset-left,0px));display:flex;align-items:center;gap:10px}
header .titles{flex:1;min-width:0}
header h1{font-size:1.15rem;margin:0;line-height:1.2}
header .by{margin:1px 0 0;font-size:.7rem;font-weight:500;color:var(--mut)}
header .by a{color:var(--mut);text-decoration:none}
header button{background:transparent;border:0;color:var(--acc);font-weight:700;font-size:.95rem;padding:8px}
.tip{margin:10px 16px 0;padding:10px 12px;border-radius:12px;background:#132433;color:#d8e8f2;font-size:.9rem}
.tip strong{display:block;margin-bottom:2px}
.offline{display:none;margin:10px 16px 0;padding:8px 12px;border-radius:10px;background:#3a1c1c;color:#ffd166;font-size:.88rem}
body.is-offline .offline{display:block}
.hero{margin:12px 16px;padding:16px;border-radius:18px;background:linear-gradient(180deg,#163445,#0f2a38)}
.hero .place{color:var(--mut);font-weight:700;font-size:.9rem}
.hero .row{display:flex;align-items:center;gap:8px}
.hero .temp{font-size:4.2rem;font-weight:800;letter-spacing:-2px;line-height:1}
.hero .cond{font-weight:700;font-size:1.15rem}
.hero .hilo,.hero .upd{color:var(--mut);margin-top:4px}
.hours{display:flex;gap:8px;overflow-x:auto;padding:4px 16px 8px;-webkit-overflow-scrolling:touch}
.h{flex:0 0 68px;background:#0f2a38;border-radius:14px;padding:8px 4px;text-align:center}
.h .t{color:var(--mut);font-size:.78rem}
.h .v{font-weight:700;font-size:1.05rem}
.h .p{color:#9fe3f5;font-size:.75rem}
.card{margin:12px 16px;padding:14px 16px;border-radius:18px;background:var(--card)}
.card h2{margin:0 0 8px;font-size:1.05rem;color:var(--acc)}
.alert{background:#3a1c1c}
.alert h2,.alert .ev{color:#ffd166}
.alert summary{list-style:none;cursor:pointer}.alert summary::-webkit-details-marker{display:none}.al-tap{font-size:.8rem;color:#ffd166;opacity:.85}.alert details[open] .al-tap{display:none}.al-until{margin:4px 0;color:#f2c9a0;font-size:.9rem}.al-body p{margin:8px 0;line-height:1.45}.al-body h4{margin:12px 0 4px;color:#ffd166}.al-meta,.al-areas{font-size:.88rem;color:#e6c9c0}.alert a{color:#9fe3f5}
.rowl{display:flex;justify-content:space-between;gap:10px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,.06);align-items:center}
.rowl:last-child{border-bottom:0}
.rowl .nm{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rowl .tf{flex:0 0 4.6rem;text-align:right;color:var(--acc);font-weight:700;white-space:nowrap}
.dayrow{display:grid;grid-template-columns:minmax(0,1fr) 36px 52px 52px;align-items:center;gap:8px;padding:8px 0;border-bottom:1px solid rgba(255,255,255,.06)}
.dayrow:last-child{border-bottom:0}
.dayrow .lab{font-weight:700;line-height:1.2}
.dayrow .cond{font-size:.8rem;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dayrow img{width:36px;height:36px;display:block}
.dayrow .hi{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
.dayrow .lo{text-align:right;color:var(--mut);font-variant-numeric:tabular-nums}
.dayhead{display:grid;grid-template-columns:minmax(0,1fr) 36px 52px 52px;gap:8px;color:var(--mut);font-size:.78rem;padding:0 0 4px}
.dayhead span:nth-child(3),.dayhead span:nth-child(4){text-align:right}
.foot .by a{color:#9fb6c4;text-decoration:none}
.citizen{color:#ffd48a}
.aurora{background:radial-gradient(90% 80% at 18% 0%,rgba(40,255,120,.35),transparent 55%),#0a1a16}
.aurora.great{background:radial-gradient(90% 80% at 15% 0%,rgba(30,255,110,.45),transparent 52%),radial-gradient(75% 85% at 90% 5%,rgba(255,40,200,.35),transparent 52%),#140318}
.aurora-top{display:flex;gap:12px;align-items:center}
.aurora .chance{font-size:1.25rem;font-weight:800}
.aurora .outlook{color:#d8e8f2}
.periods{display:flex;gap:6px;margin-top:10px;overflow-x:auto}
.periods span{flex:1;text-align:center;font-weight:700;font-size:.82rem;white-space:nowrap}
.cams{display:grid;gap:10px}
.cams figure{margin:0;background:#0b1520;border-radius:14px;overflow:hidden}
.cams img{width:100%;aspect-ratio:4/3;object-fit:cover;display:block}
.cams figcaption{padding:8px 10px;font-size:.85rem;color:#b9d3df}
.cams a{color:#8fdcf2}
.av{background:#0f2a38}.av h2{display:flex;align-items:center;flex-wrap:wrap}
"""
CSS = CSS + AV_CSS + AVS_CSS + """
.toggle{display:flex;align-items:center;gap:8px;margin:0 0 8px;font-size:.9rem;color:var(--mut)}
.toggle input{accent-color:var(--acc)}
.muted{color:var(--mut);font-size:.85rem}
.foot{margin:20px 16px;color:var(--mut);font-size:.8rem}
.foot a{color:#e8f3f7}
html.home-off .home-only{display:none}
.rowl.citizen .nm{white-space:normal;overflow:visible;text-overflow:clip;line-height:1.35}
.rowl .tm{color:var(--mut);font-size:.8rem}
.rowl .badge-un{display:inline-block;font-size:.68rem;font-weight:700;color:#ffd48a;border:1px solid #6b5220;background:#3a2c12;border-radius:999px;padding:0 7px;margin-left:6px;vertical-align:middle}
"""
CSS = CSS + _cap_css("html:not(.home-off)") + MAP_CSS + av_prefs.AV_CSS + est_ui.EST_CSS + ".mapwrap .mapfoot a{color:#8fdcf2}"


JS = r"""
(function(){
  var DATA_URL='../data.json';
  function $(id){return document.getElementById(id)}
  function deg(v){ if(v==null||v==='') return '—'; return Math.round(Number(v))+'\u00b0'; }
  function fmtKp(kp){ if(kp==null) return '—'; var t=Number(kp).toFixed(1); return t.endsWith('.0')?t.slice(0,-2):t; }
  function hour(iso){
    try{ var d=new Date(iso); return new Intl.DateTimeFormat('en-US',{timeZone:'America/Anchorage',hour:'numeric'}).format(d).toLowerCase().replace(' ',''); }catch(e){return ''}
  }
  function apply(d, offline){
    document.body.classList.toggle('is-offline', !!offline);
    if(!d) return;
    var cur=d.current||{};
    var el;
    if((el=$('temp')) && cur.temp_f!=null) el.textContent=deg(cur.temp_f);
    if((el=$('cond')) && cur.conditions) el.textContent=cur.conditions;
    if((el=$('place')) && cur.station) el.textContent=cur.station;
    var w=d.widget||{};
    var hi=w.today_high_f, lo=w.today_low_f;
    if((el=$('hilo'))) el.textContent=(hi!=null||lo!=null)?('H:'+deg(hi)+'  L:'+deg(lo)):'';
    if((el=$('upd')) && d.generated_ak) el.textContent='Updated '+d.generated_ak;
    var au=d.aurora||{};
    if((el=$('au-chance')) && au.chance){ el.textContent=au.chance+' viewing'; el.style.color=({Fair:'#b8ffc4',Good:'#d4ff6a',Great:'#ff9ae3'}[au.chance]||'#c5d4e8'); }
    if((el=$('au-outlook'))) el.textContent=(au.outlook||'')+(au.kp_now!=null?('  ·  now '+fmtKp(au.kp_now)):'');
    if((el=$('au-dial')) && au.kp_now!=null){ /* keep SSR dial unless we rebuild; leave as-is */ }
    if((el=$('ovation')) && au.ovation_prob!=null) el.textContent=au.ovation_prob+'% chance overhead (OVATION)';
    var sec=$('aurora');
    if(sec && au.chance) sec.className='card aurora '+(au.chance||'').toLowerCase();
    if(window.fbxwAvRender && d.aviation){ try{ window.fbxwAvRender(d.aviation); }catch(e){} }
  }
  // Polling guard (v1.3.2): auto polls at most every 15 min, manual at most once a minute,
  // failures back off from 5 min (5, 10, 20 ... capped at 6 h). Never retries immediately.
  var lastTry=0, lastOk=0, fails=0, inFlight=false;
  function poll(manual){
    var now=Date.now();
    if(inFlight) return;
    if(now-lastTry<60000) return;
    if(!manual){
      if(now-lastOk<15*60000) return;
      if(fails>0 && now-lastTry<Math.min(6*3600000, 5*60000*Math.pow(2,fails-1))) return;
    }
    inFlight=true; lastTry=now;
    fetch(DATA_URL,{cache:'no-cache',credentials:'same-origin'}).then(function(r){ if(!r.ok) throw new Error('http'); return r.json(); }).then(function(d){
      lastOk=Date.now(); fails=0;
      try{ localStorage.setItem('fbxw-last-data', JSON.stringify(d)); }catch(e){}
      apply(d, false);
    }).catch(function(){
      fails=Math.min(fails+1,10);
      try{ var raw=localStorage.getItem('fbxw-last-data'); if(raw) apply(JSON.parse(raw), true); else document.body.classList.add('is-offline'); }catch(e){ document.body.classList.add('is-offline'); }
    }).then(function(){ inFlight=false; });
  }
  var hs=document.getElementById('home-toggle');
  if(hs){
    try{ hs.checked=localStorage.getItem('fbxw-home-stations')==='on'; }catch(e){}
    document.documentElement.classList.toggle('home-off', !hs.checked);
    hs.addEventListener('change', function(){
      try{ localStorage.setItem('fbxw-home-stations', hs.checked?'on':'off'); }catch(e){}
      document.documentElement.classList.toggle('home-off', !hs.checked);
    });
  }
  if('serviceWorker' in navigator){
    navigator.serviceWorker.register('./sw.js').catch(function(){});
  }
  document.getElementById('refresh').addEventListener('click', function(){ poll(true); });
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) poll(false); });
  if(window.fbxwCap){ fbxwCap('coldest-rows',15); fbxwCap('home-rows',15); }
  lastOk=Date.now();
  setInterval(function(){ poll(false); }, 15*60*1000);
})();
"""

SW = r"""
const CACHE='fbxw-app-v1.3.12';
const SHELL=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png'];
self.addEventListener('install', event=>{
  event.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()));
});
self.addEventListener('activate', event=>{
  event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));
});
self.addEventListener('fetch', event=>{
  const req=event.request;
  if(req.method!=='GET') return;
  const url=new URL(req.url);
  if(url.origin!==location.origin || !url.pathname.startsWith('/fairbanks-weather/') || url.pathname.startsWith('/fairbanks-weather/api/')) return;
  event.respondWith((async()=>{
    try{
      const net=await fetch(req);
      if(net && net.ok){
        const copy=net.clone();
        const cache=await caches.open(CACHE);
        cache.put(req, copy);
      }
      return net;
    }catch(e){
      const hit=await caches.match(req);
      if(hit) return hit;
      if(url.pathname.endsWith('/app/') || url.pathname.endsWith('/app/index.html')){
        const shell=await caches.match('./index.html');
        if(shell) return shell;
      }
      throw e;
    }
  })());
});
"""

MANIFEST = {
    "name": "Fairbanks Weather",
    "short_name": "Fairbanks",
    "description": "Live Fairbanks, Alaska weather, aurora forecast, nearby stations and webcams.",
    "start_url": "/fairbanks-weather/app/",
    "scope": "/fairbanks-weather/app/",
    "display": "standalone",
    "orientation": "portrait-primary",
    "background_color": "#0a1016",
    "theme_color": "#0a1016",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
    ],
}

def render_app(data):
    cur = data.get("current") or {}
    w = data.get("widget") or {}
    au = data.get("aurora") or {}
    gen = data.get("generated_ak") or ""
    hours = []
    for h in (data.get("hourly") or [])[:12]:
        pop = h.get("pop") or 0
        pop_h = f'<div class="p">{int(pop)}%</div>' if pop >= 10 else ""
        hours.append(f'<div class="h"><div class="t">{e(hour_label(h.get("t")))}</div><div class="v">{e(deg(h.get("temp_f")))}</div>{pop_h}</div>')
    alerts = []
    for a in data.get("alerts") or []:
        from render import alert_body_html, t_ak as _tak
        _en = _tak(a.get("ends"))
        _until = f'<p class="al-until">Until {e(_en.strftime("%a %-I:%M %p"))} AKST</p>' if _en else ""
        alerts.append(f'<section class="card alert" id="alert-{len(alerts)}"><details><summary><h2 class="ev" style="display:inline">{e(a.get("event") or "Alert")}</h2><p>{e(a.get("headline") or "")}</p>{_until}<span class="al-tap">Tap for details</span></summary>{alert_body_html(a)}</details></section>')
    # coldest
    stations = [s for s in (data.get("stations") or []) if s.get("temp_f") is not None]
    home = [s for s in ((data.get("home_stations") or {}).get("stations") or []) if s.get("temp_f") is not None]
    official_ids = {s.get("id") for s in stations}
    _hs = data.get("home_stations") or {}
    home_html = ''.join(
        f'<div class="rowl citizen"><span class="nm">{e(s.get("name"))} ({e(s.get("id"))})<span class="badge-un">Unofficial · {e(net_label(s))}</span><br><span class="tm">{e(s.get("source") or "")} · {s.get("distance_mi", 0):.1f} mi {e(s.get("direction") or "")} · {e(age_text(s))}</span></span><span class="tf">{e(deg1(s.get("temp_f")))}</span></div>'
        for s in sorted(home, key=lambda x: x["temp_f"])) or '<p class="muted">No home stations in the latest update.</p>'
    cold_pairs = []
    for s_ in stations:
        tag = f' · {e(s_.get("community"))}' if s_.get("community") else ""
        cold_pairs.append((s_["temp_f"], f'<div class="rowl"><span class="nm">{e(s_.get("name"))}{tag}</span><span class="tf">{e(deg1(s_.get("temp_f")))}</span></div>'))
    home_pairs = []
    for s_ in home:
        if s_.get("id") in official_ids:
            continue
        cold_pairs.append((s_["temp_f"], f'<div class="rowl home-only citizen"><span class="nm">{e(s_.get("name"))}<span class="badge-un">Unofficial · {e(net_label(s_))}</span><br><span class="tm">{e(age_text(s_))}</span></span><span class="tf">{e(deg1(s_.get("temp_f")))}</span></div>'))
    for c_ in data.get("communities") or []:
        es_ = c_.get("estimate")
        if es_:
            cold_pairs.append((es_["temp_f"], f'<div class="rowl est-row"><span class="nm">{e(c_.get("name"))}<span class="est-badge" style="margin-left:6px">Estimate · {es_["n_used"]} stations</span><br><span class="tm">{e(est_ui.f1(es_["min_f"]))} to {e(est_ui.f1(es_["max_f"]))}°F</span></span><span class="tf">{e(est_ui.tilde(es_))}</span></div>'))
    cold_pairs.sort(key=lambda x: x[0])
    cold_rows = [h for _, h in cold_pairs]
    home_rows = []
    areas = []
    for c in data.get("communities") or []:
        st = c.get("station") or {}
        if c.get("no_local_station") and c.get("estimate"):
            es = c["estimate"]
            line = f'Estimate {est_ui.tilde(es)} ({est_ui.short_label(es)}, {es["radius_mi"]:.0f} mi, confidence {es.get("confidence")}). No live station here.'
            if st:
                line += f' Nearest: {st.get("name")} {deg(st.get("temp_f"))} · {st.get("distance_mi")} mi {st.get("direction") or ""}'
        elif c.get("no_local_station"):
            line = "No live station here."
            if c.get("estimate_unavailable"):
                line += f' No regional estimate ({c["estimate_unavailable"]}).'
            if st:
                line += f' Nearest: {st.get("name")} {deg(st.get("temp_f"))} · {st.get("distance_mi")} mi {st.get("direction") or ""}'
        else:
            line = f'{deg(st.get("temp_f"))} at {st.get("name")}' if st else ""
        fc = (c.get("forecast") or [{}])[0]
        extra = f' — {fc.get("name")}: {fc.get("short")}' if fc.get("short") else ""
        areas.append(f'<div class="rowl"><span class="nm"><strong>{e(c.get("name"))}</strong><div class="muted">{e(line + extra)}</div></span></div>')
    days = ['<div class="dayhead"><span></span><span></span><span>High</span><span>Low</span></div>']
    for p in pair_daily(data.get("daily") or []):
        days.append(
            f'<div class="dayrow"><div><div class="lab">{e(p["label"])}</div>'
            f'<div class="cond">{e(p["short"])}</div></div>'
            f'<img src="{e(icon_src(p["icon"]))}" alt="" width="36" height="36">'
            f'<div class="hi">{e(deg(p["hi"]) if p["hi"] is not None else "—")}</div>'
            f'<div class="lo">{e(deg(p["lo"]) if p["lo"] is not None else "—")}</div></div>'
        )
    # aurora
    chance = au.get("chance") or ""
    outlook = au.get("outlook") or ""
    nowk = fmt_kp(au.get("kp_now"))
    periods = []
    for pr in au.get("periods") or []:
        periods.append(f'<span style="color:{chance_color("Good") if (pr.get("kp") or 0)>=3.5 else "#d8e8f2"}">{e(pr.get("t_ak"))}<br>{e(fmt_kp(pr.get("kp")))}</span>')
    ovation = "" if au.get("ovation_prob") is None else f'{int(au.get("ovation_prob"))}% chance overhead (OVATION)'
    au_class = f' {chance.lower()}' if chance else ""
    # daylight
    dl = data.get("daylight") or {}
    dayl = ""
    if dl.get("sunrise") or dl.get("sunset"):
        dayl = f'Sunrise {e(dl.get("sunrise"))}  ·  Sunset {e(dl.get("sunset"))}'
    # AQ
    aq_bits = []
    aq = data.get("air_quality") or {}
    for s in aq.get("sites") or []:
        aq_bits.append(f'{s.get("name")}  AQI {s.get("aqi")} {s.get("category")}')
    inv = aq.get("inversion") or {}
    if inv:
        aq_bits.append(f'{inv.get("strength")}  {inv.get("diff_f")}°F inversion')
    # cams
    cams = []
    for c in data.get("cams") or []:
        if not c.get("local") or not c.get("ok"):
            continue
        src = f'../{c["local"]}'
        credit = c.get("credit") or (f'Photo: {c.get("site")}' if c.get("site") else "")
        cams.append(f'<figure><a href="{e(c.get("page") or "#")}" rel="noopener"><img src="{e(src)}" alt="{e(c.get("title"))}" width="640" height="480"></a><figcaption><strong>{e(c.get("title"))}</strong><div>{e(credit)}</div></figcaption></figure>')
    wc = ""
    if cur.get("wind_chill_f") is not None:
        wc = f'<section class="card"><h2>Wind chill</h2><p>{e(deg(cur.get("wind_chill_f")))}  (air {e(deg(cur.get("temp_f")))})</p></section>'
    # HDD skip or brief
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Fairbanks Weather</title>
<meta name="description" content="Live Fairbanks, Alaska weather, aurora forecast, nearby areas, home stations and webcams.">
<meta name="theme-color" content="#0a1016">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Fairbanks">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" href="icon-192.png" type="image/png">
<link rel="manifest" href="manifest.webmanifest">
<style>{CSS}</style>
<script>(function(){{var ua=navigator.userAgent||'';if(/iPhone|iPad|iPod/i.test(ua)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))document.documentElement.classList.add('wx-ios');if(window.navigator.standalone||(window.matchMedia&&window.matchMedia('({{display-mode: standalone}})').matches))document.documentElement.classList.add('wx-standalone');try{{if(localStorage.getItem('fbxw-home-stations')!=='on')document.documentElement.classList.add('home-off')}}catch(e){{}}}})();</script>
{av_prefs.AV_HEAD}
</head>
<body>
<header>
  <div class="titles">
    <h1>Fairbanks Weather</h1>
    <p class="by"><a href="https://chenawebworks.com" rel="noopener">by Chena Web Works</a></p>
  </div>
  <button type="button" id="refresh">Refresh</button>
</header>
<p class="offline">Showing the last saved update. Connect to refresh.</p>
<aside class="tip" id="install-tip">
  <strong>Add this to your iPhone Home Screen</strong>
  In Safari, tap the Share button, then Add to Home Screen. It opens like an app and keeps the last update for offline use.
</aside>
<style>#install-tip{{display:none}}html.wx-ios:not(.wx-standalone) #install-tip{{display:block}}</style>
<section class="hero" id="now">
  <div class="place" id="place">{e(cur.get("station") or "Fairbanks, AK")}</div>
  <div class="row"><div class="temp" id="temp">{e(deg(cur.get("temp_f")))}</div></div>
  <div class="cond" id="cond">{e(cur.get("conditions") or "")}</div>
  <div class="hilo" id="hilo">H:{e(deg(w.get("today_high_f")))}  L:{e(deg(w.get("today_low_f")))}</div>
  <div class="upd" id="upd">Updated {e(gen)}</div>
</section>
<section class="card aurora{e(au_class)}" id="aurora">
  <h2>Aurora forecast</h2>
  <div class="aurora-top">
    {kp_dial_svg(au.get("kp_now"))}
    <div>
      <div class="chance" id="au-chance" style="color:{chance_color(chance)}">{e((chance + ' viewing') if chance else 'Aurora')}</div>
      <div class="outlook" id="au-outlook">{e(outlook)}{'  ·  now ' + nowk if au.get('kp_now') is not None else ''}</div>
      <div class="muted" id="ovation">{e(ovation)}</div>
    </div>
  </div>
  <div class="periods">{''.join(periods)}</div>
  <p class="muted">Fairbanks sits under the auroral oval, so Kp 2–3 is often enough on a dark, clear night. Source: NOAA SWPC. Viewing chance is Low, Fair, Good, or Great.</p>
</section>
<div class="hours">{''.join(hours)}</div>
{''.join(alerts)}
<section class="card">
  <h2>Coldest right now</h2>
  <div id="coldest-rows">{''.join(cold_rows) or '<p class="muted">No station temperatures right now.</p>'}</div>
</section>
<section class="card">
  <h2>Home stations <span class="badge-un">Unofficial</span></h2>
  <label class="toggle"><input type="checkbox" id="home-toggle"> Show home stations (off by default)</label>{map_button("../map/", "map-panel")}
  {map_panel("map-panel", "../map/")}
  <div class="home-only"><div id="home-rows">{home_html}</div></div>
  <p class="muted home-only">{len(home)} of {_hs.get("catalog_count", len(home))} stations within {_hs.get("radius_mi", 44):.0f} miles with a reading from the past 2 hours that passed a bad-reading check. Not quality-controlled like official stations. Sources: CWOP via NOAA MADIS/NWS and APRS-IS (citizen and amateur-radio stations); Ambient Weather Network public stations (locations rounded to about 1 km).</p>
</section>
<section class="card" id="areas">
  <h2>Around Fairbanks</h2>
  {''.join(areas)}
  <p class="muted">Areas with no live station show an estimate averaged from nearby official and personal stations (outliers and ridge stations removed), or the nearest station when too few report. Estimates are not official readings.</p>
</section>
<section class="card">
  <h2>7-day forecast</h2>
  {''.join(days)}
</section>
{av_prefs.wrap(sec_aviation(data) + chr(10) + sec_avsearch('../'))}
<section class="card">
  <h2>Daylight</h2>
  <p>{dayl or '—'}</p>
</section>
<section class="card">
  <h2>Air quality and inversion</h2>
  <p>{e(' '.join(aq_bits) or '—')}</p>
</section>
<section class="card">
  <h2>Live webcams</h2>
  <div class="cams">{''.join(cams)}</div>
  <p class="muted">Stills are copied on our refresh cycle. FAA WeatherCams are for situational awareness only.</p>
</section>
{wc}
{av_prefs.switch_html()}
<p class="foot">Sources: National Weather Service and other public feeds listed on the <a href="https://akadventure.net/fairbanks-weather/">Fairbanks Weather page</a>. Observations are preliminary.<br><a href="https://akadventure.net/">AK Adventure</a> · <a href="https://akadventure.net/aurora-viewing/">Northern Lights</a><br><span class="by"><a href="https://chenawebworks.com" rel="noopener">by Chena Web Works</a></span></p>
<script>{av_prefs.AV_JS}</script>
<script>{_CAP_JS}</script>
<script>{MAP_JS}</script>
<script>{JS}</script>
</body>
</html>"""

def write_atomic(path, data, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, mode) as f:
        f.write(data)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)

def write_pwa(out_dir, data):
    app = os.path.join(out_dir, "app")
    os.makedirs(app, exist_ok=True)
    write_icons(app)
    src_wx = Path(__file__).with_name("pwa-icons") / "wx"
    dst_wx = Path(app) / "wx"
    if src_wx.is_dir():
        dst_wx.mkdir(parents=True, exist_ok=True)
        for f in src_wx.iterdir():
            if f.suffix.lower() == ".png":
                shutil.copy2(f, dst_wx / f.name)
    write_atomic(os.path.join(app, "manifest.webmanifest"), json.dumps(MANIFEST, indent=2))
    write_atomic(os.path.join(app, "sw.js"), SW)
    write_atomic(os.path.join(app, "index.html"), render_app(data))
    return app
