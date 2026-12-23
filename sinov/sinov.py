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
    def F(*d, fayl=None, **k):
        f = FormData(default_to_multipart=True)
        for x, y in {**{a: b for z in d for a, b in z.items()}, **k}.items():
            f.add_field(x, str(y))
        if fayl:
            f.add_field("fayl", fayl[1], filename=fayl[0])
        return f
    await P(a, "kirish", {"login": "ali", "parol": "12345678", "yangi": True}, 403, {})
    await P(a, "kirish", {"login": "ali", "parol": "123", "yangi": True}, 400)
    await P(a, "kirish", {"login": "ali", "parol": "12345678", "yangi": True})
    await P(b, "kirish", {"login": "vali", "parol": "12345678", "yangi": True})
    await P(b, "kirish", {"login": "ali", "parol": "87654321"}, 400)
    await P(b, "kirish", {"login": "admin", "parol": "admin12345", "yangi": True}, 400)
    await P(adm, "kirish", {"login": "admin", "parol": "admin12345"})
    T0 = {"tur": "test", "til": "uz", "hajm": "10 savol", "mavzu": "Bozor"}
    await P(a, "test", F(T0, hajm="30 savol"), 402)
    await P(a, "toldirish", {"summa": -5}, 400)
    i = (await P(a, "toldirish", {"summa": 500000}))["id"]
    await G(a, "admin", 403)
    await P(a, "admin/toldirish", {"id": i, "ha": True}, 403)
    await P(adm, "admin/toldirish", {"id": i, "ha": True})
    await P(adm, "admin/toldirish", {"id": i, "ha": True}, 400)
    bal = lambda: baza.bitta("SELECT balans FROM odam WHERE login='ali'")[0]
    assert bal() == 502000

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
    for x, y in dict(T0, tur="referat", hajm="8-10 bet").items():
        f.add_field(x, y)
    f.add_field("fayl", b"x" * 14 * 2**20, filename="a.png")
    await P(a, "reja", f, 413)
    # kuchli tarif, snoska
    z = bal()
    x = await rejali("kurs", tarif="kuchli", snoska="1", til="de")
    assert x["holat"] == "tayyor" and z - bal() == S.narx("kurs", "20-25 bet", "kuchli") > S.narx("kurs", "20-25 bet")
    # chiqmagan ish: pul qaytadi
    z = bal()
    x = await kut((await P(a, "test", F(T0, mavzu="XATO")))["id"])
    assert x["holat"] == "xato" and bal() == z
    # parallel so'rovda ikki marta yechilmaydi
    r = await asyncio.gather(*[a.post("/api/test", data=F(T0), headers=H) for _ in range(5)])
    assert sorted(y.status for y in r) == [200, 409, 409, 409, 409] and bal() == z - 2000
    x = await kut(next(iter([await y.json() for y in r if y.status == 200]))["id"])
    await P(b, f"ish/{x['id']}/havola", {}, 404)

    async def test_yech(savol, rejim, vaqt, ism, tanla):
        x = await kut((await P(a, "test", F(T0, savol=savol, rejim=rejim, vaqt=vaqt, hajm="20 savol", fayl=("a.png", b"x"))))["id"])
        h = (await P(a, f"ish/{x['id']}/havola", {}))["havola"]
        o = await G(b, "ommaviy/" + h)
        assert "savollar" not in o and o["soni"] == 20
        u = await P(b, f"ommaviy/{h}/boshla", {"ism": ism})
        while not u["tugadi"]:
            s = u["savol"]
            assert not {"t", "j", "i"} & set(s)
            y = x["natija"]["savollar"][s["n"]]
            r = await P(b, "yech/" + u["urinish"], {"n": s["n"], "a": tanla(y)})
            assert ("ok" in r) == (rejim == "mashq")
            await P(b, "yech/" + u["urinish"], {"n": s["n"], "a": 0}, 409)
            u = await G(b, "yech/" + u["urinish"])
        return x, h, u
    togri = lambda y: "INFLATSIYA!" if y["tur"] == "o" else y["t"]
    x, h, u = await test_yech("a", "mashq", 0, "Olim Karimov", togri)
    assert u["ball"] == 20, u
    x, h, u = await test_yech("a", "imtihon", 30, "Olim Karimov", lambda y: togri(y) if y["tur"] == "v" else None)
    assert u["ball"] == 10
    await P(b, f"ommaviy/{h}/boshla", {"ism": "olim  KARIMOV"}, 409)
    n = await G(a, f"ish/{x['id']}/natijalar")
    assert n["odam"][0]["ball"] == 10 and n["xato"][0]["foiz"] == 100
    await G(b, f"ish/{x['id']}/natijalar", 404)
    await P(a, f"ish/{x['id']}/amal", {"amal": "savol_ochir", "n": 0}, 400)
    await P(b, f"ish/{x['id']}/amal", {"amal": "natija_ochir", "kalit": u["urinish"]}, 404)
    await P(a, f"ish/{x['id']}/amal", {"amal": "natija_ochir", "kalit": u["urinish"]})
    await P(a, f"ish/{x['id']}/amal", {"amal": "savol_ochir", "n": 0})
    await P(a, f"ish/{x['id']}/amal", {"amal": "savol_yoz", "n": 0, "s": "Yangi", "v": ["a", "b", "c", "d"], "t": 2, "i": ""})
    y = (await G(a, f"ish/{x['id']}"))["natija"]["savollar"]
    assert len(y) == 19 and y[0]["s"] == "Yangi" and y[0]["t"] == 2
    # vaqt tugasa, to'g'ri javob ham o'tmaydi
    u = await P(b, f"ommaviy/{h}/boshla", {"ism": "Kech Qolgan"})
    baza.urinish_yoz(u["urinish"], savol_vaqt=0)
    assert (await P(b, "yech/" + u["urinish"], {"n": 0, "a": 2}))["kech"] and (await G(b, "yech/" + u["urinish"]))["ball"] == 0
    for q in ("", "?kalit=1"):
        assert (await (await a.get(f"/api/ish/{x['id']}/fayl{q}")).read())[:2] == b"PK"
    assert server.ochiq_togri("o‘simlik", ["O'simlik"]) and not server.ochiq_togri("1991", ["1992"]) and not server.ochiq_togri("", ["a"]) and not server.ochiq_togri("suv", ["sut"])
    assert (await kut((await P(a, "test", F(T0, tur="dars", hajm="45 daqiqa", sinf="6-sinf")))["id"]))["holat"] == "tayyor"
    # krossvord
    x = await kut((await P(a, "test", F(T0, tur="krossvord", hajm="15 so'z")))["id"])
    h = (await P(a, f"ish/{x['id']}/havola", {}))["havola"]
    u = await P(b, f"ommaviy/{h}/boshla", {"ism": "Olim Karimov"})
    assert "h" not in u["tor"]["katak"][0]
    n = x["natija"]
    assert (await P(b, "yech/" + u["urinish"], {"harf": f"{n['katak'][0]['q']}-{n['katak'][0]['u']}"}))["harf"] == n["katak"][0]["h"]
    r = await P(b, "yech/" + u["urinish"], {"javob": {f"{c['q']}-{c['u']}": c["h"].lower() for c in n["katak"]}})
    assert r["tugadi"] and r["ball"] == r["jami"]
    assert krossvord.harflar("o‘g‘il", "uz") == ["O'", "G'", "I", "L"] and krossvord.harflar("san'at", "uz") == list("SANAT") and not krossvord.harflar("ikki so'z", "uz")
    # taklif: bonus faqat birinchi to'ldirishda, bir marta
    kod, z = (await G(a, "profil"))["taklif"], bal()
    c = TestClient(srv)
    await P(c, "kirish", {"login": "dost", "parol": "12345678", "yangi": True, "taklif": kod})
    assert bal() == z
    for _ in range(2):
        i = (await P(c, "toldirish", {"summa": 5000}))["id"]
        await P(adm, "admin/toldirish", {"id": i, "ha": True})
    assert bal() == z + S.TAKLIF and (await G(a, "profil"))["faol"] == 1
    # Telegram: ulash va kod bir marta ishlaydi
    k = baza.ulash_kod(baza.bitta("SELECT id FROM odam WHERE login='ali'")[0])
    assert baza.tg_ula(k, 777) and not baza.tg_ula(k, 778)
    k, d = baza.tg_kod(777), TestClient(srv)
    assert (await P(d, "kirish_kod", {"kod": k}))["odam"]["login"] == "ali"
    await P(d, "kirish_kod", {"kod": k}, 400)
    # Mini App imzosi
    import hashlib, hmac, time, tg
    from urllib.parse import urlencode
    S.TG_TOKEN = "1:sinov"

    def imzo(uid, vaqt, token="1:sinov"):
        m = {"auth_date": str(int(vaqt)), "user": json.dumps({"id": uid, "first_name": "A&B"}), "signature": "x"}
        k = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        return urlencode(m | {"hash": hmac.new(k, "\n".join(f"{x}={y}" for x, y in sorted(m.items())).encode(), hashlib.sha256).hexdigest()})
    assert (await P(d, "kirish_tg", {"data": imzo(777, time.time())}))["odam"]["login"] == "ali"
    assert (await P(d, "kirish_tg", {"data": imzo(999, time.time())}))["odam"]["login"] == "tg999"
    for y in (imzo(777, time.time() - 9999), imzo(777, time.time(), "2:x"), imzo(5, time.time()).replace("%22id%22%3A+5", "%22id%22%3A+777"), "", "hash=1"):
        await P(d, "kirish_tg", {"data": y}, 400)
    S.TG_TOKEN = ""
    assert tg.tekshir(imzo(777, time.time(), "")) is None
    baza.tg_uz(baza.bitta("SELECT id FROM odam WHERE login='ali'")[0])
    await P(a, "profil", {"eski": "xato", "yangi": "yangiparol"}, 400)
    await P(a, "profil", {"rol": "oqituvchi"})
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
    assert list((S.MALUMOT / 'zaxira').glob('*.db'))
    print("Hammasi o'tdi", json.dumps({"balans": bal()}))
    for y in (a, b, adm, c, d):
        await y.close()

asyncio.run(main())
