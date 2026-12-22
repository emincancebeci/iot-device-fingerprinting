# Backend

FastAPI, varsayılan SQLite ve isteğe bağlı PostgreSQL ile çalışır.

[app/main.py](app/main.py) token doğrulamasını, yükleme, durum ve sonuç uçlarını
ve tek arka plan işçisini yönetir. [app/analysis_store.py](app/analysis_store.py)
işleri, JSON sonuçlarını, cihaz özetlerini ve düşük güven uyarılarını saklar.
Pencere geçmişi eski sonuç biçiminde korunur. `app/api/`, `app/core/`, `app/db/`
ve `app/services/` ilerideki ayrıştırma için ayrılmış dizinlerdir.

## Yerel API'yi çalıştırma

API ve derlenmiş paneli birlikte açmak için [tek komutlu çalışma](../frontend/README.md#tek-komutla).
Paketli modda tarayıcı aynı adresteki `/api/analyses` uçlarını kullanır;
mevcut `/analyses` uçları da çalışmaya devam eder.

Repo kökünden, yerel model paketi hazırken:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:IOT_API_TOKEN = 'kendi-uzun-rastgele-tokenin'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Ayrı terminalde aynı token ile ham PCAP/PCAPNG dosyasını gönder:

```powershell
$headers = @{ Authorization = 'Bearer kendi-uzun-rastgele-tokenin'; 'X-Capture-Name' = 'ornek.pcap' }
$job = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/analyses -Headers $headers -ContentType 'application/octet-stream' -InFile .\ornek.pcap
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses" -Headers $headers
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)" -Headers $headers
# Durum completed olduğunda:
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)/result" -Headers $headers
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)/devices" -Headers $headers
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)/alerts" -Headers $headers
```

POST, `202` ve analiz kimliği döndürür. Durumlar `queued`, `running`,
`completed`, `failed`; sonuç tamamlanmadan sonuç ucu `409` döndürür.
Tek arka plan işçisi [mevcut analiz komutunu](../scripts/analyze-capture.py)
çalıştırır. Yükleme üst sınırı 512 MiB; yüklenmekte olanlar dahil aynı anda en
çok dört iş kabul edilir. Geçici PCAP normal iş bitiminde silinir. Son sekiz
biten iş SQLite'ta kalır; aynı veritabanıyla yeniden başlatılınca önceki
kimliklerle sorgulanabilir. Varsayılan dosya Git dışında tutulan
`data/interim/analyses.sqlite3`; `IOT_ANALYSIS_DB` ile başka bir yol seçilebilir.

Yüklemesi tamamlanmamış kayıtlar başlangıçta silinir. Önceki süreçte sırada
veya çalışıyor görünen işler `failed` / `analysis_interrupted` olarak işaretlenir,
kendiliğinden yeniden çalıştırılmaz. Tek Uvicorn süreci ve bir uygulama içi
işçi kullanılır. Sonuçlar geçici
model kararlarıdır; eğitim yapılmaz. Tarayıcıdan kullanım için
[yerel panel](../frontend/README.md) çalıştırılabilir.

## Cihazlar, uyarılar ve son analizler

`GET /analyses` (paketli modda `/api/analyses` de çalışır) Bearer token ile son
kayıtlı analizleri (yükleme aşamasındakiler hariç) aktifler önce, ardından en
yeni bitenden eskiye doğru listeler. Her satır `id`, `status`, temizlenmiş
`capture_name`, `error`, `finished_at_utc`, `device_count` ve `alert_count`
alanlarını döndürür. Eski SQLite/PostgreSQL tablolarına açılışta `capture_name`
sütunu otomatik eklenir.

Cihaz ve uyarı GET uçları da Bearer token gerektirir. Analiz bitmediyse veya hata
verdiyse 409, bulunamazsa 404 döner. `devices` analiz içinde her MAC için
bir satır verir. İlk ve son görülme, karar sayıları, son puanlanan pencere ve
son kabul edilen sınıfın zamanı ayrıdır. `alerts` en yeni uyarıdan başlar.
İsteğe bağlı `?mac=02:00:00:00:00:01` sorgusu tek cihazla sınırlar.

Uyarı anahtarı analiz, MAC ve UTC pencere başlangıcıdır. Kaydedilen model
adayı, eşik, skor ve `low_confidence` nedeni saklanır. Sadece
`unknown_candidate` uyarı üretir. Sınır ve yetersiz veri satırları sayılmaz.
Eşikle aynı skor kabul edilir. Bir cihazın üç düşük güvenli dakikası üç uyarıdır.

Başarı durumu, JSON ve ilişkili satırlar tek işlemde yazılır. Eski tamamlanan
analizlerin özetleri açılışta JSON'dan oluşturulur. Model yeniden çalışmaz.
Son sekiz bitmiş iş sınırından çıkan analizin cihazları ve uyarıları da silinir.
Farklı analizlerde aynı MAC birbirine bağlanmaz.

## PostgreSQL ile çalışma

Uygulamaya ayrılmış boş bir veritabanı kullanın. `IOT_POSTGRES_DSN` değişkenine
yerel bağlantı dizesini verin ve `IOT_ANALYSIS_DB` değişkenini boş bırakın.
Uygulama eksik `analyses`, `analysis_devices` ve `analysis_alerts` tablolarını oluşturur. SQLite kayıtları
yerinde kalır ve kendiliğinden taşınmaz. Aynı tabloyu yalnızca tek uygulama
süreci yönetmelidir. Başlangıçta yarım işler bu tablo üzerinde temizlenir.
İki veritabanında da dört bekleyen iş ve son sekiz bitmiş iş sınırı geçerlidir.

Gerçek PostgreSQL testleri `IOT_TEST_POSTGRES_DSN` ile ayrı bir test
veritabanı verildiğinde çalışır. Testler geçici bir şema oluşturup kaldırır.
Bu değişken yoksa yalnızca PostgreSQL'e özgü testler atlanır.
