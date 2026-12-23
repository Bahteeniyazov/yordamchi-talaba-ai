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
ADMIN_LOGIN = os.getenv("ADMIN_LOGIN", "").lower()
ADMIN_PAROL = os.getenv("ADMIN_PAROL", "")
KARTA = os.getenv("KARTA", "")          # balans to'ldirish sahifasida ko'rinadi
ALOQA = os.getenv("ALOQA", "")          # masalan @username
HTTPS = os.getenv("HTTPS", "0") == "1"  # sayt https orqali ochilsa 1
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
MALUMOT = Path(os.getenv("MALUMOT", str(PAPKA / "malumot")))   # baza va tayyor fayllar

SOVGA = 0               # yangi foydalanuvchi balansiga bepul so'm
SAQLASH_KUN = 30        # tayyor fayllar necha kun turadi

# hajm: nomi -> (so'z yoki slayd yoki savol soni, narxi so'mda)
TURLAR = {
    "slayd":    dict(nom="Slayd", hajm={"8 slayd": (8, 7000), "12 slayd": (12, 10000), "18 slayd": (18, 15000)}),
    "mustaqil": dict(nom="Mustaqil ish", hajm={"5-7 bet": (1700, 7000), "10-12 bet": (3200, 12000)}),
    "referat":  dict(nom="Referat", hajm={"8-10 bet": (2500, 9000), "15-18 bet": (4700, 15000)}),
    "kurs":     dict(nom="Kurs ishi", hajm={"20-25 bet": (6500, 35000), "30-35 bet": (9500, 49000)}),
    "maqola":   dict(nom="Maqola", hajm={"4-6 bet": (1600, 12000), "8-10 bet": (2900, 18000)}),
    "ilmiy":    dict(nom="Ilmiy tezis", hajm={"3-4 bet": (1000, 9000), "6-8 bet": (2200, 15000)}),
    "loyiha":   dict(nom="Loyiha ishi", hajm={"4-6 bet": (1400, 7000), "8-10 bet": (2600, 12000)}),
    "test":     dict(nom="Test", hajm={"10 savol": (10, 3000), "20 savol": (20, 5000), "30 savol": (30, 7000)}),
    "krossvord": dict(nom="Krossvord", hajm={"10 so'z": (10, 4000), "15 so'z": (15, 5000)}),
}
TILLAR = {"uz": "O'zbek (lotin)", "uzk": "O'zbek (kirill)", "kaa": "Qoraqalpoq (lotin)", "ru": "Rus", "en": "Ingliz"}

# har dizayn: fon rangi, urg'u, och fon, tuzilishi (toza | yon | band)
DIZAYN = {
    "siyoh":   dict(nom="Siyoh", rang=("1E2F8F", "E0483E", "F5F8FE"), tuz="yon"),
    "bogish":  dict(nom="Bog'", rang=("1F4D3A", "D9A441", "F5F7F3"), tuz="toza"),
    "doska":   dict(nom="Doska", rang=("24453C", "F2C14E", "FFFFFF"), tuz="band"),
    "anor":    dict(nom="Anor", rang=("7A1F34", "E58A5B", "FBF6F7"), tuz="yon"),
    "osmon":   dict(nom="Osmon", rang=("0B5C8A", "F28C38", "F1F8FC"), tuz="band"),
    "grafit":  dict(nom="Grafit", rang=("2B3440", "2A9D8F", "F4F6F7"), tuz="toza"),
}
