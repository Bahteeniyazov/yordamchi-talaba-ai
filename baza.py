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
    CREATE INDEX IF NOT EXISTS ish_odam ON ish(odam, id);
    """)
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

def royxat(login, xeshlangan):
    try:
        return _c.execute("INSERT INTO odam(login,parol,balans,vaqt) VALUES(?,?,?,?)", (login, xeshlangan, S.SOVGA, time.time())).lastrowid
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

def ish_boshla(uid, tur, mavzu, til, narx):
    """Pulni band qiladi. Yetmasa None."""
    if _c.execute("UPDATE odam SET balans=balans-? WHERE id=? AND balans>=?", (narx, uid, narx)).rowcount == 0:
        return None
    return _c.execute("INSERT INTO ish(odam,tur,mavzu,til,narx,holat,izoh,vaqt) VALUES(?,?,?,?,?,'jarayonda','Boshlandi',?)", (uid, tur, mavzu, til, narx, time.time())).lastrowid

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
        ish_bekor(x["id"], "Server qayta ishga tushdi. Pul balansga qaytdi, qaytadan boshlang.")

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
        _c.execute("UPDATE odam SET balans=balans+(SELECT summa FROM toldirish WHERE id=?) WHERE id=(SELECT odam FROM toldirish WHERE id=?)", (i, i))
    _c.execute("COMMIT")
    return bool(n)
