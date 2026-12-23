"""Sayt serveri. Ishga tushirish: python server.py"""
import asyncio
import io
import json
import logging
import re
import tempfile
import time
from collections import defaultdict, deque
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import quote

from aiohttp import web

import baza
import hujjat
import konvert
import krossvord
import miya
import rasm
import sozlama as S
import tg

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
    return {"login": o["login"], "balans": o["balans"], "admin": bool(o["admin"]), "titul": json.loads(o["titul"] or "{}"), "rol": o["rol"] or "", "tg": bool(o["tg"])}


@yollar.get("/api/malumot")
async def malumot(q):
    o = baza.sessiya(q.cookies.get("s"))
    return web.json_response({"odam": odam_json(o) if o else None, "karta": S.KARTA if o else "", "aloqa": S.ALOQA, "tgbot": tg.nom, "sayt": S.SAYT, "bepul": S.BEPUL, "kunlik": S.KUNLIK, "sovga": 0 if S.BEPUL else S.SOVGA, "taklif": S.TAKLIF, "tillar": S.TILLAR, "dizayn": S.DIZAYN,
                              "turlar": {k: {"nom": v["nom"], "hajm": [{"nom": h, "narx": S.narx(k, h), "kuchli": S.narx(k, h, "kuchli") if k in S.KUCHLI_TUR else None} for h in v["hajm"]]} for k, v in S.TURLAR.items()}})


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
        chekla(f"yangi:{ip(q)}", 10, 86400)      # sovg'a uchun soxta hisoblar ko'paymasin
        uid = baza.royxat(login, await asyncio.to_thread(baza.xesh, parol), matn(j, "taklif", 20))
        if not uid:
            raise Xato("Bu login band. Boshqasini tanlang.")
    else:
        o = baza.bitta("SELECT * FROM odam WHERE login=?", login)
        if not o or not await asyncio.to_thread(baza.mos, parol, o["parol"]):
            raise Xato("Login yoki parol noto'g'ri.")
        uid = o["id"]
    return kiritish(uid)


def kiritish(uid):
    r = web.json_response({"odam": odam_json(baza.bitta("SELECT * FROM odam WHERE id=?", uid))})
    r.set_cookie("s", baza.sessiya_och(uid), max_age=30 * 86400, httponly=True, samesite="Lax", secure=S.HTTPS)
    return r


@yollar.post("/api/kirish_kod")
async def kirish_kod(q):
    chekla(f"kod:{ip(q)}", 8, 900)
    chekla("kod:jami", 200, 900)
    uid = baza.kod_ol(re.sub(r"\D", "", str((await tana(q)).get("kod") or ""))[:8], "kirish")
    if not uid:
        raise Xato("Kod noto'g'ri yoki eskirgan. Botga /kod yozib, yangisini oling.")
    return kiritish(uid)


@yollar.post("/api/kirish_tg")
async def kirish_tg(q):
    """Bot ichida (Mini App) ochilganda parolsiz kirish."""
    chekla(f"tg:{ip(q)}", 120, 900)
    tid = tg.tekshir(str((await tana(q)).get("data") or "")[:5000])
    if not tid:
        raise Xato("Telegram ma'lumoti eskirgan. Botdan saytni qaytadan oching.")
    return kiritish(baza.tg_odam(tid))


@yollar.get("/api/profil")
async def profil(q):
    o = kim(q)
    b = baza.bitta("""SELECT COUNT(*) n, COALESCE(SUM(EXISTS(SELECT 1 FROM toldirish t WHERE t.odam=o.id AND t.holat='tasdiqlandi')),0) f FROM odam o WHERE taklif=?""", o["id"])
    return web.json_response({"taklif": baza.taklif_kod(o["id"]), "dost": b["n"], "faol": b["f"]})


@yollar.post("/api/profil")
async def profil_yoz(q):
    o, j = kim(q), await tana(q)
    if "rol" in j:
        baza.rol(o["id"], j["rol"] if j["rol"] in ("talaba", "oqituvchi", "oquvchi") else "")
    if j.get("tg") == "ulash":
        if not tg.nom:
            raise Xato("Telegram bot hozir ishlamayapti.")
        return web.json_response({"havola": f"https://t.me/{tg.nom}?start=ulash_{baza.ulash_kod(o['id'])}"})
    if j.get("tg") == "uzish":
        baza.tg_uz(o["id"])
    if j.get("yangi"):
        chekla(f"parol:{o['id']}", 8, 900)
        if o["admin"]:
            raise Xato("Admin paroli .env faylida o'zgartiriladi.")
        # Telegram orqali ochilgan hisobda eski parol noma'lum, bog'langan Telegram o'rniga o'tadi
        if not o["tg"] and not await asyncio.to_thread(baza.mos, str(j.get("eski") or "")[:200], o["parol"]):
            raise Xato("Hozirgi parol noto'g'ri.")
        if len(str(j["yangi"])) < 8:
            raise Xato("Parol kamida 8 belgi bo'lsin.")
        baza.parol_almashtir(o["login"], await asyncio.to_thread(baza.xesh, str(j["yangi"])[:200]))
        return kiritish(o["id"])
    return web.json_response({})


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
         "sinf": matn(j, "sinf", 60), "talab": matn(j, "talab", 3000), "daraja": matn(j, "daraja", 20), "dizayn": matn(j, "dizayn", 20), "muqova": str(j.get("muqova", "1")) == "1",
         "snoska": str(j.get("snoska")) == "1", "rasm": str(j.get("rasm")) == "1", "tarif": "kuchli" if j.get("tarif") == "kuchli" else "standart",
         "savol": j.get("savol") if j.get("savol") in ("v", "t", "o", "a") else "v"}
    if p["tur"] not in turlar or p["hajm"] not in S.TURLAR[p["tur"]]["hajm"] or p["til"] not in S.TILLAR:
        raise Xato("Ish turi, hajmi yoki tili noto'g'ri tanlangan.")
    if p["dizayn"] not in S.DIZAYN:
        p["dizayn"] = next(iter(S.DIZAYN))
    return p


def chek(o, tur):
    """Bepul rejimdagi kunlik chek."""
    if not S.BEPUL or o["admin"]:
        return
    n, k = baza.kunlik(o["id"])
    if n >= S.KUNLIK:
        raise Xato(f"Bot hozir bepul, shuning uchun bir kunda {S.KUNLIK} ta ish tayyorlash mumkin. Ertaga davom eting.", 429)
    if tur == "kurs" and k >= S.KUNLIK_KURS:
        raise Xato(f"Kurs ishi kuniga {S.KUNLIK_KURS} ta. Ertaga yana tayyorlashingiz mumkin, boshqa ishlar hozir ham ochiq.", 429)


def pul_bor(o, p):
    chek(o, p["tur"])
    n = 0 if o["admin"] else S.narx(p["tur"], p["hajm"], p["tarif"])     # sayt egasi o'z kaliti hisobidan ishlatadi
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


async def forma(q):
    """Forma maydonlari va yuklangan fayllar."""
    j, fayllar, jami = {}, [], 0
    if not q.content_type.startswith("multipart/"):
        raise Xato("So'rov noto'g'ri.")
    async for b in await q.multipart():
        if b.filename:
            k = Path(b.filename).suffix.lower()
            if k not in MIME and k not in (".docx", ".pptx", ".txt"):
                raise Xato("Faqat JPG, PNG, WEBP, PDF, DOCX, PPTX yoki TXT fayl yuklang.")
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
    return j, fayllar


async def fayl_matni(fayllar):
    """Office fayllarini matnga aylantiradi, rasm va PDF AI'ga o'zi beriladi."""
    matnlar = []
    for k, d in fayllar:
        if k in MIME:
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pp:
            y = Path(pp) / ("f" + k)
            y.write_bytes(d)
            try:
                matnlar.append(await asyncio.to_thread(konvert.matn_ol, y))
            except Exception:
                raise Xato("Yuklangan fayl ochilmadi, u buzilgan bo'lishi mumkin.")
    return [(MIME[k], d) for k, d in fayllar if k in MIME], matnlar


@yollar.post("/api/reja")
async def reja(q):
    o = kim(q)
    j, fayllar = await forma(q)
    p = param_ol(j, REJALI)
    if not p["mavzu"] and not fayllar:
        raise Xato("Mavzuni yozing.")
    pul_bor(o, p)
    chekla(f"reja:{o['id']}", 12, 3600)
    baza.titul(o["id"], {k: matn(j, k, 150) for k in TITUL})
    koz, matnlar = await fayl_matni(fayllar)
    mat, boblar = await reja_tuz(p, koz, matnlar, j.get("ozim") == "1")
    return web.json_response({"id": baza.qoralama(o["id"], p, mat), "mavzu": p["mavzu"], "reja": reja_matn(boblar), "narx": pul_bor(o, p)})


async def reja_tuz(p, koz, matnlar, ozim=False):
    try:
        mat = await miya.material(koz, matnlar, p["til"]) if koz or matnlar else ""
        if ozim and p["mavzu"]:
            boblar = []
        else:
            nom, boblar = await miya.reja(p, mat)
            p["mavzu"] = p["mavzu"] or nom
            if p["tur"] == "slayd":
                boblar = boblar[:S.TURLAR["slayd"]["hajm"][p["hajm"]][0] - 1]
    except miya.MiyaXato as e:
        logging.warning("reja: %s", e)
        raise Xato(sabab(e, "Reja tuzilmadi. Birozdan keyin qayta urinib ko'ring.") + ("" if S.BEPUL else " Pul yechilmadi."), 502)
    return mat, boblar


def sabab(e, umumiy):
    """Xato sababini foydalanuvchi tilida aytadi."""
    x = e.exceptions[0] if isinstance(e, ExceptionGroup) else e
    if isinstance(x, miya.MiyaLimit):
        return "AI xizmatining bugungi limiti tugadi, ertaga qayta urinib ko'ring."
    if isinstance(x, miya.MiyaXato) and str(x).startswith("429"):
        return "AI hozir juda band. Bir-ikki daqiqadan keyin qayta urinib ko'ring."
    return str(x) if isinstance(x, Xato) else umumiy


def fayl_nomi(mavzu, tur):
    return re.sub(r"[^\w -]", "", mavzu)[:70].strip() or S.TURLAR[tur]["nom"]


def ishga_tushir(o, p, ishchi, sozlama=None):
    if o["id"] in band:
        raise Xato("Oldingi ishingiz hali tayyorlanyapti. U tugagach boshlang.", 409)
    narx = pul_bor(o, p)
    i = baza.ish_boshla(o["id"], p["tur"], p["mavzu"], p["til"], narx, json.dumps(sozlama or {}))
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
            nom = f"{fayl_nomi(p['mavzu'], p['tur'])}.{kengaytma}"
            baza.ish_tayyor(i, yol.name, nom, natija)
            band.discard(o["id"])
            await tg.fayl(o["id"], yol, nom)
        except Exception as e:
            logging.exception("ish %s", i)
            yol.unlink(missing_ok=True)
            baza.ish_bekor(i, sabab(e, "Ish tayyor bo'lmadi.") + (" Pul balansga qaytdi." if narx else ""))
        finally:
            band.discard(o["id"])
    t = asyncio.create_task(yur())
    vazifalar.add(t)
    t.add_done_callback(vazifalar.discard)
    return i


def titul_ol(o):
    t = json.loads(o["titul"] or "{}")
    return [t.get(k, "") for k in TITUL]


def rejali_ish(o, p, mat, boblar):
    """Slayd va yozma ishlar. Sayt ham, bot ham shuni chaqiradi."""
    tit = titul_ol(o)

    async def ishchi(yol, holat):
        if p["tur"] == "slayd":
            r = await miya.slaydlar(p, mat, boblar, holat)
            rs = []
            if p["rasm"]:
                await holat(60, "Rasmlar tanlanyapti")
                rs = await rasm.topla([str(r.get("rasm") or "")[:80]] + [str(x.get("rasm") or "")[:80] if x.get("tur") not in ("taqqos", "bosqich") else "" for x in r["slaydlar"]])
            await holat(90, "Fayl yasalyapti")
            await asyncio.to_thread(hujjat.slayd, r, tit, yol, p["dizayn"], rs)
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


@yollar.post("/api/ish")
async def ish(q):
    o, j = kim(q), await tana(q)
    d = baza.bitta("SELECT * FROM qoralama WHERE id=? AND odam=?", str(j.get("qoralama")), o["id"])
    if not d:
        raise Xato("Reja eskirgan. Qaytadan tuzing.", 404)
    p, mat = json.loads(d["param"]), d["mat"]
    p["mavzu"] = matn(j, "mavzu", 300) or p["mavzu"]
    boblar = reja_oqi(str(j.get("reja") or "")[:8000], p["tur"], p["hajm"])
    return web.json_response({"id": rejali_ish(o, p, mat, boblar)})


def sozlama_ol(j):
    try:
        v = int(j.get("vaqt") or 0)
    except (TypeError, ValueError):
        v = 0
    return {"rejim": "imtihon" if j.get("rejim") == "imtihon" else "mashq", "vaqt": v if v in (0, 20, 30, 45, 60, 90, 120) else 0}


def oddiy_ish(o, p, koz, matnlar, tit, sozlama):
    """Test, krossvord va dars ishlanmasi. Sayt ham, bot ham shuni chaqiradi."""
    async def ishchi(yol, holat):
        mat = ""
        if koz or matnlar:
            await holat(8, "Fayllar o'qilyapti")
            mat = await miya.material(koz, matnlar, p["til"])
        if p["tur"] == "dars":
            await asyncio.to_thread(hujjat.dars_word, p, await miya.dars_tuz(p, mat, holat), tit, yol)
            return None
        if p["tur"] == "test":
            r = await miya.test_tuz(p, mat, holat)
            await asyncio.to_thread(hujjat.test_word, p["mavzu"], p["til"], r["savollar"], yol, False)
            return r
        soni = S.TURLAR["krossvord"]["hajm"][p["hajm"]][0]
        for _ in range(2):
            k = await asyncio.to_thread(krossvord.tuz, await miya.krossvord_soz(p, mat, holat), p["til"], soni)
            if k:
                await asyncio.to_thread(hujjat.krossvord_word, p["mavzu"], p["til"], k, yol)
                return k
        raise Xato("Bu mavzudagi so'zlardan krossvord chiqmadi, mavzuni kengroq yozing.")
    return ishga_tushir(o, p, ishchi, sozlama)


@yollar.post("/api/test")
async def test(q):
    o = kim(q)
    j, fayllar = await forma(q)
    p = param_ol(j, ("test", "krossvord", "dars"))
    if not p["mavzu"]:
        raise Xato("Mavzuni yozing.")
    pul_bor(o, p)
    koz, matnlar = await fayl_matni(fayllar)
    tit = titul_ol(o)
    if p["tur"] == "dars" and matn(j, "ustoz", 150):
        tit[4] = matn(j, "ustoz", 150)
        baza.titul(o["id"], dict(zip(TITUL, tit)))

    return web.json_response({"id": oddiy_ish(o, p, koz, matnlar, tit, sozlama_ol(j))})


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
    return web.json_response([ish_json(x) for x in baza.hammasi("SELECT * FROM ish WHERE odam=? AND tur<>'javob' ORDER BY id DESC LIMIT 100", kim(q)["id"])])


@yollar.get(r"/api/ish/{i:\d{1,15}}")
async def ish_bir(q):
    x = ish_ol(q)
    return web.json_response(ish_json(x) | {"natija": json.loads(x["natija"]) if x["natija"] else None, "sozlama": json.loads(x["sozlama"] or "{}")})


@yollar.get(r"/api/ish/{i:\d{1,15}}/fayl")
async def ish_fayl(q):
    x = ish_ol(q)
    if x["tur"] == "test" and x["natija"]:
        # savollar tahrirlangan bo'lishi mumkin, shuning uchun har safar yangidan yasaladi
        kalit = q.query.get("kalit") == "1"
        b = io.BytesIO()
        await asyncio.to_thread(hujjat.test_word, x["mavzu"], x["til"], json.loads(x["natija"])["savollar"], b, kalit)
        nom = fayl_nomi(x["mavzu"], "test") + (" javoblar" if kalit else "") + ".docx"
        return web.Response(body=b.getvalue(), content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(nom)}"})
    if not x["fayl"] or not (FAYL / x["fayl"]).exists():
        raise Xato("Fayl muddati tugab, o'chirilgan.", 404)
    return web.FileResponse(FAYL / x["fayl"], headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(x['nom'])}"})


@yollar.post(r"/api/ish/{i:\d{1,15}}/havola")
async def ish_havola(q):
    x = ish_ol(q)
    if not x["natija"]:
        raise Xato("Bu ishni havola bilan ulashib bo'lmaydi.")
    return web.json_response({"havola": baza.havola(x["id"])})


@yollar.get(r"/api/ish/{i:\d{1,15}}/natijalar")
async def natijalar(q):
    return web.json_response(natija_yig(ish_ol(q)))


def natija_yig(x):
    u = baza.hammasi("SELECT kalit,ism,ball,n,ochdi,boshi,tugadi,javob FROM urinish WHERE ish=? ORDER BY tugadi IS NULL, ball DESC, tugadi-boshi LIMIT 500", x["id"])
    xato = []
    if x["tur"] == "test" and x["natija"]:
        for i, s in enumerate(json.loads(x["natija"])["savollar"]):
            j = [json.loads(y["javob"])[i] for y in u if y["tugadi"] and len(json.loads(y["javob"])) > i]
            if j and (n := sum(not a["ok"] for a in j)):
                xato.append({"n": i + 1, "s": s["s"], "foiz": round(100 * n / len(j))})
    for y in u:
        y.pop("javob")
    return {"odam": u, "xato": sorted(xato, key=lambda a: -a["foiz"])[:5]}


@yollar.post(r"/api/ish/{i:\d{1,15}}/amal")
async def ish_amal(q):
    x, j = ish_ol(q), await tana(q)
    if not x["natija"]:
        raise Xato("Bu ishni o'zgartirib bo'lmaydi.")
    a = j.get("amal")
    if a == "sozla":
        baza.sozlama_yoz(x["id"], sozlama_ol(j))
    elif a == "natija_ochir":
        baza.urinish_ochir(str(j.get("kalit")), x["id"])
    elif a in ("savol_ochir", "savol_yoz") and x["tur"] == "test":
        if baza.bitta("SELECT 1 FROM urinish WHERE ish=?", x["id"]):
            raise Xato("Bu testni yechib bo'lishgan. Savolni o'zgartirish uchun avval natijalarni o'chiring.")
        n = json.loads(x["natija"])
        i = j.get("n")
        if not isinstance(i, int) or not 0 <= i < len(n["savollar"]):
            raise Xato("Savol topilmadi.")
        if a == "savol_ochir":
            if len(n["savollar"]) < 2:
                raise Xato("Testda kamida bitta savol qolishi kerak.")
            n["savollar"].pop(i)
        else:
            s = n["savollar"][i]
            s["s"], s["i"] = matn(j, "s", 500) or s["s"], matn(j, "i", 500)
            if s.get("tur") == "o":
                s["j"] = [y.strip()[:100] for y in str(j.get("j") or "").split(";") if y.strip()][:8] or s["j"]
            else:
                if s.get("tur", "v") == "v":
                    v = [str(y).strip()[:300] for y in j.get("v") or []]
                    if len(v) != len(s["v"]) or not all(v) or len({y.lower() for y in v}) != len(v):
                        raise Xato("Variantlar bo'sh yoki bir xil bo'lmasin.")
                    s["v"] = v
                if isinstance(j.get("t"), int) and 0 <= j["t"] < len(s["v"]):
                    s["t"] = j["t"]
        baza.natija_yoz(x["id"], n)
    else:
        raise Xato("So'rov noto'g'ri.")
    return web.json_response({})


# ---------- test va krossvordni havola orqali yechish
def sodda(s):
    """Javobni solishtirish uchun: harf kattaligi, apostrof va tinish belgilari hisobga olinmaydi."""
    return " ".join(re.sub(r"[^\w\s.,]", "", str(s or "").lower()).replace(",", ".").split()).strip(".")


def masofa(a, b):
    q = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        o, q[0] = q[0], i
        for k, y in enumerate(b, 1):
            o, q[k] = q[k], min(q[k] + 1, q[k - 1] + 1, o + (x != y))
    return q[-1]


def ochiq_togri(javob, bor):
    a = sodda(javob)[:100]
    for y in map(sodda, bor):
        # raqamli javob aniq bo'lishi shart, so'zda mayda imlo xatosi kechiriladi
        chek = 0 if re.search(r"\d", y) or len(y) < 5 else 1 if len(y) < 9 else 2
        if a and (a == y or chek and masofa(a, y) <= chek):
            return True
    return False


def ommaviy_ol(q):
    chekla(f"om:{ip(q)}", 1500, 600)         # bitta sinf bitta internet manzilidan kirishi mumkin
    x = baza.bitta("SELECT * FROM ish WHERE havola=?", q.match_info["h"])
    if not x:
        raise Xato("Havola topilmadi.", 404)
    return x


@yollar.get("/api/ommaviy/{h}")
async def ommaviy(q):
    x = ommaviy_ol(q)
    n = json.loads(x["natija"])
    return web.json_response({"tur": x["tur"], "mavzu": x["mavzu"], "soni": len(n["savollar"] if x["tur"] == "test" else n["sozlar"]), "sozlama": {"rejim": "mashq", "vaqt": 0} | json.loads(x["sozlama"] or "{}")})


def vaziyat(u, x):
    """O'quvchiga hozir ko'rinadigan narsa. Javoblar hech qachon oldindan yuborilmaydi."""
    n, s = json.loads(x["natija"]), json.loads(x["sozlama"] or "{}")
    r = {"urinish": u["kalit"], "tur": x["tur"], "mavzu": x["mavzu"], "rejim": s.get("rejim", "mashq"), "ism": u["ism"], "ball": u["ball"], "tugadi": bool(u["tugadi"])}
    if x["tur"] == "krossvord":
        return r | {"tor": n | {"katak": [{"q": k["q"], "u": k["u"]} for k in n["katak"]]}, "ochdi": u["ochdi"], "jami": len(n["sozlar"])}
    r["jami"] = len(n["savollar"])
    if not u["tugadi"]:
        y = n["savollar"][u["n"]]
        r["savol"] = {"n": u["n"], "tur": y.get("tur", "v"), "s": y["s"], "v": y.get("v")}
        if s.get("vaqt"):
            r["savol"]["qoldi"] = max(0, round(u["savol_vaqt"] + s["vaqt"] - time.time(), 1))
    return r


@yollar.post("/api/ommaviy/{h}/boshla")
async def boshla(q):
    x = ommaviy_ol(q)
    chekla(f"bosh:{ip(q)}", 200, 600)
    return web.json_response(vaziyat(yechishni_boshla(x, matn(await tana(q), "ism", 60)), x))


def yechishni_boshla(x, ism):
    ism = re.sub(r"\s+", " ", ism).strip()[:60]
    if len(ism) < 3:
        raise Xato("Ism va familiyangizni yozing.")
    ismk = sodda(ism)
    if json.loads(x["sozlama"] or "{}").get("rejim") == "imtihon" and baza.bitta("SELECT 1 FROM urinish WHERE ish=? AND ismk=?", x["id"], ismk):
        raise Xato("Bu ism bilan imtihon boshlangan yoki yakunlangan. Xato bo'lsa, o'qituvchiga ayting: u natijani o'chirsa, qayta kira olasiz.", 409)
    if baza.bitta("SELECT COUNT(*) FROM urinish WHERE ish=?", x["id"])[0] >= 2000:
        raise Xato("Bu havolada urinishlar juda ko'payib ketgan.")
    k = baza.urinish_och(x["id"], ism, ismk)
    return baza.bitta("SELECT * FROM urinish WHERE kalit=?", k)


def urinish_ol(q):
    chekla(f"om:{ip(q)}", 1500, 600)
    u = baza.bitta("SELECT * FROM urinish WHERE kalit=?", q.match_info["k"])
    x = u and baza.bitta("SELECT * FROM ish WHERE id=?", u["ish"])
    if not x:
        raise Xato("Urinish topilmadi, uni o'qituvchi o'chirgan bo'lishi mumkin.", 404)
    return u, x


@yollar.get("/api/yech/{k}")
async def yech_holat(q):
    return web.json_response(vaziyat(*urinish_ol(q)))


@yollar.post("/api/yech/{k}")
async def yech(q):
    u, x = urinish_ol(q)
    j = await tana(q)
    if x["tur"] == "krossvord":
        if u["tugadi"]:
            raise Xato("Bu urinish yakunlangan.", 409)
        return kross_yech(u, json.loads(x["natija"]), j)
    return web.json_response(javob_ber(u, x, j.get("n"), j.get("a")))


def javob_ber(u, x, savol, a):
    """Bitta savolga javobni tekshirib yozadi. Vaqt va to'g'rilik shu yerda, serverda hisoblanadi."""
    if u["tugadi"]:
        raise Xato("Bu urinish yakunlangan.", 409)
    n, soz = json.loads(x["natija"]), json.loads(x["sozlama"] or "{}")
    if savol != u["n"]:
        raise Xato("Bu savolga javob berilgan. Sahifani yangilang.", 409)
    s = n["savollar"][u["n"]]
    kech = bool(soz.get("vaqt")) and time.time() > u["savol_vaqt"] + soz["vaqt"] + 4
    a = None if kech else a
    if s.get("tur") == "o":
        a = str(a or "")[:100]
        ok = ochiq_togri(a, s["j"])
        togri = s["j"][0]
    else:
        a = a if isinstance(a, int) and not isinstance(a, bool) else None
        ok, togri = a == s["t"], s["t"]
    javob = json.loads(u["javob"]) + [{"a": a, "ok": ok}]
    if not baza.urinish_javob(u["kalit"], u["n"], javob, u["ball"] + ok, u["n"] + 1 == len(n["savollar"])):
        raise Xato("Bu savolga javob berilgan. Sahifani yangilang.", 409)
    r = {"kech": kech, "tugadi": u["n"] + 1 == len(n["savollar"])}
    if soz.get("rejim") != "imtihon":
        r |= {"ok": ok, "togri": togri, "izoh": s.get("i", "")}
    return r


def kross_yech(u, n, j):
    norm = lambda s: re.sub("[’‘ʻʼ`´]", "'", str(s or "")).upper()
    if j.get("harf"):
        k = next((k for k in n["katak"] if f"{k['q']}-{k['u']}" == j["harf"]), None)
        if not k:
            raise Xato("Avval katakni tanlang.")
        baza.urinish_yoz(u["kalit"], ochdi=u["ochdi"] + 1)
        return web.json_response({"harf": k["h"], "ochdi": u["ochdi"] + 1})
    jv = j.get("javob") if isinstance(j.get("javob"), dict) else {}
    togri = {f"{k['q']}-{k['u']}" for k in n["katak"] if norm(jv.get(f"{k['q']}-{k['u']}")) == k["h"]}
    soz = sum(all((f"{s['q']}-{s['u'] + i}" if s["y"] == "g" else f"{s['q'] + i}-{s['u']}") in togri for i in range(s["uz"])) for s in n["sozlar"])
    tugadi = soz == len(n["sozlar"]) or j.get("yakun") is True
    baza.urinish_yoz(u["kalit"], ball=soz, **({"tugadi": time.time()} if tugadi else {}))
    return web.json_response({"togri": sorted(togri), "ball": soz, "jami": len(n["sozlar"]), "tugadi": tugadi})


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
            baza.zaxira()
            for f in baza.eskilar():
                (FAYL / f).unlink(missing_ok=True)
            await asyncio.sleep(6 * 3600)
    t = [asyncio.create_task(yur()), asyncio.create_task(tg.yur())]
    yield
    for x in t:
        x.cancel()
    await miya.yop()


def ilova():
    baza.ulan()
    baza.uzilganlar()
    import bot              # bot shu faylni chaqiradi, shuning uchun bu yerda ulanadi
    tg.ishlov = bot.yangilanish
    a = web.Application(middlewares=[qobiq], client_max_size=2**20)
    a.add_routes(yollar)
    a.router.add_get("/", bosh)
    a.router.add_get("/v/{h}", bosh)
    a.router.add_get("/t/{h}", bosh)
    a.router.add_static("/s/", SAYT)
    a.cleanup_ctx.append(tozalovchi)
    return a


class Yashir(logging.Formatter):
    """Kalit va token jurnalga tushmasin."""
    def format(self, r):
        t = super().format(r)
        for x in (S.TG_TOKEN, S.GEMINI_KEY, S.DEEPSEEK_KEY, S.KIMI_KEY, S.GROQ_KEY, S.MISTRAL_KEY, S.HF_KEY, S.PEXELS_KEY, S.ADMIN_PAROL):
            t = t.replace(x, "***") if x else t
        return t


def jurnal():
    S.MALUMOT.mkdir(parents=True, exist_ok=True)
    k = [logging.StreamHandler(), RotatingFileHandler(S.MALUMOT / "jurnal.txt", maxBytes=1_000_000, backupCount=1, encoding="utf-8")]
    for x in k:
        x.setFormatter(Yashir("%(asctime)s %(levelname)s %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=k)
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)


if __name__ == "__main__":
    jurnal()
    yoq = [k for k in ("GEMINI_KEY", "ADMIN_LOGIN", "ADMIN_PAROL") if not getattr(S, k)]
    if yoq:
        raise SystemExit(".env faylida to'ldirilmagan: " + ", ".join(yoq))
    web.run_app(ilova(), host=S.HOST, port=S.PORT)
