p = "index.html"
s = open(p, encoding="utf-8").read()
js = r"""<script id="saCardHtml">
(function(){
  function draw(){
    document.querySelectorAll("pre").forEach(function(pre){
      if (pre.dataset.sc) return;
      var t = (pre.querySelector("code") || pre).textContent.trim();
      if (!t.startsWith("<!--card-->") || !t.endsWith("<!--/card-->")) return;
      pre.dataset.sc = "1";
      var f = document.createElement("iframe");
      f.setAttribute("sandbox", "allow-same-origin");
      f.style.cssText = "width:100%;border:0;display:block;height:120px";
      f.onload = function(){ f.style.height = f.contentDocument.body.scrollHeight + "px"; };
      f.srcdoc = "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data: https:\">"
        + "<style>*{box-sizing:border-box}body{margin:0;display:flow-root;font-family:sans-serif;overflow-wrap:anywhere}img,table,svg{max-width:100%}</style>" + t;
      var box = pre.closest(".code-block,.codeblock") || pre;
      box.style.display = "none";
      box.after(f);
    });
  }
  var timer;
  new MutationObserver(function(){ clearTimeout(timer); timer = setTimeout(draw, 250); })
    .observe(document.body, {childList:true, subtree:true, characterData:true});
  draw();
})();
</script>
"""
if 'id="saCardHtml"' not in s:
    i = s.rfind("</body>")
    s = s[:i] + js + s[i:]
    open(p, "w", encoding="utf-8").write(s)
print("OK")
