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

1. `demo.pcap` dosyasını panelden yükle ve durumun **Tamamlandı** olmasını bekle.
2. Altı pencere ve iki MAC görünmeli. Dört sınır penceresi puanlanmaz; her
   MAC için bir iç pencere puanlanır. Modelin sentetik kayda verdiği sınıf
   veya bilinmeyen kararı, doğruluk ölçümü sayılmaz.
3. Bir MAC adresini aç. Üç pencerenin geçmişini, güven skorunu ve karar
   sayılarını göster. Sonra aynı analizi kimliğiyle yeniden aç.

## Prova kontrolü ve kalan doğrulamalar

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_demo
```

Bu komut önceki adımda derlenen paneli yükler, sunucunun geçici bir örneğine
sentetik PCAP gönderir ve sonucu geçici SQLite dosyası yeniden açıldıktan
sonra karşılaştırır. Normal analiz veritabanına ve veri setine dokunmaz.

[25 Eylül ölçümü](final-evaluation.md) tamamlandı. Tekrarlamayın.

## Docker Compose ve PostgreSQL

Docker Compose çalışırken proje kökünde Git dışında kalan `.env` dosyasına
`IOT_API_TOKEN` ve `IOT_DB_PASSWORD` için iki ayrı uzun, rastgele değer yazın.
Veritabanı parolasını ilk kurulumdan sonra aynı tutun. Mevcut
`models/rf-calibration-v1.joblib` dosyası salt okunur bağlanır.
Yerel Windows demosu açıksa önce kapatın.

```powershell
docker compose up --build --wait
```

Paneli `http://127.0.0.1:8000/` adresinde açın. API tokenını kullanarak
yukarıdaki sentetik kaydı yükleyin. `docker compose down` veritabanı
birimini korur. Tekrar açınca önceki analiz kimliğini sorgulayabilirsiniz.
SQLite ve PostgreSQL kayıtları ayrıdır. 17 Aralık'ta geçici WSL ortamında
iki konteyner yeniden oluşturuldu ve aynı analiz sonucu doğrulandı.
