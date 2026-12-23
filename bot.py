"""Telegram bot: saytdagi hamma ish chat ichida. Hisob, balans va ishlar sayt bilan umumiy."""
import asyncio
import io
import json
import logging
import re
from collections import defaultdict
from pathlib import Path

import baza
import hujjat
import miya
import server as V
import sozlama as S
import tg

holat = {}                              # telegram id -> joriy suhbat
qulf = defaultdict(asyncio.Lock)
Xato = V.Xato
MENYU = [["📊 Slayd", "📝 Yozma ish"], ["✅ Test tuzish", "📚 Dars ishlanmasi"], ["🧩 Krossvord", "🖼 Loyiha ishi"],
         ["💡 Testga javob", "📁 Ishlarim"], ["💳 Balans", "👤 Ma'lumotlarim"]]
TUGMA_TUR = {"📊 Slayd": "slayd", "✅ Test tuzish": "test", "📚 Dars ishlanmasi": "dars", "🧩 Krossvord": "krossvord", "🖼 Loyiha ishi": "loyiha"}
YOZMA = ("mustaqil", "referat", "kurs", "maqola", "ilmiy")
SAVOL = {"v": "variantli", "t": "to'g'ri/noto'g'ri", "o": "ochiq", "a": "aralash"}
VAQT = [0, 20, 30, 45, 60, 90, 120]
DARAJA = ["oson", "o'rta", "qiyin"]
som = lambda n: f"{n:,} so'm".replace(",", " ")
narx_y = lambda n: f", {som(n)}" if n else ""


def tugma(*q):
    return {"inline_keyboard": [[{"text": a, **({"url": b} if b.startswith("https://") else {"callback_data": b})} for a, b in x] for x in q]}


BEKOR = [("Bekor qilish", "bekor")]


async def ayt(tid, matn, kb=None, menyu=False):
    x = {"chat_id": tid, "text": matn[:4096], "link_preview_options": {"is_disabled": True}}
    if menyu:
        kb = {"keyboard": [[{"text": y} for y in q if not (S.BEPUL and "Balans" in y)] for q in MENYU], "resize_keyboard": True}
    if kb:
        x["reply_markup"] = kb
    return await tg.sora("sendMessage", x)


async def tahrir(tid, mid, matn, kb=None):
    try:
        await tg.sora("editMessageText", {"chat_id": tid, "message_id": mid, "text": matn[:4096], **({"reply_markup": kb} if kb else {})})
    except RuntimeError:
        pass                            # matn o'zgarmagan yoki xabar o'chirilgan


def odam(tid):
    return baza.bitta("SELECT * FROM odam WHERE id=?", baza.tg_odam(tid))


# ---------- kirish nuqtasi ----------
async def yangilanish(u):
    if q := u.get("pre_checkout_query"):
        return await tolov_tekshir(q)
    c = u.get("callback_query")
    m = c.get("message") if c else u.get("message")
    if not m or m.get("chat", {}).get("type") != "private":
        return
    tid = (c or m)["from"]["id"]
    try:
        if c:
            z = asyncio.create_task(tugma_javobi(c["id"]))      # javobni kutib turmaydi
            V.vazifalar.add(z)
            z.add_done_callback(V.vazifalar.discard)
        if m.get("photo") or m.get("document"):
            if not c:
                return await fayl_keldi(tid, m)
        async with qulf[tid]:
            V.chekla(f"bot:{tid}", 60, 60)
            if c:
                await bosildi(tid, m["message_id"], c.get("data") or "")
            elif m.get("successful_payment"):
                await tolandi(tid, m["successful_payment"])
            elif m.get("text"):
                await matn_keldi(tid, m["text"].strip())
    except (Xato, V.konvert.KonvertXato) as e:
        kb = tugma([("💳 Balansni to'ldirish", "balans")]) if getattr(e, "kod", 0) == 402 else None
        await ayt(tid, str(e), kb)
    except Exception:
        logging.exception("bot")
        try:
            await ayt(tid, "Xatolik yuz berdi. Birozdan keyin qayta urinib ko'ring.", menyu=True)
        except Exception:
            pass


async def tugma_javobi(i):
    try:
        await tg.sora("answerCallbackQuery", {"callback_query_id": i})
    except Exception:
        pass                            # eskirgan tugma


# ---------- matn ----------
async def matn_keldi(tid, t):
    if t.startswith("/start"):
        return await start(tid, t[6:].strip())
    h = holat.get(tid) or {}
    if t in ("/yordam", "/help"):
        return await yordam(tid)
    if t == "/kod":
        return await ayt(tid, f"Saytga kirish kodi: {baza.tg_kod(tid)}\n5 daqiqa ishlaydi. Uni hech kimga bermang.")
    if t == "/paysupport":
        r = baza.hammasi("SELECT summa,stars,charge,holat FROM toldirish WHERE odam=? AND charge IS NOT NULL ORDER BY id DESC LIMIT 5", odam(tid)["id"])
        return await ayt(tid, f"To'lovda muammo bo'lsa, {S.ALOQA or 'administrator'} ga to'lov kodini yuboring." + "".join(f"\n\n{x['stars']} ⭐ = {som(x['summa'])}, {x['holat']}\nKod: {x['charge']}" for x in r))
    if t.startswith("/") and odam(tid)["admin"]:
        return await admin(tid, t)
    if t in TUGMA_TUR:
        return await tanla(tid, TUGMA_TUR[t])
    if t == "📝 Yozma ish":
        holat.pop(tid, None)
        return await ayt(tid, "Qaysi ish?", tugma(*[[(S.TURLAR[k]["nom"], f"tur:{k}")] for k in YOZMA]))
    if t == "💡 Testga javob":
        holat[tid] = {"qadam": "javob", "fayl": [], "matn": []}
        return await ayt(tid, "Test yoki savollarni yuboring: matn, rasm, PDF yoki Word. Javobini sababi bilan yozaman." + ("" if S.BEPUL or odam(tid)["admin"] else f"\nNarxi: {som(S.JAVOB_NARX)}"), tugma(BEKOR))
    if t == "📁 Ishlarim":
        return await ishlarim(tid)
    if t == "💳 Balans":
        return await balans(tid)
    if t == "👤 Ma'lumotlarim":
        holat[tid] = {"qadam": "titul"}
        x = V.titul_ol(odam(tid))
        return await ayt(tid, "Titul varaq uchun 5 qator qilib yuboring. Kerak bo'lmaganiga - qo'ying:\n\nO'quv yurti\nFakultet yoki kafedra\nGuruh yoki sinf\nIsm-familiyangiz\nO'qituvchi" + ("\n\nHozirgisi:\n" + "\n".join(y or "-" for y in x) if any(x) else ""), tugma(BEKOR))
    q = h.get("qadam")
    if q == "titul":
        x = [("" if y.strip() == "-" else y.strip()[:150]) for y in t.split("\n")]
        if len(x) != 5:
            return await ayt(tid, f"5 qator kerak, siz {len(x)} qator yubordingiz. Kerak bo'lmaganiga - qo'ying.")
        baza.titul(odam(tid)["id"], dict(zip(V.TITUL, x)))
        holat.pop(tid)
        return await ayt(tid, "Saqlandi. Keyingi ishlarning titul varag'iga qo'yaman.", menyu=True)
    if q == "ism":
        return await yech_boshla(tid, h, t)
    if q == "yech":
        return await yech_javob(tid, h["n"], t) if h.get("ochiq") else await ayt(tid, "Variantni tugmadan tanlang.")
    if q == "javob":
        h["matn"].append(t[:20000])
        return await ayt(tid, "Qabul qildim. Yana yuborishingiz yoki boshlashingiz mumkin.", tugma([("Javoblarni yozish", "javob")], BEKOR))
    if q == "mavzu":
        qator = t.split("\n", 1)
        h["p"]["mavzu"] = qator[0].strip()[:300]
        h["p"]["talab"] = qator[1].strip()[:3000] if len(qator) > 1 else ""
        return await davom(tid)
    if q == "reja":
        h["boblar"] = V.reja_oqi(t[:8000], h["p"]["tur"], h["p"]["hajm"])
        h["qadam"] = "tasdiq"
        return await tasdiq(tid)
    if q == "tasdiq":
        return await ayt(tid, "Yuqoridagi tugmalardan birini bosing yoki menyudan yangi ish boshlang.")
    await ayt(tid, "Pastdagi menyudan kerakli ishni tanlang.", menyu=True)


async def start(tid, a):
    if a.startswith("ulash_"):
        ok = baza.tg_ula(a[6:], tid)
        return await ayt(tid, ("Ulandi. " + ("Siz bot egasisiz, ishlar siz uchun bepul. Hisobot: /admin" if odam(tid)["admin"] else "Balans va ishlar sayt bilan umumiy.")) if ok
                         else "Havola eskirgan yoki bu Telegram boshqa hisobga ulangan.", menyu=True)
    if a.startswith("t_"):
        x = baza.bitta("SELECT * FROM ish WHERE havola=? AND tur='test'", a[2:])
        if not x:
            return await ayt(tid, "Test topilmadi. Havolani o'qituvchidan qaytadan so'rang.")
        h = holat.get(tid) or {}
        if h.get("qadam") == "yech" and h["ish"] == x["id"]:
            return await savol(tid)
        s = json.loads(x["sozlama"] or "{}")
        holat[tid] = {"qadam": "ism", "ish": x["id"]}
        return await ayt(tid, f"{x['mavzu']}\n\n{len(json.loads(x['natija'])['savollar'])} ta savol. " + (f"Har savolga {s['vaqt']} soniya. " if s.get("vaqt") else "")
                         + ("Imtihon: bir marta yechiladi, javobni o'zgartirib bo'lmaydi." if s.get("rejim") == "imtihon" else "Mashq: javob to'g'ri yoki xatoligi darhol ko'rinadi.")
                         + "\n\nBoshlash uchun ism va familiyangizni yozing. Natijangiz shu ism bilan o'qituvchiga ko'rinadi.")
    holat.pop(tid, None)
    uid = baza.tg_odam(tid, a[2:] if a.startswith("d_") else "")
    o = baza.bitta("SELECT * FROM odam WHERE id=?", uid)
    await ayt(tid, f"Assalomu alaykum! Men {S.NOM} botiman.\n\nMavzuni yozasiz, men slayd, mustaqil ish, kurs ishi, test yoki dars ishlanmasini tayyorlab, faylini shu yerga yuboraman.\n\n"
                   + ("Siz bot egasisiz. Boshqaruv: /admin" if o["admin"] else f"Bot hozir bepul: kuniga {S.KUNLIK} ta ish." if S.BEPUL else f"Balansingiz: {som(o['balans'])}") + "\n\nPastdan kerakli ishni tanlang.", menyu=True)
    if S.SAYT.startswith("https://"):
        await tg.sora("sendMessage", {"chat_id": tid, "text": "Saytda ham ishlatsa bo'ladi, balans umumiy.", "reply_markup": {"inline_keyboard": [[{"text": "Saytni ochish", "web_app": {"url": S.SAYT}}]]}})


async def yordam(tid):
    if S.BEPUL:
        q = [f"Bot hozir bepul. Kuniga {S.KUNLIK} ta ish, shundan {S.KUNLIK_KURS} tasi kurs ishi bo'lishi mumkin.", ""]
    else:
        q = ["Narxlar:"] + [f"{v['nom']}: " + ", ".join(f"{h} {som(n)}" for h, (_, n) in v["hajm"].items()) for v in S.TURLAR.values()]
        q += [f"Testga javob: {som(S.JAVOB_NARX)}", "", "Ish chiqmasa, pul balansga qaytadi."]
    q += [
          "Matnni sun'iy intellekt yozadi va u xato qilishi mumkin. Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring.",
          "Yuborgan matn, rasm va fayllaringiz ishni bajarish uchun tashqi AI xizmatlariga (" + ", ".join(miya.ailar()) + ") uzatiladi. Shaxsiy hujjat yubormang."]
    await ayt(tid, "\n".join(q), menyu=True)


async def admin(tid, t):
    q = t.split()
    if q[0] == "/pul" and len(q) == 3 and re.fullmatch(r"-?\d{1,8}", q[2]):
        x = baza.bitta("SELECT id FROM odam WHERE login=?", q[1].lower())
        if not x:
            raise Xato("Bunday login yo'q.")
        baza.pul(x["id"], int(q[2]))
        return await ayt(tid, f"Bajarildi. {q[1]} balansi: {som(baza.bitta('SELECT balans FROM odam WHERE id=?', x['id'])[0])}")
    if q[0] == "/qaytar" and len(q) == 2:
        x = baza.bitta("SELECT t.*,o.tg FROM toldirish t JOIN odam o ON o.id=t.odam WHERE charge=? AND holat='tasdiqlandi'", q[1])
        if not x:
            raise Xato("Bunday to'lov topilmadi yoki qaytarilgan.")
        await tg.sora("refundStarPayment", {"user_id": x["tg"], "telegram_payment_charge_id": x["charge"]})
        baza.stars_qaytdi(x["charge"])
        return await ayt(tid, f"{x['stars']} ⭐ qaytarildi.")
    if q[0] in ("/bepul", "/pullik"):
        baza.bepul_qil(q[0] == "/bepul")
        return await ayt(tid, f"Bot endi bepul: har odamga kuniga {S.KUNLIK} ta ish." if S.BEPUL else "Bot endi pullik: narxlar va balans yoqildi. Narxlar: /yordam", menyu=True)
    b = lambda s: baza.bitta(s)[0] or 0
    await ayt(tid, f"Rejim: {'bepul' if S.BEPUL else 'pullik'}\nAI: {miya.ai_holati()}\nFoydalanuvchilar: {b('SELECT COUNT(*) FROM odam')}\nStars tushumi: {b('SELECT SUM(stars) FROM toldirish WHERE holat=' + chr(39) + 'tasdiqlandi' + chr(39))} ⭐\n"
                   f"Tayyor ishlar: {b('SELECT COUNT(*) FROM ish WHERE holat=' + chr(39) + 'tayyor' + chr(39))}\nChiqmagan ishlar: {b('SELECT COUNT(*) FROM ish WHERE holat=' + chr(39) + 'xato' + chr(39))}\n\n"
                   "/bepul yoki /pullik – rejimni almashtirish\n/pul LOGIN SUMMA – balansga qo'shish (minus = ayirish)\n/qaytar KOD – Stars to'lovini qaytarish")


# ---------- ish tanlash ----------
async def tanla(tid, tur):
    holat[tid] = {"qadam": "hajm", "p": {"tur": tur}, "fayl": [], "band": False}
    o = odam(tid)
    v = S.TURLAR[tur]
    await ayt(tid, f"{v['nom']}. Hajmini tanlang:", tugma(*[[(h + ("" if o["admin"] else narx_y(S.narx(tur, h))), f"hajm:{i}")] for i, h in enumerate(v["hajm"])], BEKOR))


async def bosildi(tid, mid, d):
    k, _, q = d.partition(":")
    h = holat.get(tid) or {}
    if k == "bekor":
        if h.get("qadam") != "yech":
            holat.pop(tid, None)
        return await tahrir(tid, mid, "Bekor qilindi.")
    if k == "tur" and q in S.TURLAR:
        return await tanla(tid, q)
    if k == "balans":
        return await balans(tid)
    if k == "stars":
        return await stars(tid, int(q))
    if k == "ish":
        return await panel(tid, int(q))
    if k in ("kalit", "varaq", "natija", "rejim", "vaqt", "fayl", "savollar"):
        return await panel_amal(tid, mid, k, int(q))
    if k == "j":
        n, a = map(int, q.split("."))
        return await yech_javob(tid, n, a) if h.get("qadam") == "yech" else None
    if k == "keyingi":
        return await savol(tid) if h.get("qadam") == "yech" else None
    if k == "javob" and h.get("qadam") == "javob":
        return await javob_yoz(tid)
    p = h.get("p")
    if not p:
        return await ayt(tid, "Bu tugma eskirgan. Menyudan qaytadan boshlang.", menyu=True)
    if k == "hajm":
        p["hajm"] = list(S.TURLAR[p["tur"]]["hajm"])[int(q)]
        t = list(S.TILLAR.items())
        h["qadam"] = "til"
        return await tahrir(tid, mid, f"{S.TURLAR[p['tur']]['nom']}, {p['hajm']}. Qaysi tilda?", tugma(*[[(n, f"til:{x}") for x, n in t[i:i + 2]] for i in range(0, len(t), 2)], BEKOR))
    if k == "til" and q in S.TILLAR and p.get("hajm"):
        p["til"] = q
        h["qadam"] = "mavzu"
        if p["tur"] == "test":
            return await tahrir(tid, mid, "Savol turi qanday bo'lsin?", tugma([("Variantli", "savol:v"), ("To'g'ri / noto'g'ri", "savol:t")], [("Ochiq savol", "savol:o"), ("Aralash", "savol:a")], BEKOR))
        return await mavzu_sora(tid, mid, p)
    if k == "savol" and q in SAVOL:
        p["savol"] = q
        return await mavzu_sora(tid, mid, p)
    if k == "davom" and h.get("fayl") and h["qadam"] == "mavzu":
        return await davom(tid)
    if h["qadam"] != "tasdiq":
        return
    # tasdiqlash sahifasidagi sozlamalar
    if k == "s":
        if q == "tarif":
            p["tarif"] = "standart" if p["tarif"] == "kuchli" else "kuchli"
        elif q in ("snoska", "rasm"):
            p[q] = not p[q]
        elif q == "dizayn":
            x = list(S.DIZAYN)
            p["dizayn"] = x[(x.index(p["dizayn"]) + 1) % len(x)]
        elif q == "daraja":
            p["daraja"] = DARAJA[(DARAJA.index(p["daraja"]) + 1) % 3]
        elif q == "rejim":
            h["soz"]["rejim"] = "mashq" if h["soz"]["rejim"] == "imtihon" else "imtihon"
        elif q == "vaqt":
            h["soz"]["vaqt"] = VAQT[(VAQT.index(h["soz"]["vaqt"]) + 1) % len(VAQT)]
        return await tasdiq(tid, mid)
    if k == "reja":
        h["qadam"] = "reja"
        return await ayt(tid, "Rejani nusxalab, o'zgartirib qaytaring. " + ("Har qator bitta slayd sarlavhasi." if p["tur"] == "slayd" else "Har qator bitta bob, ichki bo'limni - bilan boshlang.") + "\n\n" + V.reja_matn(h["boblar"]))
    if k == "yoz":
        return await yozdir(tid, mid)


async def mavzu_sora(tid, mid, p):
    n = {"dars": "Dars mavzusini yozing.", "loyiha": "Mavzuni yozing yoki topshiriq rasmini yuboring.", "test": "Test mavzusini yozing yoki darslik sahifasini rasmga olib yuboring."}.get(p["tur"], "Mavzuni yozing. Rasm, PDF yoki Word asosida ham tayyorlayman.")
    await tahrir(tid, mid, n + ("\n\nIkkinchi qatordan fan, sinf va talablarni yozsangiz bo'ladi. Masalan:\nBozor va narx\nIqtisodiyot, 6-sinf, misollar ko'p bo'lsin"), tugma(BEKOR))


async def fayl_keldi(tid, m):
    h = holat.get(tid) or {}
    if h.get("qadam") not in ("mavzu", "javob"):
        return await ayt(tid, "Avval menyudan ishni tanlang, keyin rasm yoki faylni yuboring.", menyu=True)
    f = m["photo"][-1] if m.get("photo") else m["document"]
    k = ".jpg" if m.get("photo") else Path(f.get("file_name") or "").suffix.lower()
    if k not in V.MIME and k not in (".docx", ".pptx", ".txt"):
        return await ayt(tid, "Rasm (JPG, PNG), PDF, DOCX, PPTX yoki TXT yuboring.")
    if len(h["fayl"]) >= V.MAX_SONI or sum(x[2] for x in h["fayl"]) + (f.get("file_size") or 0) > V.MAX_JAMI:
        return await ayt(tid, f"{V.MAX_SONI} tagacha fayl, jami 13 MB qabul qilinadi.")
    h["fayl"].append((k, f["file_id"], f.get("file_size") or 0))
    izoh = (m.get("caption") or "").strip()
    if izoh and h["qadam"] == "mavzu":
        h["p"]["mavzu"], _, h["p"]["talab"] = (izoh + "\n").partition("\n")
        h["p"]["mavzu"], h["p"]["talab"] = h["p"]["mavzu"][:300], h["p"]["talab"].strip()[:3000]
    elif izoh:
        h["matn"].append(izoh)
    a = m.get("media_group_id")
    if a and h.get("albom") == a:
        return
    h["albom"] = a
    if a:
        await asyncio.sleep(1.5)        # albomning qolgan rasmlari kelsin
    if h["qadam"] == "javob":
        return await ayt(tid, "Qabul qildim. Yana yuborishingiz yoki boshlashingiz mumkin.", tugma([("Javoblarni yozish", "javob")], BEKOR))
    if h["p"]["tur"] in ("test", "krossvord", "dars") and not h["p"].get("mavzu"):
        return await ayt(tid, "Qabul qildim. Endi mavzusini yozing.", tugma(BEKOR))
    await ayt(tid, "Qabul qildim. Mavzuni ham yozishingiz yoki shu material bilan davom etishingiz mumkin.", tugma([("Davom etish", "davom")], BEKOR))


async def material(h):
    return await V.fayl_matni([(k, await tg.yukla(i)) for k, i, _ in h["fayl"]])


async def davom(tid):
    """Mavzu tayyor: reja tuziladi (kerak bo'lsa) va tasdiqlash ko'rsatiladi."""
    h = holat[tid]
    o, p = odam(tid), V.param_ol(h["p"] | {"rasm": "1", "daraja": "o'rta"}, tuple(S.TURLAR))
    h["p"], h["soz"] = p, {"rejim": "mashq", "vaqt": 0}
    V.pul_bor(o, p)
    if p["tur"] in V.REJALI:
        V.chekla(f"reja:{o['id']}", 12, 3600)
        x = await ayt(tid, "Reja tuzilyapti…")
        try:
            h["mat"], h["boblar"] = await V.reja_tuz(p, *await material(h))
        except Exception:
            h["qadam"] = "mavzu"
            raise
        await tahrir(tid, x["message_id"], "Reja tayyor.")
    h["qadam"] = "tasdiq"
    await tasdiq(tid)


async def tasdiq(tid, mid=None):
    h = holat[tid]
    p, o, soz = h["p"], odam(tid), h["soz"]
    ha = lambda x: "bor" if x else "yo'q"
    q = []
    if p["tur"] == "slayd":
        q = [[(f"Rasmlar: {ha(p['rasm'])}", "s:rasm"), (f"Dizayn: {S.DIZAYN[p['dizayn']]['nom']}", "s:dizayn")]]
    elif p["tur"] in S.KUCHLI_TUR:
        q = [[(f"Tarif: {p['tarif']}", "s:tarif"), (f"Snoska: {ha(p['snoska'])}", "s:snoska")]]
    elif p["tur"] == "test":
        q = [[(f"Qiyinligi: {p['daraja']}", "s:daraja"), (f"Rejim: {soz['rejim']}", "s:rejim")], [("Vaqt: " + (f"{soz['vaqt']} soniya" if soz["vaqt"] else "cheklanmagan"), "s:vaqt")]]
    if "boblar" in h:
        q.append([("Rejani o'zgartirish", "reja")])
    n = 0 if o["admin"] else S.narx(p["tur"], p["hajm"], p["tarif"])
    q.append([("Tayyorlash" + (f", {som(n)}" if n else ""), "yoz")])
    t = f"{S.TURLAR[p['tur']]['nom']}, {p['hajm']}, {S.TILLAR[p['til']]}" + (f", {SAVOL[p['savol']]}" if p["tur"] == "test" else "") + f"\nMavzu: {p['mavzu']}"
    if p["talab"]:
        t += f"\nTalab: {p['talab'][:300]}"
    if "boblar" in h:
        t += "\n\nReja:\n" + V.reja_matn(h["boblar"])
    if p["tur"] == "test" and soz["rejim"] == "imtihon":
        t += "\n\nImtihon: har kim bir marta yechadi, javoblar unga ko'rsatilmaydi."
    if p["tarif"] == "kuchli":
        t += "\n\nKuchli tarif: matn yozilgach tekshirilib, zaif joylari qayta yoziladi."
    if mid:
        return await tahrir(tid, mid, t, tugma(*q, BEKOR))
    await ayt(tid, t, tugma(*q, BEKOR))


async def yozdir(tid, mid):
    h, o = holat[tid], odam(tid)
    p = h["p"]
    if p["tur"] in V.REJALI:
        i = V.rejali_ish(o, p, h["mat"], h["boblar"])
    else:
        i = V.oddiy_ish(o, p, *await material(h), V.titul_ol(o), h["soz"])
    holat.pop(tid, None)
    await tahrir(tid, mid, f"{S.TURLAR[p['tur']]['nom']}: {p['mavzu']}")
    t = asyncio.create_task(kuzat(tid, i))
    V.vazifalar.add(t)
    t.add_done_callback(V.vazifalar.discard)


async def kuzat(tid, i):
    """Ish tugaguncha foizini ko'rsatib turadi."""
    try:
        m = (await ayt(tid, "Boshlandi…"))["message_id"]
        oxirgi = ""
        while True:
            x = baza.bitta("SELECT * FROM ish WHERE id=?", i)
            if x["holat"] != "jarayonda":
                break
            t = f"{x['izoh']}… {x['foiz']}%"
            if t != oxirgi:
                oxirgi = t
                await tahrir(tid, m, t)
            await asyncio.sleep(2.5)
        if x["holat"] == "xato":
            return await tahrir(tid, m, x["izoh"])
        await tahrir(tid, m, "Tayyor.")
        if x["tur"] == "test":
            await panel(tid, i)
    except Exception:
        logging.exception("kuzat")


# ---------- ishlarim, test paneli ----------
async def ishlarim(tid):
    r = baza.hammasi("SELECT id,tur,mavzu FROM ish WHERE odam=? AND holat='tayyor' AND tur<>'javob' ORDER BY id DESC LIMIT 10", odam(tid)["id"])
    await ayt(tid, "Oxirgi ishlaringiz:" if r else "Hali tayyor ish yo'q.", tugma(*[[(f"{S.TURLAR[x['tur']]['nom']}: {x['mavzu']}"[:60], f"ish:{x['id']}")] for x in r]) if r else None)


def meniki(tid, i):
    x = baza.bitta("SELECT * FROM ish WHERE id=? AND odam=? AND holat='tayyor'", i, odam(tid)["id"])
    if not x:
        raise Xato("Bunday ish topilmadi.")
    return x


async def panel(tid, i, mid=None):
    x = meniki(tid, i)
    if x["tur"] != "test":
        return await panel_amal(tid, None, "fayl", i)
    s = {"rejim": "mashq", "vaqt": 0} | json.loads(x["sozlama"] or "{}")
    t = (f"Test tayyor: {x['mavzu']}\n\nO'quvchilarga shu havolani yuboring, ular botda yechadi:\nhttps://t.me/{tg.nom}?start=t_{baza.havola(i)}\n\n"
         "Yuborishdan oldin savollarni o'qib chiqing.")
    kb = tugma([("Savollar va javoblar", f"savollar:{i}")], [("Natijalar", f"natija:{i}")], [("O'quvchi varaqasi", f"varaq:{i}"), ("Javoblar kaliti", f"kalit:{i}")],
               [(f"Rejim: {s['rejim']}", f"rejim:{i}"), ("Vaqt: " + (f"{s['vaqt']} s" if s["vaqt"] else "yo'q"), f"vaqt:{i}")])
    if mid:
        return await tahrir(tid, mid, t, kb)
    await ayt(tid, t, kb)


async def uzun(tid, t):
    while t:
        k = len(t) if len(t) <= 4000 else (t.rfind("\n", 1, 4000) if t.rfind("\n", 1, 4000) > 0 else 4000)
        await ayt(tid, t[:k])
        t = t[k:].lstrip("\n")


async def panel_amal(tid, mid, k, i):
    x = meniki(tid, i)
    if k == "fayl":
        y = V.FAYL / (x["fayl"] or "-")
        if not x["fayl"] or not y.exists():
            raise Xato("Fayl muddati tugab, o'chirilgan.")
        return await tg.hujjat_yubor(tid, y.read_bytes(), x["nom"])
    if x["tur"] != "test":
        return
    n = json.loads(x["natija"])["savollar"]
    if k in ("varaq", "kalit"):
        b = io.BytesIO()
        await asyncio.to_thread(hujjat.test_word, x["mavzu"], x["til"], n, b, k == "kalit")
        return await tg.hujjat_yubor(tid, b.getvalue(), V.fayl_nomi(x["mavzu"], "test") + (" javoblar" if k == "kalit" else "") + ".docx")
    if k == "savollar":
        return await uzun(tid, "\n\n".join(f"{j}. {s['s']}\nJavob: " + ("; ".join(s["j"]) if s.get("tur") == "o" else f"{s['v'][s['t']]} (boshqalari: {', '.join(v for z, v in enumerate(s['v']) if z != s['t'])})") for j, s in enumerate(n, 1)))
    if k == "natija":
        r = V.natija_yig(x)
        if not r["odam"]:
            return await ayt(tid, "Hali hech kim yechmagan.")
        q = [f"{x['mavzu']}: natijalar", ""] + [f"{j}. {u['ism']}: {u['ball']} / {len(n)}" + ("" if u["tugadi"] else " (tugatmagan)") for j, u in enumerate(r["odam"], 1)]
        if r["xato"]:
            q += ["", "Eng ko'p xato qilingan savollar:"] + [f"{s['n']}-savol, {s['foiz']}% xato: {s['s'][:120]}" for s in r["xato"]]
        return await uzun(tid, "\n".join(q))
    s = {"rejim": "mashq", "vaqt": 0} | json.loads(x["sozlama"] or "{}")
    if k == "rejim":
        s["rejim"] = "mashq" if s["rejim"] == "imtihon" else "imtihon"
    elif k == "vaqt":
        s["vaqt"] = VAQT[(VAQT.index(s["vaqt"]) + 1) % len(VAQT)]
    baza.sozlama_yoz(i, s)
    await panel(tid, i, mid)


# ---------- o'quvchi test yechadi ----------
async def yech_boshla(tid, h, ism):
    x = baza.bitta("SELECT * FROM ish WHERE id=?", h["ish"])
    u = V.yechishni_boshla(x, ism)
    holat[tid] = {"qadam": "yech", "ish": x["id"], "kalit": u["kalit"], "n": 0}
    await savol(tid)


async def savol(tid):
    h = holat[tid]
    u, x = baza.bitta("SELECT * FROM urinish WHERE kalit=?", h["kalit"]), baza.bitta("SELECT * FROM ish WHERE id=?", h["ish"])
    if not u or not x:
        holat.pop(tid, None)
        raise Xato("Bu urinish o'qituvchi tomonidan o'chirilgan.")
    v = V.vaziyat(u, x)
    if v["tugadi"]:
        holat.pop(tid, None)
        return await ayt(tid, f"Test tugadi. {v['ism']}, natijangiz: {v['ball']} / {v['jami']}\nNatija o'qituvchiga yuborildi.",
                         None if v["rejim"] == "imtihon" else tugma([("Qayta yechish", f"https://t.me/{tg.nom}?start=t_{x['havola']}")]))
    s = v["savol"]
    h["n"], h["ochiq"] = s["n"], s["tur"] == "o"
    t = f"{s['n'] + 1} / {v['jami']}" + (f"   {round(s['qoldi'])} soniya" if "qoldi" in s else "") + f"\n\n{s['s']}"
    if h["ochiq"]:
        await ayt(tid, t + "\n\nQisqa javob yozing.")
    else:
        await ayt(tid, t + "\n\n" + "\n".join(f"{'ABCD'[i]}) {y}" for i, y in enumerate(s["v"])), tugma([(("ABCD"[i] if len(s["v"]) > 2 else y), f"j:{s['n']}.{i}") for i, y in enumerate(s["v"])]))
    if "qoldi" in s:
        z = asyncio.create_task(vaqt_tugadi(tid, h["kalit"], s["n"], s["qoldi"] + 1))
        V.vazifalar.add(z)
        z.add_done_callback(V.vazifalar.discard)


async def vaqt_tugadi(tid, kalit, n, kut):
    await asyncio.sleep(kut)
    async with qulf[tid]:
        h = holat.get(tid) or {}
        if h.get("kalit") == kalit and h["n"] == n and not h.get("berildi") == n:
            try:
                await yech_javob(tid, n, None)
            except Exception:
                logging.exception("vaqt")


async def yech_javob(tid, n, a):
    h = holat[tid]
    if n != h["n"] or h.get("berildi") == n:
        return                          # eski savol tugmasi
    u, x = baza.bitta("SELECT * FROM urinish WHERE kalit=?", h["kalit"]), baza.bitta("SELECT * FROM ish WHERE id=?", h["ish"])
    if not u or not x:
        return await savol(tid)
    r = V.javob_ber(u, x, n, a)
    h["berildi"] = n
    if "ok" in r:                       # mashq rejimi
        s = json.loads(x["natija"])["savollar"][n]
        t = "To'g'ri." if r["ok"] else ("Vaqt tugadi. " if a is None or r["kech"] else "Xato. ") + "To'g'ri javob: " + (r["togri"] if s.get("tur") == "o" else s["v"][r["togri"]])
        await ayt(tid, t + (f"\n{r['izoh']}" if r["izoh"] else ""), tugma([("Natijani ko'rish" if r["tugadi"] else "Keyingi savol", "keyingi")]))
    else:
        await savol(tid)


# ---------- testga javob ----------
async def javob_yoz(tid):
    h, o = holat[tid], odam(tid)
    V.chek(o, "javob")
    narx = 0 if o["admin"] or S.BEPUL else S.JAVOB_NARX
    V.chekla(f"javob:{o['id']}", 30, 3600)
    i = baza.ish_boshla(o["id"], "javob", "Testga javob", "uz", narx)
    if i is None:
        raise Xato(f"Balans yetarli emas: narxi {som(narx)}, balansda {som(o['balans'])}.", 402)
    holat.pop(tid)
    m = await ayt(tid, "Savollar o'qilyapti…")
    try:
        koz, mt = await material(h)
        t = await miya.test_yech(koz, h["matn"] + mt)
        await uzun(tid, t)
        baza.ish_tayyor(i, None, None)
        await tahrir(tid, m["message_id"], "Tayyor. Muhim javoblarni o'zingiz ham tekshiring.")
    except Exception as e:
        logging.warning("testga javob: %s", e)
        baza.ish_bekor(i, "")
        raise Xato(V.sabab(e, "Javob tayyor bo'lmadi.") + (" Pul balansga qaytdi." if narx else "") + " Birozdan keyin qayta urinib ko'ring.")


# ---------- balans, Telegram Stars ----------
async def balans(tid):
    if S.BEPUL:
        return await ayt(tid, f"Bot hozir bepul, to'lov kerak emas. Kuniga {S.KUNLIK} ta ish tayyorlashingiz mumkin.", menyu=True)
    o = odam(tid)
    await ayt(tid, f"Balansingiz: {som(o['balans'])}\n\nTo'ldirish uchun paketni tanlang. To'lov Telegram Stars orqali.\n\n"
                   f"Do'stingiz shu havola bilan kirib, balansini birinchi marta to'ldirsa, sizga {som(S.TAKLIF)} qo'shiladi:\nhttps://t.me/{tg.nom}?start=d_{baza.taklif_kod(o['id'])}",
              tugma(*[[(f"{a} ⭐ = {som(b)}", f"stars:{i}")] for i, (a, b) in enumerate(S.STARS)]))


async def stars(tid, i):
    a, b = S.STARS[i]
    await tg.sora("sendInvoice", {"chat_id": tid, "title": f"Balansga {som(b)}", "description": f"{S.NOM} balansini to'ldirish", "payload": f"pul:{a}:{b}", "currency": "XTR", "prices": [{"label": som(b), "amount": a}]})


async def tolov_tekshir(q):
    ok = any(q["invoice_payload"] == f"pul:{a}:{b}" and q["total_amount"] == a for a, b in S.STARS)
    await tg.sora("answerPreCheckoutQuery", {"pre_checkout_query_id": q["id"], "ok": ok, **({} if ok else {"error_message": "Narx yangilangan. «Balans» bo'limidan qaytadan tanlang."})})


async def tolandi(tid, t):
    if baza.stars_tolov(odam(tid)["id"], t["telegram_payment_charge_id"], int(t["invoice_payload"].split(":")[2]), t["total_amount"]):
        await ayt(tid, f"To'lov qabul qilindi. Balansingiz: {som(odam(tid)['balans'])}", menyu=True)
