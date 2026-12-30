import re
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "index.html"
s = p.read_text(encoding="utf-8")

block = r'''<!--itemcard-start-->
<style>
#icTest{position:fixed;left:0;right:0;top:64px;bottom:90px;overflow:auto;background:#fff;color:#111;z-index:5;padding:16px 20px}
.ic-row{display:flex;gap:16px;align-items:center;margin:8px 0 12px;color:inherit;text-decoration:none;max-width:640px}
.ic-img{position:relative;flex:0 0 140px;height:140px;border-radius:20px;background:#f2f2f2;display:flex;align-items:center;justify-content:center;overflow:hidden}
.ic-img>img{width:100%;height:100%;object-fit:contain}
.ic-box{position:absolute;top:14px;right:14px;width:22px;height:22px;border:1.5px solid #777;border-radius:6px;background:#fff}
.ic-off{position:absolute;bottom:10px;left:18px;background:#fff;border-radius:12px;padding:0 10px;font-size:12px}
.ic-name{font-size:17px;line-height:1.4;overflow-wrap:anywhere}
.ic-price{color:#0b8457}.ic-price s,.ic-muted{color:#777;font-size:13px}
.ic-desc{margin:0 0 24px;font-size:15px;line-height:1.7;max-width:640px}
.ic-desc a{color:inherit;text-decoration:underline dotted;text-underline-offset:4px}
</style>
<script>
(function(){
  function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e}
  function link(cls,url){var a=el("a",cls);a.href=url||"#";a.target="_blank";a.rel="noopener";return a}
  window.saItemCard=function(d){
    var wrap=el("div"),row=link("ic-row",d.url),img=el("div","ic-img"),info=el("div");
    if(d.image){var m=el("img");m.src=d.image;m.alt=d.name;img.appendChild(m)}
    else img.insertAdjacentHTML("beforeend",'<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#999" stroke-width="1.5"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.5"/><path d="M4 18l6-5 4 3 3-3 4 4"/></svg>');
    var box=el("span","ic-box");box.onclick=function(e){e.preventDefault();box.style.background=box.style.background==="rgb(17, 17, 17)"?"#fff":"#111"};
    img.appendChild(box);
    if(d.off)img.appendChild(el("span","ic-off",d.off));
    info.appendChild(el("div","ic-name",d.name));
    if(d.price){var pr=el("div","ic-price",d.price+" ");if(d.old)pr.appendChild(el("s","",d.old));info.appendChild(pr)}
    if(d.store)info.appendChild(el("div","ic-muted",d.store));
    if(d.rating)info.appendChild(el("div","ic-muted",d.rating+" ☆"+(d.reviews?" ("+d.reviews+")":"")));
    row.append(img,info);wrap.appendChild(row);
    if(d.desc){var p=el("p","ic-desc"),a=link("",d.url);a.textContent=d.name;p.append(a," "+d.desc);wrap.appendChild(p)}
    return wrap;
  };
  function test(){
    var old=document.getElementById("icTest");
    if(location.hash==="#cardtest")localStorage.setItem("ic_test","1");if(location.hash==="#cardoff")localStorage.removeItem("ic_test");if(localStorage.getItem("ic_test")!=="1"||document.querySelector(".msg-row")){if(old)old.remove();return}if(old)return;
    var t=el("div");t.id="icTest";
    t.appendChild(saItemCard({name:"Apple MacBook Neo",price:"₹73,508",old:"₹79,900",off:"8% off",store:"Imagine Online & more",rating:"4.8",reviews:"11k+",url:"https://www.apple.com/in/mac/",desc:"हल्के कामों के लिए बढ़िया laptop है। (नमूना)"}));
    t.appendChild(saItemCard({name:"जूते का नमूना, लंबा नाम भी box में fit हो जाता है",price:"₹1,999",url:"https://www.google.com/search?q=shoes",desc:"इसमें दुकान और rating नहीं दी, इसलिए वे lines नहीं दिखेंगी।"}));
    document.body.appendChild(t);
  }
  window.addEventListener("hashchange",test);setInterval(test,700);test();
})();
</script>
<!--itemcard-end-->'''

s = re.sub(r"<!--itemcard-start-->.*?<!--itemcard-end-->\n?", "", s, flags=re.S)
i = s.rfind("</body>")
if i < 0:
    raise SystemExit("</body> not found")
p.write_text(s[:i] + block + "\n" + s[i:], encoding="utf-8")
print("item card added")
