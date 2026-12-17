p = 'index.html'
s = open(p, encoding='utf-8').read()
if '/*sa-swipe*/' in s:
    print('ALREADY ADDED')
    raise SystemExit
JS = r"""<script id="sa-swipe">/*sa-swipe*/
(function(){
var hb=document.getElementById('hamburgerBtn'),ov=document.getElementById('overlay');
if(!hb||!ov)return;
var sx=0,sy=0,t0=0,on=0,edge=0;
function isOpen(){try{return getComputedStyle(ov).display!=='none';}catch(e){return false;}}
document.addEventListener('touchstart',function(e){if(e.touches.length!==1){on=0;return;}var t=e.touches[0];sx=t.clientX;sy=t.clientY;t0=Date.now();on=1;edge=sx<=40;},{passive:true});
document.addEventListener('touchend',function(e){if(!on)return;on=0;if(!hb.offsetParent)return;var t=e.changedTouches[0],dx=t.clientX-sx,dy=t.clientY-sy;
if(Math.abs(dx)<60||Math.abs(dy)>Math.abs(dx)*0.6||Date.now()-t0>700)return;
if(!isOpen()){if(edge&&dx>0)hb.click();}
else if(dx<0){ov.click();}
},{passive:true});
})();
</script>"""
i = s.rfind('</body>')
if i < 0:
    print('NOT FOUND')
    raise SystemExit
open(p, 'w', encoding='utf-8').write(s[:i] + JS + s[i:])
print('OK')
