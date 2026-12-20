# Kalibrasyon, ret eşiği ve kısa geçmiş

**20 Aralık 2026 — Geliştirme sonucu.** Panel modeli ve eşik korundu.
[Seçimde](../reports/rejection-transfer-v1-selection.json) birinci gelen
13 günlük RF, [sonraki kontrolde](../reports/rejection-transfer-v1-audit.json)
Dropcam için %5 yanlış ret sınırını aştı. İki RF'nin birlikte kullanıldığı
kural bu kontrolde umut verdi. Bu bulgu ayrı veride doğrulanmayı bekliyor.

## Ölçüm öncesi plan

[43 günlük deneyin](../reports/extended-development-v1.json) ortak
doğrulamasını yeniden kullanıyoruz. [Plan](../configs/rejection-transfer-v1.json)
18–22 Kasım 2016 UTC günlerini seçim, 23 Kasım–31 Aralık aralığını
sonraki kontrol için ayırıyor. Her bölümde iki Belkin cihazı, yoğun Echo,
HP ve TP-Link bulunuyor. Bu ayrımın amacı geç dönemde yeniden ayar yapmayı
önlemek. İki bölüm de daha önce toplu değerlendirmede görüldü.
Withings yok. Yeni bir bağımsız başarı iddiası veya panel değişikliği yok.

1. RF ve XGBoost'un aynı 13 ve 43 günlük ağırlıklarını, aynı v5
   pencerelerinde çalıştır. Ham olasılığı ve kayıtlı sıcaklıkları 0,50
   kontrolünde ve ayrı eşiklerle karşılaştır. 13 gün için eski ve yeni
   kalibrasyonu ayır. Bilinenlerde NLL, Brier ve 10 kutulu ECE'yi raporla.
2. Önceki doğrulamada HP ve TP-Link sıkça Belkin olarak kabul edildi.
   Bu yüzden iki ek kuralda yalnız 43 günlük modelin Belkin tahmini
   verdiği pencerelerin eşiğini tara. Birinde aynı modelin, diğerinde aynı
   aileden özgün 13 günlük modelin en yüksek kalibre olasılığını kullan.
   İkincisi yalnız kabul veya ret verir. Etiket 43 günlük modelden gelir.
   Diğer tahminlerde 43 günlük modelin 0,50 eşiği sabit kalır.
3. Her kuralda 0,00–1,00 aralığını 0,01 adımla tara. Hem genel hem de
   gözlenen her gerçek bilinen sınıfta en fazla %5 yanlış ret koşuluyla
   HP ve TP-Link recall ortalamasını en yükseğe çıkar. Eşitlikte küçük
   eşiği seç. Uygun eşik yoksa kural elenir. Kurallar arasında sırasıyla
   bu ortalama, ret sonrası gözlenen bilinen Macro-F1, düşük genel yanlış
   ret ve plan sırasını kullan. Kararı geç dönem açılmadan kaydet.
4. Geç dönemde eşikleri sabit tut. Sınıf bütçesini, her bilinmeyenin
   recall değerini, yoğun Echo doğru kabul, yanlış kabul ve ret sayılarını,
   Belkin karışmalarını ve sabit sekiz sınıflı Macro-F1'i ayrıca kontrol et.
   Sınıf eksikliği nedeniyle panel için yeterli kanıt oluşmaz.
5. Seçimden bağımsız olarak mevcut beş dakikalık Belkin kuralını ve bir
   Echo kuralını karşılaştır. Dakikada 217 paketi aşan kabul edilmiş bir
   pencerede aynı cihazın önceki beş kesintisiz dakikasının en az dördü
   Echo olarak kabul edildiyse Echo de. Düzeltilmiş kararları oy olarak
   tekrar kullanma. Geçmişi bölüm sınırında sıfırla. İki kural da reddi
   değiştiremez. Başka cihazlarda bozulan doğru tahminleri de say.

Model yalnızca 22 sayısal özelliği alır. Cihaz anahtarı ve dakika sadece
sıralama ve geçmiş içindir. Model sütunları model ve kodlayıcıdan okunur.
Hiçbir sınıflandırıcı veya kalibratör yeniden eğitilmez.

## Seçim ve sonraki kontrol

57.033 pencerelik seçimde özgün 13 günlük RF'nin iki bilinmeyen sınıftaki
ortalama recall değeri %96,66, iki RF'li kuralınki %96,36 oldu. Her iki
eşik de 0,50. Karar ve 14 kuralın eşikleri `b255851` sürümünde kaydedildi.
Aşağıdaki sonuçlar sonraki 165.586 pencereye ait. 141.510 bilinen ve
24.076 bilinmeyen pencere var. Gözlenen yedi sınıfın yanına Withings için
sıfır dahil edilerek sabit sekiz sınıflı Macro-F1 de hesaplandı.

| Kural | Bilinen Macro-F1, ret öncesi 7 / 8 | Bilinmeyen precision | Recall | F1 | Yanlış ret | En yüksek sınıf reddi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RF 13 gün, özgün | %87,18 / %76,28 | %90,91 | %97,72 | %94,19 | %1,66 | %6,39 |
| RF 13 gün, yeni kalibrasyon | %87,18 / %76,28 | %96,63 | %51,70 | %67,36 | %0,31 | %0,98 |
| RF 43 gün | %88,96 / %77,84 | %92,58 | %59,15 | %72,18 | %0,81 | %3,33 |
| RF 43 gün, Belkin'de 13 günlük RF ile ret | %88,96 / %77,84 | %94,29 | %97,52 | %95,88 | %1,01 | %3,33 |
| XGBoost 43 gün | %90,97 / %79,59 | %92,33 | %9,40 | %17,07 | %0,13 | %0,26 |

Tabloda eşik 0,50. Seçimde ayrıca bulunan 0,51 eşiği, 43 günlük RF'nin
bilinmeyen F1'ini genel uygulamada %73,18'e, yalnız Belkin tahminlerine
uygulandığında %73,36'ya getirdi. Bu küçük eşik değişimi kaybı telafi etmedi.

- **Kalibrasyon.** 13 günlük RF'de T 1,13266'dan 0,67482'ye indi.
  Bilinenlerde NLL 0,1969'dan 0,1802'ye düştü. Buna karşın değişmeyen
  0,50 eşiğinde HP recall %98,24'ten %44,30'a düştü. Daha keskin
  olasılıklar bilinmeyen pencerelerin de eşiği aşmasını kolaylaştırdı.
  TP-Link recall 43 günlük RF'de %19,97 oldu. İkinci RF kontrolüyle
  %94,36'ya çıktı.
- **Ret bütçesi.** Özgün 13 günlük RF, 27.319 Dropcam penceresinin
  1.745'ini reddetti. İki RF'li kuralda bu sayı 910 oldu. İki RF ile
  23.479 doğru ret, 1.423 yanlış ret ve 597 yanlış kabul sayıldı.
  13 günlük modelin en yüksek skoru yalnızca kabulü belirliyor.
  İki modelin aynı etiketi vermesi gerekmiyor.
- **Geçmiş.** İki RF'li kuralda kabul edilmiş Belkin karışmaları
  10.751'den 4.044'e indi. Yoğun Echo'da 26 doğru, 65 yanlış kabul ve
  49 ret vardı. Önceki beş dakikaya bakınca 91 doğru kabul, sıfır yanlış
  kabul ve 49 ret kaldı. Echo kuralı bu bölümde başka bir sınıfın doğru
  etiketini bozmadı. İki geçmiş kuralıyla bilinenlerde ret sonrası gözlenen
  Macro-F1 %88,68'den %95,18'e çıktı. Reddedilen pencereler değişmedi.
  İki cihazın da temsil edilmediği saatler, yeni fiziksel cihazlar ve
  kesintili geçmişler için aynı iyileşme varsayılamaz.

## Gecikme ve doğrulama

Tek iş parçacığında 13 günlük RF'nin medyan / p95 model süresi
15,89 / 17,30 ms, 43 günlük RF'ninki 15,78 / 20,03 ms oldu. İki RF'li
kuralda 200 çağrının 57'si ikinci modeli gerektirdi. Toplam model süresi
medyan 16,42 ms, p95 34,01 ms oldu. Bu ayrı yerel provada kontrol
tabloları planın cihaz sırasında birleştirildi. NumPy `default_rng(42)`
ile tekrarsız 210 satır seçildi. İlk 10 çağrı ısınma için ayrıldı.
Yalnızca tek satırlık `predict_proba` çağrılarının süreleri toplandı.
PCAP okuma, özellik üretimi, ret ve geçmiş bu sürenin dışında.

Seçimde 1.414 kombinasyon ayrıca doğrudan karşılaştırmayla tarandı.
İki bölümün sabit eşik sayımları birleştirilince altı eski kontrolün
tüm hücreleri eşleşti. Özgün RF ve iki RF'li kural 222.619 pencerede
ayrı bir hesapla yeniden oynatıldı. Ret sonrası sınıf sayımları, geçmişle
Macro-F1, Belkin karışmaları ve yoğun Echo sayıları doğrulandı.

Kayıtlı tabloları PCAP veya model açmadan sınamak için

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_evaluation_reports.py -v
```

Yeniden üretimde özgün dört model ve geliştirme tabloları gerekir.
Ayrı çalışma kopyalarında `13a8dfe` sürümünde
`scripts/evaluate_transfer.py selection`, seçim kaydını içeren `b255851`
sürümünde `scripts/evaluate_transfer.py audit` çalışır. Özgün seçim
ve önceki kod `rejection-transfer-v1-selection` etiketi üzerinden
erişilebilir. Etiket yerelde eksikse
`git fetch origin tag rejection-transfer-v1-selection` ile alınabilir.
İkinci deney komutu
kayıtlı seçimi ve değişmemiş deney kodunu denetler. Komutlar kayıtlı
sonuçların üzerine yazmaz.
