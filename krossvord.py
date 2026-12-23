"""So'zlarni to'rga joylashtiradi. g = gorizontal, v = vertikal."""
import random
import re

APOSTROF = "'’‘ʻʼ`´"

def harflar(soz, til):
    """O' va G' o'zbek lotinida bitta katakka yoziladi."""
    s = soz.strip().upper()
    for a in APOSTROF:
        s = s.replace(a, "'")
    if til in ("uz",):
        s = re.sub(r"(?<![OG])'", "", s)
    else:
        s = s.replace("'", "")
    h = re.findall(r"[^\W\d_]'?", s)
    return h if "".join(h) == s else []

def _bitta(sozlar, soni):
    tor, joy = {}, []

    def mumkin(h, q, u, y):
        dq, du = (0, 1) if y == "g" else (1, 0)
        if (q - dq, u - du) in tor or (q + dq * len(h), u + du * len(h)) in tor:
            return -1
        kes = 0
        for i, x in enumerate(h):
            a = (q + dq * i, u + du * i)
            if a in tor:
                if tor[a][0] != x or y in tor[a][1]:
                    return -1
                kes += 1
            elif (a[0] + du, a[1] + dq) in tor or (a[0] - du, a[1] - dq) in tor:
                return -1            # yonma-yon so'zlar tegib qolmasin
        return kes

    def qoy(n, h, q, u, y):
        for i, x in enumerate(h):
            a = (q, u + i) if y == "g" else (q + i, u)
            tor[a] = (x, tor.get(a, (x, ""))[1] + y)
        joy.append((n, h, q, u, y))

    for n, h in sozlar:
        if len(joy) == soni:
            break
        if not joy:
            qoy(n, h, 0, 0, "g")
            continue
        eng = None
        for (q, u), (x, yy) in list(tor.items()):
            for i, z in enumerate(h):
                if z != x or len(yy) > 1:
                    continue
                y = "v" if yy == "g" else "g"
                a = (q, u - i) if y == "g" else (q - i, u)
                k = mumkin(h, *a, y)
                if k < 1:
                    continue
                qs = [p[0] for p in tor] + [a[0], a[0] + (len(h) - 1) * (y == "v")]
                us = [p[1] for p in tor] + [a[1], a[1] + (len(h) - 1) * (y == "g")]
                eni, boy = max(us) - min(us) + 1, max(qs) - min(qs) + 1
                if max(eni, boy) <= 18:
                    b = k * 12 - max(eni, boy) + random.random()
                    if eng is None or b > eng[0]:
                        eng = (b, *a, y)
        if eng:
            qoy(n, h, *eng[1:])
    return tor, joy

def tuz(juft, til, soni):
    """juft: [(so'z, ta'rif)]. Kamida soni ta so'z joylashmasa None qaytaradi."""
    toza, bor = [], set()
    for soz, tarif in juft:
        h = harflar(soz, til)
        if 3 <= len(h) <= 14 and tarif and tuple(h) not in bor:
            bor.add(tuple(h))
            toza.append((tarif, h))
    eng = ({}, [])
    for _ in range(40):
        r = sorted(toza, key=lambda x: -len(x[1]) + random.random() * 5)
        t = _bitta(r, soni)
        if len(t[1]) > len(eng[1]):
            eng = t
        if len(eng[1]) >= soni:
            break
    tor, joy = eng
    if len(joy) < soni * .8:
        return None
    q0, u0 = min(q for q, _ in tor), min(u for _, u in tor)
    boshlar = {}
    for a in sorted({(q - q0, u - u0) for _, _, q, u, _ in joy}):
        boshlar[a] = len(boshlar) + 1
    return {"en": max(u for _, u in tor) - u0 + 1, "boy": max(q for q, _ in tor) - q0 + 1,
            "katak": [{"q": q - q0, "u": u - u0, "h": x} for (q, u), (x, _) in sorted(tor.items())],
            "sozlar": sorted(({"n": boshlar[q - q0, u - u0], "q": q - q0, "u": u - u0, "y": y, "uz": len(h), "t": t}
                              for t, h, q, u, y in joy), key=lambda s: (s["y"], s["n"]))}
