# 13 günlük RF ve XGBoost karşılaştırması

[Deney planı](../configs/thirteen-day-v1.json) · [Matrisler ve sonuçlar](../reports/thirteen-day-v1.json) · [Kaynak arşiv](https://iotanalytics.unsw.edu.au/iottraces.html)

**16 Aralık 2026 — Geliştirme doğrulaması.** 13 günlük eğitim, aynı doğrulama
pencerelerinde SmartCam hatalarını azalttı. Belkin sınıfları arasındaki karışma
sürüyor. Seçim bölümünde sekiz sınıflı Macro-F1 hedefi %85 idi. RF %79,86,
XGBoost %79,62 aldı. **Hiçbir aday seçilmedi.** Panelin modeli değişmedi.
12 Ekim indirilmedi ve puanlanmadı.

## İkinci doğrulama yarısı

11 Ekim kaydının ilk 5.487 uygun penceresi seçim için kullanıldı. Aşağıdaki
sonuçlar 11 Ekim 2016 01.00 UTC itibarıyla kalan 5.498 pencereye aittir.
Bu bölüm 5.024 bilinen ve 474 HP Printer penceresi içerir. Her satırın
eşiği ilk yarıdan gelir. Bilinen Macro-F1 değerleri ret öncesidir.

| Model | Gün | Eşik | Sabit 8 sınıf | Gözlenen 7 sınıf | Bilinmeyen precision | Recall | F1 | Yanlış ret |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RF | 1 | 0,30 | %72,93 | %83,34 | %77,49 | %37,76 | %50,78 | %1,04 |
| RF | 13 | 0,50 | %80,02 | %91,45 | %95,43 | %96,84 | %96,13 | %0,44 |
| XGBoost | 1 | 0,00 | %72,87 | %83,28 | %0,00 | %0,00 | %0,00 | %0,00 |
| XGBoost | 13 | 0,50 | %80,28 | %91,75 | %94,20 | %13,71 | %23,94 | %0,08 |

**Bilinmeyenler.** 13 günlük RF, HP Printer'ın 474 penceresinin 459'unu
reddetti. 22 bilinen pencereyi de reddetti. Precision 459/481, recall
459/474, yanlış ret 22/5.024 oldu. XGBoost 13 günde 65 doğru ve 4 yanlış
ret üretti. Bir günlük XGBoost kontrolünde bütçeyi sağlayan eşiklerle ilk
yarıda bilinmeyen yakalanamadı. Eşitlik kuralı 0,00'ı seçti. Bu durumda tüm
pencereler kabul edildi ve tanımsız precision sıfır kaydedildi.

**Sabit 0,50 karşılaştırması.** Bir günlük RF ile bilinmeyen F1 %60,00,
yanlış ret %12,58 idi. Bir günlük XGBoost için aynı değerler %40,65 ve
%7,19 oldu. İki 13 günlük modelin de seçilen eşiği zaten 0,50 idi. Bu
karşılaştırmada RF'nin bilinmeyen F1'i yükseldi, XGBoost'unki düştü.
Eğitim günleri arttıkça örnek sayısı, yakın tarihli trafik ve cihazların
temsil oranları birlikte değişti. Artışın tek nedeni bu ölçümle ayrıştırılamaz.

### Hatalar ve kapsama

- **SmartCam.** Bir günlük RF 720 pencerenin 345'ini doğru tanıdı ve 375'ini
  Echo ile karıştırdı. 13 günlük iki model de 720 pencerenin tamamını doğru
  kabul etti. Bu sonuç tek doğrulama bölümüne aittir.
- **Belkin.** 13 günlük RF'nin ret öncesi 426 hatasının 424'ü bu iki sınıf
  arasındaydı. 200 anahtar penceresi hareket sensörü, 224 sensör penceresi
  anahtar olarak tahmin edildi. Bir günlük RF'de bu çift 414 hata üretti.
  13 günlük XGBoost'ta 411 hatanın 409'u aynı çiftten geldi.
- **Echo.** 13 günlük eğitimdeki 18.632 Echo penceresinin 30'u 217 paketi
  aştı. 11 Ekim'de en yüksek sayı 214 oldu. Yoğun trafikte başarı ölçülemedi.
- **Kapsam.** İki 13 günlük modelde gözlenen sınıfların her biri %5 yanlış
  ret sınırında kaldı veya altında yer aldı. Withings ve ikinci bilinmeyen
  sınıf TP-Link için bu kayıttan başarı çıkarılamaz.

### Model süreleri

| Model | Eğitim penceresi | Fit | Tek pencere medyanı | p95 |
| --- | ---: | ---: | ---: | ---: |
| RF, 1 gün | 11.455 | 1,56 sn | 6,713 ms | 7,664 ms |
| RF, 13 gün | 145.137 | 27,64 sn | 6,777 ms | 7,638 ms |
| XGBoost, 1 gün | 11.455 | 1,55 sn | 0,260 ms | 0,414 ms |
| XGBoost, 13 gün | 145.137 | 12,56 sn | 0,265 ms | 0,321 ms |

Fit süresi yalnızca modelin eğitim çağrısını kapsar. Gecikme hazır özellik
matrisinde tek satırlık `predict_proba` için 10 ısınma ardından 200 örnekle
ölçüldü. İndirme, PCAP okuma, özellik çıkarma, kalibrasyon, eşik ve model
yükleme bu sürenin dışındadır.

## Ölçümden önce belirlenen yöntem

23 Eylül 2016 kaydının tamamıyla eğitilen bir günlük kontrol ile bu güne
28 Eylül–9 Ekim eklenerek eğitilen 13 günlük modeller aynı v5 sütunlarını,
aynı filtreleri ve aile başına aynı hiperparametreleri kullanır. 10 Ekim
yalnız sıcaklık kalibrasyonuna ayrıldı. 11 Ekim'in ilk yarısı eşik ve model
seçimi, ikinci yarısı seçimi değiştirmeyen doğrulama içindir. Tarihler dosya
adlarını gösterir. Ayrım dosyanın UTC dakika aralığının ortasındadır.
24–27 Eylül kullanılmaz. 12 Ekim bağımsız test için kapalı tutulur.

Her kayıt kendi ilk ve son dakikasını dışarıda bırakır. İki dosya bir sınır
dakikasını paylaştığında bu dakika iki tarafta da dışarıda kalır. Daha uzun
çakışma işlemi durdurur. İçte beşten az paketi olan pencereler çıkarılır.
MAC, cihaz etiketi, kayıt adı ve UTC zamanı model girdisine katılmaz.

### Sınıf kapsamı ve yorum sınırı

Puanlama öncesi ham paket sayımında 8–11 Ekim'de Withings Smart Baby Monitor
ve TP-Link Smart plug için uygun pencere görülmedi. Günler değiştirilmedi.

- Model sekiz bilinen çıkışı korur. 10 Ekim'de sıcaklık yedi bilinen sınıfla
  öğrenilir. 11 Ekim'de sabit sekiz sınıflı Macro-F1, desteksiz sınıf için
  sıfır kullanır. Teorik üst sınırı %87,50'dir. Gözlenen yedi sınıfın
  Macro-F1'i ayrıca verilir. Withings başarısı bu veriden ölçülemez.
- Doğrulamada bilinmeyen örnekler yalnız HP Printer'dan gelir. TP-Link için
  oran hesaplanmaz. Teste ayrılan Netatmo weather station ve Triby Speaker
  eğitim, kalibrasyon, seçim ve doğrulama dışında tutulur.
- Her aday için 0,01 aralıklı eşiklerde gözlenen sınıfların her birinde ve
  toplamda %5 yanlış ret sınırını sağlayan en yüksek bilinmeyen macro recall
  aranır. Eşitlikte küçük eşik seçilir. 0,50 sabit eşik ayrıca karşılaştırılır.
  Kalibre en yüksek olasılık eşiğin altındaysa pencere reddedilir.
- Seçime yalnız sabit sekiz sınıflı ret öncesi Macro-F1 değeri en az %85
  olan 13 günlük adaylar girer. Sıralama plan dosyasında sabittir. İkinci
  yarıdan seçim yapılmaz. Eksik destek nedeniyle hiçbir sonuç sekiz sınıf
  için ret sınırının doğrulandığı veya yeni modelin kullanıma alındığı
  anlamına gelmez.

## Veri ve yeniden üretim

14 yeni arşivde 15.482.082 paket ve 321.114 etiketli pencere doğrulandı.
23 Eylül dahil toplam 145.137 eğitim penceresi ve ayrı 10.050 kalibrasyon
penceresi kullanıldı. 1, 6, 8, 9 ve 10 Ekim kayıtlarının ilk dakikası önceki
kaydın son dakikasıyla ortaktı. Puanlanan pencerelerde çakışma bulunmadı.

23 Eylül için [önceki v5 doğrulamasındaki](../reports/protocol-feature-validation.json)
dosya özeti kontrol edilir. Diğer günlerde arşivlerin byte uzunluğu plandaki
değerlerle karşılaştırılır. PCAP, arşiv üyesiyle karşılaştırılır ve özellikler
ham başlıklardan ikinci kez hesaplanır. SHA-256 özetleri yerelde üretilmiştir.
Sağlayıcıdan imzalı bir doğrulama alınmadı. Ham dosyalar, cihaz listesi, v5
tabloları ve model dosyaları Git dışındadır.

Raporlardaki `revision` alanları özgün yerel ölçüm sürümlerini gösterir.
`33f6ffb` hazırlama kodu `31ef5c0` içinde, `89d19f5` eğitim kodu `4500a56`
içinde bulunur. Doğrulama kayıtları ve sonuçlar `292396b` ile korunur.

Çıktılar korunur. Yeniden üretim için hazırlama kodunun bulunduğu `31ef5c0`
sürümünün ayrı bir çalışma kopyasında, arşivleri plandaki `archive_base` ve
`archive_bytes` anahtarlarından alarak `data/raw/<gün>.tar.gz` adıyla saklayın.
Projenin cihaz listesi ve 23 Eylül v5 tablosu da gerekir. Aşağıdaki hazırlık
yalnız plandaki 14 yeni geliştirme gününü işler.

```powershell
$plan = Get-Content -Raw -Encoding UTF8 configs/thirteen-day-v1.json | ConvertFrom-Json
foreach ($day in $plan.archive_bytes.PSObject.Properties.Name) {
    .\.venv\Scripts\python.exe scripts/prepare_thirteen.py $day
    if ($LASTEXITCODE -ne 0) { throw "Validation failed for $day" }
}
```

Eğitim kodunun bulunduğu `4500a56` sürümünde, önceki adımda doğrulanan tablolar ve
manifestlerle `.\.venv\Scripts\python.exe scripts/train_thirteen.py` çalışır.
Komut mevcut deney sonuçlarının ve model dosyalarının üzerine yazmaz.
Deneylerin rastgelelik tohumu 42'dir. Tekrarlanan sürelerin değişmesi beklenir.

Joblib dosyaları ve XGBoost UBJ dosyaları yeniden açılarak olasılıklar ve
etiket sırası denetlendi. Ayrı bir hesapta CSV filtreleri, sıcaklık dönüşümü,
eşikler ve dört modelin seçim, doğrulama ve sabit eşik matrisleri yeniden
üretildi. Tüm hücreler eşleşti. [Rapor testi](../tests/test_evaluation_reports.py)
dosya özetlerini ve matrislerden türetilen ölçütleri yerel model olmadan denetler.
