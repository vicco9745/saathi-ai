import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<script id="saCardHtml">.*?</script>\n?', '', s, flags=re.S)
js = r"""<script id="saCardHtml">
(function(){
  var A = "<!--" + "card-->", B = "<!--" + "/card-->";
  function has(el){
    var t = el.textContent.trim();
    return t.startsWith(A) && t.indexOf(B) > 0;
  }
  function draw(){
    document.querySelectorAll("div,p,pre,code,span").forEach(function(el){
      if (!has(el) || Array.from(el.children).some(has)) return;
      var box = el.closest(".code-block,.codeblock,pre") || el;
      if (box.dataset.sc) return;
      box.dataset.sc = "1";
      var t = el.textContent.trim();
      t = t.slice(0, t.indexOf(B) + B.length);
      var f = document.createElement("iframe");
      f.setAttribute("sandbox", "allow-same-origin");
      f.style.cssText = "width:100%;border:0;display:block;height:120px";
      f.onload = function(){ f.style.height = f.contentDocument.body.scrollHeight + "px"; };
      f.srcdoc = "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data: https:\">"
        + "<style>*{box-sizing:border-box}body{margin:0;display:flow-root;font-family:sans-serif;overflow-wrap:anywhere}img,table,svg{max-width:100%}</style>" + t;
      box.style.display = "none";
      box.after(f);
      var n = f.nextElementSibling;
      if (n && n.textContent.trim() === "Code") n.style.display = "none";
    });
  }
  var timer;
  new MutationObserver(function(){ clearTimeout(timer); timer = setTimeout(draw, 250); })
    .observe(document.body, {childList:true, subtree:true, characterData:true});
  draw();
})();
</script>
"""
i = s.rfind("</body>")
s = s[:i] + js + s[i:]
open(p, "w", encoding="utf-8").write(s)
print("OK")
