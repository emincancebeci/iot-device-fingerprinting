# Belkin anahtarı ve hareket sensörünü ayırma deneyi

16 Aralık 2026 · [Deney planı](../configs/belkin-history-v1.json) ·
[Sonuçlar ve matrisler](../reports/belkin-history-v1.json) ·
[Önceki karşılaştırma](thirteen-day.md)

13 günlük RF, 11 Ekim kaydının ikinci bölümünde eşik öncesi 424 kez bir
Belkin cihazını diğeriyle karıştırdı. Ret sonrası kabul edilen bu tür
hataların sayısı 413'tü. Son beş dakikanın olasılıkları birlikte
değerlendirildiğinde bu sayı **12'ye indi**. Reddedilen pencereler değişmedi.

11 Ekim geliştirme verisi önceki deneyde de kullanıldı. Bu keşif çalışması
yeni bir bağımsız ölçüm sağlamaz. RF ve XGBoost yeniden eğitilmedi.
Panel, model seçimi ve 12 Ekim kapalı test kararı değişmedi.

## Neden önceki dakikalara baktık?

İlk bölümde iki cihazın da dakika başına medyan paket sayısı 13'tü.
Örneğin her iki cihazda da 8 paket ve 792 bayttan oluşan, iki yönde de
4 paketlik pencereler görüldü. RF'nin doğru kabul ettiği anahtar pencerelerinde
medyan güven %99,21 iken sensörle karıştırdıklarında %59,29 idi. Sensör
için karşılıkları %99,50 ve %58,59 oldu.

[Deney kuralı](../scripts/belkin_history.py) önce o dakikanın ret kararını
korur. O anki tahmin kabul edilmiş bir Belkin sınıfıysa aynı cihazın o dakika
ve önceki en fazla dört ardışık dakikadaki kalibre edilmiş olasılıklarının
ortalamasını iki sınıf için karşılaştırır. Eşitlikte güncel tahmin kalır.
Eksik dakika, ret, başka sınıf tahmini veya bölüm değişimi geçmişi sıfırlar.
MAC yalnız cihazları gruplar ve zaman sıralamayı belirler. Gerçek cihaz
etiketi karar kuralına verilmez. Gelecek dakikalar beklenmez.

## Sonuçlar

| Model | 11 Ekim bölümü | Kabul edilmiş karışma | Düzeltilen | Doğruyken bozulan | Gözlenen 7 sınıfta ret sonrası Macro-F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| RF | İlk | 427 → 13 | 415 | 1 | %91,18 → %99,54 |
| RF | İkinci | 413 → 12 | 401 | 0 | %91,43 → %99,54 |
| XGBoost | İlk | 446 → 4 | 444 | 2 | %90,97 → %99,87 |
| XGBoost | İkinci | 408 → 6 | 403 | 1 | %91,74 → %99,82 |

İkinci bölümde RF için 713 anahtar penceresinin 697'si doğru, 5'i sensör,
11'i ret oldu. 711 sensör penceresinin 696'sı doğru, 7'si anahtar, 8'i ret
oldu. Reddedilen bilinenlerin toplamı 22/5.024 olarak kaldı. Sabit sekiz
sınıfta ret sonrası Macro-F1 %80,00'dan %87,09'a çıktı. Bu değer, önceki
seçimde kullanılan ret öncesi ölçütün yerine geçirilemez.

XGBoost'ta ilk bölümde 23, ikinci bölümde 29 HP Printer penceresi bir yanlış
Belkin etiketinden diğerine geçti. Bunların hiçbiri doğru karara dönüşmedi.
İki modelde de bilinmeyen precision, recall ve F1 aynı kaldı. İkinci bölümde
RF bilinmeyen F1 %96,13, XGBoost %23,94 oldu. Withings, TP-Link ve yoğun
Echo eksikliği sürüyor.

[Kontrol betiği](../scripts/evaluate_belkin.py) aynı günün iki bölümünde
önce ilk matrisleri doğrular. Ayrı bir hesapta anonim cihaz numaralarıyla
zaman sırasına göre tüm 10.985 pencere işlendi. Her iki modelde de sonuçlar
ve ret kararları birebir eşleşti. [Testler](../tests/test_belkin_history.py)
zaman sırasını, sıfırlamayı, cihaz ayrımını ve rapor sayımlarını kontrol eder.

## Sonraki doğrulama için kaynak

[UNSW-IoTraffic](https://iotanalytics.unsw.edu.au/unsw-iotraffic.html)
cihaz başına PCAP sunuyor. [Yayınlanan cihaz tablosuna](https://www2.ee.unsw.edu.au/~hhabibi/pubs/jrnl/25unsw-iotraffic#page=5)
göre iki Belkin, Amazon Echo ve TP-Link priz için 2017'ye uzanan kayıtlar
var. Withings bebek monitörü kaydı 7 Ekim 2016'da bitiyor. Arşiv önceki
günlerle çakıştığından tamamı bağımsız veri sayılamaz.

Önerilen ilk kontrol, 12 Ekim sonrasındaki ayrı UTC aralıklarını belirlemek,
etiket eşlemesini ve cihaz başına PCAP'ların iki trafik yönünü kapsadığını
doğrulamak. Aynı fiziksel cihazlar farklı ağlara genellemeyi kanıtlamaz.
16 Aralık'taki bu çalışmada yalnız kaynak açıklaması ve tarihleri incelendi.
17 Aralık'ta [Ocak ve Şubat 2017 değerlendirmesi](iotraffic-2017.md)
tamamlandı. Ocak'ta karışmalar iki modelde de azaldı. Şubat'ta iki Belkin
cihazından da puanlanabilecek pencere çıkmadı.
