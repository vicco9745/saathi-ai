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
    var head = Array.from(d.querySelectorAll("h1,h2,h3,b")).map(function(e){ return e.textContent.trim(); }).filter(Boolean)[0] || "स्थिति";
    var ep = rows.filter(function(c){ return /^epoch$/i.test(c[0]); })[0];
    var checks = rows.filter(function(c){ return /^(pass|fail)$/i.test(c[1]); });
    var stats = rows.filter(function(c){ return c !== ep && checks.indexOf(c) < 0; });
    var bad = checks.filter(function(c){ return /fail/i.test(c[1]); }).length;
    var pc = Math.min(100, m[1] / m[2] * 100).toFixed(1), left = Math.max(0, m[2] - m[1]);
    var html = "<div style='margin:4px;border-radius:24px;overflow:hidden;background:#fff;color:#13212b;box-shadow:0 4px 18px rgba(15,118,110,.2)'>"
      + "<div style='padding:20px;color:#fff;background:linear-gradient(135deg,#083f4a,#0f766e 55%,#2dbf9a)'>"
      + "<div style='display:flex;justify-content:space-between;gap:10px;align-items:flex-start'><div>"
      + "<div style='font-size:13px;opacity:.8'>" + esc(ep ? head : "Saathi") + "</div>"
      + "<div style='font-size:22px;font-weight:700'>" + esc(ep ? "Epoch " + ep[1] : head) + "</div></div>";
    if (checks.length) html += "<div style='padding:6px 12px;border-radius:20px;font-size:13px;font-weight:700;background:#fff;color:" + (bad ? "#b42318'>" + bad + " FAIL" : "#0f766e'>सब PASS") + "</div>";
    html += "</div><div style='display:flex;justify-content:space-between;align-items:flex-end;margin:18px 0 10px'>"
      + "<div style='font-size:40px;font-weight:800;line-height:1'>" + m[1] + "<span style='font-size:19px;opacity:.7'> / " + m[2] + "</span></div>"
      + "<div style='font-size:24px;font-weight:700'>" + pc + "%</div></div>"
      + "<div style='height:12px;border-radius:9px;background:rgba(255,255,255,.22)'><div style='height:12px;border-radius:9px;background:#fff;width:" + pc + "%'></div></div>"
      + "<div style='font-size:13px;margin-top:8px;opacity:.85'>" + (left ? left + " बाकी" : "पूरा हो गया") + "</div></div>";
    if (checks.length) html += "<div style='padding:14px 18px 6px'><div style='font-size:13px;color:#6b7b85'>जाँच: " + checks.length + " में से " + (checks.length - bad) + " पास</div>" + checks.map(function(c, i){
      var no = /fail/i.test(c[1]);
      return "<div style='display:flex;align-items:center;gap:12px;padding:11px 0;" + (i ? "border-top:1px solid #eef2f3" : "") + "'>"
        + "<svg width='22' height='22' viewBox='0 0 22 22' style='flex:none'><circle cx='11' cy='11' r='11' fill='" + (no ? "#fde4e4" : "#dcf5ea") + "'/><path d='" + (no ? "M7 7l8 8M15 7l-8 8" : "M6 11.5l3.2 3.2L16 8") + "' fill='none' stroke='" + (no ? "#b42318" : "#0f766e") + "' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'/></svg>"
        + "<span>" + esc(c[0]) + "</span></div>";
    }).join("") + "</div>";
    if (stats.length) html += "<div style='display:flex;flex-wrap:wrap;gap:10px;padding:10px 18px 18px'>" + stats.map(function(c){
      return "<div style='flex:1 1 42%;background:#f1f8f7;border-radius:14px;padding:12px'><div style='font-size:12px;color:#6b7b85'>" + esc(c[0]) + "</div><div style='font-size:19px;font-weight:700;color:#0b4f5c'>" + esc(c[1]) + "</div></div>";
    }).join("") + "</div>";
    return html + "</div>";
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
