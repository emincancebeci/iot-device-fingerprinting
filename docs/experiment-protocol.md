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
Komut yeni ayar/manifest/özellik çıktıları mevcutsa durur; mevcut sonuçları silmeden
aynı adlarla tekrar üretim yapılmamalıdır. Model eğitim komutları doğrudan çağrılırsa
aynı deneyin model/raporunu yeniden yazar. Yeni karşılaştırma kayıtları:
[ham doğrulama](../reports/timing-feature-validation.json),
[iki model](../reports/timing-model-comparison.csv),
[başlangıca göre farklar](../reports/timing-ablation-v1.json).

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
