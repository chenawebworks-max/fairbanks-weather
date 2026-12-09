"""Map button + lazy-loaded map panel for the Home stations section (web page and iPhone web app)."""

MAP_CSS = r"""
.mapbtn{display:inline-flex;align-items:center;gap:7px;margin:0 0 .6em 10px;padding:6px 14px;border-radius:999px;border:1px solid #2f8f5b;background:transparent;color:inherit;font:inherit;font-weight:650;cursor:pointer;vertical-align:middle}
.mapbtn[aria-expanded="true"]{background:#2f8f5b;color:#fff}
.mapbtn .ic{font-size:1.05em;line-height:1}
.mapwrap{margin:.2em 0 .8em}
.mapwrap iframe{display:block;width:100%;height:min(72vh,620px);min-height:420px;border:0;border-radius:14px;background:#0a1016}
.mapwrap .mapfoot{margin:.35em 0 0;font-size:.8rem}
@media(prefers-color-scheme:dark){.mapbtn{border-color:#4fbf7f}}
"""

MAP_JS = r"""
(function(){
  document.querySelectorAll('.mapbtn').forEach(function(b){
    b.addEventListener('click', function(){
      var w=document.getElementById(b.getAttribute('aria-controls')); if(!w) return;
      var open=b.getAttribute('aria-expanded')==='true';
      if(open){ w.hidden=true; b.setAttribute('aria-expanded','false'); b.querySelector('.lbl').textContent='Map'; return; }
      if(!w.querySelector('iframe')){
        var f=document.createElement('iframe');
        f.src=b.getAttribute('data-map')+(b.getAttribute('data-map').indexOf('?')<0?'?':'&')+'v=1';
        f.title='Map of home and official weather stations around Fairbanks';
        f.loading='lazy'; f.setAttribute('allow','geolocation'); f.setAttribute('referrerpolicy','strict-origin-when-cross-origin');
        w.insertBefore(f, w.firstChild);
      }
      w.hidden=false; b.setAttribute('aria-expanded','true'); b.querySelector('.lbl').textContent='Hide map';
      try{ w.scrollIntoView({behavior:'smooth',block:'nearest'}); }catch(e){}
    });
  });
})();
"""

def map_button(map_url, panel_id):
    return (f'<button type="button" class="mapbtn" aria-expanded="false" aria-controls="{panel_id}" data-map="{map_url}">'
            f'<span class="ic" aria-hidden="true">&#128506;</span><span class="lbl">Map</span></button>')

def map_panel(panel_id, full_url):
    return (f'<div class="mapwrap" id="{panel_id}" hidden><p class="mapfoot muted"><a href="{full_url}" target="_blank" rel="noopener">Open the map full screen</a> · '
            f'Map data &copy; <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> contributors</p></div>')

MAP_CSS += ".mapwrap .mapfoot a{color:#1d6fa5;text-decoration:underline}\n"
