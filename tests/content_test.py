#!/usr/bin/env python3
"""Excel İK Akademi — içerik & motor testleri.

index.html içindeki <script> bloklarını çıkarır ve JavaScriptCore (jsc) ile koşturur.
Sadece motoru değil, DERS METİNLERİNDEKİ HER SAYISAL İDDİAYI da yeniden hesaplar.

Çalıştırma:  python3 tests/content_test.py       (macOS gerektirir — jsc kullanır)
"""
import re, sys, subprocess, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, os.pardir, "index.html")
OUT = os.path.join(HERE, "_test.js")
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"

html = open(SRC, encoding="utf-8").read()
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
print(f"[i] {len(scripts)} script bloğu bulundu: " +
      ", ".join(f"#{i+1}={len(s)}b" for i, s in enumerate(scripts)))
if len(scripts) < 4:
    print("[!] Beklenen 4 blok yok — HTML bozulmuş olabilir.")
    sys.exit(1)

engine, fndb, course, app = scripts[0], scripts[1], scripts[2], scripts[3]

test = r"""
var window = this;
var FAIL = 0, WARN = 0;
function bad(m){ FAIL++; print("  ✗ " + m); }
function warn(m){ WARN++; print("  ! " + m); }
function ok(m){ print("  ✓ " + m); }

// ---------- 1. motor ----------
""" + engine + r"""
// ---------- 2. sözlük ----------
""" + fndb + r"""
// ---------- 3. müfredat ----------
""" + course + r"""

var XL = window.XL, FNDB = window.FNDB, COURSE = window.COURSE;

// ---------- 4. uygulama: sadece sözdizimi ----------
try {
  new Function(APP_SRC);
  ok("Uygulama bloğu sözdizimi geçerli");
} catch(e) {
  bad("Uygulama bloğu SÖZDİZİMİ HATASI: " + e.message);
}

print("");
print("=== YAPI ===");
var nLesson = 0, nLab = 0, nQuiz = 0, nSheet = 0;
var ids = {};
COURSE.forEach(function(m, mi){
  if(!m.title) bad("Modül " + mi + " başlıksız");
  if(!m.lessons || !m.lessons.length) bad("Modül " + m.title + " derssiz");
  m.lessons.forEach(function(l){
    nLesson++;
    if(ids[l.id]) bad("Yinelenen ders id: " + l.id);
    ids[l.id] = 1;
    if(!l.body || !l.body.length) bad(l.id + ": gövde boş");
    (l.body||[]).forEach(function(b){
      if(b.t === "lab") nLab++;
      if(b.t === "quiz") nQuiz++;
      if(b.t === "sheet") nSheet++;
    });
  });
});
print("  " + COURSE.length + " modül, " + nLesson + " ders, " + nSheet +
      " tablo, " + nLab + " alıştırma, " + nQuiz + " quiz bloğu");

// ---------- yardımcılar ----------
function show(v){
  if(XL.isErr(v)) return v.__e;
  if(typeof v === "number") return (Math.round(v*100)/100).toString();
  if(typeof v === "boolean") return v ? "DOĞRU" : "YANLIŞ";
  if(v === null || v === undefined) return "(boş)";
  return '"' + v + '"';
}
function evalOn(rows, f){
  try { return XL.evaluateStrict(String(f).replace(/^=/, ""), new XL.Sheet(rows)); }
  catch(e){ return {__e: "PARSE:" + (e && e.parse ? e.parse : e)}; }
}

print("");
print("=== TABLOLARDAKİ FORMÜL HÜCRELERİ ===");
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    (l.body||[]).forEach(function(b){
      if(b.t !== "sheet" && b.t !== "lab") return;
      var sh = new XL.Sheet(b.rows);
      for(var r = 0; r < b.rows.length; r++){
        for(var c = 0; c < (b.rows[r]||[]).length; c++){
          var raw = b.rows[r][c];
          if(typeof raw !== "string" || raw.charAt(0) !== "=") continue;
          var v = sh.get(r, c);
          if(XL.isErr(v) && !(b.expectErr && b.expectErr.indexOf(XL.a1(r,c)) >= 0)){
            warn(l.id + " " + XL.a1(r,c) + "  " + raw + "  →  " + v.__e);
          }
        }
      }
    });
  });
});

print("");
print("=== HIZLI-DENE FORMÜLLERİ (try) ===");
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    (l.body||[]).forEach(function(b){
      if(!b.try) return;
      b.try.forEach(function(f){
        var v = evalOn(b.rows, f);
        if(XL.isErr(v) && String(v.__e).indexOf("PARSE") === 0)
          bad(l.id + " try: " + f + "  →  " + v.__e);
      });
    });
  });
});

print("");
print("=== ALIŞTIRMA ÇÖZÜMLERİ (beklenen cevaplar) ===");
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    (l.body||[]).forEach(function(b){
      if(b.t !== "lab") return;
      var v = evalOn(b.rows, b.lab.solution);
      var tag = XL.isErr(v) ? "✗" : "·";
      if(XL.isErr(v)) bad(l.id + " çözüm HATA: " + b.lab.solution + " → " + v.__e);
      else print("  " + tag + " " + l.id + "  " + b.lab.target + " = " +
                 show(v) + "   [" + b.lab.solution + "]");
      // hedef hücre gerçekten tabloda var mı?
      var p = XL.parseRef(b.lab.target);
      if(!p) bad(l.id + ": geçersiz hedef " + b.lab.target);
      else if(p.r >= b.rows.length || p.c >= (b.rows[p.r]||[]).length)
        bad(l.id + ": hedef " + b.lab.target + " tablo dışında (" +
            b.rows.length + " satır)");
      else if(b.rows[p.r][p.c] !== "" && b.rows[p.r][p.c] !== null)
        warn(l.id + ": hedef " + b.lab.target + " boş değil → '" + b.rows[p.r][p.c] + "'");
      // requires gerçekten çözümde geçiyor mu?
      (b.lab.requires||[]).forEach(function(fn){
        if(XL.normFn(b.lab.solution).indexOf(XL.normFn(fn)) < 0)
          bad(l.id + ": requires '" + fn + "' çözümde yok → " + b.lab.solution);
      });
    });
  });
});

print("");
print("=== QUIZ TUTARLILIĞI ===");
COURSE.forEach(function(m){
  m.lessons.forEach(function(l){
    (l.body||[]).forEach(function(b){
      if(b.t !== "quiz") return;
      b.items.forEach(function(it, i){
        if(typeof it.c !== "number" || it.c < 0 || it.c >= it.a.length)
          bad(l.id + " quiz#" + (i+1) + ": geçersiz doğru cevap indeksi " + it.c);
        if(!it.w) bad(l.id + " quiz#" + (i+1) + ": açıklama (w) yok");
        if(it.a.length < 2) bad(l.id + " quiz#" + (i+1) + ": tek şık");
      });
    });
  });
});

print("");
print("=== SÖZLÜK ↔ MOTOR ===");
FNDB.forEach(function(f){
  if(!XL.F[XL.normFn(f.tr)]) bad("Motorda yok (TR): " + f.tr);
  if(!XL.F[XL.normFn(f.en)]) bad("Motorda yok (EN): " + f.en);
  var a = XL.F[XL.normFn(f.tr)], b = XL.F[XL.normFn(f.en)];
  if(a && b && a.fn !== b.fn) bad("TR/EN farklı fonksiyona bağlı: " + f.tr + " / " + f.en);
  try { XL.parse(String(f.ex).replace(/^=/, "")); }
  catch(e){ warn("Sözlük örneği ayrıştırılamadı: " + f.ex + " (" + (e.parse||e) + ")"); }
});
var seenTr = {}, seenEn = {};
FNDB.forEach(function(f){
  if(seenTr[f.tr]) bad("Sözlükte yinelenen TR: " + f.tr);
  if(seenEn[f.en]) bad("Sözlükte yinelenen EN: " + f.en);
  seenTr[f.tr] = seenEn[f.en] = 1;
});
print("  " + FNDB.length + " fonksiyon kontrol edildi");

// ---------- metinde iddia edilen sayılar ----------
print("");
print("=== METİNDEKİ İDDİALAR ===");
""" + r"""
var P = PERSONEL;
function chk(label, formula, expect){
  var v = evalOn(P, formula);
  var got = show(v);
  if(String(got) !== String(expect)) bad(label + ": " + formula + " → " + got +
      "  (metinde " + expect + " yazıyor)");
  else ok(label + ": " + got);
}
chk("toplam bordro", "=TOPLA(F2:F21)", 1235500);
chk("ortalama maaş", "=ORTALAMA(F2:F21)", 61775);
chk("en yüksek", "=MAK(F2:F21)", 115000);
chk("en düşük", "=MİN(F2:F21)", 34500);
chk("ortalamanın altındakiler", "=EĞERSAY(F2:F21;\"<\"&ORTALAMA(F2:F21))", 13);
chk("Satış headcount", "=EĞERSAY(C2:C21;\"Satış\")", 5);
chk("Yazılım headcount", "=EĞERSAY(C2:C21;\"Yazılım\")", 4);
chk("İK headcount", "=EĞERSAY(C2:C21;\"İK\")", 3);
chk("Finans headcount", "=EĞERSAY(C2:C21;\"Finans\")", 3);
chk("Pazarlama headcount", "=EĞERSAY(C2:C21;\"Pazarlama\")", 2);
chk("Üretim headcount", "=EĞERSAY(C2:C21;\"Üretim\")", 3);
chk("Satış bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"Satış\")", 255000);
chk("Yazılım bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"Yazılım\")", 358000);
chk("İK bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"İK\")", 191000);
chk("Finans bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"Finans\")", 218000);
chk("Pazarlama bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"Pazarlama\")", 91000);
chk("Üretim bordro", "=ÇOKETOPLA(F2:F21;C2:C21;\"Üretim\")", 122500);
chk("kadın sayısı", "=EĞERSAY(G2:G21;\"Kadın\")", 11);
chk("Satış'ta kadın", "=ÇOKEĞERSAY(C2:C21;\"Satış\";G2:G21;\"Kadın\")", 2);
chk("Yazılım'da kadın", "=ÇOKEĞERSAY(C2:C21;\"Yazılım\";G2:G21;\"Kadın\")", 1);
chk("Finans'ta kadın", "=ÇOKEĞERSAY(C2:C21;\"Finans\";G2:G21;\"Kadın\")", 2);
chk("Üretim'de kadın", "=ÇOKEĞERSAY(C2:C21;\"Üretim\";G2:G21;\"Kadın\")", 1);
chk("maaş > 60000", "=EĞERSAY(F2:F21;\">60000\")", 8);
chk("unvanında Müdür", "=EĞERSAY(D2:D21;\"*Müdür*\")", 4);
chk("ortalamanın üstü", "=EĞERSAY(F2:F21;\">\"&ORTALAMA(F2:F21))", 7);
chk("40-60 bin bandı", "=ÇOKEĞERSAY(F2:F21;\">=40000\";F2:F21;\"<=60000\")", 8);
chk("IK-0?? sicil", "=EĞERSAY(A2:A21;\"IK-0??\")", 20);
chk("Satış dışı", "=EĞERSAY(C2:C21;\"<>Satış\")", 15);
chk("SatTem en yüksek", "=ÇOKEĞERMAK(F2:F21;D2:D21;\"Satış Temsilcisi\")", 48500);
chk("SatTem en düşük", "=ÇOKEĞERMİN(F2:F21;D2:D21;\"Satış Temsilcisi\")", 41000);
chk("SatTem bant genişliği", "=ÇOKEĞERMAK(F2:F21;D2:D21;\"Satış Temsilcisi\")-ÇOKEĞERMİN(F2:F21;D2:D21;\"Satış Temsilcisi\")", 7500);
chk("Yazılım kadın-erkek farkı", "=YUVARLA(ÇOKEĞERORTALAMA(F2:F21;C2:C21;\"Yazılım\";G2:G21;\"Erkek\")-ÇOKEĞERORTALAMA(F2:F21;C2:C21;\"Yazılım\";G2:G21;\"Kadın\");0)", 35333);
chk("2022 sonrası bordro", "=ÇOKETOPLA(F2:F21;E2:E21;\">\"&TARİH(2022;1;1))", 507000);

print("");
print("=== MOTOR BİRİM TESTLERİ ===");
var T = [
  ["=1+2*3", 7], ["=(1+2)*3", 9], ["=2^3", 8], ["=10/4", 2.5],
  ["=-3+5", 2], ["=50%", 0.5], ["=\"a\"&\"b\"", "\"ab\""],
  ["=EĞER(1>0;\"E\";\"H\")", "\"E\""],
  ["=EĞER(1<0;\"E\";\"H\")", "\"H\""],
  ["=VE(DOĞRU;YANLIŞ)", "YANLIŞ"], ["=YADA(DOĞRU;YANLIŞ)", "DOĞRU"],
  ["=AND(TRUE;FALSE)", "YANLIŞ"],
  ["=EĞERHATA(1/0;\"yok\")", "\"yok\""],
  ["=TOPLA(1;2;3)", 6], ["=SUM(1;2;3)", 6], ["=SUM(1,2,3)", 6],
  ["=ORTALAMA(2;4;6)", 4], ["=MAK(1;9;5)", 9], ["=MİN(1;9;5)", 1],
  ["=MIN(1;9;5)", 1], ["=MAX(1;9;5)", 9],
  ["=YUVARLA(2.567;2)", 2.57], ["=YUVARLA(2.5;0)", 3], ["=YUVARLA(-2.5;0)", -3],
  ["=AŞAĞIYUVARLA(2.9;0)", 2], ["=YUKARIYUVARLA(2.1;0)", 3],
  ["=TAMSAYI(2.9)", 2], ["=MUTLAK(-5)", 5], ["=MOD(7;3)", 1],
  ["=UZUNLUK(\"Ayşe\")", 4],
  ["=SOLDAN(\"IK-001\";2)", "\"IK\""], ["=SAĞDAN(\"IK-001\";3)", "\"001\""],
  ["=PARÇAAL(\"IK-001\";4;3)", "\"001\""], ["=MID(\"IK-001\";4;3)", "\"001\""],
  ["=KIRP(\"  Ayşe   Yılmaz \")", "\"Ayşe Yılmaz\""],
  ["=BÜYÜKHARF(\"istanbul\")", "\"İSTANBUL\""],
  ["=KÜÇÜKHARF(\"IZMIR\")", "\"ızmır\""],
  ["=YAZIM.DÜZENİ(\"AYŞE YILMAZ\")", "\"Ayşe Yılmaz\""],
  ["=BUL(\" \";\"Ayşe Yılmaz\")", 5],
  ["=MBUL(\"müdür\";\"Satış Müdürü\")", 7],
  ["=YERİNEKOY(\"TR33 0006\";\" \";\"\")", "\"TR330006\""],
  ["=BİRLEŞTİR(\"a\";\"-\";\"b\")", "\"a-b\""],
  ["=METİNBİRLEŞTİR(\", \";DOĞRU;\"a\";\"\";\"b\")", "\"a, b\""],
  ["=YİNELE(\"|\";3)", "\"|||\""],
  ["=ÖZDEŞ(\"a\";\"A\")", "YANLIŞ"],
  ["=YIL(TARİH(2026;7;16))", 2026],
  ["=AY(TARİH(2026;7;16))", 7],
  ["=GÜN(TARİH(2026;7;16))", 16],
  ["=ETARİHLİ(TARİH(2020;3;15);TARİH(2026;3;14);\"Y\")", 5],
  ["=ETARİHLİ(TARİH(2020;3;15);TARİH(2026;3;15);\"Y\")", 6],
  ["=ETARİHLİ(TARİH(2020;1;31);TARİH(2020;3;1);\"M\")", 1],
  ["=ETARİHLİ(TARİH(2024;1;1);TARİH(2026;7;16);\"YM\")", 6],
  ["=SERİTARİH(TARİH(2026;1;31);1)", "=TARİH(2026;2;28)"],
  ["=SERİAY(TARİH(2026;2;10);0)", "=TARİH(2026;2;28)"],
  ["=SERİAY(TARİH(2024;2;10);0)", "=TARİH(2024;2;29)"],
  ["=TAMİŞGÜNÜ(TARİH(2026;7;13);TARİH(2026;7;17))", 5],
  ["=TAMİŞGÜNÜ(TARİH(2026;7;13);TARİH(2026;7;19))", 5],
  ["=İŞGÜNÜ(TARİH(2026;7;17);1)", "=TARİH(2026;7;20)"],
  ["=HAFTANINGÜNÜ(TARİH(2026;7;13);2)", 1],
  ["=METNEÇEVİR(TARİH(2026;3;5);\"gg.aa.yyyy\")", "\"05.03.2026\""],
  ["=METNEÇEVİR(TARİH(2026;3;5);\"aaaa yyyy\")", "\"Mart 2026\""],
  ["=BÜYÜK({{R}};1)", 115000],
  ["=BÜYÜK({{R}};2)", 98000],
  ["=KÜÇÜK({{R}};1)", 34500],
  ["=ORTANCA({{R}})", 55500],
  ["=TOPLA(A1)", 0],
  ["=BAĞ_DEĞ_DOLU_SAY(B2:B21)", 20],
  ["=ETARİHLİ(E2;TARİH(2026;7;16);\"Y\")", 5]
];
T.forEach(function(t){
  var f = String(t[0]).replace("{{R}}", "F2:F21");
  var v = evalOn(P, f);
  var want = t[1];
  if(typeof want === "string" && want.charAt(0) === "=") want = show(evalOn(P, want));
  var got = show(v);
  if(String(got) !== String(want)) bad(f + " → " + got + " (beklenen " + want + ")");
});
ok(T.length + " birim testi koştu");

print("");
print("=== M7/M8 METİN İDDİALARI ===");
var TX = [
  // m8l2: kıdem — rapor tarihi 16.07.2026
  ["=ETARİHLİ(TARİH(2021;3;15);TARİH(2026;7;16);\"Y\")", 5, "Ayşe kıdem"],
  ["=ETARİHLİ(TARİH(2021;3;15);TARİH(2026;7;16);\"YM\")", 4, "Ayşe artan ay"],
  ["=ETARİHLİ(TARİH(2021;3;15);TARİH(2026;7;16);\"M\")", 64, "Ayşe toplam ay (5y4a=64)"],
  ["=ETARİHLİ(TARİH(2016;9;12);TARİH(2026;7;16);\"Y\")", 9, "Ahmet kıdem"],
  ["=YUVARLA((TARİH(2026;7;16)-TARİH(2021;3;15))/365;2)", 5.34, "365'e bölme sapması"],
  ["=YUVARLA((TARİH(2026;7;16)-TARİH(2016;9;12))/365;2)", 9.85, "Ahmet 365'e bölme"],
  // m8l3: SERİTARİH vs +60
  ["=SERİTARİH(TARİH(2025;1;31);2)", "=TARİH(2025;3;31)", "31 Oca +2 ay"],
  ["=TARİH(2025;1;31)+60", "=TARİH(2025;4;1)", "31 Oca +60 gün"],
  ["=SERİTARİH(TARİH(2025;1;31);12)", "=TARİH(2026;1;31)", "Buse yenileme"],
  ["=SERİTARİH(TARİH(2025;1;31);1)", "=TARİH(2025;2;28)", "31 Oca +1 ay"],
  // m8l1: deneme süresi
  ["=TARİH(2025;1;20)+60", "=TARİH(2025;3;21)", "Buse deneme bitişi"],
  // m8l4: izin günleri (2026 tatilleri: 1 Oca, 23 Nis, 1 May, 30 Ağu, 29 Eki)
  ["=TAMİŞGÜNÜ(TARİH(2026;7;13);TARİH(2026;7;24))", 10, "Ayşe izin iş günü"],
  ["=TARİH(2026;7;24)-TARİH(2026;7;13)+1", 12, "Ayşe takvim günü"],
  ["=TAMİŞGÜNÜ(TARİH(2026;4;20);TARİH(2026;4;24))", 5, "Mert hafta sonu hariç"],
  ["=TAMİŞGÜNÜ(TARİH(2026;4;20);TARİH(2026;4;24);TARİH(2026;4;23))", 4, "Mert tatil hariç"],
  ["=TARİH(2026;1;9)-TARİH(2026;1;1)+1", 9, "Zeynep takvim günü"],
  ["=TAMİŞGÜNÜ(TARİH(2026;1;1);TARİH(2026;1;9);TARİH(2026;1;1))", 6, "Zeynep tatil hariç"],
  ["=HAFTANINGÜNÜ(TARİH(2026;4;23);2)", 4, "23 Nisan 2026 Perşembe"],
  // m7l3: BUL
  ["=BUL(\" \";\"Ayşe Yılmaz\")", 5, "boşluk konumu"],
  ["=BUL(\"Y\";\"Ayşe Yılmaz\")", 6, "büyük Y (duyarlı)"],
  ["=MBUL(\"y\";\"Ayşe Yılmaz\")", 2, "MBUL küçük y (duyarsız)"],
  ["=BUL(\"y\";\"Ayşe Yılmaz\")", 2, "BUL küçük y"],
  ["=SOLDAN(\"ayse.yilmaz@sirket.com\";BUL(\"@\";\"ayse.yilmaz@sirket.com\")-1)", "\"ayse.yilmaz\"", "e-posta kullanıcı"],
  ["=SAĞDAN(\"TR330006100519786457841326\";4)", "\"1326\"", "IBAN son 4"],
  ["=YAZIM.DÜZENİ(KIRP(\"  AYŞE   YILMAZ  \"))", "\"Ayşe Yılmaz\"", "temizle+düzelt"],
  ["=PARÇAAL(\"IST-SAT-0042\";5;3)", "\"SAT\"", "sicil departman"],
  ["=SAĞDAN(\"BUR-URT-003\";4)", "\"-003\"", "kısa kod bozulması"],
  // m8l5
  ["=METNEÇEVİR(TARİH(2021;3;15);\"yyyy-aa\")", "\"2021-03\"", "sıralanabilir etiket"],
  ["=\"Ç\"&YUKARIYUVARLA(AY(TARİH(2021;3;15))/3;0)", "\"Ç1\"", "çeyrek Mart"],
  ["=\"Ç\"&YUKARIYUVARLA(AY(TARİH(2021;4;1))/3;0)", "\"Ç2\"", "çeyrek Nisan"],
  ["=METNEÇEVİR(TARİH(2021;3;15);\"gggg\")", "\"Pazartesi\"", "15.03.2021 günü"],
  // m11l3: yüzde biçim kodunda % konumu korunmalı (TR yazım: %9)
  ["=METNEÇEVİR(MUTLAK(20-22)/22;\"%0\")&\" ▼\"", "\"%9 ▼\"", "KPI değişim metni"],
  ["=METNEÇEVİR(0.0909;\"%0\")", "\"%9\"", "TR yüzde (% başta)"],
  ["=METNEÇEVİR(0.0909;\"0%\")", "\"9%\"", "EN yüzde (% sonda)"],
  ["=METNEÇEVİR(0.0909;\"%0,00\")", "\"%9,09\"", "TR yüzde 2 ondalık"],
  ["=METNEÇEVİR(1235500;\"#.##0 ₺\")", "\"1.235.500 ₺\"", "para biçimi"]
];
TX.forEach(function(t){
  var want = t[1];
  if(typeof want === "string" && want.charAt(0) === "=") want = show(evalOn([[1]], want));
  var got = show(evalOn([[1]], t[0]));
  if(String(got) !== String(want)) bad(t[2] + ": " + t[0] + " → " + got + " (beklenen " + want + ")");
  else ok(t[2] + ": " + got);
});

print("");
print("=== M12 PROJE İDDİALARI ===");
// m12l1 bordro mutabakatı
var BR = [["s","b"],["IK-004",92000],["IK-001",48500],["IK-003",57000],
          ["IK-999",50000],["IK-002",41000],["IK-005",63000]];
var M12 = [
  ["=TOPLA(B2:B7)", 351500, "m12l1 ham toplam", BR],
  ["=TOPLA(B2:B7)-50000", 301500, "m12l1 özet toplamı", BR],
  // m12l2 izin kartı: kıdem→hak, kullanılan
  ["=ETARİHLİ(TARİH(2024;2;19);TARİH(2026;7;16);\"Y\")", 2, "m12l2 Zeynep kıdem", [[1]]],
  ["=ÇOKEĞER(2>=15;26;2>=5;20;2>=1;14;DOĞRU;0)-16", -2, "m12l2 Zeynep kalan (-2)", [[1]]],
  ["=ETARİHLİ(TARİH(2018;3;5);TARİH(2026;7;16);\"Y\")", 8, "m12l2 Serkan kıdem", [[1]]],
  ["=ÇOKEĞER(8>=15;26;8>=5;20;8>=1;14;DOĞRU;0)-4", 16, "m12l2 Serkan kalan", [[1]]],
  ["=ETARİHLİ(TARİH(2026;3;1);TARİH(2026;7;16);\"Y\")", 0, "m12l2 Ekin kıdem (yeni)", [[1]]],
  ["=ÇOKEĞER(0>=15;26;0>=5;20;0>=1;14;DOĞRU;0)", 0, "m12l2 Ekin hak (DOĞRU;0 dalı)", [[1]]],
  ["=ÇOKEĞER(9>=15;26;9>=5;20;9>=1;14;DOĞRU;0)", 20, "m12l2 Ahmet hak (9y→20)", [[1]]],
  // m12l3 Bradford
  ["=1^2*8", 8, "m12l3 Ayşe Bradford", [[1]]],
  ["=8^2*8", 512, "m12l3 Mert Bradford", [[1]]],
  ["=6^2*12", 432, "m12l3 Tolga Bradford", [[1]]],
  // m12l4 huni
  ["=YUVARLA(3/180*100;1)", 1.7, "m12l4 genel dönüşüm %1,7", [[1]]],
  ["=YUVARLA(54/180*100;0)", 30, "m12l4 CV eleme %30", [[1]]],
  ["=YUVARLA(12/28*100;0)", 43, "m12l4 teknik %43", [[1]]],
  ["=YUVARLA(3/4*100;0)", 75, "m12l4 teklif kabul %75", [[1]]],
  // m12l5 çıkış analizi
  ["=ETARİHLİ(TARİH(2025;9;1);TARİH(2026;2;15);\"M\")", 5, "m12l5 Kemal kıdem ay", [[1]]],
  ["=ETARİHLİ(TARİH(2025;11;10);TARİH(2026;4;30);\"M\")", 5, "m12l5 Sibel kıdem ay", [[1]]],
  ["=ETARİHLİ(TARİH(2019;4;1);TARİH(2026;6;30);\"M\")", 86, "m12l5 Hakan kıdem ay", [[1]]],
  // m11l2 turnover paydaları
  ["=YUVARLA(3/21*100;1)", 14.3, "m11l2 turnover ortalama kadro", [[1]]],
  ["=YUVARLA(3/22*100;1)", 13.6, "m11l2 turnover dönem başı", [[1]]],
  ["=YUVARLA(3/20*100;1)", 15, "m11l2 turnover dönem sonu", [[1]]],
  ["=YUVARLA(2/21*100;1)", 9.5, "m11l2 gönüllü turnover", [[1]]],
  // m10l1 ortalamaların ortalaması tuzağı
  ["=YUVARLA(1235500/20;0)", 61775, "m10l1 doğru genel ortalama", [[1]]],
  ["=YUVARLA(ORTALAMA(255000/5;358000/4;191000/3;218000/3;91000/2;122500/3);0)", 60528,
   "m10l1 ortalamaların ortalaması (yanlış)", [[1]]],
  // m11l1 pay sapması
  ["=YUVARLA((358000/1235500-4/20)*100;0)", 9, "m11l1 Yazılım sapma +%9", [[1]]],
  ["=YUVARLA((122500/1235500-3/20)*100;0)", -5, "m11l1 Üretim sapma -%5", [[1]]]
];
M12.forEach(function(t){
  var got = show(evalOn(t[3], t[0]));
  if(String(got) !== String(t[1])) bad(t[2] + ": " + t[0] + " → " + got + " (beklenen " + t[1] + ")");
  else ok(t[2] + ": " + got);
});

print("");
print("=== DİZİ SEMANTİĞİ ===");
var AR = [
  // vektörel fonksiyon TOPLA.ÇARPIM içinde
  ["=TOPLA.ÇARPIM(SAYIYAÇEVİR(A2:A4))", 60, [["x"],["10"],["20"],["30"]]],
  // karşılaştirma dizisi + çift negatif (klasik Excel deyimi)
  ["=TOPLA.ÇARPIM(--(A2:A4=\"Satış\"))", 2, [["d"],["Satış"],["İK"],["Satış"]]],
  // koşullu toplam SUMPRODUCT ile
  ["=TOPLA.ÇARPIM((A2:A4=\"Satış\")*B2:B4)", 90, [["d","m"],["Satış",50],["İK",10],["Satış",40]]],
  // aralık * skaler
  ["=TOPLA.ÇARPIM(A2:A4*2)", 12, [["x"],[1],[2],[3]]],
  // vektörel UZUNLUK
  ["=TOPLA.ÇARPIM(UZUNLUK(A2:A4))", 9, [["x"],["abc"],["de"],["fghı"]]],
  // tek hücre hâlâ skaler davranmalı
  ["=SAYIYAÇEVİR(A2)*2", 20, [["x"],["10"]]],
  // TOPLA metin içeren hücre referansını yok sayar (Excel davranışı)
  ["=TOPLA(A2:A3)", 5, [["x"],["metin"],[5]]]
];
AR.forEach(function(t){
  var got = show(evalOn(t[2], t[0]));
  if(String(got) !== String(t[1])) bad(t[0] + " → " + got + " (beklenen " + t[1] + ")");
});
ok(AR.length + " dizi testi koştu");

print("");
print("=== KESME İŞARETİ (düz metin) ===");
var AP = [["x","'=TOPLA(1;2)",5],["y","=TOPLA(1;2)","=B1&\"\""]];
var apSh = new XL.Sheet(AP);
if(apSh.get(0,1) !== "=TOPLA(1;2)") bad("Kesme işaretli hücre metin dönmedi: " + apSh.get(0,1));
else ok("'=TOPLA(1;2) → düz metin");
if(apSh.get(1,1) !== 3) bad("Normal formül bozuldu: " + show(apSh.get(1,1)));
else ok("=TOPLA(1;2) → 3");
if(apSh.isFormula(0,1)) bad("Kesme işaretli hücre formül sayıldı");

print("");
print("=== HATA DAVRANIŞI ===");
var ET = [
  ["=1/0", "#SAYI/0!"],
  ["=\"Ayşe\"*2", "#DEĞER!"],
  ["=TOPLAA(1;2)", "#AD?"],
  ["=DÜŞEYARA(\"IK-999\";A2:F21;2;YANLIŞ)", "#YOK"],
  ["=EĞERHATA(DÜŞEYARA(\"IK-999\";A2:F21;2;YANLIŞ);\"yok\")", "\"yok\""],
  ["=EHATALIYSA(1/0)", "DOĞRU"]
];
ET.forEach(function(t){
  var got = show(evalOn(P, t[0]));
  if(String(got) !== String(t[1])) bad(t[0] + " → " + got + " (beklenen " + t[1] + ")");
});
ok(ET.length + " hata testi koştu");

print("");
print("=== ÖZET ===");
print("  Hata: " + FAIL + "   Uyarı: " + WARN);
if(FAIL > 0) print("  *** BAŞARISIZ ***"); else print("  *** TEMİZ ***");
"""

# APP_SRC değişkenini güvenli biçimde göm
app_literal = 'var APP_SRC = "' + app.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "") + '";\n'

test = app_literal + test

open(OUT, "w", encoding="utf-8").write(test)
print(f"[i] {OUT} yazıldı ({len(test)} bayt)\n")

r = subprocess.run([JSC, OUT], capture_output=True, text=True)
print(r.stdout)
if r.stderr.strip():
    print("--- STDERR ---")
    print(r.stderr[:4000])
sys.exit(1 if ("BAŞARISIZ" in r.stdout or r.returncode != 0) else 0)
