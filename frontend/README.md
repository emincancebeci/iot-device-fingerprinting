# Yerel React/Vite paneli

## Tek komutla

Depo kökünde, Python ortamı ve yerel model hazırken:

```powershell
.\scripts\start-local.ps1
```

Komut paneli derler ve API ile birlikte `http://127.0.0.1:8000/` adresinde
tek süreçte sunar. Ayrı API çalışıyorsa önce onu durdur. `IOT_API_TOKEN`
tanımlı değilse Git dışındaki `data/interim/local-panel-session.token`
dosyasındaki token kullanılır; dosya yoksa oluşturulur. Sunucuyu
durdurmak için terminalde Ctrl+C kullan.

[Demo provası](../docs/demo.md), sentetik PCAP ve otomatik uçtan uca kontrol komutunu içerir.

## Geliştirme modu

1. [Yerel API'yi](../backend/README.md) kendi tokenınla aç (`127.0.0.1:8000`).
2. Depo kökünden paneli başlat:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Vite'ın yazdığı yerel adresi aç (varsayılan `http://127.0.0.1:5173`).
Aynı API tokenı ile Ethernet PCAP/PCAPNG yükle veya kayıtlı bir analiz kimliğini sorgula.
Paket içeren ancak Ethernet çerçevesi bulunmayan kayıtlar analiz hatası döndürür.
İstemci analiz durumunu otomatik izler. Özet benzersiz MAC sayısını ve pencere
kararlarını gösterir. Tablo karar, MAC veya sınıfa göre filtrelenir; zaman
sütunu UTC'dir. Token yalnız sayfa belleğinde kalır.

Tabloda bir MAC adresine tıklayınca yalnız o cihazın geçmişi en yeniden
eskiye açılır. Özet, bilinen / bilinmeyen adayı / puanlanmayan pencereleri
ayrı sayar ve son puanlanan pencerenin kararını gösterir. Ana tabloya
dönüşte arama ve karar filtresi korunur.

Paketlemek için `npm.cmd --prefix frontend run build`, yerelde paketi önizlemek
için `npm.cmd --prefix frontend run preview`. Her iki Vite çalıştırma biçimi de
`/api` isteklerini yerel API'ye iletir. Bulut dağıtımı yapılmamıştır.

Bilinmeyen, pencere düzeyinde geçici bir **aday kararıdır**, saldırı tespiti değildir.

Cihaz özeti testleri: `node --test frontend/tests/device-history.test.js`.
