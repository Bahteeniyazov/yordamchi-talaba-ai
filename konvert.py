"""LibreOffice orqali bet raqamlarini topish va yuklangan fayldan matn olish."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

class KonvertXato(Exception):
    """Matni foydalanuvchiga ko'rsatiladi."""

def soffice():
    for y in (shutil.which("soffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if y and os.path.exists(y):
            return y

def _ofis(kir, tur, papka):
    dastur = soffice()
    if not dastur:
        raise KonvertXato("Serverda LibreOffice o'rnatilmagan, bu yo'nalish hozircha ishlamaydi.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        try:
            subprocess.run([dastur, f"-env:UserInstallation={Path(prof).as_uri()}", "--headless", "--norestore",
                            "--convert-to", tur, "--outdir", str(papka), str(kir)], capture_output=True, timeout=150)
        except subprocess.TimeoutExpired:
            raise KonvertXato("Fayl juda murakkab, vaqt yetmadi.")
    y = Path(papka) / (Path(kir).stem + "." + tur)
    if not y.exists():
        raise KonvertXato("Fayl ochilmadi. U buzilgan yoki parol bilan yopilgan bo'lishi mumkin.")
    return y

def _pdf_och(kir):
    import pymupdf
    try:
        d = pymupdf.open(kir)
    except Exception:
        raise KonvertXato("PDF ochilmadi, fayl buzilgan.")
    if d.needs_pass:
        raise KonvertXato("PDF parol bilan yopilgan. Parolsiz nusxasini yuboring.")
    return d

def matn_ol(yol):
    """docx/xlsx/pptx/txt faylidan matn (AI uchun material)."""
    yol, k = Path(yol), Path(yol).suffix.lower()
    if k == ".docx":
        from docx import Document
        d = Document(yol)
        return "\n".join([p.text for p in d.paragraphs] + [" | ".join(c.text for c in q.cells) for t in d.tables for q in t.rows])
    if k == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(yol, data_only=True, read_only=True)
        try:
            return "\n".join(" | ".join("" if v is None else str(v) for v in q) for ws in wb for q in ws.iter_rows(values_only=True))
        finally:
            wb.close()
    if k == ".pptx":
        from pptx import Presentation
        return "\n".join(s.text_frame.text for x in Presentation(yol).slides for s in x.shapes if s.has_text_frame)
    if k == ".txt":
        return yol.read_text(encoding="utf-8", errors="replace")
    raise KonvertXato(f"{k or 'Bu'} fayl turi material sifatida o'qilmaydi. PDF, Word, Excel, PPTX yoki rasm yuboring.")

def betlar(docx, sarlavhalar, papka):
    """Mundarija uchun har bir sarlavha nechanchi betda ekanini topadi."""
    try:
        with _pdf_och(_ofis(docx, "pdf", papka)) as d:
            bet = ["".join(b.get_text().split()) for b in d]
    except Exception:                # bet raqami chiqmasa ham ish tayyor bo'lsin
        return None
    birinchi = "".join(sarlavhalar[0].split())
    # mundarija keyingi betga o'tishi mumkin, shuning uchun kirish betini boshidagi so'zdan topamiz
    dan = next((i for i in range(2, len(bet)) if bet[i].startswith(birinchi)), None)
    if dan is None:
        return None
    natija = {}
    for s in sarlavhalar:
        m = "".join(s.split())
        for i in range(dan, len(bet)):
            if m in bet[i]:
                natija[s], dan = i + 1, i
                break
    return natija


def pdf_matn(baytlar):
    """PDF matni; skaner bo'lsa bo'sh qator. PDF'ni to'g'ridan-to'g'ri o'qimaydigan AI uchun."""
    try:
        import pymupdf
        with pymupdf.open(stream=baytlar, filetype="pdf") as d:
            return "\n".join(b.get_text() for b in d).strip()
    except Exception:
        return ""
