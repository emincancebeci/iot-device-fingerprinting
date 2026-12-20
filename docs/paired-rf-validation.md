# İki RF için ayrı doğrulama planı

20 Aralık 2026 · [Sabit ayarlar](../configs/paired-rf-validation-v1.json) ·
[Önceki geliştirme bulgusu](rejection-transfer.md)

**Durum** — Tam doğrulama için gerekli kapsam henüz sağlanmadı.
[10 Nisan 2018 karşılaştırması](yourthings-transfer.md) ayrı ve sınırlı
bir deneydir. Bu kayıt artık görülmemiş veri olarak kullanılamaz.
Soru, 43 günlük RF'nin Belkin olarak
etiketlediği pencerelerde yalnızca ret kararını 13 günlük RF'ye vermenin
ayrı bir ortamda da işe yarayıp yaramadığı. Önceki seçimde birinci olan
13 günlük RF kaydı korunuyor. Bu deney panelde model değişikliği yapmaz.

## Veri ve kapsam

Önce kaynağın kullanım koşullarını, kayıt yerini, cihaz modellerini ve
etiketleri denetle. Eski kayıtların yeniden paketlenmiş sürümlerini ele.
Kayıt özeti, UTC aralığı ve cihaz eşlemesini tahminlerden önce sabitle.
Bu sürümde yalnızca 1 Mayıs 2017 UTC ve sonrasında farklı bir ortamda
alınmış, daha önce kullanılmamış cihaz başına Ethernet kayıtlarını kullan.
12 Ekim 2016 ve Mart–Nisan 2017 kapalı kalır.

Her cihaz kaydında ilk ve son aktif UTC dakikasını ve beş paketten kısa
pencereleri çıkar. Sekiz bilinen sınıfın her biri ile HP Printer ve
TP-Link Smart plug için ayrı ayrı en az 100 kullanılabilir pencere,
Amazon Echo içinde 217 paketi aşan en az 20 pencere ara. Bu deney için
önerilen alt sınırlar, sınıf başına yüz pencerede beş ret ve yoğun Echo'da
yirmi pencerede bir değişim görülebilsin diye seçildi. Ardışık dakikalar
bağımlıdır. Bu sayılar istatistiksel güven veya farklı fiziksel cihazlara
genelleme garantisi vermez. Kapsam eksikse yalnızca eksikleri bildir.
İki bilinmeyen tür geliştirmede de kullanıldı. Burada yalnız kayıtlar yeni.

| Kaynak | Kapsam kararı |
| --- | --- |
| [UNSW-IoTraffic, Tablo 2](https://www2.ee.unsw.edu.au/~hhabibi/pubs/jrnl/25unsw-iotraffic.pdf#page=5) | Withings Smart Baby Monitor 7 Ekim 2016'da bitiyor. Aynı ortamın sonraki ayları bu açığı kapatmıyor. |
| [Mon(IoT)r IMC 2019, cihaz listesi](https://moniotrlab.khoury.northeastern.edu/wp-content/uploads/2019/09/ren-imc19.pdf#page=4) | Echo Dot, Spot ve Plus ayrı modeller. Withings, Dropcam ve iki Belkin için tam eşleşme gösterilemiyor. |

### Kayıt kabulü

Yerel `data/raw/paired-rf-validation-v1/` klasöründe, her dosyada tek
bir etiketli cihaz olacak şekilde PCAP veya PCAPNG ve `manifest.json`
beklenir. Aşağıdaki örnek kısmi ve temsilidir. Tarihler UTC gün başıdır,
bitiş dahil edilmez. Dosya adı sadece harf, rakam, alt çizgi veya tire
ve uzantı içerebilir. MAC ve kaynak ayrıntıları Git dışında kalır.

```json
{
  "source": "Örnek laboratuvar kaydı",
  "period_utc": ["2020-01-01", "2020-01-02"],
  "recordings": [
    {"file": "echo.pcap", "mac": "02:00:00:00:00:01", "label": "Amazon Echo", "sha256": "dosyanın gerçek SHA-256 özeti"}
  ]
}
```

`.\.venv\Scripts\python.exe scripts/paired_capture.py` model yüklemeden
eksik pencere sayılarını ve manifest özetini verir. Eksik kapsamda çıkış
kodu 1'dir. Kaynak bağımsızlığı ve cihaz modelinin doğru etiketlendiği
ayrıca belgelenir. Dosya özeti yalnızca içeriğin korunduğunu doğrular.

## Sabit karşılaştırma

Yalnızca sıralı 22 sayısal v5 özelliğini kullan. Model özetleri,
olasılık sütunları ve sıcaklıklar ayarlarda kayıtlı. 43 günlük RF
etiketi her iki kolda aynı. Kontrol kendi kalibre maksimumunu kullanır.
İkinci kol sadece tahmin iki Belkin etiketinden biriyse özgün 13 günlük
RF'nin kalibre maksimumunu kullanır. Etiketlerin uyuşması gerekmez.
Skor 0,50'nin altındaysa reddet. Eşitlikte kabul et.

1. Aynı pencerelerde bilinenler için ret öncesi sabit sekiz sınıflı
   Macro-F1 en az %85, ikinci kolda genel ve her sınıfın yanlış reti en
   çok %5 olmalı. İkinci kolun bilinmeyen F1'i kontrolden yüksek olmalı,
   iki bilinmeyen sınıfın ortalama recall değeri gerilememeli. Dört koşul
   birlikte aranır. TP, FP, FN, precision, recall ve sınıf recall'larını
   da ver. Başarısızlıkta eşik tarama veya aday değişikliği yapma.
2. Geçmiş etkisini ayrıca ölç. Her cihaz ve kayıtta sıfırdan başla.
   Önce beş dakikalık Belkin kuralı, ardından önceki beş kesintisiz
   dakikada en az dört özgün Echo kabulü varsa yoğun ve kabul edilmiş
   pencereye Echo düzeltmesi uygula. Ret maskesi birebir korunmalı.
   Belkin karışmaları azalmalı, yoğun Echo doğru kabulleri ve ret sonrası
   sabit Macro-F1 artmalı. Bozulan doğru tahminleri ayrıca bildir.
3. Sabit sıradaki pencerelerden NumPy default_rng(42) ile tekrarsız
   210 satır al. Tek iş parçacığında 10 ısınma sonrası 200 tek pencere
   için yalnız predict_proba sürelerini topla. Medyan, p95 ve ikinci
   model çağrı sayısını ver. PCAP okuma, özellik üretimi, kalibrasyon,
   ret ve geçmiş bu sürenin dışında kalır.

## Geliştirme verisinde uygulama kontrolü

`.\.venv\Scripts\python.exe scripts/verify_paired_rf.py` iki kayıtlı RF ile
yalnızca 18 Kasım–31 Aralık 2016 geliştirme tablolarını okur. Modellerin
ve tabloların yerel kopyaları gerekir. Komut raporların üzerine yazmaz.

| Dönem | Pencere | 13 günlük RF'ye giden |
| --- | ---: | ---: |
| Seçim | 57.033 | 21.124 |
| Sonraki kontrol | 165.586 | 58.030 |

20 Aralık 2026'da `4036fff` koduyla iki kolda ret sonrası sınıf
sayımları, 43 günlük modelin ret öncesi ölçütleri, geçmiş sonrası
Macro-F1 ve Belkin karışmaları ile yoğun Echo sayıları kayıtlı raporlarla
eşleşti. İkinci model 222.619 pencerenin 79.154'ünde gerekti.
Sonraki kontrolde 200 tek pencere ölçümünün 57'sinde ikinci model çağrıldı.
Bu çalıştırmada toplam model süresi medyan 17,00 ms ve p95 36,18 ms oldu.
Süreler makine yüküne bağlıdır. Bu prova yeni kayıtların performansı
hakkında kanıt sağlamaz.
