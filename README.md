# Yordamchi talaba AI

Talaba va o'qituvchilar uchun sayt: mavzudan slayd, yozma ish, test va krossvord tayyorlaydi.

| Bo'lim | Natija |
|---|---|
| Slayd | PowerPoint, 6 xil dizayn, ma'ruzachi izohlari |
| Mustaqil ish, referat, kurs ishi | Word: titul, bet raqamli mundarija, adabiyotlar |
| Maqola, ilmiy tezis | Word: annotatsiya va kalit so'zlar |
| Loyiha ishi | Topshiriq rasmi yoki PDF asosida Word |
| Test, krossvord | Saytda yechiladi, havola bilan ulashiladi, Word fayli ham bor |

Ish tillari: o'zbek (lotin, kirill), qoraqalpoq, rus, ingliz. Avval reja chiqadi, foydalanuvchi uni tahrirlaydi, pul shundan keyin yechiladi. Ish chiqmasa, pul balansga qaytadi.

## Ishga tushirish

**Windows:** Python 3.11+ va LibreOffice o'rnating, `ishga_tushir.bat` ni bosing, ochilgan `.env` faylni to'ldiring.

**Linux yoki macOS:**

```bash
pip install -r requirements.txt
cp .env.namuna .env      # to'ldiring
python server.py         # http://localhost:8000
```

**Docker:**

```bash
docker build -t yordamchi-talaba .
docker run -d -p 8000:8000 --env-file .env -v talaba:/malumot yordamchi-talaba
```

LibreOffice faqat mundarijadagi bet raqamlari uchun kerak. Usiz ham ishlaydi, raqamlar chiqmaydi.

## Gemini kalitisiz ko'rish

```bash
python sinov/soxta.py    # login: admin, parol: admin12345, matnlar namunaviy
python sinov/sinov.py    # avtomatik sinov
```

## Sozlash

- Narx, hajm va dizaynlar: `sozlama.py`
- Balans: foydalanuvchi kartaga o'tkazib so'rov yuboradi, administrator `/#/admin` sahifasida tasdiqlaydi
- Internetga chiqarishda HTTPS (nginx yoki Caddy) ortiga qo'ying va `HTTPS=1` qiling
- Zaxira: `malumot/` papkasi (baza va fayllar)

Shriftlar: Onest va Caveat, SIL Open Font License (`sayt/shrift/`).
