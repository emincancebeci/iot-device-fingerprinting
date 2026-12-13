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

Teslimden önce model ve eşik kararı yazılı olarak sabitlenmeli. Sonra
[deney protokolüne](experiment-protocol.md) göre nihai test Macro-F1,
bilinmeyen sınıfların tespiti ve gecikme ölçülmeli; sonuçlar raporda
ayrı gösterilmeli. Yoğun Echo sınırlılığı raporda belirtilmeli. Docker
Compose ve PostgreSQL bu Windows demosunun parçası değildir.
