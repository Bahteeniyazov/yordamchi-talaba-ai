"""Ixtiyoriy Telegram bot: saytga kod bilan kirish va tayyor faylni botga yuborish. TG_TOKEN bo'lmasa ishlamaydi."""
import asyncio
import hashlib
import hmac
import json
import logging
import socket
import time
from urllib.parse import parse_qsl
import aiohttp
import baza
import sozlama as S

nom = ""
_s = None
_v = set()


async def sora(usul, tana=None, **k):
    bosh = time.monotonic()
    async with _s.post(f"https://api.telegram.org/bot{S.TG_TOKEN}/{usul}", **({"data": tana} if isinstance(tana, aiohttp.FormData) else {"json": tana or {}}), **k) as r:
        j = await r.json(content_type=None)
        if usul != "getUpdates" and time.monotonic() - bosh > 1:
            logging.info("Telegram %s: %.1f s", usul, time.monotonic() - bosh)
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


async def ishlov(u):
    """Kelgan xabarni qayta ishlovchi. Uni server.py bot.py dagi funksiyaga almashtiradi."""


async def yukla(fayl_id):
    f = await sora("getFile", {"file_id": fayl_id})
    async with _s.get(f"https://api.telegram.org/file/bot{S.TG_TOKEN}/{f['file_path']}") as r:
        r.raise_for_status()
        return await r.read()


async def hujjat_yubor(tid, baytlar, fnom, izoh="", **k):
    d = aiohttp.FormData()
    d.add_field("chat_id", str(tid))
    if izoh:
        d.add_field("caption", izoh)
    d.add_field("document", baytlar, filename=fnom)
    return await sora("sendDocument", d, **k)


async def yur():
    global nom, _s
    if not S.TG_TOKEN:
        return
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=70), trust_env=True, connector=aiohttp.TCPConnector(family=socket.AF_INET, keepalive_timeout=90, ttl_dns_cache=600)) as _s:
        keyingi = 0
        while True:
            try:
                if not nom:
                    u = (await sora("getMe"))["username"]
                    await sora("setMyCommands", {"commands": [{"command": "start", "description": "Boshlash"}, {"command": "yordam", "description": "Narxlar va yordam"}, {"command": "paysupport", "description": "To'lov bo'yicha yordam"}]})
                    if S.SAYT.startswith("https://"):
                        await sora("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Sayt", "web_app": {"url": S.SAYT}}})
                    nom = u
                    print(f"\nBOT ISHLAYAPTI: https://t.me/{nom}")
                    a = baza.bitta("SELECT id,tg FROM odam WHERE admin=1")
                    if a and not a["tg"]:
                        print(f"Siz bot egasi ekaningizni bildirish uchun shu havolani o'z Telegramingizda oching (1 soat ishlaydi, hech kimga bermang):\nhttps://t.me/{nom}?start=ulash_{baza.ulash_kod(a['id'], 3600)}\n")
                for u in await sora("getUpdates", {"offset": keyingi, "timeout": 50, "allowed_updates": ["message", "callback_query", "pre_checkout_query"]}):
                    keyingi = u["update_id"] + 1
                    t = asyncio.create_task(ishlov(u))       # uzoq ish boshqa odamlarni kutdirmasin
                    _v.add(t)
                    t.add_done_callback(_v.discard)
            except Exception as e:
                # xato matnida token bo'lishi mumkin, faqat turi yoziladi
                logging.warning("telegram: %s", str(e) if isinstance(e, RuntimeError) else type(e).__name__)
                await asyncio.sleep(10)


async def fayl(uid, yol, fnom):
    o = baza.bitta("SELECT tg FROM odam WHERE id=?", uid)
    if not (_s and nom and o and o["tg"]):
        return
    try:
        await hujjat_yubor(o["tg"], yol.read_bytes(), fnom, "Tayyor. Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring.")
    except Exception as e:
        logging.warning("telegram fayl: %s", type(e).__name__)
