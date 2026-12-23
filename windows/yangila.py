"""Saytning oxirgi versiyasini GitHub'dan oladi. .env va malumot papkasiga tegmaydi."""
import io
import shutil
import socket
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

MANZIL = "https://github.com/Bahteeniyazov/yordamchi-talaba-ai/archive/refs/heads/main.zip"
P = Path(__file__).parent.parent if Path(__file__).parent.name == "windows" else Path(__file__).parent

for port in (8000, 8001):
    with socket.socket() as s:
        s.settimeout(.5)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            sys.exit("Sayt hozir ishlab turibdi. Uning qora oynasini yoping, keyin qaytadan urinib ko'ring.")
print("Yangi versiya yuklanyapti...")
try:
    with urllib.request.urlopen(MANZIL, timeout=60) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
except Exception as e:
    sys.exit(f"Yuklab bo'lmadi ({type(e).__name__}). Internetni tekshirib, qayta urinib ko'ring.")
with tempfile.TemporaryDirectory() as t:
    z.extractall(t)
    yangi = next(Path(t).iterdir())
    if not (yangi / "server.py").exists():
        sys.exit("Yuklangan fayl noto'g'ri, hech narsa o'zgartirilmadi.")
    if (P / "malumot" / "baza.db").exists():
        shutil.copytree(P / "malumot", P / "malumot_zaxira", dirs_exist_ok=True, ignore=shutil.ignore_patterns("fayl"))
    for x in yangi.iterdir():
        if x.name in (".env", "malumot"):
            continue
        shutil.copytree(x, P / x.name, dirs_exist_ok=True) if x.is_dir() else shutil.copy2(x, P / x.name)
for f in ("boshla.py", "yangila.py", "internet.py", "ai_qosh.py"):
    shutil.copy2(P / "windows" / f, P / f)
print("Tayyor, sayt yangilandi. Endi saytni oching.")
