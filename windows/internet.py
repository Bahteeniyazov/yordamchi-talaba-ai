"""Saytni vaqtincha internetga chiqaradi (Cloudflare Quick Tunnel). Kompyuter yoniq turganda ishlaydi, manzil har safar yangi bo'ladi."""
import json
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

JURNAL = P.parent / "tunnel" / "jurnal.txt"
JURNAL.parent.mkdir(exist_ok=True)
jurnal = open(JURNAL, "w", encoding="utf-8", buffering=1)


def yoz(m):
    jurnal.write(f"{time.strftime('%H:%M:%S')} {m}\n")


def tunnel_och(usul):
    """(jarayon, manzil) qaytaradi. Cloudflare bilan aloqa o'rnatilmasa manzil None bo'ladi."""
    yoz(f"--- usul: {usul}")
    t = subprocess.Popen([TUNNEL, "tunnel", "--no-autoupdate", "--protocol", usul, "--url", "http://127.0.0.1:8000"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    manzil, ulandi = [], threading.Event()

    def oqi():
        # oxirigacha o'qiladi, aks holda tunnel yozuvi to'lib qotib qoladi
        for q in t.stderr:
            yoz(q.rstrip())
            m = MANZIL.search(q)
            if m and not manzil:
                manzil.append(m[0])
            if "Registered tunnel connection" in q:
                ulandi.set()
    threading.Thread(target=oqi, daemon=True).start()
    for _ in range(40):
        if ulandi.wait(1) or t.poll() is not None:
            break
    if ulandi.is_set() and manzil:
        return t, manzil[0]
    if t.poll() is None:
        t.terminate()
    return t, None


print("Internet manzili olinyapti...")
for usul in ("quic", "http2"):
    tun, url = tunnel_och(usul)
    if url:
        break
    print("Ulanmadi, boshqa usul sinalyapti..." if usul == "quic" else "")
if not url:
    sys.exit("Tunnel ulanmadi: internet provayder uni to'sgan bo'lishi mumkin. Sababi tunnel papkasidagi jurnal.txt faylida.\nTelefoningizdan internet tarqatib (Wi-Fi), qaytadan urinib ko'ring.")
print(f"\n{'=' * 60}\n  SAYT INTERNETDA:  {url}\n{'=' * 60}")
print("Oynani yopsangiz, sayt o'chadi. Manzil ochilishi tekshirilyapti...\n")
srv = subprocess.Popen([sys.executable, "server.py"], env=os.environ | {"PORT": "8000", "HOST": "127.0.0.1", "HTTPS": "1", "SAYT": url})


def dns_tayyor(nom):
    """Manzil dunyo DNS'ida paydo bo'lganini tekshiradi. Kompyuter DNS'idan erta so'ralsa, u "yo'q" javobini eslab qoladi."""
    try:
        with urllib.request.urlopen(f"https://dns.google/resolve?name={nom}&type=A", timeout=8) as r:
            return bool(json.load(r).get("Answer"))
    except Exception as e:
        yoz(f"dns.google: {e}")
        return None


def kutib_och():
    nom = url.split("//")[1]
    time.sleep(5)
    for _ in range(15):
        d = dns_tayyor(nom)
        yoz(f"dunyo DNS: {d}")
        if d or d is None:
            break
        time.sleep(3)
    for _ in range(12):
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                yoz(f"ochildi: {r.status}")
            print("Tekshirildi, sayt ochilyapti. Manzilni o'quvchilarga yuborsangiz bo'ladi.\n")
            return webbrowser.open(url)
        except Exception as e:
            yoz(f"ochilmadi: {type(e).__name__}: {e}")
            if os.name == "nt":
                subprocess.run(["ipconfig", "/flushdns"], capture_output=True)
        time.sleep(4)
    print("Tunnel ulangan, lekin bu kompyuterning interneti manzilni tanimayapti.")
    print("O'zingiz shu kompyuterda http://localhost:8000 orqali ishlang, havolalarda internet manzili chiqadi.")
    print("Yuqoridagi manzilni telefonda, mobil internetda ochib ko'ring.\n")
    webbrowser.open("http://localhost:8000")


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
