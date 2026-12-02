# IoT Cihaz Tanıma ve Bilinmeyen Cihaz Tespiti

Ağ trafiğinin istatistiksel parmak izlerinden IoT cihazlarını sınıflandıran ve düşük güvenli tahminleri bilinmeyen cihaz adayı olarak işaretleyen bitirme projesi.

GitHub: https://github.com/emincancebeci/iot-device-fingerprinting

## Durum

Proje başlangıç aşamasındadır. Dizin yapısı, veri edinme yardımcı aracı ve çalışma belgeleri hazırlanmış; GitHub'a gönderilmiştir. İlk günlük arşiv ve cihaz listesi indirilmiş, PCAPNG biçimindeki dosyada 947.072 paket kaydı doğrulanmıştır. Cihaz/özellik çıkarımı, model eğitimi, API ve web paneli henüz uygulanmamıştır.

## Hedeflenen akış

PCAP yükleme → cihaz bazında zaman pencereleri → özellik çıkarma → Random Forest / XGBoost → güven eşiği → PostgreSQL kayıtları → web paneli.

## Proje yapısı

| Konum | Amaç |
| --- | --- |
| [backend/](backend/) | FastAPI, veritabanı erişimi ve analiz işçisi |
| [frontend/](frontend/) | React/Vite paneli |
| [ml/](ml/) | API ile ortak kullanılacak paket işleme, özellik ve model kodu |
| [configs/](configs/) | Özellik, eğitim ve deney yapılandırmaları |
| [data/](data/) | Yerel ham veri, ara çıktılar ve veri kaynağı metaverisi |
| [models/](models/) | Eğitilmiş model ve özellik şeması çıktıları |
| [reports/](reports/) | Deney metrikleri ve şekilleri |
| [tests/](tests/) | Anlamlı birim ve entegrasyon kontrolleri |
| [scripts/](scripts/) | Veri edinme ve geliştirme yardımcıları |
| [docs/](docs/) | Mimari, deney protokolü, plan ve kurulum notları |

## Bugün başlama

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
- Eğitim, doğrulama ve test gün/oturum bazında ayrılacak; nihai test ayar seçmek için kullanılmayacak.
- Ham MAC/IP adresleri, dosya adları ve gerçek etiketler model girdisi olmayacak.
- Bilinmeyen cihaz deneyinde belirlenen sınıflar eğitimden tamamen çıkarılacak.
- Bilinmeyen etiketi, cihazın saldırgan olduğunun kanıtı değildir.
- Başarı hedefi bilinen sınıflarda Macro-F1 ≥ 0,85; bu henüz ölçülmüş bir sonuç değildir.

## Veri ve gizli bilgiler

PCAP'ler, türetilmiş veri, modeller, yerel ortamlar ve gizli ayarlar Git dışında tutulur. Veri seti projeyle yeniden dağıtılmaz; kaynak bağlantıları ve edinme adımları paylaşılır. Kimlik/iletişim bilgileri içeren proje formu depoya eklenmez.

## Belgeler

- [25 günlük çalışma planı](docs/plan-25-days.md)
- [Mimari kararlar](docs/architecture.md)
- [Deney protokolü](docs/experiment-protocol.md)
- [Veri kaynağı ve indirme](docs/dataset.md)

Kaynak kodun lisans seçimi henüz yapılmamıştır; veri setinin kullanım koşulları kaynak kodundan ayrıdır.
