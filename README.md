# IoT Cihaz Tanıma ve Bilinmeyen Cihaz Tespiti

Ağ trafiğinin istatistiksel parmak izlerinden IoT cihazlarını sınıflandıran ve düşük güvenli tahminleri bilinmeyen cihaz adayı olarak işaretleyen sistem.

GitHub: https://github.com/emincancebeci/iot-device-fingerprinting

**İlk kez okuyorsanız** [çalışan mimari](docs/architecture.md) bir PCAP'ın
panel kararına nasıl dönüştüğünü açıklar. [22 Aralık karşılaştırması](docs/requirements.md)
11 gereksinimi kanıtlarıyla gösterir. [F3 kabul ölçütü](docs/window-acceptance.md)
ve [N4 veri paylaşımı](docs/data-sharing.md) hâlâ açık.

## Güncel panel

21 Aralık'ta [cihaz envanteri, uyarı listesi ve grafikler](frontend/README.md)
eklendi. Bir MAC tek cihaz, her düşük güvenli pencere ayrı uyarıdır.
UTC ve güven aralıkları, tür, karar ve arama tüm görünümü birlikte süzer.
Son sekiz bitmiş analizin kayıtları SQLite veya PostgreSQL'de saklanır.
[Sentetik demoyla dene](docs/demo.md). Model ve 0,50 eşiği korundu.

### Yerel çalıştırma

Windows'ta Python ortamı, Node.js ve [yerel RF dosyası](models/README.md)
hazırsa proje kökünden `.\scripts\start-local.ps1` çalıştırın. Paneli
`http://127.0.0.1:8000/` adresinde açın. Doğrulama için [demo adımlarını](docs/demo.md)
izleyin. API anahtarını ekranda paylaşmayın. [PostgreSQL ile Compose](docs/demo.md#docker-compose-ve-postgresql)
aynı portu kullanan ayrı bir kurulum seçeneğidir.

**Projeyi devralmak veya kaldığımız yeri görmek için:** [proje ve ilerleme dosyası](docs/PROJECT_STATUS.md). Agent çalışma kuralları: [AGENTS.md](AGENTS.md).

## Nihai test sonucu

25 Eylül 2016 kaydında kalibre Random Forest (22 özellik, eşik 0,50) ile
11.465 bilinen ve 1.372 bilinmeyen pencere değerlendirildi. Bilinenlerde
ret öncesi **Macro-F1 %93,55**, bilinmeyenlerde **F1 %95,63**, bilinen
yanlış ret oranı **%0,74** oldu. Tek pencere model gecikmesi medyan 17,23 ms,
p95 19,94 ms ölçüldü. Dosya okuma ve özellik üretimi ayrı ölçüldü.

Ret öncesi 728 hatanın 703'ü iki Belkin sınıfı arasındaydı. Doğrulamada sorun
yaratan yoğun Echo pencereleri testte görülmedi. [Nihai rapor](docs/final-evaluation.md)
sınıf sonuçlarını, sınırlılıkları ve ölçüm yöntemini içerir.

## Sonraki iki günde ne değişti?

Aynı model ve eşikle 26 ve 27 Eylül kayıtlarında 25.652 ek pencere puanlandı.
Bilinen Macro-F1 sırasıyla **%88,63** ve **%71,64**, bilinmeyen F1 **%83,53**
ve **%65,00** oldu. 27 Eylül'de bilinen pencerelerin **%12,31'i** reddedildi.
Yanlış retlerin %97,09'u Samsung SmartCam ve Belkin hareket sensöründe
toplandı. [İki günlük ek değerlendirme](docs/temporal-check.md) sınıf
hatalarını, model gecikmesini ve ölçümün sınırlarını gösteriyor.

## 13 günlük eğitim ve doğrulama

[Çok günlük deneyde](docs/thirteen-day.md) RF ve XGBoost 145.137 pencereyle
eğitildi. 11 Ekim'in ikinci doğrulama yarısında RF'nin ret öncesi Macro-F1'i
gözlenen yedi sınıfta %91,45, sabit sekiz sınıfta %80,02 oldu. SmartCam'in
720 penceresi doğru kabul edildi. Belkin hataları sürdü. Withings ve TP-Link
örnekleri yoktu. İlk yarıda seçim hedefini geçen aday çıkmadı. Yerel panel
aynı kaldı ve yeni bağımsız test kapalı tutuldu.

## Ocak ve Şubat 2017'de aynı modeller

[İki aylık değerlendirmede](docs/iotraffic-2017.md) 13 günlük RF ve
XGBoost 308.354 yeni pencerede sabit ayarlarla çalıştırıldı. Ocak'ta
beş dakikalık geçmiş kuralı RF'nin kabul ettiği Belkin karışmalarını
20.039'dan 8.775'e indirdi. Şubat'ta Belkin örneği yoktu. RF'nin
bilinmeyen F1'i sırasıyla %71,86 ve %76,04 oldu. Yoğun Echo trafiğinde
199 pencerenin yalnızca ikisini doğru kabul etti. Panel değişmedi.

## 43 günlük geliştirme deneyi

[Doğrulamada](reports/extended-development-v1.json) ek eğitimle RF'nin
yoğun Echo doğru kabulü 202 pencerede 12'den 34'e çıktı. Bilinmeyen F1
%94,63'ten %71,85'e düştü. Panel aynı kaldı. [Yerel demo ve Compose](docs/demo.md)
ile tek adreste çalıştırılabilir.

[Kalibrasyon ve eşik karşılaştırmasında](docs/rejection-transfer.md)
önceki doğrulama zaman sırasıyla ikiye ayrıldı. Seçilen 13 günlük RF'nin
sonraki bölümde bilinmeyen F1'i %94,19 oldu. Dropcam yanlış reddi %6,39
ile sınırı aştı. İki RF'li kural ve kısa geçmiş ayrı doğrulama bekliyor.

## İlk model sonucu

Random Forest ilk kez eğitildi: 8 bilinen cihaz/model sınıfı, 10 sayısal özellik; 23 Eylül'de 11.455 eğitim ve 24 Eylül'de 11.450 doğrulama penceresi. **Doğrulama Macro-F1: %89,56; doğruluk: %89,72.** Bu bir test sonucu değildir. Bu ilk deneyde 25 Eylül dosyası kullanılmadı, bilinmeyen cihaz başarısı ölçülmedi.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/train-baseline.py
```

[Deney ayarları](configs/baseline.json), [deney protokolü](docs/experiment-protocol.md) ve [ayrıntılı sonuçlar](reports/rf-baseline-v1.json) depoda. Model yerelde `models/rf-baseline-v1.joblib` olarak kaydedilir. Güncel doğrulanmış özellik CSV'leri önce üretilmiş olmalıdır; özetleri değişmiş dosyalar eğitimde reddedilir.

## XGBoost karşılaştırması

Aynı 11.455 eğitim ve 11.450 doğrulama penceresi, aynı 10 özellik ve aynı sınıflarla XGBoost da eğitildi. Doğrulama Macro-F1: **RF %89,56; XGBoost %89,60**. Fark yalnızca 0,04 yüzde puanı; tek gün/tek yapılandırmayla belirgin üstünlük iddiası yapılmaz. Bu ilk karşılaştırmada iki model için de nihai test kapalıydı.

```powershell
.\.venv\Scripts\python.exe scripts/train-baseline.py --config configs/xgboost-baseline.json
.\.venv\Scripts\python.exe scripts/compare-models.py reports/rf-baseline-v1.json reports/xgb-baseline-v1.json --csv reports/baseline-model-comparison.csv
```

[XGBoost ayarları](configs/xgboost-baseline.json), [raporu](reports/xgb-baseline-v1.json) ve [karşılaştırma CSV'si](reports/baseline-model-comparison.csv) depoda. Karşılaştırma komutu, veri özetleri, filtreler, sınıflar, özellikler ve ortak paket sürümleri farklıysa işlemi reddeder.

## İlk doğrulama deneyleri

Üç günlük veri edinme, cihaz eşleme ve bağımsız özellik doğrulaması tamamlandı. 24 Eylül'deki kapalı küme karşılaştırmasında 22 özellikli v5 ile bilinen Macro-F1 RF'de %90,95, XGBoost'ta %91,15 oldu. 26 özellikli DNS/hedef v6 deneyi toplam başarıyı artırmadı. Eski çıktılar, [özellik karşılaştırmaları](reports/dns-target-ablation-v1.json) ve [deney kuralları](docs/experiment-protocol.md) korundu.

İlk açık-küme ve ardından ayrı temperature kalibrasyonu denendi. Yeni 18 saat fit / 6 saat bilinen kalibrasyonu düzeninde **RF-temperature (T≈1,203, eşik 0,50)** ilk doğrulama yarısında geçici aday seçildi. Sonraki yarıda iki bilinmeyen sınıfın macro recall'ı **%96,89**, precision **%70,51**, F1 **%81,97**; global yanlış ret **%4,38**, ancak Echo sınıfında **%30,88** ile sınıf bazlı %5 bütçe başarısız. Aynı yeni RF ağırlıklarında ham kontrolün global reti %3,98; önceki v1'e farkın tamamı kalibrasyon değildir, fit/ret kuralı da değişti. Kalibrasyon bilinen skor ölçülerini iyileştirdi ama Echo sorununu çözmedi. [Yeni rapor](reports/calibration-v1.json), [geçici karar](reports/calibration-v1-decision.json) ve [önceki v1](reports/open-set-v1.json) korunuyor. Sonraki yarı daha önce geliştirmede kullanıldı; bağımsız/nihai test değildir. Eşik yeniden ayarlanmadı, karar dondurulmadı. Bu deney aşamasında **30 test** geçti. Nihai karar daha sonra [ayrı bir dosyada](configs/final-test-v1.json) donduruldu.

### Yerel PCAP tahmin demosu

[analyze-capture.py](scripts/analyze-capture.py), Ethernet PCAP/PCAPNG kaydındaki
unicast adreslerini cihaz listesi olmadan 60 saniyelik pencerelere ayırır.
Kayıtlı, yerel RF-temperature paketi gerekir; komut model eğitmez.

```powershell
.\.venv\Scripts\python.exe scripts/analyze-capture.py .\ornek.pcap --output .\data\interim\analiz.json
```

`--output` verilmezse JSON standart çıktıya yazılır; mevcut dosyanın üzerine
yazılmaz. İlk/son çıkarılan zaman pencereleri `boundary_window`, içteki beşten
az paketli pencereler `insufficient_data` olarak gösterilir; bunlar model
tarafından puanlanmaz. Diğerlerinde `known` veya `unknown_candidate` döner.
Karar pencere düzeyinde ve geçicidir; skor kesinlik garantisi, bilinmeyen
kararı da saldırı uyarısı değildir. MAC ve zaman yalnız çıktı metaverisidir.
Bu komut tek başına nihai test için kullanılmaz. Aynı akışı HTTP üzerinden
denemek için [yerel FastAPI çalıştırma ve yükleme örneği](backend/README.md).

İlk küçük Python okuyucusu [inspect-pcap.py](scripts/inspect-pcap.py), varsayılan olarak ilk 1.000 paketin kaynak/hedef MAC sayılarını gösterir ve resmî listedeki cihaz adlarıyla eşleştirir. Bu adlar gerçek veri etiketleridir; model tahmini değildir.

## İlk okuyucuyu çalıştırma

Bu çalışma kopyasında Python 3.14.2 ile `.venv` oluşturuldu; Scapy 2.8.0 kuruldu. Windows'ta proje kökünden:

```powershell
.\.venv\Scripts\python.exe scripts\inspect-pcap.py data\raw\16-09-23\16-09-23.pcap
```

Örnek boyutunu değiştirmek için `--limit 100` eklenebilir. Program dosyayı paket paket okur; bütünüyle belleğe yüklemez. Gönderilen/alınan sayıları yalnızca okunan örneğe aittir; farklı MAC sayısı fiziksel cihaz sayısı değildir.

Dosyanın tamamından MAC başına sayıları ve ilk/son görülme zamanlarını
çıkarabilirsiniz. Okuyucu mevcut CSV'nin üzerine yazar. Bu ve sonraki
örneklerde `data/interim/` altında kullanılmayan çıktı adları seçin.

```powershell
.\.venv\Scripts\python.exe scripts\inspect-pcap.py data\raw\16-09-23\16-09-23.pcap --all --csv data\interim\ornek-cihazlar.csv
```

`--all` ve `--limit` birlikte kullanılamaz. Zamanlar UTC olarak yazılır; paketler sırasızsa da en küçük/en büyük zaman alınır. Gönderilen/alınan sayılar ayrı tutulur; aynı paket kaynak ve hedefin iki ayrı satırına katkıda bulunabilir. CSV tüm görülen MAC adreslerini içerir; her satır hedef IoT sınıfı değildir.

İlk tam tarama: 947.072 paket, 61 MAC, resmî listeyle eşleşen 22 MAC. Ethernet II ve IEEE 802.3 başlıkları birlikte sayılır. [CSV envanteri](reports/16-09-23-devices.csv) ve [sonuç notları](reports/README.md) depoda bulunur.

CSV ayrıca aktif pencere sayısını ve en az 5/10/20 paket içeren pencere sayılarını verir. Pencereler varsayılan olarak 60 saniyedir ve Unix zamanına hizalanır: başlangıç dahil, bitiş hariç. `--window-seconds 120` ile genişlik değiştirilebilir. Aynı MAC için bir paket tek pencerede bir kez sayılır; kaynak ve hedef aynıysa çift sayılmaz. `capture_span_windows`, kaydın ilk ve son görülen zamanları arasındaki toplam pencere sayısıdır. Bunlar veri yoğunluğu incelemesidir; ilk model için minimum 5 paket ayrıca sabitlendi.

23–25 Eylül kayıtları üzerinde toplam 2.283.957 paket incelendi; sekiz başlangıç adayının üçünde de yoğun trafik taşıdığı doğrulandı. [Günler arası karşılaştırma](reports/device-window-comparison.csv), [analiz ve tekrar üretme komutu](reports/README.md) depoda. Bu inceleme model başarısını ölçmez.

## İlk pencere özellikleri

```powershell
.\.venv\Scripts\python.exe scripts/inspect-pcap.py data/raw/16-09-23/16-09-23.pcap --all --features-csv data/interim/ornek-ozellikler.csv
.\.venv\Scripts\python.exe scripts/validate-features.py data/raw/16-09-23/16-09-23.pcap data/interim/ornek-ozellikler.csv data/interim/ornek-cihazlar.csv
```

Bu örnek yalnız 23 Eylül eğitim kaydını ve başlangıç şemasını kullanır. Özellik dışa aktarımı `--all` gerektirir. Her satır resmî listede bulunan bir MAC'in aktif zaman penceresidir. Boş pencereler üretilmez ve henüz minimum paket filtresi uygulanmaz. Telefon ve gateway dahil bütün eşleşen MAC'ler korunur. Eğitim komutu yalnızca yapılandırmadaki sekiz sınıfı seçer.

İlk sayısal özellikler `packet_count`, `captured_bytes`, `mean_packet_bytes`. Bayt miktarı Ethernet başlığı dahil dosyada yakalanan çerçeve uzunluğudur; belirtilen wire length veya yalnızca payload uzunluğu değildir. Ortalama, aynı pencerenin bayt toplamı / paket sayısıdır. Kaynak ve hedefi aynı olan paket aynı MAC için tek sayılır; doğrudan MAC'e yönelmemiş multicast paketleri cihaza dağıtılmaz.

Yön özellikleri: `sent_packets`, `received_packets`, `sent_bytes`, `received_bytes`. Gönderim, cihaz MAC'inin kaynakta; alım, hedefte bulunmasıdır. Kaynak ve hedef aynı MAC ise yönlerin ikisine de katkı yapar; buna rağmen `packet_count` ve `captured_bytes` tek sayılır. Dolayısıyla yönlerin toplamı her durumda benzersiz paket/bayt toplamına eşit olmak zorunda değildir. Tek yönlü pencerenin diğer yön sütunları sıfırdır. Ham başlık doğrulayıcısı yönleri de pencere bazında ve mevcut envanter toplamlarıyla kontrol eder.

Boyut dağılımı özellikleri: `min_packet_bytes`, `max_packet_bytes`, `std_packet_bytes`. Hepsi yakalanan çerçeve uzunluğuna dayanır. Standart sapma, pencerenin tüm paketleri için hesaplanır (`ddof=0`); tek paketli veya bütün boyutları eşit bir pencerede sıfırdır. Hesaplama, paketleri bellekte listelemek yerine tamsayı boyut/kare toplamlarını kullanır. Ham başlık doğrulayıcısı bunu ayrı boyut histogramlarından kontrol eder. Toplam 10 sayısal özellik vardır.

`capture_id`, `mac`, `device_label`, `window_start_utc` ve `window_seconds` metaveridir, model girdisi değildir. Pencereler dosya sınırlarında kısmen gözlenmiş olabilir. İlk eğitimdeki seçim ve filtreleme kuralları deney yapılandırmasında sabittir. Üç günlük toplam 59.733 satırın ham paketlerle karşılaştırması [doğrulama özetinde](reports/window-feature-validation.json). Tablolar yerelde `data/processed/` altında tutulur.

Cihaz listesi varsayılan olarak `data/metadata/List_Of_Devices.txt` konumundan okunur; indirme yardımcısının `-IncludeDeviceList` seçeneği bu dosyayı getirir. Başka liste için `--device-list DOSYA_YOLU` kullanılabilir. Broadcast/multicast adresleri ayrı gösterilir; listede bulunmayan tekil adresler `Unlisted` olur. `Unlisted`, modelin bilinmeyen cihaz kararı değildir. Eşleşenler arasında gateway ve IoT dışındaki cihazlar da olabilir.

İlk 1.000 paket üzerinde doğrulanan sonuç: 36 MAC adresi, listede eşleşen 14 MAC, 21 multicast ve 1 broadcast adresi. İsim eşlemesi, aynı cihazın ikinci MAC adresini taşıyan isimsiz devam satırlarını da destekler.

Yeni bir çalışma kopyasında önce Python sanal ortamı oluşturup bağımlılıkları yükle:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Scapy, Windows'ta libpcap sağlayıcısı bulunmadığına ilişkin uyarı verebilir. Bu ortamda dosyadan okuma buna rağmen doğrulandı; bu adım canlı yakalama kullanmaz. Okuyucu seçimi için [Scapy belgeleri](https://scapy.readthedocs.io/en/stable/api/scapy.utils.html) esas alındı. scikit-learn ve XGBoost eğitimleri bu Python ortamında doğrulandı.

## Uygulamanın akışı

PCAP yükleme → cihaz başına 60 saniyelik pencereler → 22 özellik →
kayıtlı Random Forest → kalibrasyon ve 0,50 eşiği → SQLite veya PostgreSQL →
web paneli. XGBoost araştırma karşılaştırmalarında kullanılır.

## Proje yapısı

| Konum | Amaç |
| --- | --- |
| [backend/](backend/) | FastAPI, veritabanı erişimi ve analiz işçisi |
| [frontend/](frontend/) | React/Vite paneli |
| [ml/](ml/) | Gelecekteki kod düzeni için iskelet |
| [configs/](configs/) | Özellik, eğitim ve deney yapılandırmaları |
| [data/](data/) | Yerel ham veri, ara çıktılar ve veri kaynağı metaverisi |
| [models/](models/) | Eğitilmiş model ve özellik şeması çıktıları |
| [reports/](reports/) | Deney metrikleri ve şekilleri |
| [tests/](tests/) | Anlamlı birim ve entegrasyon kontrolleri |
| [scripts/](scripts/) | Veri edinme, özellik çıkarımı, eğitim, ölçüm ve panelde kullanılan tahmin kodu |
| [docs/](docs/) | Mimari, deney protokolü, plan ve kurulum notları |

## İlk veri edinme ve geliştirme

1. [İlk gün kontrol listesi](docs/day-01.md) ile ilerle.
2. [Veri seti rehberindeki](docs/dataset.md) ilk günlük PCAP arşivini indir.
3. [GitHub rehberi](docs/github.md) ile uzak depoyu bağla.

İndirme seçeneklerini ağ bağlantısı kurmadan görmek için proje kökünde PowerShell ile:

```powershell
.\scripts\download-unsw.ps1 -ListOnly
```

İlk günlük arşivi ve resmî cihaz listesini indirmek için:

```powershell
.\scripts\download-unsw.ps1 -IncludeDeviceList
```

Bu komut yaklaşık 263 MB sıkıştırılmış PCAP verisi indirir. Bu çalışma kopyasında ilk indirme tamamlanmıştır; aynı boyuttaki mevcut arşiv tekrar indirilmez. Arşiv açıldıktan sonraki boyut ayrıca disk alanı gerektirir.

## Bilimsel kurallar

- İlk hedef etiket, veri setindeki cihaz/model adıdır. İşlevsel türlere geçiş ayrıca belgelenmiş bir eşleme gerektirir.
- Eğitim, doğrulama ve test ayrı günlerde yapıldı. 25 Eylül ölçümü tekrarlanmaz. 25–27 Eylül model, özellik veya eşik seçiminde kullanılmaz.
- Ham MAC/IP adresleri, dosya kimliği, mutlak zaman ve gerçek etiketler model girdisine girmez.
- Bilinmeyen cihaz sınıfları eğitimden çıkarılır. Seçim ve test için ayrılan bilinmeyen türler farklıdır.
- Bilinmeyen etiketi, cihazın saldırgan olduğunun kanıtı değildir.
- İlk deneyin bilinen sınıflarda test Macro-F1 hedefi %85'ti. [25 Eylül ölçümünde](docs/final-evaluation.md) ret öncesi %93,55 elde edildi. Bu hedefin aşılması sınıf başına yanlış ret sınırının başka günlerde de sağlanacağını garanti etmez.

## Veri ve gizli bilgiler

Ham PCAP'ler, pencere özellik tabloları, modeller, yerel ayarlar ve kimlik
bilgileri içeren belgeler Git dışında tutulur. Deney raporları ve MAC
adresleri içeren dört eski CSV depoda izleniyor. Paylaşım kapsamı
netleşene kadar bu CSV'leri yeniden dağıtmayın. Örneklerde sentetik
trafik ve adres içermeyen toplu sonuçlar kullanın.
[N4 kaynak ve paylaşım kaydı](docs/data-sharing.md) veri sürümlerini,
atıfları, saklamayı ve açık konuları listeler.

## Belgeler

- [Mimari kararlar](docs/architecture.md)
- [Güncel gereksinimler ve doğrulama kanıtları](docs/requirements.md)
- [20 Aralık teknik incelemesi ve hesap örnekleri](docs/project-review.md)
- [Deney protokolü](docs/experiment-protocol.md)
- [Veri kaynağı ve indirme](docs/dataset.md)

Kaynak kodun lisans seçimi henüz yapılmamıştır; veri setinin kullanım koşulları kaynak kodundan ayrıdır.
