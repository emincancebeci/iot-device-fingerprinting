# Ağ trafiğinden IoT cihaz tanıma

> **21 Aralık güncellemesi** · Bu inceleme 20 Aralık uygulamasını belgeliyor.
> Sonraki sürümde analiz başına cihaz ve uyarı kayıtları, ortak filtreler ve
> iki grafik eklendi. [Güncel panel](../frontend/README.md) ve [demo](demo.md)
> yeni davranışı açıklar. [F3 kabul önerisi](window-acceptance.md) puanlanabilir
> pencereyi ve istisnaları tanımlar. Aşağıdaki karşılaştırma ilk sürüme aittir.

**Proje Bilgi Formu ile karşılaştırmalı teknik inceleme** · 20 Aralık 2026 · [İncelenen uygulama sürümü 049e585](https://github.com/emincancebeci/iot-device-fingerprinting/tree/049e585e363c0ce071d999a9377fdd2c14019f34)

Bir ev ağında hangi cihazların konuştuğunu, üzerlerine yazılım kurmadan ne kadar anlayabiliriz? Bu proje, önceden kaydedilmiş ağ trafiğine bakarak her cihazın her etkin dakikasını sekiz tanıdık cihaz modelinden biriyle eşleştirmeye çalışıyor. Eşleşme zayıfsa o dakikayı incelemeye ayırıyor.

**Kısa karar** — Çevrimdışı analiz çalışıyor. İlk deneydeki sınıflandırma ve model süresi hedefleri sağlandı. Farklı gün ve ağlarda önemli hatalar görüldü. Formun web paneli ve uyarı yönetimiyle ilgili beklentileri henüz tam karşılanmıyor.

## 01 · Proje hangi soruyu yanıtlıyor?

Bir evde kamera, akıllı priz ve hoparlör aynı ağda çalışabilir. Bir kamera uzun süre veri gönderirken bir sensör aralıklı küçük paketler üretebilir. Gerçek ağlarda bu davranışlar örtüşür. Örneğin iki farklı Belkin ürünü neredeyse aynı trafik örüntüsünü gösterebilir. Sistem bu belirsizliğin bir bölümünü güven skoruyla görünür kılar.

**IoT**, ağa bağlanan fiziksel cihazları ifade eder. **PCAP**, ağdan daha önce kaydedilmiş paketleri ve yakalama zamanlarını tutan dosya biçimidir. **Parmak izi**, burada tek bir cihazın bir dakika içinde ürettiği ve aldığı paketlerin sayısal özetidir. Cihazdaki yazılıma erişim gerekmez.

### Sonucu okurken üç ayrım

- **Cihaz ve pencere.** Bir kamera 100 etkin dakikada 100 satır oluşturabilir. 100 satırdan kaç fiziksel kamera bulunduğu doğrudan çıkarılamaz.
- **Etiket ve kimlik.** “Samsung SmartCam” eğitimdeki bir model sınıfıdır. Aynı üründen başka bir örneği tanıyabilme, cihazın seri numarası ve ağa katılma yetkisi ayrı sorulardır. “Kamera” gibi geniş işlevsel türler için ayrıca eşleme gerekir.
- **Şüphe ve kanıt.** “Bilinmeyen adayı” düşük güvenli bir dakikayı gösterir. Tanıdık bir cihaz yoğun kullanımda bu gruba girebilir. Yabancı bir cihaz da bilinen bir modele benzeyebilir. Saldırı, sahtecilik veya zararlı davranış sonucuna varılamaz.

**Ağdan ekrana.** Paket, cihazın gönderdiği veya aldığı veri parçasıdır. Ethernet, yerel ağda bu verinin nasıl taşındığını belirler. MAC adresi bu bağlantıda görülen ağ arayüzünü tanımlar. Tek bir cihazın kablolu ve kablosuz bağlantıları farklı MAC adreslerine sahip olabilir.

### Okuma rehberi

| Merak edilen konu | Bölümler |
| --- | --- |
| İlk formda ne istenmişti, ne karşılandı? | 02–04 |
| Paket nasıl sonuca dönüşüyor, klasörler neden ayrılmış? | 05–08 |
| Model nasıl seçildi ve hangi veride ne ölçüldü? | 09–13 |
| API, veritabanı, panel ve araçlar nasıl çalışıyor? | 14–16 |
| Nasıl doğrulanır, teslimden önce ne kalıyor? | 17–19 |

İnceleme, ilk Proje Bilgi Formu'nun amaç, kapsam, teknoloji ve gereksinim bölümleriyle sürümlenmiş kod, yapılandırmalar, testler ve kayıtlı ölçümleri karşılaştırır. Formun kişisel alanları kapsam dışındadır.

## 02 · Altı işlevsel gereksinim

**İki madde karşılanıyor, üçü kısmen karşılanıyor, biri eksik.** F1–F6 bu incelemenin sıra numaralarıdır. Makine öğrenmesindeki F1 skoru ayrı bir kavramdır. Ölçüt, kullanıcının çalışan uygulamada görebildiği davranıştır.

| Formdaki beklenti | Karar | Uygulamadaki kanıt ve sınır |
| --- | --- | --- |
| F1 · PCAP yükleme ve durum izleme | **Karşılandı** | [Panel](../frontend/src/main.jsx) dosyayı gönderir, [API](../backend/app/main.py) iş kimliği verir. Sıra, çalışma, tamamlanma veya hata izlenebilir. Kimlikle yeniden açma var. |
| F2 · Cihaz bazında pencere ve özellik çıkarımı | **Karşılandı** | [Okuyucu](../scripts/inspect-pcap.py) Ethernet adresi ve UTC dakikasıyla gruplar. Panel yolunda 22 özellik çıkar. |
| F3 · Her pencereye tür ve güven skoru | **Kısmen** | [Karar kodu](../scripts/analyze-capture.py) uygun pencereleri puanlar. Düşük güvenli satırda skor var, etiket boş. Sınır ve yetersiz veri satırları puanlanmaz. |
| F4 · Eşik altında bilinmeyen işareti ve uyarı kaydı | **Kısmen** | `unknown_candidate` sonucu JSON içinde saklanır. [Kayıt katmanında](../backend/app/analysis_store.py) uyarıyı ayrı tanımlayan, neden ve zamanıyla sorgulatan bir kayıt yok. |
| F5 · Tür, güven ve tarihle cihaz ve uyarı filtreleme | **Kısmen** | [Tabloda](../frontend/src/main.jsx) karar filtresi ve sınıf veya MAC araması var. Sayısal güven aralığı, tarih aralığı ve uyarı listesi eksik. |
| F6 · Tür dağılımı ve bilinmeyen uyarı grafikleri | **Eksik** | Özet sayılar, sonuç tablosu ve [MAC geçmişi](../frontend/src/device-history.js) var. İstenen iki grafik bulunmuyor. |

### İki yorum farkı neden önemli?

F3'te “her pencere” ifadesi olduğu gibi değerlendirildi. Bir paketlik pencereye zorla etiket vermek, eldeki kanıtı abartır. Kabul metninde “uygun her pencereye skor, tüm diğer satırlara gerekçe” açıkça tanımlanırsa mevcut davranışa göre yeniden değerlendirilebilir.

F4'te JSON'daki işaret düşük güvenin kalıcı izidir. Form ayrı bir SQL tablosu şart koşmuyor. Bu inceleme, uyarının cihaz ve zamanıyla ayırt edilip F5 ve F6 için erişilebilir olmasını da arıyor. Bu yüzden uyarı kısmına kısmi karşılık verildi.

## 03 · Beş kalite ve işletim gereksinimi

Üç madde tanımlanmış ölçüm kapsamında karşılandı. Bir madde kısmen karşılanıyor. Tek komutla çalıştırma ön hazırlığa bağlı. Bu farklı koşulları tek bir tamamlanma yüzdesinde toplamak yanıltıcı olur.

| Formdaki beklenti | Karar | Dayanak ve geçerlilik alanı |
| --- | --- | --- |
| N1 · Testte sınıflandırma F1 ≥ %85 | **Karşılandı** | [Nihai raporda](../reports/final-test-v1.json) sekiz bilinen sınıfın ret öncesi Macro-F1'i **%93,55**. Hedefin 8,55 yüzde puan üzerinde. Ret sonrası %93,48. Bu, 25 Eylül 2016 kaydının sonucudur. |
| N2 · Gün veya oturum ayrımı, ortak pencere yok | **Karşılandı** | [Sabit plan](../configs/final-test-v1.json) 23, 24 ve 25 Eylül kayıtlarına ayrı görevler verir. [Yükleyici](../scripts/training_data.py) eğitim ve doğrulama arasındaki çakışmayı reddeder. [Test tablosu](../reports/final-test-v1-features.json) tekillik ve zaman açısından kontrol edildi. Aynı fiziksel cihaz farklı günlerde görülebilir. |
| N3 · Tek pencere tahmini 1 saniyenin altında | **Karşılandı** | [Süre deneyi](final-evaluation.md) hazır özelliklerle yapılan 200 tek satırlık çağrının en yavaşında **23,07 ms** ölçtü. Web isteğinin bütünü için böyle bir sınır ölçülmedi. |
| N4 · Token, akademik kullanım ve lisanslar | **Kısmen** | [Üç analiz ucu](../backend/app/main.py) token ister. Panel ve varsayılan API belgeleri aynı korumanın dışında. [Veri kaynakları](dataset.md) izlenebiliyor. Bütün kaynak ve türetilmiş çıktıları kapsayan izin ve yayın değerlendirmesi açık. |
| N5 · Docker Compose ile tek komut | **Ön koşullu** | [Compose](../compose.yaml) ve [demo kaydı](demo.md) mevcut. Docker, yerel model, iki gizli değer ve boş 8000 portuyla tek komut çalışır. Yeni klon ağırlıkları getirmez. |

### Kriterleri hangi anlamda kullandık?

Form F1 için ortalama türü belirtmiyor. Ölçüm öncesinde belirlenen birincil ölçüt kullanıldı. Böylece sonuçlar görüldükten sonra daha yüksek çıkan ortalamayı seçme riski azaltıldı. N3 için de model hesabı, kalibrasyon, dosya işleme ve ekran yanıtını ayırıyoruz. N4'ün kaynak bazındaki ayrıntıları bölüm 17'de.

## 04 · İlk kapsamla birebir karşılaştırma

Gereksinimler kullanıcıya teslim edilen davranışı, kapsam ise araştırma sırasında ele alınması istenen konuları da içeriyor. Aynı işi ikinci kez başarı olarak saymamak için bu tabloya ek puan verilmedi.

| Formun kapsam maddesi | Bugünkü karşılığı |
| --- | --- |
| 1 · Etiketli, açık PCAP alma ve pencereleme | [UNSW günlük kayıtları](dataset.md) ve resmî cihaz listesiyle yapıldı. Formdaki CIC IoT örnek kaynaklardan biri. Her örnek veri setinin kullanılacağı taahhüt edilmemiş. |
| 2 · Boyut, zaman, protokol, DNS, hedef IP ve port, yön oranları | Araştırmada denendi. Panelde boyut, yön sayımları, zamanlama ve protokoller var. DNS, hedef çeşitliliği ve açık yön oranları deneylerde kaldı. |
| 3 · Random Forest ve XGBoost karşılaştırması | [Aynı örneklerde karşılaştırıldı](../reports/protocol-model-comparison.csv). Çalışan panel tek RF kullanıyor. |
| 4 · Düşük güvenle bilinmeyen tespiti ve uyarı | Karar ve sayım hazır. F4'teki uyarı kaydı eksik. |
| 5 · FastAPI ve PostgreSQL kayıtları | Analiz ve JSON sonuç saklanıyor. Cihaz, tahmin ve uyarıyı kendi başına sorgulamak sınırlı. |
| 6 · Çevrimdışı yükleme | [Sentetik dosya ile doğrulandı](demo.md). Ethernet bağlantı katmanı ve yükleme boyutu sınırı var. |
| 7 · Cihazlar, sınıf, skor, uyarı ve grafikler | Pencere satırları ve cihaz ayrıntısı var. Tekilleştirilmiş envanter, ayrı uyarı görünümü ve grafikler eksik. |
| 8 · Zamansal deney ve eğitimde olmayan cihazlar | [İki tür bilinmeyenle ölçüldü](final-evaluation.md). Eşik seçiminde farklı iki cihaz türü kullanıldı. |
| 9 · Mümkünse davranış sapması izleme | [Günler arası değişim](temporal-check.md) incelendi. Cihaza özel referans davranıştan sapmayı izleyip bildiren sürekli bir işlev yok. Bu hedef isteğe bağlı. |

### Formun bilinçli olarak dışarıda bıraktıkları

Canlı dinleme ve anlık müdahale, otomatik engelleme veya güvenlik duvarı bağlantısı, şifreli içeriğin çözülmesi, fiziksel donanım toplayarak veri üretme, çok kullanıcılı rol yönetimi ve buluta dağıtım eksik puan sebebi sayılmadı. Eğitim için etiketli veri, paneldeki yeni bir dosya içinse yalnızca okunabilir trafik yeterlidir.

## 05 · Aynı projede iki ayrı akış

Sistemi anlamanın en kısa yolu, eğitim sırasında cevabı bilinen bir kayıtla kullanıcının sonradan yüklediği dosyayı ayrı izlemektir.

### Araştırmacının yolu

1. **Kaynak ve etiket.** Araştırmacı PCAP dosyasını ve gerçek cihazları tanımlayan listeyi edinir. Hangi MAC adresinin hangi cihaza ait olduğu bu listeyle belirlenir. Eşlenmeyen bir adres kendiliğinden “gerçek bilinmeyen” sayılmaz.
2. **Örnek üretimi.** [Paket okuyucu](../scripts/inspect-pcap.py) cihaz başına etkin dakikaları çıkarır. [Doğrulama kodu](../scripts/validate-features.py) sayı, boyut ve diğer istatistikleri kontrol eder. Eğitimde seçilen özellikler belirli bir sırayla alınır.
3. **Öğrenme ve karar.** Gerçek etiketleri bilinen örnekler modelin cevabını öğretir. Ayrı pencereler skorların ayarlanmasına ve reddetme sınırının belirlenmesine yarar. Seçim kaydedilir.
4. **Ölçüm.** Önceden ayrılmış kayıttaki tahminler gerçek etiketlerle karşılaştırılır. [Sonuç raporu](../reports/final-test-v1.json) toplamlarla birlikte hangi sınıfın hangi sınıfla karıştığını saklar.

### Panel kullanıcısının yolu

Bir kullanıcı ağdan daha önce alınmış bir dosya seçer. Tarayıcı yükleme isteğini gönderir. Sunucu bir analiz kimliği verir. Arka planda dosya okunur, pencereler hazırlanır ve kayıtlı model uygun satırları puanlar. Kullanıcı durum değişimlerini izler, sonucu açar, belirli bir adresin geçmişine iner.

**Eğitim, doğrulama ve test.** Eğitimde model örneklerden öğrenir. Doğrulamada adayların hangisinin amaca daha uygun olduğu incelenir. Testte önceden sabitlenmiş karar yeni bir kayıtta ölçülür. Test sonucuna bakıp modeli değiştirmek, o kaydın seçim sürecine karışmasına yol açar.

**Neden iki yol var?** Kullanıcının dosyasında güvenilir gerçek etiket bulunması gerekmez. Bu dosyadan otomatik doğruluk hesaplanamaz. Dosya mevcut modeli de değiştirmez. Böylece ölçülmüş bir modeli kullanmaya devam ederken başka bir aday ayrı deneyde incelenebilir.

### Örneğin bir dakikalık sonuç

Bir adresin 14 paketlik iç penceresinde en yüksek kalibre skor 0,46 olsun. Panel “bilinmeyen adayı” ve %46 gösterir. Sonraki dakika 0,83 ile bir sınıf kabul edilebilir. İlk kayıt geçmişte kalır. 0,46 değeri, cihazın %46 olasılıkla yabancı olduğu anlamına gelmez. Örnek açıklama amaçlıdır.

## 06 · Dosya sistemi neden böyle kuruldu?

Buradaki dosya sistemi, işletim sisteminin disk biçiminden çok proje içindeki dosyaların görevlerine göre düzenlenmesidir. Aynı kaynaktan birkaç farklı özellik tablosu ve model üretilebilir. Bunları ayırmak, “Bu sonuca hangi veri, ayar ve programla ulaşıldı?” sorusunu cevaplamayı kolaylaştırır.

| Konum | Ne taşır, neden ayrılır? |
| --- | --- |
| `data/raw/` | Kaynak PCAP ve arşivleri. Bir hesap tartışıldığında özgün paketlere dönülebilmesini sağlar. Her günün açılmış kopyası sürekli diskte tutulmaz. |
| `data/metadata/` | Kaynak, envanter, indirme ve etiket bilgileri. Küçük gözden geçirilmiş kayıtlar sürümlenebilir. Yerel cihaz listesi ve indirme ara dosyaları ayrıdır. |
| `data/processed/` | Paketlerden elde edilen büyük özellik tabloları. Aynı dosyayı her modelde yeniden okumayı önler. Sürüm adı değişen sütunları ayırır. |
| `data/interim/` | Yerel SQLite, demo ve oturum dosyaları. Normal API yüklemeleri ayrıca geçici klasör kullanır. Tüm dizini silmek kayıtları da kaybettirebilir. |
| `configs/` | Günler, sınıflar, eşikler ve deney planları. Ölçümden önce neye karar verildiğini gösterir. |
| `models/` | Eğitilmiş ağırlıklar ve eşleme bilgileri. [Model notu](../models/README.md) Git'tedir, ağırlıklar yereldir. |
| `reports/` | JSON ve CSV kanıtları, matrisler ve kararlar. Panelin okuduğu [karar dosyası](../reports/calibration-v1-decision.json) burada bulunduğundan bütünüyle geçici çıktı sayılmaz. |
| `scripts/` ve `ml/src/` | Okuma, eğitim, ölçüm ve çalışan tahmin betikleri ilkinde. İkincisi gelecekteki paket düzeni için iskelet. |
| `backend/` ve `frontend/` | API ve kayıt koduyla tarayıcı arayüzünü ayırır. `frontend/dist/` derleme çıktısıdır. |
| `tests/`, `frontend/tests/` ve `.github/workflows/` | Python ve JavaScript kontrolleri ile bunları temiz ortamda çalıştıran otomasyon. |
| `docs/` ve `AGENTS.md` | Yöntem, karar gerekçesi, demo, devir ve çalışma kuralları. |

[Git dışlama kuralları](../.gitignore) büyük ve yerel dosyaların yanlışlıkla eklenmesini azaltır. [Docker dışlama kuralları](../.dockerignore) imajın derleme girdilerini ayrıca sınırlar. Git yedeği tek başına veriyi ve modeli geri getirmez.

## 07 · Bir dakikayı elle hesaplayalım

**Pencere**, aynı adres için aynı dakika sınırları arasında görülen paketlerdir. [Okuyucu](../scripts/inspect-pcap.py) paket zamanını 60'a bölüp aşağı yuvarlar. Böylece 10.03.59 ile 10.04.00 UTC farklı satırlara girer. UTC, saat dilimlerinden bağımsız ortak zaman referansıdır. Hiç paket olmayan dakikaya yapay satır eklenmez.

Etiketsiz panel analizinde tekil alıcıyı temsil eden adresler seçilir. Ortak yayın adresleri cihaz listesine eklenmez. Bir çerçeve A'dan B'ye giderse A için giden, B için gelen trafiğe katkı sağlar. Tüm cihaz satırlarının toplamı bu nedenle dosyadaki paket sayısını aşabilir.

**Protokol**, cihazların veri alışverişi kurallarını tanımlar. IP ağdaki adreslemeyi sağlar. TCP sıralı ve güvenilir iletim sunar. UDP bağımsız iletiler taşır. Bu projede her birinin ne kadar kullanıldığı sayılır.

### Beş paketlik örnek

İlk ve son dakika arasında kalan bir pencere düşünelim. Boyutlar, kayıt dosyasında yakalanan bayt sayılarıdır. Paketlerin tamamı aynı cihaza aittir.

| Dakika içindeki saniye | Yön | Bayt | Protokol |
| ---: | --- | ---: | --- |
| 0 | Giden | 100 | IPv4 TCP |
| 2 | Gelen | 200 | IPv4 TCP |
| 4 | Giden | 100 | IPv4 UDP |
| 6 | Gelen | 200 | IPv4 TCP |
| 8 | Giden | 100 | IPv4 UDP |

- Toplam 5 paket ve 700 bayt. Ortalama 700 / 5 = **140 bayt**. Giden 3 pakette 300 bayt, gelen 2 pakette 400 bayt var.
- Boyutlar 100–200 bayt aralığında. Varyans (3 × 40² + 2 × 60²) / 5 = 2.400. Standart sapma yaklaşık **48,99 bayt**.
- İlk ve son paket arası 8 saniye. Beş paket arasında dört boşluk var. Hepsi 2 saniye olduğundan en küçük, en büyük ve ortalama aralık 2, standart sapma 0.
- TCP oranı 3 / 5 = 0,60. UDP oranı 2 / 5 = 0,40. Diğer beş protokol grubu sıfır.

**Özel durum.** Kaynak ve hedef aynı adres ise paket o cihazın genel toplamına bir kez, iki yön sayacına da birer kez girer. Bu yüzden “gelen + giden = toplam” her kayıt için geçerli bir kontrol değildir.

## 08 · Modele hangi bilgiler veriliyor?

Bir **özellik** modelin kullanacağı tek bir sayıdır. **Şema** sayıların anlamını, hesaplama yöntemini ve sırasını tarif eder. Aynı sayıları yanlış sütunlara vermek hesaplamayı çalışır halde bırakıp tahminleri bozabilir.

### Panelin v5 şeması

| Sıra | Grup | Sayılar ve işlevi |
| --- | --- | --- |
| 1–3 | Hacim | Paket sayısı, yakalanan toplam bayt, ortalama boyut. Cihazın ne kadar trafik ürettiğini veya aldığını özetler. |
| 4–7 | Yön | Giden ve gelen paket adedi, giden ve gelen bayt. Gönderme ile alma davranışını ayırır. |
| 8–10 | Boyut | En küçük, en büyük ve standart sapma. Aynı ortalamaya sahip farklı boyut dağılımlarını ayırabilir. |
| 11–15 | Zamanlama | Etkin süre ve art arda paketler arasındaki sürenin en küçük, en büyük, ortalama ve standart sapma değerleri. |
| 16–22 | Protokol | IPv4 TCP, UDP, ICMP, diğer IPv4, ARP, IPv6, diğer bağlantı katmanı oranları. Her paket bir gruba girer. |

[Kesin sütun sırası](../configs/final-test-v1.json) · [Zaman istatistikleri](../scripts/timing_features.py) · [Protokol grupları](../scripts/protocol_features.py)

### Kimlik bilgilerini neden ayırıyoruz?

MAC adresi gruplama ve gerçek etiketi bulma, mutlak zaman pencereleme, dosya kimliği iz sürme, cihaz adı ise doğru cevabı belirleme içindir. Bu alanlar eğitim özelliklerine verilirse modelin trafik yerine belirli bir kaydı tanıması kolaylaşır. Model yalnızca yukarıdaki sayıları görür. Aynı fiziksel cihaz ve ağ ortamına özgü alışkanlıklar yine de öğrenilebilir.

### DNS ve hedef bilgilerine ne oldu?

DNS bir alan adının karşılık geldiği ağ adresini bulmaya yarar. Hedef port, trafiğin hangi hizmete yöneldiğini anlamaya yardımcı olur. [DNS deneyinde](../scripts/dns_target_features.py) dışarı giden farklı IPv4 hedefleri, taşıma katmanı hedef portları, DNS sorgu paketleri ve farklı sorgu adları sayıldı. Alan adı veya IP dizisi modele taşınmadı. Görülebilen UDP/53 sorguları sınırlı bir alt kümedir. Şifreli DNS, mDNS ve IPv6 hedefleri bu sayımı aşabilir. Sıfır gözlem cihazın hiç DNS kullanmadığını kanıtlamaz.

Yön oranları da [ayrı bir deneyde](../reports/echo-robustness-v2.json) incelendi. Bu özellikler araştırma kapsamının parçası. Paneldeki 22 sayıya eklenmediler.

## 09 · Model seçimi ve güven eşiği

Bir karar ağacı, paket boyutu veya protokol oranı gibi değerler üzerinde art arda sorular sorar. **Random Forest (RF)** farklı örnek ve özelliklerle çok sayıda ağaç kurar, ağaçların sınıf olasılıklarını ortalar. **XGBoost** ağaçları sırayla ekler. Her yeni ağaç mevcut yapının tahmin hatasını azaltmayı hedefler. İki yöntem de sekiz sınıfa puan verir.

### İlk karşılaştırma ne gösterdi?

23 Eylül'de 11.455 eğitim ve 24 Eylül'de 11.450 doğrulama penceresi kullanıldı. Her satırda iki aile aynı örnekleri ve özellikleri gördü. Değerler bilinen cihazlarda, ret uygulanmadan ölçülen **doğrulama Macro-F1** skorlarıdır.

| Şema ve kayıtlı karşılaştırma | Özellik | RF | XGBoost |
| --- | ---: | ---: | ---: |
| [v3 · Boyut ve yön](../reports/baseline-model-comparison.csv) | 10 | %89,56 | %89,60 |
| [v4 · Zamanlama eklendi](../reports/timing-model-comparison.csv) | 15 | %90,72 | %90,94 |
| [v5 · Protokoller eklendi](../reports/protocol-model-comparison.csv) | 22 | %90,95 | %91,15 |
| [v6 · DNS ve hedefler eklendi](../reports/dns-target-model-comparison.csv) | 26 | %90,94 | %90,77 |

### XGBoost'un skoru yüksekken neden RF?

Kapalı kümede model sekiz etiketten birini vermek zorundadır. Açık kümede bunların dışında bir cihaz da gelebilir. Kalibrasyon, yüksek puanların gözlenen doğrulukla daha iyi uyuşması için skorları ayarlar. [Kalibrasyon deneyinde](../reports/calibration-v1.json) eğitim gününün son altı saati ayrıldı. Bu yüzden üstteki ağırlıklarla birebir sonuç beklenmez. [Seçim kuralı](../configs/calibration-v1.json) genel ve sınıf başına yanlış reddi %5 ile sınırladı. Uygun seçenekler arasında öncelik bilinmeyen türlerin eşit ağırlıklı yakalanma oranıydı.

| 24 Eylül ilk yarısı | Eşik | Bilinmeyen macro recall | Bilinen yanlış ret |
| --- | ---: | ---: | ---: |
| Ham RF | 0,50 | %93,39 | %1,56 |
| Sıcaklıkla kalibre RF | 0,50 | **%96,02** | %1,98 |
| Ham XGBoost | 0,53 | %21,03 | %1,26 |
| Sıcaklıkla kalibre XGBoost | 0,51 | %48,79 | %1,17 |

RF daha fazla yabancı pencere yakaladı. Karşılığında bazı bilinenleri de geri çevirdi. Sonraki yarıda Echo sınırı aşılınca sonuç kaydedildi, o yarıya göre yeniden eşik seçilmedi.

## 10 · Kararın tekrar izlenebilmesi

### Hangi veri ne zaman kullanılabildi?

| 2016 kayıt günü | Rol | Karara etkisi |
| --- | --- | --- |
| 23 Eylül, ilk 18 saat | 8.596 bilinen pencere | Sekiz sınıfı ayıran RF ağaçları öğrenildi. |
| 23 Eylül, son 6 saat | 2.859 bilinen pencere | Sıcaklık değeri öğrenildi. |
| 24 Eylül, ilk yarı | Seçim | HP Printer ve TP-Link Smart plug bilinmeyen örnekleriydi. Model ve eşik karşılaştırıldı. |
| 24 Eylül, ikinci yarı | Sonraki kontrol | Bilinmeyen F1 %81,97, genel yanlış ret %4,38. Echo'da 222 / 719 = %30,88. Sınıf sınırı aşıldı. |
| 25 Eylül | Tek nihai ölçüm | Bilinmeyen türleri Netatmo weather station ve Triby Speaker. Önceki günlerde eşik seçimine katılmadılar. |

Gün adları kaynak kayıtlarını ifade eder. Örneğin son dosyada ilk UTC dakika 24 Eylül 14.00, son dakika 25 Eylül 13.59'dur. Dosya daha önce envanter ve özellik üretimi için işlendi. Model başarısı, karar sabitlendikten sonra 15 Aralık 2026'da bir kez ölçüldü.

### Panelin gerçekte kullandığı paket

- [Panel kararı](../reports/calibration-v1-decision.json) geliştirmedeki geçici durumu korur. [Nihai karar](../configs/final-test-v1.json) ayrı, dondurulmuş kayıttır. İkisinin model özeti, 22 sütunu, sınıfları, sıcaklığı ve eşiği eşleşir.
- `models/rf-calibration-v1.joblib` dosyasının SHA-256 özeti aşağıdadır. Bu değer dosyanın hangi sürümünün kullanıldığını denetler.

`b7bf5802f5560fa74172a405155a86e0f2efba421309de5085c3b06a3ddcb6a3`

[Olasılık sütunları](../scripts/open_set.py) modelin `classes_` alanından okunur. Sayısal kod varsa kayıtlı kodlayıcı ile cihaz adına çevrilir. Gerçek sıra **Amazon Echo → Belkin Wemo switch → Belkin wemo motion sensor → Dropcam → Netatmo Welcome → Samsung SmartCam → Smart Things → Withings Smart Baby Monitor**. Yapılandırmadaki bilinenler listesi Samsung ile başlar. İlk olasılığı ona atamak sistematik etiket hatası üretirdi.

[Kalibrasyon](../scripts/probability_calibration.py) her olasılığı en az 10⁻¹² alır, 1 / T kuvvetine yükseltir ve toplamı yeniden 1 yapar. T = 1,202956621359951. Sıra korunur, skorlar yumuşar. En yüksek skor **0,50 altında** reddedilir. Eşitlikte kabul edilir. Bu skor cihazın güvenli olma olasılığını ölçmez.

## 11 · Nihai sonucu sayılardan yeniden kurmak

[Hazırlama kaydı](../reports/final-test-v1-features.json) 537.650 paketten 19.536 etiketli satır üretildiğini gösteriyor. Kapsam dışı 6.058, sınırdaki 19 ve beşten az paketli 622 satır çıkınca **12.837** pencere kalıyor. [Kayıtlı sonuçtaki](../reports/final-test-v1.json) sayıları iki karar grubunda toplayabiliriz.

| Gerçek grup | Bilinen kabulü | Bilinmeyen adayı | Toplam |
| --- | ---: | ---: | ---: |
| Sekiz bilinen | 11.380 | 85 | 11.465 |
| Netatmo weather station | 36 | 458 | 494 |
| Triby Speaker | 1 | 877 | 878 |
| Toplam | 11.417 | 1.420 | 12.837 |

“Bilinen kabulü” sütununda yanlış bilinen etiketi alan pencereler de var. Örneğin sensörün anahtar sanılması ayrı bir sınıflandırma hatasıdır.

### İki başarı sorusu

**Bilinenin türü doğru mu?** Her sınıf için doğru tahminlerin kesinliği ve yakalama oranı hesaplanır. F1 bu ikisinin harmonik ortalamasıdır. Macro-F1 sekiz sınıfın F1 değerlerine eşit ağırlık verir. Ret öncesinde **%93,55**, ret sonrasında **%93,48** elde edildi. Ret sonrası hesapta reddedilen bilinenler kendi sınıfı için kaçırılmış örnektir.

**Yabancı olan işaretlendi mi?** Burada pozitif olay bilinmeyen bir pencerenin reddedilmesidir. İki yabancı sınıf birlikte ele alınır.

| Ölçüt | Elle kontrol | Sonuç |
| --- | --- | ---: |
| Precision · İşaretlenenlerin kaçı gerçekten yabancı? | 1.335 / (1.335 + 85) | %94,01 |
| Recall · Yabancıların kaçı yakalandı? | 1.335 / (1.335 + 37) | %97,30 |
| Bilinmeyen F1 | 2 × 1.335 / (2 × 1.335 + 85 + 37) | %95,63 |
| Bilinen yanlış ret oranı | 85 / 11.465 | %0,74 |

### Bir saniyelik hedef

[Ölçüm](final-evaluation.md) Windows 11, i7-14650HX, tek iş parçacıklı RF, sabit tohum 42, 10 ısınma ve 200 ayrı tek satır `predict_proba` çağrısı kullandı. Medyan **17,23 ms**, p95 **19,94 ms**, en yüksek **23,07 ms**. Çağrıların yaklaşık %95'i 19,94 ms içinde bitti. Dosya okuma ve CSV üretimi toplam **112,37 saniye** sürdü. Model yükleme, kalibrasyon, eşik, kuyruk, HTTP ve tarayıcı süresi model ölçümüne dahil edilmedi.

## 12 · Yüksek skor hangi hataları gizleyebilir?

### Aynı cihazlar, farklı günler

| [Kayıtlı karşılaştırma](temporal-check.md) | 25 Eylül · Nihai | 26 Eylül · Ek | 27 Eylül · Ek |
| --- | ---: | ---: | ---: |
| Bilinen Macro-F1, ret öncesi | %93,55 | %88,63 | %71,64 |
| Bilinmeyen precision | %94,01 | %73,00 | %48,76 |
| Bilinmeyen recall | %97,30 | %97,61 | %97,46 |
| Bilinmeyen F1 | %95,63 | %83,53 | %65,00 |
| Bilinen yanlış ret | %0,74 | %4,36 | %12,31 |

27 Eylül'de model yabancıların çoğunu hâlâ yakaladı. Fakat işaretlenen 2.750 pencerenin 1.409'u bilinen cihazlara aitti. Bir operatör her pencereyi ayrı incelese yarıdan fazlası yanlış ret olurdu. O gün SmartCam'e ait 1.438 pencerenin 1.306'sında ret öncesi tahmin Echo idi.

### Belkin ve Echo farklı sorunlar

**Belkin.** [Nihai testteki](final-evaluation.md) 728 bilinen sınıflandırma hatasının 703'ü anahtar ile hareket sensörü arasındaydı. Anahtarda F1 %75,74, sensörde %73,69 oldu. İkisi de %85'in altında. Genel hedefin geçilmesi her sınıfın bu düzeye ulaştığını göstermiyor.

**Echo.** İlk eğitim gününün maksimumu dakikada 217 paketti. 24 Eylül'ün kontrol yarısında bu değeri aşan 216 pencere vardı. 25 Eylül'ün en yüksek değeri 211'di. Yoğun koşul testte görülmedi. [Yön ve boyut denemesi](../reports/echo-robustness-v2.json) yoğun grupta iki modelde de doğru kabul sağlayamadı.

**Eşiği tek başına değiştirmek neden yetmiyor?** Reddedilen 222 Echo penceresinin 216'sında modelin ilk tercihi Netatmo Welcome'dı. Daha düşük eşik bu hatalı tercihlerin bir kısmını doğrudan kullanıcıya gösterebilir. Eşiği yükseltmek de doğru bilinenlerin reddini artırabilir. Türü ayırt etme ve düşük güveni yönetme birlikte izlenmeli.

Bu üç gün ayrı tutulur. Yan yana incelemek yararlıdır. Bu günlere göre eşik seçmek veya aynı kaydı bağımsız test diye yeniden puanlamak gelecekteki başarı iddiasını zedeler.

## 13 · Yeni modeli neden panele almadık?

### Daha fazla gün ne kazandırdı?

[13 günlük eğitim](thirteen-day.md) 23 Eylül ile 28 Eylül–9 Ekim kayıtlarını kullandı. 10 Ekim kalibrasyona, 11 Ekim doğrulamaya ayrıldı. İkinci yarıda RF, görülen yedi sınıfta %91,45, sabit sekiz sınıfta %80,02 Macro-F1 aldı. Withings örneği olmadığından sekizli hesapta o sınıfa sıfır yazıldı. İki ortalama farklı soruları yanıtlıyor.

[43 günlük deney](../reports/extended-development-v1.json) 15 Ekim–13 Kasım'ı ekledi. 14–17 Kasım kalibrasyon, 18 Kasım–31 Aralık geliştirme kontrolü oldu. Aşağıdaki sayılar aynı 222.619 kontrol penceresinde ölçüldü. Yine Withings yoktu.

| Aday | Bilinen Macro-F1, 7 sınıf | Bilinmeyen F1 | Yanlış ret | Yoğun Echo doğru / 202 |
| --- | ---: | ---: | ---: | ---: |
| 13 gün RF, özgün | %88,75 | %94,63 | %1,43 | 12 |
| 43 gün RF, v5 | %90,23 | %71,85 | %0,69 | 34 |
| 43 gün XGBoost, v5 | %91,81 | %16,68 | %0,12 | 44 |
| [43 gün RF, v9](../reports/relative-timing-v1.json) | %90,15 | %95,34 | %0,36 | 21 |

V9, zaman aralıklarını ortalamaya göre ölçekledi ve başka özellikleri de değiştirdi. V5'e göre yoğun Echo'da yanlış kabul 115'ten 12'ye indi, fakat ret 53'ten 169'a çıktı. Belkin karışmaları 14.649'dan 14.800'e yükseldi. [Altı koşuldan](../configs/relative-timing-v1.json) yalnızca bilinmeyen F1 ve yanlış ret bütçesi sağlandı. Bu kontrol daha önce görülmüş geliştirme verisidir.

### Farklı dönem ve ağda ne oldu?

- [Ocak ve Şubat 2017](iotraffic-2017.md) toplam 308.354 pencere içerdi. Beş dakikalık geçmiş Ocak'ta RF'nin Belkin karışmalarını %56,21 azalttı. Şubat'ta iki Belkin yoktu. RF, 199 yoğun Echo dakikasının ikisini doğru kabul etti.
- [İki RF kuralı](rejection-transfer.md) 43 günlük model Belkin dediğinde 13 günlük modelden de kabul kontrolü istedi. [YourThings](yourthings-transfer.md) üzerindeki 4.468 pencerede, tek 43 günlük RF'ye göre iki ek doğru ret karşılığında 193 ek bilinen reddedildi. Yanlış ret iki RF'de %62,47, mevcut panelde %58,07 oldu.
- 10 Nisan 2018'de dört bilinen eşleşme ve bir TP-Link prizi vardı. Donanım eşdeğerliği belirsiz. Etiketli ve etiketsiz VLAN görünümleri toplanmadı. Hiçbir yöntem SmartThings için doğru kabul üretemedi. Bu kayıt da artık görülmüş durumda.

## 14 · Tarayıcıdan arka plan işçisine

**API**, tarayıcıyla sunucunun hangi istekleri ve yanıtları paylaşacağını tanımlar. Bir dosyanın işlenmesi uzun sürebileceği için yükleme yanıtı bir iş kimliği taşır. Kullanıcı sonucu aynı kimlikle sonradan isteyebilir. HTTP bu iletişim için kullanılan protokoldür. POST yeni iş gönderir, GET mevcut bilgiyi okur. JSON, alan adlarını ve değerlerini birlikte taşıyan bir metin biçimidir.

| [FastAPI işlemi](../backend/app/main.py) | İstek ve yanıt |
| --- | --- |
| `POST /analyses` | Dosya baytları `application/octet-stream` gövdesinde, kaynak adı `X-Capture-Name` başlığında gelir. HTTP 202, iş kimliği ve `queued` döner. |
| `GET /analyses/{id}` | Kimliğe ait durumu ve varsa hata kodunu getirir. Panel iş sürerken yaklaşık 1,5 saniye arayla yeniden sorar. |
| `GET /analyses/{id}/result` | Tamamlanan işin JSON sonucunu verir. İş bittiyse tekrar tahmin yapmadan okunur. |

Üç işlemde de istemci her isteğe gizli bir erişim anahtarı, yani Bearer token ekler. Panelle paketlenmiş modda aynı uçlara `/api` önekiyle de erişilir. Dosya adı veya uzantısına tek başına güvenilmez. İlk dört baytın PCAP veya PCAPNG işaretlerinden biri olması aranır. Gerçek çerçevelerin okunabilirliği analiz sırasında anlaşılır.

### İşin yaşam döngüsü

1. Sunucu kapasite ayırır. Yükleme sırasında iç durum `uploading` olur. Dosya parça parça geçici dizine yazılır. Sınır **512 MiB**. Yüklenen, bekleyen ve çalışan toplam en fazla dört bitmemiş iş vardır.
2. Kabul edilen iş `queued` durumuna geçer. Uygulama içindeki tek işçi sıradaki işi `running` yapar. Ayrı bir kuyruk sunucusu kullanılmaz.
3. İşçi [analiz betiğini](../scripts/analyze-capture.py) alt süreçte başlatır. Betik okuyucuyu çağırır, geçici CSV'yi okur ve modelin sonucunu JSON'a yazar. Her analizde yeniden süreç ve model açmanın maliyeti vardır.
4. Son durum `completed` veya `failed` olur. Normal kapanışta geçici dosyalar temizlenir. Büyük bir dosyanın pencere tablosu ve sonucu bellekte yine yer kaplar.

### Hata ile bilinmeyen kararı nasıl ayrılır?

401 kimlik doğrulama, 413 fazla büyük dosya, 415 uygunsuz gövde türü, 429 dolu sıra, 404 bulunamayan iş, 409 hazır olmayan sonuç anlamına gelir. Bir ayrıştırma hatası işi başarısız kılabilir. “Bilinmeyen adayı” ise başarıyla işlenmiş bir pencerenin model kararıdır.

## 15 · Veritabanı ve panel neyi hatırlıyor?

**SQLite** veriyi yerel bir dosyada tutar. Windows demosunda ayrı bir veritabanı sunucusu kurmayı gerektirmez. **PostgreSQL** ayrı bir sunucudur. Uygulama bağlantı ayarıyla bu sunucuya gider. İki yol aynı [kayıt arayüzünü](../backend/app/analysis_store.py) kullanır. Başlangıçta birini seçmek eski kayıtları diğerine taşımaz. SQL, tablolardaki satırları saklamak ve sorgulamak için kullanılan dildir.

### Bugünkü veri modeli

| `analyses` alanı | İçerik ve amaç |
| --- | --- |
| `id` | Tekil iş kimliği. Kullanıcı aynı işi tekrar açabilir. |
| `status` | İç yükleme aşaması ve işin durumu. |
| `result` | Metin olarak JSON. Aday, şema, eşik, karar bilgileri ve tüm pencereler aynı sonuçta. |
| `error` | Başarısızlık veya kesinti kodu. |
| `finished_at` | Bitiş sırasını belirleyen zaman. Paketin yakalandığı tarih farklıdır. |

Tamamlanan ve başarısız olan **son sekiz iş birlikte** saklanır. Dokuzuncu iş bittiğinde en eski bitmiş iş kapsam dışına çıkar. Yeniden başlatmada yarım yüklemeler temizlenir. Kuyruktaki veya çalışan yarım işler `analysis_interrupted` olur. Yeniden çalıştırılmaz.

### Kullanıcı ne görür?

[Panel](../frontend/src/main.jsx) sonuç satırlarını tarayıcıda süzer ve sayfalar. Bir MAC seçildiğinde [geçmiş işlevi](../frontend/src/device-history.js) yalnız o analizin satırlarını en yeniden eskiye dizer. En yeni satır puanlanmamışsa son puanlanmış karar ayrıca bulunur.

| Pencere durumu | Tür ve skor | Nasıl yorumlanır? |
| --- | --- | --- |
| `boundary_window` | İkisi de boş | Analizdeki ilk veya son etkin zaman dilimi eksik olabilir. |
| `insufficient_data` | İkisi de boş | İç dakikada beşten az paket vardır. |
| `unknown_candidate` | Yalnız skor | En yüksek kalibre skor 0,50 altında. |
| `known` | Tür ve skor | Kabul edilen en yüksek puanlı sınıf. |

Özetler pencere sayar. Farklı dosyalarda tekrar görülen aynı MAC için otomatik geçmiş birleştirme yoktur. Tek JSON, sonucu kimlikle geri açmayı basitleştirir. Çok sayıda analizde belli tarihteki düşük güvenli cihazları aramak için ek sorgu ve kayıt tasarımı gerekir.

## 16 · Kullanılan teknolojiler ve kurulum

| Teknoloji | Bu projedeki rolü ve ilk formla ilişkisi |
| --- | --- |
| Python 3.14 ve Scapy 2.8 | Veri işleme ve PCAP okuma. Formdaki Scapy veya pyshark seçeneklerinden Scapy kullanıldı. |
| Python `csv`, NumPy 2.5, SciPy 1.18 | CSV satırlarını okur, sayısal matrisleri hazırlar ve kalibrasyon parametresini arar. Formda geçen pandas bağımlılıklarda yok. İşlev başka araçlarla sağlandı. |
| scikit-learn 1.9 ve XGBoost 3.4 | Ağaç modellerinin eğitimi, tahmin ve değerlendirme. XGBoost araştırma ortamında. Çalışan RF için XGBoost kurulumu gerekmiyor. |
| joblib 1.6 ve UBJ | joblib, model ve açıklayıcı bilgileri taşır. XGBoost'un yerel UBJ dosyasındaki kodların adlara eşlenmesi için kodlayıcı veya etiket kaydı da gerekir. |
| FastAPI, Uvicorn ve psycopg 3 | HTTP uçlarını tanımlar, Python uygulamasını sunar ve PostgreSQL bağlantısını kurar. SQLite desteği Python'da bulunur. |
| React 19 ve Vite 8 | Tarayıcı bileşenlerini, durum değişimini ve derlemeyi yönetir. Projede Recharts ve Chart.js kullanılmıyor. Grafik gereksinimi açık. |
| Node.js 24, Docker ve Compose | Paneli derler, çalışma ortamını ve iki servisin nasıl başlatılacağını tarif eder. |
| Git ve GitHub Actions | Değişiklikler, kararlar ve raporları sürümler. Temiz ortamda otomatik kontroller çalışır. |

[Çalışma paketleri](../requirements-runtime.txt) · [Eğitim ve test paketleri](../requirements.txt) · [Arayüz paketleri](../frontend/package.json) · [İmaj](../Dockerfile)

### İki çalıştırma yolu

**Windows.** Python ortamı, npm ve doğrulanmış model hazırken `.\scripts\start-local.ps1` paneli derler, gerekirse yerel token üretir, Uvicorn ile panel ve API'yi `127.0.0.1:8000` adresinde sunar. Varsayılan depolama SQLite'tır.

**Compose.** Docker uygulamayı bağımlılıklarıyla birlikte bir imajda paketler. Konteyner bu imajın çalışan örneğidir. Compose uygulama ile veritabanını birlikte yönetir. [Kurulumda](demo.md) yerel modele ek olarak `IOT_API_TOKEN` ile `IOT_DB_PASSWORD` tanımlanır. `docker compose up --build --wait` PostgreSQL 18'in hazır olmasını bekleyerek uygulamayı başlatır. Model salt okunur bağlanır. Veritabanı kalıcı birimde yaşar. İki çalışma yolu aynı portu kullandığından birlikte açılmaz.

## 17 · Veri kaynakları, gizlilik ve sınırlar

Bir kaynağa erişilebilmesi, sürümün doğrulanması ve bir çıktının yeniden yayımlanabilmesi farklı konular. Buradaki inceleme görülebilen kayıtları ve teslim için eksik kanıtları ayırır. Hukuki uygunluk kararı vermez.

### Üç veri kaynağı

| Kaynak | Neden kullanıldı? | Belgelenen ve açık kalan konu |
| --- | --- | --- |
| [UNSW IoT Traffic Traces](https://iotanalytics.unsw.edu.au/iottraces.html) | Günlük 2016 dosyaları ve cihaz listesi, ilk deneyin zaman ve etiket ayrımını mümkün kılıyor. | Kaynak sayfasında MIT-0 başlığı bulunuyor. Metin yazılım ve belgelerden söz ediyor. [Proje kaynak notundaki](dataset.md) atıfla birlikte kullanılan veri dosyalarının kapsamı kayda geçirilmeli. |
| [UNSW IoTraffic, Dryad](https://datadryad.org/dataset/doi%3A10.5061/dryad.w0vt4b94b) | Daha uzun dönemler ve cihaz başına kayıtlar. 2025 yayın yılının trafik tarihiyle karıştırılmaması gerekir. | Wannigama, Sivanathan ve Habibi Gharakheili'nin veri kaydı ile [arşiv doğrulaması](iotraffic-2017.md) izlenebiliyor. Örtüşen günlerin bağımsız örnek sayılmaması ve kullanılan sürümün koşullarının kaydedilmesi önemli. |
| [YourThings](https://yourthings.info/data/) | Başka bir laboratuvar, farklı trafik hacmi ve kısmi cihaz eşleşmesi. | Kaynak sayfası iki yayına atıf istiyor. [Deney belgesinde](yourthings-transfer.md) ikisi de anılıyor. İncelenen sayfadaki indirme bağlantısı tek başına tüm türevlerin paylaşım koşullarını açıklamıyor. |

### Hangi bilgiler dışarı çıkabilir?

- Modelin MAC adresini özellik olarak kullanmaması, uygulamanın MAC'i saklamadığı anlamına gelmez. Panel sonucunda adres ve zaman bulunur. Ham PCAP, modele hiç gitmeyen içerik de barındırabilir.
- Ham PCAP'lar, model ağırlıkları, token ve yerel veritabanı Git dışında. Bununla birlikte Git'te izlenen 23, 24 ve 25 Eylül cihaz envanteri CSV'lerinde MAC ve ilk/son görülme alanları var. Bunlar kaynak veri setinin envanterleridir. Eski raporlar bu incelemede değiştirilmedi.
- Yerel API analiz uçlarında paylaşılan token kullanır. Tarayıcı kalıcı depolamasına yazılmaz. Geliştirme ve demo, yerel adresle sınırlı tutulur.

**Teslim önerisi.** Kaynak başına sürüm, atıf, kullanım amacı, izin kapsamı, paylaşılabilecek özetler ve saklama süresini tek tabloda belgeleyin. Sunum ve ekran görüntülerinde sentetik örnekleri tercih edin.

## 18 · Nasıl gösterilir ve nasıl doğrulanır?

### İlk kez gösterecek kişi için prova

1. [Ortam ve model ön koşullarını](demo.md) kontrol et. Hazır Windows ortamında proje kökünden `.\scripts\start-local.ps1` çalıştır. Tokenı ekrana yansıtmadan yerel panelde kullan.
2. İkinci PowerShell oturumunda aşağıdaki ilk komutla sentetik dosyayı üret. Panelde dosyayı seç, analizi başlat ve iş kimliğini kaydet. Hedef dosya daha önce oluşturulmamış olmalı.
3. İki adres, altı pencere ve iki puanlanmış satır bekle. İlk ve son dakikadaki dört satırda puan yok. Bir MAC'i seç, üç satırını göster. Geri dön ve kayıtlı kimliği tekrar aç.
4. İkinci komutla otomatik provayı çalıştır. Bu kontrol geçici bir uygulama ve SQLite dosyası kullanır. Sınıfın doğru tahmin edildiğine dair kanıt üretmez.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.verify_demo --write-capture data/interim/demo.pcap
.\.venv\Scripts\python.exe -m scripts.verify_demo
~~~

### Bu incelemede doğrulananlar

| Kontrol | Gözlenen sonuç |
| --- | --- |
| [Python testleri](../tests/) ve bağımlılıklar | 123 testin 121'i yerelde geçti. Ayrı PostgreSQL test bağlantısı olmadığı için ikisi atlandı. `pip check` sorun bildirmedi. |
| [JavaScript](../frontend/tests/) ve panel | İki cihaz geçmişi testi ve Vite üretim derlemesi geçti. |
| [Sentetik demo](../scripts/verify_demo.py) | İki cihaz, altı pencere, iki puanlama ve veritabanını yeniden açınca aynı sonuç doğrulandı. |
| Elle hesap ve dosya kontrolü | Bölüm 07'deki beş paket sentetik PCAP'a yazıldı. Okuyucunun 22 değeri de hesapla eşleşti. Model dosyası özeti, etiket sırası, kalibrasyon, eşik ve nihai sayımlar kontrol edildi. |
| [GitHub Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50656321709) | `049e585` için PostgreSQL hizmetiyle testler, panel derleme, Compose yapılandırması ve imaj derleme adımları başarılı. |

Bu turda tarayıcıda elle etkileşim veya çalışan Compose servisleriyle yeni bir kalıcılık deneyi yapılmadı. [17 Aralık kontrolü](demo.md) iki konteyner yeniden oluşturulduğunda aynı analizin geri geldiğini belgeliyor. Gerçek test kayıtları yeniden puanlanmadı.

## 19 · Teslim için önerilen sıra

**Öneri** — Çalışan RF'yi ve 0,50 eşiğini koruyup önce paneldeki eksikleri tamamlayın. Bu seçim, mevcut modelin başka ağlarda yeterli olduğu anlamına gelmiyor. Aşağıdaki maddeler yeni geliştirme önerileridir.

| Sıra | İş | Bittiğini nasıl anlarız? |
| --- | --- | --- |
| 1 | F3 ve F4 için pencere ve uyarı tanımını netleştir | 0,49 bir aday ve bir uyarı oluşturur. 0,50 kabul edilir. Sınırdaki veya dört paketli pencere gerekçesiyle görünür, uyarı oluşturmaz. Aynı sonuç yeniden açıldığında uyarı çoğalmaz. |
| 2 | Cihaz özeti ve uyarıyı kalıcı, sorgulanabilir yap | Analiz kimliği, cihaz, pencere UTC zamanı, karar, skor, eşik ve model sürümü izlenebilir. İki depolama yolunda aynı örnek aynı sonucu verir. Sekiz iş sınırının uyarılara etkisi açıkça belgelenir. |
| 3 | F5 için ortak filtreler ekle | Tür, karar, güven alt ve üst sınırı, başlangıç ve bitiş zamanı birlikte çalışır. Zaman, paketin penceresine göre uygulanır. Puansız kayıtlar sıfır güven sayılmaz. |
| 4 | F6 için iki grafik ve sayım kuralı ekle | Tür dağılımında bir MAC için son puanlanmış karar tek kez sayılır. Zaman grafiği aday pencereleri sayar. Bir MAC'in üç uyarısı, bir cihaz ve üç olay olarak görünür. Filtreler tablo ve grafikleri birlikte değiştirir. |
| 5 | N4 ve N5 için teslim kanıtlarını tamamla | Kaynak ve paylaşım koşulları kayıtlı, sunum verisi gözden geçirilmiş, temiz kurulumda model özeti doğrulanmış ve sentetik sonuç yeniden açılabilmiş olmalı. |

### Araştırmanın devam noktası

[Yeni bir bağımsız karşılaştırma](paired-rf-validation.md) için ayrı bir ortam, doğrulanmış cihaz eşleşmeleri, Withings, Dropcam, her iki Belkin ve yeterli yoğun Echo örneği aranmalı. Kapsam ve dosya özetleri tahminden önce kaydedilmeli. Mevcut sonuçlar yeniden seçim için kullanılmamalı.

**Korunan ayrım.** 25–27 Eylül, Ocak–Şubat 2017 ve 10 Nisan 2018 daha önce değerlendirildi. 12 Ekim 2016 ile Mart–Nisan 2017 kapalı kalıyor. Güncel işlem geçmişi [proje kaydında](PROJECT_STATUS.md), ilk deneyin kuralları [protokolde](experiment-protocol.md).

**Sunumda savunulabilecek sonuç** — Sistem, etiketli kayıtlarda cihaz tanımayı ve düşük güvenli pencereleri ayırmayı gösterdi. Farklı günlerde ve farklı ağda artan yanlış retler, gerçek kullanım için en önemli açık sorudur.
