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
İlk ekranda dosya seçiciyi kullanabilir veya kaydı bırakma alanına
sürükleyebilirsin. Birden çok dosya bırakıldığında yalnız ilki seçilir.
Dosya ancak **Analizi başlat** düğmesiyle gönderilir.
Paket içeren ancak Ethernet çerçevesi bulunmayan kayıtlar analiz hatası döndürür.
İstemci analiz durumunu otomatik izler. Token yalnız sayfa belleğinde kalır.

**Yerel token** yükleme, durum ve sonuç uçlarına erişimi sınırlar. Analiz
kimliği bir kaydı seçer. Erişim için ayrıca token gerekir. Uygulama başka
bir yapay zekâ servisine anahtar göndermez. Sayfayı yenilemeden önce sonuç
başlığındaki analiz kimliğini kopyala. Yeniledikten sonra token ve kimlikle
aynı kaydı sorgulayabilirsin.

## Sonuçları okuma

- **Cihazlar** sekmesinde her MAC bir satırdır. Son görülme ve son puanlanan
  karar filtreye uyan pencerelerden hesaplanır. Puanlanmamış cihazlar da görünür.
- **Uyarılar** düşük güvenli her pencereyi ayrı gösterir. Skor eşikle aynıysa
  pencere kabul edilir. Sınır ve yetersiz veri için uyarı oluşturulmaz.
- **Pencereler** ham kararları gösterir. Arama MAC veya satırdaki sınıfı eşler.
  Cihaz türü filtresi ise tüm analizdeki son kabul edilen sınıfı kullanır.
  Böylece kabul edilen türü bilinen bir cihazın uyarıları da bulunabilir.
  Bu tür uyarının kendi tahmini sayılmaz.
- İki tarih sınırı UTC pencere dakikasını, iki güven sınırı yüzde değerini
  dahil eder. Güven filtresi açıksa puanlanmamış satırlar dışarıda kalır.
  Filtreler birlikte uygulanır. Temizle bütün seçimleri sıfırlar.

**Sıralama** menüsünden güveni azdan çoğa veya çoktan aza sırala. Masaüstünde
**Güven** sütun başlığı da yönü değiştirir. Sıralama tüm filtrelenmiş
satırlarda, sayfalama öncesinde uygulanır. Cihaz için seçimdeki son puanlı
dakika, uyarı veya pencere için ilgili satırın skoru kullanılır. Eşit puanlar
önceki sırasını korur. Puansız satırlar iki yönde de sonda kalır.

**Karar gerekçesi** altında kısa açıklamayı aç. Modelin en yüksek skorunun
eşiği geçip geçmediğini veya o dakikanın neden puanlanmadığını görebilirsin.
Bu açıklama kayıtlı kararı yorumlar. Hangi özelliğin ne kadar etkili olduğunu
veya cihazın güvenli olup olmadığını belirlemez.

**Yeni kayıt / Sorgula** düğmesi yükleme ve sorgulamayı yeniden açar.
Filtreler ve grafikler daraltılabilir. Tablo, küçük ekranlarda sütun
adlarıyla dikey okunur.

Grafikler filtreye uyan tüm satırları
kullanır. Tür dağılımında her MAC bir kez sayılır. Son puanlanan karar
düşük güvenliyse cihaz bilinmeyen adaylarına girer. Puanlanmış penceresi
olmayan cihazlar gri çubukla gösterilir. Chart.js zaman grafiği her düşük güvenli pencereyi
bir kez sayar. Bir cihazın üç uyarısı tek cihaz ve üç olay olarak görünür.
UTC aralıkları seçimin süresine göre genişler. Aralık başı dahildir.

Tabloda bir MAC adresine tıklayınca yalnız o cihazın geçmişi en yeniden
eskiye açılır. Özet, bilinen / bilinmeyen adayı / puanlanmayan pencereleri
ayrı sayar ve son puanlanan pencerenin kararını gösterir. Ana tabloya
dönüşte görünüm, filtreler, sıralama ve sayfa korunur. Cihaz ayrıntısı açıldığında o
analizdeki tüm geçmiş görünür ve ayrıca filtrelenebilir.

Paketlemek için `npm.cmd --prefix frontend run build`, yerelde paketi önizlemek
için `npm.cmd --prefix frontend run preview`. Her iki Vite çalıştırma biçimi de
`/api` isteklerini yerel API'ye iletir. Bulut dağıtımı yapılmamıştır.

Bilinmeyen, pencere düzeyinde geçici bir **aday kararıdır**, saldırı tespiti değildir.

Panel testleri `node --test frontend/tests/*.test.js` ile çalışır.
