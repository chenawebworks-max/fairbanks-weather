"""Aviation section on/off switch (v1.3.11), shared by the web page and the iPhone web app.

Default is on. The choice is stored in localStorage ('fbxw-aviation' = on|off) and applied before first paint by
AV_HEAD (an inline script in <head>), so a hidden section never flashes. Hidden means the section is display:none."""

AV_CSS = r"""
html.av-off .avblock{display:none!important}
.avset{margin:18px 0 6px;padding:10px 14px;border-radius:12px;border:1px solid rgba(127,127,127,.35);font-size:.92rem}
.avset .home-toggle{margin:0}
.avset .muted{margin:4px 0 0;font-size:.82rem}
"""

AV_HEAD = r"""<script>(function(){try{if(localStorage.getItem('fbxw-aviation')==='off')document.documentElement.classList.add('av-off')}catch(e){}})();</script>"""

AV_JS = r"""
(function(){
  var KEY='fbxw-aviation';
  function on(){ try{ return localStorage.getItem(KEY)!=='off'; }catch(e){ return true; } }
  function set(v){
    document.documentElement.classList.toggle('av-off', !v);
    document.querySelectorAll('.av-toggle input').forEach(function(i){ i.checked=v; i.setAttribute('aria-checked', v?'true':'false'); });
    document.querySelectorAll('a[href="#aviation"],a[href="#avsearch"]').forEach(function(a){ a.style.display=v?'':'none'; });
    try{ localStorage.setItem(KEY, v?'on':'off'); }catch(e){}
  }
  document.querySelectorAll('.av-toggle input').forEach(function(i){ i.addEventListener('change', function(){ set(i.checked); }); });
  set(on());
  window.addEventListener('storage', function(ev){ if(ev.key===KEY) set(on()); });
})();
"""

def switch_html():
    return ('<div class="avset" id="display-options"><label class="home-toggle av-toggle"><input type="checkbox" role="switch" aria-checked="true" checked>'
            '<span class="sw" aria-hidden="true"></span><span>Show aviation section (PAFA weather, airport search and flight plan)</span></label>'
            '<p class="muted">On by default. Remembered on this device. The Android app has the same switch in its Settings.</p></div>')

def wrap(inner):
    return f'<div class="avblock">{inner}</div>'
