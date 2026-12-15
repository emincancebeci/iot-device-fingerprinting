# 25 Eylül 2016 kaydında nihai değerlendirme

15 Aralık 2026 · `final-test-v1` · [Dondurulmuş karar](../configs/final-test-v1.json) · [Veri doğrulaması](../reports/final-test-v1-features.json) · [Sonuçlar ve karışıklık matrisleri](../reports/final-test-v1.json)

Sekiz bilinen sınıfta ana ölçüt olan **ret öncesi Macro-F1 %93,55** çıktı.
%85 hedefi 8,55 yüzde puan aşıldı. Model, iki bilinmeyen sınıfa ait 1.372
pencerenin 1.335'ini reddetti. Bilinen 11.465 pencerenin 85'ini yanlış
reddetti. Global ve sınıf başına %5 yanlış ret sınırları bu kayıtta sağlandı.

## Bilinen cihazlar

Her iki sütunda da 11.465 gerçek bilinen pencere var. Retten sonra
bir bilinenin reddedilmesi, o sınıf için kaçırılmış örnek sayılır.

| Gerçek sınıf | Pencere | Ret öncesi F1 | Ret sonrası F1 | Yanlış ret | Ret oranı |
| --- | ---: | ---: | ---: | ---: | ---: |
| Samsung SmartCam | 1.438 | %100,00 | %99,97 | 1 | %0,07 |
| Withings Smart Baby Monitor | 1.438 | %99,97 | %99,97 | 1 | %0,07 |
| Dropcam | 1.438 | %100,00 | %100,00 | 0 | %0,00 |
| Amazon Echo | 1.438 | %99,45 | %99,69 | 9 | %0,63 |
| Netatmo Welcome | 1.438 | %99,65 | %99,83 | 4 | %0,28 |
| Smart Things | 1.438 | %99,93 | %99,93 | 2 | %0,14 |
| Belkin Wemo switch | 1.418 | %75,74 | %75,24 | 35 | %2,47 |
| Belkin wemo motion sensor | 1.419 | %73,69 | %73,19 | 33 | %2,33 |
| **Macro-F1 ve toplam ret** | **11.465** | **%93,55** | **%93,48** | **85** | **%0,74** |

Weighted-F1 ret öncesinde %93,62, sonrasında %93,54 oldu. Eşik, ilk tahmini
doğru olan 45 ve yanlış olan 40 bilinen pencereyi reddetti.

**En sık hata iki Belkin sınıfının karışmasıydı.** Ret öncesi 728 hatanın
703'ü bu çifte aitti. Anahtarın 295 penceresi hareket sensörü, sensörün
408 penceresi anahtar olarak tanındı. Ret sonrasında bu sayılar 286 ve 401 idi.

**Yoğun Echo trafiği hâlâ açık bir sorun.** [Önceki Echo deneyinde](../reports/echo-robustness-v2.json)
23 Eylül'deki Echo maksimumu olan 217 paketi aşan pencereler yoğun kabul
edildi. 24 Eylül kontrol yarısında 719 pencerenin 216'sı bu sınırı aştı ve
toplam 222 pencere yanlış reddedildi (%30,88). 25 Eylül'de en yüksek değer
211 paket oldu. Testteki düşük ret oranı yoğun koşuldaki başarımı göstermiyor.

## Bilinmeyen cihazlar

Pozitif sınıf, iki bilinmeyen cihaz türünün birleşimidir. Tabloda sekiz bilinen
çıkış tek bir kabul grubunda toplandı.

| Gerçek grup | Bilinen olarak kabul | Bilinmeyen adayı | Toplam |
| --- | ---: | ---: | ---: |
| Bilinen | 11.380 | 85 | 11.465 |
| Netatmo weather station | 36 | 458 | 494 |
| Triby Speaker | 1 | 877 | 878 |

| Ölçüt | Elle kontrol | Sonuç |
| --- | --- | ---: |
| Precision | 1.335 / (1.335 + 85) | %94,01 |
| Pencere recall | 1.335 / (1.335 + 37) | %97,30 |
| F1 | 2 × 1.335 / (2 × 1.335 + 85 + 37) | %95,63 |
| Netatmo weather station recall | 458 / 494 | %92,71 |
| Triby Speaker recall | 877 / 878 | %99,89 |
| İki türün macro recall değeri | (458 / 494 + 877 / 878) / 2 | %96,30 |

Kabul edilen 37 bilinmeyen pencerenin 36'sına Amazon Echo, birine Belkin Wemo
switch etiketi verildi. Bilinmeyenleri de içeren dokuz çıkışlı sistemin
12.837 pencere üzerindeki Macro-F1 değeri **%93,57** oldu. Precision bu
kayıttaki cihaz karışımına bağlıdır. Düşük güven tek başına saldırı kanıtı olamaz.

## Model gecikmesi ve dosya işleme

| İşlem | Kapsam | Süre |
| --- | --- | ---: |
| Tek pencere model çıkarımı | Medyan | 17,23 ms |
| Tek pencere model çıkarımı | 95. yüzdelik | 19,94 ms |
| Tek pencere model çıkarımı | Ölçülen en yüksek | 23,07 ms |
| PCAP okuma ve v5 CSV üretimi | 537.650 paket, tek çalıştırma | 112,37 sn |

Intel Core i7-14650HX, Windows 11, Python 3.14.2, NumPy 2.5.5, scikit-learn
1.9.1, RF `n_jobs=1`. Hazır matristen 42 tohumuyla tekrarsız 210 satır seçildi.
10 ısınma çağrısından sonra 200 tek satırlık `predict_proba` çağrısının her biri
1 saniyenin altında kaldı. Süreye yükleme, özellik üretimi, kalibrasyon ve
eşik kararı katılmadı. Dosya süresine çıkarım betiğinin başlatılması ve CSV
yazımı dahil, bağımsız ham veri doğrulaması hariçtir.

## Deney kaydı ve yorum sınırları

- Model 23 Eylül kaydının ilk 18 saatindeki 8.596 bilinen pencereyle eğitildi.
  Son 6 saatteki 2.859 bilinen pencereyle temperature öğrenildi. 24 Eylül'de
  eşik seçimi için HP Printer ve TP-Link Smart plug kullanıldı. Bu iki tür
  nihai ölçüme girmedi. 25 Eylül daha önce envanter ve özellik üretiminde işlendi.
- [Protokole](experiment-protocol.md) göre karar `b481aa7` sürümünde donduruldu.
  RF, 22 sayısal v5 özelliğini kullandı. MAC, cihaz adı, dosya kimliği ve
  mutlak zaman girdiye eklenmedi. Modelin kendi sınıf sırası doğrulandı.
  T=1,202956621359951 ile dönüştürülen en yüksek skor 0,50'nin altındaysa
  pencere reddedildi. Eşitlikte kabul edildi.
- `2ac6ec2` sürümünde 19.536 etiketli 60 saniyelik pencere ham kayıtla
  doğrulandı. Eski v3 sütunları ve sıra aynı kaldı. Kapsam dışı 6.058 satır,
  dosya sınırlarındaki 19 satır ve beşten az paketli 622 satır çıkarıldı.
  Ham verinin ve modelin SHA-256 özetleri yukarıdaki JSON dosyalarında kayıtlı.
- Doğrulama kaydı `e0cbd16` ile sabitlendikten sonra [ölçüm](../scripts/final_evaluation.py)
  bir kez çalıştırıldı. [Sonuç dosyasındaki](../reports/final-test-v1.json)
  hesaplar, modeli yeniden çalıştırmadan karışıklık matrisleri üzerinden kontrol edildi.
- Pencereler aynı ağdaki ardışık gözlemlerdir. Başka fiziksel cihazlara, ağlara
  veya farklı bilinmeyen türlere genelleme bu ölçümle gösterilmedi. Bu kayıtla
  ayar seçimi yapılmayacak. Yeni bir bağımsız değerlendirme için ayrı veri gerekir.
