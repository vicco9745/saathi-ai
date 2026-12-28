import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<(style|script) id="(saFlat|saEdge)">.*?</\1>\n?', '', s, flags=re.S)
add = '<style id="saEdge">html.sa-edge :has(> .composer){padding-bottom:14px!important}html.sa-edge :has(> #hamburgerBtn){transform:translateY(24px)}</style>\n<script id="saEdge">if(navigator.userAgent.indexOf("SaathiEdge")>-1){var f=function(){document.documentElement.classList.toggle("sa-edge",innerHeight>screen.height*0.75)};addEventListener("resize",f);f()}</script>\n'
i = s.rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + add + s[i:])
print("OK")
