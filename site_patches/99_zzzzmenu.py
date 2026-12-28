import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<style id="saMenuShine">.*?</style>\n?', '', s, flags=re.S)
s = re.sub(r'<script id="saMenuIcon">.*?</script>\n?', '', s, flags=re.S)
js = """<script id="saMenuIcon">
(function(){
  var svg = '<svg data-sa="m" viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 9h16M4 15h11"/></svg>';
  function put(){
    ["hamburgerBtn","callMenuBtn","allChatsBack"].forEach(function(id){
      var b = document.getElementById(id);
      if (b && !b.querySelector('[data-sa="m"]')) b.innerHTML = svg;
    });
  }
  new MutationObserver(put).observe(document.body, {childList:true, subtree:true});
  put();
})();
</script>
"""
i = s.rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + js + s[i:])
print("OK")
