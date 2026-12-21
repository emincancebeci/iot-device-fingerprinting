# Yerel demo provası

## Başlatmadan önce

- [Python ortamını ve API bağımlılıklarını](../backend/README.md) hazırla.
- Node.js/npm ve yerel kayıtlı model gerekir. Model Git'te paylaşılmaz;
  beklenen yol ve doğrulama özeti [paket kararında](../reports/calibration-v1-decision.json).
- Nihai test kaydını demo için kullanma.

Repo kökünden, ilk terminalde:

```powershell
.\scripts\start-local.ps1
```

Paneli `http://127.0.0.1:8000/` adresinde aç. Başlatma komutunun gösterdiği
yerel dosyadaki tokenı kullan; tokenı Git'e, ekran kaydına veya sunuma ekleme.

## Gösterim

İkinci terminalde iki sentetik cihaz içeren kayıt üret:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_demo --write-capture data/interim/demo.pcap
```

1. `demo.pcap` dosyasını seç veya bırakma alanına sürükle. API tokenını gir,
   **Analizi başlat** düğmesine bas ve **Tamamlandı** durumunu bekle.
2. **Cihazlar** altında iki MAC ve **Pencereler** altında altı satır görünmeli.
   Dört sınır penceresi puanlanmaz. Her MAC için bir iç pencere puanlanır.
   Cihaz grafiği iki adresi, zaman grafiği yalnız düşük güvenli dakikaları sayar.
3. **Filtreler** bölümünde en az güveni 0 yap. Dört puansız satır elenir.
   Temizle, bir MAC'i seç, üç pencereyi incele ve geri dön. Sınır pencerelerini
   seçince uyarı sayısı sıfır olmalı. Tekrar temizle.
4. **Uyarılar** altında skor ve eşiği karşılaştır. Skor eşikten küçükse uyarı
   oluşur. Kimliğiyle tekrar açınca sayılar değişmemeli. Sentetik kayıttan
   sınıflandırma başarısı veya saldırı sonucu çıkarılamaz.

## Prova kontrolü ve kalan doğrulamalar

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_demo
```

Bu komut önceki adımda derlenen paneli yükler, sunucunun geçici bir örneğine
sentetik PCAP gönderir. Envanter ve uyarıları ham kararlarla karşılaştırır.
Geçici SQLite dosyası yeniden açıldığında JSON, cihaz ve uyarı kayıtlarının
aynı kaldığını kontrol eder. Normal analiz veritabanına ve veri setine dokunmaz.

[25 Eylül ölçümü](final-evaluation.md) tamamlandı. Tekrarlamayın.

## Docker Compose ve PostgreSQL

Docker Engine ve Compose eklentisi olan bir ortamda proje kökünde Git dışında kalan `.env` dosyasına
`IOT_API_TOKEN` ve `IOT_DB_PASSWORD` için iki ayrı uzun, rastgele değer yazın.
Veritabanı parolasını ilk kurulumdan sonra aynı tutun. Mevcut
`models/rf-calibration-v1.joblib` dosyası salt okunur bağlanır.
Varsayılan bağlantı noktası `127.0.0.1:8000` aynı ortamda boş olmalı.
Modeli yeni bir kopyaya ayrıca getirin. Aşağıdaki ön kontrol dosya
özetini panelin kullandığı karar kaydıyla karşılaştırır.

```powershell
$decision = Get-Content -Raw -Encoding UTF8 reports/calibration-v1-decision.json | ConvertFrom-Json
$model = Get-FileHash -Algorithm SHA256 -LiteralPath $decision.model_path -ErrorAction Stop
if ($model.Hash -ne $decision.model_sha256) { throw 'Model özeti uyuşmuyor.' }
docker compose config --quiet
```

Hazırlık tamamlandığında iki servisi tek komutla başlatın.

```powershell
docker compose up --build --wait
```

Paneli `http://127.0.0.1:8000/` adresinde açın. API tokenını kullanarak
yukarıdaki sentetik kaydı yükleyin. Analiz kimliğini ve sayıları kaydedin.
SQLite ve PostgreSQL kayıtları ayrıdır.

### Kalıcılık provası

Bu adımları yalnız prova için ayırdığınız Compose projesinde, işler bitince
uygulayın. Aynı dizin, proje adı ve veritabanı parolasını koruyun.

```powershell
docker compose ps
docker compose down
docker compose up --wait
docker compose ps
```

`down` komutuna `-v` eklemeyin. İki yeni konteyner de sağlıklı olunca
paneli yenileyin ve token ile kayıtlı analiz kimliğini girip **Sorgula**
düğmesini kullanın. Yeni bir yükleme yapmadan aynı iki cihazın, altı
pencerenin ve iki uyarının açıldığını doğrulayın. Sınır filtresinde dört
pencere ve sıfır uyarı, en az güveni tek başına 0 seçince iki pencere kalır.

**21 Aralık 2026 kontrolü** — `ae2d1d1` sürümü temiz bir Git arşivinden
boş PostgreSQL 18.7 birimiyle başlatıldı. Panelin gerçek modeli salt okunur
bağlandı. Konteynerler yeniden oluşturulduğunda iki örnekte de sonuç,
cihaz ve uyarı yanıtları korundu. [Kapsam ve sınırlar](PROJECT_STATUS.md#13-kaldığımız-yer-ve-sonraki-oturum)
proje durumunda kayıtlıdır.
