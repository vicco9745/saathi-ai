p = "index.html"
s = open(p, encoding="utf-8").read()
css = '<style id="saSmallRound">html #hamburgerBtn,html #allChatsBack,html #callMenuBtn,html body .sa-white,html body .sa-round{width:42px!important;height:42px!important;min-width:42px!important;min-height:42px!important;padding:0!important}</style>\n'
if 'id="saSmallRound"' not in s:
    i = s.rfind("</body>")
    open(p, "w", encoding="utf-8").write(s[:i] + css + s[i:])
print("OK")
