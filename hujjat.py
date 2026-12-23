"""Word va PowerPoint fayllarini yasash."""
import datetime
import io
import re
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image
from xml.sax.saxutils import escape
from pptx import Presentation
from pptx.dml.color import RGBColor as PR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches as I, Pt as PP
import sozlama as S

SOZ = {
    "uz": dict(kirish="KIRISH", xulosa="XULOSA", adab="FOYDALANILGAN ADABIYOTLAR", mund="MUNDARIJA", bob="{}-BOB. ", mavzu="Mavzu", baj="Bajardi", qab="Qabul qildi", guruh="guruh", kalit="Javoblar",
               eni="Gorizontal", boyi="Vertikal", mustaqil="MUSTAQIL ISH", referat="REFERAT", kurs="KURS ISHI", loyiha="LOYIHA ISHI"),
    "uzk": dict(kirish="КИРИШ", xulosa="ХУЛОСА", adab="ФОЙДАЛАНИЛГАН АДАБИЁТЛАР", mund="МУНДАРИЖА", bob="{}-БОБ. ", mavzu="Мавзу", baj="Бажарди", qab="Қабул қилди", guruh="гуруҳ", kalit="Жавоблар",
                eni="Горизонтал", boyi="Вертикал", mustaqil="МУСТАҚИЛ ИШ", referat="РЕФЕРАТ", kurs="КУРС ИШИ", loyiha="ЛОЙИҲА ИШИ"),
    "kaa": dict(kirish="KIRISIW", xulosa="JUWMAQ", adab="PAYDALANÍLǴAN ÁDEBIYATLAR", mund="MAZMUNÍ", bob="{}-BAP. ", mavzu="Tema", baj="Orınladı", qab="Qabıl etti", guruh="topar", kalit="Juwaplar",
                eni="Gorizontal", boyi="Vertikal", mustaqil="ÓZ BETINSHE JUMÍS", referat="REFERAT", kurs="KURS JUMÍSÍ", loyiha="JOYBAR JUMÍSÍ"),
    "ru": dict(kirish="ВВЕДЕНИЕ", xulosa="ЗАКЛЮЧЕНИЕ", adab="СПИСОК ЛИТЕРАТУРЫ", mund="СОДЕРЖАНИЕ", bob="ГЛАВА {}. ", mavzu="Тема", baj="Выполнил(а)", qab="Принял(а)", guruh="группа", kalit="Ответы",
               eni="По горизонтали", boyi="По вертикали", mustaqil="САМОСТОЯТЕЛЬНАЯ РАБОТА", referat="РЕФЕРАТ", kurs="КУРСОВАЯ РАБОТА", loyiha="ПРОЕКТНАЯ РАБОТА"),
    "en": dict(kirish="INTRODUCTION", xulosa="CONCLUSION", adab="REFERENCES", mund="CONTENTS", bob="CHAPTER {}. ", mavzu="Topic", baj="Prepared by", qab="Checked by", guruh="group", kalit="Answers",
               eni="Across", boyi="Down", mustaqil="INDEPENDENT WORK", referat="ESSAY", kurs="COURSE PAPER", loyiha="PROJECT WORK"),
    "kk": dict(kirish="КІРІСПЕ", xulosa="ҚОРЫТЫНДЫ", adab="ПАЙДАЛАНЫЛҒАН ӘДЕБИЕТТЕР", mund="МАЗМҰНЫ", bob="{}-ТАРАУ. ", mavzu="Тақырыбы", baj="Орындаған", qab="Қабылдаған", guruh="топ", kalit="Жауаптар",
               eni="Көлденең", boyi="Тігінен", mustaqil="ӨЗІНДІК ЖҰМЫС", referat="РЕФЕРАТ", kurs="КУРСТЫҚ ЖҰМЫС", loyiha="ЖОБАЛЫҚ ЖҰМЫС"),
    "ky": dict(kirish="КИРИШҮҮ", xulosa="КОРУТУНДУ", adab="КОЛДОНУЛГАН АДАБИЯТТАР", mund="МАЗМУНУ", bob="{}-БАП. ", mavzu="Темасы", baj="Аткарган", qab="Кабыл алган", guruh="топ", kalit="Жооптор",
               eni="Туурасынан", boyi="Тигинен", mustaqil="ӨЗ АЛДЫНЧА ИШ", referat="РЕФЕРАТ", kurs="КУРСТУК ИШ", loyiha="ДОЛБООРДУК ИШ"),
    "tg": dict(kirish="МУҚАДДИМА", xulosa="ХУЛОСА", adab="РӮЙХАТИ АДАБИЁТ", mund="МУНДАРИҶА", bob="БОБИ {}. ", mavzu="Мавзӯъ", baj="Иҷро кард", qab="Қабул кард", guruh="гурӯҳ", kalit="Ҷавобҳо",
               eni="Уфуқӣ", boyi="Амудӣ", mustaqil="КОРИ МУСТАҚИЛОНА", referat="РЕФЕРАТ", kurs="КОРИ КУРСӢ", loyiha="КОРИ ЛОИҲАВӢ"),
    "de": dict(kirish="EINLEITUNG", xulosa="FAZIT", adab="LITERATURVERZEICHNIS", mund="INHALTSVERZEICHNIS", bob="KAPITEL {}. ", mavzu="Thema", baj="Vorgelegt von", qab="Geprüft von", guruh="Gruppe", kalit="Lösungen",
               eni="Waagerecht", boyi="Senkrecht", mustaqil="SELBSTSTÄNDIGE ARBEIT", referat="REFERAT", kurs="KURSARBEIT", loyiha="PROJEKTARBEIT"),
    "fr": dict(kirish="INTRODUCTION", xulosa="CONCLUSION", adab="BIBLIOGRAPHIE", mund="SOMMAIRE", bob="CHAPITRE {}. ", mavzu="Sujet", baj="Présenté par", qab="Vérifié par", guruh="groupe", kalit="Réponses",
               eni="Horizontalement", boyi="Verticalement", mustaqil="TRAVAIL PERSONNEL", referat="EXPOSÉ", kurs="MÉMOIRE DE COURS", loyiha="PROJET"),
}
QARANG = {"uz": "Qarang", "uzk": "Қаранг", "kaa": "Qarań", "ru": "См.", "en": "See", "kk": "Қараңыз", "ky": "Караңыз", "tg": "Нигаред", "de": "Siehe", "fr": "Voir"}

def toza(s):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(s or ""))

def _bet_raqam(sek):
    sek.different_first_page_header_footer = True
    p = sek.footer.paragraphs[0]
    p.alignment = A.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run()
    for t, m in (("begin", None), (None, "PAGE"), ("end", None)):
        e = OxmlElement("w:fldChar" if t else "w:instrText")
        if t:
            e.set(qn("w:fldCharType"), t)
        else:
            e.text = m
        r._r.append(e)

def _maydon(p, kod, matn, eskirgan):
    """Word maydoni: masalan PAGEREF. eskirgan=True bo'lsa Word ochilganda o'zi hisoblaydi."""
    f = OxmlElement("w:fldSimple")
    f.set(qn("w:instr"), kod)
    if eskirgan:
        f.set(qn("w:dirty"), "true")
    r, x = OxmlElement("w:r"), OxmlElement("w:t")
    x.text = matn
    r.append(x)
    f.append(r)
    p._p.append(f)

def _xatchop(p, n):
    a, b = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
    a.set(qn("w:id"), str(n))
    a.set(qn("w:name"), f"_Toc{n:04d}")
    b.set(qn("w:id"), str(n))
    p._p.insert(1 if p._p.pPr is not None else 0, a)
    p._p.append(b)

class Snoska:
    """Haqiqiy Word snoskalari (sahifa osti izohi)."""
    def __init__(self, d):
        self.d, self.x = d, []

    def qosh(self, p, matn):
        self.x.append(matn)
        r = p.add_run()
        r.font.superscript = True
        e = OxmlElement("w:footnoteReference")
        e.set(qn("w:id"), str(len(self.x)))
        r._r.append(e)

    def yoz(self):
        if not self.x:
            return
        sh = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>{}<w:sz w:val="20"/>{}</w:rPr>'
        q = "".join(f'<w:footnote w:type="{t}" w:id="{i}"><w:p><w:r><w:{e}/></w:r></w:p></w:footnote>' for t, i, e in (("separator", -1, "separator"), ("continuationSeparator", 0, "continuationSeparator")))
        for n, m in enumerate(self.x, 1):
            q += (f'<w:footnote w:id="{n}"><w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr><w:r>{sh.format("", "<w:vertAlign w:val=" + chr(34) + "superscript" + chr(34) + "/>")}<w:footnoteRef/></w:r>'
                  f'<w:r>{sh.format("", "")}<w:t xml:space="preserve"> {escape(toza(m))}</w:t></w:r></w:p></w:footnote>')
        xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">{q}</w:footnotes>'
        part = Part(PackURI("/word/footnotes.xml"), "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml", xml.encode(), self.d.part.package)
        self.d.part.relate_to(part, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes")

def bolimlar(tur, r, til):
    """[(daraja, sarlavha, matn)]"""
    z, q = SOZ[til], []
    q.append((1, z["kirish"], r["matn"]["kirish-None-None"]))
    for i, b in enumerate(r["boblar"]):
        nom = toza(b["nom"])
        if tur == "kurs":
            q.append((1, z["bob"].format(i + 1) + nom.upper(), None))
        if b.get("bolimlar"):
            if tur != "kurs":
                q.append((1, f"{i+1}. {nom}", None))
            for j, x in enumerate(b["bolimlar"]):
                q.append((2, f"{i+1}.{j+1}. {toza(x)}", r["matn"][f"bob-{i}-{j}"]))
        else:
            m = r["matn"][f"bob-{i}-None"]
            if tur == "kurs":
                q[-1] = (1, q[-1][1], m)
            else:
                q.append((1, nom.upper() if tur in ("maqola", "ilmiy") else f"{i+1}. {nom}", m))
    q.append((1, z["xulosa"], r["matn"]["xulosa-None-None"]))
    return q

def word(tur, r, til, titul, yol, betlar=None, muqova=True):
    z, ilmiy = SOZ[til], tur in ("maqola", "ilmiy")
    d = Document()
    d.core_properties.title, d.core_properties.author = toza(r.get("mavzu"))[:250], ""
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3), Cm(1.5), Cm(2), Cm(2)
    _bet_raqam(s)
    for nom, olcham in (("Normal", 14), ("Heading 1", 14), ("Heading 2", 14)):
        st = d.styles[nom]
        st.font.name, st.font.size, st.font.color.rgb = "Times New Roman", Pt(olcham), RGBColor(0, 0, 0)
        f = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(f.attrib):
            if "Theme" in a:
                del f.attrib[a]
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            f.set(qn(a), "Times New Roman")
        pf = st.paragraph_format
        pf.space_before = pf.space_after = Pt(0)
        pf.line_spacing = 1.5
        if nom != "Normal":
            st.font.bold = True
            pf.space_before = pf.space_after = Pt(10)
            pf.keep_with_next = True

    def par(m, tek=A.JUSTIFY, qalin=False, chek=True, olcham=None, kursiv=False):
        p = d.add_paragraph()
        p.alignment = tek
        p.paragraph_format.first_line_indent = Cm(1.25) if chek else Cm(0)
        x = p.add_run(toza(m))
        x.bold, x.italic = qalin, kursiv
        if olcham:
            x.font.size = Pt(olcham)
        return p

    t = (titul + [""] * 5)[:5]        # OTM, fakultet, guruh, talaba, o'qituvchi
    mavzu, chiz = toza(r.get("mavzu")), "______________________"
    q = bolimlar(tur, r, til)
    ad = [re.sub(r"^\d+[.)]\s*", "", toza(x)) for x in r.get("adabiyotlar") or [] if x]
    sn = Snoska(d)
    if ilmiy:
        par(mavzu.upper(), A.CENTER, True, False)
        par(t[3] or chiz, A.RIGHT, True, False)
        par(", ".join(x for x in (t[0], t[2] and f"{t[2]} {z['guruh']}") if x) or chiz, A.RIGHT, False, False, kursiv=True)
        for a in r.get("annotatsiya") or []:
            if not isinstance(a, dict):
                continue
            for k, v in ((a.get("sarlavha"), a.get("matn")), (a.get("kalit_sarlavha"), a.get("kalit"))):
                if k and v:
                    p = par(f"{k}. ", qalin=True)
                    p.add_run(toza(", ".join(v) if isinstance(v, list) else v)).italic = True
    elif muqova:
        par((t[0] or chiz).upper(), A.CENTER, True, False)
        par(t[1] or chiz, A.CENTER, False, False)
        for _ in range(6):
            par("", chek=False)
        par(z[tur], A.CENTER, True, False, 28)
        par("", chek=False)
        par(f"{z['mavzu']}: {mavzu}", A.CENTER, True, False, 16)
        for _ in range(4):
            par("", chek=False)
        par(f"{z['baj']}: {t[3] or chiz}" + (f", {t[2]} {z['guruh']}" if t[2] else ""), A.RIGHT, False, False)
        par(f"{z['qab']}: {t[4] or chiz}", A.RIGHT, False, False)
        # yil sahifa ostida turishi uchun matn oqimidan chiqarilgan
        s.first_page_footer.paragraphs[0].alignment = A.CENTER
        s.first_page_footer.paragraphs[0].add_run(str(datetime.date.today().year))
        par(z["mund"], A.CENTER, True, False).paragraph_format.page_break_before = True
        for n, (dar, nom, _) in enumerate(q + [(1, z["adab"], None)], 1):
            p = par(nom + "\t", A.LEFT, False, False)
            bor = betlar and nom in betlar
            _maydon(p, f" PAGEREF _Toc{n:04d} \\h ", str(betlar[nom]) if bor else "", not bor)
            p.paragraph_format.left_indent = Cm(1 if dar == 2 else 0)
            p.paragraph_format.right_indent = Cm(1)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(16.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    else:
        s.different_first_page_header_footer = False
        par(mavzu, A.CENTER, True, False, 16)
    for n, (dar, nom, m) in enumerate(q):
        h = d.add_heading(nom, dar)
        h.alignment = A.CENTER if dar == 1 else A.LEFT
        _xatchop(h, n + 1)
        h.paragraph_format.page_break_before = dar == 1 and not ilmiy and muqova and (tur == "kurs" or n == 0)
        for a in (m or "").split("\n"):
            if not a.strip():
                continue
            bolak = re.split(r"\s*\[\[(\d+)\]\]", a.strip())
            p = par(bolak[0])
            for k in range(1, len(bolak), 2):
                if 0 < int(bolak[k]) <= len(ad):
                    sn.qosh(p, f"{QARANG[til]}: {ad[int(bolak[k]) - 1]}")
                p.add_run(toza(bolak[k + 1]))
    h = d.add_heading(z["adab"], 1)
    h.alignment = A.CENTER
    _xatchop(h, len(q) + 1)
    h.paragraph_format.page_break_before = not ilmiy and muqova
    for n, x in enumerate(ad, 1):
        par(f"{n}. {x}", chek=False)
    sn.yoz()
    d.save(yol)
    return [x[1] for x in q] + [z["adab"]]

def oddiy_word(sarlavha, yol, ichi):
    """Test va krossvord uchun sodda hujjat. ichi(d, par) mazmunni qo'shadi."""
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    st.paragraph_format.space_after = Pt(0)

    def par(m, qalin=False, oldin=0, birga=False):
        p = d.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(oldin), birga
        p.add_run(toza(m)).bold = qalin
        return p
    p = par(sarlavha, True)
    p.alignment, p.runs[0].font.size = A.CENTER, Pt(15)
    ichi(d, par)
    d.save(yol)

def test_word(mavzu, til, savollar, yol, kalit):
    """kalit=False: o'quvchi varaqasi, True: o'qituvchi uchun javoblar."""
    def ichi(d, par):
        if kalit:
            for n, x in enumerate(savollar, 1):
                j = " / ".join(x["j"]) if x.get("tur") == "o" else f"{'ABCD'[x['t']]}) {x['v'][x['t']]}"
                par(f"{n}. {j}", True, 6, True)
                if x["i"]:
                    par(x["i"])
            return
        par(f"{SOZ[til]['baj']}: ______________________________   {SOZ[til]['guruh']}: ____________", oldin=6)
        for n, x in enumerate(savollar, 1):
            par(f"{n}. {x['s']}", True, 10, True)
            if x.get("tur") == "o":
                par("______________________________________________", oldin=4)
                continue
            for i, v in enumerate(x["v"]):
                par(f"{'ABCD'[i]}) {v}", birga=i < len(x["v"]) - 1)
    oddiy_word(f"{mavzu}: {SOZ[til]['kalit'].lower()}" if kalit else mavzu, yol, ichi)

def dars_word(p, r, titul, yol):
    """Dars ishlanmasi. Sarlavhalar o'qituvchi uchun, matn tanlangan tilda."""
    def ichi(d, par):
        def qator(n, m):
            if m:
                x = par(f"{n}: ", True, 4)
                x.add_run(toza(", ".join(map(str, m)) if isinstance(m, list) else m))
        qator("Fan", p.get("fan"))
        qator("Sinf yoki kurs", p.get("sinf"))
        qator("Davomiyligi", p["hajm"])
        qator("O'qituvchi", titul[4] or titul[3])
        m = r.get("maqsad") or {}
        qator("Ta'limiy maqsad", m.get("talimiy"))
        qator("Tarbiyaviy maqsad", m.get("tarbiyaviy"))
        qator("Rivojlantiruvchi maqsad", m.get("rivojlantiruvchi"))
        qator("Kutilgan natija", "; ".join(map(str, r.get("natija") or [])))
        qator("Usullar", r.get("usul"))
        qator("Jihozlar", r.get("jihoz"))
        par("Darsning borishi", True, 12, True)
        t = d.add_table(1, 4, style="Table Grid")
        t.autofit = False
        en = [Cm(3.6), Cm(1.6), Cm(6.6), Cm(5.2)]
        for c, x in zip(t.rows[0].cells, ("Bosqich", "Vaqt", "O'qituvchi", "O'quvchilar")):
            c.paragraphs[0].add_run(x).bold = True
        for b in r["bosqichlar"]:
            for c, x in zip(t.add_row().cells, (b.get("nom"), f"{b.get('daqiqa')} daq.", b.get("oqituvchi"), b.get("oquvchi"))):
                c.text = toza(x)
        for u, w in zip(t.columns, en):
            u.width = w
        for q in t.rows:
            e = OxmlElement("w:cantSplit")
            q._tr.get_or_add_trPr().append(e)
            for c, w in zip(q.cells, en):
                c.width = w
        par("Yangi mavzu bayoni", True, 12, True)
        for x in r["bayon"]:
            par(x, oldin=4).alignment = A.JUSTIFY
        if r.get("savollar"):
            par("Mustahkamlash savollari", True, 12, True)
            for n, x in enumerate(r["savollar"], 1):
                par(f"{n}. {x}", oldin=2)
        qator("Baholash", r.get("baholash"))
        qator("Uyga vazifa", r.get("uyga"))
    oddiy_word(p["mavzu"], yol, ichi)

def krossvord_word(mavzu, til, k, yol):
    z = SOZ[til]
    harf = {(h["q"], h["u"]): h["h"] for h in k["katak"]}
    raqam = {(s["q"], s["u"]): s["n"] for s in k["sozlar"]}

    def tor(d, javob):
        t = d.add_table(k["boy"], k["en"])
        t.alignment, t.autofit = 1, False
        o = Cm(min(.95, 16.5 / k["en"], 17 / k["boy"]))
        for q, tr in enumerate(t.rows):
            tr.height, tr.height_rule = o, 2
            for u, c in enumerate(tr.cells):
                c.width = o
                if (q, u) not in harf:
                    continue
                b = OxmlElement("w:tcBorders")
                for y in ("top", "left", "bottom", "right"):
                    e = OxmlElement(f"w:{y}")
                    for a, v in (("val", "single"), ("sz", "8"), ("color", "000000")):
                        e.set(qn(f"w:{a}"), v)
                    b.append(e)
                c._tc.get_or_add_tcPr().append(b)
                p = c.paragraphs[0]
                if javob:
                    p.alignment = A.CENTER
                r = p.add_run(harf[q, u] if javob else str(raqam.get((q, u), "")))
                r.font.size = Pt(11 if javob else 7)

    def ichi(d, par):
        par("")
        tor(d, False)
        for y, nom in (("g", z["eni"]), ("v", z["boyi"])):
            par(nom, True, 12, True)
            for s in k["sozlar"]:
                if s["y"] == y:
                    par(f"{s['n']}. {s['t']}")
        d.add_page_break()
        par(z["kalit"], True)
        par("")
        tor(d, True)
    oddiy_word(mavzu, yol, ichi)

def slayd(r, titul, yol, dizayn, rasmlar=()):
    tuz = S.DIZAYN[dizayn]["tuz"]
    toq, urg, och = (PR.from_string(x) for x in S.DIZAYN[dizayn]["rang"])
    oq, matn = PR(255, 255, 255), PR(0x2B, 0x2F, 0x36)
    p = Presentation()
    p.slide_width, p.slide_height = I(13.333), I(7.5)

    def yangi(fon):
        s = p.slides.add_slide(p.slide_layouts[5])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = fon
        return s

    def shakl(s, x, y, w, h, rang, tur=MSO_SHAPE.RECTANGLE):
        b = s.shapes.add_shape(tur, I(x), I(y), I(w), I(h))
        b.fill.solid()
        b.fill.fore_color.rgb = rang
        b.line.fill.background()
        b.shadow.inherit = False
        return b

    def yoz(b, qator, tik=MSO_ANCHOR.TOP, tek=PP_ALIGN.LEFT):
        f = b.text_frame
        f.word_wrap, f.vertical_anchor = True, tik
        for n, (m, o, c, q) in enumerate(qator):
            a = f.paragraphs[0] if n == 0 else f.add_paragraph()
            a.alignment = tek
            x = a.add_run()
            x.text = toza(m)
            x.font.size, x.font.bold, x.font.color.rgb, x.font.name = PP(o), q, c, "Calibri"

    def quti(s, x, y, w, h, *a, **k):
        yoz(s.shapes.add_textbox(I(x), I(y), I(w), I(h)), *a, **k)

    def rasm(s, juft, x, y, w, h):
        """Rasmni ramkaga to'ldirib qirqadi va muallifini yozadi."""
        b, kim = juft
        with Image.open(io.BytesIO(b)) as im:
            W0, H0 = im.size
        f = s.shapes.add_picture(io.BytesIO(b), I(x), I(y), I(w), I(h))
        if W0 / H0 > w / h:
            f.crop_left = f.crop_right = (1 - w / h * H0 / W0) / 2
        else:
            f.crop_top = f.crop_bottom = (1 - W0 / (w / h) / H0) / 2
        return kim

    rasmlar = list(rasmlar) or [None] * (len(r["slaydlar"]) + 1)

    def sarlavha(s, x, y, w, h, m, o, c, tik):
        b = s.shapes.title
        b.left, b.top, b.width, b.height = I(x), I(y), I(w), I(h)
        s.shapes._spTree.append(b._element)      # rangli fon ustida ko'rinsin
        yoz(b, [(m, o, c, True)], tik)

    t = (titul + [""] * 5)[:5]
    s = yangi(toq)
    shakl(s, 0, 0, .35, 7.5, urg)
    en = 11
    if rasmlar[0]:
        en = 6.6
        kim = rasm(s, rasmlar[0], 8.133, 0, 5.2, 7.5)
        quti(s, 1.1, 6.95, 6.6, .35, [(kim, 9, och, False)])
    sarlavha(s, 1.1, 1.2, en, 2.7, r.get("mavzu", ""), 42 if en > 7 else 36, oq, MSO_ANCHOR.BOTTOM)
    quti(s, 1.1, 4.1, en, 1.2, [(r.get("tavsif", ""), 20, och, False)])
    quti(s, 1.1, 6.0, en, .8, [(" · ".join(x for x in (t[3], t[2], t[0]) if x), 16, och, False)])
    for n, x in enumerate(r["slaydlar"], 2):
        ban = [b for b in (x.get("bandlar") or []) if isinstance(b, dict)][:4]
        s = yangi(och)
        # sarlavha joyi va mazmun maydoni dizayn tuzilishiga qarab o'zgaradi
        if tuz == "yon":
            shakl(s, 0, 0, 3.7, 7.5, toq)
            shakl(s, .5, .9, .9, .09, urg)
            sarlavha(s, .4, 1.1, 3, 4, x.get("sarlavha", ""), 26, oq, MSO_ANCHOR.TOP)
            X0, Y0, W, H = 4.2, .8, 8.6, 5.9
        elif tuz == "band":
            shakl(s, 0, 0, 13.333, 1.35, toq)
            shakl(s, 0, 1.35, 13.333, .08, urg)
            sarlavha(s, .7, .15, 11.9, 1.05, x.get("sarlavha", ""), 30, oq, MSO_ANCHOR.MIDDLE)
            X0, Y0, W, H = .8, 1.9, 11.73, 4.75
        else:
            sarlavha(s, .7, .45, 11.8, 1, x.get("sarlavha", ""), 32, toq, MSO_ANCHOR.MIDDLE)
            X0, Y0, W, H = .8, 1.75, 11.73, 4.9
        k, tur = max(1, len(ban)), x.get("tur")
        karta = oq if str(och) != "FFFFFF" else PR(0xF3, 0xF5, 0xF6)
        foto = rasmlar[n - 1] if n - 1 < len(rasmlar) else None
        if foto and tur not in ("taqqos", "bosqich"):
            iw = 3.7
            kim = rasm(s, foto, X0 + W - iw, Y0, iw, H - .35)
            quti(s, X0 + W - iw - .1, Y0 + H - .35, iw + .1, .3, [(kim[:60], 9, matn, False)])
            h = H / k
            for i, b in enumerate(ban):
                shakl(s, X0, Y0 + i * h, .09, h - .25, urg)
                quti(s, X0 + .25, Y0 + i * h - .05, W - iw - .6, h - .15, [(b.get("b"), 20, toq, True), (b.get("m"), 16 if k > 3 or tuz == "yon" else 18, matn, False)], MSO_ANCHOR.MIDDLE)
        elif tur == "taqqos" and k == 2 or tur == "bosqich" and not (tuz == "yon" and k == 4):
            w = (W - .35 * (k - 1)) / k
            for i, b in enumerate(ban):
                X = X0 + i * (w + .35)
                shakl(s, X, Y0, w, H, karta)
                shakl(s, X, Y0, w, .1, urg if i % 2 else toq)
                y = Y0 + .3
                if tur == "bosqich":
                    d = shakl(s, X + .3, Y0 + .4, .7, .7, urg, MSO_SHAPE.OVAL)
                    yoz(d, [(str(i + 1), 20, oq, True)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER)
                    y = Y0 + 1.25
                tor = w < 3
                quti(s, X + .15, y, w - .3, Y0 + H - y - .1, [(b.get("b"), 18 if tor else 22, toq, True), (b.get("m"), 15 if tor else 20 if k == 2 else 18, matn, False)])
        else:
            h, bw = H / k, W * .32
            for i, b in enumerate(ban):
                y = Y0 + i * h
                shakl(s, X0, y, .09, h - .25, urg)
                bosh = f"{i + 1}. {b.get('b')}" if tur == "bosqich" else b.get("b")
                quti(s, X0 + .25, y - .05, bw - .1, h - .15, [(bosh, 20, toq, True)], MSO_ANCHOR.MIDDLE)
                quti(s, X0 + bw + .3, y - .05, W - bw - .3, h - .15, [(b.get("m"), 18 if tuz == "yon" else 20, matn, False)], MSO_ANCHOR.MIDDLE)
        quti(s, 12.1, 6.95, .8, .4, [(str(n), 12, toq, False)], tek=PP_ALIGN.RIGHT)
        if x.get("izoh"):
            s.notes_slide.notes_text_frame.text = toza(x["izoh"])
    p.save(yol)
