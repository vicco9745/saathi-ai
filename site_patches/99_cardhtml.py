import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<script id="saCardHtml">.*?</script>\n?', '', s, flags=re.S)
js = r"""<script id="saCardHtml">
(function(){
  var A = "<!--" + "card-->", B = "<!--" + "/card-->";
  var skip = /^(SCRIPT|STYLE|IFRAME|TEXTAREA)$/;
  function has(e){ return !skip.test(e.tagName) && e.textContent.indexOf(A) > -1; }
  setInterval(function(){
    document.querySelectorAll("body *").forEach(function(el){
      if (!has(el) || Array.from(el.children).some(has)) return;
      while (el && el !== document.body && el.textContent.indexOf("</") < 0) el = el.parentElement;
      if (!el || el === document.body) return;
      var box = el.closest("pre,.code-block,.codeblock") || el;
      while (box.parentElement && box.parentElement.textContent.trim().replace(/^(html|code)/i, "").trim() === box.textContent.trim()) box = box.parentElement;
      if (box.dataset.sc) return;
      var t = el.textContent.slice(el.textContent.indexOf(A));
      if (t.indexOf(B) > -1) t = t.slice(0, t.indexOf(B));
      if (!/<(div|table|html)/i.test(t)) return;
      if (box._t !== t) { box._t = t; return; }
      box.dataset.sc = "1";
      var f = document.createElement("iframe");
      f.setAttribute("sandbox", "allow-same-origin");
      f.style.cssText = "width:100%;border:0;display:block;height:120px";
      f.onload = function(){ f.style.height = f.contentDocument.body.scrollHeight + "px"; };
      f.srcdoc = "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data: https:\">"
        + "<style>*{box-sizing:border-box}body{margin:0;display:flow-root;font-family:sans-serif;overflow-wrap:anywhere}img,table,svg{max-width:100%}</style>" + t;
      box.style.display = "none";
      box.after(f);
    });
  }, 900);
})();
</script>
"""
i = s.rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + js + s[i:])
print("OK")
