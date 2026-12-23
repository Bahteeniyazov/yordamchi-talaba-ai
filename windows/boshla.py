"""Birinchi marta sozlamalarni so'raydi, keyin saytni ochadi. "namuna" bilan ishga tushsa, AI'siz namuna ochiladi."""
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

P = Path(__file__).parent.parent if Path(__file__).parent.name == "windows" else Path(__file__).parent
os.chdir(P)
namuna = "namuna" in sys.argv
botli = "bot" in sys.argv
env = P / ".env"


def sora(savol, tekshir, xato):
    while True:
        x = input(savol).strip()
        if tekshir(x):
            return x
        print("  " + xato)


if not namuna and not env.exists():
    print("Birinchi sozlash. Javobni yozib, Enter bosing.\n")
    k = sora("1. Gemini kaliti (aistudio.google.com dan): ", lambda x: len(x) > 20 and " " not in x, "Kalit noto'g'ri ko'rinadi, to'liq nusxalang.")
    a = sora("2. Admin login (lotin harf va raqam): ", lambda x: 3 <= len(x) <= 30 and x.isascii() and x.isalnum(), "3-30 ta lotin harfi yoki raqam.")
    p = sora("3. Admin parol (kamida 8 belgi): ", lambda x: len(x) >= 8 and '"' not in x, "Kamida 8 belgi, qo'shtirnoqsiz.")
    c = input("4. Karta raqami, to'lov uchun (shart emas, Enter): ").strip()
    env.write_text(f"GEMINI_KEY={k}\nADMIN_LOGIN={a.lower()}\nADMIN_PAROL={p}\nKARTA={c}\nALOQA=\nHTTPS=0\n", encoding="utf-8")
    print("\nSaqlandi. O'zgartirish uchun dastur papkasidagi .env faylini oching.\n")

bot = ""


def bot_nomi(token):
    """(nom, xato)"""
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getMe", timeout=20) as x:
            return json.load(x)["result"]["username"], ""
    except urllib.error.HTTPError as e:
        return "", "Telegram bu tokenni tanimadi. @BotFather'dan qaytadan nusxalang." if e.code in (401, 404) else f"Telegram javobi: {e.code}"
    except Exception as e:
        return "", f"Telegramga ulanib bo'lmadi ({type(e).__name__}). Internetni tekshiring."


if botli:
    yozuv = env.read_text(encoding="utf-8-sig")
    m = re.search(r"^TG_TOKEN=(.*)$", yozuv, re.M)
    token = m[1].strip() if m else ""
    while True:
        if not token:
            print("Telegramda @BotFather ga /newbot yozing, u bergan tokenni shu yerga qo'ying (Ctrl + V, keyin Enter).")
            token = sora("Bot tokeni: ", lambda x: re.fullmatch(r"\d{6,}:[\w-]{30,}", x), "Token noto'g'ri ko'rinadi, to'liq nusxalang.")
        print("Tekshirilyapti...")
        bot, xato = bot_nomi(token)
        if bot:
            break
        print("  " + xato)
        if "tanimadi" not in xato:
            sys.exit(1)
        token = ""
    yozuv = re.sub(r"^TG_TOKEN=.*\n?", "", yozuv, flags=re.M).rstrip("\n") + f"\nTG_TOKEN={token}\n"
    env.write_text(yozuv, encoding="utf-8")

port = "8001" if namuna else "8000"
os.environ["PORT"] = port


def ochiq():
    with socket.socket() as s:
        s.settimeout(.5)
        return s.connect_ex(("127.0.0.1", int(port))) == 0


def brauzer():
    for _ in range(120):
        if ochiq():
            return webbrowser.open(f"https://t.me/{bot}" if bot else f"http://localhost:{port}")
        time.sleep(.5)


if ochiq():
    if botli:
        sys.exit("Sayt allaqachon ochiq. Uning qora oynasini yoping, keyin shu faylni qaytadan oching.")
    webbrowser.open(f"http://localhost:{port}")
    sys.exit()
threading.Thread(target=brauzer, daemon=True).start()
if namuna:
    print("NAMUNA: matnlar soxta. Login: admin   Parol: admin12345")
print("Bot va sayt ishga tushyapti. Shu oynani yopsangiz, bot to'xtaydi.\n" if botli else "Sayt ishlayapti. Shu oynani yopsangiz, sayt o'chadi.\n")
sys.exit(subprocess.call([sys.executable, "sinov/soxta.py" if namuna else "server.py"]))
