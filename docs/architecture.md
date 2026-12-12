# Mimari kararlar

## Veri yolu

Web paneli → token korumalı API → analiz kaydı → ayrı analiz işçisi → PCAP okuma → cihaz/pencere özellikleri → kayıtlı model → tahmin ve uyarı → PostgreSQL → panel.

Eğitim çevrimdışı komutlarla yapılacak; kullanıcı yüklemeleri modeli yeniden eğitmeyecek.

İlk yerel dikey kesit [analyze-capture.py](../scripts/analyze-capture.py):
PCAP → mevcut v5 özellik çıkarımı → kayıtlı geçici RF-temperature → pencere
kararlarını içeren JSON. Etiket listesi gerekmez; çıktıdaki MAC ve zaman
modele verilmez. İlk [yerel API](../backend/README.md), bearer token korumalı
yüklemeyi bu komutu çağıran tek arka plan işçisine bağlar. İş durumları ve
son sekiz sonuç yerel SQLite dosyasında tutulur. Yeniden başlatmada tamamlanan
işlere erişilir; yarım kalan işler yeniden çalıştırılmadan başarısız olarak
işaretlenir. PostgreSQL ve ayrı işçi servisi henüz yoktur.

## Sorumluluklar

- Backend HTTP istekleri ve veritabanı işlemlerini yönetir.
- Ortak ML paketi paket okuma, pencereleme, özellikler, eğitim ve çıkarımı içerir.
- İşçi, uzun dosya analizini HTTP isteğinden bağımsız yürütür.
- Frontend durum, cihaz, tahmin ve uyarıları gösterir.

Başlangıçta ek mesaj kuyruğu zorunlu değil; PostgreSQL analiz işleriyle çalışan tek işçi yeterli olabilir. İş sahiplenme ve yarıda kesilen işlerin durumu uygulama aşamasında tasarlanacak.

## Planlanan kayıtlar

- Analiz: dosya kimliği, durum, başlangıç/bitiş, hata, model sürümü.
- Cihaz: analiz/ağ bağlamında yerel kimlik ve ilk/son görülme.
- Tahmin: cihaz, pencere sınırları, sınıf, skor, karar ve model sürümü.
- Uyarı: cihaz/pencere, neden, zaman, ilgili analiz.

Durumlar: `queued`, `running`, `completed`, `failed`.

Pencere kararları: bilinen sınıf, bilinmeyen adayı, yetersiz veri. Tek pencerenin kararı cihazın bütün geçmişiyle aynı şey değildir; panelde son karar ve geçmiş ayrılacak.

## Kısıtlar

- Canlı trafik yakalama, otomatik engelleme, donanım toplama ve bulut dağıtımı kapsam dışında.
- Şifreli içerik çözülmez; trafik metaverisi kullanılır.
- DNS özellikleri yalnızca gözlenebilir olduğunda hesaplanır.
- Ham dosya bütünüyle belleğe alınmaz.
- Kullanıcı yüklemelerine boyut sınırı ve kontrollü hata işleme uygulanır.
- Docker Compose uygulama kodu oluştuğunda eklenecek; bugünkü iskelet çalışır ürün değildir.
