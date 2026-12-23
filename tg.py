"""Ixtiyoriy Telegram bot: saytga kod bilan kirish va tayyor faylni botga yuborish. TG_TOKEN bo'lmasa ishlamaydi."""
import asyncio
import logging
import aiohttp
import baza
import sozlama as S

nom = ""
_s = None


async def sora(usul, tana=None, **k):
    async with _s.post(f"https://api.telegram.org/bot{S.TG_TOKEN}/{usul}", **({"data": tana} if isinstance(tana, aiohttp.FormData) else {"json": tana or {}}), **k) as r:
        j = await r.json(content_type=None)
        if not j.get("ok"):
            raise RuntimeError(f"{usul}: {j.get('description')}")
        return j["result"]


async def xabar_kel(m):
    if m.get("chat", {}).get("type") != "private" or not m.get("text"):
        return
    tid, t = m["from"]["id"], m["text"].strip()
    if t.startswith("/start ulash_"):
        ok = baza.tg_ula(t[13:], tid)
        return await sora("sendMessage", {"chat_id": tid, "text": "Ulandi. Endi tayyor fayllar shu yerga ham keladi.\nSaytga kirish kodi: /kod" if ok else "Kod eskirgan yoki bu Telegram boshqa hisobga ulangan. Saytdagi Profil bo'limidan qaytadan urinib ko'ring."})
    if t == "/kod":
        return await sora("sendMessage", {"chat_id": tid, "text": f"Saytga kirish kodi: {baza.tg_kod(tid)}\n5 daqiqa ishlaydi. Uni hech kimga bermang."})
    await sora("sendMessage", {"chat_id": tid, "text": f"{S.NOM}\n\n/kod – saytga kirish kodini olish. Hisobingiz bo'lmasa, o'zi ochiladi."})


async def yur():
    global nom, _s
    if not S.TG_TOKEN:
        return
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=70), trust_env=True) as _s:
        keyingi = 0
        while True:
            try:
                nom = nom or (await sora("getMe"))["username"]
                for u in await sora("getUpdates", {"offset": keyingi, "timeout": 50, "allowed_updates": ["message"]}):
                    keyingi = u["update_id"] + 1
                    try:
                        await xabar_kel(u.get("message") or {})
                    except Exception:
                        logging.exception("telegram xabari")
            except Exception as e:
                # xato matnida token bo'lishi mumkin, faqat turi yoziladi
                logging.warning("telegram: %s", str(e) if isinstance(e, RuntimeError) else type(e).__name__)
                await asyncio.sleep(10)


async def fayl(uid, yol, fnom):
    o = baza.bitta("SELECT tg FROM odam WHERE id=?", uid)
    if not (_s and nom and o and o["tg"]):
        return
    try:
        d = aiohttp.FormData()
        d.add_field("chat_id", str(o["tg"]))
        d.add_field("caption", "Ishingiz tayyor. Topshirishdan oldin o'qib chiqing.")
        d.add_field("document", yol.read_bytes(), filename=fnom)
        await sora("sendDocument", d)
    except Exception as e:
        logging.warning("telegram fayl: %s", type(e).__name__)
