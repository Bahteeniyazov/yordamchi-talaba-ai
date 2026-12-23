"""Avtomatik sinov: python sinov/sinov.py"""
import asyncio
import json
import soxta  # noqa: F401  (Gemini o'rniga soxta javob qo'yadi)
import baza
import krossvord
import server
import sozlama as S
from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer

H = {"X-Talaba": "1"}


async def main():
    srv = TestServer(server.ilova())
    a, b, adm = TestClient(srv), TestClient(srv), TestClient(srv)
    await a.start_server()

    async def P(c, y, t, kod=200, h=H):
        r = await c.post("/api/" + y, headers=h, **({"data": t} if isinstance(t, FormData) else {"json": t}))
        j = await r.json()
        assert r.status == kod, (y, r.status, j)
        return j

    async def G(c, y, kod=200):
        r = await c.get("/api/" + y)
        assert r.status == kod, (y, r.status, await r.text())
        return await r.json()
    await P(a, "kirish", {"login": "ali", "parol": "12345678", "yangi": True}, 403, {})
    await P(a, "kirish", {"login": "ali", "parol": "123", "yangi": True}, 400)
    await P(a, "kirish", {"login": "ali", "parol": "12345678", "yangi": True})
    await P(b, "kirish", {"login": "vali", "parol": "12345678", "yangi": True})
    await P(b, "kirish", {"login": "ali", "parol": "87654321"}, 400)
    await P(b, "kirish", {"login": "admin", "parol": "admin12345", "yangi": True}, 400)
    await P(adm, "kirish", {"login": "admin", "parol": "admin12345"})
    T = {"tur": "test", "til": "uz", "hajm": "10 savol", "mavzu": "Bozor"}
    await P(a, "test", T, 402)
    await P(a, "toldirish", {"summa": -5}, 400)
    i = (await P(a, "toldirish", {"summa": 500000}))["id"]
    await G(a, "admin", 403)
    await P(a, "admin/toldirish", {"id": i, "ha": True}, 403)
    await P(adm, "admin/toldirish", {"id": i, "ha": True})
    await P(adm, "admin/toldirish", {"id": i, "ha": True}, 400)
    bal = lambda: baza.bitta("SELECT balans FROM odam WHERE login='ali'")[0]
    assert bal() == 500000

    async def kut(i):
        for _ in range(400):
            x = await G(a, f"ish/{i}")
            if x["holat"] != "jarayonda":
                return x
            await asyncio.sleep(.1)
        raise AssertionError("tugamadi")

    async def rejali(tur, til="uz", fayl=None, mavzu="Raqamli iqtisodiyot", **k):
        f = FormData(default_to_multipart=True)
        for x, y in dict(tur=tur, til=til, hajm=next(iter(S.TURLAR[tur]["hajm"])), mavzu=mavzu, otm="TIU", talaba="Ali", **k).items():
            f.add_field(x, y)
        if fayl:
            f.add_field("fayl", fayl[1], filename=fayl[0])
        r = await P(a, "reja", f)
        if k.get("ozim"):
            r["reja"] = "1. Birinchi\n- 1.1. ichki\n2) Ikkinchi"
        return await kut((await P(a, "ish", {"qoralama": r["id"], "mavzu": r["mavzu"], "reja": r["reja"]}))["id"])
    oldin, jami = bal(), 0
    for tur in server.REJALI:
        x = await rejali(tur, til=dict(zip(server.REJALI, ("uz", "uzk", "ru", "uz", "en", "kaa", "uz")))[tur], muqova="0")
        assert x["holat"] == "tayyor", x
        jami += x["narx"]
        r = await a.get(f"/api/ish/{x['id']}/fayl")
        assert r.status == 200 and (await r.read())[:2] == b"PK"
        assert (await b.get(f"/api/ish/{x['id']}/fayl")).status == 404
        print("ok", tur)
    assert bal() == oldin - jami
    assert (await rejali("mustaqil", ozim="1"))["holat"] == "tayyor"
    assert (await rejali("loyiha", mavzu="", fayl=("a.png", b"x" * 5_000_000), muqova="1"))["holat"] == "tayyor"
    f = FormData(default_to_multipart=True)
    for x, y in dict(T, tur="referat", hajm="8-10 bet").items():
        f.add_field(x, y)
    f.add_field("fayl", b"x" * 14 * 2**20, filename="a.png")
    await P(a, "reja", f, 413)
    # chiqmagan ish: pul qaytadi
    z = bal()
    x = await kut((await P(a, "test", T | {"mavzu": "XATO"}))["id"])
    assert x["holat"] == "xato" and bal() == z
    # parallel so'rovda ikki marta yechilmaydi
    r = await asyncio.gather(*[a.post("/api/test", json=T, headers=H) for _ in range(5)])
    assert sorted(y.status for y in r) == [200, 409, 409, 409, 409] and bal() == z - 3000
    x = await kut(next([await y.json() for y in r if y.status == 200].__iter__())["id"])
    await P(b, f"ish/{x['id']}/havola", {}, 404)
    h = (await P(a, f"ish/{x['id']}/havola", {}))["havola"]
    o = await G(b, "ommaviy/" + h)
    assert "t" not in o["natija"]["savollar"][0]
    k = [s["t"] for s in x["natija"]["savollar"]]
    assert (await P(b, "ommaviy/" + h, {"javob": k}))["ball"] == 10
    x = await kut((await P(a, "test", T | {"tur": "krossvord", "hajm": "15 so'z"}))["id"])
    h = (await P(a, f"ish/{x['id']}/havola", {}))["havola"]
    assert "h" not in (await G(b, "ommaviy/" + h))["natija"]["katak"][0]
    n = x["natija"]
    r = await P(b, "ommaviy/" + h, {"javob": {f"{c['q']}-{c['u']}": c["h"].lower() for c in n["katak"]}})
    assert len(r["togri"]) == r["jami"]
    assert krossvord.harflar("o‘g‘il", "uz") == ["O'", "G'", "I", "L"] and krossvord.harflar("san'at", "uz") == list("SANAT") and not krossvord.harflar("ikki so'z", "uz")
    # uzilish
    z = bal()
    baza.ish_boshla(baza.bitta("SELECT id FROM odam WHERE login='ali'")[0], "test", "x", "uz", 1000)
    baza.uzilganlar()
    baza.uzilganlar()
    assert bal() == z
    r = await a.get("/s/../.env")
    assert r.status == 404
    await P(adm, "admin/parol", {"login": "ali", "parol": "yangiparol"})
    await G(a, "ishlar", 401)
    print("Hammasi o'tdi", json.dumps({"balans": bal()}))
    for c in (a, b, adm):
        await c.close()

asyncio.run(main())
