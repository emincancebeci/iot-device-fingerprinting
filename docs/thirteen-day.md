# 13 günlük RF ve XGBoost karşılaştırması

[Deney planı](../configs/thirteen-day-v1.json) · [Kaynak arşiv](https://iotanalytics.unsw.edu.au/iottraces.html)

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

23 Eylül için [önceki v5 doğrulamasındaki](../reports/protocol-feature-validation.json)
dosya özeti kontrol edilir. Diğer günlerde arşivlerin byte uzunluğu plandaki
değerlerle karşılaştırılır. PCAP, arşiv üyesiyle karşılaştırılır ve özellikler
ham başlıklardan ikinci kez hesaplanır. SHA-256 özetleri yerelde üretilmiştir.
Sağlayıcıdan imzalı bir doğrulama alınmadı. Ham dosyalar, cihaz listesi, v5
tabloları ve model dosyaları Git dışındadır.

Çıktılar korunur. Yeniden üretim için hazırlama kodunun bulunduğu `33f6ffb`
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

Eğitim kodunun bulunduğu `b5343cb` sürümünde, aynı doğrulanmış tablolar ve
manifestlerle `.\.venv\Scripts\python.exe scripts/train_thirteen.py` çalışır.
Komut mevcut deney sonuçlarının ve model dosyalarının üzerine yazmaz.
Deneylerin rastgelelik tohumu 42'dir. Tekrarlanan sürelerin değişmesi beklenir.
