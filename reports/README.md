# Deney çıktıları

## İlk tam dosya envanteri

[16-09-23-devices.csv](16-09-23-devices.csv): 947.072 paket üzerinde MAC başına gönderilen/alınan sayılar ve ilk/son UTC zamanları. Ethernet II ve IEEE 802.3 birlikte işlenmiştir; iki yönün toplamı da ayrı ayrı 947.072 olarak doğrulanmıştır.

61 MAC adresinin 22'si resmî listeyle eşleşir; diğerleri 37 multicast, 1 broadcast ve 1 listelenmemiş tekil adrestir. Eşleşen listede gateway ve IoT dışı cihazlar vardır. Bu, etiketli veri envanteridir; model sonucu veya nihai eğitim sınıfı listesi değildir. Bir paketin kaynak ve hedef satırlarında ayrı görünmesi nedeniyle gönderilen ve alınan sütunları birbirine eklenip benzersiz paket sayısı olarak kullanılmaz.

Tekrar üretme komutu [proje README'sinde](../README.md) yer alır. Sınıf uygunluğu yalnızca toplam paket sayısına bakılarak belirlenmez; aktif pencere ve gün kapsaması ayrıca incelenecek.

## 60 saniyelik pencere incelemesi

Kayıt 1.440 pencereye yayılıyor. CSV, MAC başına aktif pencere ve en az 5/10/20 paket içeren pencere sayılarını içerir. Paket sayımı yalnızca kaynak veya hedefte doğrudan görünen MAC içindir; multicast trafiği bütün cihazlara dağıtılmaz.

| Cihaz | Aktif pencere | En az 5 paket | En az 10 paket | En az 20 paket |
| --- | ---: | ---: | ---: | ---: |
| Samsung SmartCam | 1440 | 1440 | 1440 | 1440 |
| Withings Smart Baby Monitor | 1440 | 1440 | 1440 | 1440 |
| Amazon Echo | 1440 | 1440 | 1440 | 964 |
| Triby Speaker | 1440 | 903 | 161 | 1 |
| TP-Link Smart plug | 547 | 363 | 23 | 14 |
| TP-Link Day Night Cloud camera | 1440 | 1392 | 144 | 59 |
| Withings Smart scale | 4 | 3 | 3 | 3 |
| NEST Protect smoke alarm | 2 | 2 | 2 | 2 |
| Blipcare Blood Pressure meter | 1 | 1 | 1 | 1 |

İlk sınıflandırma denemesi için Samsung SmartCam, Withings Smart Baby Monitor, Dropcam, Amazon Echo, Netatmo Welcome, Smart Things, Belkin Wemo switch ve Belkin wemo motion sensor güçlü veri hacmine sahip adaylardır: her birinde en az 10 paket içeren 900'den fazla pencere vardır. Bu, doğruluk veya genelleme garantisi değildir. Hedef cihaz/model etiketleri ile işlevsel kategoriler ayrıca kesinleştirilecek.

Tartı, duman alarmı ve tansiyon ölçer bu günlük kayıtta çok seyrektir; ek günler görülmeden nihai sınıf yapılmamalıdır. Akıllı priz ve hoparlörde eşik seçimi önemli miktarda veri kaybettirebilir. 5/10/20 karşılaştırması keşif amaçlıdır; henüz minimum paket kararı değildir. Gateway, telefon ve bilgisayarlar trafik miktarı yüksek olsa da otomatik olarak hedef IoT sınıfına dahil edilmez.

Henüz yalnızca bir günlük kayıt incelendi. Eğitim/doğrulama/test günleri seçilmedi; bu analizden zamanlar arası model başarısı çıkarılamaz. Sonraki kontrol, aday cihazların başka günlerde de yeterli aktif pencereye sahip olup olmadığıdır.

Nihai değerlendirmede aşağıdakiler tutulacak:

- Model başına Macro-F1, weighted-F1 ve sınıf başına precision/recall/F1.
- Karışıklık matrisi ve sınıf başına pencere sayısı.
- Bilinmeyen cihaz precision/recall/F1 ve bilinenlerde yanlış ret oranı.
- Pencere çıkarım süresi ve PCAP analiz süresi; donanım bilgisi.
- Kullanılan günler, veri/model sürümü, eşik ve deney ayarları.

Henüz deney yürütülmedi; sonuç tablosu yoktur.
