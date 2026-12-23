"""Saytni vaqtincha internetga chiqaradi (Cloudflare Quick Tunnel). Kompyuter yoniq turganda ishlaydi, manzil har safar yangi bo'ladi."""
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

P = Path(__file__).parent.parent if Path(__file__).parent.name == "windows" else Path(__file__).parent
TUNNEL = os.getenv("TUNNEL") or str(P.parent / "tunnel" / "cloudflared.exe")
MANZIL = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")
os.chdir(P)


def band():
    with socket.socket() as s:
        s.settimeout(.5)
        return s.connect_ex(("127.0.0.1", 8000)) == 0


env = P / ".env"
if not env.exists():
    sys.exit("Avval «Saytni ochish» faylini ishga tushirib, sozlab oling.")
if not Path(TUNNEL).exists():
    sys.exit("tunnel papkasida cloudflared.exe topilmadi.")
if band():
    sys.exit("Sayt hozir oddiy rejimda ishlab turibdi. Uning qora oynasini yoping, keyin qaytadan urinib ko'ring.")
yozuv = env.read_text(encoding="utf-8-sig")
if not re.search(r"^TG_TOKEN=", yozuv, re.M):
    print("Telegram bot ulansa, tayyor fayllar botga keladi va sayt bot ichida ochiladi.")
    t = input("Bot tokeni (@BotFather beradi, hozircha kerak bo'lmasa Enter): ").strip()
    while t and not re.fullmatch(r"\d{6,}:[\w-]{30,}", t):
        t = input("  Token noto'g'ri ko'rinadi. Qaytadan yozing yoki Enter bosing: ").strip()
    env.write_text(yozuv.rstrip("\n") + f"\nTG_TOKEN={t}\n", encoding="utf-8")

print("Internet manzili olinyapti...")
tun = subprocess.Popen([TUNNEL, "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8000"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
topildi, manzil = threading.Event(), []


def oqi():
    # oxirigacha o'qiladi, aks holda tunnel yozuvi to'lib qotib qoladi
    for q in tun.stderr:
        m = MANZIL.search(q)
        if m and not manzil:
            manzil.append(m[0])
            topildi.set()
    topildi.set()


threading.Thread(target=oqi, daemon=True).start()
topildi.wait(60)
if not manzil:
    tun.terminate()
    sys.exit("Manzil olinmadi. Internetni tekshirib, qaytadan urinib ko'ring.")
url = manzil[0]
srv = subprocess.Popen([sys.executable, "server.py"], env=os.environ | {"PORT": "8000", "HOST": "127.0.0.1", "HTTPS": "1", "SAYT": url})


def kutib_och():
    for _ in range(40):
        try:
            with urllib.request.urlopen(url, timeout=10):
                break
        except Exception:
            time.sleep(2)
    else:
        print("\nManzil hali ochilmadi. Bir daqiqadan keyin brauzerda o'zingiz ochib ko'ring.")
    print(f"\n{'=' * 60}\n  SAYT INTERNETDA:  {url}\n{'=' * 60}")
    print("Shu manzilni o'quvchilarga yuborsangiz bo'ladi. Oynani yopsangiz, sayt o'chadi.\n")
    webbrowser.open(url)


threading.Thread(target=kutib_och, daemon=True).start()
try:
    while srv.poll() is None and tun.poll() is None:
        time.sleep(1)
    print("Server to'xtadi." if srv.poll() is not None else "Internet aloqasi uzildi. Faylni qaytadan oching.")
except KeyboardInterrupt:
    pass
finally:
    for x in (srv, tun):
        if x.poll() is None:
            x.terminate()
