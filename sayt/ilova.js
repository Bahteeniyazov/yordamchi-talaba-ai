// Yordamchi talaba AI: sahifalar. Foydalanuvchi matni faqat textContent orqali chiqadi.
const asosiy = document.getElementById("asosiy")
let M, taymer, belgi = 0
const xotira = {mavzu: ""}
const YOZMA = ["mustaqil", "referat", "kurs", "maqola", "ilmiy"]
const TIT = {otm: "O'quv yurti", fakultet: "Fakultet yoki kafedra", guruh: "Guruh yoki sinf", talaba: "Ism-familiyangiz", ustoz: "O'qituvchi"}
const pul = n => n ? som(n) : "bepul"
const som = n => String(n).replace(/\B(?=(\d{3})+$)/g, " ") + " so'm"

function el(teg, xos = {}, ...bola) {
  const e = document.createElement(teg)
  for (const [k, v] of Object.entries(xos)) {
    if (v == null || v === false) continue
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v)
    else if (k === "style") Object.entries(v).forEach(([a, b]) => e.style.setProperty(a, b))
    else e.setAttribute(k, v === true ? "" : v)
  }
  e.append(...bola.flat().filter(x => x != null && x !== false))
  return e
}
async function api(yol, tana) {
  let r
  try {
    r = await fetch("/api/" + yol, tana === undefined ? {} : {method: "POST", headers: {"X-Talaba": "1", ...(tana instanceof FormData ? {} : {"Content-Type": "application/json"})},
      body: tana instanceof FormData ? tana : JSON.stringify(tana)})
  } catch { throw new Error("Internet aloqasi yo'q. Ulanishni tekshirib, qayta urinib ko'ring.") }
  const j = await r.json().catch(() => ({xato: "Server javob bermadi. Birozdan keyin qayta urinib ko'ring."}))
  if (!r.ok) throw Object.assign(new Error(j.xato || "Xatolik yuz berdi."), {kod: r.status})
  return j
}
function xabar(t) { const x = document.getElementById("xabar"); x.textContent = t; clearTimeout(xabar.t); xabar.t = setTimeout(() => x.textContent = "", 3500) }
async function yangila() { M = await api("malumot"); tepa() }
function tepa() {
  const bu = location.hash.split("?")[0] || "#/"
  const o = M.odam
  document.getElementById("nav").replaceChildren(...[["#/slayd", "Slayd"], ["#/yozma", "Yozma ish"], ["#/test", "Test va krossvord"], o?.rol === "oqituvchi" ? ["#/dars", "Dars ishlanmasi"] : ["#/loyiha", "Loyiha ishi"], o && ["#/ishlarim", "Ishlarim"], o?.admin && ["#/admin", "Admin"]]
    .filter(Boolean).map(([h, n]) => el("a", {href: "/" + h, "aria-current": bu === h && "page"}, n)))
  document.getElementById("hisob").replaceChildren(...(o ? [M.bepul ? "" : el("a", {class: "tugma ikki kichik raqam", href: "/#/balans"}, som(o.balans)), el("a", {href: "/#/profil"}, "Profil"), el("button", {class: "havola", onclick: async () => { await api("chiqish", {}); await yangila(); location.hash = "#/"; chiz() }}, "Chiqish")]
    : [el("a", {class: "tugma kichik", href: "/#/kirish"}, "Kirish")]))
}
// ---- bo'laklar
const maydon = (nom, kir, izoh) => { kir.id ||= "m" + ++belgi; return el("div", {class: "maydon"}, el("label", {for: kir.id}, nom), kir, izoh && el("small", {}, izoh)) }
const tanlov = (nom, name, q, bor) => el("fieldset", {class: "maydon"}, el("legend", {}, nom), el("div", {class: "tanlov"}, q.map(([v, t, s]) => el("label", {}, el("input", {type: "radio", name, value: v, checked: v === bor}), el("span", {}, t, s && el("small", {}, s))))))
const tilTanlov = () => maydon("Ish tili", el("select", {name: "til"}, Object.entries(M.tillar).map(([k, v]) => el("option", {value: k}, v))))
const hajmlar = (tur, kuchli, bor) => tanlov("Hajmi", "hajm", M.turlar[tur].hajm.map(h => [h.nom, h.nom, pul(kuchli && h.kuchli || h.narx)]), bor || M.turlar[tur].hajm[0].nom)
const belgilash = (name, matn, bor) => el("label", {class: "belgi"}, el("input", {type: "checkbox", name, value: "1", checked: bor}), el("span", {}, matn))
const faylMaydon = (nom, kir, izoh) => maydon(nom, kir, izoh + " 6 tagacha JPG, PNG, PDF, DOCX, PPTX yoki TXT, jami 13 MB.")
const faylKir = () => el("input", {type: "file", name: "fayl", multiple: true, accept: ".jpg,.jpeg,.png,.webp,.pdf,.docx,.pptx,.txt"})
const ROL = {talaba: "Talaba", oqituvchi: "O'qituvchi", oquvchi: "O'quvchi"}
const ROL_ISH = {talaba: ["mustaqil", "slayd", "referat", "kurs", "maqola", "test"], oqituvchi: ["dars", "test", "slayd", "krossvord", "maqola"], oquvchi: ["loyiha", "slayd", "referat", "test", "krossvord"]}
function bet(tur, mavzu, t = {}) {
  return el("div", {class: "bet"}, el("b", {}, t.otm || "O'quv yurti nomi"), el("span", {}, t.fakultet || ""), el("div", {class: "tur"}, M.turlar[tur].nom.toUpperCase()), el("div", {class: "mav"}, "Mavzu: " + (mavzu || "…")),
    el("div", {class: "kim"}, "Bajardi: " + (t.talaba || "________"), el("br"), "Qabul qildi: " + (t.ustoz || "________")), el("span", {}, String(new Date().getFullYear())))
}
function ekran(kod, sar) {
  const {rang: [a, b, c], tuz} = M.dizayn[kod], r = x => "#" + x
  const i = (l, t, w, h, f) => el("i", {style: {left: l + "%", top: t + "%", width: w + "%", height: h + "%", background: f}})
  const sh = (s, f) => el("h4", {style: {...s, color: f}}, sar)
  const chiziq = (x, y0) => [0, 1, 2].flatMap(n => [i(x, y0 + n * 20, 1, 14, r(b)), i(x + 4, y0 + 2 + n * 20, (96 - x) * .28, 5, r(a)), i(x + 4 + (96 - x) * .36, y0 + 1 + n * 20, (92 - x) * .55, 3, "#9aa3b5"), i(x + 4 + (96 - x) * .36, y0 + 8 + n * 20, (92 - x) * .4, 3, "#9aa3b5")])
  const e = el("div", {class: "ekran", "aria-hidden": "true", style: {background: r(c)}})
  if (tuz === "yon") e.append(i(0, 0, 30, 100, r(a)), i(4, 11, 8, 1.6, r(b)), sh({left: "4%", top: "17%", width: "24%", "font-size": "4.4cqw"}, "#fff"), ...chiziq(35, 18))
  else if (tuz === "band") e.append(i(0, 0, 100, 19, r(a)), i(0, 19, 100, 1.6, r(b)), sh({left: "6%", top: "5%", width: "88%", "font-size": "5cqw"}, "#fff"), ...chiziq(6, 32))
  else e.append(sh({left: "6%", top: "8%", width: "88%", "font-size": "5.4cqw"}, r(a)), ...chiziq(6, 32))
  return e
}
// Yuborish: tugmani band qiladi, xatoni forma ichida ko'rsatadi
const yubor = (xato, ish) => async e => {
  e.preventDefault()
  const t = e.submitter, eski = t?.textContent
  xato.replaceChildren()
  if (t) { t.disabled = true; t.textContent = t.dataset.kut || eski }
  try { await ish(new FormData(e.target)) } catch (x) {
    if (x.kod === 401) return location.hash = "#/kirish"
    xato.replaceChildren(x.message, x.kod === 402 ? el("a", {href: "/#/balans"}, " Balansni to'ldirish") : "")
  } finally { if (t) { t.disabled = false; t.textContent = eski } }
}
const kirishKerak = () => { if (!M.odam) { xotira.keyin = location.hash; location.hash = "#/kirish"; return true } }

// ---- sahifalar
const S = {}
S[""] = () => {
  let rol = M.odam?.rol || xotira.rol || "talaba", tur = ROL_ISH[rol][0]
  const turlar = el("div", {class: "tanlov", role: "radiogroup", "aria-label": "Ish turi", onchange: e => { tur = e.target.value; korsat() }})
  const turChiz = () => turlar.replaceChildren(...ROL_ISH[rol].map(k => el("label", {}, el("input", {type: "radio", name: "tur", value: k, checked: k === tur}), el("span", {}, M.turlar[k].nom))))
  const rollar = el("div", {class: "rollar", role: "radiogroup", "aria-label": "Siz kimsiz", onchange: e => { rol = xotira.rol = e.target.value; tur = ROL_ISH[rol][0]; turChiz(); korsat(); if (M.odam) { M.odam.rol = rol; tepa(); api("profil", {rol}).catch(() => {}) } }},
    Object.entries(ROL).map(([k, n]) => el("label", {}, el("input", {type: "radio", name: "rol", value: k, checked: k === rol}), el("span", {}, n))))
  turChiz()
  const namuna = el("div"), kir = el("input", {class: "yozuv", "aria-label": "Mavzu", placeholder: "Mavzuni shu yerga yozing", maxlength: 300, value: xotira.mavzu, autocomplete: "off"})
  const korsat = () => namuna.replaceChildren(tur === "slayd" ? ekran("siyoh", kir.value || "Slayd sarlavhasi") : bet(tur, kir.value))
  kir.addEventListener("input", korsat)
  korsat()
  const manzil = {slayd: "#/slayd", test: "#/test", krossvord: "#/test", dars: "#/dars", loyiha: "#/loyiha"}
  asosiy.replaceChildren(el("section", {class: "daftar"}, el("form", {class: "kirish", onsubmit: e => { e.preventDefault(); xotira.mavzu = kir.value; xotira.tur = tur; location.hash = manzil[tur] || "#/yozma" }},
    el("div", {}, el("h1", {}, "Mavzuni yozing, ishni tayyorlab beraman"), rollar, kir,
      turlar,
      el("p", {style: {"margin-top": "28px"}}, el("button", {class: "tugma"}, "Boshlash"))), namuna)),
    el("div", {class: "xona"}, el("h2", {}, "Qanday ishlaydi"), el("ol", {class: "qadam"},
      el("li", {}, el("h3", {}, "Mavzu va talablar"), el("p", {}, "Mavzuni yozasiz. Topshiriq rasmi yoki PDF bo'lsa, uni ham yuklaysiz.")),
      el("li", {}, el("h3", {}, "Rejani tasdiqlash"), el("p", {}, "Avval reja chiqadi. Uni o'zgartirasiz yoki o'zingiznikini yozasiz. " + (M.bepul ? "" : "Pul shu bosqichdan keyin yechiladi."))),
      el("li", {}, el("h3", {}, "Tayyor fayl"), el("p", {}, "Word yoki PowerPoint faylni yuklab olasiz. " + (M.bepul ? `Hozir bepul: kuniga ${M.kunlik} ta ish.` : "Ish chiqmasa, pul balansga qaytadi.")))),
      el("h2", {}, "Nimalar tayyorlanadi"), el("table", {class: "royxat"}, el("tbody", {}, Object.values(M.turlar).map(v => el("tr", {}, el("td", {}, el("b", {}, v.nom)), el("td", {class: "xira yashir"}, v.hajm.map(h => h.nom).join(", ")), el("td", {class: "raqam"}, v.hajm[0].narx ? som(v.hajm[0].narx) + "dan" : "bepul"))))),
      !M.odam && M.sovga > 0 && el("p", {style: {"margin-top": "24px", "font-weight": "600"}}, `Hisob ochsangiz, balansingizga ${som(M.sovga)} sovg'a tushadi.`),
      el("p", {class: "xira", style: {"margin-top": "28px"}}, "Matnni sun'iy intellekt yozadi va u xato qilishi mumkin. Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring.")))
}
function kodForma() {
  const xato = el("p", {class: "xato", role: "alert"})
  return el("form", {style: {"margin-top": "40px", "border-top": "1px solid var(--chiz)", "padding-top": "24px"}, onsubmit: yubor(xato, async f => {
    await api("kirish_kod", {kod: f.get("kod")}); await yangila(); const k = xotira.keyin; xotira.keyin = null; location.hash = k || "#/"
  })}, el("h2", {}, "Telegram orqali kirish"), el("p", {}, "Botga /kod deb yozing va kelgan raqamni shu yerga kiriting: ", el("a", {href: "https://t.me/" + M.tgbot, target: "_blank", rel: "noopener"}, "@" + M.tgbot)),
    maydon("Kod", el("input", {name: "kod", required: true, inputmode: "numeric", autocomplete: "one-time-code", maxlength: 12})), xato, el("div", {}, el("button", {class: "tugma ikki"}, "Kod bilan kirish")))
}
S.kirish = () => {
  let yangi = !!xotira.taklif
  const qur = () => {
    const xato = el("p", {class: "xato", role: "alert"})
    asosiy.replaceChildren(el("div", {class: "xona"}, el("div", {class: "tor-kir"}, el("h1", {}, yangi ? "Hisob ochish" : "Hisobga kirish"),
      el("form", {style: {"margin-top": "26px"}, onsubmit: yubor(xato, async f => {
        await api("kirish", {login: f.get("login"), parol: f.get("parol"), yangi, taklif: xotira.taklif}); await yangila(); const k = xotira.keyin; xotira.keyin = null; location.hash = k || "#/"
      })}, maydon("Login", el("input", {name: "login", required: true, autocomplete: "username", autocapitalize: "none", maxlength: 30}), yangi && "Lotin harfi, raqam, nuqta yoki pastki chiziq"),
        maydon("Parol", el("input", {name: "parol", type: "password", required: true, minlength: yangi ? 8 : null, autocomplete: yangi ? "new-password" : "current-password"}), yangi && "Kamida 8 belgi"), xato,
        el("div", {class: "yakun"}, el("button", {class: "tugma"}, yangi ? "Hisob ochish" : "Kirish"), el("button", {type: "button", class: "havola", onclick: () => { yangi = !yangi; qur() }}, yangi ? "Hisobim bor" : "Yangi hisob ochish"))),
      yangi && M.sovga > 0 && el("p", {style: {"margin-top": "18px"}}, `Yangi hisobga ${som(M.sovga)} sovg'a beriladi.`),
      !yangi && M.tgbot && kodForma())))
  }
  qur()
}
function rejaliSahifa(turlar, sarlavha, tavsif) {
  if (kirishKerak()) return
  let tur = turlar.includes(xotira.tur) ? xotira.tur : turlar[0], diz = Object.keys(M.dizayn)[0]
  const slayd = tur === "slayd", loyiha = tur === "loyiha", t = M.odam.titul
  const yon = el("aside", {}), hj = el("div", {}, hajmlar(tur)), xato = el("p", {class: "xato", role: "alert"})
  const mavzu = el("input", {name: "mavzu", maxlength: 300, value: xotira.mavzu, placeholder: "Masalan: Kichik biznesda raqamli to'lovlar"})
  const fayl = faylKir()
  const hjChiz = () => { const f = new FormData(forma); hj.replaceChildren(hajmlar(tur, f.get("tarif") === "kuchli", M.turlar[tur].hajm.find(h => h.nom === f.get("hajm"))?.nom)) }
  const korsat = () => {
    const f = new FormData(forma)
    yon.replaceChildren(el("p", {class: "nom"}, slayd ? "Tanlangan dizayn" : "Birinchi bet"), slayd ? ekran(diz, mavzu.value || "Slayd sarlavhasi") : bet(tur, mavzu.value, Object.fromEntries(f)))
    yon.hidden = loyiha && !f.get("muqova")
  }
  const forma = el("form", {oninput: korsat, onsubmit: yubor(xato, async f => {
      xotira.mavzu = mavzu.value
      const fl = [...fayl.files]; f.delete("fayl"); fl.forEach(x => f.append("fayl", x))
      if (!slayd && !f.has("tur")) f.set("tur", tur)
      if (slayd) f.set("tur", "slayd")
      if (loyiha) f.set("muqova", f.get("muqova") ? "1" : "0")
      if (!mavzu.value.trim() && !fl.length) throw new Error("Mavzuni yozing yoki fayl yuklang.")
      const r = await api("reja", f)
      rejaSahifa(r, f)
    })},
    turlar.length > 1 && (() => { const x = tanlov("Ish turi", "tur", turlar.map(k => [k, M.turlar[k].nom]), tur); x.addEventListener("change", e => { tur = e.target.value; hjChiz() }); return x })(),
    maydon("Mavzu", mavzu), el("div", {class: "juft"}, maydon("Fan", el("input", {name: "fan", maxlength: 100})), loyiha ? maydon("Sinf", el("input", {name: "sinf", maxlength: 60, placeholder: "Masalan: 8-sinf"})) : tilTanlov()), loyiha && tilTanlov(),
    !slayd && (() => { const x = tanlov("Tarif", "tarif", [["standart", "Standart", "bir marta yoziladi"], ["kuchli", "Kuchli", "yozilgach tekshirilib, zaif joyi qayta yoziladi"]], "standart"); x.addEventListener("change", hjChiz); return x })(), hj,
    slayd && el("fieldset", {class: "maydon"}, el("legend", {}, "Dizayn"), el("div", {class: "dizayn"}, Object.entries(M.dizayn).map(([k, d]) => el("label", {}, el("input", {type: "radio", name: "dizayn", value: k, checked: k === diz, onchange: () => { diz = k }}), el("div", {}, ekran(k, "Sarlavha"), el("p", {}, d.nom)))))),
    slayd && belgilash("rasm", "Slaydlarga mavzuga mos fotosuratlar qo'shilsin", true),
    faylMaydon(loyiha ? "Topshiriq rasmi yoki PDF" : "Rasm yoki fayl (ixtiyoriy)", fayl, "Ish shu material asosida yoziladi."),
    maydon("O'qituvchi talablari (ixtiyoriy)", el("textarea", {name: "talab", maxlength: 3000})),
    loyiha && belgilash("muqova", "Muqova va mundarija qo'shilsin", true),
    !slayd && belgilash("snoska", "Snoska (sahifa osti izohi) qo'shilsin"),
    el("details", {}, el("summary", {}, "Titul ma'lumotlari"), el("div", {}, Object.entries(TIT).map(([k, n]) => maydon(n, el("input", {name: k, maxlength: 150, value: t[k] || ""}))))),
    belgilash("ozim", "Rejani o'zim yozaman"),
    xato, el("div", {class: "yakun"}, el("button", {class: "tugma", "data-kut": "Reja tuzilyapti…"}, "Reja tuzish"), !M.bepul && el("span", {class: "xira"}, "Bu bosqichda pul yechilmaydi")))
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, sarlavha), el("p", {class: "xira", style: {"margin-top": "8px"}}, tavsif), el("div", {class: "ish"}, forma, yon)))
  korsat()
}
function rejaSahifa(r, f) {
  const xato = el("p", {class: "xato", role: "alert"}), slayd = f.get("tur") === "slayd"
  const narx = r.narx
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Rejani tekshiring"), el("div", {class: "ish"}, el("form", {onsubmit: yubor(xato, async x => {
    const j = await api("ish", {qoralama: r.id, mavzu: x.get("mavzu"), reja: x.get("reja")}); xotira.mavzu = ""; location.hash = "#/ish/" + j.id
  })}, maydon("Mavzu", el("input", {name: "mavzu", required: true, maxlength: 300, value: r.mavzu})),
    maydon("Reja", (() => { const x = el("textarea", {class: "reja", name: "reja", required: true}); x.value = r.reja; return x })(), slayd ? "Har qator bitta slayd sarlavhasi. Titul slaydi o'zi qo'shiladi." : "Har qator bitta bob. Bob ichidagi bo'limni - belgisi bilan boshlang. Kirish, xulosa va adabiyotlar o'zi qo'shiladi."),
    xato, el("div", {class: "yakun"}, el("button", {class: "tugma", "data-kut": "Boshlanyapti…"}, narx ? "Ishni yozish, " + som(narx) : "Ishni yozish"), el("button", {type: "button", class: "havola", onclick: chiz}, "Boshidan boshlash"))),
    el("aside", {}, el("p", {class: "nom"}, M.turlar[f.get("tur")].nom), el("p", {}, f.get("hajm") + ", " + M.tillar[f.get("til")]), !M.bepul && el("p", {class: "xira", style: {"margin-top": "12px"}}, "Balansingiz: " + som(M.odam.balans))))))
  asosiy.focus(); scrollTo(0, 0)
}
S.slayd = () => { xotira.tur = "slayd"; rejaliSahifa(["slayd"], "Slayd tayyorlash", "PowerPoint fayl chiqadi, har slaydda ma'ruzachi izohi bo'ladi.") }
S.yozma = () => rejaliSahifa(YOZMA, "Yozma ish", "Mustaqil ish, referat, kurs ishi, maqola yoki tezis. Word fayl chiqadi.")
S.loyiha = () => { xotira.tur = "loyiha"; rejaliSahifa(["loyiha"], "Loyiha ishi", "Topshiriq rasmini yuklang yoki mavzuni yozing. Word fayl chiqadi.") }
const VAQT = [[0, "Cheklanmagan"], [20, "20 soniya"], [30, "30 soniya"], [45, "45 soniya"], [60, "1 daqiqa"], [90, "1,5 daqiqa"], [120, "2 daqiqa"]]
const REJIM = [["mashq", "Mashq", "javob va izoh darhol ko'rinadi, qayta yechsa bo'ladi"], ["imtihon", "Imtihon", "bir marta yechiladi, javoblar ko'rsatilmaydi"]]
const vaqtTanlov = bor => maydon("Har savolga vaqt", el("select", {name: "vaqt"}, VAQT.map(([v, n]) => el("option", {value: v, selected: v === bor}, n))))
function oddiySahifa(turlar, sarlavha, tavsif) {
  if (kirishKerak()) return
  let tur = turlar.includes(xotira.tur) ? xotira.tur : turlar[0]
  const hj = el("div", {}, hajmlar(tur)), xato = el("p", {class: "xato", role: "alert"}), dars = tur === "dars", fayl = faylKir()
  const faqatTest = [tanlov("Savol turi", "savol", [["v", "Variantli"], ["t", "To'g'ri / noto'g'ri"], ["o", "Ochiq savol", "javobni o'zi yozadi"], ["a", "Aralash", "uchalasi birga"]], "v"),
    tanlov("Qiyinligi", "daraja", [["oson", "Oson"], ["o'rta", "O'rta"], ["qiyin", "Qiyin"]], "o'rta"), tanlov("Rejim", "rejim", REJIM, "mashq"), vaqtTanlov(0)]
  const moslash = () => { hj.replaceChildren(hajmlar(tur)); faqatTest.forEach(x => x.hidden = tur !== "test") }
  const tt = turlar.length > 1 && tanlov("Turi", "tur", turlar.map(k => [k, M.turlar[k].nom]), tur)
  tt && tt.addEventListener("change", e => { tur = e.target.value; moslash() })
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, sarlavha), el("p", {class: "xira", style: {"margin-top": "8px"}}, tavsif),
    el("div", {class: "ish"}, el("form", {onsubmit: yubor(xato, async f => {
      f.delete("fayl"); [...fayl.files].forEach(x => f.append("fayl", x)); f.set("tur", tur)
      const j = await api("test", f); xotira.mavzu = ""; location.hash = "#/ish/" + j.id
    })},
      tt, maydon("Mavzu", el("input", {name: "mavzu", required: true, maxlength: 300, value: xotira.mavzu})),
      el("div", {class: "juft"}, maydon("Fan", el("input", {name: "fan", maxlength: 100})), maydon("Sinf yoki kurs", el("input", {name: "sinf", maxlength: 60, placeholder: "Masalan: 6-sinf"}))),
      dars && maydon("O'qituvchi", el("input", {name: "ustoz", maxlength: 150, value: M.odam.titul.ustoz || ""})),
      tilTanlov(), hj, !dars && faqatTest,
      faylMaydon("Darslik sahifasi yoki konspekt (ixtiyoriy)", fayl, dars ? "Dars shu material asosida tuziladi." : "Savollar faqat shu materialdan tuziladi."),
      maydon("Qo'shimcha talablar (ixtiyoriy)", el("textarea", {name: "talab", maxlength: 3000})), xato, el("div", {}, el("button", {class: "tugma", "data-kut": "Yuborilyapti…"}, "Tayyorlash"))), el("aside"))))
  moslash()
}
S.test = () => oddiySahifa(["test", "krossvord"], "Test va krossvord", "Havolani o'quvchilarga yuborasiz, ular hisob ochmasdan yechadi. Kim qancha to'plagani sizga ko'rinadi.")
S.dars = () => { xotira.tur = "dars"; oddiySahifa(["dars"], "Dars ishlanmasi", "Maqsad, bosqichlar va daqiqalari, mavzu bayoni, savollar va uyga vazifa. Word fayl chiqadi.") }
const HOLAT = {jarayonda: "Tayyorlanyapti", tayyor: "Tayyor", xato: "Chiqmadi"}
S.ishlarim = async () => {
  if (kirishKerak()) return
  const r = await api("ishlar")
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Ishlarim"), r.length ? el("table", {class: "royxat"}, el("tbody", {}, r.map(x => el("tr", {}, el("td", {}, el("a", {href: "/#/ish/" + x.id}, x.mavzu), el("br"), el("span", {class: "xira"}, M.turlar[x.tur]?.nom + ", " + new Date(x.vaqt * 1000).toLocaleDateString("ru-RU"))), el("td", {}, HOLAT[x.holat])))))
    : el("p", {style: {"margin-top": "20px"}}, "Hali ish yo'q. ", el("a", {href: "/#/yozma"}, "Birinchi ishni boshlang"))))
}
S.ish = async id => {
  if (kirishKerak()) return
  const bu = location.hash, x = await api("ish/" + id)
  if (location.hash !== bu) return
  const q = el("div", {class: "xona"}, el("h1", {}, x.mavzu), el("p", {class: "xira", style: {margin: "8px 0 26px"}}, M.turlar[x.tur].nom))
  asosiy.replaceChildren(q)
  if (x.holat === "jarayonda") {
    const p = el("progress", {max: 100, value: x.foiz, "aria-label": "Bajarilishi"}), t = el("p", {role: "status"}, x.izoh)
    q.append(p, t, el("p", {class: "xira", style: {"margin-top": "16px"}}, "Sahifani yopsangiz ham ish to'xtamaydi. Uni «Ishlarim» bo'limidan topasiz."))
    const kuz = async () => {
      if (location.hash !== bu) return
      try { const y = await api("ish/" + id); if (location.hash !== bu) return; if (y.holat !== "jarayonda") { await yangila(); return S.ish(id) } p.value = y.foiz; t.textContent = y.izoh } catch {}
      taymer = setTimeout(kuz, 2500)
    }
    taymer = setTimeout(kuz, 1500)
    return
  }
  if (x.holat === "xato") return q.append(el("p", {class: "xato"}, x.izoh))
  const tug = el("div", {class: "yakun bosma-yoq", style: {"margin-bottom": "28px"}})
  const yukla = (n, q2, ikki) => el("a", {class: "tugma" + (ikki ? " ikki" : ""), href: `/api/ish/${id}/fayl${q2 || ""}`}, n)
  q.append(tug)
  if (x.tur === "test") tug.append(yukla("O'quvchi varaqasi (Word)"), yukla("Javoblar kaliti (Word)", "?kalit=1", true))
  else tug.append(x.fayl ? yukla(x.tur === "slayd" ? "PowerPoint faylni yuklab olish" : "Word faylni yuklab olish") : el("p", {}, "Fayl muddati tugab, o'chirilgan."))
  if (M.odam?.tg && M.tgbot && x.fayl) q.append(el("p", {style: {"margin-bottom": "14px"}}, "Fayl Telegram botga ham yuborildi: ", el("a", {href: "https://t.me/" + M.tgbot}, "@" + M.tgbot)))
  if (!x.natija) return q.append(el("p", {}, "Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring. Fayl 30 kun saqlanadi."))
  await egasi(q, x, id)
}
// ---- test egasining sahifasi: havola, rejim, natijalar, savollar
async function egasi(q, x, id) {
  const {havola} = await api(`ish/${id}/havola`, {}), manzil = (M.sayt || location.origin) + "/v/" + havola
  const nat = el("div"), kir = el("input", {readonly: true, value: manzil, onfocus: e => e.target.select()})
  const amal = t => api(`ish/${id}/amal`, t)
  q.append(el("section", {class: "qism"}, el("h2", {}, "O'quvchilarga havola"), el("div", {class: "nusxa"}, maydon("Havola", kir), el("button", {class: "tugma", onclick: async () => {
    try { await navigator.clipboard.writeText(manzil); xabar("Havola nusxalandi") } catch { kir.focus(); kir.select(); xabar("Havola belgilandi, uni nusxalang") }
  }}, "Nusxalash"), el("a", {class: "tugma ikki", href: manzil, target: "_blank"}, "Ochib ko'rish")),
    !M.sayt && /^(localhost|127\.)/.test(location.hostname) && el("p", {class: "xira"}, "Sayt hozir faqat shu kompyuterda ishlayapti, shuning uchun havola boshqa telefonlarda ochilmaydi. «Internetga chiqarish» faylini oching."),
    x.tur === "test" && el("form", {style: {"margin-top": "20px"}, onchange: async e => { const f = new FormData(e.currentTarget); try { await amal({amal: "sozla", rejim: f.get("rejim"), vaqt: f.get("vaqt")}); xabar("Saqlandi") } catch (y) { xabar(y.message) } }}, tanlov("Rejim", "rejim", REJIM, x.sozlama.rejim || "mashq"), vaqtTanlov(x.sozlama.vaqt || 0))), nat)
  const natChiz = async () => {
    const r = await api(`ish/${id}/natijalar`), jami = x.tur === "test" ? x.natija.savollar.length : x.natija.sozlar.length
    nat.replaceChildren(el("section", {class: "qism"}, el("div", {class: "yakun"}, el("h2", {}, "Natijalar"), el("button", {class: "havola", onclick: natChiz}, "Yangilash")),
      r.odam.length ? el("div", {class: "surish"}, el("table", {class: "royxat"}, el("thead", {}, el("tr", {}, ["Ism", x.tur === "test" ? "To'g'ri" : "So'z", "Vaqt", ""].map(h => el("th", {}, h)))), el("tbody", {}, r.odam.map(u => el("tr", {}, el("td", {}, u.ism, u.ochdi > 0 && el("span", {class: "xira"}, ` (${u.ochdi} harf ochgan)`)), el("td", {class: "raqam"}, `${u.ball} / ${jami}`),
        el("td", {class: "raqam"}, u.tugadi ? `${Math.floor((u.tugadi - u.boshi) / 60)} daq ${Math.round((u.tugadi - u.boshi) % 60)} s` : "tugatmagan"), el("td", {}, el("button", {class: "havola", "aria-label": u.ism + " natijasini o'chirish", onclick: async e => {
          if (e.target.dataset.ha) { try { await amal({amal: "natija_ochir", kalit: u.kalit}); await natChiz() } catch (y) { xabar(y.message) } } else { e.target.dataset.ha = 1; e.target.textContent = "Rostdan o'chirilsinmi?" }
        }}, "O'chirish"))))))) : el("p", {class: "xira", style: {"margin-top": "10px"}}, "Hali hech kim yechmagan."),
      r.xato.length > 0 && el("div", {style: {"margin-top": "22px"}}, el("h3", {}, "Eng ko'p xato qilingan savollar"), el("ul", {}, r.xato.map(s => el("li", {}, `${s.n}-savol, ${s.foiz}% xato: ${s.s}`))))))
  }
  await natChiz()
  if (x.tur === "test") {
    const ro = el("ol", {class: "savollar"})
    const chizS = () => ro.replaceChildren(...x.natija.savollar.map((s, i) => savolKorish(s, i, async t => { await amal(t); x.natija = (await api("ish/" + id)).natija; chizS() })))
    chizS()
    q.append(el("section", {class: "qism"}, el("h2", {}, "Savollar va javoblar"), el("p", {class: "xira", style: {margin: "6px 0 14px"}}, "O'quvchilarga yuborishdan oldin tekshirib chiqing."), ro))
  }
}
function savolKorish(s, i, amal) {
  const li = el("li", {})
  const korish = () => li.replaceChildren(el("b", {}, s.s), s.tur === "o" ? el("p", {class: "javob"}, "Javob: " + s.j.join("; ")) : el("ul", {}, s.v.map((v, j) => el("li", {class: j === s.t && "javob"}, v + (j === s.t ? " (to'g'ri)" : "")))), s.i && el("p", {class: "xira"}, s.i),
    el("div", {class: "yakun"}, el("button", {class: "havola", onclick: tahrir}, "Tahrirlash"), el("button", {class: "havola", onclick: async e => {
      if (!e.target.dataset.ha) { e.target.dataset.ha = 1; return e.target.textContent = "Rostdan o'chirilsinmi?" }
      try { await amal({amal: "savol_ochir", n: i}) } catch (y) { xabar(y.message) }
    }}, "O'chirish")))
  const tahrir = () => {
    const xato = el("p", {class: "xato", role: "alert"})
    li.replaceChildren(el("form", {onsubmit: yubor(xato, async f => { await amal({amal: "savol_yoz", n: i, s: f.get("s"), i: f.get("i"), j: f.get("j"), v: f.getAll("v"), t: f.has("t") ? +f.get("t") : null}); xabar("Saqlandi") })},
      maydon("Savol", (() => { const x = el("textarea", {name: "s", required: true, maxlength: 500}); x.value = s.s; return x })()),
      s.tur === "o" ? maydon("To'g'ri javoblar", el("input", {name: "j", required: true, value: s.j.join("; ")}), "Bir nechta bo'lsa, nuqtali vergul bilan ajrating")
        : el("fieldset", {class: "maydon"}, el("legend", {}, "Variantlar, to'g'risini belgilang"), s.v.map((v, j) => el("div", {class: "variant"}, el("input", {type: "radio", name: "t", value: j, checked: j === s.t, "aria-label": `${j + 1}-variant to'g'ri`}), el("input", {name: "v", value: v, required: true, maxlength: 300, readonly: s.tur === "t", "aria-label": `${j + 1}-variant`})))),
      maydon("Izoh", el("input", {name: "i", maxlength: 500, value: s.i || ""})), xato, el("div", {class: "yakun"}, el("button", {class: "tugma kichik"}, "Saqlash"), el("button", {type: "button", class: "havola", onclick: korish}, "Bekor qilish"))))
  }
  korish()
  return li
}
// ---- o'quvchi yechadigan sahifa
const saqla = (k, v) => { try { v === undefined ? localStorage.removeItem(k) : localStorage.setItem(k, v) } catch {} }
const ol = k => { try { return localStorage.getItem(k) } catch { return null } }
async function yechSahifa(h) {
  const m = await api("ommaviy/" + encodeURIComponent(h)), q = el("div", {class: "xona yech"}), kal = "yech_" + h
  asosiy.replaceChildren(q)
  const eski = ol(kal)
  if (eski) try { const u = await api("yech/" + eski); if (!u.tugadi || u.rejim === "imtihon") return davom(q, u, kal, h) } catch { saqla(kal) }
  const xato = el("p", {class: "xato", role: "alert"}), test = m.tur === "test", imt = m.sozlama.rejim === "imtihon"
  q.append(el("h1", {}, m.mavzu), el("p", {style: {margin: "14px 0 26px"}}, test ? `${m.soni} ta savol. ${m.sozlama.vaqt ? `Har savolga ${m.sozlama.vaqt} soniya. ` : ""}${imt ? "Imtihon: bir marta yechiladi, bergan javobingizni o'zgartirib bo'lmaydi." : "Mashq: javob to'g'ri yoki xatoligi darhol ko'rinadi."}` : `${m.soni} ta so'zli krossvord.`),
    el("form", {class: "tor-kir", onsubmit: yubor(xato, async f => { saqla("ism", f.get("ism")); const u = await api(`ommaviy/${encodeURIComponent(h)}/boshla`, {ism: f.get("ism")}); saqla(kal, u.urinish); davom(q, u, kal, h) })},
      maydon("Ism va familiyangiz", el("input", {name: "ism", required: true, minlength: 3, maxlength: 60, autocomplete: "name", value: ol("ism") || ""}), "Natijangiz shu ism bilan o'qituvchiga ko'rinadi"), xato, el("div", {}, el("button", {class: "tugma"}, "Boshlash"))))
}
const davom = (q, u, kal, h) => u.tur === "krossvord" ? krossOyna(q, u, kal, h) : testOyna(q, u, kal, h)
const yakunSahifa = (q, u, kal, h) => q.replaceChildren(el("h1", {}, u.mavzu), el("p", {style: {"margin-top": "20px"}}, u.ism), el("p", {class: "baho", role: "status"}, `${u.ball} / ${u.jami}`),
  el("p", {style: {margin: "12px 0 22px"}}, u.rejim === "imtihon" ? "Imtihon yakunlandi, natijangiz o'qituvchiga yuborildi." : "Natijangiz o'qituvchiga yuborildi."),
  u.rejim !== "imtihon" && el("button", {class: "tugma", onclick: () => { saqla(kal); yechSahifa(h) }}, "Qayta yechish"))
function testOyna(q, u, kal, h) {
  clearInterval(testOyna.t)
  if (u.tugadi) return yakunSahifa(q, u, kal, h)
  const s = u.savol, xato = el("p", {class: "xato", role: "alert"}), ost = el("div", {role: "status"}), soat = el("p", {class: "soat"})
  let yuborildi = false, tanla = null
  const keyingi = async () => { try { davom(q, await api("yech/" + u.urinish), kal, h); scrollTo(0, 0) } catch (e) { xato.replaceChildren(e.message + " ", el("button", {type: "button", class: "havola", onclick: keyingi}, "Qayta urinish")) } }
  const jonat = async a => {
    if (yuborildi) return
    yuborildi = true; clearInterval(testOyna.t); xato.textContent = ""
    let r
    try { r = await api("yech/" + u.urinish, {n: s.n, a}) } catch (e) { yuborildi = false; if (e.kod === 409) return keyingi(); return xato.textContent = e.message }
    if (u.rejim === "imtihon") return keyingi()
    f.querySelectorAll("input").forEach(x => x.disabled = true); tug.remove()
    f.querySelectorAll(".savol label").forEach((l, j) => l.className = j === r.togri ? "t" : j === a ? "x" : "")
    const b = el("button", {type: "button", class: "tugma", onclick: keyingi}, r.tugadi ? "Natijani ko'rish" : "Keyingi savol")
    ost.replaceChildren(el("p", {class: r.ok ? "togri" : "xato"}, r.ok ? "To'g'ri" : r.kech ? "Vaqt tugadi" : "Xato", !r.ok && s.tur === "o" && `. To'g'ri javob: ${r.togri}`), r.izoh && el("p", {style: {margin: "6px 0 16px"}}, r.izoh), b)
    b.focus()
  }
  const tug = el("button", {class: "tugma"}, "Javob berish")
  const f = el("form", {onsubmit: e => { e.preventDefault(); const d = new FormData(f), a = s.tur === "o" ? d.get("a").trim() : d.has("a") ? +d.get("a") : null; if (a === null || a === "") return xato.textContent = s.tur === "o" ? "Javobni yozing." : "Javobni tanlang."; jonat(a) }},
    s.tur === "o" ? maydon(s.s, el("input", {name: "a", autocomplete: "off", maxlength: 100}), "Qisqa javob yozing") : el("fieldset", {class: "savol"}, el("legend", {}, s.s), s.v.map((v, j) => el("label", {}, el("input", {type: "radio", name: "a", value: j}), v))), xato, el("div", {}, tug), ost)
  q.replaceChildren(el("div", {class: "yakun orasi"}, el("p", {class: "raqam"}, `${s.n + 1}-savol, jami ${u.jami}`), soat), el("progress", {max: u.jami, value: s.n, "aria-label": "Nechta savolga javob berildi"}), f)
  f.querySelector("input")?.focus({preventScroll: true})
  if (s.qoldi != null) {
    const tug_v = performance.now() + s.qoldi * 1000
    const yur = () => { const n = Math.max(0, Math.ceil((tug_v - performance.now()) / 1000)); soat.textContent = n + " s"; soat.classList.toggle("oz", n <= 5); if (!n) { const d = new FormData(f); jonat(s.tur === "o" ? (d.get("a") || "").trim() : d.has("a") ? +d.get("a") : null) } }
    yur(); testOyna.t = setInterval(yur, 250)
  }
}
function krossOyna(q, u, kal, h) {
  if (u.tugadi) return yakunSahifa(q, u, kal, h)
  const k = u.tor
  q.replaceChildren(el("h1", {}, u.mavzu))
  const kat = {}, tor = el("div", {class: "tor", style: {"--k": `min(38px, calc((100vw - 40px) / ${k.en}))`, "grid-template-columns": `repeat(${k.en}, var(--k))`}})
  let yon = "g", oxirgi = null
  const javob = () => Object.fromEntries(Object.entries(kat).map(([y, c]) => [y, c.value]))
  const bor = new Set(k.katak.map(a => a.q + "-" + a.u)), rq = {}
  k.sozlar.forEach(s => rq[s.q + "-" + s.u] = s.n)
  const sur = (a, b, n) => { const y = yon === "g" ? `${a}-${b + n}` : `${a + n}-${b}`; kat[y]?.focus() }
  for (let a = 0; a < k.boy; a++) for (let b = 0; b < k.en; b++) {
    const y = a + "-" + b, d = el("div")
    if (bor.has(y)) {
      const c = kat[y] = el("input", {class: "kat", maxlength: 2, autocomplete: "off", autocapitalize: "characters", "aria-label": `${a + 1}-qator, ${b + 1}-ustun${rq[y] ? ", " + rq[y] + "-so'z boshi" : ""}`})
      c.addEventListener("focus", () => { oxirgi = y; c.select() })
      c.addEventListener("click", () => { const g = bor.has(`${a}-${b + 1}`) || bor.has(`${a}-${b - 1}`), v = bor.has(`${a + 1}-${b}`) || bor.has(`${a - 1}-${b}`); if (!(g && v)) yon = g ? "g" : "v" })
      c.addEventListener("input", e => {
        c.className = "kat"
        const v = c.value.replace(/[’‘ʻʼ`´]/g, "'").toUpperCase()
        // O va G dan keyin apostrof kelishi mumkin: keyingi katakda yozilsa ham shu yerga qaytadi
        if (v === "'") { const o = yon === "g" ? kat[`${a}-${b - 1}`] : kat[`${a - 1}-${b}`]; c.value = ""; if (o && /^[OG]$/.test(o.value)) o.value += "'"; return }
        c.value = /^.'$/.test(v) ? v : v.slice(-1)
        if (c.value && !e.inputType?.startsWith("delete")) sur(a, b, 1)
      })
      c.addEventListener("keydown", e => {
        const s = {ArrowRight: ["g", 1], ArrowLeft: ["g", -1], ArrowDown: ["v", 1], ArrowUp: ["v", -1]}[e.key]
        if (s) { e.preventDefault(); yon = s[0]; sur(a, b, s[1]) } else if (e.key === "Backspace" && !c.value) { e.preventDefault(); sur(a, b, -1) }
      })
      d.append(rq[y] ? el("sup", {}, String(rq[y])) : "", c)
    }
    tor.append(d)
  }
  const nat = el("p", {role: "status", style: {"font-weight": "600"}}), royxat = (y, n) => el("div", {}, el("h3", {}, n), el("ol", {}, k.sozlar.filter(s => s.y === y).map(s => el("li", {}, el("button", {class: "havola", type: "button", style: {"text-align": "left"}, onclick: () => { yon = y; kat[s.q + "-" + s.u].focus() }}, `${s.n}. ${s.t} (${s.uz})`)))))
  const tekshir = yakun => async () => {
    try {
      const r = await api("yech/" + u.urinish, {javob: javob(), yakun}), t = new Set(r.togri)
      if (r.tugadi) return yakunSahifa(q, {...u, ball: r.ball, jami: r.jami}, kal, h)
      Object.entries(kat).forEach(([y, c]) => c.className = "kat" + (t.has(y) ? " t" : c.value ? " x" : ""))
      nat.textContent = `Topilgan so'zlar: ${r.ball} / ${r.jami}`
    } catch (e) { nat.textContent = e.message }
  }
  q.append(tor, el("div", {class: "yakun bosma-yoq"}, el("button", {class: "tugma", onclick: tekshir(false)}, "Tekshirish"), el("button", {class: "tugma ikki", onclick: async () => {
    if (!oxirgi) return nat.textContent = "Avval katakni tanlang."
    try { const r = await api("yech/" + u.urinish, {harf: oxirgi}); kat[oxirgi].value = r.harf; kat[oxirgi].className = "kat t"; nat.textContent = `Ochilgan harflar: ${r.ochdi}` } catch (e) { nat.textContent = e.message }
  }}, "Shu harfni ochish"), el("button", {class: "havola", onclick: tekshir(true)}, "Yakunlash"), nat), el("div", {class: "ustun", style: {"margin-top": "26px"}}, royxat("g", "Gorizontal"), royxat("v", "Vertikal")))
}
S.profil = async () => {
  if (kirishKerak()) return
  await yangila()
  const r = await api("profil"), o = M.odam, xato = el("p", {class: "xato", role: "alert"}), hav = (M.sayt || location.origin) + "/t/" + r.taklif
  const kir = el("input", {readonly: true, value: hav, onfocus: e => e.target.select()}), rl = tanlov("Siz kimsiz", "rol", Object.entries(ROL), o.rol)
  rl.addEventListener("change", async e => { await api("profil", {rol: e.target.value}); await yangila(); xabar("Saqlandi") })
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, o.login), el("div", {class: "tor-kir keng"},
    el("section", {class: "qism"}, rl),
    !M.bepul && el("section", {class: "qism"}, el("h2", {}, "Do'stingizni taklif qiling"), el("p", {style: {margin: "8px 0 14px"}}, `Do'stingiz shu havola orqali hisob ochib, birinchi marta balansini to'ldirsa, sizga ${som(M.taklif)} qo'shiladi.`), el("div", {class: "nusxa"}, maydon("Havolangiz", kir), el("button", {class: "tugma", onclick: async () => { try { await navigator.clipboard.writeText(hav); xabar("Havola nusxalandi") } catch { kir.focus(); kir.select() } }}, "Nusxalash")),
      el("p", {class: "xira", style: {"margin-top": "10px"}}, `Hisob ochganlar: ${r.dost}. Balans to'ldirganlar: ${r.faol}.`)),
    M.tgbot && el("section", {class: "qism"}, el("h2", {}, "Telegram"), el("p", {style: {margin: "8px 0 14px"}}, o.tg ? "Ulangan. Tayyor fayllar botga ham keladi, saytga /kod orqali kira olasiz." : "Ulasangiz, tayyor fayllar botga ham keladi va saytga parolsiz kira olasiz."),
      el("button", {class: "tugma ikki", onclick: async e => { try { const j = await api("profil", {tg: o.tg ? "uzish" : "ulash"}); if (j.havola) e.target.replaceWith(el("a", {class: "tugma", href: j.havola, target: "_blank", rel: "noopener"}, "Botni ochib, Start bosing")); else S.profil() } catch (y) { xabar(y.message) } }}, o.tg ? "Uzish" : "Telegramni ulash")),
    !o.admin && el("section", {class: "qism"}, el("h2", {}, "Parolni almashtirish"), el("form", {style: {"margin-top": "14px"}, onsubmit: yubor(xato, async f => { await api("profil", Object.fromEntries(f)); xabar("Parol almashtirildi"); S.profil() })},
      !o.tg && maydon("Hozirgi parol", el("input", {name: "eski", type: "password", required: true, autocomplete: "current-password"})), maydon("Yangi parol", el("input", {name: "yangi", type: "password", required: true, minlength: 8, autocomplete: "new-password"}), "Kamida 8 belgi"), xato, el("div", {}, el("button", {class: "tugma ikki"}, "Almashtirish")))))))
}
S.balans = async () => {
  if (kirishKerak()) return
  await yangila()
  const r = await api("toldirish"), xato = el("p", {class: "xato", role: "alert"})
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Balans: " + som(M.odam.balans)), el("div", {class: "ish"}, el("div", {}, M.karta ? el("form", {onsubmit: yubor(xato, async f => {
    await api("toldirish", {summa: +f.get("summa")}); xabar("So'rov yuborildi"); S.balans()
  })}, el("p", {}, "Shu kartaga pul o'tkazing, keyin summani yozib so'rov yuboring. Administrator tekshirgach, balansga tushadi."), el("p", {class: "baho", style: {"font-size": "2.4rem"}}, M.karta),
    maydon("O'tkazgan summangiz, so'm", el("input", {name: "summa", type: "number", min: 5000, max: 5000000, step: 1, required: true, inputmode: "numeric"})), xato, el("div", {}, el("button", {class: "tugma"}, "So'rov yuborish")), M.aloqa && el("p", {class: "xira"}, "Savol bo'lsa: " + M.aloqa))
    : el("p", {}, "Balansni to'ldirish uchun administratorga yozing" + (M.aloqa ? ": " + M.aloqa : "."))),
    el("aside", {}, el("h3", {}, "So'rovlarim"), r.length ? el("table", {class: "royxat"}, el("tbody", {}, r.map(x => el("tr", {}, el("td", {class: "raqam"}, som(x.summa)), el("td", {}, x.holat))))) : el("p", {class: "xira"}, "Hali so'rov yo'q.")))))
}
S.admin = async () => {
  if (kirishKerak()) return
  const r = await api("admin"), xato = el("p", {class: "xato", role: "alert"})
  const hal = (id, ha) => async e => { e.target.disabled = true; try { await api("admin/toldirish", {id, ha}); await yangila() } catch (x) { xabar(x.message) } S.admin() }
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Admin"), el("p", {style: {margin: "12px 0 32px"}}, `Foydalanuvchilar: ${r.odam}. Tushum: ${som(r.tushum)}. Tayyor ishlar: ${r.ish}, chiqmagani: ${r.xato}.`),
    el("h2", {}, "To'ldirish so'rovlari"), r.sorov.length ? el("table", {class: "royxat"}, el("tbody", {}, r.sorov.map(x => el("tr", {}, el("td", {}, x.login), el("td", {class: "raqam"}, som(x.summa)), el("td", {}, el("button", {class: "tugma kichik", onclick: hal(x.id, true)}, "Tasdiqlash"), " ", el("button", {class: "tugma ikki kichik", onclick: hal(x.id, false)}, "Rad etish"))))))
      : el("p", {class: "xira", style: {"margin-top": "10px"}}, "Kutayotgan so'rov yo'q."),
    el("h2", {style: {"margin-top": "44px"}}, "Parolni almashtirish"), el("form", {class: "tor-kir", style: {"margin-top": "16px"}, onsubmit: yubor(xato, async f => { await api("admin/parol", Object.fromEntries(f)); xabar("Parol almashtirildi") })},
      maydon("Login", el("input", {name: "login", required: true, autocomplete: "off"})), maydon("Yangi parol", el("input", {name: "parol", type: "password", minlength: 8, required: true, autocomplete: "new-password"})), xato, el("div", {}, el("button", {class: "tugma ikki"}, "Almashtirish")))))
}
// Bot ichida ochilganda Telegram ma'lumotni manzil oxiriga (#tgWebAppData=...) qo'shib beradi
async function botdanKirish() {
  const d = new URLSearchParams(location.hash.slice(1)).get("tgWebAppData")
  if (!location.hash.startsWith("#tgWebApp")) return
  history.replaceState(null, "", location.pathname)
  if (d) try { await api("kirish_tg", {data: d}) } catch (e) { xabar(e.message) }
}
async function chiz() {
  clearTimeout(taymer); clearInterval(testOyna.t)
  try {
    if (!M) await yangila(); else tepa()
    if (location.pathname.startsWith("/v/") && !location.hash) {
      return await yechSahifa(location.pathname.slice(3))
    }
    if (location.pathname.startsWith("/t/")) { xotira.taklif = location.pathname.slice(3); history.replaceState(null, "", "/" + (location.hash || (M.odam ? "" : "#/kirish"))) }
    const [n, id] = location.hash.replace(/^#\/?/, "").split("/")
    await (Object.hasOwn(S, n) ? S[n] : S[""])(id)
    scrollTo(0, 0)
  } catch (e) {
    if (e.kod === 401) { M = null; await yangila(); return location.hash = "#/kirish" }
    asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Sahifa ochilmadi"), el("p", {style: {margin: "14px 0"}}, e.message), el("button", {class: "tugma", onclick: chiz}, "Qayta urinish")))
  }
}
addEventListener("hashchange", chiz)
botdanKirish().then(chiz)
