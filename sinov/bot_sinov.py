"""Botni soxta Telegram bilan sinash: python sinov/bot_sinov.py"""
import asyncio
import soxta  # noqa: F401
import baza
import bot
import server
import sozlama as S
import tg

log, fayllar = [], []


async def sora(usul, tana=None, **k):
    if usul == "sendDocument":
        fayllar.append(next(f[0]["filename"] for f in tana._fields if "filename" in f[0]))
        return {}
    assert len((tana or {}).get("text", "")) <= 4096
    for q in ((tana or {}).get("reply_markup") or {}).get("inline_keyboard", []):
        for b in q:
            assert len(b.get("callback_data", "x").encode()) <= 64 and b["text"]
    log.append((usul, tana))
    return {"message_id": len(log)}


async def yukla(i):
    return b"x"
tg.sora, tg.yukla, tg._s, tg.nom = sora, yukla, 1, "sinov_bot"


server.chekla = lambda *a: None         # sinov odamdan tez yozadi


def C(tid):
    return {"id": tid, "type": "private"}


async def yoz(tid, t):
    await bot.yangilanish({"message": {"chat": C(tid), "from": {"id": tid}, "text": t}})


async def bos(tid, d):
    await bot.yangilanish({"callback_query": {"id": "1", "from": {"id": tid}, "data": d, "message": {"message_id": 1, "chat": C(tid)}}})


async def rasm(tid, **k):
    await bot.yangilanish({"message": {"chat": C(tid), "from": {"id": tid}, "photo": [{"file_id": "a", "file_size": 10}], **k}})


def oxir(n=1):
    return [t["text"] for u, t in log if u in ("sendMessage", "editMessageText")][-n]


async def kut():
    while server.vazifalar:
        await asyncio.sleep(.1)
bal = lambda tid: baza.bitta("SELECT balans FROM odam WHERE tg=?", tid)[0]


async def ish(tid, tur, mavzu="Bozor va narx\n6-sinf", *amal):
    await bos(tid, f"tur:{tur}")
    await bos(tid, "hajm:0")
    await bos(tid, "til:uz")
    if tur == "test":
        await bos(tid, "savol:a")
    await yoz(tid, mavzu)
    for a in amal:
        await bos(tid, a)
    n = len(fayllar)
    await bos(tid, "yoz")
    await kut()
    return len(fayllar) - n


async def main():
    baza.ulan()
    await yoz(1, "/start")
    assert bal(1) == 2000
    await ish(1, "kurs")
    assert "yetarli emas" in oxir()
    # Stars: ikki marta kelsa ham bir marta hisoblanadi, soxta narx rad etiladi
    t = {"telegram_payment_charge_id": "c1", "invoice_payload": "pul:250:40000", "total_amount": 250}
    for _ in range(2):
        await bot.yangilanish({"message": {"chat": C(1), "from": {"id": 1}, "successful_payment": t}})
    assert bal(1) == 42000
    await bot.yangilanish({"pre_checkout_query": {"id": "1", "invoice_payload": "pul:1:40000", "total_amount": 1}})
    assert log[-1][1]["ok"] is False
    for tur in ("slayd", "mustaqil", "referat", "maqola", "ilmiy", "dars", "krossvord"):
        z = bal(1)
        assert await ish(1, tur, *(["Bozor", "s:tarif", "s:snoska", "s:rasm", "s:dizayn"] if tur in ("slayd", "ilmiy") else [])) == 1, (tur, oxir())
        assert z - bal(1) == S.narx(tur, next(iter(S.TURLAR[tur]["hajm"])), "kuchli" if tur == "ilmiy" else "standart"), tur
        print("ok", tur)
    # reja tahriri va rasmdan loyiha
    await bos(1, "tur:loyiha")
    await bos(1, "hajm:0")
    await bos(1, "til:uz")
    await asyncio.gather(*[rasm(1, media_group_id="g") for _ in range(3)])
    assert len(bot.holat[1]["fayl"]) == 3
    await bos(1, "davom")
    await bos(1, "reja")
    await yoz(1, "Birinchi\n- ichki\nIkkinchi")
    assert bot.holat[1]["boblar"] == [("Birinchi", ["ichki"]), ("Ikkinchi", [])]
    await bos(1, "yoz")
    await kut()
    assert fayllar[-1].endswith(".docx")
    # xato: pul qaytadi
    z = bal(1)
    await ish(1, "test", "XATO mavzu")
    assert bal(1) == z and "Pul balansga qaytdi" in oxir(), (z, bal(1), oxir(), oxir(2), oxir(3))
    # test: imtihon, vaqt bilan
    await ish(1, "test", "Bozor", "s:rejim", "s:vaqt")
    i, h = baza.bitta("SELECT id,havola FROM ish WHERE tur='test' AND holat='tayyor'")
    assert f"start=t_{h}" in "".join(t.get("text", "") for _, t in log)
    import json
    sav = json.loads(baza.bitta("SELECT natija FROM ish WHERE id=?", i)[0])["savollar"]

    async def yech(tid, ism, togri):
        await yoz(tid, f"/start t_{h}")
        await yoz(tid, ism)
        for n, s in enumerate(sav):
            if tid not in bot.holat or bot.holat[tid].get("qadam") != "yech":
                break
            if s["tur"] == "o":
                await yoz(tid, "INFLATSIYA" if togri else "bilmayman")
            else:
                await bos(tid, f"j:{n}.{s['t'] if togri else (s['t'] + 1) % len(s['v'])}")
                await bos(tid, f"j:{n}.{s['t']}")          # ikkinchi bosish hisoblanmaydi
            await bos(tid, "keyingi")
    await yech(5, "Karimov Olim", True)
    assert "10 / 10" in oxir(), oxir()
    await yech(6, "Aliyev Vali", False)
    assert "0 / 10" in oxir()
    await yoz(7, f"/start t_{h}")
    await yoz(7, "karimov olim")
    assert "Bu ism bilan" in oxir()
    assert not baza.bitta("SELECT 1 FROM odam WHERE tg=5")          # o'quvchiga hisob ochilmaydi
    await bos(1, f"natija:{i}")
    assert "Karimov Olim: 10 / 10" in oxir() and "100%" not in oxir()
    await bos(5, f"natija:{i}")
    assert "topilmadi" in oxir()
    await bos(1, f"rejim:{i}")
    await yech(8, "Mashq Qiluvchi", True)
    assert "10 / 10" in oxir()
    # vaqt tugashi
    await yoz(9, f"/start t_{h}")
    await yoz(9, "Kech Qolgan")
    baza.urinish_yoz(bot.holat[9]["kalit"], savol_vaqt=0)
    await bot.vaqt_tugadi(9, bot.holat[9]["kalit"], 0, 0)
    assert "Vaqt tugadi" in oxir()
    for k in ("varaq", "kalit", "savollar", "vaqt"):
        await bos(1, f"{k}:{i}")
    # testga javob
    z = bal(1)
    await yoz(1, "💡 Testga javob")
    await yoz(1, "1. 2+2=? A)3 B)4")
    await bos(1, "javob")
    assert z - bal(1) == S.JAVOB_NARX
    await yoz(1, "👤 Ma'lumotlarim")
    await yoz(1, "TIU\n-\n23/19\nAli\n-")
    # egasi: botda hisobi bo'lsa ham admin hisobiga ulanadi va bepul ishlatadi
    a = baza.bitta("SELECT id FROM odam WHERE admin=1")[0]
    await yoz(2, "/start")
    await yoz(2, f"/start ulash_{baza.ulash_kod(a)}")
    assert "bot egasisiz" in oxir()
    assert await ish(2, "kurs") == 1
    await yoz(2, "/pul tg1 5000")
    assert "Bajarildi" in oxir()
    await yoz(2, "/qaytar c1")
    assert any(u == "refundStarPayment" for u, _ in log)
    await yoz(1, "/admin")
    assert "Foydalanuvchilar" not in oxir()
    for t in ("📁 Ishlarim", "💳 Balans", "/yordam", "/paysupport", "salom", "/kod"):
        await yoz(1, t)
    await bos(1, "hajm:0")
    assert "eskirgan" in oxir()
    # bepul rejim: egasi yoqadi, oddiy odamga kunlik chek ishlaydi
    await yoz(1, "/bepul")
    assert not S.BEPUL
    await yoz(2, "/bepul")
    assert S.BEPUL
    await yoz(20, "/start")
    assert "bepul" in oxir() and "Balans" not in str(log[-1])
    for n in range(S.KUNLIK):
        assert await ish(20, "slayd") == 1, oxir()
    assert bal(20) == S.SOVGA and "so'm" not in "".join(t.get("text", "") for _, t in log[-20:])
    assert await ish(20, "dars") == 0 and "Ertaga" in oxir()
    await yoz(21, "/start")
    assert await ish(21, "kurs") == 1 and await ish(21, "kurs") == 0 and await ish(21, "dars") == 1
    for n in range(S.KUNLIK + 1):
        assert await ish(2, "slayd") == 1
    await yoz(20, "💡 Testga javob")
    await yoz(20, "2+2")
    await bos(20, "javob")
    assert "Ertaga" in oxir()
    await yoz(2, "/pullik")
    assert not S.BEPUL and "4 490" in (await yoz(20, "/yordam") or oxir())
    n = len(log)
    await bot.yangilanish({"message": {"chat": {"id": -1, "type": "group"}, "from": {"id": 1}, "text": "salom"}})
    assert len(log) == n
    print("Bot sinovi o'tdi")
    for t in list(server.vazifalar):
        t.cancel()

asyncio.run(main())
