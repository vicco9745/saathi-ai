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
.ic-box.on{background:#5b5bd6!important;border-color:#5b5bd6}#icChips{display:flex;flex-wrap:wrap;gap:8px;width:100%;margin-bottom:8px}.ic-chip{display:inline-flex;align-items:center;gap:8px;background:#eeeefc;border-radius:22px;padding:6px 8px 6px 12px;font-size:14px;max-width:100%}.ic-chip img{width:22px;height:22px;object-fit:contain}.ic-chip>span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:190px}.ic-x{width:24px;height:24px;border:0;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;padding:0}
.ic-off{position:absolute;bottom:10px;left:18px;background:#fff;border-radius:12px;padding:0 10px;font-size:12px}
.ic-name{font-size:17px;line-height:1.4;overflow-wrap:anywhere}
.ic-view{position:fixed;inset:0;background:rgba(0,0,0,.92);z-index:9999;display:flex;align-items:center;justify-content:center}.ic-view img{width:100%;height:100%;object-fit:contain}
.ic-price{color:#0b8457}.ic-price s,.ic-muted{color:#777;font-size:13px}
.ic-desc{margin:0 0 24px;font-size:15px;line-height:1.7;max-width:640px}
.ic-desc a{color:inherit;text-decoration:underline dotted;text-underline-offset:4px}
</style>
<script>
(function(){
  function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e}
  function link(cls,url){var a=el("a",cls);a.href=url||"#";a.target="_blank";a.rel="noopener";return a}
  function pick(box,d){
    var c=document.querySelector(".composer");if(!c)return;
    function off(){box.classList.remove("on");box.innerHTML="";if(box.chip){box.chip.remove();box.chip=null}}
    if(box.chip){off();return}
    var w=document.getElementById("icChips");if(!w){w=el("div");w.id="icChips";c.insertBefore(w,c.firstChild)}
    var chip=el("span","ic-chip");if(d.image){var m=el("img");m.src=d.image;chip.appendChild(m)}
    chip.appendChild(el("span","",d.name));
    var x=el("button","ic-x");x.type="button";x.innerHTML='<svg width="12" height="12" viewBox="0 0 12 12" stroke="#111" stroke-width="1.6"><path d="M2 2l8 8M10 2l-8 8"/></svg>';
    x.onclick=function(e){e.stopPropagation();off()};
    chip.appendChild(x);w.appendChild(chip);box.chip=chip;box.classList.add("on");
    box.innerHTML='<svg width="100%" height="100%" viewBox="0 0 22 22" fill="none" stroke="#fff" stroke-width="2.4"><path d="M5 11l4 4 8-8"/></svg>';
  }
  window.saItemCard=function(d){
    var wrap=el("div"),row=el("div","ic-row"),img=el("div","ic-img"),info=el("div");
    if(d.image){var m=el("img");m.src=d.image;m.alt=d.name;img.appendChild(m)}
    else img.insertAdjacentHTML("beforeend",'<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#999" stroke-width="1.5"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.5"/><path d="M4 18l6-5 4 3 3-3 4 4"/></svg>');
    var box=el("span","ic-box");box.onclick=function(e){e.stopPropagation();pick(box,d)};
    img.appendChild(box);if(d.image)img.onclick=function(){var v=el("div","ic-view"),b=el("img");b.src=d.image;v.appendChild(b);v.onclick=function(){v.remove()};document.body.appendChild(v)};
    if(d.off)img.appendChild(el("span","ic-off",d.off));
    info.appendChild(el("div","ic-name",d.name));
    if(d.price){var pr=el("div","ic-price",d.price+" ");if(d.old)pr.appendChild(el("s","",d.old));info.appendChild(pr)}
    if(d.store)info.appendChild(el("div","ic-muted",d.store));
    if(d.rating)info.appendChild(el("div","ic-muted",d.rating+" ☆"+(d.reviews?" ("+d.reviews+")":"")));
    row.append(img,info);wrap.appendChild(row);
    if(d.desc){var p=el("p","ic-desc"),a=el("span");a.textContent=d.name;p.append(a," "+d.desc);wrap.appendChild(p)}
    return wrap;
  };
  function test(){
    var old=document.getElementById("icTest");
    if(location.hash==="#cardtest")localStorage.setItem("ic_test","1");if(location.hash==="#cardoff")localStorage.removeItem("ic_test");if(localStorage.getItem("ic_test")!=="1"||document.querySelector(".msg-row")){if(old)old.remove();var w=document.getElementById("icChips");if(w)w.remove();return}if(old)return;
    var t=el("div");t.id="icTest";
    t.appendChild(saItemCard({name:"Apple MacBook Neo",image:"data:image/svg+xml,"+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><rect x="30" y="50" width="140" height="90" fill="teal"/><rect x="10" y="142" width="180" height="10" fill="gray"/></svg>'),price:"₹73,508",old:"₹79,900",off:"8% off",store:"Imagine Online & more",rating:"4.8",reviews:"11k+",url:"https://www.apple.com/in/mac/",desc:"हल्के कामों के लिए बढ़िया laptop है। (नमूना)"}));
    t.appendChild(saItemCard({name:"जूते का नमूना, लंबा नाम भी box में fit हो जाता है",price:"₹1,999",url:"https://www.google.com/search?q=shoes",desc:"इसमें दुकान और rating नहीं दी, इसलिए वे lines नहीं दिखेंगी।"}));
    document.body.appendChild(t);
  }
  setInterval(function(){var t=document.getElementById("icTest"),c=document.querySelector(".composer");if(t&&c)t.style.bottom=(innerHeight-c.getBoundingClientRect().top)+"px"},300);window.addEventListener("hashchange",test);setInterval(test,700);test();
})();
</script>
<!--itemcard-end-->'''

s = re.sub(r"<!--itemcard-start-->.*?<!--itemcard-end-->\n?", "", s, flags=re.S)
i = s.rfind("</body>")
if i < 0:
    raise SystemExit("</body> not found")
p.write_text(s[:i] + block + "\n" + s[i:], encoding="utf-8")
print("item card added")
