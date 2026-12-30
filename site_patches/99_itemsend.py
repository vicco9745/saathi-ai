import re
from pathlib import Path
p = Path(__file__).resolve().parent.parent / "index.html"
s = p.read_text(encoding="utf-8")
block = r'''<!--itemsend-start-->
<script>
(function(){
  var arrow="";
  function ownArrow(){
    pendingAttachments.push({});
    try{updateActionButton();return actionIcon.innerHTML}
    finally{pendingAttachments.pop()}
  }
  setInterval(function(){
    if(busy())return;
    if(chips().length){
      if(!arrow||actionIcon.innerHTML!==arrow)arrow=ownArrow();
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
