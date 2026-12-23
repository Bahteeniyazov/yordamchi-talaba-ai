"""Sozlamalar, narxlar va dizaynlar. Narxni o'zgartirish uchun shu faylni tahrirlang."""
import os
from pathlib import Path

PAPKA = Path(__file__).parent
_env = PAPKA / ".env"
if _env.exists():
    for q in _env.read_text(encoding="utf-8-sig").splitlines():
        if "=" in q and not q.lstrip().startswith("#"):
            k, v = q.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))

NOM = "Yordamchi talaba AI"
GEMINI_KEY = os.getenv("GEMINI_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
# zaxira AI'lar: kaliti yozilgani ishlaydi, yuqoridan pastga navbat bilan
DEEPSEEK_KEY = os.getenv("DEEPSEEK_KEY", "")
KIMI_KEY = os.getenv("KIMI_KEY", "")
GROQ_KEY = os.getenv("GROQ_KEY", "")
MISTRAL_KEY = os.getenv("MISTRAL_KEY", "")
HF_KEY = os.getenv("HF_KEY", "")
ZAXIRA = {
    "DeepSeek": dict(url="https://api.deepseek.com/chat/completions", model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), kalit=DEEPSEEK_KEY, rasm=True,
                     tez={"thinking": {"type": "disabled"}}, puxta={"thinking": {"type": "enabled"}}),
    "Kimi": dict(url="https://api.moonshot.ai/v1/chat/completions", model=os.getenv("KIMI_MODEL", "kimi-k3.2-flash"), kalit=KIMI_KEY, rasm=True,
                 tez={"reasoning_effort": "low"}, puxta={"reasoning_effort": "high"}),
    "Groq": dict(url="https://api.groq.com/openai/v1/chat/completions", model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), kalit=GROQ_KEY, rasm=False,
                 tez={"reasoning_effort": "low"}, puxta={"reasoning_effort": "medium"}),
    "Mistral": dict(url="https://api.mistral.ai/v1/chat/completions", model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"), kalit=MISTRAL_KEY, rasm=True, tez={}, puxta={}),
    "Hugging Face": dict(url="https://router.huggingface.co/v1/chat/completions", model=os.getenv("HF_MODEL", "openai/gpt-oss-120b"), kalit=HF_KEY, rasm=False, tez={}, puxta={}),
}
ADMIN_LOGIN = os.getenv("ADMIN_LOGIN", "").lower()
ADMIN_PAROL = os.getenv("ADMIN_PAROL", "")
PEXELS_KEY = os.getenv("PEXELS_KEY", "")   # ixtiyoriy: slayd rasmlari uchun
TG_TOKEN = os.getenv("TG_TOKEN", "")       # ixtiyoriy: Telegram bot
SAYT = os.getenv("SAYT", "").rstrip("/")     # saytning https manzili, bot tugmasi uchun
KARTA = os.getenv("KARTA", "")          # balans to'ldirish sahifasida ko'rinadi
ALOQA = os.getenv("ALOQA", "")          # masalan @username
HTTPS = os.getenv("HTTPS", "0") == "1"  # sayt https orqali ochilsa 1
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
MALUMOT = Path(os.getenv("MALUMOT", str(PAPKA / "malumot")))   # baza va tayyor fayllar

BEPUL = os.getenv("BEPUL", "1") == "1"  # boshlang'ich holat; keyin botda /bepul va /pullik bilan almashtiriladi
KUNLIK = 5              # bepul rejimda bir odamga 24 soatda nechta ish
KUNLIK_KURS = 1         # shundan nechtasi kurs ishi

SOVGA = 2000            # yangi foydalanuvchiga sovg'a, so'm
TAKLIF = 1000           # taklif qilingan do'st birinchi marta balans to'ldirsa, taklif qilganga beriladi
KUCHLI = 1.5            # "Kuchli" tarif narxi standartdan necha barobar
# botda to'lov: (Telegram Stars, balansga tushadigan so'm)
STARS = [(25, 4000), (50, 8000), (100, 16000), (250, 40000)]
JAVOB_NARX = 1000       # botda "Testga javob" xizmati
SAQLASH_KUN = 30        # tayyor fayllar necha kun turadi

# hajm: nomi -> (so'z, slayd yoki savol soni, narxi so'mda)
TURLAR = {
    "slayd":    dict(nom="Slayd", hajm={"6 slayd": (6, 1990), "8 slayd": (8, 2990), "12 slayd": (12, 4490), "18 slayd": (18, 6490)}),
    "mustaqil": dict(nom="Mustaqil ish", hajm={"5-7 bet": (1700, 3990), "10-12 bet": (3200, 5990)}),
    "referat":  dict(nom="Referat", hajm={"8-10 bet": (2500, 4990), "15-18 bet": (4700, 7990)}),
    "kurs":     dict(nom="Kurs ishi", hajm={"20-25 bet": (6500, 14990), "30-35 bet": (9500, 19990)}),
    "maqola":   dict(nom="Maqola", hajm={"4-6 bet": (1600, 5990), "8-10 bet": (2900, 8990)}),
    "ilmiy":    dict(nom="Ilmiy tezis", hajm={"3-4 bet": (1000, 4990), "6-8 bet": (2200, 6990)}),
    "loyiha":   dict(nom="Loyiha ishi", hajm={"4-6 bet": (1400, 3990), "8-10 bet": (2600, 5990)}),
    "dars":     dict(nom="Dars ishlanmasi", hajm={"45 daqiqa": (45, 2990), "80 daqiqa": (80, 3990)}),
    "test":     dict(nom="Test", hajm={"10 savol": (10, 2000), "20 savol": (20, 3000), "30 savol": (30, 4000)}),
    "krossvord": dict(nom="Krossvord", hajm={"10 so'z": (10, 2000), "15 so'z": (15, 3000)}),
}
KUCHLI_TUR = ("mustaqil", "referat", "kurs", "maqola", "ilmiy", "loyiha")
TILLAR = {"uz": "O'zbek (lotin)", "uzk": "O'zbek (kirill)", "kaa": "Qoraqalpoq (lotin)", "ru": "Rus", "en": "Ingliz", "kk": "Qozoq", "ky": "Qirg'iz", "tg": "Tojik", "de": "Nemis", "fr": "Fransuz"}


def narx(tur, hajm, tarif="standart"):
    if BEPUL:
        return 0
    n = TURLAR[tur]["hajm"][hajm][1]
    return int(round(n * KUCHLI, -2)) - 10 if tarif == "kuchli" and tur in KUCHLI_TUR else n


# har dizayn: fon rangi, urg'u, och fon, tuzilishi (toza | yon | band)
DIZAYN = {
    "siyoh":   dict(nom="Siyoh", rang=("1E2F8F", "E0483E", "F5F8FE"), tuz="yon"),
    "bogish":  dict(nom="Bog'", rang=("1F4D3A", "D9A441", "F5F7F3"), tuz="toza"),
    "doska":   dict(nom="Doska", rang=("24453C", "F2C14E", "FFFFFF"), tuz="band"),
    "anor":    dict(nom="Anor", rang=("7A1F34", "E58A5B", "FBF6F7"), tuz="yon"),
    "osmon":   dict(nom="Osmon", rang=("0B5C8A", "F28C38", "F1F8FC"), tuz="band"),
    "grafit":  dict(nom="Grafit", rang=("2B3440", "2A9D8F", "F4F6F7"), tuz="toza"),
}
