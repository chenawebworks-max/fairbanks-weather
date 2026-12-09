"""Airport search + flight-plan card for the web page and the iPhone web app (v1.3.9).

The card holds the search box (autocomplete, recent searches) and two buttons. The results and the flight plan open in a
lazy-loaded panel that embeds av/index.html (one renderer shared by the web page, the PWA and the Android app)."""

AVS_CSS = r"""
.avs .avs-form{display:flex;gap:8px;margin:6px 0 4px;position:relative}
.avs .avs-field{position:relative;flex:1;min-width:0}
.avs input[type=search]{width:100%;padding:10px 12px;border-radius:10px;border:1px solid rgba(127,127,127,.55);background:rgba(127,127,127,.08);color:inherit;font:inherit;font-size:16px}
.avs .avs-btn{padding:9px 16px;border-radius:12px;border:0;background:#1d6fa5;color:#fff;font:inherit;font-weight:750;cursor:pointer}
.avs .avs-btn.sec{background:transparent;color:inherit;border:1px solid rgba(127,127,127,.6)}
.avs .avs-sug{position:absolute;z-index:40;left:0;right:0;top:100%;margin:2px 0 0;padding:0;list-style:none;background:#10293a;color:#e8f3f7;border:1px solid #2d4a5c;border-radius:10px;max-height:280px;overflow:auto;box-shadow:0 8px 24px rgba(0,0,0,.45)}
.avs .avs-sug li{padding:8px 11px;border-bottom:1px solid rgba(127,127,127,.25);cursor:pointer}
.avs .avs-sug li:last-child{border:0}.avs .avs-sug li.on,.avs .avs-sug li:hover{background:#1b3f57}
.avs .avs-sug small{display:block;opacity:.75}
.avs .avs-chips{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:6px 0}
.avs .avs-chips .l{font-size:.78rem;opacity:.7}
.avs .avs-chip{padding:3px 11px;border-radius:999px;border:1px solid rgba(127,127,127,.55);background:transparent;color:inherit;font:inherit;font-size:.85rem;font-weight:650;cursor:pointer}
.avs .avs-actions{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 2px}
.avs .avs-panel{margin:8px 0 0}
.avs .avs-panel iframe{display:block;width:100%;height:560px;border:0;border-radius:12px;background:#0a1016}
.avs .avs-foot{font-size:.8rem;opacity:.8;margin:6px 0 0}
.avs .avs-foot a{color:inherit;text-decoration:underline}
"""

AVS_JS = r"""
(function(){
  var root=document.getElementById('avsearch'); if(!root) return;
  var AV=root.getAttribute('data-av'), API=root.getAttribute('data-api');
  var q=root.querySelector('input'), sug=root.querySelector('.avs-sug'), panel=root.querySelector('.avs-panel');
  var frame=null, items=[], sel=-1, t=null, seq=0;
  function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]);});}
  function recents(){ try{return JSON.parse(localStorage.getItem('fbxw.av.recent'))||[];}catch(e){return [];} }
  function drawRecent(){
    var r=recents(), el=root.querySelector('.avs-chips');
    el.innerHTML=r.length?'<span class="l">Recent:</span>'+r.map(function(x){return '<button type="button" class="avs-chip" data-id="'+esc(x.id)+'" title="'+esc(x.name)+'">'+esc(x.id)+'</button>';}).join(''):'';
  }
  function show(url){
    panel.hidden=false;
    if(!frame){ frame=document.createElement('iframe'); frame.title='Airport weather and flight plan'; frame.setAttribute('scrolling','no'); frame.setAttribute('referrerpolicy','strict-origin-when-cross-origin'); panel.insertBefore(frame,panel.firstChild); }
    frame.src=url;
    root.querySelector('.avs-full').href=url.replace('embed=1&','').replace('&embed=1','').replace('?embed=1','');
    try{ panel.scrollIntoView({behavior:'smooth',block:'nearest'}); }catch(e){}
  }
  function openAir(id){ if(!id) return; clearTimeout(t); seq++; sug.hidden=true; q.value=id; show(AV+'?embed=1&id='+encodeURIComponent(id)); }
  function openPlan(){ show(AV+'?embed=1&tab=plan&from=PAFA&go=0'); }
  function hide(){ sug.hidden=true; sel=-1; }
  function draw(){
    sug.innerHTML=items.map(function(a,i){return '<li data-i="'+i+'" class="'+(i===sel?'on':'')+'"><b>'+esc(a.id)+'</b>'+(a.iata&&a.iata!==a.id?' · '+esc(a.iata):'')+'<small>'+esc(a.name)+(a.city?' — '+esc(a.city):'')+(a.state?', '+esc(a.state):'')+'</small></li>';}).join('');
    sug.hidden=!items.length;
  }
  q.addEventListener('input',function(){
    clearTimeout(t); var v=q.value.trim(); if(v.length<2){ hide(); return; }
    t=setTimeout(function(){ var my=++seq; fetch(API+'?a=search&q='+encodeURIComponent(v)).then(function(r){return r.json();}).then(function(r){ if(my!==seq) return; items=(r&&r.results)||[]; sel=-1; draw(); }).catch(function(){}); },180);
  });
  q.addEventListener('keydown',function(e){
    if(sug.hidden) return;
    if(e.key==='ArrowDown'){ sel=Math.min(items.length-1,sel+1); draw(); e.preventDefault(); }
    else if(e.key==='ArrowUp'){ sel=Math.max(0,sel-1); draw(); e.preventDefault(); }
    else if(e.key==='Enter'&&sel>=0){ openAir(items[sel].id); e.preventDefault(); }
    else if(e.key==='Escape'){ hide(); }
  });
  function pickEvt(e){ var l=e.target.closest('li'); if(l){ e.preventDefault(); openAir(items[+l.getAttribute('data-i')].id); } }
  sug.addEventListener('mousedown',pickEvt); sug.addEventListener('touchend',pickEvt);
  q.addEventListener('blur',function(){ setTimeout(hide,150); });
  root.querySelector('form').addEventListener('submit',function(e){
    e.preventDefault(); var v=q.value.trim(); if(!v) return;
    if(/^[A-Za-z0-9]{3,4}$/.test(v)) openAir(v.toUpperCase());
    else fetch(API+'?a=search&q='+encodeURIComponent(v)).then(function(r){return r.json();}).then(function(r){ var a=r&&r.results&&r.results[0]; if(a) openAir(a.id); }).catch(function(){});
  });
  root.querySelector('.avs-plan').addEventListener('click',openPlan);
  root.querySelector('.avs-chips').addEventListener('click',function(e){ var b=e.target.closest('button[data-id]'); if(b) openAir(b.getAttribute('data-id')); });
  window.addEventListener('message',function(e){ var d=e.data; if(d&&d.fbxwAv&&frame&&e.source===frame.contentWindow){ frame.style.height=Math.max(300,d.h)+'px'; drawRecent(); } });
  drawRecent();
})();
"""

def sec_avsearch(base=""):
    """base: path prefix from the page to the fairbanks-weather root ('' for the web page, '../' for the app)."""
    av, api = f"{base}av/", f"{base}api/av.php"
    return (f'<section id="avsearch" class="card avs" data-av="{av}" data-api="{api}" aria-label="Search any airport and make a flight plan">'
            f'<h2>Other airports &amp; flight plan</h2>'
            f'<p class="muted" style="margin:0 0 6px;font-size:.9rem">Weather, TAF and NOTAMs for any US airport, plus a simple flight plan with weather alerts at both ends.</p>'
            f'<form class="avs-form" autocomplete="off" role="search"><div class="avs-field">'
            f'<input type="search" placeholder="Airport: PAFA, FAI, PANC, 2AK, Anchorage…" aria-label="Search airports by ICAO or FAA id, name or city" autocapitalize="characters" autocomplete="off" spellcheck="false" enterkeyhint="search">'
            f'<ul class="avs-sug" hidden></ul></div><button class="avs-btn" type="submit">Search</button></form>'
            f'<div class="avs-chips"></div>'
            f'<div class="avs-actions"><button type="button" class="avs-btn sec avs-plan">&#9992; Create flight plan</button></div>'
            f'<div class="avs-panel" hidden><p class="avs-foot"><a class="avs-full" target="_blank" rel="noopener" href="{av}">Open full screen</a> · '
            f'Not for flight planning; get an official briefing (1-800-WX-BRIEF / <a href="https://www.1800wxbrief.com/" target="_blank" rel="noopener">1800wxbrief.com</a>). '
            f'NOTAMs by <a href="https://freeflightmap.com/" target="_blank" rel="noopener">FreeFlightMap</a>; weather by <a href="https://aviationweather.gov/" target="_blank" rel="noopener">NOAA AWC</a>; map &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors.</p></div>'
            f'<script>{AVS_JS}</script></section>')
