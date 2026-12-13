# Backend

Planlanan teknoloji: FastAPI, SQLAlchemy, PostgreSQL.

- [app/api/](app/api/): yükleme, analiz durumu, cihaz, tahmin, uyarı ve özet uçları.
- [app/core/](app/core/): yapılandırma ve token doğrulama.
- [app/db/](app/db/): tablolar ve veritabanı erişimi.
- [app/services/](app/services/): analiz işi yönetimi ve işçi entegrasyonu.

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
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)" -Headers $headers
# Durum completed olduğunda:
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyses/$($job.id)/result" -Headers $headers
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
kendiliğinden yeniden çalıştırılmaz. Yalnız tek Uvicorn süreciyle yerelde
çalıştırılır; PostgreSQL ve ayrı işçi servisi henüz yoktur. Sonuçlar geçici
model kararlarıdır; eğitim yapılmaz. Tarayıcıdan kullanım için
[yerel panel](../frontend/README.md) çalıştırılabilir.
