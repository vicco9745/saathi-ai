import re
from pathlib import Path
p = Path(__file__).resolve().parent.parent / "index.html"
s = p.read_text(encoding="utf-8")
block = r'''<!--itemsend-start-->
<script>
(function(){
  var arrow="",shown=false;
  function chips(){return document.querySelectorAll("#icChips .ic-chip")}
  function busy(){return (typeof sendQueued!=="undefined"&&sendQueued)||(typeof isDictating!=="undefined"&&isDictating)||(typeof typingHere==="function"&&typingHere())}
  setInterval(function(){
    if(busy())return;
    if(chips().length){
      if(!arrow){var v=msgInput.value;msgInput.value="x";updateActionButton();arrow=actionIcon.innerHTML;msgInput.value=v;updateActionButton()}
      if(actionIcon.innerHTML!==arrow){actionIcon.innerHTML=arrow;actionBtn.classList.add("has-text")}
      shown=true;
    }else if(shown){shown=false;updateActionButton()}
  },200);
  document.addEventListener("click",function(e){
    if(!e.target.closest||!e.target.closest("#actionBtn")||busy())return;
    var list=Array.prototype.slice.call(chips());
    if(!list.length)return;
    var names=list.map(function(c){return c.querySelector("span").textContent}).join(", ");
    var t=msgInput.value.trim();
    msgInput.value=t?t+"\n"+names:names;
    list.forEach(function(c){c.querySelector(".ic-x").click()});
  },true);
})();
</script>
<!--itemsend-end-->'''
s = re.sub(r"<!--itemsend-start-->.*?<!--itemsend-end-->\n?", "", s, flags=re.S)
i = s.rfind("</body>")
if i < 0:
    raise SystemExit("</body> not found")
p.write_text(s[:i] + block + "\n" + s[i:], encoding="utf-8")
print("item send added")
