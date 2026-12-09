"""PAFA aviation card for the web page and the iPhone web app (rendered in the browser from data.json 'aviation')."""
import html, json

CSS = r"""
.av .av-pill{display:inline-block;padding:2px 12px;border-radius:999px;color:#fff;font-weight:800;font-size:.95rem;letter-spacing:.02em;vertical-align:middle;margin-left:6px}
.av .av-vfr{background:#16a34a}.av .av-mvfr{background:#2563eb}.av .av-ifr{background:#dc2626}.av .av-lifr{background:#c026d3}.av .av-unk{background:#64748b}
.av .av-sub{margin:2px 0 8px;font-size:.88rem;opacity:.8}
.av .av-grid{list-style:none;margin:6px 0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:6px 14px}
.av .av-grid li{display:flex;flex-direction:column;font-size:.95rem;min-width:0}
.av .av-grid li span{font-size:.75rem;text-transform:uppercase;letter-spacing:.04em;opacity:.65}
.av .av-grid li b{font-weight:700;overflow-wrap:anywhere}
.av .av-line{margin:8px 0;font-size:.93rem;line-height:1.4}
.av .av-flag{display:inline-block;margin:0 4px 2px 0;padding:1px 9px;border-radius:999px;background:#b91c1c;color:#fff;font-size:.8rem;font-weight:700}
.av .av-ok{opacity:.8}
.av .av-warn{margin:6px 0;padding:6px 10px;border-radius:8px;background:rgba(217,119,6,.18);font-size:.88rem}
.av details.av-more{margin-top:10px;border-top:1px solid rgba(127,127,127,.3);padding-top:8px}
.av details.av-more>summary{cursor:pointer;font-weight:700;color:var(--accent,#5ccfe6);list-style-position:inside}
.av h3{margin:16px 0 6px;font-size:1.02rem}
.av .av-raw{margin:4px 0 8px;padding:8px 10px;border-radius:8px;background:rgba(127,127,127,.16);font:12.5px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.av dl.av-dec{margin:6px 0;display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:.92rem}
.av dl.av-dec dt{opacity:.7}.av dl.av-dec dd{margin:0;overflow-wrap:anywhere}
.av .av-row{padding:7px 0;border-bottom:1px solid rgba(127,127,127,.2);font-size:.9rem}
.av .av-row small{display:block;opacity:.7;font-size:.78rem;margin-top:2px;overflow-wrap:anywhere}
.av .av-per{margin:6px 0;padding:8px 10px;border-radius:10px;background:rgba(127,127,127,.12);font-size:.9rem}
.av .av-per b{display:block;margin-bottom:2px}
.av .av-n{margin:8px 0;padding:9px 11px;border-radius:10px;background:rgba(127,127,127,.12);border-left:5px solid #64748b}
.av .av-n.r0{border-color:#dc2626}.av .av-n.r1{border-color:#f59e0b}.av .av-n.r2{border-color:#2563eb}
.av .av-n .av-nh{font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;opacity:.8;margin-bottom:3px}
.av .av-n .av-nt{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.92rem;line-height:1.4}
.av .av-n .av-nm{margin-top:5px;font-size:.78rem;opacity:.75}
.av .av-note{margin:14px 0 4px;padding:8px 10px;border-radius:8px;background:rgba(217,119,6,.18);font-weight:700;font-size:.9rem}
.av .av-src{font-size:.8rem;opacity:.75;margin:6px 0}
.av a{color:inherit;text-decoration:underline}
"""

JS = r"""
(function(){
  var COL={VFR:'av-vfr',MVFR:'av-mvfr',IFR:'av-ifr',LIFR:'av-lifr'};
  function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g,function(c){return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]);}); }
  function pill(c){ return '<span class="av-pill '+(COL[c]||'av-unk')+'">'+esc(c||'—')+'</span>'; }
  function row(k,v){ return '<li><span>'+esc(k)+'</span><b>'+esc(v)+'</b></li>'; }
  function dec(k,v){ return '<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>'; }
  function render(av){
    var m=av.metar, t=av.taf, n=av.notams||{}, h='';
    h+='<h2>PAFA aviation '+pill(av.category)+'</h2>';
    h+='<p class="av-sub">Fairbanks Intl (PAFA)'+(m&&m.time_ak?' · METAR '+esc(m.time_ak):'')+(av.category_name?' · '+esc(av.category_name):'')+'</p>';
    if(av.metar_age_min!=null && av.metar_age_min>90) h+='<div class="av-warn">This observation is '+Math.round(av.metar_age_min/60*10)/10+' hours old.</div>';
    if(m){
      h+='<ul class="av-grid">'+row('Wind',m.wind)+row('Visibility',m.visibility)+row('Ceiling',m.ceiling)+row('Temp / dew point',m.temperature.replace(/ \(.*?\)/,'')+' / '+m.dewpoint.replace(/ \(.*?\)/,''))+row('Altimeter',(m.altimeter_inhg!=null?m.altimeter_inhg.toFixed(2)+' inHg':m.altimeter))+(m.weather&&m.weather!=='None reported'?row('Weather',m.weather):'')+'</ul>';
    } else h+='<p class="av-line av-ok">Latest METAR unavailable right now.</p>';
    h+='<p class="av-line"><b>TAF</b> '+esc(t?t.summary:'unavailable right now')+'</p>';
    var nl='<b>NOTAMs</b> ';
    if(n.ok===false||n.count==null){ nl+='unavailable right now'; }
    else {
      nl+=esc(n.count)+' active';
      var fl='';
      if(n.closures) fl+='<span class="av-flag">'+n.closures+' runway/taxiway/airport closure'+(n.closures>1?'s':'')+'</span>';
      if(n.nav_outages) fl+='<span class="av-flag">'+n.nav_outages+' nav/equipment outage'+(n.nav_outages>1?'s':'')+'</span>';
      nl+=' · '+(fl||'<span class="av-ok">no closures or nav outages listed</span>');
      if(n.stale) nl+=' <span class="av-ok">(last good copy from '+esc(n.fetched_ak)+')</span>';
    }
    h+='<p class="av-line">'+nl+'</p>';
    h+='<details class="av-more"><summary>Details: METAR, TAF and every NOTAM</summary>';
    if(m){
      h+='<h3>Latest METAR</h3><div class="av-raw">'+esc(m.raw)+'</div><dl class="av-dec">'
        +dec('Type',m.type)+dec('Observed',m.time_ak_full)+dec('Flight category',m.category+(av.category_name?' ('+av.category_name+')':''))
        +dec('Wind',m.wind)+dec('Visibility',m.visibility)+dec('Weather',m.weather)+dec('Sky',m.sky)+dec('Ceiling',m.ceiling)
        +dec('Temperature',m.temperature)+dec('Dew point',m.dewpoint)+dec('Altimeter',m.altimeter)+'</dl>';
    }
    if(av.recent&&av.recent.length){
      h+='<h3>Recent observations</h3>';
      av.recent.forEach(function(r){ h+='<div class="av-row"><b>'+esc(r.time_ak)+'</b> '+pill(r.category)+' '+esc(r.summary.replace(/^[A-Z]+ · /,''))+'<small>'+esc(r.raw)+'</small></div>'; });
    }
    if(t){
      h+='<h3>TAF</h3><p class="av-src">Issued '+esc(t.issued_ak)+' · Valid '+esc(t.valid_ak)+'</p><div class="av-raw">'+esc(t.raw)+'</div>';
      (t.periods||[]).forEach(function(p){
        h+='<div class="av-per"><b>'+esc(p.label)+' · '+esc(p.change)+' '+pill(p.category)+'</b>Wind '+esc(p.wind)+' · Visibility '+esc(p.visibility)+'<br>'+esc(p.weather)+' · '+esc(p.sky)+'</div>';
      });
    }
    h+='<h3>NOTAMs'+(n.count!=null?' ('+esc(n.count)+' active)':'')+'</h3>';
    if(n.ok===false){ h+='<p class="av-line">The NOTAM source did not answer. Check the FAA NOTAM Search below.</p>'; }
    else if(!(n.items||[]).length){ h+='<p class="av-line av-ok">No active NOTAMs listed for PAFA.</p>'; }
    else {
      h+='<p class="av-src">Closures, navaid outages and runway items first, then other items. Times are Alaska time.'+(n.fetched_ak?' Fetched '+esc(n.fetched_ak)+'.':'')+'</p>';
      n.items.forEach(function(i){
        var chips=(i.flag==='closure'?'<span class="av-flag">CLOSURE</span> ':'')+(i.flag==='navaid'?'<span class="av-flag" style="background:#b45309">OUTAGE</span> ':'')+(i.upcoming?'<span class="av-flag" style="background:#475569">UPCOMING</span> ':'');
        h+='<div class="av-n r'+(i.rank<3?i.rank:3)+'"><div class="av-nh">'+chips+esc(i.category)+' · '+esc((i.numbers||[i.number]).join(' / '))+'</div><div class="av-nt">'+esc(i.text)+'</div><div class="av-nm">Effective '+esc(i.start_ak||'—')+' · Expires '+esc(i.end_ak||'—')+(i.end_estimated?' (estimated)':'')+'</div></div>';
      });
    }
    h+='<div class="av-note">Not for flight planning; use official sources.</div>';
    h+='<p class="av-src">METAR and TAF: <a href="https://aviationweather.gov/" rel="noopener">NOAA Aviation Weather Center</a>. NOTAMs: <a href="https://freeflightmap.com/" rel="noopener">FreeFlightMap</a>, from FAA NOTAM data. Official sources: <a href="https://aviationweather.gov/" rel="noopener">aviationweather.gov</a> and <a href="https://notams.aim.faa.gov/notamSearch/" rel="noopener">FAA NOTAM Search</a>. Updated '+esc(av.updated_ak)+'.</p>';
    h+='</details>';
    return h;
  }
  function mount(av){
    var root=document.getElementById('av-root');
    if(!root||!av) return;
    var old=root.querySelector('details.av-more');
    var open=old&&old.open, y=window.scrollY;
    root.innerHTML=render(av);
    if(open){ var nd=root.querySelector('details.av-more'); if(nd) nd.open=true; }
  }
  window.fbxwAvRender=mount;
  var el=document.getElementById('av-data');
  if(el){ try{ mount(JSON.parse(el.textContent)); }catch(e){} }
})();
"""

def sec_aviation(d):
    av = d.get("aviation")
    if not av:
        return ""
    m = av.get("metar") or {}
    n = av.get("notams") or {}
    t = av.get("taf") or {}
    fallback = (f'<h2>PAFA aviation</h2><p>Flight category {html.escape(str(av.get("category") or "unknown"))}. '
                f'{html.escape(m.get("raw") or "")}</p><p>TAF: {html.escape(t.get("summary") or "unavailable")}. '
                f'NOTAMs: {html.escape(str(n.get("count")) if n.get("count") is not None else "unavailable")} active. '
                f'Not for flight planning; use official sources.</p>')
    payload = json.dumps(av, separators=(",", ":"), default=str).replace("</", "<\\/")
    return (f'<section id="aviation" class="card av" aria-label="PAFA aviation weather and NOTAMs">'
            f'<div id="av-root">{fallback}</div>'
            f'<script type="application/json" id="av-data">{payload}</script>'
            f'<script>{JS}</script></section>')
