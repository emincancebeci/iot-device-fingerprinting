# Ocak ve Şubat 2017 değerlendirmesi

17 Aralık 2026 · [Plan](../configs/iotraffic-2017-v1.json) · [Sayısal rapor](../reports/iotraffic-2017-v1.json)

**Karar** — Panel modeli değişmedi. 13 günlük RF ve XGBoost yeniden
eğitilmedi. Bu iki ayda model, eşik veya kural seçimi yapılmadı.
[Beş dakikalık geçmiş kuralı](belkin-history.md) Ocak'ta iki modelde de
kabul edilen Belkin karışmalarını azalttı. Şubat'ta iki Belkin de yoktu.
Yoğun Echo ve bilinmeyen cihazların yanlış kabulü hâlâ önemli sorunlar.

## Belkin anahtar ve hareket sensörü

Birincil ölçüt, ret sonrası gerçek anahtarı sensör veya gerçek sensörü
anahtar olarak kabul eden pencere sayısı. Ocak'ta 36.184 anahtar ve
22.751 sensör penceresi vardı. Her modelin ret kümesi kuraldan
önce ve sonra birebir aynı kaldı. Geçmiş kuralı yalnızca kabul edilen
iki Belkin etiketi arasında geçiş yaptı.

| Ocak | Kural öncesi | Geçmişle | Düzeltilen | Doğruyken bozulan | Net azalma |
| --- | ---: | ---: | ---: | ---: | ---: |
| RF | 20.039 | 8.775 | 14.218 | 2.954 | %56,21 |
| XGBoost | 19.448 | 7.256 | 14.929 | 2.737 | %62,69 |

RF'de kalan 8.775 hatanın 8.298'i anahtarı hareket sensörü sanma yönünde.
Belkin dışındaki cihazlarda da yanlış kabul edilmiş iki Belkin etiketi
arasında değişimler oldu. Ocak ve Şubat'ta sırasıyla RF'de 3 ve 2,
XGBoost'ta 1.655 ve 543 pencere etkilendi. Bunlar doğru karara dönüşmedi.

## Bilinen cihazlar

İlk üç Macro-F1 sütunu yalnız o ay gözlenen sınıfları kapsar. Son F1 sütununda
sekiz sınıf sabit tutuldu ve gözlenmeyenlere sıfır verildi. Ret sonrası
hesapta reddedilen bilinenler kendi sınıflarında kaçırılmış örnek sayıldı.

| Ay ve model | Ret öncesi | Ret sonrası | Geçmişle | Sabit 8, ret öncesi | Yanlış ret |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ocak RF | %88,94 | %88,61 | %94,18 | %77,82 | 3.623 / 143.662 (%2,52) |
| Ocak XGBoost | %89,33 | %89,34 | %95,39 | %78,16 | 373 / 143.662 (%0,26) |
| Şubat RF | %99,18 | %99,02 | %99,02 | %49,59 | 1.011 / 50.318 (%2,01) |
| Şubat XGBoost | %99,37 | %99,39 | %99,39 | %49,69 | 40 / 50.318 (%0,08) |

Ocak'ta yedi bilinen sınıf, Şubat'ta dört sınıf gözlendi. Withings
bebek monitörü hiç yoktu. Şubat'ta Smart Things ve iki Belkin de yoktu.
Şubat'taki yüksek gözlenen Macro-F1, modelin iyileştiğini göstermez.
Ocak'ta RF ile Echo'da 144 / 1.985 (%7,25), Dropcam'de 2.353 / 38.873
(%6,05) yanlış ret görüldü. İki sınıf da %5 sınırını aştı.

**Yoğun Echo** — Dakikada 217 paketin üzerine çıkan 185 Ocak ve 14 Şubat
penceresi vardı. RF bunların toplam 2'sini doğru kabul etti, 144'ünü
reddetti ve 53'ünü yanlış kabul etti. XGBoost 3 doğru kabul, 1 ret ve
195 yanlış kabul üretti. Echo'nun puanlanan pencereleri sadece beş UTC
gününe dağıldı.

## Bilinmeyen cihazlar

Bilinmeyen adayı pozitif çıktı sayıldı. Doğru ret TP, bilinenin yanlış
reddi FP ve bilinmeyenin kabulü FN. Precision ve F1 cihaz dağılımına
bağlıdır. Her alt grup aynı ayın bütün bilinen pencereleriyle hesaplandı.
Birleşik ölçüm FP'yi bir kez sayar.

| Ay ve model | Pencere | Precision | Recall | F1 | Sınıf başına ortalama recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ocak RF | 47.752 | %88,83 | %60,33 | %71,86 | %80,68 |
| Ocak XGBoost | 47.752 | %82,04 | %3,57 | %6,84 | %11,47 |
| Şubat RF | 66.622 | %97,62 | %62,27 | %76,04 | %71,60 |
| Şubat XGBoost | 66.622 | %99,41 | %10,19 | %18,49 | %11,35 |

| Grup | Ocak RF F1 | Şubat RF F1 | Ocak XGBoost F1 | Şubat XGBoost F1 |
| --- | ---: | ---: | ---: | ---: |
| Önceki doğrulama sınıfları | %79,91 | %90,08 | %24,50 | %0,17 |
| Yeni bilinmeyenler | %65,32 | %71,45 | %2,49 | %21,93 |

Önceki grupta HP Printer iki ayda da vardı. TP-Link priz yalnızca Şubat'ta
yedi pencereyle temsil edildi. Yeni grupta August Doorbell ve Philips Hue
gözlendi. Awair ve Canary için kullanılabilir örnek yoktu. RF, August
Doorbell pencerelerinin Ocak'ta %52,25'ini ve Şubat'ta %32,23'ünü reddetti.
Geçmiş işlemi öncesinde 18.554 ve 22.368 kapı zili penceresini Belkin
hareket sensörü olarak kabul etti. Gerçek bilinmeyenlere bir Belkin etiketi
yerine diğerini vermek bu hatayı çözmüyor.

## Kapsama ve gecikme

| UTC ayı | Etkin dakika (cihaz bazında) | Sınır | 5 paketin altı | Puanlanan |
| --- | ---: | ---: | ---: | ---: |
| Ocak | 195.124 | 20 | 3.690 | 191.414 |
| Şubat | 127.985 | 16 | 11.029 | 116.940 |

Kullanılabilir verisi olan her cihaz ve ayda iki yön de gözlendi. Cihaz
başına gün sayısı, gönderilen ve alınan paketler, özellik tablosu özetleri
ve model çıktı sayımları JSON raporunda. Aynı ağdaki ardışık dakikalar
bağımsız tekrarlar sayılmaz. Bu deney başka ağlara genellemeyi göstermez.

| Tek pencere | Ocak medyan / p95 | Şubat medyan / p95 |
| --- | ---: | ---: |
| RF | 6,93 / 7,79 ms | 6,91 / 8,33 ms |
| XGBoost | 0,29 / 0,33 ms | 0,29 / 0,42 ms |

## Kayıtların hazırlanması

[Ölçüm planı](../configs/iotraffic-2017-v1.json) `cd0b06b` sürümünde
sabitlendi. [Dryad arşivi](https://doi.org/10.5061/dryad.w0vt4b94b)
13.919.387.057 bayt. Boyut ve SHA-256 eşleşti. İçindeki 26 `.pcap` ve
bir `.pcapng` dosyasının tamamı PCAPNG biçiminde. Çıkarılan her kopya
boyut ve SHA-256 bakımından doğrulandıktan sonra indirilen ZIP silindi.
Toplam 28.864.042.544 baytlık ham kayıt ve iki yerel manifest Git dışında.

Ayrı bir ikili taramada blokların uzunlukları, dosya sınırları ve son
uzunluk alanları kontrol edildi. 26 kayıt bu kontrolü geçti. Canary
dosyasında 6.131.098 tam bloktan sonra 6.058.158.684 bayt konumunda
başlayan son paket bloğu 1.548 bayt bildiriyor. Yalnız 1.444 baytı var.
Kaynak arşivle aynı kopyada görülen bu eksiklik Scapy'nin kısa blok
uyarısını açıklıyor. Okunabilen kısımdan iki ayda da pencere çıkmadı.
Canary'nin kapsaması bu dosyayla doğrulanamadı. Hiçbir kesik blok
puanlanmadı.

- Arşiv eski günlerle çakışıyor. Yalnız plandaki 13 cihazın Ocak ve Şubat
  2017 UTC aralıkları pencereye dönüştürüldü. Dosya adı ve cihaz adresi
  özeti eşleştirildi. 12 Ekim 2016 ile Mart ve Nisan 2017 puanlanmadı.
- Her cihaz ve ay için etkin ilk ve son dakika, ardından beşten az paketli
  dakikalar çıkarıldı. Mutlak zamanla dönem, dakika ve sıra belirlendi.
  Model yalnızca 22 sayısal v5 özelliğini alıyor. Bunlar arasında paketler
  arası süreler var. Adres, etiket, dosya adı ve mutlak zaman bu özelliklerin
  dışında tutuldu. Aynı yakalamanın farklı cihaz dosyalarında bulunabilen
  paketleri, ağdaki benzersiz paket sayısı olarak toplamadık.
- 23 Eylül 2016 eğitim kaydında dokuz cihazın trafiği ayrı dosyalara
  ayrılıp yeni okuyucudan geçirildi. 11.964 dakikanın 22 özelliği
  kayıtlı v5 tablosuyla birebir eşleşti. 2017 Echo kayıtlarından her ay
  kullanılabilir satırlar arasından 15 dakika seçildi. 2.167 paket eski okuyucudan tekrar
  geçirildi. Bu 30 satırda da en büyük mutlak fark sıfırdı.
- [13 günlük eğitim](thirteen-day.md) raporu, model dosyaları ve
  [geçmiş kuralı](../configs/belkin-history-v1.json) SHA-256 ile kontrol
  edildi. Sütun sırası doğrudan modelden, XGBoost için etiket çözücü
  kullanılarak alındı ve kayıtlı sırayla karşılaştırıldı. RF için T≈1,13266,
  XGBoost için T≈1,09912 kullanıldı. Kalibre en büyük olasılık 0,50'nin
  altında kaldığında pencere bilinmeyen adayı sayıldı.
- Beş dakikalık kural her cihaz ve ayda sıfırdan başlıyor. Yalnız kabul
  edilen, kesintisiz Belkin tahminlerini kullanıyor. Cihazın gerçek
  etiketi kararı etkilemiyor. Reddedilen pencere, başka sınıf veya boş
  dakika geçmişi sıfırlıyor. Eşitlikte o anki tahmin korunuyor.
- Gecikme her model ve ay için hazır tabloda, tohum 42 ile tekrarsız
  seçilmiş 10 ısınma ve 200 tek satırlık `predict_proba` çağrısıyla
  ölçüldü. PCAP okuma, özellik çıkarımı, model yükleme, kalibrasyon,
  ret ve geçmiş kuralı bu süreye dahil edilmedi.

## Kaydı denetleme

[Değerlendirme betiği](../scripts/evaluate_iotraffic.py) mevcut raporu
değiştirmez. Ham kayıtlar ve modeller olmadan rapordaki sınıf sayımlarını,
retleri, F1 değerlerini ve Belkin karışmalarını şu komutla denetleyebilirsiniz.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_evaluation_reports.py -v
```

Yeniden üretim için sonuç dosyası henüz oluşmamış `667dfce` sürümünün
ayrı çalışma kopyası, planla eşleşen Dryad arşivi ve eğitim raporundaki
iki özgün Joblib dosyası gerekir. Aşağıdaki komutlar arşivi korur.

```powershell
.\.venv\Scripts\python.exe scripts/unpack_iotraffic.py "$env:USERPROFILE\Downloads\pcaps.zip"
.\.venv\Scripts\python.exe scripts/iotraffic_windows.py
.\.venv\Scripts\python.exe scripts/evaluate_iotraffic.py
```
