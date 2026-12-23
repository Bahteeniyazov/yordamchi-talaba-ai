"""Slaydlar uchun fotosurat topish. PEXELS_KEY bo'lsa Pexels, bo'lmasa kalitsiz Wikimedia Commons."""
import asyncio
import io
import logging
import re
import aiohttp
from PIL import Image
import sozlama as S

ULUSH = re.compile(r"^(cc0|public domain|pd|cc by(-sa)? \d)", re.I)
_navbat = asyncio.Semaphore(4)


async def _json(s, url, **k):
    async with s.get(url, **k) as r:
        r.raise_for_status()
        return await r.json()


async def _izla(s, sorov):
    """[(rasm manzili, muallif yozuvi)]"""
    if S.PEXELS_KEY:
        j = await _json(s, "https://api.pexels.com/v1/search", params={"query": sorov, "per_page": 5, "orientation": "portrait"}, headers={"Authorization": S.PEXELS_KEY})
        return [(p["src"]["large"], f"Foto: {p['photographer']}, Pexels") for p in j.get("photos", [])]
    j = await _json(s, "https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{sorov} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 12,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1280, "iiextmetadatafilter": "LicenseShortName|Artist"})
    n = []
    for p in sorted((j.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        i = (p.get("imageinfo") or [{}])[0]
        m = i.get("extmetadata") or {}
        lit = (m.get("LicenseShortName") or {}).get("value", "")
        if i.get("mime") == "image/jpeg" and i.get("width", 0) >= 900 and ULUSH.match(lit):
            kim = re.sub(r"<[^>]+>|\s+", " ", (m.get("Artist") or {}).get("value", "")).strip()[:50] or "Wikimedia Commons"
            n.append((i.get("thumburl") or i["url"], f"Foto: {kim}, {lit}"))
    return n


async def _bitta(s, sorov, bor):
    async with _navbat:
        try:
            for url, kim in await _izla(s, sorov):
                if url in bor:
                    continue
                bor.add(url)
                async with s.get(url) as r:
                    r.raise_for_status()
                    b = await r.content.read(12 * 2**20)
                def tayyorla():
                    with Image.open(io.BytesIO(b)) as im:
                        im = im.convert("RGB")
                        im.thumbnail((1600, 1600))
                        o = io.BytesIO()
                        im.save(o, "JPEG", quality=85)
                        return o.getvalue()
                return await asyncio.to_thread(tayyorla), kim
        except Exception as e:
            logging.warning("rasm topilmadi (%s): %s", sorov, type(e).__name__)
    return None


async def topla(sorovlar):
    """Har so'rovga (jpeg, muallif) yoki None. Internet bo'lmasa ham slayd rasmsiz chiqadi."""
    bor = set()
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25), trust_env=True, headers={"User-Agent": "YordamchiTalabaAI/2 (https://github.com/Bahteeniyazov/yordamchi-talaba-ai)"}) as s:
        async def bir(q):
            return await _bitta(s, q, bor) if q else None
        return await asyncio.gather(*[bir(q) for q in sorovlar])
