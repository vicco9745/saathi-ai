p = 'index.html'
s = open(p, encoding='utf-8').read()
if '/*ratepos83*/' in s:
    print('ALREADY ADDED')
    raise SystemExit
R = [
("b.style.top='102px';/*ratepos82*/",
 "var __c=document.getElementById('mainComposer'),__r=__c?__c.getBoundingClientRect():r;b.style.top='auto';b.style.bottom=((__r&&__r.height>0&&__r.top>0)?Math.round(window.innerHeight-__r.top+28):130)+'px';/*ratepos83*/"),
("padding:14px 18px;border-radius:20px;background:var(--panel-bg,#fff);color:var(--text,#1a1c2e);font-size:15px;border-radius:24px;box-shadow:0 4px 20px rgba(0,0,0,.14);",
 "padding:22px 20px;border-radius:18px;background:rgba(128,128,128,.14);color:var(--text,#1a1c2e);font-size:15px;box-shadow:none;"),
("var s0=b.querySelector('.cri svg');if(s0){",
 "var __ci=b.querySelector('.cri');if(__ci)__ci.style.display='none';var s0=b.querySelector('.cri svg');if(s0){"),
]
bad = [o[:30] for o, n in R if s.count(o) != 1]
if bad:
    print('NOT FOUND', bad)
    raise SystemExit
for o, n in R:
    s = s.replace(o, n)
open(p, 'w', encoding='utf-8').write(s)
print('OK')
