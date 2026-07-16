# Excel İK Akademi

İnsan kaynakları çalışanları için, tarayıcıda çalışan, formülleri **gerçekten hesaplayan** tek dosyalık interaktif Excel eğitimi.

**▶ Canlı: https://lastref.github.io/excel-ik-akademi/**

12 modül · 47 ders · 38 alıştırma · 142 quiz sorusu · 84 fonksiyonluk sözlük · sıfır bağımlılık

---

## Bu ne?

Video değil, PDF değil, ekran görüntülü anlatım da değil.

Sayfanın içinde **çalışan bir Excel formül motoru** var — sıfırdan yazılmış bir ayrıştırıcı ve
değerlendirici. Pratikte şu anlama gelir:

- Formülü **sen yazarsın**, motor **anında hesaplar**.
- Formülün başvurduğu aralıklar (`D2:D8` gibi) tabloda **renklenir** — motor değerlendirme
  sırasında referansları toplar, arayüz onları boyar. Hangi hücrelere dokunduğunu görürsün.
- Alıştırmalarda cevap **gerçekten kontrol edilir**: sonucun kendisi sınanır, metin
  karşılaştırması yapılmaz. Farklı ama doğru bir formül de kabul edilir.
- `#YOK`, `#BAŞV!`, `#DEĞER!`, `#SAYI/0!` gibi hatalar da gerçek Excel gibi üretilir —
  yanlış yazınca yanlış sonucu görürsün.

Cevap peşinen verilmez, ama takılırsan **İpucu**, pes edersen **Çözümü göster** düğmesi var;
çözüm hem gerekçesiyle açıklanır hem de hücreye yazılıp çalıştırılır.

Motor **91 fonksiyon** uygular, toplam **186 ad** altında — her fonksiyon hem Türkçe hem
İngilizce adıyla çağrılabilir.

## Kime göre?

İK'da çalışan, Excel'i **giriş–orta** seviyede öğrenmek isteyenler. Bütün örnekler İK
verisiyle: bordro, kıdem, yıllık izin, devamsızlık, işe alım hunisi, turnover, departman
kırılımları. Programlama bilgisi gerekmez.

Kullanılan personel listesi tamamen **kurgusaldır**.

## Müfredat

| # | Modül | Seviye |
|---|-------|--------|
| 1 | Excel'in Mantığı | Giriş |
| 2 | Temel Hesap Fonksiyonları | Giriş |
| 3 | Tablolar ve Görünüm | Giriş |
| 4 | Mantık: EĞER Ailesi | Giriş → Orta |
| 5 | Koşullu Sayma ve Toplama | Orta |
| 6 | Arama Fonksiyonları | Orta |
| 7 | Metin ve Veri Temizliği | Orta |
| 8 | Tarih ve Zaman: İK'nın Kalbi | Orta |
| 9 | Temiz Veri Disiplini | Orta |
| 10 | Pivot Tablolar | Orta |
| 11 | Grafikler ve İK Dashboard | Orta |
| 12 | Gerçek İK Projeleri | Orta · Bitirme |

Son modül beş gerçek dosya kurdurur: bordro özeti, yıllık izin çizelgesi, devamsızlık
raporu, işe alım hunisi ve turnover analizi.

## Özellikler

- **Türkçe ve İngilizce fonksiyon adları.** Motor ikisini de kabul eder — `=TOPLA(D2:D8)`
  ile `=SUM(D2:D8)` aynı şeydir. Başlıktaki **TR/EN** düğmesi ders metinlerindeki ve
  alıştırmalardaki bütün **formülleri** iki adlandırma arasında çevirir: fonksiyon adları,
  `DOĞRU`/`YANLIŞ` sabitleri ve argüman ayıracı (`;` ⇄ `,`) dahil. Ders anlatımı Türkçedir.
- **Türkçe Excel'in `;` ayıracı.** `=EĞER(D2>50000;"Üst";"Alt")` — noktalı virgül doğal
  ayıraçtır; virgül de kabul edilir.
- **İlerleme kaydı.** Tamamlanan dersler, dil ve tema tercihi `localStorage`'da tutulur.
  Hesap, sunucu, giriş yok. Sol alttaki **İlerlemeyi Sıfırla** ile temizlenir.
- **Koyu / açık tema.** Sistem tercihini izler, elle de değiştirilebilir.
- **Formül sözlüğü.** İK'da fiilen kullanılan 84 fonksiyon; Türkçe + İngilizce adı, imzası
  ve İK'ya özgü örneğiyle. Kategoriye göre filtrelenir — Metin (18), Matematik (15),
  Tarih (13), Arama (10), Temel (8), Koşullu (8), Mantık (7), Bilgi (5).
- **Sıfır bağımlılık.** Tek dosya, ~440 KB. CDN yok, dış istek yok, izleme yok, çerez yok.
  İnternetsiz çalışır.
- **Duyarlı yerleşim.** 1080px / 900px / 560px kırılımları; telefonda müfredat çekmeceye döner.

## Yerel çalıştırma

`index.html` dosyasına çift tıkla. Hepsi bu — sunucu, derleme adımı, `npm install` yok.
Dosyada `<meta charset="utf-8">` bulunduğu için Türkçe karakterler `file://` üzerinden de
doğru görünür.

Güncel bir tarayıcı gerekir (Chrome, Edge, Firefox, Safari). Uygulama ES6+, `matchMedia`
ve `Intl.NumberFormat("tr-TR")` kullanır.

## Testler

```bash
python3 tests/content_test.py
python3 tests/render_test.py
```

**macOS gerektirir** — testler sistemde hazır gelen JavaScriptCore yorumlayıcısını kullanır:
`/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc`

### `content_test.py` — içerik ve motor

`index.html` içindeki `<script>` bloklarını çıkarıp `jsc` ile koşturur. Motorun birim
testlerine ek olarak — ve asıl önemlisi — **ders metinlerindeki her sayısal iddiayı yeniden
hesaplar.**

Bir derste "toplam bordro 1.235.500 ₺" yazıyorsa, test bu sayıyı motorda tekrar hesaplar ve
tutmazsa başarısız olur. Turnover oranları, ortalama maaşlar, kıdem yılları, izin günleri ve
pivot kırılımları da aynı şekilde doğrulanır. Ders metni ile motorun sonucu birbirinden
ayrılamaz — bu testler yazılırken eğitimde **yedi gerçek içerik hatası** yakalandı.

Ayrıca müfredat yapısını denetler: yinelenen ders id'si, başlıksız modül, alıştırma
çözümlerinin gerçekten çalışması, sözlük ile motorun tutarlılığı.

Şu an: **0 hata, 6 uyarı.** Uyarılar sözlükteki adlandırılmış aralık ve çapraz sayfa
örneklerine ait (`=DÜŞEYARA(A2;Personel!A:E;4;YANLIŞ)` gibi) — motor adlandırılmış aralıkları
ve sayfalar arası başvuruyu uygulamaz; bu örnekler gösterim amaçlıdır.

### `render_test.py` — gerçek render

Uygulamayı asgari bir sahte DOM (`tests/domshim.js`) üstünde **gerçekten çalıştırır**:

- 47 dersin tamamını render eder (~24.000 DOM düğümü),
- 38 alıştırmanın her birinde doğru cevabın kabul, yanlış ve boş cevabın reddedildiğini sınar,
- quiz etkileşimi, arama, tema, TR/EN çevirisi, ilerleme kaydı ve ders gezinmesini doğrular.

Şu an: **0 hata.**

## Katkı

Bir hata bulursan ya da bir ders yanlışsa issue aç. İçerik değişikliği yapıyorsan
`tests/content_test.py`'yi çalıştır — metindeki sayıları da denetlediği için sessiz
tutarsızlıkları yakalar.

## Lisans

[MIT](LICENSE). Hem ders metinleri hem motor aynı dosyanın içinde ve ayrılamaz durumda,
bu yüzden tek lisans kullanıldı. Kullan, değiştir, kurumunda dağıt — atıf bırakman yeterli.

## Feragatname

Bu proje Microsoft ile bağlantılı, ona ait ya da onun tarafından onaylanmış değildir.
Excel, Microsoft Corporation'ın tescilli markasıdır.

Eğitimdeki yıllık izin kademeleri ve deneme süresi gibi bilgiler İş Kanunu'na dayalı
**örneklerdir**, hukuki danışmanlık değildir. Kendi uygulamanı mevzuatın güncel hâline ve
kurumunun politikasına göre doğrula.

---

Motor, müfredat, arayüz ve testler [Claude Code](https://claude.com/claude-code) ile yazıldı.
