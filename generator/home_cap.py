"""Shared bits for the Home stations lists (web page + iPhone web app): age text, labels, and a
"show all" cap so ~100 unofficial stations don't bury the page."""
import datetime as dt

NET_LABEL = {"CWOP": "CWOP", "APRS": "Amateur APRS", "Ambient": "Ambient"}
CAP_N = 15

def net_label(s):
    return NET_LABEL.get(s.get("network") or "", "CWOP")

def age_text(s, now=None):
    """'12 min ago' from the station's last report time (ISO UTC)."""
    try:
        t = dt.datetime.fromisoformat(s["time"])
        now = now or dt.datetime.now(dt.timezone.utc)
        m = max(0, int((now - t).total_seconds() // 60))
    except Exception:
        m = s.get("age_min")
        if m is None: return ""
    if m < 1: return "just now"
    if m < 60: return f"{m} min ago"
    return f"{m // 60} h {m % 60} min ago"

def css(on_sel):
    return (".cap-btn{display:none;margin:10px auto 2px;padding:9px 16px;border-radius:999px;border:1px solid #9bb3c0;"
            "background:transparent;color:inherit;font:inherit;font-weight:650;cursor:pointer}"
            f"{on_sel} .capped>:nth-child(n+{CAP_N + 1}){{display:none!important}}"
            f"{on_sel} .cap-btn{{display:block!important}}")

JS = r"""
window.fbxwCap=function(id,n){
  var el=document.getElementById(id); if(!el) return;
  var total=el.children.length, btn=document.getElementById(id+'-cap');
  if(total<=n){ el.classList.remove('capped'); if(btn) btn.remove(); return; }
  if(!btn){
    btn=document.createElement('button'); btn.type='button'; btn.id=id+'-cap'; btn.className='cap-btn';
    el.classList.add('capped');
    btn.addEventListener('click',function(){
      var c=el.classList.toggle('capped'); btn.setAttribute('data-open', c?'0':'1');
      btn.textContent=c?('Show all '+el.children.length+' stations'):'Show fewer';
    });
    el.parentNode.insertBefore(btn, el.nextSibling);
  }
  btn.textContent=el.classList.contains('capped')?('Show all '+total+' stations'):'Show fewer';
};
"""
