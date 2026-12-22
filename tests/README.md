# Doğrulama planı

## Testlerin kapsadığı temel davranışlar

- Sınır zamanındaki paket doğru pencereye yerleşir.
- Cihaz yönü doğru belirlenir; hedef cihaz kimlikleri özelliklere sızmaz.
- Küçük, elle hesaplanmış paket örneğinin özellikleri beklenen değerlerle eşleşir.
- Eğitim ve test gün/pencere kimlikleri kesişmez.
- Eğitim ve servis aynı özellik şemasını üretir.
- Yetersiz veri, bilinmeyen cihaz ve başarısız analiz ayrı durumlardır.
- Yetkisiz API isteği reddedilir; geçersiz dosya analizi kontrollü başarısız olur.

[test_inspect_pcap.py](test_inspect_pcap.py), 60 saniyelik pencere sınırını, IEEE 802.3 paketlerini ve kaynak/hedefi aynı olan paketin tek sayılmasını küçük bir PCAP ile kontrol eder.

[test_window_features.py](test_window_features.py), elle hesaplanmış paket/bayt/ortalama değerlerini, yakalanan uzunluk–wire length ayrımını, etiket dışı adreslerin dışlanmasını, çıktı korumasını ve ham paket doğrulayıcısının bozuk özellikleri reddetmesini kontrol eder.

Aynı test, yön başına paket/bayt sayılarını tek yönlü, çift yönlü ve kaynak/hedef MAC'i aynı olan pencerelerde denetler; yönleri ters çevrilmiş CSV'nin doğrulamadan geçmediğini kontrol eder.

Boyut dağılımı için tek paket, iki eşit boyut ve 16/19 baytlık farklı boyutlar kontrol edilir. Popülasyon standart sapması beklenen sayılarla karşılaştırılır; yanlış sapma, NaN ve sonsuz değerlerin reddi de sınanır.

[test_training_data.py](test_training_data.py), metaverinin model matrisine girmediğini, yalnızca bilinen sınıfların seçildiğini, sınır pencerelerinin çıkarıldığını ve çakışan/tekrar pencerelerin reddedildiğini sınar. Test rolünün yüklenmesi ve özellik listesine MAC eklenmesi de reddedilir.

[test_model_helpers.py](test_model_helpers.py), RF'nin metin etiketlerini korumasını ve XGBoost sayısal kodlarının doğru cihaz adlarına dönmesini kontrol eder. Karşılaştırma komutunun farklı veri veya özellik listelerini reddetmesi de sınanır.

[test_timing_features.py](test_timing_features.py), sırasız/eşit ve hassas zaman
damgalarını, tek paketi, pencere sınırlarını ve bağımsız zamanlama doğrulayıcısının
NaN/yanlış sayısal değerleri reddini sınar.

[test_protocol_features.py](test_protocol_features.py), elle hesaplanan protokol
oranlarını, aynı MAC'in çift sayılmamasını, VLAN/LLC-SNAP, IPv4 fragmentleri,
iç tünel yerine dış protokolün kullanımını ve eksik/geçersiz IPv4 başlıklarını
kontrol eder. Ham byte okuyucusuyla çapraz kontrol, toplamı değişmeden bozulmuş
oranların reddi, 22 sütunluk yükleyicide kimlik dışlama ve mevcut çıktıların
üzerine yazılmadan durma davranışı da sınanır.

[API testleri](test_analysis_api.py) yükleme, erişim, hata durumları ve
yarım işlerin yeniden açılışını denetler. [N4](../docs/data-sharing.md) için
paketli panelde hem `/analyses` hem `/api/analyses` yolunda yükleme, durum,
sonuç, cihazlar ve uyarılar eksik ve geçersiz token ile 401 dönmelidir.
Geçerli token ile aynı işin iki yoldan da okunabildiği kontrol edilir.
[Kayıt testleri](test_analysis_store.py)
cihaz ve uyarı kayıtları, kuyruk sınırı ve eski işlerin temizlenmesini
SQLite ile sınar. PostgreSQL testleri için ayrı bir test veritabanının
bağlantısını `IOT_TEST_POSTGRES_DSN` olarak tanımlayın. Bu değer yoksa
PostgreSQL kontrolleri atlanır. [Gerçek modelle Compose provası](../docs/demo.md)
ayrı çalışır.

[test_dns_target_features.py](test_dns_target_features.py), elle hesaplanan
hedef/port/sorgu/ad sayılarını, gelen-giden ayrımını, aynı MAC'i, pencere sınırını,
tekrarlı ve farklı harf büyüklüğündeki adları ve çok sorulu paketleri kontrol eder.
IPv4 fragment/truncated başlık, VLAN/LLC-SNAP, kapsam dışı IPv6/TCP DNS/mDNS,
eksik/sıkıştırılmış DNS soruları, hatalı CSV sayıları, 26 sütunluk kimliksiz
yükleyici ve çıktı/test erişim korumaları da sınanır.

[test_open_set.py](test_open_set.py), RF/XGB olasılık sütunlarının gerçek sınıf
sırası/kodlayıcıyla eşlenmesini, eşit skorda kabulü, elle hesaplanmış ret bütçesi
ve precision/recall/F1'i, daha düşük eşikle eşitlik bozmayı ve aşırı güvenli
bilinmeyenlerin yakalanamamasını sınar. Ret sonrası bütün örneklerin sistem
matrisinde kaldığı kontrol edilir. Bilinmeyen doğrulama grubunun yalnızca
validation rolünde yüklenebilmesi, test sınıf/gün grubunun reddi, metaverinin
model matrisine girmemesi ve mevcut sonuçların korunması da sınanır.

[test_probability_calibration.py](test_probability_calibration.py), T=1'de
kimliği, elle hesaplanabilen T=2 dönüşümünü, sınıf argmax'ının korunmasını,
NLL/Brier/ECE formüllerini ve bilinen etiketli likelihood fit'ini sınar. Sınıf
sırası, geçersiz skor/T, kronolojik kesim sınırı ve sınıf desteği kontrol edilir.
Global bütçenin bir sınıfın tamamen reddedilmesini gizleyebileceği örnekle sınıf
bazlı bütçe doğrulanır; mevcut modelin üzerine yazılmadan durma da sınanır.

[test_rehearse_evaluation.py](test_rehearse_evaluation.py) yerel model ve ham
veri gerektirmeden önerinin karar ve raporla tutarlılığını, test yolu engelini,
olasılık sırasını ve temperature dönüşümünü sınar. Yapay saatle 1 ve 3 ms
süren iki çağrının medyanı 2 ms, p95'i 2,9 ms olmalıdır. Isınma hariç tutulur.

[Nihai veri](test_final_data.py) ve [ölçüm](test_final_evaluation.py) testleri
geçici dizindeki sentetik PCAP ve tablolarda çalışır. Değişen karar, bozuk
özet, eksik sınıf, tekrar, gün çakışması ve ikinci ölçüm isteği reddedilir.
Yapay örnekte 21 doğru ret, 21 yanlış ret ve 21 yanlış kabul, bilinmeyen
F1 için 0,50 verir. Gerçek test kaydı birim testlerde kullanılmaz.

[Ek kayıtların testleri](test_temporal.py) gün ayrımını, sınıf seçimini,
217 paket sınırını ve eşik eşitliğini sentetik pencerelerle kontrol eder.
[Rapor denetimi](test_evaluation_reports.py) üç günün kayıtlı matrislerinden
F1, precision, recall ve yanlış ret oranlarını tekrar hesaplar. Ayrıca dosya
özetlerini, zaman aralıklarını ve %5 sınırını denetler. Bu kontrol için model,
PCAP ve üretilen CSV dosyaları gerekmez.

[13 günlük veri testleri](test_thirteen_data.py) kapalı günleri, yinelenen
pencereleri, ortak sınır dakikasını, eksik sınıfları ve zaman sırasını
denetler. [Ölçüt testlerinde](test_thirteen_metrics.py) elle sayılan bir
örnekte iki sınıftan F1 değerleri 4/6 ve 2/4'tür. Üçüncü sınıf yoksa sabit
sınıfların ortalaması bu toplamın üçte biri, gözlenenlerin ortalaması
yarısıdır. [Eğitim testi](test_train_thirteen.py) sentetik satırlarda
iki model ailesini kaydeder, Joblib ve UBJ olasılıklarını karşılaştırır ve
mevcut dosyaların üstüne ikinci bir yazma girişimini sınar.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
