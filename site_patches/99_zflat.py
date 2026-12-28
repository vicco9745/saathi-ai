import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<style id="(saBottomTint|saFlat)">.*?</style>\n?', '', s, flags=re.S)
css = '<style id="saFlat">:has(> .composer),:has(> .composer)::before,:has(> .composer)::after{background:transparent!important;border:0!important;box-shadow:none!important}.composer,.composer:focus-within{box-shadow:none!important}</style>\n'
i = s.rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + css + s[i:])
print("OK")
