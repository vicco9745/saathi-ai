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
  function hash(t){ for (var h = 0, i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) >>> 0; return h; }
  function design(t){
    var d = new DOMParser().parseFromString(t, "text/html");
    var m = d.body.textContent.match(/(\d+)\s*\/\s*(\d+)/);
    var rows = Array.from(d.querySelectorAll("tr")).map(function(r){
      return Array.from(r.querySelectorAll("td")).map(function(c){ return c.textContent.trim(); });
    }).filter(function(c){ return c.length === 2 && !/^progress$/i.test(c[0]); });
    if (!m || !rows.length || !+m[2]) return t;
    var h = hash(t), v = h % 3;
    var c = [["#083f4a","#0f766e"],["#1e1b4b","#4f46e5"],["#3b0a45","#a21caf"]][(h >> 3) % 3];
    var hd = d.querySelector("h1,h2,h3,b"), title = esc(hd ? hd.textContent.trim() : "स्थिति");
    var pc = Math.min(100, m[1] / m[2] * 100).toFixed(1);
    var big = "<b style='font-size:36px'>" + m[1] + "</b> / " + m[2];
    var top;
    if (v === 0) top = "<div class='r' style='padding:20px;color:#fff;background:linear-gradient(135deg," + c[0] + "," + c[1] + ")'><div>" + title + "</div><div style='margin:10px 0'>" + big + " · " + pc + "%</div><div style='height:12px;border-radius:9px;background:rgba(255,255,255,.25)'><div class='g' style='height:12px;border-radius:9px;background:#fff;width:" + pc + "%'></div></div></div>";
    else if (v === 1) top = "<div class='r' style='padding:20px;text-align:center'><b style='font-size:19px'>" + title + "</b><br><svg width='170' height='170' viewBox='0 0 120 120'><circle cx='60' cy='60' r='50' fill='none' stroke='#eef0f4' stroke-width='11'/><circle class='o' cx='60' cy='60' r='50' fill='none' stroke='" + c[1] + "' stroke-width='11' stroke-linecap='round' pathLength='100' stroke-dasharray='" + pc + " 100' transform='rotate(-90 60 60)'/><text x='60' y='67' text-anchor='middle' font-size='21' font-weight='700' fill='" + c[0] + "'>" + pc + "%</text></svg><div>" + big + "</div></div>";
    else top = "<div class='r' style='padding:20px 20px 8px;border-top:6px solid " + c[1] + "'><b style='font-size:19px'>" + title + "</b><div style='color:" + c[1] + ";margin:8px 0'>" + big + "</div><div style='display:flex;gap:3px'>" + Array.from({length:20}, function(_, i){ return "<i class='r' style='flex:1;height:22px;border-radius:4px;animation-delay:" + i * .05 + "s;background:" + (i < Math.round(pc / 5) ? c[1] : "#eceef2") + "'></i>"; }).join("") + "</div><div style='margin-top:6px;color:#666'>" + pc + "% पूरा</div></div>";
    var list = rows.map(function(r, i){
      var ok = /^pass$/i.test(r[1]), no = /^fail$/i.test(r[1]), at = "class='r' style='animation-delay:" + (.6 + i * .2) + "s;";
      var val = "<b style='color:" + (ok ? "#0f7a4d" : no ? "#b42318" : c[0]) + "'>" + (ok ? "✓ " : no ? "✗ " : "") + esc(r[1]) + "</b>";
      if (v === 1) return "<div " + at + "flex:1 1 42%;padding:12px;border-radius:14px;background:#f4f5f9'><small>" + esc(r[0]) + "</small><br>" + val + "</div>";
      return "<div " + at + "width:100%;display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid #eef0f3'><span>" + (v === 2 ? "• " : "") + esc(r[0]) + "</span>" + val + "</div>";
    }).join("");
    return "<div style='margin:4px;border-radius:22px;overflow:hidden;background:#fff;color:#16202a;box-shadow:0 3px 16px rgba(30,40,90,.18)'>" + top + "<div style='display:flex;flex-wrap:wrap;gap:" + (v === 1 ? "10px" : "0") + ";padding:8px 18px 16px'>" + list + "</div></div>";
  }
  function type(els, done){
    var list = [];
    els.forEach(function(e){
      var w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) { list.push([n, n.data]); n.data = ""; }
      e.style.display = "";
    });
    var i = 0, k = 0;
    var t = setInterval(function(){
      if (i >= list.length) { clearInterval(t); done(); return; }
      k += 2; list[i][0].data = list[i][1].slice(0, k);
      if (k >= list[i][1].length) { i++; k = 0; }
    }, 28);
  }
  function around(box, way){
    var out = [], e = box[way];
    while (e) { if (!e.querySelector("button,svg,iframe") && e.textContent.trim() && !/^(html|code)$/i.test(e.textContent.trim())) out.push(e); e = e[way]; }
    return way === "previousElementSibling" ? out.reverse() : out;
  }
  function words(t){
    var d = new DOMParser().parseFromString(t, "text/html"), all = d.body.textContent;
    var m = all.match(/(\d+)\s*\/\s*(\d+)/);
    if (!m || !+m[2] || !/[\u0900-\u097F]/.test(all)) return null;
    var rows = Array.from(d.querySelectorAll("tr")).map(function(r){ return Array.from(r.querySelectorAll("td")).map(function(c){ return c.textContent.trim(); }); }).filter(function(c){ return c.length === 2; });
    function find(x){ return rows.filter(function(c){ return x.test(c[0]); })[0]; }
    var ep = find(/^epoch$/i), loss = find(/loss/i), left = m[2] - m[1], pc = m[1] / m[2] * 100;
    var name = ep ? "Epoch " + ep[1] : "यह काम";
    var first = left <= 0 ? "बहुत बढ़िया! " + name + " पूरा हो गया है।" : pc >= 90 ? "बहुत बढ़िया! " + name + " अब लगभग पूरा होने वाला है।" : pc >= 50 ? "अच्छी प्रगति है! " + name + " आधे से ज़्यादा हो चुका है।" : name + " अभी चल रहा है। यह रही स्थिति।";
    var bad = rows.filter(function(c){ return /^fail$/i.test(c[1]); }).map(function(c){ return c[0]; });
    var pass = rows.filter(function(c){ return /^pass$/i.test(c[1]); }).length;
    var last = left > 0 ? "अब सिर्फ़ " + left + " बाकी हैं। " : "";
    if (bad.length) last += bad.join(", ") + " FAIL है, पहले इसे देखना होगा। ";
    else if (pass) last += "जो जाँच आपने भेजीं, वे सब PASS हैं। ";
    if (loss) last += "हाल का Loss " + loss[1] + " है। ";
    return [first, last + "अगला आउटपुट आए तो भेजिए, मैं नई स्थिति दिखा दूँगी।"];
  }
  function para(node, where, text){
    var e = document.createElement("div");
    e.style.cssText = "padding:10px 4px;line-height:1.7";
    e.textContent = text;
    node[where](e);
    return e;
  }
  function show(box, t){
    var key = "sa_card_" + hash(t), seen = sessionStorage.getItem(key);
    sessionStorage.setItem(key, "1");
    var row = box.closest(".msg-row");
    var own = !row || row.textContent.trim().length - box.textContent.trim().length < 40;
    var w = own && words(t);
    function line(x){ return "<p>" + esc(x) + "</p>"; }
    var f = document.createElement("iframe");
    f.setAttribute("sandbox", "allow-same-origin");
    f.style.cssText = "width:100%;border:0;display:block;height:0";
    f.onload = function(){
      var d = f.contentDocument;
      function fit(){ f.style.height = d.body.scrollHeight + "px"; }
      var ps = d.querySelectorAll("body>p"), card = d.querySelector("body>div");
      if (seen || ps.length < 2 || !card) { fit(); return; }
      var a = ps[0].textContent, b = ps[1].textContent;
      ps[0].textContent = ps[1].textContent = "";
      card.style.display = "none";
      function type(el, x, done){
        var i = 0, tm = setInterval(function(){
          i += 2; el.textContent = x.slice(0, i); fit();
          if (i >= x.length) { clearInterval(tm); done(); }
        }, 28);
      }
      type(ps[0], a, function(){
        card.style.display = ""; fit();
        setTimeout(function(){ type(ps[1], b, fit); }, 1800);
      });
    };
    var css = "*{box-sizing:border-box}body{margin:0;display:flow-root;font-family:sans-serif;overflow-wrap:anywhere}img,table,svg{max-width:100%}p{margin:0;padding:10px 4px;line-height:1.7;font-size:16px;color:#16202a}"
      + "@keyframes u{from{opacity:0;transform:translateY(10px)}}@keyframes g{from{width:0}}@keyframes o{from{stroke-dasharray:0 100}}"
      + ".r,body>div>*{animation:u .5s both}body>div>*:nth-child(2){animation-delay:.4s}body>div>*:nth-child(3){animation-delay:.8s}body>div>*:nth-child(n+4){animation-delay:1.2s}.g{animation:g 1.2s both}.o{animation:o 1.2s both}"
      + (seen ? "*{animation:none!important}" : "");
    f.srcdoc = "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data: https:\"><style>" + css + "</style>"
      + (w ? line(w[0]) : "") + design(t) + (w ? line(w[1]) : "");
    box.after(f);
  }
  function scan(){
    if (document.body.textContent.indexOf(A) < 0) return;
    document.querySelectorAll("body *").forEach(function(el){
      if (!has(el) || Array.from(el.children).some(has)) return;
      while (el && el !== document.body && el.textContent.indexOf("</") < 0 && !el.closest("pre")) el = el.parentElement;
      if (!el || el === document.body) return;
      var box = el.closest("pre,.code-block,.codeblock") || el, q;
      while ((q = box.parentElement) && q.querySelectorAll("svg").length < 3 && q.textContent.trim().replace(/^(html|code)/i, "").trim() === box.textContent.trim()) box = q;
      if (box.dataset.sc) return;
      box.style.display = "none";
      var t = el.textContent.slice(el.textContent.indexOf(A));
      if (t.indexOf(B) > -1) t = t.slice(0, t.indexOf(B));
      if (box._t !== t) { box._t = t; box._at = Date.now(); return; }
      if (Date.now() - box._at < 500) return;
      box.dataset.sc = "1";
      show(box, t);
    });
  }
  new MutationObserver(scan).observe(document.body, {childList:true, subtree:true, characterData:true});
  setInterval(scan, 300);
})();
</script>
"""
i = s.rfind("</body>")
open(p, "w", encoding="utf-8").write(s[:i] + js + s[i:])
print("OK")
