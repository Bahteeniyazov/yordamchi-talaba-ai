"""Sayt serveri. Ishga tushirish: python server.py"""
import asyncio
import json
import logging
import re
import tempfile
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote

from aiohttp import web

import baza
import hujjat
import konvert
import krossvord
import miya
import sozlama as S

SAYT = S.PAPKA / "sayt"
FAYL = S.MALUMOT / "fayl"
MIME = {".pdf": "application/pdf", ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
MAX_JAMI, MAX_SONI = 13 * 2**20, 6
TITUL = ("otm", "fakultet", "guruh", "talaba", "ustoz")
REJALI = ("slayd", "mustaqil", "referat", "kurs", "maqola", "ilmiy", "loyiha")
vazifalar, band = set(), set()
ofis_navbat = asyncio.Semaphore(2)
yollar = web.RouteTableDef()


class Xato(Exception):
    """Matni foydalanuvchiga ko'rsatiladi."""
    def __init__(self, matn, kod=400):
        super().__init__(matn)
        self.kod = kod


# ---------- himoya ----------
_urinish = defaultdict(deque)


def chekla(kalit, soni, soniya):
    q, h = _urinish[kalit], time.time()
    while q and q[0] < h - soniya:
        q.popleft()
    if len(q) >= soni:
        raise Xato("Juda ko'p urinish. Birozdan keyin qayta urinib ko'ring.", 429)
    q.append(h)
    if len(_urinish) > 20000:
        _urinish.clear()


def ip(q):
    """HTTPS=1 bo'lsa sayt proksi (nginx, Caddy) ortida deb olinadi va u qo'shgan oxirgi manzil ishonchli."""
    x = q.headers.get("X-Forwarded-For", "") if S.HTTPS else ""
    return x.split(",")[-1].strip() or q.remote


@web.middleware
async def qobiq(q, handler):
    try:
        # boshqa saytdan yuborilgan so'rovni rad etadi
        if q.method != "GET" and q.headers.get("X-Talaba") != "1":
            raise Xato("So'rov rad etildi.", 403)
        j = await handler(q)
    except (Xato, konvert.KonvertXato) as e:
        j = web.json_response({"xato": str(e)}, status=getattr(e, "kod", 400))
    except web.HTTPRequestEntityTooLarge:
        j = web.json_response({"xato": "Fayllar jami 13 MB dan oshmasin."}, status=413)
    except web.HTTPException:
        raise
    except Exception:
        logging.exception("%s %s", q.method, q.path)
        j = web.json_response({"xato": "Serverda xatolik. Birozdan keyin qayta urinib ko'ring."}, status=500)
    j.headers.update({"X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
                      "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
    if q.path.startswith("/api/"):
        j.headers["Cache-Control"] = "no-store"
    return j


def kim(q, admin=False):
    o = baza.sessiya(q.cookies.get("s"))
    if not o:
        raise Xato("Avval hisobingizga kiring.", 401)
    if admin and not o["admin"]:
        raise Xato("Ruxsat yo'q.", 403)
    return o


async def tana(q):
    try:
        j = await q.json()
        assert isinstance(j, dict)
        return j
    except (ValueError, AssertionError):
        raise Xato("So'rov noto'g'ri.")


def matn(j, k, n):
    return re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(j.get(k) or "")).strip()[:n]


# ---------- hisob ----------
def odam_json(o):
    return {"login": o["login"], "balans": o["balans"], "admin": bool(o["admin"]), "titul": json.loads(o["titul"] or "{}")}


@yollar.get("/api/malumot")
async def malumot(q):
    o = baza.sessiya(q.cookies.get("s"))
    return web.json_response({"odam": odam_json(o) if o else None, "karta": S.KARTA if o else "", "aloqa": S.ALOQA, "tillar": S.TILLAR, "dizayn": S.DIZAYN,
                              "turlar": {k: {"nom": v["nom"], "hajm": [{"nom": h, "narx": n} for h, (_, n) in v["hajm"].items()]} for k, v in S.TURLAR.items()}})


@yollar.post("/api/kirish")
async def kirish(q):
    j = await tana(q)
    login, parol, yangi = matn(j, "login", 40).lower(), str(j.get("parol") or "")[:200], bool(j.get("yangi"))
    chekla(f"ip:{ip(q)}", 40, 900)
    chekla(f"l:{login}", 8, 900)
    if yangi:
        if not re.fullmatch(r"[a-z0-9_.]{3,30}", login):
            raise Xato("Login 3-30 belgi: lotin harfi, raqam, nuqta yoki pastki chiziq.")
        if len(parol) < 8:
            raise Xato("Parol kamida 8 belgi bo'lsin.")
        uid = baza.royxat(login, await asyncio.to_thread(baza.xesh, parol))
        if not uid:
            raise Xato("Bu login band. Boshqasini tanlang.")
    else:
        o = baza.bitta("SELECT * FROM odam WHERE login=?", login)
        if not o or not await asyncio.to_thread(baza.mos, parol, o["parol"]):
            raise Xato("Login yoki parol noto'g'ri.")
        uid = o["id"]
    r = web.json_response({"odam": odam_json(baza.bitta("SELECT * FROM odam WHERE id=?", uid))})
    r.set_cookie("s", baza.sessiya_och(uid), max_age=30 * 86400, httponly=True, samesite="Lax", secure=S.HTTPS)
    return r


@yollar.post("/api/chiqish")
async def chiqish(q):
    if q.cookies.get("s"):
        baza.sessiya_yop(q.cookies["s"])
    r = web.json_response({})
    r.del_cookie("s")
    return r


# ---------- ish yaratish ----------
def param_ol(j, turlar):
    p = {"tur": matn(j, "tur", 20), "til": matn(j, "til", 5), "hajm": matn(j, "hajm", 30), "mavzu": matn(j, "mavzu", 300), "fan": matn(j, "fan", 100),
         "sinf": matn(j, "sinf", 60), "talab": matn(j, "talab", 3000), "daraja": matn(j, "daraja", 20), "dizayn": matn(j, "dizayn", 20), "muqova": str(j.get("muqova", "1")) == "1"}
    if p["tur"] not in turlar or p["hajm"] not in S.TURLAR[p["tur"]]["hajm"] or p["til"] not in S.TILLAR:
        raise Xato("Ish turi, hajmi yoki tili noto'g'ri tanlangan.")
    if p["dizayn"] not in S.DIZAYN:
        p["dizayn"] = next(iter(S.DIZAYN))
    return p


def pul_bor(o, tur, hajm):
    n = S.TURLAR[tur]["hajm"][hajm][1]
    if o["balans"] < n:
        raise Xato(f"Balans yetarli emas: narxi {n:,} so'm, balansda {o['balans']:,} so'm.".replace(",", " "), 402)
    return n


def reja_matn(boblar):
    return "\n".join(x for n, b in boblar for x in [n] + ["- " + y for y in b])


def reja_oqi(t, tur, hajm):
    boblar = []
    for q in t.splitlines():
        q = q.strip()
        ichki = q[:1] in "-–•*" if q else False
        q = re.sub(r"^[-–•*\s]*(\d+(\.\d+)*[.)]\s*)?", "", q).strip()[:200]
        if not q:
            continue
        if ichki and boblar and tur != "slayd":
            boblar[-1][1].append(q)
        else:
            boblar.append((q, []))
    if not boblar:
        raise Xato("Reja bo'sh. Har bir bo'limni yangi qatordan yozing.")
    if tur == "slayd":
        n = S.TURLAR["slayd"]["hajm"][hajm][0] - 1
        if len(boblar) > n:
            raise Xato(f"Rejada {len(boblar)} ta slayd bor, tanlangan hajmga {n} tasi sig'adi (titul alohida).")
    elif sum(max(1, len(b)) for _, b in boblar) > 14:
        raise Xato("Rejada bo'limlar juda ko'p. 14 tagacha qoldiring.")
    return boblar


@yollar.post("/api/reja")
async def reja(q):
    o = kim(q)
    j, fayllar, jami = {}, [], 0
    if not q.content_type.startswith("multipart/"):
        raise Xato("So'rov noto'g'ri.")
    async for b in await q.multipart():
        if b.filename:
            k = Path(b.filename).suffix.lower()
            if k not in MIME and k not in (".docx", ".txt"):
                raise Xato("Faqat JPG, PNG, WEBP, PDF, DOCX yoki TXT fayl yuklang.")
            if len(fayllar) >= MAX_SONI:
                raise Xato(f"{MAX_SONI} tagacha fayl yuklash mumkin.")
            d = bytearray()
            while x := await b.read_chunk(65536):
                d += x
                jami += len(x)
                if jami > MAX_JAMI:
                    raise Xato("Fayllar jami 13 MB dan oshmasin.", 413)
            fayllar.append((k, bytes(d)))
        elif b.name:
            j[b.name] = (await b.read(decode=True))[:20000].decode("utf-8", "replace")
    p = param_ol(j, REJALI)
    if not p["mavzu"] and not fayllar:
        raise Xato("Mavzuni yozing.")
    pul_bor(o, p["tur"], p["hajm"])
    chekla(f"reja:{o['id']}", 12, 3600)
    t = {k: matn(j, k, 150) for k in TITUL}
    baza.titul(o["id"], t)
    koz, matnlar = [(MIME[k], d) for k, d in fayllar if k in MIME], []
    for k, d in fayllar:
        if k not in MIME:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pp:
                y = Path(pp) / ("f" + k)
                y.write_bytes(d)
                try:
                    matnlar.append(await asyncio.to_thread(konvert.matn_ol, y))
                except Exception:
                    raise Xato("Yuklangan fayl ochilmadi, u buzilgan bo'lishi mumkin.")
    try:
        mat = await miya.material(koz, matnlar, p["til"]) if fayllar else ""
        if j.get("ozim") == "1" and p["mavzu"]:
            boblar = []
        else:
            nom, boblar = await miya.reja(p, mat)
            p["mavzu"] = p["mavzu"] or nom
            if p["tur"] == "slayd":
                boblar = boblar[:S.TURLAR["slayd"]["hajm"][p["hajm"]][0] - 1]
    except miya.MiyaXato as e:
        logging.warning("reja: %s", e)
        raise Xato("Reja tuzilmadi. Birozdan keyin qayta urinib ko'ring. Pul yechilmadi.", 502)
    return web.json_response({"id": baza.qoralama(o["id"], p, mat), "mavzu": p["mavzu"], "reja": reja_matn(boblar)})


def ishga_tushir(o, p, ishchi):
    if o["id"] in band:
        raise Xato("Oldingi ishingiz hali tayyorlanyapti. U tugagach boshlang.", 409)
    narx = pul_bor(o, p["tur"], p["hajm"])
    i = baza.ish_boshla(o["id"], p["tur"], p["mavzu"], p["til"], narx)
    if i is None:
        raise Xato("Balans yetarli emas.", 402)
    band.add(o["id"])

    async def yur():
        async def holat(f, t):
            baza.ish_holat(i, f, t)
        kengaytma = "pptx" if p["tur"] == "slayd" else "docx"
        yol = FAYL / f"{i}.{kengaytma}"
        try:
            natija = await ishchi(yol, holat)
            nom = re.sub(r"[^\w -]", "", p["mavzu"])[:70].strip() or S.TURLAR[p["tur"]]["nom"]
            baza.ish_tayyor(i, yol.name, f"{nom}.{kengaytma}", natija)
        except Exception as e:
            logging.exception("ish %s", i)
            yol.unlink(missing_ok=True)
            baza.ish_bekor(i, (str(e) if isinstance(e, Xato) else "Ish tayyor bo'lmadi.") + " Pul balansga qaytdi.")
        finally:
            band.discard(o["id"])
    t = asyncio.create_task(yur())
    vazifalar.add(t)
    t.add_done_callback(vazifalar.discard)
    return web.json_response({"id": i})


@yollar.post("/api/ish")
async def ish(q):
    o, j = kim(q), await tana(q)
    d = baza.bitta("SELECT * FROM qoralama WHERE id=? AND odam=?", str(j.get("qoralama")), o["id"])
    if not d:
        raise Xato("Reja eskirgan. Qaytadan tuzing.", 404)
    p, mat = json.loads(d["param"]), d["mat"]
    p["mavzu"] = matn(j, "mavzu", 300) or p["mavzu"]
    boblar = reja_oqi(str(j.get("reja") or "")[:8000], p["tur"], p["hajm"])
    t = json.loads(o["titul"] or "{}")
    tit = [t.get(k, "") for k in TITUL]

    async def ishchi(yol, holat):
        if p["tur"] == "slayd":
            r = await miya.slaydlar(p, mat, boblar, holat)
            await holat(90, "Fayl yasalyapti")
            await asyncio.to_thread(hujjat.slayd, r, tit, yol, p["dizayn"])
            return None
        r = await miya.ish_yoz(p, mat, boblar, holat)
        await holat(93, "Fayl yasalyapti")
        muq = p["tur"] != "loyiha" or p["muqova"]
        sar = await asyncio.to_thread(hujjat.word, p["tur"], r, p["til"], tit, yol, None, muq)
        if muq and p["tur"] not in ("maqola", "ilmiy"):
            async with ofis_navbat:
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pp:
                    b = await asyncio.to_thread(konvert.betlar, yol, sar, pp)
            if b:
                await asyncio.to_thread(hujjat.word, p["tur"], r, p["til"], tit, yol, b, muq)
    return ishga_tushir(o, p, ishchi)


@yollar.post("/api/test")
async def test(q):
    o = kim(q)
    p = param_ol(await tana(q), ("test", "krossvord"))
    if not p["mavzu"]:
        raise Xato("Mavzuni yozing.")

    async def ishchi(yol, holat):
        if p["tur"] == "test":
            r = await miya.test_tuz(p, "", holat)
            await asyncio.to_thread(hujjat.test_word, p["mavzu"], p["til"], r["savollar"], yol)
            return r
        soni = S.TURLAR["krossvord"]["hajm"][p["hajm"]][0]
        for _ in range(2):
            k = await asyncio.to_thread(krossvord.tuz, await miya.krossvord_soz(p, "", holat), p["til"], soni)
            if k:
                await asyncio.to_thread(hujjat.krossvord_word, p["mavzu"], p["til"], k, yol)
                return k
        raise Xato("Bu mavzudagi so'zlardan krossvord chiqmadi, mavzuni kengroq yozing.")
    return ishga_tushir(o, p, ishchi)


# ---------- natijalar ----------
def ish_ol(q):
    o = kim(q)
    x = baza.bitta("SELECT * FROM ish WHERE id=? AND odam=?", int(q.match_info["i"]), o["id"])
    if not x:
        raise Xato("Bunday ish topilmadi.", 404)
    return x


def ish_json(x):
    return {k: x[k] for k in ("id", "tur", "mavzu", "narx", "holat", "foiz", "izoh", "vaqt", "havola")} | {"fayl": bool(x["fayl"])}


@yollar.get("/api/ishlar")
async def ishlar(q):
    return web.json_response([ish_json(x) for x in baza.hammasi("SELECT * FROM ish WHERE odam=? ORDER BY id DESC LIMIT 100", kim(q)["id"])])


@yollar.get(r"/api/ish/{i:\d{1,15}}")
async def ish_bir(q):
    x = ish_ol(q)
    return web.json_response(ish_json(x) | {"natija": json.loads(x["natija"]) if x["natija"] else None})


@yollar.get(r"/api/ish/{i:\d{1,15}}/fayl")
async def ish_fayl(q):
    x = ish_ol(q)
    if not x["fayl"] or not (FAYL / x["fayl"]).exists():
        raise Xato("Fayl muddati tugab, o'chirilgan.", 404)
    return web.FileResponse(FAYL / x["fayl"], headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(x['nom'])}"})


@yollar.post(r"/api/ish/{i:\d{1,15}}/havola")
async def ish_havola(q):
    x = ish_ol(q)
    if not x["natija"]:
        raise Xato("Bu ishni havola bilan ulashib bo'lmaydi.")
    return web.json_response({"havola": baza.havola(x["id"])})


def ommaviy_ol(q):
    chekla(f"om:{ip(q)}", 300, 600)
    x = baza.bitta("SELECT * FROM ish WHERE havola=?", q.match_info["h"])
    if not x:
        raise Xato("Havola topilmadi.", 404)
    return x, json.loads(x["natija"])


@yollar.get("/api/ommaviy/{h}")
async def ommaviy(q):
    """Javoblarsiz qaytaradi."""
    x, n = ommaviy_ol(q)
    if x["tur"] == "test":
        n = {"savollar": [{"s": s["s"], "v": s["v"]} for s in n["savollar"]]}
    else:
        n = n | {"katak": [{"q": k["q"], "u": k["u"]} for k in n["katak"]]}
    return web.json_response({"tur": x["tur"], "mavzu": x["mavzu"], "natija": n})


@yollar.post("/api/ommaviy/{h}")
async def ommaviy_tekshir(q):
    x, n = ommaviy_ol(q)
    j = (await tana(q)).get("javob")
    if x["tur"] == "test":
        if not isinstance(j, list) or len(j) != len(n["savollar"]):
            raise Xato("Hamma savolga javob bering.")
        return web.json_response({"togri": [s["t"] for s in n["savollar"]], "izoh": [s["i"] for s in n["savollar"]], "ball": sum(a == s["t"] for a, s in zip(j, n["savollar"]))})
    if not isinstance(j, dict):
        raise Xato("So'rov noto'g'ri.")
    norm = lambda s: re.sub("[’‘ʻʼ`´]", "'", str(s or "")).upper()
    return web.json_response({"togri": [f"{k['q']}-{k['u']}" for k in n["katak"] if norm(j.get(f"{k['q']}-{k['u']}")) == k["h"]], "jami": len(n["katak"])})


# ---------- balans va admin ----------
@yollar.get("/api/toldirish")
async def toldirishlar(q):
    return web.json_response(baza.hammasi("SELECT id,summa,holat,vaqt FROM toldirish WHERE odam=? ORDER BY id DESC LIMIT 20", kim(q)["id"]))


@yollar.post("/api/toldirish")
async def toldirish(q):
    o, j = kim(q), await tana(q)
    s = j.get("summa")
    if not isinstance(s, int) or not 5000 <= s <= 5_000_000:
        raise Xato("Summa 5 000 dan 5 000 000 so'mgacha bo'lsin.")
    i = baza.toldirish_sora(o["id"], s)
    if not i:
        raise Xato("Sizda tasdiqlanmagan 3 ta so'rov bor. Ular ko'rib chiqilishini kuting.")
    return web.json_response({"id": i})


@yollar.get("/api/admin")
async def admin(q):
    kim(q, True)
    b = lambda s: baza.bitta(s)[0] or 0
    return web.json_response({
        "odam": b("SELECT COUNT(*) FROM odam"), "tushum": b("SELECT SUM(summa) FROM toldirish WHERE holat='tasdiqlandi'"),
        "ish": b("SELECT COUNT(*) FROM ish WHERE holat='tayyor'"), "xato": b("SELECT COUNT(*) FROM ish WHERE holat='xato'"),
        "sorov": baza.hammasi("SELECT t.id,t.summa,t.vaqt,o.login FROM toldirish t JOIN odam o ON o.id=t.odam WHERE t.holat='kutilmoqda' ORDER BY t.id")})


@yollar.post("/api/admin/toldirish")
async def admin_toldirish(q):
    kim(q, True)
    j = await tana(q)
    if not baza.toldirish_hal(int(j.get("id") or 0), j.get("ha") is True):
        raise Xato("So'rov allaqachon hal qilingan.")
    return web.json_response({})


@yollar.post("/api/admin/parol")
async def admin_parol(q):
    kim(q, True)
    j = await tana(q)
    login, p = matn(j, "login", 40).lower(), str(j.get("parol") or "")
    if len(p) < 8:
        raise Xato("Parol kamida 8 belgi bo'lsin.")
    if login == S.ADMIN_LOGIN:
        raise Xato("Admin paroli .env faylida o'zgartiriladi.")
    if not baza.parol_almashtir(login, await asyncio.to_thread(baza.xesh, p)):
        raise Xato("Bunday login yo'q.")
    return web.json_response({})


# ---------- sahifalar ----------
async def bosh(q):
    return web.FileResponse(SAYT / "index.html", headers={"Cache-Control": "no-cache"})


async def tozalovchi(app):
    async def yur():
        while True:
            for f in baza.eskilar():
                (FAYL / f).unlink(missing_ok=True)
            await asyncio.sleep(6 * 3600)
    t = asyncio.create_task(yur())
    yield
    t.cancel()


def ilova():
    baza.ulan()
    baza.uzilganlar()
    a = web.Application(middlewares=[qobiq], client_max_size=2**20)
    a.add_routes(yollar)
    a.router.add_get("/", bosh)
    a.router.add_get("/v/{h}", bosh)
    a.router.add_static("/s/", SAYT)
    a.cleanup_ctx.append(tozalovchi)
    return a


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    yoq = [k for k in ("GEMINI_KEY", "ADMIN_LOGIN", "ADMIN_PAROL") if not getattr(S, k)]
    if yoq:
        raise SystemExit(".env faylida to'ldirilmagan: " + ", ".join(yoq))
    web.run_app(ilova(), host=S.HOST, port=S.PORT)
