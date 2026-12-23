"""Ixtiyoriy Telegram bot: saytga kod bilan kirish va tayyor faylni botga yuborish. TG_TOKEN bo'lmasa ishlamaydi."""
import asyncio
import hashlib
import hmac
import json
import logging
import time
from urllib.parse import parse_qsl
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


def tekshir(data):
    """Mini App yuborgan ma'lumot haqiqatan Telegram'dan kelganini tekshiradi va foydalanuvchi ID sini qaytaradi."""
    try:
        d = dict(parse_qsl(data, keep_blank_values=True, strict_parsing=True))
        h = d.pop("hash")
        kalit = hmac.new(b"WebAppData", S.TG_TOKEN.encode(), hashlib.sha256).digest()
        kerak = hmac.new(kalit, "\n".join(f"{k}={v}" for k, v in sorted(d.items())).encode(), hashlib.sha256).hexdigest()
        if S.TG_TOKEN and hmac.compare_digest(kerak, h) and abs(time.time() - int(d["auth_date"])) < 3600:
            return int(json.loads(d["user"])["id"])
    except (KeyError, ValueError, TypeError):
        pass
    return None


async def xabar_kel(m):
    if m.get("chat", {}).get("type") != "private" or not m.get("text"):
        return
    tid, t = m["from"]["id"], m["text"].strip()
    if t.startswith("/start ulash_"):
        ok = baza.tg_ula(t[13:], tid)
        return await sora("sendMessage", {"chat_id": tid, "text": "Ulandi. Endi tayyor fayllar shu yerga ham keladi.\nSaytga kirish kodi: /kod" if ok else "Kod eskirgan yoki bu Telegram boshqa hisobga ulangan. Saytdagi Profil bo'limidan qaytadan urinib ko'ring."})
    if t == "/kod":
        return await sora("sendMessage", {"chat_id": tid, "text": f"Saytga kirish kodi: {baza.tg_kod(tid)}\n5 daqiqa ishlaydi. Uni hech kimga bermang."})
    x = {"chat_id": tid, "text": f"{S.NOM}\n\nMavzuni yozing: slayd, mustaqil ish, test yoki dars ishlanmasi tayyor bo'ladi. Fayl shu yerga keladi.\n\n/kod – kompyuterda saytga kirish kodi"}
    if S.SAYT.startswith("https://"):
        x["reply_markup"] = {"inline_keyboard": [[{"text": "Saytni ochish", "web_app": {"url": S.SAYT}}]]}
    await sora("sendMessage", x)


async def yur():
    global nom, _s
    if not S.TG_TOKEN:
        return
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=70), trust_env=True) as _s:
        keyingi = 0
        while True:
            try:
                if not nom:
                    u = (await sora("getMe"))["username"]
                    await sora("setMyCommands", {"commands": [{"command": "start", "description": "Boshlash"}, {"command": "kod", "description": "Saytga kirish kodi"}]})
                    if S.SAYT.startswith("https://"):
                        await sora("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Sayt", "web_app": {"url": S.SAYT}}})
                    nom = u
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
