import re
p = "index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'<script id="saCardHtml">.*?</script>\n?', '', s, flags=re.S)
js = r"""<script id="saCardHtml">
(function(){
  var A = "<!--" + "card-->", B = "<!--" + "/card-->";
  var skip = /^(SCRIPT|STYLE|IFRAME|TEXTAREA)$/;
  function has(e){ return !skip.test(e.tagName) && e.textContent.indexOf(A) > -1; }
  function esc(x){ return x.replace(/&/g,"&amp;").replace(/</g,"&lt;"); }
  function saathi(t){
    var d = new DOMParser().parseFromString(t, "text/html");
    var m = d.body.textContent.match(/(\d+)\s*\/\s*(\d+)/);
    var rows = Array.from(d.querySelectorAll("tr")).map(function(r){
      return Array.from(r.querySelectorAll("td")).map(function(c){ return c.textContent.trim(); });
    }).filter(function(c){ return c.length === 2; });
    if (!m || !rows.length || !+m[2]) return t;
    var h = d.querySelector("h1,h2,h3,b"), pc = Math.min(100, m[1] / m[2] * 100).toFixed(1);
    return "<div style='margin:4px;border-radius:22px;overflow:hidden;background:#fff;color:#13212b;box-shadow:0 2px 14px rgba(15,118,110,.18)'>"
      + "<div style='padding:18px;color:#fff;background:linear-gradient(135deg,#0b4f5c,#0f766e 55%,#2dbf9a)'>"
      + "<div style='font-size:17px;font-weight:600'>" + esc(h ? h.textContent.trim() : "Status") + "</div>"
      + "<div style='display:flex;justify-content:space-between;align-items:flex-end;margin:12px 0'>"
      + "<div style='font-size:34px;font-weight:700'>" + m[1] + " <span style='font-size:19px;opacity:.75'>/ " + m[2] + "</span></div>"
      + "<div style='background:rgba(255,255,255,.2);padding:6px 12px;border-radius:20px;font-weight:700'>" + pc + "%</div></div>"
      + "<div style='height:10px;border-radius:9px;background:rgba(255,255,255,.25)'><div style='height:10px;border-radius:9px;background:#fff;width:" + pc + "%'></div></div></div>"
      + "<div style='padding:6px 18px'>" + rows.map(function(c, i){
          var ok = /^pass$/i.test(c[1]), no = /^fail$/i.test(c[1]);
          var v = ok || no ? "<span style='padding:4px 12px;border-radius:20px;font-size:13px;background:" + (ok ? "#dcf5ea;color:#0f766e" : "#fde4e4;color:#b42318") + "'>" + esc(c[1]) + "</span>" : esc(c[1]);
          return "<div style='display:flex;justify-content:space-between;gap:12px;align-items:center;padding:13px 0;" + (i ? "border-top:1px solid #eef2f3" : "") + "'><span style='color:#5b6b75'>" + esc(c[0]) + "</span><b>" + v + "</b></div>";
        }).join("") + "</div></div>";
  }
  setInterval(function(){
    document.querySelectorAll("body *").forEach(function(el){
      if (!has(el) || Array.from(el.children).some(has)) return;
      while (el && el !== document.body && el.textContent.indexOf("</") < 0) el = el.parentElement;
      if (!el || el === document.body) return;
      var box = el.closest("pre,.code-block,.codeblock") || el, q;
      while ((q = box.parentElement) && q.querySelectorAll("svg").length < 3 && q.textContent.trim().replace(/^(html|code)/i, "").trim() === box.textContent.trim()) box = q;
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
        + "<style>*{box-sizing:border-box}body{margin:0;display:flow-root;font-family:sans-serif;overflow-wrap:anywhere}img,table,svg{max-width:100%}</style>" + saathi(t);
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
