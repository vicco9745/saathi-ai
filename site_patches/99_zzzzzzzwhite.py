p = "index.html"
s = open(p, encoding="utf-8").read()
add = """<style id="saWhiteCss">#hamburgerBtn,#allChatsBack,.sa-white{width:48px!important;height:48px!important;border-radius:50%!important;background:#fff!important;border:0!important;box-shadow:0 6px 20px rgba(60,80,160,.28)!important;color:#1a1a2e!important}</style>
<script id="saWhite">
setInterval(function(){
  document.querySelectorAll("button").forEach(function(b){
    var r = b.getBoundingClientRect(), c = getComputedStyle(b);
    if (r.width >= 36 && r.width <= 70 && Math.abs(r.width - r.height) < 4 && r.top >= 0 && r.top < 70 && r.left > innerWidth * 0.6 && parseFloat(c.borderTopLeftRadius) > 0 && c.backgroundColor !== "rgba(0, 0, 0, 0)") b.classList.add("sa-white");
  });
}, 400);
</script>
"""
if 'id="saWhite"' not in s:
    i = s.rfind("</body>")
    open(p, "w", encoding="utf-8").write(s[:i] + add + s[i:])
print("OK")
