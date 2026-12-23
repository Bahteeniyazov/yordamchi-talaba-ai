"""Gemini'siz sinash: python sinov/soxta.py -> http://localhost:8000 (login: admin, parol: admin12345)"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

os.environ.update(GEMINI_KEY="x", ADMIN_LOGIN="admin", ADMIN_PAROL="admin12345", KARTA="0000 0000 0000 0000", ALOQA="@namuna", MALUMOT=tempfile.mkdtemp(), HTTPS="0", BEPUL=os.getenv("BEPUL", "0"), TG_TOKEN="", PEXELS_KEY="")
sys.path.insert(0, str(Path(__file__).parent.parent))
import miya
import rasm
import server
import sozlama as S
from aiohttp import web

M = "Raqamli iqtisodiyot sharoitida korxonalar faoliyatini boshqarish yangi yondashuvlarni talab etadi. Axborot texnologiyalari jarayonlarni tezlashtiradi va xarajatlarni kamaytiradi. "
SOZ = "bozor talab taklif narx foyda soliq kapital kredit bank valyuta eksport import tovar daromad byudjet inflyatsiya mehnat o'sish g'oya tadbirkor raqobat iste'mol investitsiya aksiya".split()


async def sora(m, fayllar=(), json_kerak=False, puxta=False):
    await asyncio.sleep(.15)
    if "XATO" in m:
        raise miya.MiyaXato("429")
    if "ta test savoli tuz" in m:
        q = []
        for k in "vto":
            n = int(m.split(f"- {k} turidan ")[1].split()[0]) if f"- {k} turidan " in m else 0
            for i in range(n):
                q.append({"tur": k, "s": f"{len(q) + 1}. Talab ortsa, narx qanday o'zgaradi? <img src=x onerror=alert(1)>", "i": "Talab qonuniga ko'ra."} |
                         ({"v": ["Ko'tariladi", "Tushadi", "O'zgarmaydi", "Yo'qoladi"]} if k == "v" else {"t": i % 2 == 0} if k == "t" else {"j": ["inflyatsiya", "qadrsizlanish"]}))
        return {"savollar": q}
    if "daqiqalik dars" in m:
        return {"maqsad": {"talimiy": M, "tarbiyaviy": "Tejamkorlik", "rivojlantiruvchi": "Tahlil"}, "natija": ["narxni tushuntiradi"], "usul": "Aqliy hujum", "jihoz": "Doska",
                "bosqichlar": [{"nom": f"{i}-bosqich", "daqiqa": 15, "oqituvchi": M, "oquvchi": "Tinglaydi"} for i in (1, 2, 3)], "bayon": [M * 2] * 3, "savollar": ["Narx nima? (qiymat)"], "baholash": "5 ballik", "uyga": "12-bet"}
    if "Krossvord uchun" in m:
        return {"sozlar": [{"soz": s, "tarif": f"{s[0].upper()} harfidan boshlanadigan iqtisodiy atama"} for s in SOZ]}
    if "slaydlar mazmunini" in m:
        import json
        nom = json.loads(m.split("yoz: ")[1].split("\n")[0])
        w = M.split()
        t = [("matn", 3, 16), ("taqqos", 2, 28), ("bosqich", 4, 10), ("bosqich", 3, 10)]
        return {"tavsif": "Asosiy tushunchalar", "rasm": "bank", "slaydlar": [{"tur": a, "bandlar": [{"b": "Asosiy tushuncha", "m": " ".join(w[:c])}] * b, "izoh": "Izoh", "rasm": "market"} for a, b, c in (t[i % 4] for i in range(len(nom)))]}
    if "Taqdimot rejasini" in m:
        n = int(m.split("aynan ")[1].split()[0])
        return {"mavzu": "Raqamli iqtisodiyot", "boblar": [{"nom": f"Raqamli iqtisodiyotning {i + 1}-tarkibiy qismi", "bolimlar": []} for i in range(n)]}
    if "Ish rejasini" in m:
        return {"mavzu": "Raqamli iqtisodiyot", "boblar": [{"nom": f"Nazariy asoslar {i}", "bolimlar": [f"Mohiyati {i}{j}" for j in (1, 2)] if "Kurs ishi" in m else []} for i in (1, 2, 3)]}
    if json_kerak:
        return {"annotatsiya": [{"sarlavha": "Annotatsiya", "matn": M, "kalit_sarlavha": "Kalit so'zlar", "kalit": ["bozor", "narx"]}], "adabiyotlar": ["Birinchi manba", "Ikkinchi manba"]}
    return (M * 3 + (" [[1]] Keyingi gap [[2]]." if "[[raqam]]" in m else "") + "\n") * 3


async def topla(q):
    import io
    from PIL import Image, ImageDraw
    n = []
    for i, x in enumerate(q):
        im = Image.linear_gradient("L").resize((900, 1200 if i % 2 else 600)).convert("RGB")
        ImageDraw.Draw(im).ellipse((250, 150, 650, 550), fill="#d08030")
        b = io.BytesIO()
        im.save(b, "JPEG")
        n.append((b.getvalue(), "Foto: Namuna, CC0") if x else None)
    return n


miya.sora = sora
rasm.topla = topla
if __name__ == "__main__":
    web.run_app(server.ilova(), host="127.0.0.1", port=S.PORT)
