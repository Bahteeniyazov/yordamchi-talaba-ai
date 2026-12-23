"""Zaxira AI kalitini qo'shadi va ishlashini tekshiradi."""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

P = Path(__file__).parent.parent if Path(__file__).parent.name == "windows" else Path(__file__).parent
env = P / ".env"
AI = {"1": ("DeepSeek", "DEEPSEEK_KEY", "https://api.deepseek.com/models", "platform.deepseek.com (balansga pul solinadi)"),
      "2": ("Kimi", "KIMI_KEY", "https://api.moonshot.ai/v1/models", "platform.kimi.ai (balansga pul solinadi)"),
      "3": ("Groq", "GROQ_KEY", "https://api.groq.com/openai/v1/models", "console.groq.com (bepul, rasm o'qimaydi)"),
      "4": ("Mistral", "MISTRAL_KEY", "https://api.mistral.ai/v1/models", "console.mistral.ai (API uchun balans kerak)"),
      "5": ("Hugging Face", "HF_KEY", "https://huggingface.co/api/whoami-v2", "huggingface.co/settings/tokens (rasm o'qimaydi)")}
if not env.exists():
    sys.exit("Avval botni bir marta ishga tushirib, sozlab oling.")
print("Gemini limiti tugasa ishlaydigan zaxira AI'ni tanlang:\n")
for k, x in AI.items():
    print(f"  {k}. {x[0]}: kalit {x[3]}")
t = ""
while t not in AI:
    t = input("\nRaqamini yozing: ").strip()
nom, joy, url, _ = AI[t]
while True:
    k = input(f"{nom} kaliti (Ctrl + V, keyin Enter): ").strip()
    if len(k) < 20 or " " in k:
        print("  Kalit noto'g'ri ko'rinadi, to'liq nusxalang.")
        continue
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {k}", "User-Agent": "yordamchi-talaba"}), timeout=20) as r:
            json.load(r)
        print("  Kalit ishlayapti.")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            print("  Bu kalit qabul qilinmadi. Qaytadan nusxalang.")
            continue
        print(f"  Tekshirib bo'lmadi ({e.code}), lekin saqlayman.")
    except Exception as e:
        print(f"  Tekshirib bo'lmadi ({type(e).__name__}), lekin saqlayman.")
    break
y = re.sub(rf"^{joy}=.*\n?", "", env.read_text(encoding="utf-8-sig"), flags=re.M).rstrip("\n")
env.write_text(y + f"\n{joy}={k}\n", encoding="utf-8")
print("\nSaqlandi. Botning qora oynasini yopib, qaytadan oching.")
