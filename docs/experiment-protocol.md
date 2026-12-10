# Deney protokolü

## İlk sabit deney: rf-baseline-v1

Yapılandırma [baseline.json](../configs/baseline.json) içinde, ilk model eğitilmeden önce sabitlendi. Bu, yalnızca mevcut ağdaki cihaz/model etiketlerini ayırt eden başlangıç deneyidir; kamera/priz gibi işlevsel türlere genelleme deneyi değildir.

- Eğitim: `16-09-23`; doğrulama: `16-09-24`; kapalı test: `16-09-25`.
- Bilinen sekiz sınıf: Samsung SmartCam, Withings Smart Baby Monitor, Dropcam, Amazon Echo, Netatmo Welcome, Smart Things, Belkin Wemo switch, Belkin wemo motion sensor.
- Bilinmeyen doğrulama sınıfları: HP Printer, TP-Link Smart plug.
- Bilinmeyen test sınıfları: Netatmo weather station, Triby Speaker. Bu sınıfların tüm kayıtları RF eğitiminden dışarıda.
- Pencereler: 60 saniye; minimum 5 paket. Dosyanın ilk ve son zaman pencereleri kısmi gözlemi önlemek için çıkarılır.
- Model girdisi yalnızca yapılandırmadaki 10 sayısal özelliktir. MAC, cihaz etiketi, dosya kimliği, zaman ve pencere süresi matrise eklenmez.
- Random Forest: 200 ağaç, yaprakta minimum 2 örnek, `balanced_subsample`, rastgelelik tohumu 42; bu ilk çalışmada hiperparametre araması yapılmadı.

İlk eğitim komutu yalnızca eğitim ve doğrulama dosyalarını açar; test dosyasını yükleme isteği kod tarafından reddedilir. İlk çalıştırmada ayrıca test dosyasına erişimi engelleyen bir dosya açma kontrolü kullanıldı. Bilinmeyen sınıflar ayrılmış olsa da bu aşamada güven eşiği veya bilinmeyen tespit metriği hesaplanmadı.

Günler farklı UTC zaman aralıklarında; seçilen cihaz/pencere anahtarları kesişmiyor. Aynı istatistiksel özellik değerlerinin farklı günlerde doğal olarak tekrarlanması veri sızıntısı sayılmaz; bu yüzden eşit özellik vektörleri rastgele silinmez. Girdi dosyaları bağımsız doğrulama kaydındaki SHA256 ile karşılaştırılır.

Bu ilk deneyde 11.455 eğitim ve 11.450 doğrulama penceresi kullanıldı. Sonraki geliştirmelerde 24 Eylül doğrulama için kullanılabilir; 25 Eylül'e sonuç seçmek için bakılmayacak. Nihai model/eşik dondurulmadan test çalıştırılmayacak. Yalnızca üç ardışık gün ve çoğunlukla tek fiziksel örnekle temsil edilen sınıflar kullanıldığı için sonuç başka ağlara veya başka fiziksel cihazlara taşınmış başarı olarak sunulmaz.

## Aynı veride XGBoost başlangıcı

[xgboost-baseline.json](../configs/xgboost-baseline.json), RF yapılandırmasının veri/sınıf/özellik kurallarını aynen korur. Model ayarları sonuç görülmeden 200 boosting turu, derinlik 6, öğrenme oranı 0,1, CPU histogram yöntemi ve tohum 42 olarak sabitlendi. Sınıf kodlayıcısı ve dengeli örnek ağırlıkları yalnızca eğitim etiketlerinden öğrenilir. Doğrulama eğitimde `eval_set` veya erken durdurma için kullanılmaz. Test dosyası yüklenmez.

Bu, model ailesi başına tek başlangıç ayarının karşılaştırmasıdır; eşit kapasite veya eşit arama bütçesiyle optimize edilmiş en iyi modellerin karşılaştırması değildir. Veri dosyalarının SHA256 değerleri, seçilen satır sayıları, sınıf sayımları, günler, filtreler, Python ve ortak paket sürümleri karşılaştırmada eşit olmalıdır. Sonuçlara göre bu turdaki ayarlar değiştirilmedi.

## Sabitlenecek kararlar

### Zamanlama deneyi: rf-timing-v1 / xgb-timing-v1 (6 Aralık 2026)

Sonuçlar görülmeden tanımlanan `window-features-v4-timing` şeması, eski 10 sütuna
`active_duration_seconds`, `min_iat_seconds`, `max_iat_seconds`, `mean_iat_seconds`
ve `std_iat_seconds` ekler. Cihaz/pencere içindeki benzersiz paketlerin zaman
damgaları sıralanır; ardışık farklar saniye cinsindedir. Aktif süre son-ilk
zaman farkıdır. Standart sapma popülasyon tanımıyla (`ddof=0`) hesaplanır.
Tek paketli pencerede beş değer de sıfırdır; eşit zamanlar sıfır aralık üretir.
Bir önceki/sonraki pencerenin paketinden aralık taşınmaz. Mutlak zaman modele girmez.

Sınıflar, günler, filtreler, tohum ve model hiperparametreleri başlangıç deneyleriyle
aynıdır; bu turda ayar araması ve bilinmeyen eşik seçimi yapılmaz. Yalnızca
23/24 Eylül yeniden işlenir. Başlangıç CSV/manifest/model/raporları korunur.
Yeni CSV'lerin eski sütunları ve eğitimde seçilen satırları birebir karşılaştırılır.
Bağımsız doğrulayıcı ham zamanları rasyonel sayılar ve zaman/aralık histogramlarıyla
kontrol eder. Çalıştırıcı, 25 Eylül dosyalarını açmayı engelleyen audit kontrolü içerir.

Çalıştırma: `./.venv/Scripts/python.exe scripts/run-timing-experiment.py`.
Komut manifest/özellik/model/rapor çıktıları mevcutsa ön kontrolde durur; mevcut sonuçları silmeden
aynı adlarla tekrar üretim yapılmamalıdır. Depoda kayıtlı ayarlar tasarımla aynıysa
yeniden yazılmadan kullanılır; farklı ayarlar reddedilir. Model eğitim komutları doğrudan çağrılırsa
aynı deneyin model/raporunu yeniden yazar. Yeni karşılaştırma kayıtları:
[ham doğrulama](../reports/timing-feature-validation.json),
[iki model](../reports/timing-model-comparison.csv),
[başlangıca göre farklar](../reports/timing-ablation-v1.json).

### Protokol deneyi: rf-protocol-v1 / xgb-protocol-v1 (6 Aralık 2026)

Sonuçlar görülmeden tanımlanan `window-features-v5-protocol`, önceki 15 özelliğe
yedi oran ekler: `ipv4_tcp_fraction`, `ipv4_udp_fraction`, `ipv4_icmp_fraction`,
`ipv4_other_fraction`, `arp_fraction`, `ipv6_fraction`, `other_l2_fraction`.
Her paket tek gruba girer; payda cihazın iki yöndeki benzersiz `packet_count`
değeridir, oranların toplamı 1'dir. Kaynak/hedef aynı MAC ise bir kez sayılır.

En dış ağ katmanı kullanılır; tünelin içindeki protokol sayılmaz. Ethernet II,
802.1Q/802.1ad VLAN ve OUI=0 LLC/SNAP sarmalları açılır. IPv4 için sürüm ve
asgari başlık/uzunluk kontrolünden sonra protokol numarası 6/17/1 sırasıyla
TCP/UDP/ICMP grubudur; fragmentler de kendi IPv4 başlığındaki numarayla sayılır.
Diğer geçerli IPv4 protokolleri ayrı gruptadır. ARP ve IPv6, EtherType ile
tanınır; IPv6 taşıma protokolü bu sürümde ayrıştırılmaz. Diğer/truncated/geçersiz
IPv4 başlıkları `other_l2_fraction` grubunda kalır. IPv4 sağlama toplamı
doğrulanmaz; bu özellikler trafik oranıdır, paket geçerlilik kanıtı değildir.

DNS ve hedef çeşitliliği bu turda eklenmez: protokol grubunun etkisi ayrı ölçülür.
Yalnızca 23/24 Eylül işlenir. Günler, sınıflar, filtreler ve hiperparametreler
zamanlama deneyiyle aynıdır; ayar araması yapılmaz. 10/15 özellikli CSV, manifest,
model ve raporlar SHA256 ile korunur; yeni 22 özellikli sürümde seçilen örnekler
ve ilk 15 sütun birebir aynı olmalıdır. Ham doğrulayıcı, üreticinin Scapy katman
yorumlamasından bağımsız byte-offset ayrıştırmasıyla bütün oranları kontrol eder.

Çalıştırma: `./.venv/Scripts/python.exe scripts/run-timing-experiment.py --protocols`.
Komut eski yerel başlangıç/zamanlama verilerini ve modellerini gerektirir;
bunlar Git'te bulunmaz. Nihai test dosyalarını açmak audit kontrolüyle engellenir.
Yeni deney çıktıları mevcutsa ön kontrolde durur; mevcut çıktılar silinmemelidir.

### DNS/hedef deneyi: rf-dns-target-v1 / xgb-dns-target-v1 (7 Aralık 2026)

Sonuçlar görülmeden tanımlanan `window-features-v6-dns-target`, önceki 22
özelliğe dört tamsayı ekler: `outbound_unique_ipv4_destinations`,
`outbound_unique_transport_ports`, `outbound_dns_query_packets`,
`outbound_unique_dns_names`. Yalnızca cihaz MAC'i kaynak olan trafik kullanılır.
Kaynak/hedef MAC aynıysa bir kez sayılır; her pencerenin kümeleri yeniden başlar.
Gelen trafik bu dört sütuna katkı yapmaz. Trafik yoksa değerler sıfırdır.

- Hedef IPv4 sayısı, en dış geçerli asgari IPv4 başlığının hedef adreslerinin
  çeşitliliğidir; broadcast/multicast dahil. Bu, fiziksel cihaz/sunucu sayısı
  değildir. Fragment veya payload eksik olsa da tam IPv4 başlığı varsa sayılır.
- Port çeşitliliği, parçalanmamış ve belirtilen IPv4 uzunluğu tamamen yakalanmış
  paketlerdeki geçerli asgari TCP/UDP başlığından `(protokol, hedef port)` kümesidir.
  TCP/443 ve UDP/443 iki farklı öğedir. Eksik TCP başlığı/UDP uzunluğu reddedilir.
- DNS sorgu paketi: yukarıdaki koşulları sağlayan UDP hedef portu 53, DNS
  `qr=0`, `opcode=0`, `tc=0`, en az bir tam soru. Soru bölümü sıkıştırılmamış
  ve kanonik label kodlamasında olmalıdır (label ≤63, tam ad ≤255 bayt).
  Eksik/geçersiz soru, compression pointer ve label içinde literal nokta içeren
  adlar bu ilk sürümde sayılmaz. Yanıtlar ve boş soru bölümü sayılmaz.
- Farklı DNS adları, kabul edilen sorguların soru adları küçük harfe çevrilip
  sondaki nokta kaldırılarak pencere içinde sayılır. Aynı adın farklı qtype'ları
  tek addır; bir pakette birden fazla soru olabilir. Kök adı tek boş ad olarak
  sayılır. Paketin diğer DNS bölümleri için tam doğruluk/geçerlilik iddiası yoktur.

IPv6 hedef/portları, TCP DNS, fragment/akış yeniden birleştirmesi, mDNS/5353,
DoT/DoH kapsam dışıdır. IPv6 yalnızca önceki protokol oranında kalır.
Sıfır, bütün DNS/iletişim etkinliğinin yokluğunu kanıtlamaz. IP, port ve DNS
adı değerleri CSV/model girdisine yazılmaz; yalnızca sayılar kullanılır.
Checksum doğrulaması yapılmaz. Ethernet/VLAN/LLC-SNAP kapsamı öncekiyle aynıdır.

23/24 Eylül, bilinen sınıflar, minimum paket/sınır filtreleri ve model
hiperparametreleri aynıdır. Ayar araması yapılmaz. Önceki 10/15/22 özellikli
ayar/CSV/manifest/model/rapor SHA256 değerleri korunur. İlk 22 sütun ve seçilen
örnekler aynı olmalıdır. Bağımsız doğrulayıcı ham byte-offset ayrıştırması ve
ayrı kümelerle bütün yeni sayıları, ayrıca eski özellikleri tekrar kontrol eder.
Test erişimi audit kontrolüyle engellenir; bilinmeyen eşik seçimi yapılmaz.

Çalıştırma: `./.venv/Scripts/python.exe scripts/run-timing-experiment.py --dns-targets`.
Önceki yerel veri/modeller gerekir. Yeni çıktılar varsa komut yazmadan durur;
mevcut sonuçlar silinmemelidir. DNS sorguları ile hedef/port çeşitliliği birlikte
eklenmiştir; bu çalışma dört sütunun tek tek nedensel etkisini ayırmaz.

### İlk açık-küme deneyi: open-set-v1 (7 Aralık 2026)

[open-set-v1.json](../configs/open-set-v1.json) bilinmeyen skorları görülmeden
sabitlendi. İki aday, bilinen doğrulamada kendi ailelerinde en yüksek Macro-F1'e
sahip ortak 22 özellikli `rf-protocol-v1` ve `xgb-protocol-v1` paketleridir.
v6 toplam başarıyı artırmadığı için bu ilk karşılaştırmaya alınmadı. Modeller
yeniden eğitilmez veya kalibre edilmez; eski paketler/özellikler korunur.

Skor maksimum sınıf olasılık çıktısıdır; **kalibre edilmiş doğruluk olasılığı
değildir**. Modelin kendi `classes_` sırası ve XGBoost kodlayıcısı kullanılır;
yapılandırmanın sınıf sırası olasılık sütunu sırası sayılmaz. Karar, `skor < eşik`
ise `__unknown__`, aksi halde argmax sınıfıdır. Eşiğe eşit skor kabul edilir.

Yalnızca 24 Eylül özellik dosyasındaki sekiz bilinen sınıf ve ayrılmış HP Printer /
TP-Link Smart plug kullanılır. Minimum 5 paket ve dosya sınırlarını çıkarma aynı
kalır. Netatmo weather station / Triby Speaker eşik seçimine katılmaz. Test günü
ve bu sınıfları yükleme talepleri kod tarafından reddedilir; ayrıca 25 Eylül
dosya erişimi audit kontrolüyle engellenir. Ham PCAP yeniden okunmaz.

24 Eylül kaydı iki **zamansal doğrulama** bölümüdür; kesim
`2016-09-24T02:00:00+00:00`. Öncesi eşik/model seçimi, sonrası sabit kararla
sonraki-yarı kontrolüdür. Her sınıfın iki bölümde de desteği zorunludur; eksikse
komut durur. Bu sonraki yarı daha önce özellik/model geliştirmesinde kullanıldı;
bağımsız veya hiç görülmemiş test değildir. Komşu pencereler bağımsız fiziksel
deney sayılmaz. Nihai test 25 Eylül hâlâ kapalıdır.

Önceden sabitlenen ilk seçim kuralı:

1. Eşik 0,00–1,00 arası 0,01 adımlı 101 değerle taranır.
2. Seçim bölümünde bilinenleri yanlış reddetme oranı en fazla **%5** olmalıdır.
   Bu ilk deney için varsayılan bütçedir; doğrulanmış ürün/SLA hedefi değildir.
   Sınır tüm bilinen pencereler içindir; sınıf bazında daha yüksek ret olabilir.
3. Uygun eşikler arasında iki bilinmeyen sınıfın recall ortalaması en yüksek
   olan seçilir. Eşitse daha düşük eşik seçilir. Dengesiz sınıf sayıları böylece
   tek başına baskın olamaz. İki tür dışındaki bilinmeyenlere genelleme iddiası yoktur.
4. Aday model yine yalnızca seçim bölümünde en yüksek bilinmeyen macro recall,
   sonra ret sonrası bütün bilinen örneklerde Macro-F1, sonra düşük yanlış ret
   oranıyla seçilir. Tam eşitlikte yapılandırmadaki ilk aday seçilir.
5. Sonraki-yarı ölçütlerine bakılmadan aday/eşik belirlenir; bu yarıda yeniden
   eşik veya model seçimi yapılmaz. %5 sınırının burada sağlanacağı garanti değildir.

Her bölüm için bilinmeyen precision/recall/F1, sınıf bazlı bilinmeyen recall,
bilinenlerin yanlış ret oranı/sınıf dökümü, ret öncesi ve sonrası bilinen
Macro-F1 ile dokuz çıkışlı sistem karışıklık matrisi raporlanır. İki bilinmeyen
gerçek tür sistem ölçütünde tek `__unknown__` grubuna birleşir; kabul edilen
bilinmeyenler hatadır. Reddedilen bilinenler paydadan çıkarılmaz. Precision bu
verideki bilinen/bilinmeyen karışımına bağlıdır; saha alarm kesinliği garantisi değildir.

Komut: `./.venv/Scripts/python.exe scripts/evaluate-open-set.py`.
Çıktılar ayrı rapor, seçim bölümüne ait eşik eğrisi CSV ve SHA256/özellik/sınıf
eşlemesini içeren geçici karar JSON'udur. Mevcut çıktılar varsa yazmadan durur.
Eski bütün model/CSV/ayar/rapor/manifestler hash ile korunur. Karar ilk adaydır;
nihai test için dondurulmuş model/eşik paketi olarak sunulmaz. Bu turda
kalibrasyon denenmez; ölçülen sınırlara göre sonraki ayrı deney değerlendirilebilir.

### Kalibrasyon ve sınıf bazlı ret: calibration-v1 (7 Aralık 2026)

[calibration-v1.json](../configs/calibration-v1.json) bu deneyin sonuçları
görülmeden sabitlendi. Amaç, v1'deki yanlış-ret sorununu incelemektir;
kalibrasyonun bilinmeyen tespitini iyileştireceği varsayılmaz. Özellikler aynı
22 sayısal sütundur; yeni özellik şeması üretilmez. Eski v5/tam-gün modelleri
ve `open-set-v1` çıktıları değiştirilmez. Yeni ağırlık/rapor adları kullanılır.

Her iki modelde 23 Eylül'ün bilinen örnekleri aynı filtrelerle yüklenir.
`2016-09-23T08:00:00+00:00` öncesi (kaydın ilk 18 saati) model fit'i,
sonrası (son 6 saat) yalnız bilinen kalibrasyon bölümüdür. Etiket kodlayıcısı
ve dengeli ağırlıklar yalnız fit bölümünden öğrenilir. İki bölümde de sekiz
bilinen sınıfın desteği zorunludur. Dosya sınırı/minimum paket kuralları aynıdır.
Zaman yalnız bölümleme metaverisidir; modele girmez. Bilinmeyenler ve 24 Eylül
kalibratör fit'ine katılmaz. RF/XGB hiperparametreleri kaynak v5 ile aynıdır.

Model başına tek bir pozitif temperature, kalibrasyon bölümünün çok sınıflı
NLL'ini küçültmek için `log(T) ∈ [-3, 3]` sınırında öğrenilir. Dönüşüm
`softmax(log(clip(p, 1e-12, 1)) / T)` biçimindedir; T=1 ham olasılıkları aynen
korur. Optimizasyon ham NLL'i iyileştirmezse T=1 kullanılır. Dönüşüm argmax
sınıfını değiştirmemelidir; bu gerçek tahminlerde kontrol edilir. Sınıf sırası
model/kodlayıcıdan alınır. Bilinen kalibrasyon ve doğrulama bölümlerinde NLL,
çok-sınıflı Brier (sınıf kare hatalarının toplamının örnek ortalaması) ve
10 eşit genişlikli kutulu confidence-ECE raporlanır. Bu metrikler bilinmeyen
tespiti veya başka ağlara kalibrasyon garantisi değildir.

Dört aday RF-ham, RF-temperature, XGB-ham, XGB-temperature'dır. Bir ailedeki
ham/kalibre kontroller **aynı yeni model ağırlıklarını** kullanır; böylece
kalibrasyon etkisi fit verisi farkından ayrılır. Karşılaştırmanın v1'e göre
model fit süresi ve ret kuralı değişmiştir; v1'e farkın tamamı kalibrasyona
atfedilemez. Kalibrasyon bölümündeki ölçüler fit içi, 24 Eylül ölçüleri fit dışıdır.

24 Eylül seçim/kontrol kesimi v1 ile aynı `2016-09-24T02:00:00+00:00` noktasıdır.
Eşik grid'i 0–1, adım 0,01; ret kuralı sıkı `<` karşılaştırmasıdır. Bu turda
seçim bölümünde hem global hem **her gerçek bilinen sınıfta yanlış ret ≤%5**
zorunludur. Bu deneysel bütçe v1 sınıf bulgularından sonra belirlenmiştir;
doğrulanmış saha/SLA hedefi değildir. Kural bütün dört adaya aynen uygulanır.
Sınır seçim bölümündedir; sonraki yarıda sağlanacağı garanti değildir.

Uygun eşiklerde bilinmeyen HP Printer / TP-Link Smart plug recall ortalaması
en yükseğe çıkarılır; eşitse düşük eşik seçilir. Model/yöntem yine yalnız seçim
bölümünün bilinmeyen macro recall, ret sonrası bilinen Macro-F1, düşük global
yanlış ret, sonra listelenen aday sırasıyla seçilir. Sonraki yarıya bakılmadan
seçim yapılır; bu yarıda tekrar ayar yapılmaz. Bütün bilinen/bilinmeyenler
ölçütlerde kalır. Global ve sınıf bazlı ret, bilinmeyen precision/recall/F1,
sistem matrisi ve bilinen ret öncesi/sonrası Macro-F1 raporlanır.

Sonraki yarı v1 ve daha eski geliştirmede görüldü; bütün v2/doğrulama ölçümleri
geliştirme bulgusudur, bağımsız nihai test değildir. Bilinmeyen test sınıfları
ve 25 Eylül açılmaz; dosya erişim engeli etkindir. Karar geçicidir, nihai test
için dondurulmaz. Native XGBoost UBJ yalnız temel sınıflandırıcıyı içerir;
etiket eşlemesi ve temperature dönüşümü ayrıca bundle/karar JSON'undan alınmalıdır.

Komut: `./.venv/Scripts/python.exe scripts/evaluate-calibration.py`.
İki yeni Joblib, bir XGBoost UBJ, ayrı rapor/karar/eşik CSV'si üretir. Çıktılardan
biri mevcutsa yazmadan durur. Önceki model/CSV/ayar/manifest/raporlar hash ile korunur.

### Echo dayanıklılığı: echo-robustness-v1

Doğrudan hacim bilgisinin etkisini incelemek için tek aday görünüm:
`window-view-v7-direction-shares`. v5'teki altı ham paket/bayt toplamının
yerine giden paket ve baytların ilgili yön toplamındaki payı kullanılır.
Payda sıfırsa sonuç sıfırdır; boyut istatistikleri, zamanlama ve protokol oranları
değişmez. Bu nedenle görünüm hacimden bağımsız sayılmaz; sadece doğrudan altı
toplamı kaldırır. CSV ve eski modeller değiştirilmez.

RF ve XGB aynı v5 kaynak satırları, hiperparametreler, kronolojik fit/kalibrasyon
ve seçim/kontrol ayrımlarıyla karşılaştırılır. Kontroller kayıtlı temperature
modelleridir; yeni görünümde iki aile yeniden fit ve kalibre edilir. Eşikler
önceki global ve sınıf başı %5 bütçeleriyle yalnız ilk yarıda seçilir. Sonraki
yarıda Echo'nun ret öncesi doğruluğu, doğru kabulü, yanlış reti ve bilinmeyen
yakalama değeri birlikte raporlanır. Yüksek hacim tanımı tanısaldır: 23 Eylül
Echo maksimum paket sayısını aşan pencereler. Adayın tasarımına önceki Echo
teşhisi yön verdiği için sonraki yarı bağımsız kanıt değildir. Nihai test kapalı.

### Yön bazlı paket boyutu: echo-robustness-v2

Yoğun Echo trafiği teşhisinden sonra tek yeni aday: v7'deki dört birleştirilmiş
paket boyutu istatistiği yerine giden ve gelen yön başına ortalama paket boyutu
(yön baytı / yön paketi, boş yön için 0). Diğer v7 özellikleri sabit; yeni
`window-view-v8-directional-size` 16 sütundur. Her iki modelde fit,
kalibrasyon, eşik seçimi ve filtreler v1 ile aynı. Kayıtlı 22 özellikli
kontroller ve önceki v7 karşılaştırma için korunur. Yoğun Echo doğru kabulü,
bilinen macro-F1, sınıf bazlı yanlış ret ve bilinmeyen macro recall birlikte
incelenir; yoğun grupta kazanım olmadan veya genel metriklerde gerileme varken
aday alınmaz. Sonraki yarı geliştirmede görülmüştür; test kapalıdır.

İlk deney için yukarıdaki kararlar sabitlendi. Daha geniş veriyle yeni bir deney düzenlenirse yapılandırma yeni bir sürümle kaydedilecek; test başarısına bakarak mevcut ayrım değiştirilmeyecek.

## Bilinen sınıflar

Geçmiş günler eğitim, daha sonraki günler doğrulama, en son dönem test için ayrılacak. Nihai testte değerlendirilen bilinen sınıfların eğitimde yeterli kaydı bulunmalı. Gerekli kapsama sağlanmıyorsa sınıf kapsamı veya tarih sınırları test performansına bakılmadan düzenlenecek.

Ön işleme yalnızca eğitim verisine uydurulur. İlişkili veya tekrar pencereler kümeler arasında taşınmaz. Rastgele pencere bölmesi kullanılmaz.

## Bilinmeyen sınıflar

Seçilen sınıfların bütün kayıtları eğitimden çıkarılır. Veri yeterliyse bilinmeyen doğrulama ve test sınıfları birbirinden de ayrılır. Eşik doğrulamada seçilir, nihai testte değiştirilmez. Sınıf sayısı buna yetmiyorsa daha sınırlı deney ve sınırlılığı açıkça raporlanır.

Ham MAC/IP, dosya adı, mutlak zaman ve gerçek etiket özelliklere eklenmez. IP/port çeşitlilik sayıları kimlik değerlerinden ayrı özelliklerdir.

## Değerlendirme

- Random Forest ve XGBoost aynı veri/özellik/split üzerinde karşılaştırılır.
- Bilinenlerde Macro-F1 ana ölçüt; weighted-F1, sınıf başına sonuçlar ve karışıklık matrisi destekleyicidir.
- Bilinmeyenlerde precision/recall/F1 ve bilinenleri yanlış reddetme oranı birlikte raporlanır.
- Bilinen sınıflandırma başarısı ret uygulanmadan; ret sonrası sistem davranışı ayrıca gösterilir. Yalnızca kabul edilmiş kolay örneklerle sonuç şişirilmez.
- Tek pencere model çıkarımı ile dosya okuma/özellik çıkarma süresi ayrı ölçülür.
- Model sürümü, eşik, özellik şeması, veri günleri, tohum ve donanım kayıt altına alınır.

Tek fiziksel örnekle temsil edilen bir model sınıfındaki başarı, başka fiziksel örneklere veya başka ağlara genellenmiş başarı sayılmaz. Düşük güven skoru tek başına güvenilir açık küme tanıma garantisi vermez; başarısızlıklar da raporlanır.
