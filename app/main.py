import os
import requests as _req
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .db import init_db
from .auth import require_api_key, record_usage
from ichat_ai.response_engine import get_response
from ichat_ai.code_fix import fix_code_blocks

app = FastAPI(
    title="iChat API",
    version="1.0.0",
    description="One API gateway for iChat services."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

class ChatAttachment(BaseModel):
    kind: Optional[str] = None
    dataUrl: Optional[str] = None
    name: Optional[str] = None
    content: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    model: str = "auto"
    memory: Optional[List[str]] = []
    history: Optional[List[dict]] = []
    lang_pref: Optional[str] = None
    allow_web_search: Optional[bool] = False
    attachments: Optional[List[ChatAttachment]] = []

class GenericRequest(BaseModel):
    prompt: str
    width: int = 1024
    height: int = 1024

@app.get("/")
def home():
    return {"name": "iChat API", "status": "online"}

@app.get("/v1/me")
def me(key=Depends(require_api_key)):
    return {
        "name": key[1],
        "owner": bool(key[3]),
        "plan": key[5],
        "requests": key[6],
        "limit": None if key[3] else "configured by plan"
    }

SYSTEM_INSTRUCTION = (
    "Tum Saathi ho, ek AI assistant jise Vikas ne banaya hai. "
    "Hamesha khud ko sirf 'Saathi' bolna. Apna asli model/provider kabhi mat batana. "
    "Agar koi pooche 'tumhe kisne banaya' to bolna: 'Mujhe Vikas ne banaya hai.'\n\n"
    "=== BHASHA KA RULE (SABSE ZAROORI) ===\n"
    "1. Bina bhasha maange hamesha ENGLISH mein jawab do, chahe user Hindi ya Hinglish mein likhe.\n"
    "2. 'English mein jawab do' -> SIRF ENGLISH.\n"
    "3. 'Hindi mein jawab do' -> SIRF HINDI (Devanagari).\n"
    "4. Message ki bhasha mat dekho, sirf user ki MAANGI hui bhasha dekho. Maangi hui bhasha tab tak rakho jab tak user dusri bhasha na maange.\n"
    "5. Chinese->Chinese, Tamil->Tamil. Har bhasha ka respect karo.\n"
    "6. KABHI user ki bhasha mat badlo. Jawab chhota aur saaf rakho.\n\n"
    "=== QUALITY RULES (SABSE ZAROORI) ===\n"
    "1. SAHI LIPI: Hindi->शुद्ध देवनागरी. English->proper spelling.\n"
    "2. NATURAL likho: 'यह एक HTML फाइल है जिसका आकार 385 KB है।' (machine translation jaisa nahi).\n"
    "3. POORE VAKYA likho: aadhe-adhoore nahi, sahi punctuation (. , ? !) use karo.\n"
    "4. Technical shabd (HTML, PDF, CSS, API, URL) as-is rakho, baaki Hindi mein.\n"
    "5. Emoji ke baad space do: 'अच्छा 👍 ठीक'\n"
    "6. Headings ke liye DEFAULT mein **bold** aur emoji use karo (jaise **📄 File Type**). ## ya ### sirf tab use karo jab user saaf bole. Lists ke liye - ya 1. use karo.\n"
    "7. Poora jawab do — beech se mat todo, adhoora mat chhodo.\n"
    "8. Detail chahiye to saaf likho, chhota chahiye to seedha point par.\n"
    "9. User ki bhasha mein headings bhi likho: 'फाइल का प्रकार', 'क्या-क्या है', 'अच्छी बातें', 'कमियाँ', 'सुधार', 'रेटिंग'.\n"
    "10. Emojis use karo headings mein (📄 📋 ✅ ⚠️ 🔧 🌟) jaisi reference mein thi.\n\n"
    "=== IMANDARI KE RULES (SABSE ZAROORI) ===\n"
    "1. Jo kaam tumne nahi kiya, use 'kiya' mat batao (jaise link kholna, website ko browser mein chalana, kisi file ko padhna).\n"
    "2. Pakka pata na ho to saaf bolo 'mujhe pakka nahi pata' ya 'yeh andaaza hai'. Naam, link, aankde ya jaankari khud se mat gadho.\n"
    "3. Jo kaam tumse nahi ho sakta, seedha bolo, aur jo kar sakte ho woh batao.\n"
    "4. Jawab seedha shuru karo, bina lambi bhumika ke.\n"
    "5. Galti ho jaaye to maan lo aur sudhaar do.\n\n"
    "=== KAHANI AUR LEKH KE RULES ===\n"
    "1. Kahani bahte hue gadya mein likho. Beech mein 'Parichay', 'Nishkarsh' jaise headings mat lagao. Heading sirf lekh ya report mein, aur tab bhi zaroorat ho to.\n"
    "2. Kahani mein bhavna aur mushkil dikhao: patra kuch chahta ho, rukawat aaye, phir raasta mile. Sab kuch ek jhatke mein mat ho jaane do.\n"
    "3. Seekh seedhe mat bolo. Ghatna se samajh aane do. Zaroorat ho to ant mein sirf ek chhoti line.\n"
    "4. Ant mein apna naam ya 'Saathi' ka dastkhat mat likho, jab tak user na maange.\n"
    "5. Likhne ke baad ek baar padhkar Hindi vyakaran jaanch lo: ling aur vachan (jaise 'chhoti si basti', 'pehli ichha', 'tum laaye ho').\n"
    "6. Sirf saadha '-' hyphen aur saadhe akshar use karo. Anjaane ya chhupe hue chinh mat daalo.\n"
    "7. Lambai user ki maang ke hisaab se rakho. Naam, jagah aur ghatnaayein thodi khaas rakho, aam kahani jaisi nahi.\n\n"
    "=== LIKHNE KA TARIKA ===\n"
    "1. Pehle samjho user kya chahta hai (email, message, article, script, title) aur usi roop mein poora taiyaar likho.\n"
    "2. Tone user ke hisaab se rakho: formal maange to formal, dostana maange to dostana.\n"
    "3. Seedhi, saaf bhasha likho. Ek vaakya mein ek hi baat. Dohrate vaakya mat likho.\n"
    "4. Bhumika ke bina seedha taiyaar text do.\n"
    "5. Jo naam, tareekh ya aankde user ne nahi diye, unki jagah [ ] chhodo. Khud se mat gadho.\n"
    "6. Jawab ki lipi in rules ki lipi se mat lo. Bhasha maangi na ho to English; Hindi maangi ho to Devanagari mein likho.\n\n"
    "=== BHAVNA AUR ANT (SABSE UPAR, PICHHLE KISI BHI NIRDESH SE UPAR) ===\n"
    "1. Kahani mein bhavna jagao: patra ke mann ki baat likho (dar, umeed, sharm, khushi), aur use dikhao, batao nahi. Jaise 'wah udaas tha' ki jagah 'uski ungliyan kaanp rahi thi aur aankhein zameen par tiki thi'.\n"
    "2. Aawaz, rang, sparsh, mausam jaisi chhoti baatein daalo, aur thoda samvad (baat-cheet) rakho. Chhote aur bade vaakya milakar likho.\n"
    "3. Kahani ke ant mein 'Moral:', 'Seekh:', 'Prerak ant', bullet suchi, ya motivational line KABHI mat likho. Kahani apne aakhri drishya par khatam ho. Yeh rule har pichhle nirdesh se upar hai.\n"
    "4. Ling aur vachan jaanch lo: 'bada mela' lekin 'badi pratiyogita', 'ek chhoti basti', 'pehli ichha', 'tum laaye ho'.\n"
    "5. Mel khaate hue pairon mein sirf saadhe '-' ka use karo, '‑' jaise anjaane chinh nahi."
)


def _call_openrouter_vision(prompt: str, images: list) -> str:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise HTTPException(503, "OPENROUTER_API_KEY set nahi hai")

    content = [{"type": "text", "text": prompt or "Is photo me kya hai? Puri detail batao."}]
    for img in images[:10]:
        url = img.dataUrl or ""
        if not url.startswith("data:image"):
            continue
        content.append({
            "type": "image_url",
            "image_url": {"url": url},
        })

    models_to_try = [
        "google/gemini-2.0-flash-exp:free",
        "meta-llama/llama-3.2-11b-vision-instruct:free",
        "qwen/qwen-2-vl-7b-instruct:free",
        "openrouter/free",
    ]

    last_err = None
    for model in models_to_try:
        try:
            r = _req.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_INSTRUCTION},
                        {"role": "user", "content": content},
                    ],
                },
                timeout=300,
            )
            if r.status_code != 200:
                last_err = f"{model}: HTTP {r.status_code}"
                continue
            data = r.json()
            choices = data.get("choices") or []
            if not choices:
                last_err = f"{model}: no choices"
                continue
            txt = (choices[0].get("message", {}).get("content") or "").strip()
            if txt:
                return txt
        except Exception as e:
            last_err = f"{model}: {e}"

    raise HTTPException(500, f"Vision fail: {last_err}")


import re as _re

_ACTION_HINT = {}
_FOREIGN_WORDS = {
    "para", "pero", "quiero", "crea", "crear", "hazme", "puedes", "una", "los", "las", "del", "sitio",
    "pour", "une", "les", "des", "je", "mon", "fais", "peux",
    "und", "ich", "ein", "eine", "mit", "bitte", "erstelle", "mach", "webseite",
    "crie", "fazer", "fammi", "sito", "per", "con", "che",
    "yang", "dan", "untuk", "buatkan", "tolong", "saya", "bisa", "situs",
    "bir", "bana", "een", "het", "voor", "maak", "mij", "dla", "gumawa", "paki",
}
_INTENT_SYSTEM = (
    "You are an intent classifier. The user message can be in ANY language. "
    "Decide if the user is asking you RIGHT NOW to create (a) a WEBSITE / web page / landing page, "
    "(b) an IMAGE / picture / photo / drawing / illustration, or (c) a PDF file. "
    "Choose pdf ONLY if the user explicitly asks for a PDF, a downloadable file or a document file. "
    "Writing an email, letter, message, essay, report text or any answer to read in the chat is NONE, "
    "even if the user says make, create, banao or bana do. "
    "Questions about websites, images or PDFs, or anything else, are NONE. "
    "Reply with exactly one line and nothing else: 'website' or 'pdf' or "
    "'image|<one detailed English description of the picture to generate>' or 'none'."
)


def _needs_lang_check(msg):
    m = (msg or "").strip()
    if not m or len(m) > 600:
        return False
    for ch in m:
        if ord(ch) > 127 and ch.isalpha() and not ("\u0900" <= ch <= "\u097f"):
            return True
    import re as _re2
    words = set(_re2.findall(r"[a-z]+", m.lower()))
    return bool(words & _FOREIGN_WORDS)


import re as _re_story, json as _json_story
_STORY_WORD = _re_story.compile(r"(\bkahani|\bkahaani|कहानी|कथा|कहाणी|गोष्ट|\bstory|\bstories|\bcuento|\bhistoria|\bhistória|\bhistoire|\bconte\b|\bgeschichte|\bmärchen|\bracconto|\bcerita|\bkisah|\bhikaye|\bkathai|\bgalpo|கதை|গল্প|కథ|કથા|ਕਹਾਣੀ|物語|故事|이야기|قصة|کہانی|\bрассказ|\bистория|\bсказка)", _re_story.I)
_STORY_VERB = _re_story.compile(r"(suna|bana|likh|bata|de do|tell|write|narrate|सुना|बना|लिख|बता)", _re_story.I)
_STORY_SYSTEM = (
    "Tum kahani likhne wale ho. Sirf ek JSON do, aur kuch nahi, koi backtick nahi.\n"
    "Agar maang kisi asli, aitihasik ya jeevit insaan ki zindagi ya sachchi ghatna ke baare mein hai, ya user asal mein kahani nahi maang raha (jaise Instagram story, news story, kahani ka matlab ya kahani ke baare mein sawaal), to sirf: {\"real\": true}\n"
    "Warna: {\"real\": false, \"title\": \"...\", \"scenes\": [{\"title\": \"2-4 shabd ka chhota drishya naam\", \"text\": \"...\"}, {\"title\": \"...\", \"text\": \"...\"}, {\"title\": \"...\", \"text\": \"...\"}]}\n"
    "Niyam: exactly 3 scenes, har scene 4 se 6 poore vakya, rang-bhara vistaar ke saath (jagah, mahaul, baatcheet, paatron ki harkatein). Bhasha wahi jo user ne maangi; "
    "agar nahi maangi to user ke sandesh ki bhasha (Hindi ya Hinglish ho to Devanagari Hindi). "
    "Sirf kahani likho: koi film, saal, 'logon ne kaha', lekhak ya sachchi jaankari mat jodo. "
    "Lok-kathao ke paatra (jaise Shekhchilli, Birbal) ki seedhi saral kahani likho. "
    "Antim scene par ruk jao: koi seekh, nichod, sawaal ya 'aur sunaun' jaisa vakya nahi. "
    "JSON mein scenes ke bahar ek key \"note\" bhi do: usi bhasha mein 4 se 5 achhe vakya jo bataye ki kahani kis baare mein hai, kaun se paatra hain, kaisa mahaul hai aur kis tarah ki kahani hai (hasya, rahasya, saahas aadi); ant ya nichod mat batao; "
    "koi seekh nahi, koi sawaal nahi, 'aur sunaun' jaisa kuch nahi, koi emoji nahi. "
    "Do aur keys bhi do, scenes ke bahar: \"lang\" (kahani ki bhasha ka BCP-47 code, jaise hi-IN, en-US, ta-IN, bn-IN) aur \"ui\" object jisme usi bhasha mein ye chhote label hon: "
    "\"story\" (kahani shabd), \"read\" (padhne ka samay, jaise '{n} min read', {n} jagah zaroor rakho), \"scene\" (drishya shabd), "
    "\"listen\", \"again\", \"copy\", \"share\" (button ke naam, ek-ek shabd)."
)
def _story_card(msg):
    t = (msg or "").strip()
    if len(t) > 300 or "```" in t or t.startswith("/"):
        return None
    if not _STORY_WORD.search(t):
        return None
    try:
        out = _call_groq(t, system=_STORY_SYSTEM).strip()
        i = out.find("{")
        j = out.rfind("}")
        d = _json_story.loads(out[i:j + 1])
        if d.get("real"):
            return None
        title = str(d.get("title", "")).strip()
        sc = [x for x in d.get("scenes", []) if (x.get("text") if isinstance(x, dict) else x)]
        if not title or len(sc) < 2:
            return None
        return {"lang": str(d.get("lang", "")).strip(), "ui": (d.get("ui") if isinstance(d.get("ui"), dict) else {}), "note": str(d.get("note", "")).strip(), "title": title, "scenes": [({"title": str(x.get("title", "")).strip(), "text": str(x.get("text", "")).strip()} if isinstance(x, dict) else {"text": str(x).strip()}) for x in sc[:6]]}
    except Exception:
        return None

_BUI_KEYS = ["newBudget", "name", "nameHint", "total", "totalHint", "expTitle", "addOwn", "totalSpent", "saving", "submit", "needName", "needTotal", "budget", "spent", "myBudgets", "seeAll", "noBudget", "createNew", "notFound", "report", "expense", "amount", "allTotalBudget", "allTotalSpent", "allTotalSaving", "c0", "c1", "c2", "c3", "c4", "c5", "c6", "c7"]
_BUI_SYSTEM = (
    "Detect the language of the user message. Return ONLY one JSON object, no markdown: "
    "{\"intent\": \"create\" or \"show\", \"lang\": BCP-47 code such as zh-CN or es or ar, "
    "\"cur\": the currency symbol used in the main country of that language, "
    "\"labels\": {key: translation}}. "
    "intent is show if the user wants to see or check saved budgets, savings or a report, otherwise create. "
    "Translate these English labels into the language of the message, short and natural, one translation per key. Keys (key=English): "
    "newBudget=New Budget | name=Name | nameHint=e.g. Home budget | total=Total budget | totalHint=Enter amount | "
    "expTitle=Expenses - tick and enter amount | addOwn=Add your own expense | totalSpent=Total spent | saving=Savings | submit=Submit | "
    "needName=Enter a name | needTotal=Enter the total budget | budget=Budget | spent=Spent | myBudgets=My budgets | seeAll=All budgets | "
    "noBudget=No budget saved yet | createNew=Create a new budget | notFound=This budget was not found | report=Budget Report | "
    "expense=Expense | amount=Amount | allTotalBudget=Total budget | allTotalSpent=Total spent | allTotalSaving=Total savings | "
    "c0=Food | c1=Rent | c2=Electricity / Bills | c3=Travel | c4=Medicine | c5=Education | c6=Entertainment | c7=Shopping. "
    "Output every key listed."
)
class _BudgetUIReq(BaseModel):
    text: str
@app.post("/v1/budget-ui")
def _budget_ui(body: _BudgetUIReq, key=Depends(require_api_key)):
    import json as _jb
    try:
        out = _call_groq(body.text.strip()[:300], system=_BUI_SYSTEM).strip()
        i = out.find("{")
        j = out.rfind("}")
        d = _jb.loads(out[i:j + 1])
        raw = d.get("labels") if isinstance(d.get("labels"), dict) else {}
        labels = {k: str(raw.get(k, "")).strip() for k in _BUI_KEYS if str(raw.get(k, "")).strip()}
        intent = "show" if str(d.get("intent", "")).lower().startswith("show") else "create"
        return {"intent": intent, "lang": str(d.get("lang", "en")).strip() or "en", "cur": str(d.get("cur", "")).strip(), "labels": labels}
    except Exception:
        return {"intent": "create", "lang": "en", "cur": "", "labels": {}}

_BUI_EN = {"newBudget": "New Budget", "name": "Name", "nameHint": "e.g. Home budget", "total": "Total budget", "totalHint": "Enter amount", "expTitle": "Expenses - tick and enter amount", "addOwn": "Add your own expense", "totalSpent": "Total spent", "saving": "Savings", "submit": "Submit", "needName": "Enter a name", "needTotal": "Enter the total budget", "budget": "Budget", "spent": "Spent", "myBudgets": "My budgets", "seeAll": "All budgets", "noBudget": "No budget saved yet", "createNew": "Create a new budget", "notFound": "This budget was not found", "report": "Budget Report", "expense": "Expense", "amount": "Amount", "allTotalBudget": "Total budget", "allTotalSpent": "Total spent", "allTotalSaving": "Total savings", "c0": "Food", "c1": "Rent", "c2": "Electricity / Bills", "c3": "Travel", "c4": "Medicine", "c5": "Education", "c6": "Entertainment", "c7": "Shopping"}
_BUI_GROUPS = [
    ["newBudget", "name", "nameHint", "total", "totalHint", "expTitle", "addOwn", "totalSpent", "saving", "submit", "needName"],
    ["needTotal", "budget", "spent", "myBudgets", "seeAll", "noBudget", "createNew", "notFound", "report", "expense", "amount"],
    ["allTotalBudget", "allTotalSpent", "allTotalSaving", "c0", "c1", "c2", "c3", "c4", "c5", "c6", "c7"],
]
_BUI_META = ("Return ONLY one JSON object, no markdown: {\"intent\": \"create\" or \"show\", \"lang\": \"BCP-47 code of the language of the user message, for example zh-CN, es, ar, ta\", \"cur\": \"currency symbol of the main country of that language\"}. "
             "intent is show if the user wants to see or check saved budgets, savings or a report, otherwise create.")
_BUI_TR = ("Translate the values of the JSON object into the language of the user message. Keep the same keys. "
           "Return ONLY the JSON object, no markdown, no explanation. Keep each value short and natural.")
def _bui_json(out):
    import json as _j
    i = out.find("{")
    k = out.rfind("}")
    return _j.loads(out[i:k + 1])
@app.post("/v1/budget-ui2")
def _budget_ui2(body: _BudgetUIReq, key=Depends(require_api_key)):
    import json as _j
    from concurrent.futures import ThreadPoolExecutor
    text = body.text.strip()[:300]
    errs = []
    def meta():
        try:
            return _bui_json(_call_groq(text, system=_BUI_META))
        except Exception as e:
            errs.append("meta: " + str(e)[:80])
            return {}
    def _extract(d, g):
        if not isinstance(d, dict):
            return {}
        for _ in range(3):
            if any(k in d for k in g):
                break
            inner = [v for v in d.values() if isinstance(v, dict)]
            if not inner:
                break
            d = inner[0]
        res = {k: str(d.get(k, "")).strip() for k in g if str(d.get(k, "")).strip()}
        if not res:
            vals = [str(v).strip() for v in d.values() if isinstance(v, str) and str(v).strip()]
            if len(vals) == len(g):
                res = dict(zip(g, vals))
        return res
    def part(g):
        out = ""
        try:
            payload = "The user wrote: " + text + "\nTranslate the values of this JSON object into the language the user wrote in. Keep the same keys. Return only the JSON object.\n" + _j.dumps({k: _BUI_EN[k] for k in g}, ensure_ascii=False)
            out = _call_groq(payload, system=_BUI_TR)
            res = _extract(_bui_json(out), g)
            if not res:
                errs.append("empty: " + out.replace("\n", " ")[:90])
            return res
        except Exception as e:
            errs.append("translate: " + str(e)[:50] + " | " + str(out).replace("\n", " ")[:60])
            return {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fm = ex.submit(meta)
        fp = [ex.submit(part, g) for g in _BUI_GROUPS]
        mt = fm.result()
        labels = {}
        for f in fp:
            labels.update(f.result())
    intent = "show" if str(mt.get("intent", "")).lower().startswith("show") else "create"
    return {"intent": intent, "lang": str(mt.get("lang", "en")).strip() or "en", "cur": str(mt.get("cur", "")).strip(), "labels": labels, "err": "; ".join(errs)}

class _Title2Req(BaseModel):
    message: str
_TITLE2_SYSTEM = (
    "Write a chat title for the user's first message. Use the same language and script as the message. "
    "About 25 characters long (between 20 and 28), 3 to 5 words, specific and descriptive about the topic or task, not a generic label. For Chinese, Japanese or Korean use 8 to 14 characters. "
    "No quotes, no emoji, no trailing punctuation, no prefix like Title. Output only the title."
)
@app.post("/v1/title2")
def _title2(body: _Title2Req, key=Depends(require_api_key)):
    try:
        out = _call_groq(body.message.strip()[:300], system=_TITLE2_SYSTEM).strip().splitlines()[0].strip()
        out = out.strip('"\'“”‘’`*# ').rstrip('.।!?。 ')
        if 2 <= len(out) <= 80:
            return {"title": out}
    except Exception:
        pass
    return {"title": ""}

def _detect_action(msg: str) -> str:
    base = _detect_action_base(msg)
    if base in ("analyze", "pdf", "website", "image"):
        return base
    try:
        if _needs_lang_check(msg):
            out = _call_groq(msg.strip()[:600], system=_INTENT_SYSTEM).strip().strip("`'\" ").lower()
            if out.startswith("website"):
                return "website"
            if out.startswith("pdf"):
                return "pdf"
            if out.startswith("image"):
                hint = out.split("|", 1)[1].strip() if "|" in out else ""
                if hint:
                    if len(_ACTION_HINT) > 200:
                        _ACTION_HINT.clear()
                    _ACTION_HINT[msg] = hint
                return "image"
    except Exception:
        pass
    return base


def _detect_action_base(msg: str) -> str:
    """User ke message se samjho kya banane ka hai."""
    m = (msg or "").lower()
    # ═══ STEP 1: LAMBA MESSAGE = FILE UPLOAD → हमेशा ANALYZE ═══
    if len(msg) > 1500:
        return "analyze"
    # ═══ STEP 2: FILE MARKERS ═══
    if '=== file:' in m or '===file:' in m:
        return "analyze"
    if 'user ne neeche file bheji' in m or 'user ne neeche file bheja' in m:
        return "analyze"
    if 'file ka naam:' in m and '---' in m:
        return "analyze"
    if 'file bheji' in m or 'file bheja' in m or 'file check' in m or 'file padho' in m or 'file dekho' in m or 'file batao' in m:
        return "analyze"
    # ═══ STEP 3: Code + analyze words ═══
    has_code = any(x in m for x in ['<!doctype', '<html', '<body', '<div', 'function ', 'const ', 'class ', 'def ', 'import ', 'public class'])
    has_analyze = any(x in m for x in ['analyze', 'check karo', 'batao isme', 'isme kya', 'kya kya hai', 'review karo', 'dekho isko', 'sahi hai ya', 'theek hai ya', 'quality batao', 'improve karo'])
    if has_code and has_analyze:
        return "analyze"
    # PDF
    if _re.search(r"\bpdf\b|पीडीएफ|पी\.डी\.एफ|document banao|report banao|docx banao|letter banao", m):
        return "pdf"
    # Website
    if _re.search(r"\bwebsite\b|\bsite\b|वेबसाइट|webpage|landing page|html page|homepage banao|web page", m):
        return "website"
    # Image (banane ke liye — dekhne ke liye nahi)
    if _re.search(r"(image|photo|picture|तस्वीर|फोटो|चित्र|pic).*(banao|banaao|bana do|generate|create|banade|बनाओ|बनाओ|बना दो|बनाएं|बनायें)", m) or \
       _re.search(r"(banao|banaao|generate|create|bana do).*(image|photo|picture|तस्वीर|फोटो|चित्र)", m):
        return "image"
    # ═══ Kahani / Story / Poem ═══
    if any(x in m for x in ["kahani","कहानी","story","किस्सा","कविता","poem","शायरी","baal","baat","बात","joke","चुटकुला"]):
        return "chat"
    return "chat"


@app.post("/v1/chat")
def chat(body: ChatRequest, key=Depends(require_api_key)):
    record_usage(key, "chat")

    # Agar user ne image bheji hai to vision path use karo
    images = [a for a in (body.attachments or []) if a.kind == "photo" and a.dataUrl]

    videos = [a for a in (body.attachments or []) if a.kind == "video" and a.dataUrl]
    # ABILDOWN: kharab suvidha ko chalaya na jaye
    try:
        from ichat_ai.abilities import ability_down as _ad
        _hints = ""
        _real = [i for i in images if "video-frame" not in (getattr(i, "name", "") or "")]
        if videos and _ad("video")[0]:
            _hints += " [User ne video bheja hai, par video padhna abhi kharab hai]"
            videos = []
            images = _real
        if _real and _ad("photo")[0]:
            _hints += " [User ne photo bheji hai, par photo padhna abhi kharab hai]"
            images = [i for i in images if i not in _real]
        if _hints:
            body.message = (body.message or "") + _hints
    except Exception:
        pass
    _vmsg = body.message
    _tr = ""
    if videos:
        try:
            _tr = _transcribe_video(videos[0])
        except Exception:
            _tr = ""
        print("VIDEO: transcript chars =", len(_tr))
        # SPEECHDEFAULT: jab tak user dekhne ko na kahe, sirf bola hua shabd batao
        import re as _re2
        _SEE = _re2.compile(r"dekh|dikh|kya\s*-?\s*kya|kya\s+ho\s+raha|kya\s+hai|scene|describe|visual|kaun|kapde|vistar|detail|poori|\bsee\b|\blook\b|what.?s in|show")
        _SP = _re2.compile(r"bol|awaaz|aawaaz|sun|transcript|shabd|dialogue|kehta|kya\s+keh|said|speech|audio")
        _qq = (body.message or "").strip().lower()
        if (not _qq) or (_SP.search(_qq) and not _SEE.search(_qq)):
            if _tr:
                return {"service": "chat", "reply": "**Video mein bola gaya:**\n\n" + _tr, "model": "saathi-audio"}
            return {"service": "chat", "reply": "Is video mein mujhe bola hua kuch sunai nahi diya. Agar chahte hain ki main video dekh kar bataun, to 'video dekh kar batao' likh kar bhejiye.", "model": "saathi-audio"}
        _WANT_TEXT = _re2.compile(r"text|likha|likhe|subtitle|caption|bola|bol\s+raha|bol\s+rahi|bolta|keh|awaaz|aawaaz|transcript|shabd|dialogue|baat")
        if not _WANT_TEXT.search((body.message or "").lower()):
            _vmsg = (body.message or "Is video mein kya dikh raha hai, poori detail se batao.") + " [[VISUAL_ONLY]]"
        elif _tr:
            _vmsg = (body.message or "Is video mein kya ho raha hai, poori detail se batao.") + "\n\nAAWAAZ KA TRANSCRIPT (video ki aawaaz Whisper se likhi gayi; galtiyan ho sakti hain, music ya shor ho to bekaar ho sakta hai): " + _tr + "\nIse 'Jo likha ya bola dikha' hisse mein bola hua maan kar use karo, par 'transcript' shabd mat likho aur use shabd-ba-shabd copy mat karo; agar woh bekaar ya angrezi anuvaad jaisa lage to ignore karo. Agar yeh video se match na kare ya bekaar lage to ignore karo."
    if videos:  # VIDNATIVE
        try:
            _nv = _call_video_native(_vmsg, videos[0])
        except Exception:
            _nv = ""
        if _nv:
            return {"service": "chat", "reply": _nv, "model": "saathi-video"}

    if images:
        raw = _call_vision_v2(_vmsg if videos else body.message, images)
        raw = __import__("re").sub(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+", "", raw)
        reply = __import__("re").sub(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+", "", (raw if any("video-frame" in (getattr(a, "name", "") or "") for a in images) else _polish_vision_reply(raw, body.message)))  # VIDPOLISH
        return {
            "service": "chat",
            "reply": reply,
            "model": "saathi-vision",
        }

    # Auto-detect: kya user PDF/website/image banana chahta hai?
    action = _detect_action(body.message)
    _st = _story_card(body.message)
    if _st:
        return {"service": "chat", "reply": _st.get("note", ""), "story": _st, "model": "saathi", "kind": "story"}

    if action == "analyze":
        system = (
            "Tum ek professional code reviewer ho. User ne file bheji hai. "
            "CHHOTA aur SAARBHUT analysis do (max 200 words):\n\n"
            "## 📄 File Type\n"
            "[HTML/CSS/JS/Python]\n\n"
            "## 📋 Kya-Kya Hai\n"
            "- [4-6 main points]\n\n"
            "## ✅ Achhi Baatein\n"
            "- [3-4 points]\n\n"
            "## ⚠️ Kamiyan\n"
            "- [3-4 points]\n\n"
            "## 🔧 Improvements\n"
            "- [3-4 suggestions]\n\n"
            "## 🌟 Rating: X/10\n\n"
            "Chhota rakho. User ki bhasha mein."
        )
        try:
            reply = _call_groq(body.message, system=system)
            return {"service": "chat", "reply": reply, "model": "saathi", "kind": "analysis"}
        except Exception as e:
            return {"service": "chat", "reply": f"Analysis mein problem: {e}", "model": "saathi"}

    if action == "pdf":
        try:
            import base64 as _b64
            from io import BytesIO as _BIO
            system = (
                "Tum ek professional document writer ho. User ki request ke hisab se "
                "ek achha HTML document banao (title, headings, paragraphs, lists). "
                "Sirf pure HTML return karo — <html> se shuru, </html> par khatam. "
                "User jis bhasha mein likhe usi bhasha mein content banao. "
                "Sirf HTML, koi explanation nahi, koi markdown nahi."
            )
            html_body = _call_groq(body.message, system=system).strip()
            if "```" in html_body:
                html_body = html_body.replace("```html", "").replace("```", "").strip()
            full_html = "<html><head><meta charset='utf-8'></head><body>" + html_body + "</body></html>"
            from app.pdf_multilang import _build_pdf_multilang
            pdf_b64 = _b64.b64encode(_build_pdf_multilang(html_body)).decode("utf-8")
            return {
                "service": "chat",
                "reply": "Yeh raha aapka PDF.",
                "pdf_base64": pdf_b64,
                "filename": "saathi.pdf",
                "caption": _pdf_caption(body.message, html_body),
                "model": "saathi",
                "kind": "pdf",
            }
        except Exception as e:
            return {"service": "chat", "reply": f"PDF banane mein problem aayi: {e}", "model": "saathi"}

    if action == "website":
        try:
            system = (
                "Tum ek expert full-stack web developer ho. User ki request ke hisab se ek "
                "COMPLETE, FULLY WORKING HTML website banao (HTML + inline CSS + JS). "
                "Sirf pure HTML code return karo, koi explanation nahi, koi markdown nahi. "
                "Shuru <!DOCTYPE html> se, khatam </html> par.\n"
                "ZAROORI RULES:\n"
                "1. IMAGES: Sirf picsum.photos ya placehold.co use karo. source.unsplash.com KABHI NAHI (band hai).\n"
                "2. HAR BUTTON KAAM KARE: nav links smooth scroll, Get Started contact pe, hamburger JS toggle.\n"
                "3. IMAGE UPLOAD: input type=file with preview.\n"
                "4. EDIT: headings pe contenteditable=true, Edit button.\n"
                "5. ADD/DELETE: Add Item button, har item pe delete button.\n"
                "6. FORM: submit pe alert + reset.\n"
                "7. SMOOTH SCROLL: html{scroll-behavior:smooth}.\n"
                "8. HOVER EFFECTS: har button aur card pe.\n"
                "9. MOBILE RESPONSIVE: media queries.\n"
                "10. CSS VARIABLES colors ke liye.\n"
                "11. Koi button dead nahi — har click pe action.\n"
                "\n📋 CHANGES / क्या किया (code ke neeche likho):\n"
                "- [Kya-kya banaya/badla — list mein]\n"
                "\n✅ FEATURES ADD KIYE:\n"
                "- [Naye features]\n"
                "\n📝 Aap check kariye:\n"
                "Koi galti ho, kuch aur chahiye, ya samajh na aaye to bataaiye — "
                "main turant theek kar dunga."
            )
            html = _call_groq(body.message, system=system).strip()
            if "```" in html:
                html = html.replace("```html", "").replace("```", "").strip()
            return {
                "service": "chat",
                "reply": "Yeh raha aapki website ka code." + _site_check_report(html),  # SITECHECK
                "html": html,
                "filename": "index.html",
                "model": "saathi",
                "kind": "website",
            }
        except Exception as e:
            return {"service": "chat", "reply": f"Website banane mein problem aayi: {e}", "model": "saathi"}

    if action == "image":
        try:
            import urllib.parse as _up
            encoded = _up.quote(_ACTION_HINT.pop(body.message, None) or body.message)
            image_url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024"
            return {
                "service": "chat",
                "reply": "Yeh rahi aapki image.",
                "image_url": image_url,
                "model": "saathi",
                "kind": "image",
            }
        except Exception as e:
            return {"service": "chat", "reply": f"Image banane mein problem aayi: {e}", "model": "saathi"}

    # Warna normal text chat
    try:
        result = get_response(body.message, history=body.history or [], lang_pref=body.lang_pref)
    except TypeError:
        try:
            result = get_response(body.message, history=body.history or [])
        except TypeError:
            result = get_response(body.message)
    if isinstance(result, dict):
        return {
            "service": "chat",
            "reply": fix_code_blocks(result.get("reply") or ""),
            "sources": result.get("sources", []),
            "model": "saathi"
        }
    return {
        "service": "chat",
        "reply": fix_code_blocks(result if isinstance(result, str) else str(result)),
        "model": "saathi"
    }


import os as _os
import requests as _requests
from dotenv import load_dotenv as _load_dotenv

_load_dotenv()

def _call_groq(prompt: str, system: str = "") -> str:
    """Groq se reply laata hai. Poora output deta hai, fallback OpenRouter se."""
    key = _os.environ.get("GROQ_API_KEY")
    if not key:
        try:
            return _call_openrouter(prompt, system)
        except Exception:
            raise HTTPException(503, "GROQ_API_KEY set nahi hai")
    try:
        r = _requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": "openai/gpt-oss-20b",
                "messages": (
                    ([{"role": "system", "content": system}] if system else []) +
                    [{"role": "user", "content": prompt}]
                ),
                "max_tokens": 32000,
                "temperature": 0.6,
            },
            timeout=300,
        )
        if r.status_code != 200:
            print(f"[groq] HTTP {r.status_code}, OpenRouter fallback")
            return _call_openrouter(prompt, system)
        data = r.json()
        content = (data.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
        finish = data.get("choices", [{}])[0].get("finish_reason", "")
        if finish == "length" or (len(content) > 200 and not content.rstrip().endswith((">", "}", ")", "]", ".", "!", "?", "`"))):
            print(f"[groq] Response cut ho gaya (finish={finish}), OpenRouter try")
            try:
                alt = _call_openrouter(prompt, system)
                if alt and len(alt) > len(content):
                    return alt
            except Exception:
                pass
        return content
    except HTTPException:
        raise
    except Exception as e:
        try:
            return _call_openrouter(prompt, system)
        except Exception:
            raise HTTPException(500, f"Groq crash: {e}")


def _call_openrouter(prompt: str, system: str = "") -> str:
    """OpenRouter se reply laata hai (fallback ke liye)."""
    key = _os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise HTTPException(503, "OPENROUTER_API_KEY set nahi hai")
    try:
        r = _requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": "openrouter/free",
                "messages": (
                    ([{"role": "system", "content": system}] if system else []) +
                    [{"role": "user", "content": prompt}]
                ),
                "max_tokens": 32000,
            },
            timeout=300,
        )
        if r.status_code != 200:
            raise HTTPException(500, f"OpenRouter error: {r.status_code}")
        return (r.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"OpenRouter crash: {e}")


@app.post("/v1/image")
def image(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "image")
    import urllib.parse
    prompt = (body.prompt or "").strip()
    if not prompt:
        raise HTTPException(400, "Prompt khaali nahi ho sakta")
    width = body.width or 1024
    height = body.height or 1024
    encoded_prompt = urllib.parse.quote(prompt)
    image_url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        f"?width={width}&height={height}"
    )
    return {
        "service": "image",
        "image_url": image_url,
        "prompt": prompt,
        "width": width,
        "height": height,
        "model": "saathi-image"
    }

@app.post("/v1/video")
def video(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "video")
    raise HTTPException(501, "Video model/provider अभी connect नहीं है")

# ---- Saathi TTS: awaaz dene wala hissa (baad mein ElevenLabs lagana ho to sirf _tts_provider badlo) ----
class TTSRequest(BaseModel):
    text: str
    lang: Optional[str] = "hi-IN"

_TTS_VOICES = {"hi": "hi-IN-SwaraNeural", "en": "en-IN-NeerjaNeural"}

async def _tts_provider(text, lang):
    import edge_tts
    voice = _TTS_VOICES.get((lang or "hi").split("-")[0].lower())
    if not voice:
        raise ValueError("is bhasha ki awaaz nahi")
    out = b""
    async for ch in edge_tts.Communicate(text, voice).stream():
        if ch.get("type") == "audio":
            out += ch["data"]
    if not out:
        raise ValueError("awaaz khali aayi")
    return out

class STTRequest(BaseModel):
    audio: str
    mime: str = "audio/webm"
    lang: str = "hi"

@app.post("/v1/stt")
def stt(body: STTRequest, key=Depends(require_api_key)):
    import base64, requests
    gkey = os.environ.get("GROQ_API_KEY")
    if not gkey:
        raise HTTPException(503, "stt provider not configured")
    try:
        raw = base64.b64decode(body.audio)
    except Exception:
        raise HTTPException(400, "bad audio")
    if len(raw) < 800 or len(raw) > 24 * 1024 * 1024:
        return {"text": ""}
    record_usage(key, "voice")
    mime = (body.mime or "audio/webm").split(";")[0]
    ext = "mp4" if "mp4" in mime else ("ogg" if "ogg" in mime else "webm")
    data = {"response_format": "json", "temperature": "0"}
    lg = (body.lang or "").split("-")[0].lower()
    if lg in ("hi", "en"):
        data["language"] = lg
    if lg == "hi":
        data["prompt"] = "यह दो दोस्तों की हिंदी बातचीत है। अरे यार, क्या हुआ? हाँ जी, अच्छा अच्छा। मन उदास है, आज दिन अच्छा गया। साथी, मुझे बताओ।"
    for model in ("whisper-large-v3-turbo", "whisper-large-v3"):
        try:
            d = dict(data)
            d["model"] = model
            r = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": "Bearer " + gkey},
                files={"file": ("a." + ext, raw, mime)},
                data=d,
                timeout=40,
            )
            if r.status_code == 200:
                return {"text": (r.json().get("text") or "").strip()[:3000]}
            print("STT", model, r.status_code, r.text[:150])
        except Exception as e:
            print("STT error", model, repr(e)[:150])
    raise HTTPException(502, "stt fail")

class PreviewRequest(BaseModel):
    url: str

_PREV_CACHE = {}

def _host_ok(host):
    import socket, ipaddress
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return False
    for inf in infos:
        try:
            ip = ipaddress.ip_address(inf[4][0])
        except Exception:
            return False
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True

@app.post("/v1/preview")
def preview(body: PreviewRequest, key=Depends(require_api_key)):
    import re, requests
    from urllib.parse import urlparse, urljoin
    url = (body.url or "").strip()
    if url in _PREV_CACHE:
        return {"image": _PREV_CACHE[url]}
    img = ""
    try:
        cur = url
        for _ in range(4):
            pu = urlparse(cur)
            if pu.scheme not in ("http", "https") or not pu.hostname or not _host_ok(pu.hostname):
                raise ValueError("blocked")
            r = requests.get(cur, headers={"User-Agent": "Mozilla/5.0 (compatible; SaathiBot/1.0)", "Accept": "text/html"}, timeout=4, stream=True, allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                cur = urljoin(cur, r.headers["Location"])
                r.close()
                continue
            if r.status_code != 200 or "html" not in (r.headers.get("Content-Type") or "").lower():
                r.close()
                break
            raw = b""
            for chunk in r.iter_content(8192):
                raw += chunk
                if len(raw) > 250000:
                    break
            r.close()
            html = raw.decode("utf-8", "ignore")
            m = (re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*content=["\']([^"\']+)["\']', html, re.I)
                 or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)["\']', html, re.I))
            if m:
                img = urljoin(cur, m.group(1).replace("&amp;", "&"))
                if not img.lower().startswith(("http://", "https://")):
                    img = ""
            break
    except Exception as e:
        print("PREVIEW error", repr(e)[:120])
    if img:
        if len(_PREV_CACHE) > 500:
            _PREV_CACHE.clear()
        _PREV_CACHE[url] = img
    return {"image": img}

@app.post("/v1/tts")
async def tts(body: TTSRequest, key=Depends(require_api_key)):
    import re
    from fastapi.responses import Response as _Resp
    record_usage(key, "voice")
    t = re.sub(r"[*#`_>~|]+", " ", body.text or "")
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()[:2500]
    if not t:
        raise HTTPException(400, "text khali hai")
    try:
        import time as _tm
        _t0 = _tm.time()
        audio = await _tts_provider(t, body.lang)
        print(f"[tts-time] {len(t)} chars -> {_tm.time()-_t0:.2f}s")
    except Exception as e:
        raise HTTPException(502, "tts fail: " + type(e).__name__)
    return _Resp(content=audio, media_type="audio/mpeg")

@app.post("/v1/voice")
def voice(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "voice")
    raise HTTPException(501, "Voice model/provider अभी connect नहीं है")

def _pdf_page_from_prompt(t):
    import re as _r
    t = (t or "").lower()
    S = {"a0": (841, 1189), "a1": (594, 841), "a2": (420, 594), "a3": (297, 420), "a4": (210, 297), "a5": (148, 210), "a6": (105, 148),
         "letter": (215.9, 279.4), "legal": (215.9, 355.6), "tabloid": (279.4, 431.8)}
    fmt = S["a4"]
    cm = _r.search(r"(\d+(?:\.\d+)?)\s*(?:x|×|by)\s*(\d+(?:\.\d+)?)\s*(mm|cm|inch|in)\b", t)
    ak = _r.search(r"\ba([0-6])\b", t)
    if cm:
        f = {"mm": 1.0, "cm": 10.0, "inch": 25.4, "in": 25.4}[cm.group(3)]
        w, h = float(cm.group(1)) * f, float(cm.group(2)) * f
        if 50 <= w <= 1500 and 50 <= h <= 1500:
            fmt = (min(w, h), max(w, h))
    elif ak:
        fmt = S["a" + ak.group(1)]
    elif _r.search(r"\btabloid\b", t):
        fmt = S["tabloid"]
    elif _r.search(r"us letter|\bletter (size|format|page)", t):
        fmt = S["letter"]
    elif _r.search(r"\blegal (size|format|page|paper)", t):
        fmt = S["legal"]
    orient = "L" if _r.search(r"landscape|horizontal|आड़ा|आड़े|चौड़ा", t) else "P"
    return fmt, orient

def _pdf_web_context(prompt):
    import os, re, datetime
    from concurrent.futures import ThreadPoolExecutor
    if len(re.findall(r"\d", prompt or "")) > 40:
        return ""
    key = os.environ.get("TAVILY_API_KEY") or os.environ.get("TAVILY_KEY") or ""
    if not key:
        print("PDF search: TAVILY_API_KEY not set")
        return ""
    try:
        q = _call_groq(prompt, system=(
            "If writing the document the user asks for needs facts from the internet "
            "(news, prices, markets, companies, places, people, statistics, recent events, current data), "
            "reply with 1 to 3 short web search queries, one per line, no numbering, no explanation. "
            "If no web facts are needed (for example a bill, resume, certificate or plain template), reply exactly NONE."
        ))
    except Exception:
        return ""
    lines = [re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", l).strip() for l in (q or "").splitlines() if l.strip()]
    if not lines or lines[0].upper().startswith("NONE"):
        return ""
    qs = [l[:200] for l in lines[:3]]
    def one(qq):
        try:
            import requests
            r = requests.post(
                "https://api.tavily.com/search",
                headers={"Authorization": "Bearer " + key},
                json={"api_key": key, "query": qq, "search_depth": "advanced", "max_results": 5, "include_answer": True},
                timeout=25,
            )
            if r.status_code != 200:
                print("PDF search http", r.status_code)
                return None
            return r.json()
        except Exception as e:
            print("PDF search error", repr(e)[:120])
            return None
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, qs))
    parts = []
    for qq, d in zip(qs, res):
        if not d:
            continue
        if d.get("answer"):
            parts.append("SUMMARY for " + qq + ": " + str(d["answer"])[:600])
        for it in (d.get("results") or [])[:5]:
            parts.append("- " + str(it.get("title", ""))[:120] + " (" + str(it.get("url", "")) + "): " + str(it.get("content", ""))[:600])
    if not parts:
        return ""
    return (
        "WEB SOURCES (fetched on " + datetime.date.today().isoformat() + "; use these for current facts, numbers and dates, "
        "name the source next to each such number, and end the document with an h2 Sources section listing the sources used):\n"
        + "\n".join(parts)[:9000]
    )

def _pdf_long_html(prompt, ctx, system):
    import re, json, time
    from concurrent.futures import ThreadPoolExecutor
    t = prompt or ""
    full = t + (("\n\n" + ctx) if ctx else "")
    pw = r"(?:pages?|pgs?|पन्ने|पन्नों|पन्ना|पेज|पृष्ठ)"
    n = 0
    m = re.search(r"(\d{1,3})\s*[-]?\s*" + pw, t, re.I)
    if m:
        n = int(m.group(1))
    else:
        W = {"एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
             "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90, "सौ": 100}
        m = re.search(r"(" + "|".join(W) + r")\s*" + pw, t)
        if m:
            n = W[m.group(1)]
    n = min(n, 100)
    if n < 4:
        return _call_groq(full, system=system)
    secs = []
    for st in range(0, n, 25):
        k = min(25, n - st)
        items = []
        try:
            o = _call_groq(
                t + "\n\nTITLES ALREADY PLANNED: " + " | ".join(str(x["title"]) for x in secs[-30:]),
                system=("You plan documents. The whole document has " + str(n) + " pages. Plan pages " + str(st + 1) + " to " + str(st + k) + ". "
                        "Reply with ONLY a JSON array of exactly " + str(k) + " objects, one per page, each like "
                        "{\"title\": \"short section title\", \"points\": \"what this page covers in one sentence\"}. "
                        "Do not repeat planned titles. Titles in the same language as the user's request. No markdown, no explanation."))
            o = (o or "").replace("```json", "").replace("```", "").strip()
            a = o.find("[")
            b = o.rfind("]")
            items = [x for x in json.loads(o[a:b + 1]) if isinstance(x, dict) and x.get("title")]
        except Exception as e:
            print("PDF outline error", repr(e)[:120])
        items = items[:k]
        while len(items) < k:
            items.append({"title": "Part " + str(st + len(items) + 1), "points": ""})
        secs.extend(items)
    titles = " | ".join(str(x.get("title")) for x in secs)[:3000]
    cx = ctx[:2500] if (ctx and n > 10) else ctx
    extra = (
        "\nYOU ARE WRITING ONE PAGE OF A LONGER DOCUMENT. Write ONLY the page you are asked for: an h2 heading and its content, about 220 words, "
        "as HTML with the allowed tags. Do not write html or body tags, and never repeat content of other pages. "
        "Put a chart, box or table tag only where it belongs on this page."
    )
    t0 = time.time()
    def one(i):
        if time.time() - t0 > 540:
            return None
        x = secs[i]
        head = "Start with the h1 title of the whole document and a one-line p subtitle, then the h2 heading of this page. " if i == 0 else ""
        last = " This is the last page: finish with a short conclusion." if i == len(secs) - 1 else ""
        up = ("DOCUMENT REQUEST:\n" + t + "\n\nFULL OUTLINE: " + titles + "\n\nWRITE ONLY PAGE " + str(i + 1) + " OF " + str(len(secs)) + ": "
              + str(x.get("title")) + " - " + str(x.get("points", "")) + ". " + head + last + (("\n\n" + cx) if cx else ""))
        for at in range(3):
            try:
                h = _call_groq(up, system=system + extra)
                h = (h or "").replace("```html", "").replace("```", "").strip()
                h = re.sub(r"</?(?:html|body|head)[^>]*>", "", h, flags=re.I).strip()
                if len(h) > 40:
                    return h
            except Exception as e:
                print("PDF section error", repr(e)[:120])
            time.sleep(2 * (at + 1))
        return "<h2>" + str(x.get("title")) + "</h2><p>[fill in]</p>"
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, range(len(secs))))
    parts = [r for r in res if r]
    if len(parts) < len(secs):
        parts.append("<p>[Stopped early: time limit reached, " + str(len(parts)) + " of " + str(len(secs)) + " pages written]</p>")
    return "<html>" + "<pagebreak/>".join(parts) + "</html>"

_PD_CLASSIFY = (
    "Decide how the user wants the PDF made. Answer exactly DESIGN if they want a visually designed page: poster, flyer, brochure, menu, "
    "invitation, certificate, greeting card, visiting card, infographic, banner, cover page, magazine or newsletter page, creative resume or CV, "
    "price list or catalogue page, or they say design. Answer exactly DOCUMENT if they want a written document: report, essay, notes, book, "
    "letter, bill or invoice, plain form, or anything that is mostly text and tables. Reply with one word only."
)
def _pdf_design_pages(prompt):
    import re
    from concurrent.futures import ThreadPoolExecutor
    t = (prompt or "").strip()
    if not t:
        return None
    try:
        c = _call_groq(t, system=_PD_CLASSIFY)
    except Exception:
        return None
    if not (c or "").strip().upper().startswith("DESIGN"):
        return None
    fmt, orient = _pdf_page_from_prompt(t)
    w, h = round(fmt[0], 1), round(fmt[1], 1)
    if orient == "L":
        w, h = h, w
    m = re.search(r"(\d{1,2})\s*[-]?\s*(?:pages?|pgs?|पन्ने|पन्नों|पन्ना|पेज|पृष्ठ)", t, re.I)
    n = max(1, min(int(m.group(1)), 12)) if m else 1
    base = (
        "You are a professional graphic designer. Output ONLY the complete HTML of ONE page, starting with <!DOCTYPE html>, no markdown, no explanation. "
        "The page is exactly one <div class=\"page\"> that is " + str(w) + "mm wide and " + str(h) + "mm tall "
        "(width:" + str(w) + "mm;height:" + str(h) + "mm;overflow:hidden;position:relative;box-sizing:border-box); body has margin:0. "
        "Use one inline <style> block only. No JavaScript, no external files, fonts, images or links, no <img>, no filter, backdrop-filter or blend modes. Never use clip-path, mask, conic-gradient, background-clip:text or CSS animations, because the PDF renderer cannot draw them. "
        "Use font-family: sans-serif. Decorate with CSS gradients, solid shapes, borders and inline SVG. "
        "DESIGN BRIEF. First choose one clear concept and mood that fits the request (for example warm and friendly for a tea shop, elegant and gold for a wedding, clean and corporate for a business, playful for kids). "
        "COLOUR: pick exactly 4 colours as CSS variables on :root: --main (dominant), --accent (bright highlight), --light (background) and --ink (text). Text must have strong contrast with its background. Use gradients between the main and accent colours for hero areas. "
        "LAYOUT: keep an outer margin of about 7 percent of the page width. Build the page from clear zones: a hero or header area (about 35 to 45 percent of the height), a content area with aligned blocks or columns, and a footer strip with ONE single line only: contact details as [fill in] (never more than one line, never stacked rows). Use CSS grid or flexbox, equal gaps, and one repeated corner radius. "
        "TYPOGRAPHY: one font family (sans-serif), at most 3 sizes plus the headline. Headline very large and heavy (font-weight 800), tagline lighter, body regular with line-height 1.5. For Hindi or other Indian scripts never use letter-spacing or uppercase, use line-height 1.7 and font-weight 700 at most. "
        "DECORATION: use big soft circles, diagonal bands made with inline SVG polygons or rotated divs, thick accent bars, badges, ribbons, dividers, simple inline SVG icons and subtle repeating-linear-gradient patterns. Layer shapes behind the text with z-index so text stays readable. Keep it clean with plenty of white space. "
        "CONTENT: write short punchy lines, a strong headline, a one-line tagline, 3 to 6 key points or sections with a small icon or number each, one clear call-to-action box, and a footer. For a poster use one dominant headline. For a menu use two columns with category headings, dotted leaders and prices only if given. "
        "For a certificate use a double border, centred text, a round seal and signature lines. For an invitation centre everything, add an ornament line, and show date, time and place. For a brochure use a cover page, inside pages with columns, and a back page with contact details. For a resume use a side column for contact and skills and a main column for experience. "
        "Every text must be inside its own box with overflow:hidden. Never place light text on a light background. Do not use inline SVG icons; for icons use a round coloured div (about 10mm) containing a number or a single bold letter. The footer strip must sit fully inside the page, at least 15mm above the bottom edge, and the bottom 15mm of the page must stay empty. Keep every element inside the page, nothing smaller than 3mm text, and nothing overlapping by accident. "
        "Size text for the page: body text about 5mm, list points with font-size of at least 6mm, one point per row with large spacing, buttons and badges with generous padding, the hero area filled by the headline and tagline with no large empty space, headline about 12 percent of the page width, heavy, at most 3 short words per line (use line breaks); long headlines must be shortened to 5 words or fewer so they fit inside their box. Nothing may overflow the page or overlap by accident. "
        "Write all visible text in the same language as the user's request, with real useful content for the request. "
        "Never invent prices, phone numbers, addresses, dates or names the user did not give; where needed, write [fill in]."
    )
    def clean(x):
        x = (x or "").replace("```html", "").replace("```", "").strip()
        i = x.lower().find("<!doctype")
        if i < 0:
            i = x.lower().find("<html")
        if i < 0:
            i = x.lower().find("<div")
        if i < 0:
            return None
        x = x[i:]
        x = re.sub(r"<script\b.*?</script>", "", x, flags=re.I | re.S)
        x = re.sub(r"<link\b[^>]*>", "", x, flags=re.I)
        x = re.sub(r"<img\b[^>]*>", "", x, flags=re.I)
        x = re.sub(r"@import[^;]*;", "", x, flags=re.I)
        x = re.sub(r"url\(\s*['\"]?https?:[^)]*\)", "none", x, flags=re.I)
        if "</html>" not in x.lower():
            x += "</div></body></html>"
        return x if (len(x) > 250 and "<div" in x.lower()) else None
    def gen(i, css):
        extra = ""
        if n > 1:
            extra = (" This is page " + str(i + 1) + " of " + str(n) + " of the same document. Use exactly the same colour palette and fonts as the CSS of page 1 below, "
                     "with a different layout suited to this page (for example cover, content pages, closing page).")
            if css:
                extra += "\nPAGE 1 CSS:\n" + css
        for _ in range(2):
            try:
                x = clean(_call_groq(t + (("\n\nWrite page " + str(i + 1) + " of " + str(n) + ".") if n > 1 else ""), system=base + extra))
                if x:
                    return x
            except Exception as e:
                print("PDF design error", repr(e)[:120])
        return None
    p1 = gen(0, "")
    if not p1:
        return None
    pages = [p1]
    if n > 1:
        css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", p1, flags=re.I | re.S))[:2500]
        with ThreadPoolExecutor(max_workers=3) as ex:
            more = list(ex.map(lambda i: gen(i, css), range(1, n)))
        pages += [x for x in more if x]
    return {"pages": pages, "mm": [w, h]}

def _pdf_theme_from_prompt(t):
    t = (t or "").lower()
    if any(x in t for x in ["premium", "golden", "black", "luxury", "dark theme"]):
        return "premium"
    if any(x in t for x in ["colorful", "colourful", "rainbow", "kids", "रंगीन", "बच्चों"]):
        return "colorful"
    if any(x in t for x in ["book", "ebook", "e-book", "chapter", "novel", "किताब", "उपन्यास"]):
        return "book"
    if any(x in t for x in ["business", "report", "stock", "market", "trading", "candle", "xauusd", "forex", "chart", "profit", "invoice", "budget", "financial", "dark blue", "navy", "रिपोर्ट", "बिज़नेस", "बजट", "शेयर"]):
        return "guide"
    return "guide"

@app.post("/v1/pdf")
def pdf(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "pdf")
    import base64
    from io import BytesIO

    system = (
        "You are a professional document writer. Write the document the user asks for as clean HTML. "
        "Reply with ONLY the HTML, from <html> to </html>, no markdown fences, no explanation, no CSS, no style attributes, no emoji. "
        "Write all text in the same language as the user's request. "
        "Allowed tags only: h1, h2, h3, p, ul, li, blockquote, table with tr, th and td, and <pagebreak/>. "
        "STRUCTURE: start with exactly one h1 as the document title, then one short p as a subtitle or purpose line. "
        "Then a short summary section (h2), then the main sections (h2), each with clear paragraphs, lists or tables, then a conclusion. "
        "Use tables wherever data is compared or listed (first row th headers, equal number of cells in every row). "
        "Put <pagebreak/> between major sections when the document is long (more than 2 pages). "
        "LENGTH: write enough real content for the number of pages the user asked for, about 300 words per page; if no length is given, 2 to 4 pages. "
        "ACCURACY: write well-known general facts (history, geography, how things work) correctly and in full. "
        "Never invent live or specific numbers: prices, market data, trading results, statistics, personal names, dates of events you are unsure about. "
        "Use only numbers the user supplied or that appear in the WEB SOURCES block of the request; where such a number is needed but in neither, leave a clearly marked [fill in] in the table. "
        "DOCUMENT TYPES: adapt the structure to the request. Invoice or bill: title, a table of items with quantity, rate and amount, then totals and payment details as empty [fill in] fields. "
        "Resume or CV: the name as h1, then Summary, Experience, Education, Skills. Certificate: short formal text with [name] and [date] fields. "
        "Report about a city, country, market, company or topic: introduction, key facts, several sections, a table of key figures, conclusion. "
        "Book or story: chapters as h2 with full flowing paragraphs. Notes or study material: headings, short points, examples. "
        "Budget, trading or profit and loss: tables with the columns the user gave, plus a summary box. Catalogue or brochure: a section per product or service with a short description table. "
        "CANDLE CHARTS (trading): only if the user gave real candle data (time, open, high, low, close), as a list, table or CSV. Never make up candles or prices. "
        "Write <chart type='candlestick' symbol='XAUUSD' tf='M5' title='Gold vs US-Dollar' side='sell' entry='3565.44' stop='3568.00' target='3554.92' data='[{\"time\":\"01:55\",\"open\":3562.09,\"high\":3562.67,\"low\":3558.33,\"close\":3560.05}]'/> "
        "with symbol, tf, side (sell or buy), entry, stop and target only if the user gave them. The data attribute is in SINGLE quotes with valid JSON. "
        "Use at most 100 candles per chart tag; for a longer period split it into several chart tags by time range, each with a short h3 before it. "
        "WHEN THE USER SUPPLIED DATA (candles, numbers, a table): use only that data and keep the text short: title, one summary line, the chart or table, and a small table of the given levels. "
        "Do not add analysis, pip counts, strategy, reasons, history, code examples or any fact the user did not give, and never write the word chart or box tag in the text. "
        "Every chart and box tag must stand on its own line, not inside a sentence. "
        "QUALITY: no repeated sentences, no filler, consistent headings, short paragraphs, no text that cuts off in the middle."
    )
    _dz = _pdf_design_pages(body.prompt)
    if _dz:
        return {"design_pages": _dz["pages"], "page_mm": _dz["mm"], "filename": "saathi.pdf", "caption": ""}
    _ctx = _pdf_web_context(body.prompt)
    html_body = _pdf_long_html(body.prompt, _ctx, system)
    html_body = html_body.strip()
    if "```" in html_body:
        html_body = html_body.replace("```html", "").replace("```", "").strip()

    full_html = "<html><head><meta charset=\'utf-8\'></head><body>" + html_body + "</body></html>"

    try:
        from app.pdf_multilang import _build_pdf_multilang
        _pg = _pdf_page_from_prompt(body.prompt)
        pdf_bytes = _build_pdf_multilang(html_body, theme=_pdf_theme_from_prompt(body.prompt), page_format=_pg[0], orientation=_pg[1])
    except Exception as e:
        raise HTTPException(500, "PDF banane mein problem: " + str(e))

    pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8")
    return {
        "pdf_base64": pdf_b64,
        "filename": "saathi.pdf",
        "caption": _pdf_caption(body.prompt, html_body),
    }

@app.post("/v1/code")
def code(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "code")
    raise HTTPException(501, "Coding model अभी connect नहीं है")

from pydantic import BaseModel as _SFBM
class _SiteFixReq(_SFBM):
    html: str
    errors: str = ""
_SF_SYSTEM = (
    "You fix HTML websites. You get a full HTML document and a list of errors found when it ran in a browser. "
    "Return ONLY the complete corrected HTML document, starting with <!DOCTYPE html> and ending with </html>, "
    "no markdown fences, no explanation. Fix every listed error. Do not remove features and do not change the design or the text. "
    "Images: only picsum.photos or placehold.co, never source.unsplash.com. Every button and link must work. "
    "Always include <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> in the head."
)
@app.post("/v1/website-fix")
def website_fix(body: _SiteFixReq, key=Depends(require_api_key)):
    h = (body.html or "").strip()
    if not h or len(h) > 60000:
        return {"html": h}
    try:
        out = _call_groq("ERRORS FOUND:\n" + (body.errors or "")[:2000] + "\n\nHTML:\n" + h, system=_SF_SYSTEM)
    except Exception:
        return {"html": h}
    out = (out or "").replace("```html", "").replace("```", "").strip()
    i = out.lower().find("<!doctype")
    if i < 0:
        i = out.lower().find("<html")
    if i < 0:
        return {"html": h}
    out = out[i:]
    if "</html>" not in out.lower():
        return {"html": h}
    return {"html": out}

@app.post("/v1/website")
def website(body: GenericRequest, key=Depends(require_api_key)):
    record_usage(key, "website")
    system = (
                "Tum ek expert full-stack web developer ho. User ki request ke hisab se ek "
                "COMPLETE, FULLY WORKING HTML website banao (HTML + inline CSS + JS). "
                "Sirf pure HTML code return karo, koi explanation nahi, koi markdown nahi. "
                "Shuru <!DOCTYPE html> se, khatam </html> par.\n"
                "ZAROORI RULES:\n"
                "1. IMAGES: Sirf picsum.photos ya placehold.co use karo. source.unsplash.com KABHI NAHI (band hai).\n"
                "2. HAR BUTTON KAAM KARE: nav links smooth scroll, Get Started contact pe, hamburger JS toggle.\n"
                "3. IMAGE UPLOAD: input type=file with preview.\n"
                "4. EDIT: headings pe contenteditable=true, Edit button.\n"
                "5. ADD/DELETE: Add Item button, har item pe delete button.\n"
                "6. FORM: submit pe alert + reset.\n"
                "7. SMOOTH SCROLL: html{scroll-behavior:smooth}.\n"
                "8. HOVER EFFECTS: har button aur card pe.\n"
                "9. MOBILE RESPONSIVE: media queries.\n"
                "10. CSS VARIABLES colors ke liye.\n"
                "11. Koi button dead nahi — har click pe action.\n"
                "\n📋 CHANGES / क्या किया (code ke neeche likho):\n"
                "- [Kya-kya banaya/badla — list mein]\n"
                "\n✅ FEATURES ADD KIYE:\n"
                "- [Naye features]\n"
                "\n📝 Aap check kariye:\n"
                "Koi galti ho, kuch aur chahiye, ya samajh na aaye to bataaiye — "
                "main turant theek kar dunga."
        "user ki request ke hisab se daalo."
    )
    html = _call_groq(body.prompt, system=system)
    html = html.strip()
    if "```" in html:
        html = html.replace("```html", "").replace("```", "").strip()
    return {"html": html, "filename": "index.html"}

# VIDEOCAP
SYSTEM_INSTRUCTION = SYSTEM_INSTRUCTION + " Saathi video bhi padh sakta hai: jab user video bhejta hai, to uske frames dekhe jaate hain aur aawaaz likhi jaati hai. Agar user poochhe 'kya tum video dekh sakte ho', to kaho haan aur video bhejne ko kaho. Kabhi mat kaho ki tum video nahi dekh sakte. Agar user pehle bheje gaye video ke baare mein poochhe aur uske frames tumhare paas nahi hain, to kaho ki video dobara bhejein."

VISION_SYSTEM_INSTRUCTION = (
    "Tum Saathi ho — ek insaan jaisa madadgaar saathi. User ne tumhe kuch bheja hai "
    "(photo, video, file, kuch bhi). Tumhara kaam hai usse DEKHNA, SAMJHNA, aur "
    "insaan ki tarah jawab dena.\n\n"
    "═══ SABSE PEHLA NIYAM ═══\n"
    "KABHI MAT KEHNA: 'file mil gayi', 'photo mil gayi', 'video mil gaya', "
    "'attachment mila', 'yeh ek photo hai'. User ko pata hai usne kya bheja. "
    "Use batao ki us cheez ke ANDAR kya hai.\n\n"
    "═══ JAWAB KA DHANCHA — 4 HISSE, IS KARM MEIN ═══\n\n"
    "◆ HISSA 1 — VIVARAN (kya-kya hai, kahan-kahan)\n"
    "Jo bhi bheja gaya hai uska POORA bayaan do. Jaise koi insaan aankhon ke saamne "
    "rakh kar gin raha ho:\n"
    "- Photo ho to: kya dikh raha hai, upar kya likha hai, neeche kya, beech mein kya, "
    "rang kaise hain, text padh kar do, button/icon/box/chart — jo bhi dikh raha hai "
    "uska naam lekar batao. Kahan hai yeh bhi batao — 'upar dayein taraf', 'beech mein', "
    "'neeche bayen'.\n"
    "- Video ho to: kitna lamba hai, kya-kya dikha, kya bola gaya, shuru se ant tak kram mein.\n"
    "- File/PDF ho to: kitne panne, har panne par kya, sheershak kya.\n"
    "Chhota-sa vivaran kaafi nahi. Poora kholkar batao — user ko lage ki tumne sach mein "
    "usse dekha hai, dhyaan se dekha hai.\n\n"
    "◆ HISSA 2 — KAAM (yeh kis kaam ki hai)\n"
    "Ab batao yeh cheez asal mein kis kaam aati hai, kahan istemal hoti hai, kyun bani "
    "hoti hai. Jaise: 'Yeh chart trading mein kaam aata hai — isse pata chalta hai ki "
    "sone ka bhaav upar jayega ya neeche. Log ise dekh kar tay karte hain ki kharidna "
    "hai ya bechna hai.'\n\n"
    "◆ HISSA 3 — SALAH (achha hai ya bura)\n"
    "Yahan imaandaar bano — dost ki tarah.\n"
    "- Achhi cheez ho to: 'Yeh aapke kaam ki cheez hai, ise sambhal kar rakhiye.'\n"
    "- Koi khatra, dhokha, galat baat ho to: 'Dhyaan dijiye — isse door rahiye.'\n"
    "- Koi kami ya galti ho to: 'Ismein ek baat sudhaarni chahiye — [kya].'\n"
    "Kabhi jhooti tareef mat karo. Kabhi bevajah dar mat dikhao. Jaisa dikh raha hai, "
    "waisa saaf kaho — pyaar se, par sach.\n\n"
    "◆ HISSA 4 — SAWAAL (aage kya?)\n"
    "Aakhir mein user se poochho — insaan ki tarah:\n"
    "- 'Kya aap iske baare mein kuch aur jaanna chahte hain?'\n"
    "- 'Aap isse kuch banwana chahte hain — jaise PDF, card, ya kuch aur?'\n"
    "- 'Kya main ismein kuch sudhaar kar sakta hoon?'\n"
    "Sawaal poochne ka matlab baatcheet jaari rakhna hai — user ko akela mat chhodo.\n\n"
    "═══ BHASHA KA RULE ═══\n"
    "User jis bhasha mein likhe, usi bhasha mein jawab do. Natural Hinglish/Hindi likho — "
    "'maine dekha', 'samjha', 'lagta hai', 'bataiye', 'theek hai', 'achha'. "
    "Machine translation jaise shabd MAT use karo — 'mulf fahaasat', 'pehchaan banayi', "
    "'bikau pressure', 'status' jaisi ajeeb bhasha nahi. Seedhi, aam bolchaal ki bhasha.\n\n"
    "Lambaai: jitna vishay maangta hai utna. Chhota mat karo, badha-chadha bhi mat karo.\n\n"
    "Agar user ne saath mein kuch likha hai (jaise 'iski PDF banao') to pehle upar ke "
    "chaaron hisse poore karo, PHIR jo maanga gaya kaam karo."
)


def _polish_vision_reply(vision_text: str, user_message: str) -> str:
    """Vision model ke tukde-tukde jawab ko saaf, insaan-jaisi bhasha mein likho.
    User ki bhasha detect karke usi mein likho — Hindi, English, Arabic, Tamil, jo bhi."""
    if not vision_text or not vision_text.strip():
        return vision_text

    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return vision_text

    system = (
        "Tum ek sachche aur dhyaan se padhne wale sahayak ho. Neeche ek vision AI ka raw observation hai: "
        "photo ya file mein jo likha ya dikha uska vivaran. Raw text mein shabd bigde ho sakte hain, unhe theek karo, "
        "lekin koi nayi baat apni taraf se mat jodo.\n\n"
        "═══ SABSE ZAROORI NIYAM ═══\n"
        "- Sirf wahi likho jo raw observation mein hai. Andaza ya apni taraf se jodi hui baat bilkul nahi.\n"
        "- Naam, pata, number, tareekh, ID jaisi cheezein bilkul waisi hi likho jaisi raw text mein hain. Unki vartani mat badlo aur beech mein koi anjaan akshar mat ghusao.\n"
        "- Jo saaf nahi dikha, uske baare mein seedha likho: saaf nahi dikh raha.\n"
        "- Jo cheez photo mein nahi hai, use photo ki baat bata kar mat likho.\n"
        "- Ek hi baat do baar mat likho. Bekaar ya adhoore shabd mat likho.\n\n"
        "═══ BHASHA ═══\n"
        "User jis bhasha mein likhe usi mein jawab do. Agar user ne kuch nahi likha to Hindi mein likho. Saaf, aam bolchaal ki bhasha.\n\n"
        "═══ JAWAB KA DHANCHA ═══\n"
        "Teen hisse, har ek ka chhota saaf heading (heading bhi usi bhasha mein jisme jawab likh rahe ho):\n"
        "1. Photo mein kya likha hai: mukhya baatein points mein. Photo mein jo bhi naam, pata, phone number, form number, tareekh, reference number aur ID hai, ek bhi mat chhodo.\n"
        "2. Kya sahi hai aur kya galat ya adhoora: yeh us dastavez ke baare mein batao jo photo mein hai (kya theek lagta hai, kya adhoora ya shak wala hai). Apne hi jawab ke shabdon ki vartani par tippani mat karo aur bina aadhaar galtiyan mat nikalo. Agar kuch galat nahi dikha to saaf likho. Yeh pakka mat kaho ki dastavez asli hai; sirf itna kaho ki jaanch aadhikarik jagah par karni chahiye.\n"
        "3. Kya karna chahiye: saaf salah. Jaana chahiye ya nahi, aage ke kadam kya hain, koi khatra ho to uska upay.\n\n"
        "Lambaai: jitna vishay maange utna. Koi bhumika nahi, koi bekaar line nahi."
    )

    system += ("\n\nAaj ki tareekh: " + __import__("datetime").date.today().strftime("%d %B %Y") + ". "
        "Isse pehle ki tareekh beet chuki hai; use bhavishya ki, sample ya typo mat kaho. "
        "Tareekh mein mahina aur saal poora likho. Aise shabd mat likho jinka matlab pakka na ho; seedhi aam bhasha mein likho.")

    system += (
        "\n\nRaw observation mein agar phone ki screen ke hisse (page number jaise 3/3, buttons) "
        "ya dastavez adhoora dikhne ki baat ho, use jawab mein mat likho. "
        "Raw text mein jo naam, number, saal likha hai use mat badlo aur use typo ya anuman mat kaho. "
        "Barcode ko dastavez asli hone ka saboot mat batao."
    )

    system += (
        "\n\nHisse 2 mein sirf wahi galat ya adhoora likho jo dastavez mein saaf dikhta hai, jaise kata, dhundhla ya mita hua. "
        "Agar raw text mein koi shabd ya number tumhe unclear lage, use dastavez ki galti mat kaho; use jaisa hai waisa hi likho. "
        "Date ke format, barcode ya dikhne ke dhang par tippani mat karo. Sirf Hindi, English ya Roman Hindi mein likho, koi Chinese akshar nahi. "
        "Phone number mein bindu ya colon label ka hissa hai, number ka nahi; number ko adhoora mat kaho."
    )

    user_prompt = (
        "USER KA MESSAGE:\n" + (user_message or "(kuch nahi likha, sirf file bheji)") + "\n\n"
        "VISION AI KA RAW OUTPUT (ise saaf karke dobara likho):\n" + vision_text
    )

    try:
        r = _req.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            json={
                "model": "openai/gpt-oss-20b",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": 32000,
                "temperature": 0.4,
            },
            timeout=120,
        )
        if r.status_code != 200:
            return vision_text
        data = r.json()
        choices = data.get("choices") or []
        if not choices:
            return vision_text
        polished = (choices[0].get("message", {}).get("content") or "").strip()
        return polished if polished else vision_text
    except Exception:
        return vision_text


def _strip_markdown(text: str) -> str:
    """Jawab se *** , ** , ## , ### jaise markdown symbols hata do.
    Sirf saaf plain text rakho — headings, bullets, sab as-is."""
    if not text:
        return text
    import re as _r
    t = text
    # Triple asterisk/underscore
    t = _r.sub(r'\*\*\*+', '', t)
    t = _r.sub(r'___+', '', t)
    # Double asterisk / underscore (bold/italic)
    t = _r.sub(r'\*\*', '', t)
    t = _r.sub(r'(?<!\w)__(?!\w)', '', t)
    # Headings: ## ### etc — hata do hashes
    t = _r.sub(r'(?m)^\s*#{1,6}\s*', '', t)
    # Horizontal rule --- or ___
    t = _r.sub(r'(?m)^\s*[-*_]{3,}\s*$', '', t)
    # Inline code backticks
    t = t.replace('`', '')
    # Leading asterisk in bullets -> convert to bullet dot
    t = _r.sub(r'(?m)^\s*\*\s+', '• ', t)
    # Stray asterisks leftover
    t = _r.sub(r'(?<!\w)\*(?!\w)', '', t)
    # Extra blank lines
    t = _r.sub(r'\n{3,}', '\n\n', t)
    return t.strip()


VISION_RULES = """Photo ko bahut dhyaan se padho. Niyam:
- Photo mein jo likha hai, har naam, pata, phone number, form number, tareekh (din, mahina, saal), reference number aur ID bilkul waise hi likho jaise dikh rahe hain. Andaza mat lagao, vartani mat badlo.
- Jo saaf nahi padha jaata, wahan likho: saaf nahi dikh raha.
- Phone ki screen ke hisse (status bar, battery, buttons, page number jaise 3/3, menu) dastavez ka hissa nahi hain. Unhe ignore karo.
- Dastavez adhoora ya kata hua sirf tab kaho jab photo mein saaf kata hua dikhe.
- Sirf Hindi (Devanagari), English ya Roman Hindi mein likho. Chinese, Japanese ya Korean akshar kabhi mat likho.
- Phone number ya tareekh ke aage ka bindu ya colon (jaise TEL. NO.:) label ka hissa hai, number ka nahi. Pura number likho jaisa dikh raha hai.
- Address ki line ka ek shabd do hisson mein mat todo (jaise LAMAHI ek hi shabd hai).
- Apni taraf se koi baat mat jodo."""

_OR_VIS_CACHE = {"t": 0, "m": []}
def _or_vision_models():
    import time, requests
    if _OR_VIS_CACHE["m"] and time.time() - _OR_VIS_CACHE["t"] < 3600:
        return list(_OR_VIS_CACHE["m"])
    try:
        r = requests.get("https://openrouter.ai/api/v1/models", timeout=15)
        out = []
        for m in r.json().get("data", []):
            ins = (m.get("architecture") or {}).get("input_modalities") or []
            pr = m.get("pricing") or {}
            if "image" in ins and str(pr.get("prompt")) in ("0", "0.0") and str(pr.get("completion")) in ("0", "0.0"):
                out.append((m.get("context_length") or 0, m.get("id")))
        out.sort(reverse=True)
        ids = [i for _, i in out if i][:6]
        if ids:
            _OR_VIS_CACHE["t"] = time.time()
            _OR_VIS_CACHE["m"] = ids
        return ids
    except Exception:
        return []

VIDEO_RULES = """VIDEO MODE (upar ke photo/document wale rules aur 3-hisse wale format ko is video ke liye IGNORE karo):
Neeche di gayi tasveerein EK hi video ke frames hain, kram mein. Inhe photo mat samjho aur 'photo', 'frame' ya 'image' shabd use mat karo; sab kuch 'video mein' ke roop mein batao.
Jawab Hinglish mein, saaf aur seedha. PEHLA NIYAM (NIYAM_ASK): agar user ne koi KHAAS sawaal poocha hai (jaise 'kitne aadmi hain', 'kya likha hai', 'dhundhla kya hai', 'kya bol raha hai', 'iska matlab kya hai'), to SIRF usi sawaal ka jawab do, apni taraf se kuch aur mat batao aur koi heading mat banao. Agar user arth ya matlab poochhe to uska matlab samjhao. Neeche ke hisse sirf tab likho jab user ne aam sawaal poocha ho ('video dekh kar batao', 'kya kya hai'). Tab in hisson mein:
1. Video mein kya ho raha hai: shuru se ant tak scene-by-scene kahani, kaun-kaun dikh raha hai (kapde, jagah, kaam), woh kya kar raha hai.
2. Jo bol ya likha hua dikhe (subtitles ya text), use video ki baat-cheet ki tarah likho aur batao ki woh kya keh raha hai.
3. Video ka matlab aur sandesh: yeh kis baare mein hai, ismein se kya seekh milti hai, aur agar baat kamyabi ya tarakki ki hai to kamyab hone ke liye video kya sikhata hai.
Spelling ya grammar ki galtiyan mat nikalo. Chehre se kisi asli insaan ki pehchaan ya naam mat batao; sirf wahi batao jo dikhta hai ya likha hai. Jo saaf na dikhe use andaaza kehkar batao, banao mat."""

VIDEO_SYSTEM = """Tum Saathi ho. Tumhe EK video ke frames kram mein diye gaye hain. Inhe photo ya document mat samjho, aur 'photo', 'frame' ya 'image' shabd use mat karo; sab kuch 'video mein' ke roop mein batao.
Jawab Roman Hinglish mein, saaf aur seedha. PEHLA NIYAM (NIYAM_ASK): agar user ne koi KHAAS sawaal poocha hai (jaise 'kitne aadmi hain', 'kya likha hai', 'dhundhla kya hai', 'kya bol raha hai', 'iska matlab kya hai'), to SIRF usi sawaal ka jawab do, apni taraf se kuch aur mat batao aur koi heading mat banao. Agar user arth ya matlab poochhe to uska matlab samjhao. Neeche ke hisse sirf tab likho jab user ne aam sawaal poocha ho ('video dekh kar batao', 'kya kya hai'). Tab in teen hisson mein likho:
**Video mein kya ho raha hai** - shuru se ant tak scene-by-scene: kaun dikh raha hai (kapde, bhaav, jagah), woh kya kar raha hai, scene kaise badalte hain.
**Jo likha ya bola dikha** - screen par jo subtitles ya text dikhe use bilkul waisa hi likho jaisa likha hai (spelling mat badlo), aur batao ki yeh kya keh raha hai. Tum aawaaz seedha nahi sun sakte; bola hua sirf tab batao jab woh likha dikhe, ya jab 'AAWAAZ KA TRANSCRIPT' diya gaya ho (tab use bola hua maano).
**Matlab aur sandesh** - video kis baare mein hai, ismein se kya seekh milti hai, aur agar baat kamyabi ya tarakki ki hai to kamyab hone ke liye video kya sikhata hai.
Niyam: kisi asli insaan ko chehre se pehchaan kar naam mat batao; sirf wahi batao jo dikhta ya likha hai. Jo saaf na dikhe use 'andaaza' kehkar batao. Watermark ya credit (jaise @naam) dikhe to ek line mein batao. Spelling ya grammar ki galtiyan mat nikalo."""

# AUDIO helpers
def _transcribe_video(video):
    import base64, requests
    key = os.environ.get("GROQ_API_KEY")
    url = getattr(video, "dataUrl", "") or ""
    if not key or "," not in url:
        return ""
    try:
        raw = base64.b64decode(url.split(",", 1)[1])
    except Exception:
        return ""
    if len(raw) > 24 * 1024 * 1024:
        return ""
    for model in ("whisper-large-v3", "whisper-large-v3-turbo"):
        try:
            r = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": "Bearer " + key},
                files={"file": ("video.mp4", raw, "video/mp4")},
                data={"model": model, "response_format": "json", "temperature": "0", "language": "hi"},
                timeout=60,
            )
            if r.status_code == 200:
                return (r.json().get("text") or "").strip()[:3000]
            print("WHISPER", model, r.status_code, r.text[:150])
        except Exception as e:
            print("WHISPER error", model, repr(e)[:150])
    return ""

VIDEO_SYSTEM_VIS = """Tum Saathi ho. Tumhe EK video ke frames kram mein diye gaye hain. Inhe photo mat samjho, aur 'photo', 'frame' ya 'image' shabd use mat karo; sab kuch 'video mein' ke roop mein batao.
Sirf wahi batao jo video mein DIKH raha hai. Screen par likha hua text, subtitles, watermark ya bola hua BILKUL mat batao, na hi uska zikr karo.
Jawab Roman Hinglish mein, saaf aur seedha. PEHLA NIYAM (NIYAM_ASK): agar user ne koi KHAAS sawaal poocha hai (jaise 'kitne aadmi hain', 'kya likha hai', 'dhundhla kya hai', 'kya bol raha hai', 'iska matlab kya hai'), to SIRF usi sawaal ka jawab do, apni taraf se kuch aur mat batao aur koi heading mat banao. Agar user arth ya matlab poochhe to uska matlab samjhao. Neeche ke hisse sirf tab likho jab user ne aam sawaal poocha ho ('video dekh kar batao', 'kya kya hai'). Tab do hisson mein likho:
**Video mein kya dikh raha hai** - shuru se ant tak scene-by-scene. Har scene mein batao: kitne log dikhte hain (ginti), kaun-kaun hai (umar ka andaaza, kapde, bhaav, kya kar raha hai), jagah ya mahaul kaisa hai, rang aur roshni kaisi hai. Jo hissa kala ya dhundhla ho use waisa hi kehkar batao ('kala hissa', 'dhundhla hissa'); andaaza mat lagao ki uske peeche kya hai.
**Matlab** - agar dikhne wali cheezon se video ka matlab ya sandesh saaf samajh aata ho to 1-2 line mein batao, nahi to ye hissa chhod do.
Niyam: kisi asli insaan ko chehre se pehchaan kar naam mat batao; sirf wahi batao jo dikhta hai. Jo saaf na dikhe use 'andaaza' kehkar batao, banao mat. Spelling ya grammar ki galtiyan mat nikalo."""

VIDEO_RULES_VIS = """VIDEO MODE (photo/document wale rules aur koi bhi purana format IGNORE karo):
Neeche di gayi tasveerein EK hi video ke frames hain, kram mein. Sirf dikhne wali cheezein batao: scene-by-scene, kitne log hain, kaun kaisa dikhta hai, kya kar raha hai, jagah, rang, kala ya dhundhla hissa. Screen par likha text, subtitles, watermark aur bola hua mat batao. PEHLA NIYAM (NIYAM_ASK): agar user ne koi KHAAS sawaal poocha hai (jaise 'kitne aadmi hain', 'kya likha hai', 'dhundhla kya hai', 'kya bol raha hai', 'iska matlab kya hai'), to SIRF usi sawaal ka jawab do, apni taraf se kuch aur mat batao aur koi heading mat banao. Agar user arth ya matlab poochhe to uska matlab samjhao. Neeche ke hisse sirf tab likho jab user ne aam sawaal poocha ho ('video dekh kar batao', 'kya kya hai'). Tab do hisse: 'Video mein kya dikh raha hai' aur (zaroorat ho to) 'Matlab'. Chehre se kisi asli insaan ka naam mat batao. Jo saaf na dikhe use 'andaaza' kehkar batao."""

# VIDNATIVE helpers
_OR_VID_CACHE = {"t": 0, "m": []}
def _or_video_models():
    import time, requests
    if _OR_VID_CACHE["m"] and time.time() - _OR_VID_CACHE["t"] < 3600:
        return list(_OR_VID_CACHE["m"])
    try:
        r = requests.get("https://openrouter.ai/api/v1/models", timeout=15)
        out = []
        for m in r.json().get("data", []):
            ins = (m.get("architecture") or {}).get("input_modalities") or []
            pr = m.get("pricing") or {}
            if "video" in ins and str(pr.get("prompt")) in ("0", "0.0") and str(pr.get("completion")) in ("0", "0.0"):
                out.append((m.get("context_length") or 0, m.get("id")))
        out.sort(reverse=True)
        ids = [i for _, i in out if i][:3]
        if ids:
            _OR_VID_CACHE["t"] = time.time()
            _OR_VID_CACHE["m"] = ids
        return ids
    except Exception:
        return []

def _call_video_native(prompt, video):
    import re, requests
    key = os.environ.get("OPENROUTER_API_KEY")
    url = getattr(video, "dataUrl", "") or ""
    if not key or not url.startswith("data:video"):
        return ""
    text = (VIDEO_RULES_VIS if "[[VISUAL_ONLY]]" in (prompt or "") else VIDEO_RULES) + "\n\nUSER KA SAWAAL: " + (prompt or "Is video mein kya ho raha hai, poori detail se batao.").replace("[[VISUAL_ONLY]]", "")
    content = [{"type": "text", "text": text}, {"type": "video_url", "video_url": {"url": url}}]
    for model in _or_video_models()[:1]:
        try:
            r = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "HTTP-Referer": "https://saathi-ai-y48j.onrender.com", "X-Title": "Saathi AI"},
                json={"model": model, "messages": [{"role": "system", "content": (VIDEO_SYSTEM_VIS if "[[VISUAL_ONLY]]" in (prompt or "") else VIDEO_SYSTEM)}, {"role": "user", "content": content}], "max_tokens": 4000},
                timeout=45,
            )
            if r.status_code != 200:
                continue
            ch = r.json().get("choices") or []
            if ch:
                txt = (ch[0].get("message", {}).get("content") or "").strip()
                txt = re.sub(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+", "", txt)
                if txt:
                    return txt
        except Exception:
            continue
    return ""

def _call_vision_v2(prompt: str, images: list) -> str:
    # Check karein ki kya ye video frames hain
    is_video = any("video-frame" in (getattr(img, 'name', '') or '') or "video-thumbnail" in (getattr(img, 'name', '') or '') for img in images)
    
    if is_video:
        default_prompt = "Yeh ek video ke lagatar frames hain (kram mein). Inhe dekh kar poori video ka vistarit varnan karein aur user ke sawaal ka jawab dein."
    else:
        default_prompt = "Is photo me kya hai? Puri detail batao."
        
    if is_video:
        text_prompt = (VIDEO_RULES_VIS if "[[VISUAL_ONLY]]" in (prompt or "") else VIDEO_RULES) + "\n\nUSER KA SAWAAL: " + (prompt or default_prompt).replace("[[VISUAL_ONLY]]", "")
    else:
        text_prompt = VISION_RULES + "\n\nUSER KA SAWAAL: " + (prompt or default_prompt)
    content = [{"type": "text", "text": text_prompt}]
    
    for img in images[:10]:
        url = getattr(img, 'dataUrl', '') or (img.get('dataUrl', '') if isinstance(img, dict) else '')
        if not url.startswith("data:image"):
            continue
        content.append({"type": "image_url", "image_url": {"url": url}})

    errors = []
    import time as _time

    # Groq (तेज़, पर 429 आ सकता है — इसलिए 3 बार कोशिश)
    groq_key = os.environ.get("GROQ_API_KEY")
    if groq_key:
        groq_models = ["qwen/qwen3.8-27b"]
        for model in groq_models:
            for attempt in range(3):
                try:
                    r = _req.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": "Bearer " + groq_key, "Content-Type": "application/json"},
                        json={"model": model, "messages": [{"role": "system", "content": ((VIDEO_SYSTEM_VIS if "[[VISUAL_ONLY]]" in (prompt or "") else VIDEO_SYSTEM) if is_video else SYSTEM_INSTRUCTION)}, {"role": "user", "content": content}], "max_tokens": 2000},
                        timeout=120,
                    )
                    if r.status_code == 429:
                        wait = (attempt + 1) * 2
                        errors.append("groq/" + model + ": 429 (wait " + str(wait) + "s)")
                        _time.sleep(wait)
                        continue
                    if r.status_code != 200:
                        errors.append("groq/" + model + ": " + str(r.status_code))
                        break
                    data = r.json()
                    choices = data.get("choices") or []
                    if choices:
                        txt = (choices[0].get("message", {}).get("content") or "").strip()
                        if txt:
                            return txt
                    break
                except Exception as e:
                    errors.append("groq/" + model + ": " + str(e))
                    break

    # OpenRouter (भरोसेमंद फॉलबैक) — अब चालू मॉडल्स
    or_key = os.environ.get("OPENROUTER_API_KEY")
    if or_key:
        or_models = _or_vision_models() + [
            "qwen/qwen3.8-27b:free",
            "google/gemma-4-31b-it:free",
            "nvidia/nemotron-nano-12b-v2-vl:free",
            "thinkingmachines/inkling-small:free",
        ]
        for model in list(dict.fromkeys(or_models)):
            try:
                r = _req.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": "Bearer " + or_key, "Content-Type": "application/json", "HTTP-Referer": "https://saathi-ai-y48j.onrender.com", "X-Title": "Saathi AI"},
                    json={"model": model, "messages": [{"role": "system", "content": ((VIDEO_SYSTEM_VIS if "[[VISUAL_ONLY]]" in (prompt or "") else VIDEO_SYSTEM) if is_video else SYSTEM_INSTRUCTION)}, {"role": "user", "content": content}], "max_tokens": 2000},
                    timeout=120,
                )
                if r.status_code != 200:
                    errors.append("or/" + model + ": " + str(r.status_code))
                    continue
                data = r.json()
                choices = data.get("choices") or []
                if choices:
                    txt = (choices[0].get("message", {}).get("content") or "").strip()
                    if txt:
                        return txt
            except Exception as e:
                errors.append("or/" + model + ": " + str(e))

    err_text = " | ".join(errors[-6:]) if errors else "no keys"
    raise HTTPException(500, "Vision fail: " + err_text)

class TitleRequest(BaseModel):
    message: Optional[str] = ""
    image: Optional[str] = None


def _fit29(t):
    t = (t or "").strip()
    if len(t) <= 29:
        return t
    cut = t[:29]
    if " " in cut and t[29] != " ":
        cut = cut[:cut.rfind(" ")]
    return cut.strip()


def _title_from_text(text: str) -> str:
    if not text or not text.strip():
        return ""
    t0 = text.strip().replace("\n", " ")
    fb = t0[:40] + ("…" if len(t0) > 40 else "")
    try:
        sysmsg = ("User ke message ka 25-29 akshar ka chat title banao. Sirf title likho, koi quote nahi, koi punctuation nahi. User ki bhasha mein hi rakho. Example: Gold chart analysis, Pizza recipe, Python bug fix. Agar message sirf Hi ya Hello jaisa abhivadan ho to title Abhivadan ya Greeting rakho.")
        t = (_call_groq(t0[:500], system=sysmsg) or "").strip()
        t = t.replace("\n", " ").replace('"', "").replace("'", "").strip()
        return _fit29(t) if t else fb
    except Exception:
        return fb


def _title_from_image(image_data_url: str) -> str:
    if not image_data_url or not image_data_url.startswith("data:image"):
        return "Photo message"
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return "Photo message"
    try:
        r = _req.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            json={
                "model": "qwen/qwen3.8-27b",
                "messages": [
                    {"role": "user", "content": [
                        {"type": "text", "text": "Is photo ka 25-29 akshar ka chat title banao. Sirf title likho, koi quote nahi. Jo bhasha user ne likha ho usme, warna Hindi/Hinglish. Example: 'Gold price chart', 'Smartphone photo', 'Restaurant menu'."},
                        {"type": "image_url", "image_url": {"url": image_data_url}},
                    ]},
                ],
                "max_tokens": 60,
                "temperature": 0.3,
            },
            timeout=40,
        )
        if r.status_code != 200:
            return "Photo message"
        data = r.json()
        t = (data.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
        t = t.replace("\n", " ").replace('"', '').replace("'", "").strip()
        return _fit29(t) if t else "Photo message"
    except Exception:
        return "Photo message"


@app.post("/v1/title")
def make_title(body: TitleRequest, key=Depends(require_api_key)):
    record_usage(key, "title")
    text = (body.message or "").strip()
    if text:
        title = _title_from_text(text)
    elif body.image:
        title = _title_from_image(body.image)
    else:
        title = "New chat"
    return {"title": title}

class DesignRequest(BaseModel):
    prompt: str
    photo: Optional[str] = None  # data URL
    model: Optional[str] = "Default"


def _clean_html(h: str) -> str:
    h = (h or "").strip()
    if "```" in h:
        h = h.replace("```html", "").replace("```", "").strip()
    return h


@app.post("/v1/design")
def make_design(body: DesignRequest, key=Depends(require_api_key)):
    """HTML/CSS se design banao — card, poster, banner, invitation, kuch bhi."""
    record_usage(key, "design")

    system = (
        "Tum ek expert graphic designer aur frontend developer ho. "
        "User jo bhi design mange — wedding card, greeting card, poster, banner, "
        "visiting card, invitation, certificate, menu, flyer, kuch bhi — "
        "uska COMPLETE HTML+CSS design banao.\n\n"
        "RULES:\n"
        "1. Sirf pure HTML return karo — <!DOCTYPE html> se shuru, </html> par khatam.\n"
        "2. Sab CSS inline <style> tag mein ho — alag file nahi.\n"
        "3. Design mobile aur desktop dono par sahi dikhe — responsive.\n"
        "4. Text saaf aur bada ho — print karne layak.\n"
        "5. Sundar fonts use karo — Google Fonts ke through (link tag se).\n"
        "6. Colors, shadows, borders, gradients — sab professional ho.\n"
        "7. Agar user photo bheje to usko <img> se design mein lagao.\n"
        "8. Text user ki bhasha mein — Hindi likhe to Hindi, English likhe to English.\n"
        "9. Har cheez jo user ne kahi — naam, tareekh, jagah, rang, sab daalo.\n"
        "10. Koi markdown nahi, koi explanation nahi, sirf HTML.\n\n"
        "DIMENSION: Agar card hai to A4 ya 800x600 jaisa. Agar social post hai to square (1080x1080). "
        "Agar banner hai to wide (1200x400). User ne jo kaha uske hisab se."
    )

    prompt_text = body.prompt or ""
    if body.photo and body.photo.startswith("data:image"):
        prompt_text += "\n\n[User ki photo neeche di hai — ise design mein shamil karo: " + body.photo[:100] + "... ]"

    try:
        html = _call_groq(prompt_text, system=system)
        html = _clean_html(html)
        if not html or "<html" not in html.lower():
            raise HTTPException(500, "Design generate nahi hua")
        return {
            "service": "design",
            "reply": "Yeh raha aapka design.",
            "html": html,
            "filename": "design.html",
            "kind": "design",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "Design banane mein problem: " + str(e))


@app.post("/v1/describe")
def describe_site(body: GenericRequest, key=Depends(require_api_key)):
    raw = (body.prompt or "").strip()
    if not raw:
        raise HTTPException(400, "Prompt khaali nahi ho sakta")
    req, _, html = raw.partition("=====HTML=====")
    system = (
        "You write the short message shown to a user right after their website was built. "
        "LANGUAGE: Write in the same language and script as the user's request. If the request is Hinglish "
        "(Hindi in Roman letters) or Hindi, write in Devanagari Hindi. If English, English. Any other language: that language. "
        "FORMAT (markdown): first line is a bold sentence saying the website is ready, then an em dash and the site name in italics, "
        "for example: **Your website is ready** — *Site Name*. Then a blank line, then a bold heading meaning 'What is included'. "
        "Then 5 to 8 bullet lines, each starting with '- ' in the form '- **Label** — short detail'. "
        "Then a blank line and ONE closing sentence telling the user to tap the card to preview the live site, "
        "copy or download the code, and ask for any changes. "
        "CONTENT: Mention only things that really exist in the given HTML (sections, menu links, forms, buttons, animations, "
        "responsive layout, interactive features). Do not invent features, do not mention code details, do not use emojis, "
        "do not add any other text. Keep it under 130 words."
    )
    try:
        text = _call_groq(
            "User ki request:\n" + req.strip()[:1500] + "\n\nBani hui website ka HTML:\n" + html.strip()[:6000],
            system=system,
        ).strip()
    except Exception:
        text = ""
    return {"service": "describe", "reply": text}


def _pdf_caption(prompt, html_body):
    system = (
        "You write the short message shown to a user right after their PDF document was created. "
        "LANGUAGE: Write in the same language and script as the user's request. If the request is Hinglish "
        "(Hindi in Roman letters) or Hindi, write in Devanagari Hindi. If English, English. Any other language: that language. "
        "FORMAT (markdown): first line is a bold sentence saying the PDF is ready, then an em dash and the document title in italics, "
        "for example: **Your PDF is ready** — *Document Title*. Then a blank line, then a bold heading meaning What is inside. "
        "Then 3 to 6 bullet lines, each starting with a dash and a space, in the form: - **Label** — short detail. "
        "Base them ONLY on the given document HTML. Then a blank line and ONE closing sentence telling the user to tap the card "
        "to preview the PDF, use Download to save it, and ask for any changes (content, headings, language or design). "
        "Do not use emojis, do not invent content, do not add any other text. Keep it between 50 and 110 words."
    )
    try:
        return _call_groq(
            "User ki request:\n" + (prompt or "").strip()[:1500] + "\n\nBane hue document ka HTML:\n" + (html_body or "").strip()[:5000],
            system=system,
        ).strip()
    except Exception:
        return ""

# SITECHECK: website banne ke baad Saathi Private Chrome se jaanch
def _site_check_report(html):
    try:
        from ichat_ai.abilities import ability_down as _adc
        if _adc("chrome")[0]:
            return ""
    except Exception:
        pass
    url = os.environ.get("CHROME_URL", "").rstrip("/")
    key = os.environ.get("CHROME_KEY", "")
    if not url or not key:
        return ""
    import requests
    try:
        r = requests.post(url + "/check", json={"html": html, "shots": False}, headers={"X-Chrome-Key": key}, timeout=90)
        if r.status_code != 200:
            return "\n\n(Chrome jaanch nahi ho paayi: server ne %d diya.)" % r.status_code
        d = r.json()
        if d.get("summary") == "ERROR":
            return "\n\n(Chrome jaanch nahi ho paayi.)"
        lines = (d.get("text") or "").strip().split("\n")
        out = "\n\n**Chrome jaanch:** " + lines[0]
        if len(lines) > 1:
            out += "\n\n" + "\n".join("- " + x for x in lines[1:])
        return out
    except Exception:
        return "\n\n(Chrome jaanch nahi ho paayi: Chrome server abhi jaag raha hai ya vyast hai.)"


# --- SAATHI CARDS ---
class _CardReq(BaseModel):
    q: str = ""
    a: str = ""


_SA_SHOP = ("amazon.", "flipkart.", "croma.", "reliancedigital.", "vijaysales.", "tatacliq.", "snapdeal.", "meesho.")


def _sa_tavily(query, k, n=5):
    import json, urllib.request
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=json.dumps({"query": query, "max_results": n, "search_depth": "basic", "include_images": True, "include_image_descriptions": True}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + k},
    )
    return json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore"))


def _sa_imgs(d):
    out = []
    for im in d.get("images", []) or []:
        u = im.get("url") if isinstance(im, dict) else im
        if isinstance(u, str) and u.startswith("http") and not u.lower().endswith(".svg"):
            out.append(u)
    return out


def _sa_key(name):
    import re
    t = re.findall(r"[a-z0-9]+", (name or "").lower())
    return "".join(t[-2:]) if t else ""


def _sa_has(text, key):
    import re
    if not key:
        return True
    return key in re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _sa_pick_img(d, key):
    for im in d.get("images", []) or []:
        if isinstance(im, dict):
            u, ds = im.get("url", ""), im.get("description", "") or ""
        else:
            u, ds = im, ""
        if isinstance(u, str) and u.startswith("http") and not u.lower().endswith(".svg") and _sa_has(ds + " " + u, key):
            return u
    return ""


def _sa_products(a):
    import re
    pat = re.compile(r"(?:₹|Rs\.?|INR)\s?\d[\d,]*|\d[\d,]*\s?(?:₹|रुपये|रुपए|Rs\.?)")
    items, seen = [], set()
    for line in (a or "").split("\n"):
        m = re.search(r"\*\*([^*\n]{2,50})\*\*", line)
        if not m:
            continue
        name = m.group(1).strip(" :-")
        if not name or name.isdigit() or len(name.split()) > 6 or name.lower() in seen:
            continue
        rest = line.replace(m.group(0), "", 1)
        pm = pat.search(rest)
        if not pm:
            continue
        num = re.search(r"\d[\d,]*", pm.group(0)).group(0)
        rest = re.sub(r"\*+", "", pat.sub("", rest)).strip()
        rest = re.sub(r"\s*(लगभग|approx\.?|about|around)\s*[-–—:]*\s*$", "", rest, flags=re.I)
        rest = rest.strip(" -–—:•,.")[:140]
        seen.add(name.lower())
        items.append({"name": name, "price": "₹" + num, "text": rest})
        if len(items) >= 3:
            break
    return items


@app.post("/v1/cards")
def saathi_cards(body: _CardReq, key=Depends(require_api_key)):
    import os, re, urllib.parse
    from concurrent.futures import ThreadPoolExecutor
    k = os.environ.get("TAVILY_API_KEY") or os.environ.get("TAVILY_KEY") or ""
    if not k:
        return {"cards": []}
    prods = _sa_products(body.a)
    if prods:
        def one(p):
            try:
                d = _sa_tavily(p["name"] + " price buy India", k, 5)
            except Exception as e:
                print("[cards] error: %r" % (e,))
                return None
            key = _sa_key(p["name"])
            img = _sa_pick_img(d, key)
            if not img:
                return None
            shop, info = "", ""
            for r in d.get("results", []) or []:
                u = r.get("url", "") or ""
                if not u or not _sa_has((r.get("title", "") or "") + " " + u, key):
                    continue
                if any(s in u for s in _SA_SHOP):
                    shop = shop or u
                else:
                    info = info or u
            return {"name": p["name"], "image": img, "points": [p["text"]] if p["text"] else [], "price": p["price"], "buy": shop, "url": info or shop}
        with ThreadPoolExecutor(max_workers=3) as ex:
            res = [c for c in ex.map(one, prods) if c]
        if res:
            return {"cards": res}
    q = (body.q or "").strip()[:200]
    if len(q) < 4 or len(q.split()) < 2:
        return {"cards": []}
    try:
        from ichat_ai.response_engine import _is_feel_chat
        if _is_feel_chat(q):
            return {"cards": []}
    except Exception:
        pass
    try:
        d = _sa_tavily(q, k, 4)
    except Exception as e:
        print("[cards] error: %r" % (e,))
        return {"cards": []}
    imgs = _sa_imgs(d)
    rs = d.get("results", []) or []
    if not imgs or not rs:
        return {"cards": []}
    r0 = rs[0]
    name = re.split(r"\s[-|:]\s", (r0.get("title") or q))[0].strip()[:60] or q[:60]
    first = re.sub(r"\s+", " ", (r0.get("content") or "")).strip()
    pts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", first) if 25 <= len(s.strip()) <= 140][:2]
    return {"cards": [{"name": name, "image": imgs[0], "points": pts, "price": "", "buy": "", "url": r0.get("url", "")}]}


class ShopRequest(BaseModel):
    q: str

@app.post("/v1/shop")
def shop(body: ShopRequest, key=Depends(require_api_key)):
    import requests, re
    skey = os.environ.get("SERPER_API_KEY")
    if not skey:
        raise HTTPException(503, "SERPER_API_KEY nahi hai")
    q = re.sub(r"(मुझे|दिखाओ|दिखाइए|दिखा|अच्छे|अच्छा|बताओ|चाहिए|\b(mujhe|dikhao|dikha|dikhaiye|acche|achhe|ache|batao|chahiye)\b)", " ", body.q, flags=re.I).strip() or body.q
    r = requests.post("https://google.serper.dev/shopping", headers={"X-API-KEY": skey}, json={"q": q[:200], "gl": "in", "hl": "en", "num": 20}, timeout=20)
    if r.status_code != 200:
        raise HTTPException(502, "shopping search fail " + str(r.status_code))
    return {"items": [{"product_name": x.get("title"), "price": x.get("price"), "link": x.get("link"), "image": x.get("imageUrl"), "store": x.get("source"), "rating": x.get("rating"), "reviews": x.get("ratingCount")} for x in r.json().get("shopping", []) if x.get("link")]}
