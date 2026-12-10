# Deney çıktıları

## Echo yön bazlı boyut deneyi

[echo-robustness-v2.json](echo-robustness-v2.json), aynı kronolojik bölümler
ve ret bütçelerinde 16 özellikli yön bazlı boyut görünümünü karşılaştırır.
Yoğun Echo grubunda doğru kabul artmadı; bilinmeyen macro recall iki ailede
de düştü. Aday seçilmedi. Çalıştırma:
`./.venv/Scripts/python.exe scripts/evaluate-echo-robustness.py --directional-size`.

## Echo dayanıklılık deneyi: 10 Aralık 2026

[echo-robustness-v1.json](echo-robustness-v1.json), 22 özellikli kayıtlı
kalibre kontrolleri 18 özellikli yön payı görünümüyle karşılaştırır. Eğitimdeki
Echo paket sayısı maksimumunu aşan 216 sonraki-yarı penceresini dört koşul da
yanlış sınıflandırdı. Yeni görünüm seçilmedi; nihai test kapalı.

## Echo teşhisi ve geriye dönük kontrol: 10 Aralık 2026

[Echo incelemesi](echo-review-v1.json) mevcut model ve 0,50 eşiğiyle ilk ve
sonraki doğrulama yarılarının skorlarını, sınıf tahminlerini, özellik
medyanlarını ve UTC saatlik ret sayılarını kaydeder. Sonraki yarıda 222
reddin 216'sında eşik öncesi tahmin Netatmo Welcome; 218 ret 02:00–06:00
UTC aralığında. Reddedilen ve doğru kabul edilen grupların medyan paket
sayıları 1.248 ve 22'dir. Ayrıntılar [devir notunda](../docs/PROJECT_STATUS.md).

`./.venv/Scripts/python.exe scripts/review-development.py` kaydedilmiş sekiz
modelin doğrulama sonuçlarını ve iki ret deneyinin sonuçlarını yeniden üretir.
Mevcut teşhis JSON'u varsa üzerine yazmadan karşılaştırır. Eğitim, eşik
değişikliği veya nihai test yapılmaz; yerel model ve özellik dosyaları gerekir.

## Temperature ve sınıf bazlı ret: 7 Aralık 2026

`calibration-v1` eski sonuçları koruyarak yeni iki model eğitti: 23 Eylül ilk
18 saat 8.596 fit örneği, son 6 saat 2.859 bilinen kalibrasyon örneğidir.
Özellikler aynı 22 sütun, hiperparametreler eski v5 ile aynıdır. Kodlayıcı/denge
ağırlıkları yalnız fit bölümünden, temperature yalnız bilinen kalibrasyon
NLL'inden öğrenildi. RF T=1,2029566, XGB T=1,4278714. Aile içindeki ham/kalibre
kontroller aynı temel ağırlıkları kullanır; kalibrasyon sınıf argmax'ını değiştirmez.

Seçim/kontrol kesimi öncekiyle aynıdır; yalnız ilk doğrulama yarısında global
ve her gerçek bilinen sınıfta yanlış ret ≤%5 koşuluyla seçim yapılır.
Seçilen geçici aday **RF-temperature, eşik 0,50**: ilk yarı global ret %1,98,
en yüksek sınıf reti %4,53, bilinmeyen macro recall %96,02. Sonraki yarıya
bakılarak seçim/eşik değiştirilmedi.

| Sonraki doğrulama yarısı | RF ham | RF temperature | XGB ham | XGB temperature |
| --- | ---: | ---: | ---: | ---: |
| Eşik | 0,50 | 0,50 | 0,53 | 0,51 |
| Bilinmeyen macro recall | %95,23 | %96,89 | %24,72 | %51,91 |
| Bilinen global yanlış ret | %3,98 | %4,38 | %0,89 | %0,80 |
| En yüksek sınıf yanlış ret | %29,49 | **%30,88** | %3,64 | %2,84 |
| Bilinmeyen precision | %72,02 | %70,51 | %71,67 | %84,62 |
| Bilinmeyen F1 | %82,21 | %81,97 | %32,53 | %55,48 |
| Dokuz çıkışlı sistem Macro-F1 | %89,78 | %89,81 | %80,46 | %83,60 |

**Echo sorunu sürüyor:** Seçilen RF'de 222/719 (%30,88), ham RF'de 212/719
(%29,49) Echo penceresi yanlış reddedildi. Global %5 sağlansa da sınıf bütçesi
sağlanmadı; karar dondurulmadı. RF-temperature HP Printer / TP-Link Smart plug
recall %99,31 / %94,48; XGB-temperature %25,93 / %77,90. XGB'nin düşük retli
sonraki-yarı sonuçlarına bakılıp RF yerine geçilmedi.

Bilinen NLL/Brier/ECE temperature ile iyileşti. Sonraki-yarı NLL RF
0,92102 → 0,79909, XGB 0,53886 → 0,41109. Bu, güvenilir bilinmeyen tespiti veya
her sınıfta düşük ret garantisi değildir. Aynı yeni RF ağırlıklarında kalibrasyon
bilinmeyen macro recall'ı artırırken global reti de artırdı, F1 biraz düştü.
Eski `open-set-v1` ile farkın tamamı kalibrasyona atfedilemez: fit verisi ve ret
kuralı da değişti. Sonraki yarı daha önce geliştirmede görüldü; bağımsız/nihai
test değildir. Test günü/sınıfları açılmadı, eski çıktılar hash ile korundu.

Kanıtlar: [sabit tasarım](../configs/calibration-v1.json), [rapor](calibration-v1.json),
[seçim eğrileri](calibration-v1-thresholds.csv), [geçici karar](calibration-v1-decision.json),
[tam kapsam ve metrik tanımları](../docs/experiment-protocol.md).
Joblib/UBJ yeniden yükleme ve sınıf eşlemesi doğrulandı. UBJ ham temel modeldir;
temperature ve etiket eşlemesi ayrıca uygulanır. Bu deney çalıştırıldığında
30 test, bağımlılık ve editör kontrolleri başarılıydı.

## İlk açık-küme eşik karşılaştırması: 7 Aralık 2026

`open-set-v1` ortak 22 özellikli RF/XGB modellerini yeniden eğitmeden karşılaştırır.
Skor kalibrasyonsuz maksimum sınıf çıktısıdır; `skor < eşik` bilinmeyen demektir.
Model/etiket kodlayıcısıyla olasılık sütunu eşlemesi doğrulandı, bilinen tüm
doğrulama tahminleri önceki raporları tekrar üretti. Tasarım bilinmeyen skorları
görülmeden [sabitlendi](../configs/open-set-v1.json).

24 Eylül kaydında `2016-09-24T02:00:00+00:00` öncesi 5.717 bilinen + 608
bilinmeyen pencereyle seçim, sonrası 5.733 + 613 pencereyle sabit karar kontrolü
yapıldı. İki bilinmeyen HP Printer / TP-Link Smart plug'tır; toplam destekleri
849 / 372. Bilinmeyen test sınıfları ve 25 Eylül açılmadı; ham PCAP okunmadı.
Sonraki yarı bu turda eşik/model seçimine katılmadı, ancak önceki özellik
geliştirmesinde kullanıldı: bağımsız veya hiç görülmemiş test değildir.

İlk yarıda %5 bilinen yanlış ret sınırını sağlayan 101 eşik arasında bilinmeyen
sınıfların macro recall'ı en yükseğe çıkarıldı; eşitse düşük eşik seçildi.
Model yine yalnız ilk yarıdan seçildi: geçici aday **RF + 0,56**, XGB eşiği 0,62.
RF seçim yanlış ret %4,81, bilinmeyen macro recall %96,36; XGB %4,85 / %10,66.

| Sonraki doğrulama yarısı | RF (0,56) | XGBoost (0,62) |
| --- | ---: | ---: |
| Bilinen yanlış ret | **%7,20 (413/5733)** | %4,36 (250/5733) |
| Bilinmeyen macro recall | %97,24 | %11,08 |
| Bilinmeyen precision | %59,35 | %25,60 |
| Bilinmeyen F1 | %74,03 | %18,12 |
| HP Printer recall | %100 | %18,29 |
| TP-Link Smart plug recall | %94,48 | %3,87 |
| Bilinen Macro-F1, ret öncesi → sonrası | %89,39 → %90,44 | %89,57 → %88,88 |
| Dokuz çıkışlı sistem Macro-F1 | %88,55 | %78,61 |

**RF'nin sonraki-yarı ret bütçesi aşıldı.** Echo'da 221/719 (%30,74), Belkin
switch/motion'da %12,91/%13,31 yanlış ret var. XGB bilinenlerde global %5'i
sağlasa da bilinmeyenleri az yakalıyor; Belkin retleri %16,88/%17,09.
Sonraki yarıya göre eşik değiştirilmedi; karar geçici, nihai test için dondurulmadı.
Kalibrasyonun bunu düzelteceği ölçülmedi. Sonraki ayrı deney taslağı
[devir notunda](../docs/PROJECT_STATUS.md) kayıtlıdır.

Ret sonrası bilinen F1 bütün bilinenleri içerir; reddedilen örnekler çıkarılmaz.
Yanlış sınıf tahminini bilinmeyene çevirmek precision'ı artırabilir; bu, düşük ret
veya sistem doğruluğu garantisi değildir. Sistem matrisi sekiz bilinen ve tek
bilinmeyen çıkışıyla bütün pencereleri içerir. Precision bu veri karışımına bağlı;
iki bilinmeyen sınıf/tek ağdan saha genellemesi yapılamaz. Nihai test kapalıdır.

Kanıtlar: [rapor](open-set-v1.json), [seçim eğrisi](open-set-v1-thresholds.csv),
[geçici karar](open-set-v1-decision.json), [deney protokolü](../docs/experiment-protocol.md).
Önceki model/CSV/ayar/manifest/raporlar hash ile korundu. 24 test, bağımlılık
kontrolü ve editör tanılamaları başarılı.

## İlk DNS/hedef çeşitliliği: 7 Aralık 2026

26 özellikli `window-features-v6-dns-target`, önceki 22 sütuna giden IPv4 hedef
sayısı, TCP/UDP hedef port çeşitliliği, kabul edilen UDP/53 sorgu paketi sayısı
ve farklı soru adı sayısı ekler. Ham kimlikler model girdisi değildir. IPv6,
TCP/şifreli DNS, mDNS ve sıkıştırılmış sorular ilk kapsamın dışındadır;
kesin kurallar [deney protokolünde](../docs/experiment-protocol.md).

| Doğrulama F1 | RF protokol | RF DNS/hedef | XGB protokol | XGB DNS/hedef |
| --- | ---: | ---: | ---: | ---: |
| Macro-F1 | %90,95 | %90,94 | %91,15 | %90,77 |
| Dropcam | %94,38 | %96,60 | %92,67 | %92,71 |
| Amazon Echo | %90,73 | %91,26 | %91,13 | %89,41 |
| Netatmo Welcome | %97,35 | %96,27 | %98,90 | %97,72 |
| Belkin Wemo switch | %74,23 | %73,85 | %74,69 | %74,37 |
| Belkin wemo motion sensor | %71,59 | %70,08 | %72,51 | %72,79 |

**Toplam skor iyileşmedi:** Macro-F1 farkı RF −0,0083, XGB −0,3851 yüzde puanı.
RF'de Echo → Dropcam hataları 156 → 87 azaldı; başka sınıflardaki düşüşler
kazanımı dengeledi. XGB'de Echo → Dropcam 206 olarak kaldı. Bu dört sütunun
tek tek nedensel etkisi ayrıştırılmadı. Sonuçlara göre ayar/altküme araması
yapılmadı. v6 deney olarak korunur, v5 referansı değiştirilmedi; nihai model
veya eşik seçilmedi. Küçük farklardan istatistiksel üstünlük sonucu çıkarılmadı.

Aynı 11.455 eğitim / 11.450 doğrulama örneği, günler, sınıflar, filtreler ve
hiperparametrelerle çalışıldı. 40.197 satır bağımsız ham paket/soru/küme hesabıyla
doğrulandı; eski 22 sütun/satır sırası ve seçilen örnekler aynı. Önceki 10/15/22
özellikli CSV/ayar/manifest/model/rapor SHA256 değerleri değişmedi. Joblib/UBJ
yeniden yükleme ve sınıf eşlemesi doğrulandı. Test erişimi engellendi;
bilinmeyen tespiti veya nihai test sonucu hesaplanmadı.

Kanıtlar: [ham doğrulama](dns-target-feature-validation.json),
[RF](rf-dns-target-v1.json), [XGBoost](xgb-dns-target-v1.json),
[iki model CSV](dns-target-model-comparison.csv),
[bütün sınıflarda farklar ve korunan dosyalar](dns-target-ablation-v1.json).
Son kontrol: 19 test geçti; bağımlılık ve editör kontrolleri temiz.

## İlk protokol oranları: 6 Aralık 2026

22 özellikli `window-features-v5-protocol` şeması önceki 15 özelliğe yedi oran
ekler. IPv4 TCP/UDP/ICMP/diğer, ARP, IPv6 ve diğer L2 grupları bir paketi
bir kez sayar ve cihaz/pencere içinde toplamları 1'dir. DNS/hedef çeşitliliği
bu turda eklenmedi. Ayrıntılı kapsam [protokolde](../docs/experiment-protocol.md).

| Doğrulama F1 | RF zamanlama | RF protokol | XGB zamanlama | XGB protokol |
| --- | ---: | ---: | ---: | ---: |
| Macro-F1 | %90,72 | %90,95 | %90,94 | %91,15 |
| Dropcam | %98,82 | %94,38 | %92,40 | %92,67 |
| Belkin Wemo switch | %74,16 | %74,23 | %74,58 | %74,69 |
| Belkin wemo motion sensor | %71,72 | %71,59 | %72,61 | %72,51 |

Macro-F1 artışı yalnızca RF +0,2270 ve XGB +0,2069 yüzde puanı. RF Netatmo
Welcome %92,88 → %97,35 artarken Dropcam geriledi. RF'de Echo → Dropcam hatası
17 → 156 oldu; Dropcam precision %98,61 → %90,10, recall %99,02 → %99,09.
Tek bir özelliğin buna neden olduğu henüz ölçülmedi. Motion F1'i iki modelde
hafif geriledi; XGB'de Netatmo Welcome %99,37 → %98,90 ve Smart Things
%99,76 → %99,65 geriledi. Ayar araması yapılmadı; nihai model seçilmedi.

Aynı 11.455 eğitim / 11.450 doğrulama örneği, sınıflar, filtreler ve
hiperparametreler kullanıldı. 40.197 satırın tamamı ham veriden bağımsız
doğrulandı; ilk 15 sütun ve satır sırası aynı. Önceki 10/15 özellikli CSV,
manifest, model ve rapor SHA256 değerleri korundu. Joblib/UBJ yeniden yükleme
kontrolleri başarılı. Test erişimi engellendi; bilinmeyen eşiği/test sonucu yok.
Küçük toplam artış, istatistiksel üstünlük veya başka ağlara genelleme kanıtı değil.

Kanıtlar: [ham doğrulama](protocol-feature-validation.json),
[RF raporu](rf-protocol-v1.json), [XGBoost raporu](xgb-protocol-v1.json),
[iki model CSV](protocol-model-comparison.csv),
[bütün sınıflarda önceki sürüme göre farklar ve korunan dosyalar](protocol-ablation-v1.json).
Son kontrol: 14 test geçti; bağımlılık kontrolü ve editör tanılamaları temiz.

## Zamanlama deneyi: 6 Aralık 2026

Eski 10 özellik korunarak beş pencere içi zamanlama özelliği eklendi.
23/24 Eylül'deki 40.197 satırın tamamı ham paketlerden bağımsız doğrulandı;
eski sütunlar ve modelde seçilen 11.455 eğitim / 11.450 doğrulama örneği değişmedi.
Başlangıç dosyalarının SHA256 değerleri aynı kaldı. Nihai test dosyaları bu turda
açılmadı; daha önce envanter/özellik üretimi için işlendiği gerçeği değişmez.

| Doğrulama F1 | RF başlangıç | RF zamanlama | XGB başlangıç | XGB zamanlama |
| --- | ---: | ---: | ---: | ---: |
| Macro-F1 | %89,56 | %90,72 | %89,60 | %90,94 |
| Belkin Wemo switch | %72,58 | %74,16 | %73,02 | %74,58 |
| Belkin wemo motion sensor | %66,82 | %71,72 | %60,33 | %72,61 |

Macro-F1 artışı RF'de 1,1620, XGBoost'ta 1,3458 yüzde puanı. Her ikisinde aynı
özellikler ve başlangıç hiperparametreleri kullanıldı; sonuç sonrası ayar araması
yapılmadı. Tek doğrulama günündeki artış istatistiksel üstünlük veya nihai test
başarısı değildir. Belkin sınıflarında karışıklık sürüyor; bilinmeyen eşiği seçilmedi.
XGBoost Dropcam F1'i %97,67'den %92,40'a geriledi; Withings Smart Baby Monitor
F1'inde de çok küçük bir düşüş var (%99,54498 → %99,54434). Toplam artış
her sınıfta iyileşme anlamına gelmez; bu sonuçlara göre yeni ayar denenmedi.

Kanıtlar: [ham kontrol](timing-feature-validation.json), [RF](rf-timing-v1.json),
[XGBoost](xgb-timing-v1.json), [iki model CSV](timing-model-comparison.csv),
[başlangıca göre farklar ve korunan dosyalar](timing-ablation-v1.json).
Kurallar ve tekrar üretme komutu [deney protokolünde](../docs/experiment-protocol.md).
Son kontrol: 10 test geçti; bağımlılık kontrolü ve editör tanılamaları temiz.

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

## Üç kayıt arasında süreklilik kontrolü

5 Aralık 2026 tarihinde iki ek kayıt indirildi ve aynı okuyucuyla tamamen tarandı. Her dosyada 1.440 adet 60 saniyelik pencere var. Ham kayıt sayıları, CSV gönderilen ve alınan toplamlarıyla ayrı ayrı eşleşti; Ethernet başlığı olmayan paket sayısı üçünde de sıfır.

| Kayıt | Paket | Görülen MAC | Resmî etiketle eşleşen MAC | UTC aralığı (saniye düzeyinde) |
| --- | ---: | ---: | ---: | --- |
| 16-09-23 | 947072 | 61 | 22 | 22 Eylül 14:00:02 – 23 Eylül 13:59:59 |
| 16-09-24 | 799235 | 49 | 18 | 23 Eylül 14:00:02 – 24 Eylül 13:59:59 |
| 16-09-25 | 537650 | 50 | 18 | 24 Eylül 14:00:02 – 25 Eylül 13:59:59 |

Toplam 2.283.957 paket incelendi. Zaman aralıkları ardışık ve çakışmıyor. 25 Eylül arşivi daha küçük olsa da diğerleriyle aynı günlük zaman aralığına sahip.

Her hücre, en az 10 paket içeren 60 saniyelik pencere sayısıdır:

| İlk model denemesi adayı | 23 Eylül | 24 Eylül | 25 Eylül |
| --- | ---: | ---: | ---: |
| Samsung SmartCam | 1440 | 1440 | 1440 |
| Withings Smart Baby Monitor | 1440 | 1432 | 1440 |
| Dropcam | 1440 | 1432 | 1440 |
| Amazon Echo | 1440 | 1440 | 1440 |
| Netatmo Welcome | 1439 | 1438 | 1438 |
| Smart Things | 1440 | 1440 | 1440 |
| Belkin Wemo switch | 981 | 1001 | 983 |
| Belkin wemo motion sensor | 994 | 1017 | 1004 |

Sekiz aday üç günde de yoğun veriye sahip. Eşik henüz kesinleşmedi: örneğin TP-Link Smart plug için 5 paket eşiğinde 363/372/365 pencere varken 10 paket eşiğinde yalnızca 23/30/20 pencere kalıyor. Bu cihazı sırf yüksek bir eşikle seyrek hale geldiği için elemek doğru olmaz.

Withings Smart scale yalnızca 4/1/3 aktif pencerede, NEST Protect 2/2/2 aktif pencerede görülüyor. Blipcare Blood Pressure meter ilk gün bir pencerede, son iki kayıtta hiç görünmüyor. Bu üç cihaz ilk denemede kullanılmamalı; gerektiğinde daha fazla gün incelenmeli. Listede bulunmama veya görünmeme, saldırganlık/bilinmeyen cihaz etiketi değildir.

Tüm etiketli MAC'lerin 5 ve 10 paket eşiklerini de içeren tablosu: [device-window-comparison.csv](device-window-comparison.csv). Eksik MAC, ilgili kayıtta gözlenmediği için sıfırla gösterilir. Telefon, bilgisayar ve gateway satırları karşılaştırmada görünür; hedef sınıf olmaları otomatik değildir.

Tek günlük çıktılar: [24 Eylül](16-09-24-devices.csv), [25 Eylül](16-09-25-devices.csv). Karşılaştırmayı tekrar üretmek için:

```powershell
.\.venv\Scripts\python.exe scripts/compare-captures.py reports/16-09-23-devices.csv reports/16-09-24-devices.csv reports/16-09-25-devices.csv --csv reports/device-window-comparison.csv
```

Bu incelemeden sonra ilk deneyin gün/sınıf ayrımları sabitlendi ve özellik tablosu üretildi. Seçimler yalnızca etiket ve veri yoğunluğu incelemesine dayanır. İlk eğitim ve doğrulama sonuçları aşağıdadır; nihai test henüz yapılmadı.

Nihai değerlendirmede aşağıdakiler tutulacak:

- Model başına Macro-F1, weighted-F1 ve sınıf başına precision/recall/F1.
- Karışıklık matrisi ve sınıf başına pencere sayısı.
- Bilinmeyen cihaz precision/recall/F1 ve bilinenlerde yanlış ret oranı.
- Pencere çıkarım süresi ve PCAP analiz süresi; donanım bilgisi.
- Kullanılan günler, veri/model sürümü, eşik ve deney ayarları.

İlk Random Forest deneyi aşağıda raporlanmıştır; nihai test ve bilinmeyen cihaz deneyi henüz yürütülmedi.

## İlk Random Forest: rf-baseline-v1

[Makine tarafından okunabilir rapor](rf-baseline-v1.json), [sabit ayarlar](../configs/baseline.json) ve [deney protokolü](../docs/experiment-protocol.md).

23 Eylül'den 11.455 pencereyle eğitildi; 24 Eylül'den 11.450 pencereyle doğrulandı. 25 Eylül test dosyası açılmadı. Bu ilk çalışmada ayar araması yapılmadı. Minimum 5 paket ve iki sınır penceresini dışlama kuralları sonuç görülmeden seçildi.

| Doğrulama ölçütü | Sonuç |
| --- | ---: |
| Random Forest Macro-F1 | %89,56 |
| Random Forest doğruluğu | %89,72 |
| Weighted-F1 | %89,62 |
| Sürekli eğitimdeki en sık sınıfı seçen referansın Macro-F1 skoru | %2,79 |

| Sınıf | Doğrulama F1 |
| --- | ---: |
| Samsung SmartCam | %99,76 |
| Withings Smart Baby Monitor | %99,54 |
| Dropcam | %98,24 |
| Amazon Echo | %88,46 |
| Netatmo Welcome | %91,92 |
| Smart Things | %99,16 |
| Belkin Wemo switch | %72,58 |
| Belkin wemo motion sensor | %66,82 |

En belirgin karışıklık Belkin cihazları arasında: 542 motion sensor penceresi switch, 275 switch penceresi motion sensor olarak sınıflandırıldı. Ayrıca 215 Amazon Echo penceresi Netatmo Welcome olarak tahmin edildi. Bunlar sonraki özellik geliştirmesi için doğrulama bulgularıdır; test verisine bakılarak seçilmedi.

Eğitim bu bilgisayarda yaklaşık 1,06 saniye sürdü. Tek pencere tahmini bir ön ölçümde yaklaşık 7,41 ms; özellik çıkarma/dosya okuma hariçtir ve tekrarlı performans kıyaslaması sayılmaz. Kaydedilen model tekrar yüklendi ve bütün doğrulama tahminlerinin aynı olduğu kontrol edildi. Model dosyası yerelde tutulur; SHA256 ve çekirdek paket sürümleri JSON raporundadır.

%85 hedefinin doğrulamada aşılması, nihai test hedefinin sağlandığı anlamına gelmez. Sonuç yalnızca bu ağ, bu sınıflar ve bu ardışık günler için başlangıç kanıtıdır. Bilinmeyen sınıflar eğitimden ayrıldı; henüz bilinmeyen tespiti veya güven eşiği sonucu yoktur.

## XGBoost: aynı veride ilk karşılaştırma

[XGBoost raporu](xgb-baseline-v1.json), [ayarları](../configs/xgboost-baseline.json), [karşılaştırma CSV'si](baseline-model-comparison.csv).

| Doğrulama ölçütü | Random Forest | XGBoost |
| --- | ---: | ---: |
| Macro-F1 | %89,56 | %89,60 |
| Doğruluk | %89,72 | %89,58 |
| Weighted-F1 | %89,62 | %89,66 |

Her iki deneyde de aynı sayısal özellikler, sınıflar, gün ayrımı, paket filtresi ve sınır penceresi kuralı kullanıldı. Eğitim/doğrulama veri özetleri ve SHA256 değerlerinin eşitliği komutla denetlendi. RF raporu ve model dosyası değiştirilmedi. 25 Eylül dosyası XGBoost eğitiminde de dosya erişim kontrolü altında kapalı kaldı.

| Sınıf F1 | Random Forest | XGBoost |
| --- | ---: | ---: |
| Samsung SmartCam | %99,76 | %99,83 |
| Withings Smart Baby Monitor | %99,54 | %99,54 |
| Dropcam | %98,24 | %97,67 |
| Amazon Echo | %88,46 | %88,06 |
| Netatmo Welcome | %91,92 | %98,99 |
| Smart Things | %99,16 | %99,34 |
| Belkin Wemo switch | %72,58 | %73,02 |
| Belkin wemo motion sensor | %66,82 | %60,33 |

XGBoost toplam Macro-F1'de yalnızca 0,0366 yüzde puanı yüksek. Netatmo Welcome iyileşirken hareket sensörü kötüleşti; 589 sensör penceresi switch, 241 switch penceresi sensör olarak tahmin edildi. Ayrıca 225 Amazon Echo penceresi hareket sensörüne gitti. Tek günlük bu fark istatistiksel üstünlük kanıtı değildir; mevcut boyut/hacim özellikleriyle modeller benzer toplam seviyededir.

XGBoost 200 boosting turu, derinlik 6, öğrenme oranı 0,1, CPU histogram yöntemi ve tohum 42 ile bir kez eğitildi. Ayar araması, erken durdurma veya doğrulama verisiyle ağırlık öğrenme yapılmadı. Sınıf ağırlıkları yalnızca eğitim etiketlerinden `balanced` olarak hesaplandı. RF'nin `balanced_subsample` yöntemi farklıdır; ağaç yapısı ve kapasitesi eşitlenmiş değildir. 200 boosting turu, 200 RF ağacıyla aynı yapı anlamına gelmez.

Etiket kodlayıcı yalnızca eğitim sınıflarına uyduruldu; sayısal tahminler aynı eşlemeyle adlara döndürüldü. Model hem joblib paketi hem native UBJ olarak kaydedildi. İkisi yeniden yüklenerek bütün doğrulama tahminlerinin aynı olduğu doğrulandı. UBJ sınıf kodlarının ad karşılıkları rapordaki `label_encoding` ve joblib paketindeki kodlayıcıda bulunur. Native format tercihi [XGBoost model IO belgesine](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html) dayanır.

Bu bilgisayarda XGBoost eğitimi bir ölçümde yaklaşık 0,99 saniye, tek pencere tahmini 0,59 ms sürdü. Bunlar tekrarlı hız kıyaslaması değildir. Sonraki geliştirme, aynı doğrulama düzenini koruyarak zamanlama/protokol özelliklerinin özellikle karışan sınıflara katkısını ölçmektir. Bilinmeyen cihaz tespiti ve nihai test sonucu henüz yoktur.

## İlk özellik tablosunun doğrulanması

Üç günlük dosya, her etiketli MAC ve 60 saniyelik aktif pencere için paket sayısı, yakalanan çerçeve bayt toplamı ve ortalama boyutla işlendi. Bunlar sınıflandırma deneyi değildir.

| Kayıt | Etiketli MAC | Özellik satırı |
| --- | ---: | ---: |
| 16-09-23 | 22 | 20652 |
| 16-09-24 | 18 | 19545 |
| 16-09-25 | 18 | 19536 |

Toplam 59.733 satır doğrulandı. [validate-features.py](../scripts/validate-features.py), Scapy'nin çözümlenmiş paket katmanları yerine ham çerçeve baytlarından kaynak/hedef adreslerini ve tamsayı zaman damgalarından pencereyi yeniden çıkarır. Bütün cihaz/pencere anahtarları, paket ve bayt toplamları birebir karşılaştırılır. Ortalama boyutlar, etiketler, UTC hizası, benzersiz anahtarlar ve önceki envanterdeki aktif pencere sayıları da denetlenir. Bu doğrulayıcı mevcut Ethernet kayıtları için hazırlanmıştır.

Özellik dosyalarının SHA256 özetleri ve kontrol sonuçları: [window-feature-validation.json](window-feature-validation.json). Yerel tablolar Git dışında tutulur; üretme ve doğrulama komutları [proje README'sinde](../README.md) yer alır.

Küçük PCAP testinde 17 baytlık yakalanan çerçeve için wire length 999 olarak yazıldı; özellikte 17 kullanıldığı doğrulandı. 17/19 baytlık paketler, 60 saniye sınırı, aynı MAC'in tek sayılması, IEEE 802.3 ve bilerek bozulan özellik dosyasının reddi sınandı.

## Gelen/giden trafik özellikleri

Özellik tablosuna dört sütun eklendi: `sent_packets`, `received_packets`, `sent_bytes`, `received_bytes`. Yön, cihazın MAC'inin kaynak veya hedef olmasına göre belirlenir. Bayt miktarı iki yönde de yakalanan çerçeve uzunluğudur. Kaynak ve hedef aynıysa iki yön de artar; benzersiz toplam sütunları tek saymaya devam eder.

Ham çerçevelerden yapılan kontrol, dört yön değerini her cihaz/pencere için ayrıca yeniden hesaplar ve pencere toplamlarını eski cihaz envanterinin gönderim/alım sütunlarıyla karşılaştırır. Küçük testte yalnızca gönderim/alım pencereleri, çift yönlü ve aynı MAC'e ait trafik sınanır. Yönler bilerek ters çevrilmiş bir CSV de reddedilir. Bu özellikler `window-features-v2-direction` sürümünde eklendi.

Üç kayıt yeniden işlendi; 59.733 satırın tamamında yön doğrulaması geçti. Değişiklik öncesindeki sekiz temel/metaveri sütununun satır bazındaki değerleri özetlenip yeni tablolarla karşılaştırıldı; bu sütunların değerleri ve satır sırası değişmedi. Bu aşamada tablolar üç temel ve dört yön özelliği içeriyordu. Bu özellik geliştirme aşamasından sonra ilk model aşağıdaki deneyde eğitildi.

## Paket boyutu dağılımı

`window-features-v3-size` şeması üç boyut özelliği ekler: minimum, maksimum ve popülasyon standart sapması. Standart sapmada N'e bölünür; N−1 kullanılmaz. Böylece tek paketli ve eşit boyutlu pencereler tanımlı ve sıfır sapmaya sahiptir. Toplam sayısal özellik sayısı 10'dur.

Üretici, minimum/maksimum ile tamsayı kare toplamını tutar; sapmayı `sqrt(N * kare_toplamı - bayt_toplamı²) / N` ile hesaplar. Böylece varyans hesabında birbirine yakın kayan noktalı sayıların çıkarılması önlenir. Doğrulayıcı ise ham paketlerden boyut histogramı üretir; boyutların ortalamadan karesel farklarını frekanslarıyla ağırlıklandırarak ayrı bir hesap yapar. Sapma karşılaştırmasında mutlak `1e-9`, göreli `1e-12` toleransı kullanılır.

Elle hesaplanan 16 ve 19 baytlık pencerenin minimumu 16, maksimumu 19 ve sapması 1,5 olarak doğrulandı. Tek 17 baytlık paket ve iki eşit 17 baytlık paket için sapma 0. Yanlış sapma, NaN ve sonsuz değerler doğrulayıcıdan geçmez.

Üç günlük tablodaki 59.733 satırın tamamı histogram temelli doğrulamadan geçti. Önceki 12 sütunun (7 sayısal özellik ve 5 metaveri) değerleri ile satır sırası, değişiklik öncesi alınan özetlerle karşılaştırıldı; değişiklik yok. Güncel SHA256 özetleri ve şema kimliği [doğrulama kaydında](window-feature-validation.json). Bu aşamada ek özellik beklemeden sınıf/gün ayrımı ve ilk Random Forest deneyine hazırlanılabilir.
