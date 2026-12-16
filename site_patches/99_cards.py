p = 'index.html'
s = open(p, encoding='utf-8').read()
if '/*sa-cards*/' in s:
    print('ALREADY ADDED')
    raise SystemExit
R1o = "const row=document.createElement('div');row.className='msg-row '+(m.role==='user'?'user':'ai');"
R1n = R1o + "row.dataset.mi=idx;"
R2o = "pendingReply.text=replyText;if(!chat.__titled"
R2n = "pendingReply.text=replyText;try{window.__saCardFetch&&window.__saCardFetch(pendingReply,combinedText);}catch(_e){}if(!chat.__titled"
c1, c2 = s.count(R1o), s.count(R2o)
if c1 != 1 or c2 != 1:
    print('NOT FOUND', c1, c2)
    raise SystemExit
JS = r"""<script id="sa-cards">/*sa-cards*/
(function(){
var CART='<svg viewBox="0 0 24 24"><circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a1 1 0 0 0 1 .8h8.9a1 1 0 0 0 1-.8L20 8H6"/></svg>';
var ARR='<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
function esc(t){return String(t==null?'':t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function ok(u){return /^https?:\/\//i.test(String(u||''));}
function css(){if(document.getElementById('sa-cards-css'))return;var s=document.createElement('style');s.id='sa-cards-css';s.textContent='.sa-card{display:flex;gap:14px;align-items:stretch;margin:12px 0;padding:12px;border:1px solid var(--border);border-radius:20px;background:var(--panel-bg);width:100%;max-width:520px;box-sizing:border-box;white-space:normal;text-align:left}.sa-card img{width:96px;min-height:112px;border-radius:14px;object-fit:cover;flex-shrink:0;background:var(--icon-hover)}.sa-b{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px}.sa-n{font-size:17px;font-weight:700;color:var(--text);line-height:1.3}.sa-p{font-size:13px;line-height:1.45;color:var(--text-muted)}.sa-pr{font-size:17px;font-weight:700;color:var(--text)}.sa-bt{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto}.sa-bt a{display:inline-flex;align-items:center;gap:6px;padding:8px 14px;border-radius:12px;font-size:13.5px;font-weight:600;text-decoration:none;border:1px solid var(--border);color:var(--text)}.sa-bt a.sa-buy{background:var(--accent);border-color:var(--accent);color:#fff}.sa-bt svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}';document.head.appendChild(s);}
function build(c){css();var hi=c.lang==='hi';var el=document.createElement('div');el.className='sa-card';
var h='<img src="'+esc(c.image)+'" alt="" referrerpolicy="no-referrer"><div class="sa-b"><div class="sa-n">'+esc(c.name)+'</div>';
if(c.points&&c.points.length)h+='<div class="sa-p">'+esc(c.points.join(' '))+'</div>';
if(c.price)h+='<div class="sa-pr">'+esc(c.price)+'</div>';
h+='<div class="sa-bt">';
if(c.price&&ok(c.buy))h+='<a class="sa-buy" target="_blank" rel="noopener" href="'+esc(c.buy)+'">'+CART+(hi?'खरीदें':'Buy')+'</a>';
if(ok(c.url))h+='<a target="_blank" rel="noopener" href="'+esc(c.url)+'">'+(hi?'विवरण देखें':'View Details')+ARR+'</a>';
h+='</div></div>';el.innerHTML=h;
var im=el.querySelector('img');im.onerror=function(){el.remove();};return el;}
function scan(){try{var chat=getCurrentChat();if(!chat)return;
messagesList.querySelectorAll('.msg-row.ai[data-mi]').forEach(function(r){
var m=chat.messages[+r.dataset.mi];if(!m||!m.card||r.querySelector('.sa-card'))return;
var el=build(m.card);var b=r.querySelector('.bubble');
if(b&&b.parentNode===r)b.insertAdjacentElement('afterend',el);else r.appendChild(el);});}catch(e){}}
window.__saCardFetch=function(m,q){try{q=String(q||'').trim();if(q.length<4||q.length>200||m.card)return;
var lang=/[\u0900-\u097F]/.test(q)?'hi':'en';
fetch(SAATHI_API_BASE+'/v1/cards',{method:'POST',headers:{'Content-Type':'application/json','X-API-Key':SAATHI_KEY},body:JSON.stringify({q:q})})
.then(function(r){return r.ok?r.json():null;})
.then(function(d){if(d&&d.card&&d.card.image){d.card.lang=lang;m.card=d.card;try{saveChats();}catch(_){}try{renderMessages();}catch(_){}}})
.catch(function(){});}catch(e){}};
var ml=(typeof messagesList!=='undefined')?messagesList:document.getElementById('messagesList');
if(ml){new MutationObserver(scan).observe(ml,{childList:true});scan();}
})();
</script>"""
n = s.replace(R1o, R1n).replace(R2o, R2n)
i = n.rfind('</body>')
if i < 0:
    print('NOT FOUND body')
    raise SystemExit
open(p, 'w', encoding='utf-8').write(n[:i] + JS + n[i:])
print('OK')
