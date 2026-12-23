# Yordamchi talaba AI

Talaba va o'qituvchilar uchun sayt: mavzudan slayd, yozma ish, test va krossvord tayyorlaydi.

| Bo'lim | Imkoniyatlar |
|---|---|
| Slayd | PowerPoint, 6 dizayn, fotosuratlar (muallifi yoziladi), ma'ruzachi izohlari |
| Mustaqil ish, referat, kurs ishi, maqola, tezis, loyiha | Word: titul, mundarija, snoska, ikki tarif |
| Dars ishlanmasi | 45 yoki 80 daqiqa: maqsad, bosqichlar, bayon, uyga vazifa |
| Test | Variantli, to'g'ri/noto'g'ri, ochiq yoki aralash. Mashq va imtihon rejimi, vaqt, fayldan savol, tahrirlash, natijalar |
| Krossvord | Havola orqali yechiladi, harf ochish, natijalar, Word |
| Hisob | Sovg'a balans, do'st taklif qilish, rollar, Telegram orqali kirish va fayl olish (ixtiyoriy) |

Ish tillari: o'zbek (lotin, kirill), qoraqalpoq, rus, ingliz, qozoq, qirg'iz, tojik, nemis, fransuz. Avval reja chiqadi, foydalanuvchi uni tahrirlaydi, pul shundan keyin yechiladi. Ish chiqmasa, pul balansga qaytadi.

## Ishga tushirish

**Windows:** Python 3.11+ va LibreOffice o'rnating, `pip install -r requirements.txt`, keyin `python windows/boshla.py`. Birinchi marta sozlamalarni o'zi so'raydi. Yangilash: `python windows/yangila.py`.

**Linux yoki macOS:**

```bash
pip install -r requirements.txt
cp .env.namuna .env      # to'ldiring
python server.py         # http://localhost:8000
```

**Vaqtincha internetga chiqarish (Windows):** `cloudflared.exe` ni `tunnel` papkasiga qo'ying va `python windows/internet.py`. Manzil har safar yangi bo'ladi, faqat sinash uchun.

**Docker:**

```bash
docker build -t yordamchi-talaba .
docker run -d -p 8000:8000 --env-file .env -v talaba:/malumot yordamchi-talaba
```

LibreOffice mundarijadagi bet raqamlarini oldindan hisoblaydi. Usiz raqamlarni Word fayl ochilganda o'zi hisoblaydi.

## Gemini kalitisiz ko'rish

```bash
python sinov/soxta.py    # login: admin, parol: admin12345, matnlar namunaviy
python sinov/sinov.py    # avtomatik sinov
```

## Telegram bot

`TG_TOKEN` yozilsa, server bilan birga to'liq bot ham ishga tushadi: hamma ishlar, test yechish, natijalar va Telegram Stars to'lovi chat ichida. Unga ochiq internet manzili kerak emas. Windows'da `python windows/boshla.py bot`. Sinov: `python sinov/bot_sinov.py`.

## Sozlash

- Bepul yoki pullik: egasi botda `/bepul` va `/pullik` yozadi. Bepul rejimda har odamga kunlik chek (`KUNLIK`, `KUNLIK_KURS`)
- Narx, hajm va dizaynlar: `sozlama.py`
- Slayd rasmlari: `PEXELS_KEY` bo'lsa Pexels, bo'lmasa Wikimedia Commons
- Zaxira AI: `DEEPSEEK_KEY`, `KIMI_KEY`, `GROQ_KEY`, `MISTRAL_KEY`, `HF_KEY`. Gemini limiti tugasa yoki javob bermasa, so'rov navbatdagisiga o'tadi
- Telegram: `TG_TOKEN`. Boshqa dasturda ishlayotgan bot tokenini qo'ymang
- Balans: foydalanuvchi kartaga o'tkazib so'rov yuboradi, administrator `/#/admin` sahifasida tasdiqlaydi
- Internetga chiqarishda HTTPS (nginx yoki Caddy) ortiga qo'ying va `HTTPS=1` qiling
- Zaxira: `malumot/` papkasi (baza va fayllar)

Shriftlar: Onest va Caveat, SIL Open Font License (`sayt/shrift/`).
