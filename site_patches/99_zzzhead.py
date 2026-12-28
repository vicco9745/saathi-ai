p = "index.html"
s = open(p, encoding="utf-8").read()
js = r"""<script id="saHead">
if(navigator.userAgent.indexOf("SaathiEdge")>-1) setInterval(function(){
  document.querySelectorAll("button").forEach(function(b){
    var r = b.getBoundingClientRect();
    if (r.width < 36 || r.top < 0 || r.top >= 24 || r.left < innerWidth * 0.6) return;
    for (var e = b.parentElement; e && e !== document.body; e = e.parentElement)
      if (/auto|scroll/.test(getComputedStyle(e).overflowY)) return;
    b.style.translate = "0 24px";
  });
}, 300);
</script>
"""
if 'id="saHead"' not in s:
    i = s.rfind("</body>")
    open(p, "w", encoding="utf-8").write(s[:i] + js + s[i:])
print("OK")
