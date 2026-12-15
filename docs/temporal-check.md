# Aynı model sonraki iki günde nasıl çalıştı?

15 Aralık 2026 · [Deney planı](../configs/temporal-check-v1.json) ·
[Karar](../configs/final-test-v1.json) · [Günlük sonuçlar ve matrisler](../reports/temporal-check-v1.json)

**25 Eylül'deki başarı iki gün boyunca korunmadı.** 26 Eylül'de bilinen
Macro-F1 %85 hedefini geçti, ancak iki sınıfta yanlış ret %5'i aştı.
27 Eylül'de Macro-F1 %71,64'e düştü. Bilinmeyen adayı olarak işaretlenen
2.750 pencerenin 1.409'u aslında bilinen cihazlara aitti.

## Günlük sonuçlar

25 Eylül sütunu [tek seferlik nihai ölçümden](final-evaluation.md) alındı.
25 Eylül yeniden puanlanmadı. Diğer sütunlar aynı ağdaki iki ayrı ek ölçümdür.

| Ölçüt | 25 Eylül 2016 | 26 Eylül 2016 | 27 Eylül 2016 |
| --- | ---: | ---: | ---: |
| Bilinen pencere | 11.465 | 11.452 | 11.442 |
| Bilinmeyen pencere | 1.372 | 1.382 | 1.376 |
| Bilinen Macro-F1, ret öncesi | %93,55 | %88,63 | %71,64 |
| Bilinen Macro-F1, ret sonrası | %93,48 | %89,04 | %71,29 |
| Bilinmeyen precision | %94,01 | %73,00 | %48,76 |
| Bilinmeyen recall | %97,30 | %97,61 | %97,46 |
| Bilinmeyen F1 | %95,63 | %83,53 | %65,00 |
| Bilinen yanlış ret | 85 (%0,74) | 499 (%4,36) | 1.409 (%12,31) |
| Model gecikmesi, medyan | 17,23 ms | 16,86 ms | 16,89 ms |
| Model gecikmesi, p95 | 19,94 ms | 18,99 ms | 19,18 ms |

Ret sonrası bilinen Macro-F1, gerçek bilinen pencerelerin tamamını içerir.
Reddedilen pencereler kendi sınıfları için kaçırılmış örneklerdir. Bilinmeyen
ölçütlerinde iki bilinmeyen sınıf tek pozitif grup sayılır. 27 Eylül'de
1.341 doğru ret, 1.409 yanlış ret ve 35 yanlış kabul vardır. Bu sayılarla
precision 1.341 / 2.750, recall 1.341 / 1.376 ve bilinen yanlış ret oranı
1.409 / 11.442 olur. Yüksek recall, yanlış retlerin arttığını tek başına göstermez.

Gecikme yalnızca hazır tek satırda `predict_proba` süresidir. Her gün 10
ısınma ve ardından 200 ölçüm yapıldı (tohum 42, `n_jobs=1`). PCAP okuma,
özellik üretimi, model yükleme, kalibrasyon ve eşik işlemi hariçtir.

## Hatalar nerede yoğunlaştı?

| Bilinen sınıfın yanlış reddi | 26 Eylül | 27 Eylül |
| --- | ---: | ---: |
| Samsung SmartCam | 331 / 1.438 (%23,02) | 1.061 / 1.438 (%73,78) |
| Belkin wemo motion sensor | 111 / 1.419 (%7,82) | 307 / 1.417 (%21,67) |
| Amazon Echo | 10 / 1.438 (%0,70) | 9 / 1.438 (%0,63) |

**SmartCam ve Belkin hareket sensörü**, 27 Eylül yanlış retlerinin %97,09'unu
oluşturdu. O gün model eşik uygulanmadan önce 1.438 SmartCam penceresinin
1.306'sına Amazon Echo dedi. Eşik uygulandığında 40 pencere doğru kabul
edildi, 337'si Echo olarak kaldı, 1.061'i reddedildi. Eşiği düşürmek bu
pencerelerde en yüksek olasılığa sahip sınıfı değiştirmez. İki Belkin sınıfı
arasında ret öncesi karışma sayısı da 26 Eylül'de 886, 27 Eylül'de 1.463 oldu.

**Sonuçlar görüldükten sonra yapılan zaman incelemesi** SmartCam trafiğinde
bir değişim gösterdi. 26 Eylül dosyasında 07.00 UTC'den önceki 1.019
pencerede dakika başına medyan 58 paket ve 9 ret vardı. Kalan 419 pencerede
medyan 30 pakete indi, 322 ret görüldü. Ertesi kayıtta medyan 34 paketti.
Bu ayrım keşif amaçlıdır. Trafiğin neden değiştiği bilinmiyor.

**Yoğun Echo** için [önceki deneyin](../reports/echo-robustness-v2.json)
217 paket üstü ölçütünü kullandık. 26 Eylül'de en yüksek sayı 212 idi.
27 Eylül'de sınırı geçen tek pencere 218 paketle doğru kabul edildi.
Tek örnek, yoğun Echo sorununun çözüldüğünü göstermeye yetmez.

## Veri ve doğrulama

[UNSW'nin 20 günlük arşivinden](https://iotanalytics.unsw.edu.au/iottraces.html)
nihai kaydı izleyen ilk iki günlük PCAP puanlama öncesinde seçildi.
Dosya adları kayıt gününü gösterir. Her dosya önceki UTC gününde 14.00'te
başlar ve adındaki günün 13.59 dakikasında biter. Üç kaydın pencereleri
çakışmaz.

| Arşiv | Paket | Etiketli pencere | Kapsam dışı | Sınır | 5 paketten az | Puanlanan |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [26 Eylül](https://iotanalytics.unsw.edu.au/iottestbed/pcap/16-09-26.tar.gz) | 573.848 | 19.697 | 6.214 | 19 | 630 | 12.834 |
| [27 Eylül](https://iotanalytics.unsw.edu.au/iottestbed/pcap/16-09-27.tar.gz) | 527.035 | 19.790 | 6.282 | 18 | 672 | 12.818 |

1. [Hazırlama betiği](../scripts/prepare_temporal.py) arşiv uzunluğunu ve
   çıkarılan PCAP'ın arşivdeki dosyayla eşleşmesini kontrol etti. Özellikler
   ham paket başlıklarıyla ayrıca doğrulandı. Arşiv, PCAP, cihaz listesi ve
   CSV için yerelde hesaplanan SHA-256 özetleri [26 Eylül](../reports/temporal-check-v1-16-09-26-features.json)
   ve [27 Eylül](../reports/temporal-check-v1-16-09-27-features.json) kayıtlarında yer alıyor.
2. [Ölçüm betiği](../scripts/check_temporal.py) aynı RF ağırlıklarını, 22
   sayısal v5 özelliğini, modeldeki olasılık sütunu sırasını, T≈1,203 ve
   0,50 eşiğini kullandı. 60 saniyelik pencerede en yüksek kalibre olasılık
   0,50'nin altındaysa pencere reddedildi. Kimlik ve zaman girdiye katılmadı.
   Sekiz bilinen sınıf ve iki bilinmeyen sınıf (Netatmo weather station,
   Triby Speaker) her iki kayıtta da vardı. Yeniden eğitim veya ayar yapılmadı.
3. Ek iki günün CSV'lerinden pencereler ayrı bir hesapla tekrar seçildi.
   Ham olasılıkların `1/T` kuvvetini alıp satırda normalleştirerek yapılan
   kontrolde ret öncesi ve sonrası matrislerin bütün hücreleri eşleşti.
   [Rapor testi](../tests/test_evaluation_reports.py) model ve PCAP açmadan
   üç günün sayımlarını ve ana metriklerini doğrular.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_evaluation_reports.py -v
```

## Kapsam ve devam

Ardışık pencereler aynı fiziksel cihazlardan geliyor. Bu iki gün farklı
ağlara veya yeni bilinmeyen sınıflara genelleme gücünü ölçmüyor. 25–27 Eylül
sonuçlarını model, özellik veya eşik seçimine katmayın. SmartCam ve Belkin
hatalarını ayrı etiketli geliştirme verisinde inceleyin. Yeni bağımsız ölçüm
için daha önce puanlanmamış kayıt ayırın.

Farklı bir ortam için [Mon(IoT)r IMC 2019](https://moniotrlab.khoury.northeastern.edu/publications/imc19/)
ABD ve İngiltere'deki 81 cihazı kapsıyor. PCAP erişimi veri paylaşım koşullarını
kabul ederek başvuru gerektiriyor. Bu kaynağı kullanmadık. Kullanımdan önce
cihaz modeli eşleşmeleri ve 60 saniyelik pencere kapsamı doğrulanmalı.
