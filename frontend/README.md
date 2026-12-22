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

**Yerel token** yükleme, durum, liste ve sonuç uçlarına erişimi sınırlar. Analiz
kimliği bir kaydı seçer. Erişim için ayrıca token gerekir. Uygulama başka
bir yapay zekâ servisine anahtar göndermez. Sol sütundaki **Son analizler**
bölümünden kayıtlı son analizleri listeleyip tek tıkla açabilir veya kimliği
elle yapıştırarak sorgulayabilirsin.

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
  Filtreler birlikte uygulanır. Temizle filtreleri sıfırlar ve sıralamayı korur.

**Sıralama** için herhangi bir sütun başlığına tıkla. İlk tıklama artan,
ikincisi azalan sırayı seçer. Ok ve renk seçili sütunu gösterir. Telefonda
da **Sıralama** menüsünden sütunu ve yönü seçebilirsin. İlk düzene dönmek
için **Varsayılan** seçeneğini kullan.

- Cihazları MAC adresi, son görülme zamanı, son tahmin, güven, pencere
  sayısı, uyarı sayısı veya karar gerekçesine göre sıralayabilirsin.
  Son görülme, puanlanmamış dakikaları da içerir. Son tahmin ve güven
  filtreye uyan son puanlı dakikaya aittir.
- Sayılar değerlerine, tarihler UTC zamanına, tahmin ve gerekçe başlıkları
  görünen Türkçe metne göre sıralanır. Güven sıralaması ham skoru kullanır.
  Bu sıralamada puansız satırlar her iki yönde de sonda kalır.
- Uyarılar, pencereler ve cihaz geçmişinde de tüm sütunlar sıralanabilir.
  Eşit değerler varsayılan sırayı korur. Sıralama filtreye uyan bütün
  satırlara uygulanır ve sonuçlar ilk sayfadan gösterilir.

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
ayrı sayar ve son puanlanan pencerenin kararını gösterir. **Zaman içi güven ve
davranış sapması** kartı o cihazın puanlanan dakikalarını zaman sırasıyla
çizgi grafikte gösterir; 0,50 kabul eşiği kesikli çizgiyle, ardışık karar
değişimleri ayrı nokta çerçevesiyle işaretlenir. Kararlılık durumu, karar geçiş
sayısı, en düşük–en yüksek güven aralığı ve ilk/son yarı güven farkı yalnızca
seçili analizdeki puanlanan dakikalardan hesaplanır. Ana tabloya dönüşte
görünüm, filtreler, sıralama ve sayfa korunur. Cihaz ayrıntısı açıldığında o
analizdeki tüm geçmiş görünür ve ayrıca filtrelenebilir; grafik de aktif
filtrelere uyar.

Paketlemek için `npm.cmd --prefix frontend run build`, yerelde paketi önizlemek
için `npm.cmd --prefix frontend run preview`. Her iki Vite çalıştırma biçimi de
`/api` isteklerini yerel API'ye iletir. Bulut dağıtımı yapılmamıştır.

Bilinmeyen, pencere düzeyinde geçici bir **aday kararıdır**, saldırı tespiti değildir.

Panel testleri `node --test frontend/tests/*.test.js` ile çalışır.
