// Yordamchi talaba AI: sahifalar. Foydalanuvchi matni faqat textContent orqali chiqadi.
const asosiy = document.getElementById("asosiy")
let M, taymer, belgi = 0
const xotira = {mavzu: ""}
const YOZMA = ["mustaqil", "referat", "kurs", "maqola", "ilmiy"]
const TIT = {otm: "O'quv yurti", fakultet: "Fakultet yoki kafedra", guruh: "Guruh yoki sinf", talaba: "Ism-familiyangiz", ustoz: "O'qituvchi"}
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
  document.getElementById("nav").replaceChildren(...[["#/slayd", "Slayd"], ["#/yozma", "Yozma ish"], ["#/test", "Test va krossvord"], ["#/loyiha", "Loyiha ishi"], o && ["#/ishlarim", "Ishlarim"], o?.admin && ["#/admin", "Admin"]]
    .filter(Boolean).map(([h, n]) => el("a", {href: "/" + h, "aria-current": bu === h && "page"}, n)))
  document.getElementById("hisob").replaceChildren(...(o ? [el("a", {class: "tugma ikki kichik raqam", href: "/#/balans"}, som(o.balans)), el("button", {class: "havola", onclick: async () => { await api("chiqish", {}); await yangila(); location.hash = "#/"; chiz() }}, "Chiqish")]
    : [el("a", {class: "tugma kichik", href: "/#/kirish"}, "Kirish")]))
}
// ---- bo'laklar
const maydon = (nom, kir, izoh) => { kir.id ||= "m" + ++belgi; return el("div", {class: "maydon"}, el("label", {for: kir.id}, nom), kir, izoh && el("small", {}, izoh)) }
const tanlov = (nom, name, q, bor) => el("fieldset", {class: "maydon"}, el("legend", {}, nom), el("div", {class: "tanlov"}, q.map(([v, t, s]) => el("label", {}, el("input", {type: "radio", name, value: v, checked: v === bor}), el("span", {}, t, s && el("small", {}, s))))))
const tilTanlov = () => maydon("Ish tili", el("select", {name: "til"}, Object.entries(M.tillar).map(([k, v]) => el("option", {value: k}, v))))
const hajmlar = tur => tanlov("Hajmi", "hajm", M.turlar[tur].hajm.map(h => [h.nom, h.nom, som(h.narx)]), M.turlar[tur].hajm[0].nom)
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
  let tur = "mustaqil"
  const namuna = el("div"), kir = el("input", {class: "yozuv", "aria-label": "Mavzu", placeholder: "Mavzuni shu yerga yozing", maxlength: 300, value: xotira.mavzu, autocomplete: "off"})
  const korsat = () => namuna.replaceChildren(tur === "slayd" ? ekran("siyoh", kir.value || "Slayd sarlavhasi") : bet(tur, kir.value))
  kir.addEventListener("input", korsat)
  korsat()
  const manzil = {slayd: "#/slayd", test: "#/test", loyiha: "#/loyiha"}
  asosiy.replaceChildren(el("section", {class: "daftar"}, el("form", {class: "kirish", onsubmit: e => { e.preventDefault(); xotira.mavzu = kir.value; xotira.tur = tur; location.hash = manzil[tur] || "#/yozma" }},
    el("div", {}, el("h1", {}, "Mavzuni yozing, ishni tayyorlab beraman"), kir,
      el("div", {class: "tanlov", role: "radiogroup", "aria-label": "Ish turi", onchange: e => { tur = e.target.value; korsat() }}, ["mustaqil", "slayd", "referat", "kurs", "test", "loyiha"].map(k => el("label", {}, el("input", {type: "radio", name: "tur", value: k, checked: k === tur}), el("span", {}, M.turlar[k].nom)))),
      el("p", {style: {"margin-top": "28px"}}, el("button", {class: "tugma"}, "Boshlash"))), namuna)),
    el("div", {class: "xona"}, el("h2", {}, "Qanday ishlaydi"), el("ol", {class: "qadam"},
      el("li", {}, el("h3", {}, "Mavzu va talablar"), el("p", {}, "Mavzuni yozasiz. Topshiriq rasmi yoki PDF bo'lsa, uni ham yuklaysiz.")),
      el("li", {}, el("h3", {}, "Rejani tasdiqlash"), el("p", {}, "Avval reja chiqadi. Uni o'zgartirasiz yoki o'zingiznikini yozasiz. Pul shu bosqichdan keyin yechiladi.")),
      el("li", {}, el("h3", {}, "Tayyor fayl"), el("p", {}, "Word yoki PowerPoint faylni yuklab olasiz. Ish chiqmasa, pul balansga qaytadi."))),
      el("h2", {}, "Nimalar tayyorlanadi"), el("table", {class: "royxat"}, el("tbody", {}, Object.values(M.turlar).map(v => el("tr", {}, el("td", {}, el("b", {}, v.nom)), el("td", {class: "xira yashir"}, v.hajm.map(h => h.nom).join(", ")), el("td", {class: "raqam"}, som(v.hajm[0].narx) + "dan"))))),
      el("p", {class: "xira", style: {"margin-top": "28px"}}, "Matnni sun'iy intellekt yozadi va u xato qilishi mumkin. Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring.")))
}
S.kirish = () => {
  let yangi = false
  const qur = () => {
    const xato = el("p", {class: "xato", role: "alert"})
    asosiy.replaceChildren(el("div", {class: "xona"}, el("div", {class: "tor-kir"}, el("h1", {}, yangi ? "Hisob ochish" : "Hisobga kirish"),
      el("form", {style: {"margin-top": "26px"}, onsubmit: yubor(xato, async f => {
        await api("kirish", {login: f.get("login"), parol: f.get("parol"), yangi}); await yangila(); const k = xotira.keyin; xotira.keyin = null; location.hash = k || "#/"
      })}, maydon("Login", el("input", {name: "login", required: true, autocomplete: "username", autocapitalize: "none", maxlength: 30}), yangi && "Lotin harfi, raqam, nuqta yoki pastki chiziq"),
        maydon("Parol", el("input", {name: "parol", type: "password", required: true, minlength: yangi ? 8 : null, autocomplete: yangi ? "new-password" : "current-password"}), yangi && "Kamida 8 belgi"), xato,
        el("div", {class: "yakun"}, el("button", {class: "tugma"}, yangi ? "Hisob ochish" : "Kirish"), el("button", {type: "button", class: "havola", onclick: () => { yangi = !yangi; qur() }}, yangi ? "Hisobim bor" : "Yangi hisob ochish"))))))
  }
  qur()
}
function rejaliSahifa(turlar, sarlavha, tavsif) {
  if (kirishKerak()) return
  let tur = turlar.includes(xotira.tur) ? xotira.tur : turlar[0], diz = Object.keys(M.dizayn)[0]
  const slayd = tur === "slayd", loyiha = tur === "loyiha", t = M.odam.titul
  const yon = el("aside", {}), hj = el("div", {}, hajmlar(tur)), xato = el("p", {class: "xato", role: "alert"})
  const mavzu = el("input", {name: "mavzu", maxlength: 300, value: xotira.mavzu, placeholder: "Masalan: Kichik biznesda raqamli to'lovlar"})
  const fayl = el("input", {type: "file", name: "fayl", multiple: true, accept: ".jpg,.jpeg,.png,.webp,.pdf,.docx,.txt"})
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
    turlar.length > 1 && (() => { const x = tanlov("Ish turi", "tur", turlar.map(k => [k, M.turlar[k].nom]), tur); x.addEventListener("change", e => { tur = e.target.value; hj.replaceChildren(hajmlar(tur)) }); return x })(),
    maydon("Mavzu", mavzu), el("div", {class: "juft"}, maydon("Fan", el("input", {name: "fan", maxlength: 100})), loyiha ? maydon("Sinf", el("input", {name: "sinf", maxlength: 60, placeholder: "Masalan: 8-sinf"})) : tilTanlov()), loyiha && tilTanlov(), hj,
    slayd && el("fieldset", {class: "maydon"}, el("legend", {}, "Dizayn"), el("div", {class: "dizayn"}, Object.entries(M.dizayn).map(([k, d]) => el("label", {}, el("input", {type: "radio", name: "dizayn", value: k, checked: k === diz, onchange: () => { diz = k }}), el("div", {}, ekran(k, "Sarlavha"), el("p", {}, d.nom)))))),
    maydon(loyiha ? "Topshiriq rasmi yoki PDF" : "Rasm yoki fayl (ixtiyoriy)", fayl, "Ish shu material asosida yoziladi. 6 tagacha JPG, PNG, PDF, DOCX yoki TXT, jami 13 MB."),
    maydon("O'qituvchi talablari (ixtiyoriy)", el("textarea", {name: "talab", maxlength: 3000})),
    loyiha && el("label", {}, el("input", {type: "checkbox", name: "muqova", checked: true}), " Muqova va mundarija qo'shilsin"),
    el("details", {}, el("summary", {}, "Titul ma'lumotlari"), el("div", {}, Object.entries(TIT).map(([k, n]) => maydon(n, el("input", {name: k, maxlength: 150, value: t[k] || ""}))))),
    el("label", {}, el("input", {type: "checkbox", name: "ozim", value: "1"}), " Rejani o'zim yozaman"),
    xato, el("div", {class: "yakun"}, el("button", {class: "tugma", "data-kut": "Reja tuzilyapti…"}, "Reja tuzish"), el("span", {class: "xira"}, "Bu bosqichda pul yechilmaydi")))
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, sarlavha), el("p", {class: "xira", style: {"margin-top": "8px"}}, tavsif), el("div", {class: "ish"}, forma, yon)))
  korsat()
}
function rejaSahifa(r, f) {
  const xato = el("p", {class: "xato", role: "alert"}), slayd = f.get("tur") === "slayd"
  const narx = M.turlar[f.get("tur")].hajm.find(h => h.nom === f.get("hajm")).narx
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Rejani tekshiring"), el("div", {class: "ish"}, el("form", {onsubmit: yubor(xato, async x => {
    const j = await api("ish", {qoralama: r.id, mavzu: x.get("mavzu"), reja: x.get("reja")}); xotira.mavzu = ""; location.hash = "#/ish/" + j.id
  })}, maydon("Mavzu", el("input", {name: "mavzu", required: true, maxlength: 300, value: r.mavzu})),
    maydon("Reja", (() => { const x = el("textarea", {class: "reja", name: "reja", required: true}); x.value = r.reja; return x })(), slayd ? "Har qator bitta slayd sarlavhasi. Titul slaydi o'zi qo'shiladi." : "Har qator bitta bob. Bob ichidagi bo'limni - belgisi bilan boshlang. Kirish, xulosa va adabiyotlar o'zi qo'shiladi."),
    xato, el("div", {class: "yakun"}, el("button", {class: "tugma", "data-kut": "Boshlanyapti…"}, "Ishni yozish, " + som(narx)), el("button", {type: "button", class: "havola", onclick: chiz}, "Boshidan boshlash"))),
    el("aside", {}, el("p", {class: "nom"}, M.turlar[f.get("tur")].nom), el("p", {}, f.get("hajm") + ", " + M.tillar[f.get("til")]), el("p", {class: "xira", style: {"margin-top": "12px"}}, "Balansingiz: " + som(M.odam.balans))))))
  asosiy.focus(); scrollTo(0, 0)
}
S.slayd = () => { xotira.tur = "slayd"; rejaliSahifa(["slayd"], "Slayd tayyorlash", "PowerPoint fayl chiqadi, har slaydda ma'ruzachi izohi bo'ladi.") }
S.yozma = () => rejaliSahifa(YOZMA, "Yozma ish", "Mustaqil ish, referat, kurs ishi, maqola yoki tezis. Word fayl chiqadi.")
S.loyiha = () => { xotira.tur = "loyiha"; rejaliSahifa(["loyiha"], "Loyiha ishi", "Topshiriq rasmini yuklang yoki mavzuni yozing. Word fayl chiqadi.") }
S.test = () => {
  if (kirishKerak()) return
  let tur = "test"
  const hj = el("div", {}, hajmlar(tur)), xato = el("p", {class: "xato", role: "alert"}), dar = tanlov("Qiyinligi", "daraja", [["oson", "Oson"], ["o'rta", "O'rta"], ["qiyin", "Qiyin"]], "o'rta")
  const tt = tanlov("Turi", "tur", [["test", "Test", "saytda yechiladi, Word ham bor"], ["krossvord", "Krossvord", "saytda yechiladi, Word ham bor"]], tur)
  tt.addEventListener("change", e => { tur = e.target.value; hj.replaceChildren(hajmlar(tur)); dar.hidden = tur !== "test" })
  asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Test va krossvord"), el("p", {class: "xira", style: {"margin-top": "8px"}}, "Tayyor bo'lgach, havolasini o'quvchilarga yuborsangiz, ular saytda hisobsiz yechadi."),
    el("div", {class: "ish"}, el("form", {onsubmit: yubor(xato, async f => { const j = await api("test", Object.fromEntries(f)); xotira.mavzu = ""; location.hash = "#/ish/" + j.id })},
      tt, maydon("Mavzu", el("input", {name: "mavzu", required: true, maxlength: 300, value: xotira.mavzu})), el("div", {class: "juft"}, maydon("Fan", el("input", {name: "fan", maxlength: 100})), maydon("Sinf yoki kurs", el("input", {name: "sinf", maxlength: 60}))),
      tilTanlov(), hj, dar, maydon("Qo'shimcha talablar (ixtiyoriy)", el("textarea", {name: "talab", maxlength: 3000})), xato, el("div", {}, el("button", {class: "tugma", "data-kut": "Boshlanyapti…"}, "Tayyorlash"))), el("aside"))))
}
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
  const tug = el("div", {class: "yakun bosma-yoq", style: {"margin-bottom": "28px"}}, x.fayl ? el("a", {class: "tugma", href: `/api/ish/${id}/fayl`}, x.tur === "slayd" ? "PowerPoint faylni yuklab olish" : "Word faylni yuklab olish") : el("p", {}, "Fayl muddati tugab, o'chirilgan."))
  q.append(tug)
  if (x.natija) {
    tug.append(el("button", {class: "tugma ikki", onclick: async () => {
      try {
        const h = location.origin + "/v/" + (await api(`ish/${id}/havola`, {})).havola
        await navigator.clipboard.writeText(h).then(() => xabar("Havola nusxalandi"), () => prompt("Havola:", h))
      } catch (e) { xabar(e.message) }
    }}, "Havolani nusxalash"))
    const {havola} = await api(`ish/${id}/havola`, {})
    oyna(q, havola, await api("ommaviy/" + havola))
  } else q.append(el("p", {}, "Topshirishdan oldin o'qib chiqing, fakt va adabiyotlarni tekshiring. Fayl 30 kun saqlanadi."))
}
// ---- test va krossvordni yechish
function oyna(q, h, x) { x.tur === "test" ? testOyna(q, h, x.natija.savollar) : krossOyna(q, h, x.natija) }
function testOyna(q, h, sav) {
  const xato = el("p", {class: "xato", role: "alert"}), nat = el("div", {role: "status"})
  const bloklar = sav.map((s, i) => el("fieldset", {class: "savol"}, el("legend", {}, `${i + 1}. ${s.s}`), s.v.map((v, j) => el("label", {}, el("input", {type: "radio", name: "s" + i, value: j}), v))))
  const f = el("form", {style: {gap: "0"}, onsubmit: yubor(xato, async d => {
    const jv = sav.map((_, i) => d.has("s" + i) ? +d.get("s" + i) : -1), yoq = jv.indexOf(-1)
    if (yoq >= 0) { bloklar[yoq].querySelector("input").focus(); throw new Error(`${yoq + 1}-savolga javob bering.`) }
    const r = await api("ommaviy/" + h, {javob: jv})
    bloklar.forEach((b, i) => {
      b.querySelectorAll("label").forEach((l, j) => { l.className = j === r.togri[i] ? "t" : j === jv[i] ? "x" : ""; l.firstChild.disabled = true })
      if (r.izoh[i]) b.append(el("p", {class: "xira"}, r.izoh[i]))
    })
    nat.replaceChildren(el("p", {class: "baho"}, `${r.ball} / ${sav.length}`), el("button", {type: "button", class: "tugma ikki", onclick: () => { f.remove(); testOyna(q, h, sav) }}, "Qayta yechish"))
    tek.remove(); nat.scrollIntoView({block: "center"})
  })}, bloklar, xato, nat)
  const tek = el("div", {}, el("button", {class: "tugma"}, "Javoblarni tekshirish"))
  f.append(tek); q.append(f)
}
function krossOyna(q, h, k) {
  const kat = {}, tor = el("div", {class: "tor", style: {"--k": `min(38px, calc((100vw - 40px) / ${k.en}))`, "grid-template-columns": `repeat(${k.en}, var(--k))`}})
  let yon = "g"
  const bor = new Set(k.katak.map(a => a.q + "-" + a.u)), rq = {}
  k.sozlar.forEach(s => rq[s.q + "-" + s.u] = s.n)
  const sur = (a, b, n) => { const y = yon === "g" ? `${a}-${b + n}` : `${a + n}-${b}`; kat[y]?.focus() }
  for (let a = 0; a < k.boy; a++) for (let b = 0; b < k.en; b++) {
    const y = a + "-" + b, d = el("div")
    if (bor.has(y)) {
      const c = kat[y] = el("input", {class: "kat", maxlength: 2, autocomplete: "off", autocapitalize: "characters", "aria-label": `${a + 1}-qator, ${b + 1}-ustun${rq[y] ? ", " + rq[y] + "-so'z boshi" : ""}`})
      c.addEventListener("focus", () => c.select())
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
  q.append(tor, el("div", {class: "yakun bosma-yoq"}, el("button", {class: "tugma", onclick: async () => {
    try {
      const r = await api("ommaviy/" + h, {javob: Object.fromEntries(Object.entries(kat).map(([y, c]) => [y, c.value]))}), t = new Set(r.togri)
      Object.entries(kat).forEach(([y, c]) => c.className = "kat" + (t.has(y) ? " t" : c.value ? " x" : ""))
      nat.textContent = t.size === r.jami ? "Hammasi to'g'ri!" : `To'g'ri harflar: ${t.size} / ${r.jami}`
    } catch (e) { nat.textContent = e.message }
  }}, "Tekshirish"), nat), el("div", {class: "ustun", style: {"margin-top": "26px"}}, royxat("g", "Gorizontal"), royxat("v", "Vertikal")))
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
async function chiz() {
  clearTimeout(taymer)
  try {
    if (!M) await yangila(); else tepa()
    if (location.pathname.startsWith("/v/") && !location.hash) {
      const h = location.pathname.slice(3), x = await api("ommaviy/" + encodeURIComponent(h)), q = el("div", {class: "xona"}, el("h1", {style: {"margin-bottom": "26px"}}, x.mavzu))
      asosiy.replaceChildren(q); return oyna(q, h, x)
    }
    const [n, id] = location.hash.replace(/^#\/?/, "").split("/")
    await (Object.hasOwn(S, n) ? S[n] : S[""])(id)
    scrollTo(0, 0)
  } catch (e) {
    if (e.kod === 401) { M = null; await yangila(); return location.hash = "#/kirish" }
    asosiy.replaceChildren(el("div", {class: "xona"}, el("h1", {}, "Sahifa ochilmadi"), el("p", {style: {margin: "14px 0"}}, e.message), el("button", {class: "tugma", onclick: chiz}, "Qayta urinish")))
  }
}
addEventListener("hashchange", chiz)
chiz()
