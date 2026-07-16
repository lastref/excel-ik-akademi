#!/usr/bin/env python3
"""Excel İK Akademi — gerçek render testi.

Uygulama betiğini sahte bir DOM (domshim.js) üstünde GERÇEKTEN çalıştırır:
47 dersin tamamını render eder, 38 alıştırmanın doğru cevabı kabul edip
yanlışı reddettiğini sınar, quiz/tema/arama/ilerleme akışlarını doğrular.

Çalıştırma:  python3 tests/render_test.py        (macOS gerektirir — jsc kullanır)
"""
import re, sys, subprocess, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, os.pardir, "index.html")
OUT = os.path.join(HERE, "_render.js")
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"

html = open(SRC, encoding="utf-8").read()
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
engine, fndb, course, app = scripts[0], scripts[1], scripts[2], scripts[3]
shim = open(os.path.join(HERE, "domshim.js"), encoding="utf-8").read()

# Uygulama betiği bir IIFE; sonuna hook ekleyerek iç fonksiyonlara erişemeyiz.
# Bunun yerine hash yönlendirmesini tetikleyip route()'u çalıştırırız.
test = shim + r"""
var FAIL = 0;
function bad(m){ FAIL++; print("  ✗ " + m); }
function ok(m){ print("  ✓ " + m); }

// ---------- motor + veri ----------
""" + engine + "\n" + fndb + "\n" + course + r"""

// ---------- uygulama (GERÇEKTEN çalıştırılıyor) ----------
try {
""" + app + r"""
  ok("Uygulama başlatıldı (hata yok)");
} catch(e) {
  bad("BAŞLATMA HATASI: " + e + (e.stack ? "\n     " + e.stack.split("\n")[0] : ""));
  print("\n  Hata: " + FAIL);
  print("  *** BAŞARISIZ ***");
  throw e;
}

var XL = window.XL, COURSE = window.COURSE;
var view = document.querySelector("#view");
var toc  = document.querySelector("#toc");

// ---------- 1. Karşılama ekranı render oldu mu? ----------
if (!view.children.length) bad("Karşılama ekranı boş render edildi");
else ok("Karşılama ekranı render edildi (" + view._all().length + " düğüm)");

if (!toc._all().length) bad("Müfredat rayı (TOC) boş");
else ok("Müfredat rayı render edildi (" + toc.querySelectorAll(".les-btn").length + " ders düğmesi)");

// ---------- 2. HER dersi render et ----------
print("");
print("=== 47 DERSİN TAMAMI RENDER EDİLİYOR ===");
var rendered = 0, nodes = 0;
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    try {
      location.hash = "#" + l.id;
      window._onhashchange({});         // route() tetiklenir
      var n = view._all().length;
      if (n < 10) throw new Error("şüpheli derecede az düğüm: " + n);
      // ders başlığı gerçekten yazılmış mı?
      var h2 = view.querySelector("h2");
      if (!h2 || h2.textContent.indexOf(l.title.slice(0, 12)) < 0)
        throw new Error("başlık eşleşmedi: '" + (h2 ? h2.textContent : "yok") + "'");
      rendered++; nodes += n;
    } catch(e) {
      bad(l.id + " (" + l.title + "): " + e.message);
    }
  });
});
ok(rendered + "/47 ders render edildi, toplam " + nodes + " DOM düğümü");

// ---------- 3. Formül sözlüğü ----------
print("");
print("=== SÖZLÜK SAYFASI ===");
try {
  location.hash = "#ref";
  window._onhashchange({});
  var rows = view.querySelectorAll("tr");
  if (rows.length < 80) throw new Error("sözlük tablosu eksik: " + rows.length + " satır");
  ok("Sözlük render edildi (" + rows.length + " satır)");
} catch(e) { bad("Sözlük: " + e.message); }

// ---------- 4. Dil değiştirme (TR/EN) ----------
print("");
print("=== TR / EN ÇEVİRİSİ ===");
try {
  location.hash = "#m5l2";
  window._onhashchange({});
  var trTxt = view.querySelector(".fnc-name").textContent;
  document.querySelector("#lang-en").onclick();   // EN'e geç
  var enTxt = view.querySelector(".fnc-name").textContent;
  document.querySelector("#lang-tr").onclick();   // geri dön
  var backTxt = view.querySelector(".fnc-name").textContent;
  if (trTxt !== "ETOPLA") throw new Error("TR adı beklenmedik: " + trTxt);
  if (enTxt !== "SUMIF")  throw new Error("EN adı beklenmedik: " + enTxt);
  if (backTxt !== "ETOPLA") throw new Error("TR'ye dönüş bozuk: " + backTxt);
  ok("Fonksiyon adı çevrildi: ETOPLA ⇄ SUMIF");
} catch(e) { bad("Dil değiştirme: " + e.message); }

// ---------- 5. İlerleme / localStorage ----------
print("");
print("=== İLERLEME KAYDI ===");
try {
  location.hash = "#m1l1";
  window._onhashchange({});
  var doneBtn = view.querySelector(".done-btn");
  if (!doneBtn) throw new Error("'tamamladım' düğmesi yok");
  doneBtn.onclick();
  var saved = JSON.parse(localStorage.getItem("xlik.v2") || "{}");
  if (!saved.done || saved.done.indexOf("m1l1") < 0)
    throw new Error("localStorage'a yazılmadı: " + JSON.stringify(saved));
  var pct = document.querySelector("#pct").textContent;
  if (pct === "%0") throw new Error("ilerleme yüzdesi güncellenmedi: " + pct);
  ok("Ders tamamlandı → localStorage + ilerleme: " + pct);
  doneBtn.onclick(); // geri al
} catch(e) { bad("İlerleme: " + e.message); }

// ---------- 6. Tema ----------
print("");
print("=== TEMA ===");
try {
  document.querySelector("#th-d").onclick();
  if (documentElement.getAttribute("data-theme") !== "dark")
    throw new Error("koyu tema uygulanmadı");
  document.querySelector("#th-l").onclick();
  if (documentElement.getAttribute("data-theme") !== "light")
    throw new Error("açık tema uygulanmadı");
  ok("Koyu / açık tema geçişi çalışıyor");
} catch(e) { bad("Tema: " + e.message); }

// ---------- 7. Arama ----------
print("");
print("=== ARAMA ===");
try {
  var q = document.querySelector("#q");
  var before = toc.querySelectorAll(".les-btn").length;
  q.value = "kıdem";
  q._listeners["input"][0]({ target: { value: "kıdem" } });
  var after = toc.querySelectorAll(".les-btn").length;
  if (after >= before) throw new Error("filtre daraltmadı: " + before + " → " + after);
  if (after === 0) throw new Error("filtre her şeyi sildi");
  q._listeners["input"][0]({ target: { value: "" } });
  var reset = toc.querySelectorAll(".les-btn").length;
  if (reset !== before) throw new Error("filtre sıfırlanmadı: " + reset + " ≠ " + before);
  ok("Arama: " + before + " ders → 'kıdem' → " + after + " ders → sıfırla → " + reset);
} catch(e) { bad("Arama: " + e.message); }

// ---------- 8. Canlı formül çubuğu + alıştırma kontrolü ----------
print("");
print("=== ALIŞTIRMA KONTROL MEKANİZMASI ===");
var labsOk = 0, labsBad = 0;
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    var labs = (l.body || []).filter(function(b){ return b.t === "lab"; });
    if (!labs.length) return;
    try {
      location.hash = "#" + l.id;
      window._onhashchange({});
      var labEls = view.querySelectorAll(".lab");
      labEls.forEach(function(labEl, i) {
        var spec = labs[i];
        var input = labEl.querySelector("input");
        var btns = labEl.querySelectorAll(".btn");
        var check = btns[0];
        var verd = labEl.querySelector(".verdict");
        if (!input || !check || !verd) throw new Error("lab bileşenleri eksik");

        // (a) DOĞRU cevap kabul edilmeli
        input.value = spec.lab.solution;
        check.onclick();
        if (verd._className.indexOf("ok") < 0)
          throw new Error("doğru çözüm REDDEDİLDİ (" + spec.lab.solution + ") → " + verd.textContent);

        // (b) YANLIŞ cevap reddedilmeli
        input.value = "=1+1";
        check.onclick();
        if (verd._className.indexOf("no") < 0)
          throw new Error("yanlış cevap (=1+1) KABUL EDİLDİ");

        // (c) boş cevap reddedilmeli
        input.value = "";
        check.onclick();
        if (verd._className.indexOf("no") < 0)
          throw new Error("boş cevap kabul edildi");

        labsOk++;
      });
    } catch(e) { bad(l.id + " lab: " + e.message); labsBad++; }
  });
});
ok(labsOk + " alıştırma test edildi: doğru cevap kabul, yanlış cevap red, boş cevap red");

// ---------- 9. Quiz etkileşimi ----------
print("");
print("=== QUIZ ETKİLEŞİMİ ===");
try {
  location.hash = "#m1l1";
  window._onhashchange({});
  var quiz = view.querySelector(".quiz");
  var opts = quiz.querySelectorAll(".qopt");
  var why = quiz.querySelector(".qwhy");
  if (why._className.indexOf("on") >= 0) throw new Error("açıklama baştan görünür");
  opts[0].onclick();
  if (why._className.indexOf("on") < 0) throw new Error("cevap sonrası açıklama açılmadı");
  if (!opts[0].disabled) throw new Error("cevap sonrası şıklar kilitlenmedi");
  var marked = quiz.querySelectorAll(".qopt").filter(function(o){
    return o._className.indexOf("right") >= 0 || o._className.indexOf("wrong") >= 0;
  });
  if (!marked.length) throw new Error("doğru/yanlış işaretlenmedi");
  ok("Quiz: şık seçildi → işaretlendi, kilitlendi, açıklama açıldı");
} catch(e) { bad("Quiz: " + e.message); }

// ---------- 10. Ders içi gezinme ----------
print("");
print("=== DERS GEZİNMESİ ===");
try {
  location.hash = "#m3l2";
  window._onhashchange({});
  var next = view.querySelector(".nav-btn.next");
  if (!next) throw new Error("sonraki düğmesi yok");
  next.onclick();
  if (location.hash !== "#m3l3") throw new Error("sonraki yanlış yere gitti: " + location.hash);
  ok("Önceki/sonraki gezinme çalışıyor");
} catch(e) { bad("Gezinme: " + e.message); }

print("");
print("=== ÖZET ===");
print("  Hata: " + FAIL);
print(FAIL > 0 ? "  *** BAŞARISIZ ***" : "  *** TEMİZ — uygulama gerçekten çalışıyor ***");
"""

open(OUT, "w", encoding="utf-8").write(test)
r = subprocess.run([JSC, OUT], capture_output=True, text=True)
print(r.stdout)
if r.stderr.strip():
    print("--- STDERR ---")
    print(r.stderr[:3000])
sys.exit(1 if ("BAŞARISIZ" in r.stdout or r.returncode != 0) else 0)
