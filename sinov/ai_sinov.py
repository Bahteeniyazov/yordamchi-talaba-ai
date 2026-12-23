"""Zaxira AI'ga o'tishni sinash: python sinov/ai_sinov.py"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

os.environ.update(GEMINI_KEY="g", DEEPSEEK_KEY="d", GROQ_KEY="q", MALUMOT=tempfile.mkdtemp())
sys.path.insert(0, str(Path(__file__).parent.parent))
import miya
import sozlama as S
from aiohttp import web

yol, rejim = [], {}


async def h(q):
    nom, j = q.match_info["n"], await q.json()
    yol.append(nom)
    kod, tana = rejim.get(nom, (200, None))
    if kod != 200:
        return web.json_response(tana or {"error": {"message": "x"}}, status=kod)
    if nom == "G":
        return web.json_response({"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": '{"a":"G"}'}]}}]})
    assert q.headers["Authorization"] == {"D": "Bearer d", "Q": "Bearer q"}[nom] 
    c = j["messages"][0]["content"]
    return web.json_response({"choices": [{"finish_reason": "stop", "message": {"content": '{"a":"%s%s"}' % (nom, "rasm" if isinstance(c, list) else "pdf" if "SALOM" in c else "")}}]})


async def main():
    a = web.Application(client_max_size=10**8)
    a.router.add_post("/{n}", h)
    r = web.AppRunner(a)
    await r.setup()
    await web.TCPSite(r, "127.0.0.1", 8097).start()
    miya.URL = "http://127.0.0.1:8097/G?{}"
    S.ZAXIRA["DeepSeek"]["url"], S.ZAXIRA["Groq"]["url"] = "http://127.0.0.1:8097/D", "http://127.0.0.1:8097/Q"

    async def s(*f):
        yol.clear()
        return (await miya.sora("json", f, json_kerak=True))["a"], "".join(yol)
    assert await s() == ("G", "G")
    kun = {"error": {"message": "q", "details": [{"quotaId": "GenerateRequestsPerDayPerProject"}]}}
    rejim["G"] = (429, kun)
    assert await s() == ("D", "GD")                 # so'rovning o'zi zaxiraga o'tadi
    assert await s() == ("D", "D")                  # keyingilari Gemini'ni kutmaydi
    assert "to'xtagan" in miya.ai_holati()
    assert await s(("image/png", b"x")) == ("Drasm", "D")
    import pymupdf
    d = pymupdf.open()
    d.new_page().insert_text((50, 50), "SALOM")
    assert await s(("application/pdf", d.tobytes())) == ("Dpdf", "D")
    rejim["D"] = (402, None)
    assert await s() == ("Q", "DQ")
    miya._dam.clear()
    rejim["Q"] = (429, {"error": {"message": "Rate limit reached: tokens per day"}})
    for _ in range(2):
        try:
            await s()
            raise AssertionError
        except miya.MiyaLimit:
            pass
    miya._dam.clear()
    rejim.clear()
    rejim["G"] = (503, None)
    assert await s() == ("D", "GGD")                # vaqtincha nosozlik
    miya._dam.clear()
    rejim.update(G=(429, kun), D=(400, {"error": {"message": "Unknown parameter: thinking"}}))
    assert await s() == ("Q", "GDDQ") and S.ZAXIRA["DeepSeek"].pop("oddiy")
    miya._dam.clear()
    rejim.pop("D")
    rejim["G"] = (400, {"error": {"message": "API key not valid"}})
    assert await s() == ("D", "GD")
    await miya.yop()
    await r.cleanup()
    print("AI sinovi o'tdi")

asyncio.run(main())
