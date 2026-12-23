"""Gemini'siz sinash: python sinov/soxta.py -> http://localhost:8000 (login: admin, parol: admin12345)"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

os.environ.update(GEMINI_KEY="x", ADMIN_LOGIN="admin", ADMIN_PAROL="admin12345", KARTA="0000 0000 0000 0000", ALOQA="@namuna", MALUMOT=tempfile.mkdtemp(), HTTPS="0")
sys.path.insert(0, str(Path(__file__).parent.parent))
import miya
import server
import sozlama as S
from aiohttp import web

M = "Raqamli iqtisodiyot sharoitida korxonalar faoliyatini boshqarish yangi yondashuvlarni talab etadi. Axborot texnologiyalari jarayonlarni tezlashtiradi va xarajatlarni kamaytiradi. "
SOZ = "bozor talab taklif narx foyda soliq kapital kredit bank valyuta eksport import tovar daromad byudjet inflyatsiya mehnat o'sish g'oya tadbirkor raqobat iste'mol investitsiya aksiya".split()


async def sora(m, fayllar=(), json_kerak=False):
    await asyncio.sleep(.15)
    if "XATO" in m:
        raise miya.MiyaXato("429")
    if "test savoli tuz" in m:
        n = int(m.split("Aynan ")[1].split()[0])
        return {"savollar": [{"s": f"{i}-savol: talab ortsa nima bo'ladi? <img src=x onerror=alert(1)>", "v": ["Narx ko'tariladi", "Narx tushadi", "O'zgarmaydi", "Bozor yopiladi"], "i": "Talab qonuni."} for i in range(n)]}
    if "Krossvord uchun" in m:
        return {"sozlar": [{"soz": s, "tarif": f"{s[0].upper()} harfidan boshlanadigan iqtisodiy atama"} for s in SOZ]}
    if "slaydlar mazmunini" in m:
        import json
        nom = json.loads(m.split("yoz: ")[1].split("\n")[0])
        w = M.split()
        t = [("matn", 4, 16), ("taqqos", 2, 28), ("bosqich", 4, 10), ("bosqich", 3, 10)]
        return {"tavsif": "Asosiy tushunchalar", "slaydlar": [{"tur": a, "bandlar": [{"b": "Asosiy tushuncha", "m": " ".join(w[:c])}] * b, "izoh": "Izoh"} for a, b, c in (t[i % 4] for i in range(len(nom)))]}
    if "Taqdimot rejasini" in m:
        n = int(m.split("aynan ")[1].split()[0])
        return {"mavzu": "Raqamli iqtisodiyot", "boblar": [{"nom": f"Raqamli iqtisodiyotning {i + 1}-tarkibiy qismi", "bolimlar": []} for i in range(n)]}
    if "Ish rejasini" in m:
        return {"mavzu": "Raqamli iqtisodiyot", "boblar": [{"nom": f"Nazariy asoslar {i}", "bolimlar": [f"Mohiyati {i}{j}" for j in (1, 2)] if "Kurs ishi" in m else []} for i in (1, 2, 3)]}
    if json_kerak:
        return {"annotatsiya": [{"sarlavha": "Annotatsiya", "matn": M, "kalit_sarlavha": "Kalit so'zlar", "kalit": ["bozor", "narx"]}], "adabiyotlar": ["Birinchi manba", "Ikkinchi manba"]}
    return (M * 3 + "\n") * 3


miya.sora = sora
if __name__ == "__main__":
    web.run_app(server.ilova(), host="127.0.0.1", port=S.PORT)
