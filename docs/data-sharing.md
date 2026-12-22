# N4 · Veri kaynakları, akademik kullanım ve paylaşım

22 Aralık 2026 · İncelenen uygulama ve dosya listesi [a946ab8](https://github.com/emincancebeci/iot-device-fingerprinting/tree/a946ab8e918150f17dee082950abbddc660c5a9f)

**Paylaşım kapsamı.** Yöntemi, kaynak bağlantılarını, [sentetik örneği](demo.md)
ve adres içermeyen toplu sonuçları paylaşıyoruz. Projede veri setlerinin
kullanımı akademik araştırma ve yöntemlerin örneklenmesiyle sınırlı.
Aşağıdaki tabloda sağlayıcıların açıklamaları ve projenin paylaşım
kararları ayrı sütunlarda yer alıyor.

**Açık konu.** Dört eski CSV kaynak ağdaki adresleri içeriyor ve Git'te
izleniyor. Bunların yeniden dağıtım kapsamı teyit edilmedi. Bu nedenle
**N4 kısmen karşılanıyor**. Burada kayıtlı değerlendirme bir hukuki
uygunluk onayı vermiyor.

## Hangi kayıt hangi çalışmada kullanıldı?

| Kaynak ve sürüm | Kullanım ve yerel kanıt | Sağlayıcının beyanı | Projenin paylaşım kararı |
| --- | --- | --- | --- |
| [UNSW IoT Traffic Traces](https://iotanalytics.unsw.edu.au/iottraces.html) · TMC günlük arşivleri ve resmî cihaz listesi | [23–25 Eylül 2016](../data/metadata/unsw-downloads.json) ilk deney, [26–27 Eylül](temporal-check.md) ek kontrol. [13 günlük eğitim](thirteen-day.md) 23 Eylül ve 28 Eylül–9 Ekim, kalibrasyon ve doğrulama 10–11 Ekim. | Sayfada MIT-0 başlığı var. [Lisans metni](https://spdx.org/licenses/MIT-0.html) yazılım ve ilişkili belgeleri tarif ediyor. İncelenen açıklama PCAP, cihaz listesi ve bunlardan türetilmiş adresli tabloları ayrı ayrı saymıyor. | Makaleye atıf ver, arşive bağlantı kullan. Ham dosya, cihaz listesi ve yeni adresli dışa aktarımlar yerelde kalır. Eski CSV'ler için aşağıdaki karar açık. |
| [UNSW-IoTraffic, Dryad](https://datadryad.org/dataset/doi:10.5061/dryad.w0vt4b94b) · 29 Ağustos 2025 sürümü, `pcaps.zip`, dosya 4322593 | [Arşiv özeti ve 27 kayıt](../configs/iotraffic-2017-v1.json). [43 günlük geliştirme](../configs/extended-development-v1.json) önceki 13 güne bu arşivden 15 Ekim–13 Kasım 2016'yı ekler. 14 Kasım–31 Aralık kalibrasyon ve kontrol, [Ocak–Şubat 2017](iotraffic-2017.md) ayrı ölçüm. | [Dryad yeniden kullanım rehberi](https://datadryad.org/help/guides/reuse) veri setlerini CC0 kapsamında sunar. Yeniden kullanım, değiştirme ve paylaşım mümkündür. Dryad akademik atıf önerir. [CC0](https://creativecommons.org/publicdomain/zero/1.0/) üçüncü kişilerin mahremiyet haklarını ortadan kaldırmaz. | Veri DOI'sini ve açıklayıcı yayını belirt. Tam başlık ve içerik barındırabilen kayıtlar yerine kaynağı ve toplu ölçümleri paylaş. CC0'ı diğer kaynağın dosyalarına veya karma eğitimden çıkan ağırlıklara otomatik uygulama. |
| [YourThings · Network Evaluation](https://yourthings.info/data/) · 10 Nisan 2018, 288 parça ve cihaz–IP eşlemesi | [Parça ve eşleme özetleri](../reports/yourthings-2018-04-10-coverage.json), [sınırlı karşılaştırma](yourthings-transfer.md). Yalnız VLAN etiketsiz görünümdeki 4.468 pencere kullanıldı. IoTFinder'ın 2019 DNS kayıtları kullanılmadı. | Veri sayfası iki yayına atıf istiyor ve sorular için iletişim yolu sunuyor. İncelenen sayfada ham PCAP, eşleme veya satır düzeyindeki türevler için açık bir yeniden dağıtım lisansı bulunamadı. [Çalışmanın tanıtımı](https://www.acsac.org/2022/program/artifacts_competition/YourThings-final.pdf) veri toplama yöntemini açıklıyor. | İki yayını da belirt. Toplu sayı ve ölçütlerle sınırlı kal. Ham veri, eşleme veya satır düzeyindeki bir çıktının dağıtımı gündeme gelirse önce sağlayıcıdan kapsamı doğrula. |

İlk kaynağın tarihleri dosya adıdır. Dryad'daki deney aralıkları UTC'dir.
İki UNSW kaynağı zaman bakımından örtüşebilir. Yeni arşivde bulunması bir
günü bağımsız örnek yapmaz. Deney rolleri [protokolde](experiment-protocol.md)
ve ilgili planlarda sabittir. Dosya özeti içerik karşılaştırması sağlar,
paylaşım izni veya anonimlik kanıtı sağlamaz.

## Çıktılar ve saklama

| Dosya veya kayıt | Neyi içeriyor? | Saklama ve paylaşım |
| --- | --- | --- |
| Ham trafik, arşivler, cihaz eşlemeleri ve yerel manifestler | İçerik, ağ adresleri, dosya adı ve zaman bulunabilir. | `data/raw/` ve yerel metaveri Git dışında tutulur. Kaynak adresi, sürüm ve doğrulama özeti yeterlidir. |
| Pencere CSV'leri, NPZ tabloları, ayrıntılı tahmin JSON'u | Model girdisinden dışlansa da MAC, etiket, saat veya cihaz dosyasına geri bağlanabilen satırlar bulunabilir. | `data/processed/` veya `data/interim/` altında yerel tut. Özellik tanımını ve kimliksiz örnek hesabını göster. |
| Joblib ve UBJ ağırlıkları | Bir veya birden çok kaynaktan öğrenilmiş model, sınıf sırası ve ayarlar. | `models/` yerel kalır. [Panel kararında](../reports/calibration-v1-decision.json) sürüm ve SHA-256 yer alır. Yeni bir dağıtım kararı verilmedi. |
| Deney planları, doğrulama özetleri ve metrikler | Sayımlar, sınıf adları, dönemler, dosya özetleri ve karışıklık matrisleri. | Akademik raporda gün, sınıf kapsamı, payda ve atıfla kullan. Dosya adları ve küçük gruplar da dâhil, her yeni raporu ayrıca gözden geçir. |
| Kullanıcının panel yüklemesi | Analiz başına MAC, UTC, skor, sınıf, cihaz ve uyarı kayıtları. | Normal iş akışında geçici PCAP temizlenir. [SQLite veya PostgreSQL](../backend/app/analysis_store.py) son sekiz bitmiş işi, hatalı işler dâhil, birlikte tutar. Dokuzuncu bitişte en eski iş ve bağlı satırlar kaldırılır. Takvim süresine bağlı silme yoktur. |
| Ekran görüntüleri ve yerel ayarlar | Gerçek analizlerde adres, analiz kimliği veya erişim bilgisi bulunabilir. | [Sentetik örnek üreticisini](../scripts/verify_demo.py) kullan. Token, parola, `.env`, veritabanı ve özel belgeleri yayımlama. |

Yerel araştırma dosyalarında otomatik bir saklama süresi tanımlı değil.
Deneylerin yeniden üretimi için hangi kopyaların ve yedeklerin gerekli
olduğu ayrıca gözden geçirilmeli. İnceleme sırasında eski kayıtlar
silinmedi. Panelin sekiz iş sınırı araştırma arşivlerine,
haricî JSON kopyalarına veya yedeklere uygulanmaz.

## Mevcut Git kayıtlarında adresler

İzlenen raporlardaki MAC sütunları ve satır sayıları kontrol edildi.
Bu dosyalar kaynak veri setinden türetilmiş eski envanterlerdir.

| `reports/` altındaki dosya | Veri satırı | Adrese bağlı alanlar |
| --- | ---: | --- |
| `16-09-23-devices.csv` | 61 | Tür veya adres türü, ilk ve son UTC, trafik ve pencere sayıları |
| `16-09-24-devices.csv` | 49 | Aynı alanlar |
| `16-09-25-devices.csv` | 50 | Aynı alanlar |
| `device-window-comparison.csv` | 22 | Cihaz adı ve üç günün pencere sayıları |

61 + 49 + 50 + 22 = **182 satır**, tekrarlananlar birleştirildiğinde
**66 farklı MAC değeri** var. Yayın ve grup adresleri de sayılabildiğinden
bu sayı fiziksel cihaz sayısı olarak yorumlanamaz. Aşağıdaki salt okunur
kontrol adresleri yazdırmaz, PCAP veya model açmaz.

~~~powershell
$names = '16-09-23-devices.csv','16-09-24-devices.csv','16-09-25-devices.csv','device-window-comparison.csv'
$rows = foreach ($name in $names) { Import-Csv -LiteralPath (Join-Path 'reports' $name) }
$rows.Count
($rows.mac | Sort-Object -Unique).Count
~~~

**Karar için soru.** UNSW günlük kayıtlarından üretilen MAC, zaman ve
cihaz bazlı sayımları içeren bu dört CSV'nin açık depoda dağıtımı hangi
koşullara tabi? Sağlayıcıdan kapsam teyidi veya geçerli bir izin kaydı
bulunursa bağlantısı, tarihi ve kapsadığı dosyalar buraya eklenmeli.
Teyit alınana kadar yalnızca adres içermeyen özetleri paylaşın. Mevcut
kopyalar için ayrıca karar gerekiyor. `.gitignore` önceden izlenen
dosyaları ve Git geçmişini değiştirmez.

## Erişim ve atıf

[FastAPI](../backend/app/main.py) yükleme, durum, sonuç, cihaz ve uyarı
işlemlerinde ortak Bearer token ister. Paketli kurulumdaki `/api` öneki de
aynı denetimi kullanır. Panelin statik dosyaları, `/docs`, `/redoc` ve
`/openapi.json` bu denetimin dışındadır. Anahtar ortak erişim sağlar.
Kullanıcı başına veri ayrımı veya rol yönetimi yoktur. Tarayıcıda kalıcı
saklanmaz. [Windows başlatıcısı](../scripts/start-local.ps1) gerekirse
anahtarı `data/interim/` içinde yerel bir dosyaya yazar.

Akademik raporda kullanılan kaynağa göre şu kayıtları ekleyin.

1. A. Sivanathan ve diğerleri, [Classifying IoT Devices in Smart Environments Using Network Traffic Characteristics](https://doi.org/10.1109/TMC.2018.2866249), IEEE Transactions on Mobile Computing, 18(8), 1745–1759. [Veri sayfası](https://iotanalytics.unsw.edu.au/iottraces.html) 2018 adını kullanır, [dergi sayısı](https://www2.ee.unsw.edu.au/~vijay/publications.html) Ağustos 2019 tarihlidir.
2. S. Wannigama, A. Sivanathan ve H. Habibi Gharakheili, [UNSW IoT traffic data with packets, flows, and protocols](https://doi.org/10.5061/dryad.w0vt4b94b), Dryad, 2025. Aynı yazarların [UNSW-IoTraffic veri açıklaması](https://doi.org/10.1109/IEEEDATA.2025.3602010), IEEE Data Descriptions, 2025.
3. O. Alrawi, C. Lever, M. Antonakakis ve F. Monrose, [SoK: Security Evaluation of Home-Based IoT Deployments](https://doi.org/10.1109/SP.2019.00013), IEEE S&P, 2019.
4. R. Perdisci, T. Papastergiou, O. Alrawi ve M. Antonakakis, [IoTFinder: Efficient Large-Scale Identification of IoT Devices via Passive DNS Traffic Analysis](https://doi.org/10.1109/EuroSP48549.2020.00037), IEEE EuroS&P, 2020.
