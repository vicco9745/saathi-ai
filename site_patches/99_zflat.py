import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<style id="saFlat">.*?</style>\n?', '', s, flags=re.S)
open(p, "w", encoding="utf-8").write(s)
print("OK")
