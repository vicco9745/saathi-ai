p = 'index.html'
s = open(p, encoding='utf-8').read()
if '/*sa-clicksnd*/' in s:
    print('ALREADY ADDED')
    raise SystemExit
JS = r"""<script id="sa-clicksnd">/*sa-clicksnd*/
(function(){
var ctx=null,last=0;
function ac(){if(!ctx){try{var C=window.AudioContext||window.webkitAudioContext;if(C)ctx=new C();}catch(e){}}return ctx;}
function tick(){var c=ac();if(!c)return;try{if(c.state==='suspended')c.resume();
var t=c.currentTime,o=c.createOscillator(),g=c.createGain();
o.type='sine';o.frequency.setValueAtTime(520,t);o.frequency.exponentialRampToValueAtTime(200,t+0.04);
g.gain.setValueAtTime(0.0001,t);g.gain.exponentialRampToValueAtTime(0.3,t+0.004);g.gain.exponentialRampToValueAtTime(0.0001,t+0.08);
o.connect(g);g.connect(c.destination);o.start(t);o.stop(t+0.09);}catch(e){}}
document.addEventListener('pointerdown',function(){ac();},{passive:true,capture:true});
document.addEventListener('click',function(e){if(!e.isTrusted)return;var el=e.target&&e.target.closest?e.target.closest('button,[role="button"],a[href],.icon-btn,summary,input[type="button"],input[type="submit"]'):null;if(!el||el.disabled)return;var n=Date.now();if(n-last<60)return;last=n;tick();try{if(navigator.vibrate)navigator.vibrate(18);}catch(e){}},true);
})();
</script>"""
i = s.rfind('</body>')
if i < 0:
    print('NOT FOUND')
    raise SystemExit
open(p, 'w', encoding='utf-8').write(s[:i] + JS + s[i:])
print('OK')
