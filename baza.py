import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
import sozlama as S

_c = None

def ulan():
    global _c
    S.MALUMOT.mkdir(parents=True, exist_ok=True)
    (S.MALUMOT / "fayl").mkdir(exist_ok=True)
    _c = sqlite3.connect(S.MALUMOT / "baza.db", isolation_level=None)
    _c.row_factory = sqlite3.Row
    _c.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS odam(id INTEGER PRIMARY KEY, login TEXT UNIQUE, parol TEXT, balans INTEGER NOT NULL DEFAULT 0, titul TEXT DEFAULT '{}', admin INTEGER DEFAULT 0, vaqt REAL);
    CREATE TABLE IF NOT EXISTS sessiya(kalit TEXT PRIMARY KEY, odam INTEGER, muddat REAL);
    CREATE TABLE IF NOT EXISTS qoralama(id TEXT PRIMARY KEY, odam INTEGER, param TEXT, mat TEXT, vaqt REAL);
    CREATE TABLE IF NOT EXISTS ish(id INTEGER PRIMARY KEY, odam INTEGER, tur TEXT, mavzu TEXT, narx INTEGER, holat TEXT, foiz INTEGER DEFAULT 0, izoh TEXT DEFAULT '',
        til TEXT, fayl TEXT, nom TEXT, natija TEXT, havola TEXT UNIQUE, vaqt REAL);
    CREATE TABLE IF NOT EXISTS toldirish(id INTEGER PRIMARY KEY, odam INTEGER, summa INTEGER, holat TEXT, vaqt REAL);
    CREATE TABLE IF NOT EXISTS urinish(kalit TEXT PRIMARY KEY, ish INTEGER, ism TEXT, ismk TEXT, n INTEGER DEFAULT 0, javob TEXT DEFAULT '[]', savol_vaqt REAL, boshi REAL, tugadi REAL, ball INTEGER DEFAULT 0, ochdi INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS tgkod(kod TEXT PRIMARY KEY, odam INTEGER, tur TEXT, muddat REAL);
    CREATE TABLE IF NOT EXISTS sozlash(k TEXT PRIMARY KEY, v TEXT);
    CREATE INDEX IF NOT EXISTS ish_odam ON ish(odam, id);
    CREATE INDEX IF NOT EXISTS urinish_ish ON urinish(ish);
    """)
    # eski bazaga yangi ustunlar
    for j, u in (("odam", "rol TEXT DEFAULT ''"), ("odam", "taklif INTEGER"), ("odam", "taklif_kod TEXT"), ("odam", "tg INTEGER"), ("toldirish", "charge TEXT"), ("toldirish", "stars INTEGER"), ("ish", "sozlama TEXT DEFAULT '{}'")):
        if u.split()[0] not in {x["name"] for x in _c.execute(f"PRAGMA table_info({j})")}:
            _c.execute(f"ALTER TABLE {j} ADD COLUMN {u}")
    _c.execute("CREATE UNIQUE INDEX IF NOT EXISTS toldirish_charge ON toldirish(charge)")
    _c.execute("CREATE UNIQUE INDEX IF NOT EXISTS odam_tg ON odam(tg)")
    _c.execute("CREATE UNIQUE INDEX IF NOT EXISTS odam_taklif ON odam(taklif_kod)")
    b = bitta("SELECT v FROM sozlash WHERE k='bepul'")
    if b:
        S.BEPUL = b["v"] == "1"
    if S.ADMIN_LOGIN and S.ADMIN_PAROL:
        _c.execute("INSERT OR IGNORE INTO odam(login,parol,vaqt) VALUES(?,?,?)", (S.ADMIN_LOGIN, xesh(S.ADMIN_PAROL), time.time()))
        _c.execute("UPDATE odam SET admin=(login=?)", (S.ADMIN_LOGIN,))
        o = bitta("SELECT parol FROM odam WHERE login=?", S.ADMIN_LOGIN)
        if not mos(S.ADMIN_PAROL, o["parol"]):
            _c.execute("UPDATE odam SET parol=? WHERE login=?", (xesh(S.ADMIN_PAROL), S.ADMIN_LOGIN))

def bitta(s, *a):
    return _c.execute(s, a).fetchone()

def hammasi(s, *a):
    return [dict(x) for x in _c.execute(s, a)]

def xesh(p):
    t = os.urandom(16)
    return t.hex() + ":" + hashlib.scrypt(p.encode(), salt=t, n=2**14, r=8, p=1).hex()

def mos(p, x):
    t, h = x.split(":")
    return hmac.compare_digest(hashlib.scrypt(p.encode(), salt=bytes.fromhex(t), n=2**14, r=8, p=1).hex(), h)

def royxat(login, xeshlangan, taklif_kod=""):
    t = bitta("SELECT id FROM odam WHERE taklif_kod=?", taklif_kod) if taklif_kod else None
    try:
        return _c.execute("INSERT INTO odam(login,parol,balans,vaqt,taklif) VALUES(?,?,?,?,?)", (login, xeshlangan, S.SOVGA, time.time(), t["id"] if t else None)).lastrowid
    except sqlite3.IntegrityError:
        return None

def _k(k):
    return hashlib.sha256(k.encode()).hexdigest()

def sessiya_och(uid):
    k = secrets.token_urlsafe(32)
    _c.execute("INSERT INTO sessiya VALUES(?,?,?)", (_k(k), uid, time.time() + 30 * 86400))
    return k

def sessiya(k):
    return bitta("SELECT o.* FROM sessiya s JOIN odam o ON o.id=s.odam WHERE s.kalit=? AND s.muddat>?", _k(k), time.time()) if k else None

def sessiya_yop(k):
    _c.execute("DELETE FROM sessiya WHERE kalit=?", (_k(k),))

def parol_almashtir(login, xeshlangan):
    o = bitta("SELECT id FROM odam WHERE login=?", login)
    if o:
        _c.execute("UPDATE odam SET parol=? WHERE id=?", (xeshlangan, o["id"]))
        _c.execute("DELETE FROM sessiya WHERE odam=?", (o["id"],))
    return bool(o)

def titul(uid, t):
    _c.execute("UPDATE odam SET titul=? WHERE id=?", (json.dumps(t, ensure_ascii=False), uid))

def qoralama(uid, param, mat):
    i = secrets.token_urlsafe(12)
    _c.execute("DELETE FROM qoralama WHERE vaqt<?", (time.time() - 86400,))
    _c.execute("INSERT INTO qoralama VALUES(?,?,?,?,?)", (i, uid, json.dumps(param, ensure_ascii=False), mat, time.time()))
    return i

def ish_boshla(uid, tur, mavzu, til, narx, sozlama="{}"):
    """Pulni band qiladi. Yetmasa None."""
    if _c.execute("UPDATE odam SET balans=balans-? WHERE id=? AND balans>=?", (narx, uid, narx)).rowcount == 0:
        return None
    return _c.execute("INSERT INTO ish(odam,tur,mavzu,til,narx,sozlama,holat,izoh,vaqt) VALUES(?,?,?,?,?,?,'jarayonda','Boshlandi',?)", (uid, tur, mavzu, til, narx, sozlama, time.time())).lastrowid

def ish_holat(i, foiz, izoh):
    _c.execute("UPDATE ish SET foiz=MAX(foiz,?), izoh=? WHERE id=? AND holat='jarayonda'", (foiz, izoh, i))

def ish_tayyor(i, fayl, nom, natija=None):
    _c.execute("UPDATE ish SET holat='tayyor',foiz=100,izoh='',fayl=?,nom=?,natija=? WHERE id=? AND holat='jarayonda'",
               (fayl, nom, json.dumps(natija, ensure_ascii=False) if natija else None, i))

def ish_bekor(i, izoh):
    """Ish chiqmadi: pul bir marta qaytadi."""
    _c.execute("BEGIN IMMEDIATE")
    if _c.execute("UPDATE ish SET holat='xato',izoh=? WHERE id=? AND holat='jarayonda'", (izoh, i)).rowcount:
        _c.execute("UPDATE odam SET balans=balans+(SELECT narx FROM ish WHERE id=?) WHERE id=(SELECT odam FROM ish WHERE id=?)", (i, i))
    _c.execute("COMMIT")

def uzilganlar():
    for x in hammasi("SELECT id FROM ish WHERE holat='jarayonda'"):
        ish_bekor(x["id"], "Server qayta ishga tushdi, qaytadan boshlang. Pul yechilgan bo'lsa, balansga qaytdi.")

def havola(i):
    _c.execute("UPDATE ish SET havola=? WHERE id=? AND havola IS NULL", (secrets.token_urlsafe(9), i))
    return bitta("SELECT havola FROM ish WHERE id=?", i)["havola"]

def eskilar():
    """Muddati o'tgan fayllarni o'chirish uchun ro'yxat qaytaradi."""
    r = hammasi("SELECT id,fayl FROM ish WHERE fayl IS NOT NULL AND vaqt<?", time.time() - S.SAQLASH_KUN * 86400)
    for x in r:
        _c.execute("UPDATE ish SET fayl=NULL WHERE id=?", (x["id"],))
    _c.execute("DELETE FROM sessiya WHERE muddat<?", (time.time(),))
    return [x["fayl"] for x in r]

def toldirish_sora(uid, summa):
    if bitta("SELECT COUNT(*) n FROM toldirish WHERE odam=? AND holat='kutilmoqda'", uid)["n"] >= 3:
        return None
    return _c.execute("INSERT INTO toldirish(odam,summa,holat,vaqt) VALUES(?,?,'kutilmoqda',?)", (uid, summa, time.time())).lastrowid

def toldirish_hal(i, ha):
    _c.execute("BEGIN IMMEDIATE")
    n = _c.execute("UPDATE toldirish SET holat=? WHERE id=? AND holat='kutilmoqda'", ("tasdiqlandi" if ha else "rad etildi", i)).rowcount
    if n and ha:
        # do'st birinchi marta to'ldirsa, taklif qilganga bonus
        _c.execute("""UPDATE odam SET balans=balans+? WHERE id=(SELECT o.taklif FROM toldirish t JOIN odam o ON o.id=t.odam WHERE t.id=?
            AND (SELECT COUNT(*) FROM toldirish WHERE odam=o.id AND holat='tasdiqlandi')=1)""", (S.TAKLIF, i))
        _c.execute("UPDATE odam SET balans=balans+(SELECT summa FROM toldirish WHERE id=?) WHERE id=(SELECT odam FROM toldirish WHERE id=?)", (i, i))
    _c.execute("COMMIT")
    return bool(n)

def rol(uid, r):
    _c.execute("UPDATE odam SET rol=? WHERE id=?", (r, uid))

def taklif_kod(uid):
    _c.execute("UPDATE odam SET taklif_kod=? WHERE id=? AND taklif_kod IS NULL", (secrets.token_hex(4), uid))
    return bitta("SELECT taklif_kod FROM odam WHERE id=?", uid)[0]

def natija_yoz(i, natija):
    _c.execute("UPDATE ish SET natija=? WHERE id=?", (json.dumps(natija, ensure_ascii=False), i))

def sozlama_yoz(i, s):
    _c.execute("UPDATE ish SET sozlama=? WHERE id=?", (json.dumps(s), i))

# ---------- Telegram
def _kod_yoz(kod, uid, tur, soniya):
    _c.execute("DELETE FROM tgkod WHERE muddat<? OR (odam=? AND tur=?)", (time.time(), uid, tur))
    _c.execute("INSERT INTO tgkod VALUES(?,?,?,?)", (_k(kod), uid, tur, time.time() + soniya))
    return kod

def ulash_kod(uid, soniya=900):
    return _kod_yoz(secrets.token_urlsafe(16), uid, "ulash", soniya)

def kod_ol(kod, tur):
    """Kod bir marta ishlaydi."""
    x = bitta("SELECT odam FROM tgkod WHERE kod=? AND tur=? AND muddat>?", _k(kod), tur, time.time())
    if x:
        _c.execute("DELETE FROM tgkod WHERE kod=?", (_k(kod),))
    return x["odam"] if x else None

def tg_ula(kod, tid):
    eski = bitta("SELECT * FROM odam WHERE tg=?", tid)
    if eski and not eski["login"].startswith("tg"):
        return False
    uid = kod_ol(kod, "ulash")
    if uid:
        if eski:
            # botda o'zi ochilgan hisob: puli (sovg'adan tashqari) va ishlari asosiy hisobga o'tadi
            _c.execute("UPDATE odam SET tg=NULL,balans=0 WHERE id=?", (eski["id"],))
            _c.execute("UPDATE odam SET balans=balans+? WHERE id=?", (max(0, eski["balans"] - S.SOVGA), uid))
            _c.execute("UPDATE ish SET odam=? WHERE odam=?", (uid, eski["id"]))
            _c.execute("UPDATE toldirish SET odam=? WHERE odam=?", (uid, eski["id"]))
        _c.execute("UPDATE odam SET tg=? WHERE id=?", (tid, uid))
    return bool(uid)

def tg_uz(uid):
    _c.execute("UPDATE odam SET tg=NULL WHERE id=?", (uid,))

def tg_odam(tid, taklif=""):
    """Telegram egasining hisobi, bo'lmasa yangi ochiladi."""
    o = bitta("SELECT id FROM odam WHERE tg=?", tid)
    if o:
        uid = o["id"]
    else:
        uid = royxat(f"tg{tid}", xesh(secrets.token_urlsafe(24)), taklif) or royxat(f"tg{tid}_{secrets.token_hex(2)}", xesh(secrets.token_urlsafe(24)))
        _c.execute("UPDATE odam SET tg=? WHERE id=?", (tid, uid))
    return uid

def tg_kod(tid):
    return _kod_yoz(f"{secrets.randbelow(10**8):08d}", tg_odam(tid), "kirish", 300)

# ---------- test yechish
def urinish_och(ish, ism, ismk):
    k = secrets.token_urlsafe(18)
    h = time.time()
    _c.execute("INSERT INTO urinish(kalit,ish,ism,ismk,savol_vaqt,boshi) VALUES(?,?,?,?,?,?)", (k, ish, ism, ismk, h, h))
    return k

def urinish_yoz(k, **m):
    _c.execute(f"UPDATE urinish SET {','.join(x + '=?' for x in m)} WHERE kalit=?", (*m.values(), k))

def urinish_javob(k, n, javob, ball, tugadi):
    """n - kutilgan savol raqami: bitta savolga ikki marta javob yozilmaydi."""
    h = time.time()
    return _c.execute("UPDATE urinish SET n=n+1,javob=?,ball=?,savol_vaqt=?,tugadi=? WHERE kalit=? AND n=? AND tugadi IS NULL",
                      (json.dumps(javob, ensure_ascii=False), ball, h, h if tugadi else None, k, n)).rowcount == 1

def urinish_ochir(k, ish):
    _c.execute("DELETE FROM urinish WHERE kalit=? AND ish=?", (k, ish))

def zaxira():
    """Bazaning kunlik nusxasi, oxirgi 7 kun saqlanadi."""
    p = S.MALUMOT / "zaxira"
    p.mkdir(exist_ok=True)
    y = p / f"baza-{time.strftime('%Y-%m-%d')}.db"
    if not y.exists():
        n = sqlite3.connect(y)
        with n:
            _c.backup(n)
        n.close()
        for e in sorted(p.glob("baza-*.db"))[:-7]:
            e.unlink()

def stars_tolov(uid, charge, summa, stars):
    """Telegram Stars to'lovi. Bir to'lov ikki marta hisoblanmaydi."""
    n = _c.execute("INSERT OR IGNORE INTO toldirish(odam,summa,holat,vaqt,charge,stars) VALUES(?,?,'kutilmoqda',?,?,?)", (uid, summa, time.time(), charge, stars))
    return n.rowcount == 1 and toldirish_hal(n.lastrowid, True)

def stars_qaytdi(charge):
    x = bitta("SELECT * FROM toldirish WHERE charge=? AND holat='tasdiqlandi'", charge)
    if x:
        _c.execute("UPDATE toldirish SET holat='qaytarildi' WHERE id=?", (x["id"],))
        _c.execute("UPDATE odam SET balans=MAX(0,balans-?) WHERE id=?", (x["summa"], x["odam"]))

def pul(uid, summa):
    _c.execute("UPDATE odam SET balans=MAX(0,balans+?) WHERE id=?", (summa, uid))

def bepul_qil(ha):
    S.BEPUL = ha
    _c.execute("INSERT INTO sozlash VALUES('bepul',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", ("1" if ha else "0",))

def kunlik(uid):
    """Oxirgi 24 soatda boshlangan ishlar: (jami, kurs ishi). Chiqmaganlari hisoblanmaydi."""
    x = bitta("SELECT COUNT(*) n, COALESCE(SUM(tur='kurs'),0) k FROM ish WHERE odam=? AND holat<>'xato' AND vaqt>?", uid, time.time() - 86400)
    return x["n"], x["k"]
