"""Page extras: coldest-now, home stations, area forecasts, cams, colorful aurora, poll JS."""
import est_ui
import math, datetime as dt
from zoneinfo import ZoneInfo

AK = ZoneInfo("America/Anchorage")

def t1(x):
    """One-decimal °F without a negative zero."""
    v = round(float(x), 1)
    if v == 0: v = 0.0
    return f"{v:.1f}"

def e(x):
    import html
    return html.escape("" if x is None else str(x), quote=True)

def t_ak(s):
    if not s:
        return None
    if isinstance(s, dt.datetime):
        t = s
    else:
        raw = str(s).strip()
        try:
            t = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                from email.utils import parsedate_to_datetime
                t = parsedate_to_datetime(raw)
            except Exception:
                return None
    if t is None:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(AK)

def hm(s):
    t = t_ak(s)
    return t.strftime("%-I:%M %p") if t else ""

def deg(x, plus=False):
    if x is None:
        return "—"
    s = f"{x:.0f}" if float(x).is_integer() or abs(x) >= 10 else f"{x:.1f}"
    if plus and x > 0:
        s = "+" + s
    return s + "°"

def f2c(f):
    return None if f is None else (f - 32) * 5 / 9

# ---------------- CSS / JS appended onto the page ----------------
EXTRA_CSS = r"""
/* Coldest right now */
.coldest ol{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.coldest li{display:grid;grid-template-columns:2fr auto auto;gap:8px 14px;align-items:baseline;padding:8px 10px;border-radius:10px;background:#f7fafb;border:1px solid transparent}
.coldest li:first-child{background:#e8f4f8;border-color:#c5e3ec}
.coldest .nm{font-weight:650}
.coldest .tf{font-variant-numeric:tabular-nums;font-weight:700;font-size:1.15rem;white-space:nowrap}
.coldest .tm{color:var(--mut);font-size:.85rem;white-space:nowrap;text-align:right}
.coldest .tag{display:inline-block;margin-left:6px;font-size:.72rem;font-weight:600;color:#0a6a82;background:#e5f4f8;border-radius:999px;padding:1px 7px;vertical-align:middle}
@media(max-width:560px){.coldest li{grid-template-columns:1fr auto;}.coldest .tm{grid-column:1/-1;text-align:left;margin-top:-4px}}
/* Area forecasts */
.areas{display:grid;gap:12px;grid-template-columns:1fr}
@media(min-width:760px){.areas{grid-template-columns:1fr 1fr}}
.area{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:14px 16px}
.area h3{margin:0 0 6px;font-size:1.08rem}
.area .obs{font-size:.95rem;margin:0 0 8px}
.area .note{font-size:.88rem;color:var(--mut);margin:0 0 8px}
.area .fc{font-size:.92rem}
.area .fc b{font-weight:650}
/* Webcams */
.cams{display:grid;gap:12px;grid-template-columns:1fr}
@media(min-width:760px){.cams{grid-template-columns:1fr 1fr}}
.cam{margin:0;background:#0b1520;border-radius:14px;overflow:hidden;color:#e8f3f7}
.cam a.pic{display:block;aspect-ratio:4/3;background:#12202c;line-height:0}
.cam img{width:100%;height:100%;object-fit:cover;display:block}
.cam .meta{padding:8px 12px 12px;font-size:.88rem}
.cam .meta strong{display:block;font-size:.95rem;margin-bottom:2px}
.cam .credit{color:#b9d3df}
.cam.nolink .meta{padding:12px}
.cam .placeholder{aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;color:#9fb6c4;font-size:.9rem;padding:16px;text-align:center}
/* Colorful aurora */
.aurora{position:relative;overflow:hidden;border:0;color:#eef7ff;background:
  radial-gradient(80% 70% at 20% 0%,rgba(80,255,170,.35),transparent 55%),
  radial-gradient(70% 80% at 85% 10%,rgba(160,80,255,.38),transparent 50%),
  radial-gradient(90% 60% at 50% 100%,rgba(40,200,220,.28),transparent 50%),
  linear-gradient(180deg,#040714 0%,#0b1230 55%,#0a1a28 100%);
  box-shadow:0 10px 30px rgba(10,16,22,.28)}
.aurora.chance-good{background:
  radial-gradient(90% 80% at 18% 0%,rgba(40,255,120,.55),transparent 55%),
  radial-gradient(70% 80% at 88% 8%,rgba(180,60,255,.32),transparent 50%),
  linear-gradient(180deg,#03140c 0%,#0a1a16 55%,#071018 100%)}
.aurora.chance-great{background:
  radial-gradient(90% 80% at 15% 0%,rgba(30,255,110,.62),transparent 52%),
  radial-gradient(75% 85% at 90% 5%,rgba(255,40,200,.48),transparent 52%),
  radial-gradient(80% 60% at 50% 100%,rgba(140,40,255,.40),transparent 50%),
  linear-gradient(180deg,#140318 0%,#0c0818 55%,#070b14 100%)}
.aurora .view{display:inline-block;margin:8px 8px 0 0;padding:5px 12px;border-radius:999px;font-weight:800;letter-spacing:.02em;font-size:.95rem}
.aurora .view.low{background:rgba(255,255,255,.1);color:#c5d4e8}
.aurora .view.fair{background:#14532d;color:#bbf7d0}
.aurora .view.good{background:#15803d;color:#d9ff6a;box-shadow:0 0 18px rgba(80,255,120,.4)}
.aurora .view.great{background:linear-gradient(90deg,#7a1ea8,#c026d3);color:#fff;box-shadow:0 0 20px rgba(192,38,211,.55)}
.aurora-head{display:flex;flex-wrap:wrap;gap:16px 24px;align-items:center}
.aurora-head .kp{font-size:2.4rem;font-weight:700;letter-spacing:-1px;font-variant-numeric:tabular-nums;line-height:1}
.aurora-head .lab{font-size:1.05rem;font-weight:650;margin-top:2px}
.kp-row{display:flex;gap:5px;align-items:flex-end;margin:16px 0 8px;min-height:88px;overflow-x:auto;padding-bottom:4px}
.kp-row .b{flex:1 0 28px;min-width:28px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end}
.kp-row .col{width:100%;border-radius:5px 5px 2px 2px;min-height:4px}
.kp-row .bv{font-size:.75rem;font-weight:700;font-variant-numeric:tabular-nums;margin-top:3px}
.kp-row .bt{font-size:.68rem;color:#c5d4e8;white-space:nowrap}
.aurora h2{color:#f4fbff}
.aurora .muted, .aurora .muted a{color:#c5d4e8}
.aurora a{color:#9fe3f5}
.aurora-sky{position:absolute;inset:0;pointer-events:none;opacity:.85;
  background:repeating-linear-gradient(115deg,transparent 0 18px,rgba(90,255,200,.05) 18px 22px),
  repeating-linear-gradient(250deg,transparent 0 26px,rgba(180,100,255,.05) 26px 30px)}
.aurora .inner{position:relative;z-index:1}
.aurora-top{display:flex;flex-wrap:wrap;gap:16px 24px;align-items:center}
.kp-gauge{width:min(220px,100%);flex:0 0 auto}
.kp-gauge svg{width:100%;height:auto;display:block}
.kp-readout{flex:1;min-width:160px}
.kp-readout .kp{font-size:2.4rem;font-weight:700;letter-spacing:-1px;font-variant-numeric:tabular-nums;line-height:1}
.kp-readout .lab{font-size:1.05rem;font-weight:650;margin-top:2px}
.badge{display:inline-flex;align-items:center;gap:6px;margin-top:10px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:6px 12px;font-weight:700}
.badge .pct{font-variant-numeric:tabular-nums}
.kp-bars{display:flex;gap:5px;align-items:flex-end;margin:16px 0 8px;min-height:88px;overflow-x:auto;padding-bottom:4px}
.kp-bars .b{flex:1 0 28px;min-width:28px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end}
.kp-bars .col{width:100%;border-radius:5px 5px 2px 2px;min-height:4px}
.kp-bars .bv{font-size:.75rem;font-weight:700;font-variant-numeric:tabular-nums;margin-top:3px}
.kp-bars .bt{font-size:.68rem;color:#c5d4e8;white-space:nowrap}
.aurora table{width:100%;border-collapse:collapse;color:#eef7ff}
.aurora th,.aurora td{padding:6px 8px;text-align:left;border-bottom:1px solid rgba(255,255,255,.12)}
.aurora details summary{color:#9fe3f5}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
"""

EXTRA_JS = r"""
(function(){
  /* Poll data.json with conditional GET and backoff; update the page in place (no reload). */
  var etag=null, delay=60000, fail=0, timer=null, applying=false;
  function degF(x){
    if(x==null || x==='') return '—';
    var n=Number(x);
    var s=(Math.abs(n)>=10 || Math.round(n)===n)?String(Math.round(n)):n.toFixed(1);
    return s+'\u00b0';
  }
  function f2c(f){ return (Number(f)-32)*5/9; }
  function hm(iso){
    if(!iso) return '';
    try{
      var d=new Date(iso);
      var fmt=new Intl.DateTimeFormat('en-US',{timeZone:'America/Anchorage',hour:'numeric',minute:'2-digit'});
      return fmt.format(d);
    }catch(e){ return ''; }
  }
  function kpColor(kp){
    if(kp==null) return '#6b7c8a';
    if(kp<2) return '#22c55e';
    if(kp<3) return '#4ade80';
    if(kp<3.5) return '#a3e635';
    if(kp<4) return '#facc15';
    if(kp<5) return '#ffb000';
    if(kp<6) return '#ff7a2f';
    if(kp<7) return '#f23b3b';
    if(kp<8) return '#d81b60';
    return '#c026d3';
  }
  function kpLabel(kp){
    if(kp==null) return '';
    if(kp<3) return 'Quiet';
    if(kp<4) return 'Unsettled';
    if(kp<5) return 'Active';
    if(kp<6) return 'G1 minor storm';
    if(kp<7) return 'G2 moderate storm';
    if(kp<8) return 'G3 strong storm';
    return 'Severe storm';
  }
  function apply(d){
    if(!d) return;
    var cur=d.current||{};
    var g=document.querySelector('meta[name="wx-generated"]');
    if(g && d.generated) g.setAttribute('content', d.generated);
    var big=document.querySelector('#now .big');
    if(big && cur.temp_f!=null) big.textContent=degF(cur.temp_f).replace('\u00b0F','').replace('\u00b0','')+'\u00b0';
    var cond=document.querySelector('#now .cond');
    if(cond && cur.conditions) cond.textContent=cur.conditions;
    var upd=document.querySelector('#now .upd, .upd');
    if(upd && d.generated_ak) upd.textContent='Updated '+d.generated_ak;
    var cold=document.getElementById('coldest-list');
    if(cold && d.stations && d.stations.length){
      var st=d.stations.slice().filter(function(s){return s.temp_f!=null;}).sort(function(a,b){return a.temp_f-b.temp_f;});
      var have={};
      st.forEach(function(s){ have[s.id]=1; });
      var rows=st.map(function(s){
        var tag=s.community?('<span class="tag">'+esc(s.community)+'</span>'):'';
        return {t:s.temp_f, h:'<li><span class="nm">'+esc(s.name)+tag+'</span><span class="tf">'+Number(s.temp_f).toFixed(1)+'\u00b0F</span><span class="tm">'+esc(hm(s.time))+'</span></li>'};
      });
      homeList(d).forEach(function(s){
        if(have[s.id]) return;
        rows.push({t:s.temp_f, h:'<li class="home-row"><span class="nm">'+esc(s.name)+' <span class="muted small">('+esc(s.id)+')</span><span class="citizen-badge">Unofficial \u00b7 '+esc(netLab(s))+'</span></span><span class="tf">'+Number(s.temp_f).toFixed(1)+'\u00b0F</span><span class="tm">'+esc(ageTxt(s.time))+'</span></li>'});
      });
      (d.communities||[]).forEach(function(c){
        var es=c.estimate; if(!es||es.temp_f==null) return;
        rows.push({t:es.temp_f, h:'<li class="est-row"><span class="nm">'+esc(c.name)+' <span class="est-badge">Estimate \u00b7 '+es.n_used+' stations</span></span><span class="tf">~'+Number(es.temp_f).toFixed(1)+'\u00b0F</span><span class="tm">'+Number(es.min_f).toFixed(1)+' to '+Number(es.max_f).toFixed(1)+'\u00b0F</span></li>'});
      });
      rows.sort(function(a,b){return a.t-b.t;});
      cold.innerHTML=rows.map(function(r){return r.h;}).join('');
    }
    var hl=document.getElementById('home-list');
    if(hl && hl.tagName==='UL' && d.home_stations){
      var hs=homeList(d).slice().sort(function(a,b){return a.temp_f-b.temp_f;});
      var off={}; (d.stations||[]).forEach(function(s){ off[s.id]=1; });
      hl.innerHTML=hs.map(function(s){
        var dup=off[s.id]?' <span class="muted small">\u00b7 also in area stations</span>':'';
        return '<li><span class="nm">'+esc(s.name)+' <span class="muted small">('+esc(s.id)+')</span>'+dup+'<span class="src">'+esc(s.source||'CWOP (citizen)')+' \u00b7 unofficial</span></span><span class="tf">'+Number(s.temp_f).toFixed(1)+'\u00b0F</span><span class="ds">'+Number(s.distance_mi).toFixed(1)+' mi '+esc(s.direction||'')+'</span><span class="tm">'+esc(ageTxt(s.time))+'</span></li>';
      }).join('');
    }
    if(window.fbxwCap){ fbxwCap('coldest-list',15); fbxwCap('home-list',15); }
    var au=d.aurora||{};
    var kpEl=document.getElementById('kp-now-val');
    if(kpEl && au.kp_now!=null){
      kpEl.textContent=String(au.kp_now);
      var lab=document.getElementById('kp-now-lab');
      if(lab) lab.textContent=kpLabel(au.kp_now);
    }
    var ch=document.getElementById('aurora-chance');
    if(ch && au.chance){
      ch.textContent=au.chance+' viewing';
      ch.className='view '+(au.chance||'').toLowerCase();
    }
    var out=document.getElementById('aurora-outlook');
    if(out) out.textContent=au.outlook||'';
    var badge=document.getElementById('aurora-prob');
    if(badge && au.ovation_prob!=null) badge.textContent=au.ovation_prob+'%';
    var sec=document.getElementById('aurora');
    if(sec && au.chance){
      sec.className='card aurora chance-'+(au.chance||'').toLowerCase();
    }
    (d.cams||[]).forEach(function(c){
      if(!c.local || !c.ok) return;
      var img=document.querySelector('img[data-cam="'+c.id+'"]');
      if(img){ img.src=c.local+'?t='+encodeURIComponent(c.fetched||d.generated||Date.now()); }
    });
    if(window.fbxwAvRender && d.aviation){ try{ window.fbxwAvRender(d.aviation); }catch(e){} }
  }
  function ageTxt(iso){
    var t=Date.parse(iso); if(isNaN(t)) return '';
    var m=Math.max(0,Math.floor((Date.now()-t)/60000));
    if(m<1) return 'just now'; if(m<60) return m+' min ago';
    return Math.floor(m/60)+' h '+(m%60)+' min ago';
  }
  function netLab(s){ return ({CWOP:'CWOP',APRS:'Amateur APRS',Ambient:'Ambient'})[s.network]||'CWOP'; }
  function homeList(d){ var h=d.home_stations||{}; return (h.stations||[]).filter(function(s){return s.temp_f!=null;}); }
  function esc(s){ return String(s||'').replace(/[&<>"']/g,function(ch){return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]);}); }
  function schedule(){ if(timer) clearTimeout(timer); timer=setTimeout(poll, delay); }
  function poll(){
    if(document.hidden){ schedule(); return; }
    if(applying){ schedule(); return; }
    var headers={'Accept':'application/json'};
    if(etag) headers['If-None-Match']=etag;
    fetch('data.json',{headers:headers, cache:'no-store', credentials:'same-origin'}).then(function(r){
      if(r.status===304){ fail=0; delay=60000; return null; }
      if(!r.ok) throw new Error('HTTP '+r.status);
      var next=r.headers.get('ETag'); if(next) etag=next;
      fail=0; delay=60000;
      return r.json();
    }).then(function(d){
      if(!d) return;
      applying=true;
      try{ apply(d); } finally{ applying=false; }
    }).catch(function(){
      fail++; delay=Math.min(300000, 15000*Math.pow(2, Math.min(fail,4)));
    }).then(schedule);
  }
  document.addEventListener('visibilitychange', function(){
    if(!document.hidden){ delay=Math.min(delay, 5000); if(timer) clearTimeout(timer); poll(); }
  });
  setTimeout(poll, 60000);

  var ban=document.getElementById('appban');
  var dis=document.getElementById('appban-x');
  if(dis){dis.addEventListener('click',function(){
    try{localStorage.setItem('fbxw-app-banner','off')}catch(e){}
    document.documentElement.classList.add('wx-app-off');
  });}
  var hs=document.querySelector('.hourly'); if(hs){ hs.scrollLeft=0; }
})();
"""


def sec_hero(d):
    return ""


def sec_coldest(d):
    st = [s for s in (d.get("stations") or []) if s.get("temp_f") is not None]
    if not st:
        return ""
    st = sorted(st, key=lambda s: s["temp_f"])
    items = []
    for s in st:
        tag = f'<span class="tag">{e(s["community"])}</span>' if s.get("community") else ""
        items.append((s["temp_f"],
            f'<li><span class="nm">{e(s["name"])}{tag}</span>'
            f'<span class="tf">{t1(s["temp_f"])}°F</span>'
            f'<span class="tm">{e(hm(s["time"]))}</span></li>'))
    have = {s.get("id") for s in (d.get("stations") or [])}
    for s in sorted(home_rows(d), key=lambda s: s["temp_f"]):
        if s["id"] in have: continue
        items.append((s["temp_f"],
            f'<li class="home-row" data-home-id="{e(s["id"])}"><span class="nm">{e(s["name"])} <span class="muted small">({e(s["id"])})</span>'
            f'<span class="citizen-badge">Unofficial · {e(net_label(s))}</span></span>'
            f'<span class="tf">{t1(s["temp_f"])}°F</span>'
            f'<span class="tm">{e(age_text(s))}</span></li>'))
    items.extend(est_ui.cold_rows(d))   # estimates for outlying areas without a live station
    items.sort(key=lambda x: x[0])
    lo, hi = st[0]["temp_f"], st[-1]["temp_f"]
    n_est = len(est_ui.cold_rows(d))
    est_note = (f' Rows marked <span class="est-badge">Estimate</span> are averages of nearby stations for areas with no live station of their own, not official readings.' if n_est else "")
    return f'''<section id="coldest" class="card coldest">
<h2>Coldest right now</h2>
<p class="muted">Live air temperatures from Fairbanks-area stations, coldest first. Spread {t1(hi-lo)}°F between {e(st[0]["name"])} and {e(st[-1]["name"])}.{est_note}</p>
<ol id="coldest-list">{"".join(h for _, h in items)}</ol>
<p class="muted">Times are Alaska time, from the station’s last observation in the past 3 hours. Hill and ridge sites are often warmer than the valley floor during inversions.</p>
</section>'''


def sec_areas(d):
    rows = d.get("communities") or []
    if not rows:
        return ""
    cards = []
    for r in rows:
        s = r.get("station")
        if r.get("no_local_station") and r.get("estimate"):
            obs = est_ui.area_html(r)
            if r.get("no_local_reason"):
                obs += f'<p class="note">{e(r["no_local_reason"])}</p>'
        elif r.get("no_local_station"):
            if s:
                obs = (
                    f'<p class="obs"><strong>No live station in {e(r["name"])}.</strong> '
                    f'Nearest reporting: {e(s["name"])} ({e(s["id"])}), {s["distance_mi"]:.1f} mi {e(s["direction"])}, '
                    f'<b>{t1(s["temp_f"])}°F</b> at {e(hm(s["time"]))}.</p>'
                )
            else:
                obs = f'<p class="obs"><strong>No live observing station in or near {e(r["name"])} right now.</strong></p>'
            if r.get("estimate_unavailable"):
                obs += f'<p class="note">No regional estimate: {e(r["estimate_unavailable"])}. Showing the nearest station instead.</p>'
            if r.get("no_local_reason"):
                obs += f'<p class="note">{e(r["no_local_reason"])}</p>'
        else:
            obs = (
                f'<p class="obs"><b>{t1(s["temp_f"])}°F</b> at {e(s["name"])} ({e(s["id"])})'
                f', {s["distance_mi"]:.1f} mi {e(s["direction"])}, {e(hm(s["time"]))}.</p>'
            ) if s else f'<p class="obs">No live observation right now.</p>'
        also = r.get("also")
        extra = ""
        if also:
            extra = (
                f'<p class="note">Nearby ridge: {e(also["name"])} ({e(also["id"])}), '
                f'{also["distance_mi"]:.1f} mi {e(also["direction"])}, {also["temp_f"]:.1f}°F at {e(hm(also["time"]))}.</p>'
            )
        fcs = []
        for p in (r.get("forecast") or [])[:3]:
            fcs.append(f'<div class="fc"><b>{e(p.get("name"))}:</b> {deg(p.get("temp_f"))}F, {e(p.get("short"))}</div>')
        src = ""
        if r.get("forecast_page"):
            src = f'<p class="muted"><a href="{e(r["forecast_page"])}" rel="noopener">NWS forecast for {e(r["name"])}</a></p>'
        cards.append(f'<article class="area" id="area-{e(r["id"])}"><h3>{e(r["name"])}</h3>{obs}{extra}{"".join(fcs)}{src}</article>')
    return f'''<section id="areas"><h2>Around Fairbanks</h2>
<p class="muted">NWS point forecasts for nearby communities, with the nearest live observing station. If a community has no station of its own, we show an estimate averaged from nearby stations (outliers and ridge stations removed), clearly labeled, or name the nearest station if there are too few. We do not silently substitute.</p>
<div class="areas">{"".join(cards)}</div>
</section>'''


def sec_cams(d):
    cams = d.get("cams") or []
    if not cams:
        return ""
    cards = []
    gen = e(d.get("generated") or "")
    for c in cams:
        credit = f'Photo: {e(c.get("credit"))}' if c.get("kind") != "live-video" else e(c.get("credit"))
        if c.get("kind") in ("link", "live-video") or not c.get("local"):
            label = "Live video" if c.get("kind") == "live-video" else "Open cameras"
            cards.append(
                f'''<figure class="cam nolink"><div class="placeholder">{e(c.get("note") or c.get("title"))}</div>
<div class="meta"><strong>{e(c.get("title"))}</strong>
<span class="credit">{credit}</span><br>
<a href="{e(c.get("page"))}" rel="noopener">{label}</a></div></figure>'''
            )
            continue
        if not c.get("ok"):
            cards.append(
                f'''<figure class="cam"><div class="placeholder">Image unavailable right now.</div>
<div class="meta"><strong>{e(c.get("title"))}</strong>
<span class="credit">{credit}</span><br>
<a href="{e(c.get("page"))}" rel="noopener">Open live camera</a></div></figure>'''
            )
            continue
        src = f'{e(c["local"])}?t={e(c.get("fetched") or gen)}'
        taken = hm(c.get("taken") or c.get("fetched"))
        ts = f' · {e(taken)} AKST' if taken else ""
        cards.append(
            f'''<figure class="cam">
<a class="pic" href="{e(c.get("page"))}" rel="noopener">
<img data-cam="{e(c["id"])}" src="{src}" alt="{e(c.get("title"))}" width="640" height="480" loading="lazy" decoding="async">
</a>
<figcaption class="meta"><strong>{e(c.get("title"))}</strong>
<span class="credit">{credit}{ts}</span><br>
<a href="{e(c.get("page"))}" rel="noopener">Open live camera</a>
{f'<span class="credit"> · {e(c.get("note"))}</span>' if c.get("note") and "Supplementary" in (c.get("note") or "") else ""}
</figcaption></figure>'''
        )
    return f'''<section id="cams" class="card">
<h2>Live webcams</h2>
<p class="muted">Stills are copied here on our refresh cycle so the cameras are not hit on every page view. Credits are on each frame; follow the link for live or official imagery. FAA WeatherCams are for situational awareness only and are not for determining flight weather minimums.</p>
<div class="cams">{"".join(cards)}</div>
</section>'''


def _kp_color(kp):
    if kp is None:
        return "#6b7c8a"
    if kp < 2:
        return "#22c55e"
    if kp < 3:
        return "#4ade80"
    if kp < 3.5:
        return "#a3e635"
    if kp < 4:
        return "#facc15"
    if kp < 5:
        return "#ffb000"
    if kp < 6:
        return "#ff7a2f"
    if kp < 7:
        return "#f23b3b"
    if kp < 8:
        return "#d81b60"
    return "#c026d3"


def kp_label(kp):
    if kp is None:
        return ""
    if kp < 3:
        return "Quiet"
    if kp < 4:
        return "Unsettled"
    if kp < 5:
        return "Active"
    if kp < 6:
        return "G1 minor storm"
    if kp < 7:
        return "G2 moderate storm"
    if kp < 8:
        return "G3 strong storm"
    return "Severe storm"


def _arc_d(cx, cy, r, a0, a1):
    """SVG arc from a0 to a1 in degrees (SVG clockwise from 3 o'clock)."""
    def pt(a):
        rad = math.radians(a)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)
    x0, y0 = pt(a0)
    x1, y1 = pt(a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return f"M {x0:.2f} {y0:.2f} A {r} {r} 0 {large} 1 {x1:.2f} {y1:.2f}"


def sec_aurora(d):
    au = d.get("aurora") or {}
    kp = au.get("kp_now")
    prob = au.get("ovation_prob")
    kp_txt = "—" if kp is None else f"{kp:.2f}".rstrip("0").rstrip(".")
    bars = []
    rows = []
    for x in au.get("kp_forecast") or []:
        tt = t_ak(x["t"])
        if not tt:
            continue
        t2 = tt + dt.timedelta(hours=3)
        kind = {"observed": "observed", "estimated": "estimated", "predicted": "forecast"}.get(x.get("kind"), x.get("kind") or "")
        h = 8 + (x["kp"] or 0) / 9 * 56
        label = tt.strftime("%-I%p").replace("AM", "a").replace("PM", "p")
        bars.append(
            f'<div class="b"><div class="col" style="height:{h:.0f}px;background:{_kp_color(x["kp"])}"></div>'
            f'<div class="bv">{x["kp"]:.1f}</div><div class="bt">{e(label)}</div></div>'
        )
        rows.append(
            f'<tr><td>{e(tt.strftime("%a %-I %p"))}–{e(t2.strftime("%-I %p"))}</td>'
            f'<td>{x["kp"]:.2f}'.rstrip("0").rstrip(".") + f'</td><td>{e(kp_label(x["kp"]))}</td>'
            f'<td>{e(kind)}</td></tr>'
        )
    badge = "" if prob is None else f'<span class="badge">Overhead chance <span class="pct" id="aurora-prob">{int(prob)}%</span></span>'
    chance = au.get("chance")
    chance_html = "" if not chance else f'<span class="view {e(chance.lower())}" id="aurora-chance">{e(chance)} viewing</span>'
    outlook = au.get("outlook") or ""
    outlook_html = f'<div class="lab" id="aurora-outlook">{e(outlook)}</div>'
    ch_class = f' chance-{chance.lower()}' if chance else ""
    return (
        f'<section id="aurora" class="card aurora{ch_class}">'
        '<h2>Aurora forecast</h2>'
        '<div class="aurora-head">'
        f'<div><div class="kp" id="kp-now-val">{e(kp_txt)}</div><div class="lab" id="kp-now-lab">{e(kp_label(kp))}</div>{outlook_html}</div>'
        f'<div>{chance_html}{badge}</div>'
        '</div>'
        '<p class="muted">Planetary Kp index right now, plus tonight&rsquo;s peak from NOAA SWPC. Fairbanks sits under the auroral oval, so Kp 2-3 is often enough on a dark, clear night. Viewing chance: Low, Fair, Good, or Great.</p>'
        f'<div class="kp-row" role="img" aria-label="3-hour Kp forecast bars, current Kp {e(kp_txt)}, {e(kp_label(kp))}">{"".join(bars[:16])}</div>'
        '<details><summary>Kp values as text</summary>'
        f'<table><thead><tr><th>Period (AK)</th><th>Kp</th><th>Activity</th><th>Type</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
        '</details>'
        '<p class="muted">Source: <a href="https://www.swpc.noaa.gov/" rel="noopener">NOAA Space Weather Prediction Center</a>. OVATION probability is the chance of visible aurora overhead near Fairbanks. More: <a href="https://akadventure.net/aurora-viewing/">Northern Lights viewing guide</a>.</p>'
        '</section>'
    )


def sec_gauges(d):
    return ""
def _hdd_from(d):
    cl = d.get("climate") or {}
    today, yday = cl.get("today") or {}, cl.get("yesterday") or {}
    # Prefer today's (possibly preliminary) report for "today"; yesterday report for yesterday.
    return today.get("hdd"), yday.get("hdd")

def sec_hdd(d):
    import graphics as G
    today_h, yday_h = _hdd_from(d)
    # If today's report is missing, we can still show yesterday + season from the morning CLI
    hdd = today_h or yday_h
    if not hdd:
        return ""
    def line(lab, row, prelim=False):
        if not row or row.get("observed") is None:
            return ""
        bits = [f'<div>{e(lab)}{" (so far)" if prelim else ""}</div><div><b>{row["observed"]:g}</b>']
        extra = []
        if row.get("normal") is not None:
            extra.append(f'normal {row["normal"]:g}')
        if row.get("departure") is not None:
            dep = row["departure"]
            extra.append(("+" if dep > 0 else "") + f"{dep:g} vs normal")
        if row.get("last_year") is not None:
            extra.append(f"last season {row['last_year']:g}")
        if extra:
            bits.append(' <span class="muted">· ' + " · ".join(extra) + "</span>")
        bits.append("</div>")
        return "".join(bits)
    today, yday = (d.get("climate") or {}).get("today") or {}, (d.get("climate") or {}).get("yesterday") or {}
    rows = []
    if today_h and today_h.get("day"):
        rows.append(line("Today", today_h["day"], prelim=bool(today.get("preliminary"))))
    if yday_h and yday_h.get("day"):
        rows.append(line("Yesterday", yday_h["day"]))
    src = today_h or yday_h
    if src:
        rows.append(line("Month to date", src.get("mtd")))
        rows.append(line("Season to date (since Jul 1)", src.get("season")))
    # ACIS daily series as small backup table if CLI day is missing
    acis = [x for x in (d.get("daily_history") or []) if x.get("hdd") is not None]
    acis_note = ""
    if acis:
        acis_note = '<p class="muted small">Daily heating degree days from NOAA RCCs ACIS at Fairbanks Intl (PAFA) are used for the past-week series; period totals and normals above are from the NWS climate report.</p>'
    graphic = G.furnace_hdd(src)
    return f"""<section id="hdd" class="card">
<h2>Heating degree days</h2>
<p class="muted">Base 65°F at Fairbanks Intl Airport. One heating degree day for each degree the daily average is below 65°F.</p>
{graphic}
<div class="kv">{"".join(rows)}</div>
{acis_note}
<p class="muted">Source: NWS Fairbanks daily climate report (CLIFAI). Season starts July 1. Last season is the same period a year earlier.</p>
</section>"""


from home_cap import net_label, age_text, css as _cap_css, JS as _CAP_JS
from map_ui import MAP_CSS, MAP_JS, map_button, map_panel

# ---------------- home / citizen stations (CWOP, amateur APRS, Ambient public) ----------------
HOME_CSS = r"""
.home-toggle{display:inline-flex;align-items:center;gap:10px;cursor:pointer;font-weight:600;user-select:none;margin:.2em 0 .6em}
.home-toggle input{position:absolute;opacity:0;width:1px;height:1px}
.home-toggle .sw{width:44px;height:26px;border-radius:999px;background:#c9d3da;position:relative;transition:background .15s;flex:none}
.home-toggle .sw::after{content:"";position:absolute;top:3px;left:3px;width:20px;height:20px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.3);transition:transform .15s}
.home-toggle input:checked + .sw{background:#2f8f5b}
.home-toggle input:checked + .sw::after{transform:translateX(18px)}
.home-toggle input:focus-visible + .sw{outline:2px solid #3b82f6;outline-offset:2px}
.citizen-badge{display:inline-block;font-size:.72rem;font-weight:700;letter-spacing:.02em;color:#7a4b00;background:#fff1d6;border:1px solid #f0d39a;border-radius:999px;padding:1px 8px;vertical-align:middle;margin-left:6px}
#home-list{list-style:none;margin:0;padding:0;display:grid;gap:6px}
#home-list li{display:grid;grid-template-columns:2fr auto auto auto;gap:6px 14px;align-items:baseline;padding:9px 12px;border-radius:12px;background:var(--soft,#f6f8fa)}
#home-list .nm{font-weight:650}
#home-list .src{display:block;font-weight:500;font-size:.78rem;color:var(--mut)}
#home-list .tf{font-variant-numeric:tabular-nums;font-weight:700;font-size:1.1rem;white-space:nowrap}
#home-list .ds,#home-list .tm{color:var(--mut);font-size:.85rem;white-space:nowrap;text-align:right}
.coldest li.home-row{border:1px dashed #e0b15a}
html:not(.home-on) .home-row,html:not(.home-on) #home-list,html:not(.home-on) .home-only{display:none!important}
html.home-on .home-off-note{display:none}
@media(max-width:560px){#home-list li{grid-template-columns:1fr auto}#home-list .ds,#home-list .tm{text-align:left}}
@media(prefers-color-scheme:dark){.citizen-badge{color:#ffd48a;background:#3a2c12;border-color:#6b5220}.coldest li.home-row{border-color:#8a6a2a}.home-toggle .sw{background:#3a4650}}
"""

HOME_CSS += _cap_css("html.home-on") + MAP_CSS + est_ui.EST_CSS

HOME_JS = r"""
(function(){
  var KEY='fbxw-home-stations';
  function on(){ try{ return localStorage.getItem(KEY)==='on'; }catch(e){ return false; } }
  function set(v){
    document.documentElement.classList.toggle('home-on', v);
    document.querySelectorAll('.home-toggle:not(.av-toggle) input').forEach(function(i){ i.checked=v; i.setAttribute('aria-checked', v?'true':'false'); });
    try{ localStorage.setItem(KEY, v?'on':'off'); }catch(e){}
  }
  document.querySelectorAll('.home-toggle:not(.av-toggle) input').forEach(function(i){ i.addEventListener('change', function(){ set(i.checked); }); });
  set(on());
  window.addEventListener('storage', function(ev){ if(ev.key===KEY) set(on()); });
})();
"""

HOME_JS += _CAP_JS + "\n(function(){ if(window.fbxwCap){ fbxwCap('coldest-list',15); fbxwCap('home-list',15); } })();\n" + MAP_JS

def _hm_ak(s):
    t = t_ak(s) if s else None
    return t.strftime("%-I:%M %p") if t else ""

def home_rows(d):
    h = d.get("home_stations") or {}
    return [s for s in (h.get("stations") or []) if s.get("temp_f") is not None]

def sec_home(d):
    h = d.get("home_stations")
    if h is None:
        return ""
    rows = sorted(home_rows(d), key=lambda s: s["temp_f"])
    official = {s.get("id") for s in (d.get("stations") or [])}
    items = []
    for s in rows:
        dup = ' <span class="muted small">· also in area stations</span>' if s["id"] in official else ""
        items.append(
            f'<li><span class="nm">{e(s["name"])} <span class="muted small">({e(s["id"])})</span>{dup}'
            f'<span class="src">{e(s.get("source") or "CWOP (citizen)")} · unofficial</span></span>'
            f'<span class="tf">{t1(s["temp_f"])}°F</span>'
            f'<span class="ds">{s["distance_mi"]:.1f} mi {e(s.get("direction") or "")}</span>'
            f'<span class="tm">{e(age_text(s))}</span></li>')
    excl = h.get("excluded") or []
    ex_txt = ""
    if excl:
        ex_txt = '<p class="muted small home-only">Left out as likely bad readings: ' + "; ".join(
            f'{e(x["name"])} ({e(x["id"])}), {e(x["reason"])}' for x in excl) + '.</p>'
    n_cat = h.get("catalog_count", len(rows) + len(excl))
    by = h.get("counts_by_source") or {}
    by_txt = " · ".join(f"{e(k)}: {v}" for k, v in sorted(by.items(), key=lambda kv: -kv[1]))
    body = f'<ul id="home-list">{"".join(items)}</ul>' if items else '<p class="muted home-only" id="home-list">No home stations with a fresh reading right now.</p>'
    return f'''<section id="home" class="card home">
<h2>Home stations <span class="citizen-badge">Unofficial · not quality-controlled</span></h2>
<label class="home-toggle"><input type="checkbox" role="switch" aria-checked="false"><span class="sw" aria-hidden="true"></span><span>Show home stations</span></label>{map_button("map/", "map-panel")}
{map_panel("map-panel", "map/")}
<p class="muted home-off-note">Off by default. Turn on to see {len(rows)} personal weather stations around Fairbanks (citizen, amateur-radio and Ambient Weather Network owners), and to add them to “Coldest right now”.</p>
{body}
{ex_txt}
<p class="muted small home-only">{len(rows)} of {n_cat} stations within {h.get("radius_mi", 44):.0f} miles of downtown Fairbanks are shown: each has a reading from the past 2 hours that passed a bad-reading check against official and nearby stations. By source: {by_txt}. Home stations are not quality-controlled like official stations; sensors in sun or near buildings can read warm. Sources: Citizen Weather Observer Program (<a href="https://www.wxqa.com/" rel="noopener">CWOP</a>) via NOAA MADIS and the National Weather Service; amateur-radio <a href="https://www.aprs-is.net/" rel="noopener">APRS-IS</a>; stations their owners made public on the <a href="https://ambientweather.net/" rel="noopener">Ambient Weather Network</a> (locations rounded to about 1 km).</p>
</section>'''
