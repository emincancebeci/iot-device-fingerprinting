# Çalışan sistemin mimarisi

Uygulamanın ve araştırmanın ortak noktası cihazın bir dakikalık trafiğinden
üretilen sayısal özelliklerdir. Panel hazır bir modeli kullanır. Bir dosya
yüklemek modeli eğitmez veya eşiği değiştirmez.

## Bir yüklemenin yolu

1. [React paneli](../frontend/src/main.jsx) Ethernet içeren PCAP veya
   PCAPNG dosyasını [FastAPI'ye](../backend/app/main.py) gönderir. Analiz
   uçları Bearer token ister. Paketli modda aynı sunucu paneli de sunar.
2. API en fazla dört bitmemiş iş için yer ayırır. Akışı geçici dosyaya
   yazar, 512 MiB sınırını ve biçim imzasını denetler. Sıraya alınan
   işe kimlik verir. Panel durum ve sonuç için bu kimliği kullanır.
3. API içindeki tek arka plan işçisi [analiz komutunu](../scripts/analyze-capture.py)
   alt süreçte çalıştırır. Bu komut [PCAP okuyucusunu](../scripts/inspect-pcap.py)
   çağırır. Geçici CSV'deki uygun pencerelerin 22 sayısal özelliği RF'ye gider.
   MAC ve pencere başlangıcı yalnızca gruplama ve sonuç eşlemesinde kullanılır.
4. [Karar dosyası](../reports/calibration-v1-decision.json) ile modelin
   özeti, özellikleri, sıcaklığı ve etiket sırası denetlenir. En yüksek
   kalibre skor 0,50 altındaysa sonuç bilinmeyen adayıdır. Eksik sınır
   pencereleri ve beş paketten az trafik ayrı durumlarla gösterilir.
5. [Kayıt katmanı](../backend/app/analysis_store.py) JSON sonucunu,
   [cihaz ve uyarı satırlarını](../backend/app/observations.py) birlikte
   saklar. Başarısız işte hata kodu kaydedilir. Geçici dosyalar temizlenir.
6. Panel `GET /analyses` ile kayıtlı son işleri listeler; seçilen analiz için
   `result`, `devices` ve `alerts` uçlarını çağırır. [Ortak seçim](../frontend/src/analysis.js)
   filtrelerini sayfalama öncesinde uygular. [Grafikler](../frontend/src/charts.jsx)
   seçimdeki cihaz ve uyarıları, cihaz detayında ise seçili MAC'in zaman içi
   güven eğrisini ve karar geçişlerini gösterir. MAC geçmişi o analizin tüm
   pencerelerine açılır. Geri dönünce önceki filtreler korunur.

## Kayıt ve kurulum

`analyses` tablosunun alanları `id`, `status`, `result`, `error`, `finished_at`
ve `capture_name`. Başarılı ve başarısız son sekiz bitmiş iş birlikte tutulur.
Başlangıçta kesilmiş yüklemeler silinir, sırada veya çalışırken kesilen
işler başarısız olarak işaretlenir.

`analysis_devices` anahtarı analiz kimliği ve MAC çiftidir. `analysis_alerts`
bu çifte pencere UTC başlangıcını ekler. Uyarının skoru, eşiği, model adayı
ve nedeni ayrıca kaydedilir. Analiz saklama sınırını aşınca bağlı kayıtlar
da silinir. İlk açılışta önceki JSON sonuçlarından eksik özetler hazırlanır.

- [Windows komutu](../scripts/start-local.ps1) yerel paneli derler.
  Varsayılan kayıt `data/interim/analyses.sqlite3` dosyasıdır.
- [Compose](../compose.yaml) uygulamayı ve PostgreSQL 18'i başlatır.
  Veritabanı kalıcı bir birim kullanır. Model dışarıdan salt okunur bağlanır.
  SQLite ve PostgreSQL arasında otomatik taşıma yoktur. Kurulum ve
  sentetik kayıtla doğrulama [demo rehberinde](demo.md) anlatılır.

## Tasarımın sınırı

Her analiz kendi cihaz envanterine sahiptir. Pencere tahminleri JSON içinde
kalır. Analizler arası cihaz eşleme veya ayrı işçi servisi yoktur. Panel
filtrelemeyi tarayıcıda yapar. Etiketli araştırma verileri,
[eğitim ve ölçüm protokolüne](experiment-protocol.md) göre çevrimdışı işlenir.
`scripts/` çalışan kodu içerir. `ml/src/` gelecekteki düzenleme için iskelettir.
