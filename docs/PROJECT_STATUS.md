# IoT cihaz tanıma: proje ve ilerleme dosyası

**Durum tarihi** 22 Aralık 2026. **Başlangıç ölçümlerinin kod sürümü** `aa2aa66`.

**Son durum** — [Panelde](../frontend/README.md) analiz başına cihaz envanteri,
kalıcı uyarılar, ortak filtreler, tüm sütunlarda iki yönlü sıralama,
karar gerekçeleri ve iki grafik hazır. [Temiz Compose provasında](demo.md)
PostgreSQL kayıtları iki konteyner yeniden oluşturulunca da korundu.
[F3 kabul önerisi](window-acceptance.md) her gözlenen pencere için
beklenen çıktıyı tanımlar. Kontroller ve sonraki adımlar bölüm 13'te.

[Gereksinim tablosu](requirements.md) 11 gereksinimi uygulama ve ölçümlerle
karşılaştırır. F3 için kabul ölçütü ve [N4 kapsamında](data-sharing.md)
MAC içeren dört eski CSV'nin paylaşım koşulları açık. [20 Aralık incelemesi](project-review.md)
önceki uygulamayı ve hesap örneklerini belgeler.

**20 Aralık model kararı** — [Göreli zamanlama denemesinde](../reports/relative-timing-v1.json)
bilinmeyen F1 yükseldi. Yoğun Echo ve Belkin sonuçları geriledi.
İyileştirme turu tamamlandı. Panel aynı kaldı. Ayrıntılar bölüm 13'te.

[Sınırlı YourThings karşılaştırmasında](yourthings-transfer.md)
iki RF'nin yanlış ret oranı %62,47 oldu. Mevcut panel modelinde de
%58,07 ile bütçe aşıldı. Panel değişmedi. 10 Nisan 2018 puanlandı.
[Tam doğrulama](paired-rf-validation.md) için hâlâ ayrı veri gerekiyor.
GitHub gönderimleri ve devam noktası bölüm 13'te.

[Ocak ve Şubat 2017 değerlendirmesi](iotraffic-2017.md) tamamlandı.
308.354 pencere puanlandı. Ocak'ta beş dakikalık geçmiş kuralıyla RF'nin
Belkin karışmaları %56,21 azaldı. Şubat'ta iki Belkin de yoktu. RF,
199 yoğun Echo penceresinden yalnızca ikisini doğru kabul etti.
Yeni model seçilmedi. Panel aynı kaldı. 12 Ekim 2016 ve Mart–Nisan 2017
kapalı. Sonraki çalışma ve GitHub durumu bölüm 13'te.

[Belkin geçmişi denemesinde](belkin-history.md) 11 Ekim ikinci bölümünde
RF'nin kabul ettiği anahtar ve sensör karışmaları 413'ten 12'ye indi.
Bu sonuç aynı doğrulama verisinde sonradan yapılan bir incelemeye aittir.

[13 günlük eğitim ve doğrulama](thirteen-day.md) tamamlandı. 11 Ekim'in
ikinci yarısında RF gözlenen yedi sınıfta %91,45, sabit sekiz sınıfta %80,02
Macro-F1 aldı. Seçimde iki model de sabit %85 hedefinin altında kaldı.
Panel değişmedi. 12 Ekim kapalıdır. Devam noktası bölüm 13'te.

[Nihai değerlendirme tamamlandı](final-evaluation.md). 25 Eylül kaydında
bilinen Macro-F1 %93,55, bilinmeyen F1 %95,63 ve yanlış ret %0,74 oldu.
Ölçüm tekrar edilmeyecek. Aşağıdaki deney geçmişinde geçen kapalı test ve
geçici karar ifadeleri ilgili geliştirme aşamalarına aittir.

[26 ve 27 Eylül ek değerlendirmesinde](temporal-check.md) aynı modelin
bilinen Macro-F1'i %88,63 ve %71,64 oldu. İkinci gün yanlış ret %12,31'e
çıktı. SmartCam ve Belkin için sonraki deneyde ayrı geliştirme verisi kullanıldı.

Zamanlama geliştirmesi `5334b33` tabanı üzerinde yapıldı; kod, deney ayarları,
doğrulama raporları ve bu devir notu birlikte sürümlenir. Ham veri ve modeller Git dışındadır.
6 Aralık protokol geliştirmesi `46a8729` tabanında yapıldı. 7 Aralık DNS/hedef
geliştirmesi `6bda5f4` tabanında ayrı deney olarak yürütüldü; başarı artışı sağlamadı.
İlk açık-küme eşik deneyi `8cc1ecd` tabanında yapıldı; seçilen RF/eşik geçici
adaydır, sonraki doğrulama yarısında yanlış ret bütçesi aşıldı.
`calibration-v1`, `5eb6f6d` tabanında ayrı ağırlıklar ve ham kontrollerle yapıldı;
toplam RF yanlış ret %4,38 olsa da Echo sınıfı %30,88 ile sınırı hâlâ aşıyor.

Bu belge kullanıcı ve projeyi devralacak agent'lar için hazırlanmıştır. Ölçülmüş sonuçları, mevcut uygulamayı, açık işleri ve devam noktasını bir araya getirir. Yeni çalışma başlatma talimatı değildir.

Depo: https://github.com/emincancebeci/iot-device-fingerprinting

## 1. Devralan kişi için kısa özet

- Proje, ağ trafiğinden IoT cihaz/model sınıfı tanıma ve eğitimde görülmeyen cihazları belirleme sistemidir.
- Yerel Python komutları, FastAPI ve ilk React/Vite paneli çalışıyor.
- UNSW'nin 2016 günlük kayıtlarından 23, 24, 25 Eylül dosyaları indirildi ve incelendi: toplam **2.283.957 paket**.
- 60 saniyelik cihaz pencereleri için 10 sayısal özellik çıkarıldı; **59.733 satır** ham paketlerden yeniden hesaplanarak doğrulandı.
- 8 bilinen sınıfla Random Forest ve XGBoost eğitildi. Her ikisi de 11.455 eğitim, 11.450 doğrulama penceresi kullandı.
- Başlangıç doğrulama Macro-F1: **RF %89,56**, **XGBoost %89,60**. Beş zamanlama özelliği eklenen yeni deneyde **RF %90,72**, **XGBoost %90,94**. Nihai test sonucu değildir.
- Yeni 15 özellikli şemanın 23/24 Eylül'deki **40.197 satırı** ham veriden bağımsız doğrulandı; eski sütunlar ve seçilen örnekler aynı. Başlangıç dosyaları korunuyor.
- Protokol oranları eklenen 22 özellikli v5 deneyinde doğrulama Macro-F1 **RF %90,95**, **XGBoost %91,15**. Aynı 40.197 satır bağımsız doğrulandı; ilk 15 sütun ve seçilen örnekler aynı. Artış küçük; RF Dropcam F1'i %98,82 → %94,38 geriledi. Eski 10/15 özellikli sonuçlar korundu.
- 26 özellikli v6 DNS/hedef deneyinde doğrulama Macro-F1 **RF %90,94**, **XGBoost %90,77**. v5'e göre fark −0,0083 / −0,3851 yüzde puanı: **iyileşme yok**. Yeni 40.197 satır bağımsız doğrulandı; eski 22 sütun/örnekler ve önceki bütün deney çıktıları korundu. v6 daha iyi model olarak seçilmedi; en yüksek mevcut doğrulama Macro-F1 hâlâ v5'te.
- 25 Eylül daha önce envanter ve özellik üretiminde işlendi. Eğitim ve seçim aşamalarından ayrı tutuldu. Dondurulmuş karar 15 Aralık'ta bu kayıt üzerinde bir kez ölçüldü.
- İlk bilinmeyen deneyi `open-set-v1`: ortak 22 özellikli RF ve XGBoost, yalnız HP Printer / TP-Link Smart plug ile karşılaştırıldı. İlk doğrulama yarısında seçilen **RF + 0,56 eşik** geçici aday. Sonraki yarıda bilinmeyen macro recall **%97,24**, precision **%59,35**, F1 **%74,03**; bilinen yanlış ret **%7,20**, seçimdeki %5 bütçesini aştı. Echo yanlış ret %30,74. Nihai karar dondurulmadı; bu bağımsız test değildir.
- `calibration-v1`: aynı 22 özellikte 23 Eylül ilk 18 saat fit / son 6 saat bilinen kalibrasyonu yapıldı; ham/temperature kontrolleri karşılaştırıldı. Seçimde **yeni RF + T≈1,203 + eşik 0,50** geçici aday oldu. Sonraki doğrulama yarısında bilinmeyen macro recall **%96,89**, precision **%70,51**, F1 **%81,97**, global yanlış ret **%4,38**; ancak Echo yanlış ret **%30,88**. Sınıf bazlı bütçe başarısız; karar dondurulmadı. Globalde v1'e fark yalnız kalibrasyona bağlanamaz: fit verisi/ret kuralı da değişti.
- Echo teşhisi tamamlandı: 222 reddin 218'i 02:00–06:00 UTC aralığında, 216'sında eşik öncesi ilk tahmin Netatmo Welcome. Reddedilen grupta medyan 1.248 paket, doğru kabul edilen grupta 22 paket. Bu ilişki, kullanıcı etkinliğini veya tek bir özelliğin nedensel etkisini kanıtlamaz.
- 15 Aralık kontrolünde 48 Python ve 2 JavaScript testi geçti. Önceki geliştirme kontrollerinde sekiz kapalı-küme modeli, iki ret deneyi ve Echo teşhisi kayıtlı modellerden tekrar doğrulandı.
- Echo dayanıklılık deneyinde ham hacim toplamları yerine iki yön payı kullanıldı. Eğitimdeki Echo maksimumunu aşan 216 sonraki-yarı penceresinde iki ailede de doğru tahmin 0/216 kaldı. Yeni görünüm seçilmedi.
- İkinci Echo deneyi, birleşik boyut istatistikleri yerine giden/gelen ortalama paket boyutlarını denedi. Yoğun 216 pencerede doğru kabul iki modelde de 0 kaldı, bilinmeyen macro recall geriledi. Aday seçilmedi.
- Yerel PCAP tahmin demosu çalışıyor: cihaz listesi olmadan v5 özelliklerini çıkarır ve kayıtlı geçici RF-temperature ile pencere kararlarını JSON'a yazar. 24 Eylül ham kaydından üretilen 20.079 unicast pencere içindeki 11.450 puanlanan bilinen pencerenin skor ve kararları kayıtlı v5 CSV yoluyla birebir eşleşti. Bu bir entegrasyon kontrolüdür; yeni model eğitimi, eşik seçimi veya başarı ölçümü değildir.
- [Yerel FastAPI ve arka plan işçisi](../backend/README.md) token korumalı PCAP yükleme, durum ve JSON sonuç uçlarını sunuyor. Gerçek kayıtlı modelle sentetik bir PCAP yerel HTTP üzerinden tamamlandı. Bu entegrasyon kontrolüdür; yeni model başarısı ölçülmedi.
- Yerel SQLite son sekiz biten işi ve sonuçları saklıyor. Gerçek model ve sentetik PCAP ile aynı sonuç yeniden başlatma öncesi ve sonrası birebir döndü. Yarım kalan işler yeniden çalıştırılmadan kesildi olarak işaretlenir.
- İlk [yerel panel](../frontend/README.md) PCAP yükler, analiz durumunu izler, kayıtlı kimliği yeniden açar ve pencere sonuçlarını filtreler. Tarayıcıda sentetik PCAP ve gerçek kayıtlı modelle doğrulandı; bu bir entegrasyon kontrolüdür.
- Panelde MAC adresinden cihaz geçmişi ve pencere özeti açılıyor. İki özet testi ve kayıtlı modelle sentetik iki cihazlı tarayıcı kontrolü geçti.
- Hata kontrolünde yalnız IP paketleri içeren bir PCAP'ın boş başarılı sonuç verdiği görüldü. Etiketsiz analiz artık paket var ama Ethernet çerçevesi yoksa hata döndürür; Ethernet kaydı ve API hata durumları sentetik girdilerle doğrulandı.
- [Windows başlatma komutu](../scripts/start-local.ps1) derlenmiş paneli ve API'yi tek süreçte sunuyor. Sentetik iki cihazlı PCAP ile tarayıcı yükleme ve cihaz geçmişi doğrulandı.
- [Demo provası](demo.md) sentetik PCAP üretimini ve otomatik yerel paket/analiz/saklama kontrolünü kapsar.
- [Nihai karar](../configs/final-test-v1.json) kalibre RF ve 0,50 eşikle uygulandı. 25 Eylül'de 11.465 bilinen ve 1.372 bilinmeyen pencere puanlandı. Yoğun Echo koşulu bu kayıtta görülmedi.

## 2. Projenin amacı ve anlamı

Projenin tam konusu: **Ağ Trafiği Parmak İzi ile IoT Cihaz Tanıma ve Bilinmeyen Cihaz Tespit Sistemi**.

Amaç, bir PCAP dosyasındaki trafiği cihazlara ve zaman pencerelerine ayırarak cihazların ağ davranışından tanınmasını sağlamaktır. Paket boyutları, zamanlama, protokol dağılımı ve hedef çeşitliliği gibi trafik özellikleri cihaz parmak izini oluşturacaktır. Cihazlara ajan kurulması gerekmeyecektir.

Hedeflenen kullanıcı akışı:

**PCAP yükle → analiz durumunu izle → cihazları/tahminleri gör → güven skorlarını incele → bilinmeyen cihaz uyarılarını filtrele.**

İki farklı başarı gösterilmelidir:

1. Eğitimdeki bilinen cihaz sınıflarının daha sonraki trafik üzerinde tanınması.
2. Eğitimden tamamen ayrılmış cihaz sınıflarının bilinmeyen olarak fark edilmesi.

“Bilinmeyen”, saldırganlığı kanıtlanmış cihaz demek değildir. “Unlisted” ise resmî MAC listesinde eşleşmeyen adrestir; modelin bilinmeyen kararıyla aynı şey değildir.

Şu an hedef etiket cihaz/model adıdır. “Kamera”, “priz”, “hoparlör” gibi işlevsel kategoriler için ayrıca bir eşleme ve farklı değerlendirme gerekir. Mevcut sonuç bu geniş türlerin başarısı olarak sunulmamalıdır.

## 3. Kapsam ve teslim beklentisi

| Bileşen | Beklenen davranış | Mevcut durum |
| --- | --- | --- |
| PCAP işleme | Dosyayı cihaz/pencere düzeyinde inceleme | Çalışıyor |
| Özellik çıkarma | Boyut, yön, zamanlama, protokol, DNS/hedef çeşitliliği | İlk sürümler tamam; IPv4/UDP DNS kapsamlı v6 denendi, toplam skor iyileşmedi |
| RF ve XGBoost | Aynı deney düzeninde karşılaştırma | İlk doğrulama karşılaştırması tamam |
| Bilinmeyen cihaz | Güven skoru, eşik, uyarı | Puanlanan pencerede düşük güven ayrı uyarı üretir. Yoğun Echo sorunu açık |
| FastAPI | Yükleme, analiz takibi, cihaz/tahmin/uyarı sorguları | Token korumalı yükleme, durum, sonuç, cihaz ve uyarı uçları var |
| PostgreSQL | Cihaz, analiz, tahmin ve uyarı kayıtları | `analyses` iş ve tahmin JSON'unu tutar. `analysis_devices` ve `analysis_alerts` ayrı tablolardır |
| React/Vite panel | Listeler, filtreler, grafikler | Sıralanabilir listeler, tür dağılımı ve Chart.js zaman grafiği ortak filtreleri kullanır |
| Docker Compose | Belgelenmiş tek komutla yerel kurulum | Yerel model ve iki gizli değer hazırken [tek komutla](demo.md) uygulama ve PostgreSQL çalışıyor |
| Rapor/sunum | Yöntem, deneyler, sınırlılıklar, demo | [Teknik inceleme](project-review.md) ve [demo](demo.md) hazır. Nihai akademik rapor ve sunum açık |
| Drift | Cihaz davranışının zamanla sapmasını izleme | İsteğe bağlı; başlanmadı |

Nihai testte bilinen Macro-F1 %85 hedefini geçti. 200 tek pencere model çağrısının tamamı bu makinede 1 saniyenin altında kaldı. Zamansal ayrım ve token korumalı analiz uçları mevcut. Compose model dosyasını ana makineden salt okunur bağlar.

Canlı trafik yakalama, otomatik engelleme, firewall entegrasyonu, şifreli içerik çözme, fiziksel cihazlarla veri toplama, çoklu kullanıcı/rol ve bulut dağıtımı kapsam dışındadır.

Sohbette yaklaşık ilk planın 10. gün çıktısına ulaşıldığı ifade edildi. Bu bir kapsam benzetmesidir; 10 tam kişi-gün, kesin bitiş yüzdesi veya teslim tarihine kadar boş zaman garantisi değildir. Ayrı 25 günlük plan belgesi kullanıcının isteğiyle kaldırılmıştır; geri eklenmemelidir.

## 4. Veri kaynağı ve inceleme

Kaynak: [UNSW IoT Traffic Traces — IEEE TMC 2018](https://iotanalytics.unsw.edu.au/iottraces.html). Bu sürüm, daha yeni **UNSW-IoTraffic 2025** ile karıştırılmamalıdır. Cihaz isimleri resmî [MAC listesine](https://iotanalytics.unsw.edu.au/resources/List_Of_Devices.txt) dayanır.

| Dosya kimliği | Paket | Görülen MAC | Listede eşleşen MAC | 60 saniyelik zaman aralığı |
| --- | ---: | ---: | ---: | ---: |
| 16-09-23 | 947072 | 61 | 22 | 1440 pencere |
| 16-09-24 | 799235 | 49 | 18 | 1440 pencere |
| 16-09-25 | 537650 | 50 | 18 | 1440 pencere |

Dosya adındaki gün UTC takvim günü değildir: kayıtlar önceki gün yaklaşık 14:00 UTC'de başlayıp adı verilen gün yaklaşık 13:59:59 UTC'de biter. Üç kaydın doğrulanmış zaman aralıkları ardışıktır ve çakışmaz. 25 Eylül arşivinin küçük olması kısa süreli kayıt olduğu anlamına gelmedi; onun da günlük aralığı aynı.

Dosya uzantıları `.pcap`, gerçek biçimleri **PCAPNG**. Trafikte Ethernet II ve IEEE 802.3 bulunur; okuyucu hem `Ether` hem `Dot3` katmanlarını işler. İlk taramada dışarıda kalan 516 IEEE 802.3 paketinin nedeni bulunmuş ve giderilmiştir. Güncel sayımlar bütün paketleri içerir.

Görülen MAC sayısı fiziksel cihaz veya hedef IoT sınıfı sayısı değildir. Gateway, telefon, bilgisayar, broadcast ve multicast adresleri vardır. Listede bir fiziksel cihazın birden fazla MAC'i olabilir; Insteon Camera'nın isimsiz devam satırı bu nedenle desteklenir.

Aktif pencere incelemesi üç günde de yoğun olan 8 aday sınıfı doğruladı. Tartı, duman alarmı ve tansiyon ölçer seyrek oldukları için ilk eğitime alınmadı. Akıllı priz gibi cihazlarda minimum paket eşiği veri miktarını önemli ölçüde değiştirir; 5/10/20 karşılaştırması bu karar öncesinde yapıldı.

Kanıtlar: [veri rehberi](dataset.md), [cihaz/gün karşılaştırması](../reports/device-window-comparison.csv), [ayrıntılı inceleme](../reports/README.md).

## 5. Özellik tablosu ve hesaplama kuralları

Yerel tablolar `data/processed/16-09-23-features.csv`, `16-09-24-features.csv`, `16-09-25-features.csv` konumundadır. Sırasıyla **20.652 / 19.545 / 19.536** satır içerir. Şema: `window-features-v3-size`.

| Sayısal özellik | Tanım |
| --- | --- |
| packet_count | Cihazın kaynak veya hedefte olduğu benzersiz paket sayısı |
| captured_bytes | Bu paketlerin dosyada yakalanan çerçeve bayt toplamı |
| mean_packet_bytes | captured_bytes / packet_count |
| sent_packets | Cihaz MAC'i kaynak olan paketlerin sayısı |
| received_packets | Cihaz MAC'i hedef olan paketlerin sayısı |
| sent_bytes | Kaynak yönündeki yakalanan bayt toplamı |
| received_bytes | Hedef yönündeki yakalanan bayt toplamı |
| min_packet_bytes | Minimum yakalanan çerçeve uzunluğu |
| max_packet_bytes | Maksimum yakalanan çerçeve uzunluğu |
| std_packet_bytes | Boyutların popülasyon standart sapması, ddof=0 |

Yeni `window-features-v4-timing` şeması bu 10 özelliği korur ve beş sütun ekler:

| Zamanlama özelliği | Tanım (saniye) |
| --- | --- |
| active_duration_seconds | Pencere içindeki son-ilk paket zamanı |
| min_iat_seconds | Sıralı ardışık paketler arasındaki en küçük fark |
| max_iat_seconds | Sıralı ardışık paketler arasındaki en büyük fark |
| mean_iat_seconds | n−1 paket aralığının ortalaması |
| std_iat_seconds | n−1 aralığın popülasyon standart sapması |

Tek pakette beş değer de sıfırdır. Eşit zamanlar sıfır aralık üretir.
Kaynak/hedef aynı MAC olan paket bir kez sayılır; aralıklar pencere sınırını aşmaz.
Mutlak zaman girdi değildir. Yeni tablolar yalnızca 23/24 Eylül için
`data/processed/16-09-23-timing-features.csv` ve
`data/processed/16-09-24-timing-features.csv` olarak ayrı kaydedilir.
Üretici zaman farklarını hassas zaman damgalarından alır; bağımsız kontrol ham
başlıklardan rasyonel zaman/aralık histogramları kullanır.

`window-features-v5-protocol` şeması, önceki 15 özelliğe yedi protokol oranı ekler:
`ipv4_tcp_fraction`, `ipv4_udp_fraction`, `ipv4_icmp_fraction`,
`ipv4_other_fraction`, `arp_fraction`, `ipv6_fraction`, `other_l2_fraction`.
Her paketin en dış ağ katmanı tek grupta sayılır; payda cihazın benzersiz
`packet_count` değeridir, oranlar [0, 1] aralığındadır ve toplamları 1'dir.
Kaynak/hedef aynı MAC ise paket yine bir kez sayılır.

Ethernet II, 802.1Q/802.1ad ve OUI=0 LLC/SNAP kapsanır. IPv4 TCP/UDP/ICMP
ayrımı, asgari IPv4 başlık kontrolü sonrası protokol numarasına dayanır;
fragmentlerde de IPv4 başlığı kullanılır. İç tünel protokolü sayılmaz. IPv6 bu
ilk sürümde tek gruptur; taşıma katmanı ayrıştırılmaz. Diğer L2 ve başlığı
eksik/geçersiz IPv4 paketleri diğer gruba girer. ARP/IPv6, EtherType ile tanınır.
Bu kontroller checksum/geçerlilik denetimi değildir. DNS ve hedef çeşitliliği
bu 22 sütunlu sürüme dahil değildir. Ayrıntılı tanım [deney protokolünde](experiment-protocol.md).
Yeni yerel CSV adları `16-09-23-protocol-features.csv` ve
`16-09-24-protocol-features.csv`; önceki tabloların üzerine yazılmaz.

`window-features-v6-dns-target` önceki 22 sütuna dört tamsayı ekler:

| Yeni özellik | Pencere içi tanım |
| --- | --- |
| outbound_unique_ipv4_destinations | Giden trafikte en dış IPv4 hedef adreslerinin sayısı |
| outbound_unique_transport_ports | Tam, parçalanmamış giden IPv4 TCP/UDP paketlerinde farklı (protokol, hedef port) sayısı |
| outbound_dns_query_packets | UDP hedef portu 53'te kabul edilen DNS sorgu paketlerinin sayısı |
| outbound_unique_dns_names | Bu sorgularda farklı soru adı sayısı; küçük harf, son nokta hariç |

MAC kaynakta olmalıdır; gelen trafik eklenmez. Aynı MAC kaynak/hedefteyse tek
katkı yapar. Kümeler her pencerede sıfırlanır. IP/port/DNS adı değerleri değil
yalnızca sayıları dışa aktarılır. Yeni CSV'ler `16-09-23-dns-target-features.csv`
ve `16-09-24-dns-target-features.csv` adlarını kullanır.

İlk DNS kapsamı IPv4, tam UDP/53, `qr=0`, `opcode=0`, `tc=0` ve en az bir
tam, sıkıştırılmamış/kanonik sorudur. Bir paketin çok sorusu olabilir; yinelenen
ad ve farklı qtype'lar tek ad sayılır. Kök soru adı tek boş addır. Fragment,
IPv6, TCP DNS, mDNS, DoT/DoH ve sıkıştırılmış sorular kapsam dışıdır. Hedef IP
sayısı fragment/tam başlıklı eksik payload için de hesaplanır; port/sorgu
için tüm IPv4 datagramı yakalanmış olmalıdır. Sıfır, tüm DNS etkinliğinin
yokluğunu kanıtlamaz. Tam kabul kuralları [deney protokolünde](experiment-protocol.md).

- Baytlar yalnızca payload veya wire length değildir; dosyada gerçekten yakalanan Ethernet çerçevesinin uzunluğudur.
- Pencereler Unix zamanına hizalı, başlangıç dahil ve bitiş hariçtir. 60. saniye sonraki pencereye girer.
- Kaynak/hedef aynı MAC ise benzersiz toplam tek sayılır; gönderim ve alım sütunlarının ikisi de artar. Yön toplamları bu özel durumda benzersiz toplamla aynı olmak zorunda değildir.
- Tek paketli veya eşit boyutlu pencerelerde standart sapma 0'dır. Üretici tamsayı kare toplamları kullanır; doğrulayıcı bağımsız histogram hesabı yapar.
- Boş pencereler üretilmez. Özellik dışa aktarımı tüm dosyayı okumak için `--all` gerektirir.
- Özellik dosyaları resmî etiketli bütün MAC'leri içerir; yalnızca 8 sınıfı seçme ve paket filtresi eğitim yükleyicisinde uygulanır.
- `capture_id`, `mac`, `device_label`, `window_start_utc`, `window_seconds` metaveridir; model girdisine eklenmez.
- Mutlak zaman, ham adres, cihaz adı veya dosya adı modelin tanımayı ezberlemesi için kullanılmaz.

Doğrulama kaydı ve dosya SHA256 değerleri: [window-feature-validation.json](../reports/window-feature-validation.json).

## 6. Sabit deney düzeni

[RF ayarları](../configs/baseline.json), [XGBoost ayarları](../configs/xgboost-baseline.json), [deney protokolü](experiment-protocol.md).

| Rol | Kayıt | Model çalıştırmasındaki kullanım |
| --- | --- | --- |
| Eğitim | 16-09-23 | 11.455 bilinen pencere. Nihai RF için 8.596 eğitim ve 2.859 kalibrasyon |
| Doğrulama | 16-09-24 | 11.450 bilinen pencere. Açık küme deneylerinde ayrıca 1.221 bilinmeyen pencere |
| Nihai test | 16-09-25 | Dondurulmuş RF ile 12.837 pencerede tek seferlik değerlendirme tamamlandı |

Her iki modelde 60 saniye, minimum 5 paket ve dosyanın ilk/son penceresini çıkarma kuralları aynıdır. Bunlar ilk sonuçlardan önce seçildi. Sınıf başına örnek sayıları raporlarda bulunur.

**Bilinen sınıflar:** Samsung SmartCam, Withings Smart Baby Monitor, Dropcam, Amazon Echo, Netatmo Welcome, Smart Things, Belkin Wemo switch, Belkin wemo motion sensor.

**Bilinmeyen doğrulama için ayrılanlar:** HP Printer, TP-Link Smart plug.

**Bilinmeyen test için ayrılanlar:** Netatmo weather station, Triby Speaker.

Bu dört sınıfın tüm kayıtları mevcut model eğitiminden dışarıdadır. `open-set-v1`
yalnızca HP Printer / TP-Link Smart plug'ın 24 Eylül pencereleriyle eşik geliştirdi;
bilinmeyen test sınıfları bu deneyde yüklenmedi. 25 Eylül'deki iki bilinmeyen
test sınıfı yalnız nihai ölçümde kullanıldı. Bunlarla eşik seçilmez.

RF 200 ağaç, yaprakta minimum 2 örnek, `balanced_subsample`, tohum 42 kullanır. XGBoost 200 boosting turu, derinlik 6, öğrenme oranı 0,1, CPU histogram yöntemi ve tohum 42 kullanır; dengeli örnek ağırlıkları eğitim etiketlerinden hesaplanır. 200 RF ağacı ve 200 boosting turu eşit kapasite değildir. Bu, iki model ailesinin tek başlangıç ayarlarıyla karşılaştırmasıdır; optimize edilmiş en iyi modellerin yarışı değildir.

XGBoost kodlayıcısı eğitim etiketlerini sayılara çevirir. Tahminler aynı kodlayıcıyla adlara döndürülür. `predict_proba` sütunlarını ileride yorumlarken de model sınıf sırası ve bu kodlayıcı dikkate alınmalıdır; yapılandırmanın sınıf sırası otomatik olarak olasılık sütunu sırası kabul edilmemelidir.

## 7. Ölçülmüş sonuçlar

| Doğrulama ölçütü | Random Forest | XGBoost |
| --- | ---: | ---: |
| Macro-F1 | %89,56 | %89,60 |
| Doğruluk | %89,72 | %89,58 |
| Weighted-F1 | %89,62 | %89,66 |
| Eğitim süresi, tek ölçüm | 1,06 sn | 0,99 sn |
| Tek pencere çıkarımı, tek ön ölçüm | 7,41 ms | 0,59 ms |

En sık eğitim sınıfını sürekli seçen referansın doğrulama Macro-F1 skoru %2,79. Süreler bu bilgisayardaki ön ölçümlerdir; dosya okuma/özellik çıkarma dahil değildir ve tekrarlı performans karşılaştırması sayılmaz.

| Sınıf F1 | Random Forest | XGBoost |
| --- | ---: | ---: |
| Samsung SmartCam | %99,76 | %99,83 |
| Withings Smart Baby Monitor | %99,54 | %99,54 |
| Dropcam | %98,24 | %97,67 |
| Amazon Echo | %88,46 | %88,06 |
| Netatmo Welcome | %91,92 | %98,99 |
| Smart Things | %99,16 | %99,34 |
| Belkin Wemo switch | %72,58 | %73,02 |
| Belkin wemo motion sensor | %66,82 | %60,33 |

XGBoost'un Macro-F1 farkı yalnızca **0,0366 yüzde puanı**. Belirgin veya istatistiksel üstünlük iddiası yapılmadı. Özellikle Belkin çiftinde karışıklık sürüyor. RF'de 542 motion sensor penceresi switch, 275 switch penceresi motion sensor oldu; XGBoost'ta bu sayılar 589 ve 241. Amazon Echo da diğer sınıflarla karışabiliyor.

Ham raporlar: [RF](../reports/rf-baseline-v1.json), [XGBoost](../reports/xgb-baseline-v1.json), [karşılaştırma CSV](../reports/baseline-model-comparison.csv). Raporlar parametreleri, dosya özetlerini, sürümleri, sınıf desteklerini, karışıklık matrislerini ve model özetlerini içerir.

### Zamanlama eklenen deney (6 Aralık 2026)

| Doğrulama ölçütü | RF: başlangıç → zamanlama | XGBoost: başlangıç → zamanlama |
| --- | ---: | ---: |
| Macro-F1 | %89,56 → %90,72 | %89,60 → %90,94 |
| Macro-F1 farkı (yüzde puanı) | +1,1620 | +1,3458 |
| Belkin Wemo switch F1 | %72,58 → %74,16 | %73,02 → %74,58 |
| Belkin wemo motion sensor F1 | %66,82 → %71,72 | %60,33 → %72,61 |

İki model de aynı 11.455 eğitim / 11.450 doğrulama örneğini, 15 özelliği ve
başlangıç hiperparametrelerini kullandı. Seçilen anahtarlar, etiket sırası ve eski
10 sütun birebir kontrol edildi. Yeni modellerin yeniden yüklenen tahminleri
doğrulandı; XGBoost UBJ ve sınıf kodlayıcısı eşlemesi korundu. Başlangıç
ayar/CSV/manifest/model/rapor SHA256 değerleri değişmedi.

Bu turda 25 Eylül erişimi engellendi; nihai test ve bilinmeyen tespit sonucu yok.
XGBoost'un RF'ye farkı 0,2204 yüzde puanı; tek doğrulama gününde istatistiksel
üstünlük veya başka ağlara genelleme kanıtı değildir. Belkin karışıklığı sürüyor.
Toplam artış bütün sınıfların iyileştiği anlamına gelmez: XGBoost Dropcam F1'i
%97,67'den %92,40'a düştü. Withings Smart Baby Monitor F1'i de çok küçük
azaldı (%99,54498 → %99,54434). Bu gerilemelere göre bu turda ayar değiştirilmedi.

Kanıtlar: [ham veri kontrolü](../reports/timing-feature-validation.json),
[RF raporu](../reports/rf-timing-v1.json), [XGBoost raporu](../reports/xgb-timing-v1.json),
[karşılaştırma](../reports/timing-model-comparison.csv),
[başlangıca göre farklar ve korunan dosya özetleri](../reports/timing-ablation-v1.json).
Yerel modeller: `models/rf-timing-v1.joblib`, `models/xgb-timing-v1.joblib`,
`models/xgb-timing-v1.ubj`. Yeni ayarlar [RF](../configs/rf-timing-v1.json) ve
[XGBoost](../configs/xgb-timing-v1.json) dosyalarında.

### Protokol oranları eklenen deney (6 Aralık 2026)

| Doğrulama ölçütü | RF: zamanlama → protokol | XGBoost: zamanlama → protokol |
| --- | ---: | ---: |
| Macro-F1 | %90,72 → %90,95 | %90,94 → %91,15 |
| Macro-F1 farkı (yüzde puanı) | +0,2270 | +0,2069 |
| Dropcam F1 | %98,82 → %94,38 | %92,40 → %92,67 |
| Belkin Wemo switch F1 | %74,16 → %74,23 | %74,58 → %74,69 |
| Belkin wemo motion sensor F1 | %71,72 → %71,59 | %72,61 → %72,51 |

Sınıflar, günler, filtreler ve model ayarları aynı; 11.455 eğitim / 11.450
doğrulama örneğiyle tek çalışma yapıldı. Yeni 22 özellikli tabloların ilk 15
sütunu ve satır sırası önceki tablolarla aynı. Modelde seçilen anahtarlar,
etiket sırası ve önceki özellik matrisi de birebir kontrol edildi. 23/24 Eylül'de
40.197 satırın tamamı bağımsız ham başlık/zaman kontrolünden geçti. Önceki
başlangıç ve zamanlama CSV/ayar/manifest/model/rapor SHA256 değerleri değişmedi.
Joblib/UBJ yeniden yüklenen tahminleri ve sınıf eşlemesi doğrulandı. Nihai test
erişimi engellendi; test ve bilinmeyen tespit sonucu yok.

RF'deki Dropcam düşüşünde Amazon Echo → Dropcam hataları 17'den 156'ya çıktı;
Dropcam precision %98,61 → %90,10, recall %99,02 → %99,09 oldu. Tek bir
özelliğin buna neden olduğu henüz ölçülmedi. RF Netatmo Welcome F1'i
%92,88 → %97,35 arttı; fakat Belkin motion F1'i iki modelde de hafif geriledi.
XGBoost'ta ayrıca Netatmo Welcome %99,37 → %98,90 ve Smart Things
%99,76 → %99,65 geriledi. Toplam skor artışı bütün sınıfların iyileşmesi değildir.
Bu sonuçlara göre ayar değiştirilmedi; küçük Macro-F1 farkları istatistiksel
üstünlük veya başka ağlara genelleme kanıtı sayılmaz. Nihai model seçimi yapılmadı.

Kanıtlar: [ham kontrol](../reports/protocol-feature-validation.json),
[RF](../reports/rf-protocol-v1.json), [XGBoost](../reports/xgb-protocol-v1.json),
[iki model CSV](../reports/protocol-model-comparison.csv),
[önceki sürüme göre bütün sınıf farkları ve korunan dosyalar](../reports/protocol-ablation-v1.json).
Ayarlar: [RF](../configs/rf-protocol-v1.json), [XGBoost](../configs/xgb-protocol-v1.json).
Yerel modeller `models/rf-protocol-v1.joblib`, `models/xgb-protocol-v1.joblib`,
`models/xgb-protocol-v1.ubj` dosyalarıdır; Git dışında tutulur.

### DNS/hedef çeşitliliği deneyi (7 Aralık 2026)

| Doğrulama ölçütü | RF: protokol → DNS/hedef | XGBoost: protokol → DNS/hedef |
| --- | ---: | ---: |
| Macro-F1 | %90,95 → %90,94 | %91,15 → %90,77 |
| Macro-F1 farkı (yüzde puanı) | −0,0083 | −0,3851 |
| Dropcam F1 | %94,38 → %96,60 | %92,67 → %92,71 |
| Amazon Echo F1 | %90,73 → %91,26 | %91,13 → %89,41 |
| Netatmo Welcome F1 | %97,35 → %96,27 | %98,90 → %97,72 |
| Belkin Wemo switch F1 | %74,23 → %73,85 | %74,69 → %74,37 |
| Belkin wemo motion sensor F1 | %71,59 → %70,08 | %72,51 → %72,79 |

Yeni dört sütun toplam skoru iyileştirmedi; RF farkı çok küçükken XGBoost geriledi.
RF Echo → Dropcam hataları 156 → 87 azaldı, ancak diğer sınıflardaki gerilemeler
bu kazanımı dengeledi. XGBoost'ta Echo → Dropcam 206 olarak kaldı. Tek tek
sütunların etkisi ayrıştırılmadı; gerilemenin hangi özelliğe bağlı olduğu kesin
olarak söylenemez. Bu sonuçlara göre ayar veya yeni özellik altkümesi denenmedi.
v6 ayrı deney olarak saklanıyor; önceki v5 referansı korunuyor. Nihai model
seçilmedi, bilinmeyen güven eşiği veya nihai test sonucu hesaplanmadı.

Aynı 11.455 eğitim / 11.450 doğrulama örneği, sınıflar, günler, filtreler ve
hiperparametreler kullanıldı. İlk 22 sütun, satır sırası, seçilen anahtar/etiketler
ve eski özellik matrisi birebir kontrol edildi. 23/24 Eylül'deki 40.197 satırın
tamamı bağımsız ham byte-offset/soru/küme hesabından geçti. Önceki 10/15/22
özellikli CSV/ayar/manifest/model/rapor SHA256 değerleri değişmedi. Yeni Joblib/UBJ
yeniden yükleme ve sınıf eşlemesi kontrolleri başarılı. Test erişimi engellendi.

23 Eylül'ün tüm etiketli 20.652 satırında yeni sütunlar sıfırdan farklı veri
taşıyor: hedef IP 19.652, port 18.165, DNS sorgusu ve adları 2.190 pencerede
pozitif. Bu bütün etiketli cihazların kontrolüdür, yalnızca seçilen sekiz sınıfın
başarı metriği değildir. Veri tek ağdan olduğu için çeşitlilik sayılarının başka
ağlara genellenmesi kanıtlanmadı; DNS kapsam dışı durumlarında sıfır gözlem olabilir.

Kanıtlar: [ham doğrulama](../reports/dns-target-feature-validation.json),
[RF](../reports/rf-dns-target-v1.json), [XGBoost](../reports/xgb-dns-target-v1.json),
[iki model CSV](../reports/dns-target-model-comparison.csv),
[v5'e göre bütün sınıf farkları ve korunan dosyalar](../reports/dns-target-ablation-v1.json).
Ayarlar: [RF](../configs/rf-dns-target-v1.json), [XGBoost](../configs/xgb-dns-target-v1.json).
Yerel modeller `models/rf-dns-target-v1.joblib`, `models/xgb-dns-target-v1.joblib`,
`models/xgb-dns-target-v1.ubj`; Git dışında tutulur.

### İlk bilinmeyen/eşik deneyi: open-set-v1 (7 Aralık 2026)

Ortak v5 (22 özellik) RF/XGB modelleri yeniden eğitilmeden kullanıldı. Maksimum
sınıf skoruna `skor < eşik` reddi uygulandı; kalibrasyon yok. Sütun-ad eşlemesi
modelin `classes_` dizisi ve XGBoost kodlayıcısıyla doğrulandı; konfigürasyon
sırası varsayılmadı. Bütün bilinen doğrulama tahminleri eski model sonuçlarını
tekrar üretti. Bilinmeyen sınıflar ağırlık/etiket kodlayıcısı eğitimine katılmadı.

24 Eylül kaydı `2016-09-24T02:00:00+00:00` kesiminde iki zamansal doğrulama
bölümüne ayrıldı: önceki 5.717 bilinen + 608 bilinmeyen pencere eşik/model
seçimi, sonraki 5.733 bilinen + 613 bilinmeyen pencere sabit kararla kontroldür.
HP Printer toplam 849 (417/432), TP-Link Smart plug 372 (191/181) penceredir.
Bilinenlerde ve bilinmeyenlerde paket/sınır filtreleri aynıdır. Bilinmeyen test
sınıfları ve 25 Eylül dosyaları yüklenmedi; ham PCAP yeniden okunmadı.

Önceden sabitlenen 101 eşik (0–1, adım 0,01) arasında seçim bölümünde bilinen
yanlış ret ≤%5 olacak şekilde iki bilinmeyen sınıfın recall ortalaması en yükseğe
çıkarıldı. Eşik eşitliğinde düşük değer seçildi. Aday model yalnızca seçim
bölümünün bilinmeyen macro recall, ret sonrası bilinen Macro-F1 ve yanlış ret
ölçütleriyle seçildi; sonraki-yarı sonuçlarına bakılarak seçim değiştirilmedi.
RF 0,56 seçildi; XGB için eşik 0,62. Karar **geçici**, nihai test için dondurulmadı.

| Seçim bölümü ölçütü | RF (0,56) | XGBoost (0,62) |
| --- | ---: | ---: |
| Bilinen yanlış ret | %4,81 (275/5717) | %4,85 (277/5717) |
| Bilinmeyen macro recall | %96,36 | %10,66 |
| Bilinmeyen precision / F1 | %68,32 / %80,35 | %23,06 / %17,15 |

| Sonraki doğrulama yarısı | RF (0,56) | XGBoost (0,62) |
| --- | ---: | ---: |
| Bilinen yanlış ret | **%7,20 (413/5733)** | %4,36 (250/5733) |
| Bilinmeyen macro recall | %97,24 | %11,08 |
| Bilinmeyen pencere recall (toplam) | %98,37 (603/613) | %14,03 (86/613) |
| Bilinmeyen precision | %59,35 | %25,60 |
| Bilinmeyen F1 | %74,03 | %18,12 |
| HP Printer recall | %100 (432/432) | %18,29 (79/432) |
| TP-Link Smart plug recall | %94,48 (171/181) | %3,87 (7/181) |
| Bilinen Macro-F1, ret öncesi → sonrası | %89,39 → %90,44 | %89,57 → %88,88 |
| Dokuz çıkışlı sistem Macro-F1 | %88,55 | %78,61 |

**Sınır aşımı:** RF seçimde %5 bütçesini sağladı ama sonraki yarıda sağlayamadı.
Amazon Echo'nun 221/719 penceresi (%30,74) yanlış bilinmeyen oldu; Belkin switch
91/705 (%12,91), motion 95/714 (%13,31). XGB'de global bütçe sağlansa da Belkin
retleri %16,88/%17,09 ve bilinmeyen yakalama düşüktür. Bu bulgu, maksimum
skorun tek başına güvenilir açık-küme garantisi olmadığını gösterir; kalibrasyon
etkisi henüz ölçülmedi. Sonraki yarıya göre eşik yeniden ayarlanmadı.

Ret sonrası bilinen Macro-F1, bütün bilinen pencereleri içerir; reddedilenler
paydadan çıkarılmadı. Yanlış sınıf tahminlerinin bilinmeyene dönmesi bazı sınıf
precision'larını yükseltebildiği için F1 artışı düşük yanlış ret garantisi değildir.
Sistem ölçütü sekiz bilinen + tek bilinmeyen çıkışıyla tüm pencereleri kapsar;
kabul edilen bilinmeyenler ve reddedilen bilinenler hatadır.

**Bağımsızlık sınırı:** Sonraki yarı bu turda eşik/model seçimine katılmadı,
fakat daha önce özellik/model geliştirmesinde kullanıldı; bağımsız veya hiç
görülmemiş nihai test değildir. İki bilinmeyen tür ve tek ağla sınırlıdır.
Precision bu örnek karışımına bağlıdır; saha alarm kesinliği garantisi değildir.
Mutlak zaman yalnızca zamansal bölme metaverisidir, model girdisi değildir.
Önceki bütün model/CSV/ayar/manifest/raporlar hash ile korundu; 24 test geçti.

Kanıtlar: [sabit tasarım](../configs/open-set-v1.json),
[rapor](../reports/open-set-v1.json), [seçim eşik eğrisi](../reports/open-set-v1-thresholds.csv),
[geçici karar ve sınıf eşlemesi](../reports/open-set-v1-decision.json).
Komut: `./.venv/Scripts/python.exe scripts/evaluate-open-set.py`.
Mevcut çıktı varsa yazmadan durur; aynı adla sonuçlar yeniden üretilmemelidir.

### Temperature ve sınıf bazlı ret deneyi: calibration-v1 (7 Aralık 2026)

v1 sonrası kalibrasyon taslağı bu deneyde uygulandı. Eski tam-gün modelleri
değiştirilmedi. 22 özellikli 23 Eylül bilinen örnekleri, `2016-09-23T08:00:00+00:00`
kesiminde **8.596 fit / 2.859 kalibrasyon** örneğine ayrıldı. İki model aynı
örnekleri ve eski hiperparametreleri kullandı. Kodlayıcı/denge ağırlıkları yalnız
fit bölümünden öğrenildi; unknown verisi kalibratöre katılmadı.

Bilinen kalibrasyon bölümünde NLL'i küçülten tek temperature öğrenildi:
RF **1,2029566**, XGB **1,4278714**. Aynı temel model ağırlıklarına sahip ham
ve kalibre kontroller karşılaştırıldı. Temperature sınıf argmax'ını değiştirmedi;
Joblib/UBJ yeniden yükleme, sütun-ad eşlemesi ve skorlar doğrulandı. Native UBJ
yalnız temel sınıflandırıcıdır; temperature ve etiket eşlemesi ayrıca uygulanır.

24 Eylül ilk/son yarı kesimi v1 ile aynıdır: 5.717/5.733 bilinen, 608/613
bilinmeyen. Sonuçlar görülmeden seçim bölümünde hem global hem her gerçek
bilinen sınıfta **yanlış ret ≤%5** koşulu sabitlendi. Dört adayda aynı 101 eşik
tarandı. Yalnız ilk yarının bilinmeyen macro recall, ret sonrası bilinen F1 ve
global ret ölçütleriyle **RF-temperature, eşik 0,50** seçildi. Seçim global ret
%1,98, en yüksek sınıf reti %4,53, bilinmeyen macro recall %96,02 idi. Sonraki
yarıya bakılarak seçim/eşik değiştirilmedi; bu bölüm önceki geliştirmede görüldü.

| Sonraki doğrulama yarısı | RF ham | RF temperature | XGB ham | XGB temperature |
| --- | ---: | ---: | ---: | ---: |
| Eşik | 0,50 | 0,50 | 0,53 | 0,51 |
| Bilinmeyen macro recall | %95,23 | %96,89 | %24,72 | %51,91 |
| Bilinen global yanlış ret | %3,98 | %4,38 | %0,89 | %0,80 |
| En yüksek sınıf yanlış ret | %29,49 | **%30,88** | %3,64 | %2,84 |
| Bilinmeyen precision | %72,02 | %70,51 | %71,67 | %84,62 |
| Bilinmeyen F1 | %82,21 | %81,97 | %32,53 | %55,48 |
| Bilinen Macro-F1, ret sonrası | %90,90 | %90,87 | %89,17 | %89,20 |
| Dokuz çıkışlı sistem Macro-F1 | %89,78 | %89,81 | %80,46 | %83,60 |

**Sorun çözülmedi:** Seçilen RF'de global %5 sağlandı ama Echo **222/719
(%30,88)** yanlış reddedildi; sınıf bazlı bütçe başarısız. Ham RF'de de Echo
212/719 (%29,49), yani temperature bunu gidermedi. RF-temperature HP Printer
recall %99,31, TP-Link Smart plug %94,48. XGB-temperature bu iki türde
%25,93 / %77,90 yakaladı; daha düşük retli alternatiftir, fakat sonraki-yarı
sonuçlarına bakılarak RF yerine seçilmedi. Dört aday da geçici geliştirme bulgusudur.

**Kontrollü etki:** Aynı yeni RF ağırlıklarında temperature bilinmeyen macro
recall'ı artırdı ama global ret de %3,98 → %4,38 arttı ve bilinmeyen F1 biraz
düştü (%82,21 → %81,97). XGB'de macro recall %24,72 → %51,91 arttı, global ret
%0,89 → %0,80 oldu. Bunlar kullanılan iki bilinmeyen sınıfla sınırlıdır.
Eski v1'in %7,20 global retine göre farkın tamamı kalibrasyon etkisi değildir:
model fit süresi ve sınıf bazlı bütçe de değişmiştir. Eski sonuçlar korunur.

| Bilinen olasılık tanılaması (ham → temperature) | RF | XGB |
| --- | ---: | ---: |
| 23 Eylül kalibrasyon NLL | 0,13845 → 0,13608 | 0,14385 → 0,12947 |
| Sonraki doğrulama yarısı NLL | 0,92102 → 0,79909 | 0,53886 → 0,41109 |
| Sonraki yarı çok-sınıflı Brier | 0,13994 → 0,13845 | 0,16425 → 0,15260 |
| Sonraki yarı confidence-ECE (10 kutu) | 0,02963 → 0,02395 | 0,06808 → 0,05215 |

Kalibrasyon bölümünün metrikleri temperature fit içidir; 24 Eylül fit dışı ama
daha önce geliştirmede görüldüğü için bağımsız test değildir. NLL/Brier/ECE
iyileşmesi sınıf bazlı düşük ret veya güvenilir bilinmeyen tespiti garantisi
değildir. Reddedilen bilinenler ve kabul edilen bilinmeyenler ölçütlerde kaldı.
Nihai model/eşik dondurulmadı, 25 Eylül ve bilinmeyen test türleri açılmadı.
Önceki model/CSV/ayar/manifest/rapor hash değerleri korundu; 30 test geçti.

Kanıtlar: [tasarım](../configs/calibration-v1.json), [rapor](../reports/calibration-v1.json),
[seçim eşik eğrileri](../reports/calibration-v1-thresholds.csv),
[geçici karar](../reports/calibration-v1-decision.json).
Yerel yeni modeller `models/rf-calibration-v1.joblib`,
`models/xgb-calibration-v1.joblib`, `models/xgb-calibration-v1.ubj`; Git dışındadır.
Joblib'in `model` alanı ham temel modeldir; seçilen kararın `method` ve
`temperature` değerine göre dönüşüm uygulanmalıdır. UBJ tek başına dönüşümü
ve cihaz adı eşlemesini içermez. Komut:
`./.venv/Scripts/python.exe scripts/evaluate-calibration.py`.

### Echo teşhisi ve geriye dönük kontrol (10 Aralık 2026)

Kaydedilmiş RF-temperature ve 0,50 eşik değiştirilmeden 24 Eylül'de yeniden
uygulandı. İlk doğrulama yarısında 12/719 Echo penceresi reddedildi; 12'sinin
de eşik öncesi tahmini doğruydu. Sonraki yarıda:

| Echo pencereleri | Adet | Medyan paket | Medyan IPv4 TCP oranı | Medyan en yüksek sınıf skoru |
| --- | ---: | ---: | ---: | ---: |
| Reddedilen | 222 | 1.248 | %98,88 | 0,384 |
| Doğru kabul edilen | 494 | 22 | %44,44 | 0,976 |

Kalan üç pencere Belkin wemo motion sensor olarak kabul edildi. Reddedilenlerin
216'sında ilk tahmin Netatmo Welcome, dördünde Echo, ikisinde Belkin sınıflarıydı.
218 ret 02:00–06:00 UTC aralığında (218/240); kalan saatlerde 4/479.
23 Eylül'deki 1.438 Echo penceresinin en yüksek paket sayısı 217, doğrulamanın
ilk yarısında 339. Sonraki yarıda 204 pencere en az 1.000 paket içeriyor.
Dolayısıyla yoğun TCP trafiği örüntüsü belirgin biçimde farklı; tek cihaz ve
tek kayıt, bunun nedenini ya da başka ağlara genellenmesini kanıtlamaz.
Aynı RF'nin ham skorları aynı 0,50 eşiğinde 212 ret verir; bu, kalibrasyonun
tek başına sorunu yaratmadığını destekler. Eşiği indirmek argmax sınıfını
değiştirmez; reddedilen 222 pencerenin yalnız dördü ilk sırada Echo'ydu.

23/24 Eylül'deki **40.197 satır** en geniş şemada ham paketlerden tekrar
doğrulandı; daha eski üç tablonun bütün satır ve sütunları yeni tablonun
karşılık gelen başlangıç sütunlarıyla birebir eşleşti. Sekiz modelin kayıtlı
Joblib hash, sınıf/özellik sırası, doğrulama metrikleri ve karışıklık
matrisleri; dört XGBoost UBJ'nin hash ve tahminleri yeniden kontrol edildi.
İki eşik deneyinde altı adayın seçim/sonraki-yarı metrikleri, 606 eşik eğrisi
satırı ve seçilen kararlar tekrar üretildi. Model eğitimi yeniden çalıştırılmadı.
Geliştirme yükleyicisinde test tarihinin, yapılandırmada doğrulama rolüne
taşınarak açılabilmesi engellendi; bu durum için regresyon testi eklendi.
25 Eylül dosyaları bu kontrolde açılmadı. Nihai karar dondurulmadı.

[Sayısal teşhis](../reports/echo-review-v1.json) · [Tekrar kontrol betiği](../scripts/review-development.py).

### Echo dayanıklılık deneyi (10 Aralık 2026)

`echo-robustness-v1`, 22 özellikli kayıtlı kontrolleri 18 özellikli
`window-view-v7-direction-shares` ile aynı örneklerde karşılaştırdı. Altı ham
hacim sayacı kaldırıldı, iki giden trafik payı eklendi. Boyut istatistikleri,
zamanlama ve protokol oranları korundu. İki aile yeni görünümde tekrar eğitildi
ve kalibre edildi; eşikler yalnız ilk yarıdan, aynı ret bütçeleriyle seçildi.
Kayıtlı kontrol metrikleri yeniden üretildi. Yeni model dosyası yazılmadı.

| Sonraki doğrulama yarısı | RF kontrol → aday | XGB kontrol → aday |
| --- | ---: | ---: |
| Echo doğru kabul | 494 → 498 / 719 | 494 → 498 / 719 |
| Echo yanlış ret | 222 → 213 / 719 | 6 → 43 / 719 |
| Bilinmeyen macro recall | %96,89 → %96,04 | %51,91 → %18,97 |
| Bilinen global yanlış ret | %4,38 → %4,50 | %0,80 → %1,33 |
| Sistem Macro-F1 | %89,81 → %89,52 | %83,60 → %81,59 |

23 Eylül'deki Echo maksimumu 217 pakettir. Bunu aşan 216 Echo penceresinde
dört koşul da eşikten önce **0/216 doğru** tahmin etti. Yeni RF görünümü
bu grupta beş ek pencereyi kabul etti, fakat hiçbiri Echo olarak doğru kabul
edilmedi. RF'nin genel Echo yanlış reti %29,62 ile sınıf bütçesinin üzerinde
kaldı; yeni XGB görünümü de %5 sınıf bütçesini aştı. Bu tek aday, kapsama
açığını çözmedi; başka yaklaşımların başarısız olacağını kanıtlamaz.
Sonraki yarı tasarıma yön veren teşhiste kullanıldığından bu sonuç bağımsız
test değildir. Mevcut aday ve eşikler değişmedi; 25 Eylül açılmadı.

[Deney raporu](../reports/echo-robustness-v1.json) · [Çalıştırma betiği](../scripts/evaluate-echo-robustness.py).

### Echo yön bazlı paket boyutu deneyi

16 özellikli v8 görünümü, v7'deki birleşik ortalama, min, max ve standart
sapma yerine iki yönün ortalama paket boyutunu kullanır. Eğitim, kalibrasyon,
eşik seçimi ve sonraki doğrulama yarısı v1 ile aynıdır. 23 Eylül Echo
maksimumunu (217 paket) aşan 216 pencerede RF 0, XGBoost eşik öncesi 1 doğru
tahmin yaptı; XGBoost o pencereyi reddetti, iki modelde de doğru kabul 0 kaldı.

| Sonraki doğrulama yarısı | RF kontrol → v8 | XGB kontrol → v8 |
| --- | ---: | ---: |
| Echo doğru kabul (tüm Echo) | 494 → 497 / 719 | 494 → 498 / 719 |
| Echo yanlış ret (tüm Echo) | 222 → 219 / 719 | 6 → 2 / 719 |
| Bilinmeyen macro recall | %96,89 → %95,69 | %51,91 → %9,61 |
| Sistem Macro-F1 | %89,81 → %89,41 | %83,60 → %79,50 |

Yoğun Echo sorunu çözülmedi. Aday alınmadı; mevcut model, eşik ve önceki
raporlar değişmedi. Nihai test açılmadı. Bu sonuç önceki teşhiste görülmüş
doğrulama pencerelerine aittir; bağımsız test değildir. Ayrı etiketli yoğun
örnekler olmadan aynı doğrulama diliminde tekrar tekrar özellik denenmemeli.

[v2 deney raporu](../reports/echo-robustness-v2.json).

### Nihai değerlendirme hazırlığı ve doğrulama provası (14 Aralık 2026)

`dbba63d` üzerinden devralındı. [Plan v1](../configs/final-evaluation-v1.json)
(`772f6ec`) yalnızca öneridir. [Protokol](experiment-protocol.md#nihai-değerlendirme-hazırlığı-14-aralık-2026)
seçim gerekçesini, dosya özetlerini, v5 sütunlarını, sınıf gruplarını, filtreleri
ve ölçüm yöntemini tanımlar. İlk doğrulama yarısında iki %5 sınırını da sağlayan
kalibre RF, dört aday arasında en yüksek bilinmeyen macro recall'a sahipti.
Sonraki yarıda yalnız Echo sınırı aştı. 222 reddin yalnız dördünde ilk tahmin
Echo olduğu için eşik düşürülmedi. Kontrol yarısına göre XGB'ye geçilmedi.

`c1dc6e9` sürümündeki [prova](../scripts/rehearse_evaluation.py) yerel
`models/rf-calibration-v1.joblib` SHA-256 özetini, 22 sayısal özelliği ve modelin
gerçek olasılık sütunlarını [kararla](../reports/calibration-v1-decision.json)
karşılaştırdı. T=1,202956621359951 ve sıkı `skor < 0,50` kuralıyla
[kayıtlı kontrol sonuçları](../reports/calibration-v1.json) birebir doğrulandı.
Karışıklık matrisinden ayrıca 600 doğru ret, 251 yanlış ret ve 13 yanlış kabul
sayıldı. Bu sayılarla hesaplanan bilinmeyen precision, recall ve F1 raporla eşleşti.

| 24 Eylül kaydında 02:00 UTC ve sonrası | Doğrulama sonucu |
| --- | ---: |
| Bilinen Macro-F1, ret öncesi / sonrası | %89,37 / %90,87 |
| Bilinmeyen precision | %70,51 (600/851) |
| Bilinmeyen pencere recall | %97,88 (600/613) |
| Bilinmeyen F1 | %81,97 |
| Bilinmeyen iki türün macro recall değeri | %96,89 |
| Bilinen yanlış ret | %4,38 (251/5.733) |
| Amazon Echo yanlış ret | %30,88 (222/719) |

**Model gecikmesi** son provada medyan 16,29 ms, p95 18,29 ms, maksimum
21,52 ms ölçüldü. Intel Core i7-14650HX, Windows 11, Python 3.14.2,
scikit-learn 1.9.1, NumPy 2.5.5 ve RF `n_jobs=1` kullanıldı. 10 ısınma
sonrasında 200 ayrı tek satırlık `predict_proba` çağrısı ölçüldü. PCAP okuma,
özellik çıkarımı, model yükleme, kalibrasyon ve eşik kararı bu süreye dahil
değil. Bu makinede doğrulama verisiyle yapılan prova, uçtan uca süre veya
nihai test başarısı hakkında sonuç vermez.

### Tek seferlik nihai ölçüm (15 Aralık 2026)

25 Eylül kaydının 537.650 paketinden 19.536 etiketli v5 satırı çıkarıldı.
Ham veri ve eski v3 tablosuyla [kontrol](../reports/final-test-v1-features.json)
geçti. Tarih aralıkları çakışmadı. Kapsam dışı 6.058, sınırdaki 19 ve beş
paketin altındaki 622 satır çıkarıldı. Model, kalibrasyon ve eşik değişmedi.

| Ölçüt | [Nihai sonuç](../reports/final-test-v1.json) |
| --- | ---: |
| Bilinen Macro-F1, ret öncesi / sonrası | %93,55 / %93,48 |
| Bilinmeyen precision / pencere recall / F1 | %94,01 / %97,30 / %95,63 |
| Bilinmeyen macro recall | %96,30 |
| Bilinen yanlış ret | %0,74 (85/11.465) |
| En yüksek sınıf yanlış reti | Belkin Wemo switch %2,47 (35/1.418) |
| Tek satır model gecikmesi, medyan / p95 | 17,23 / 19,94 ms |
| PCAP okuma ve v5 CSV üretimi | 112,37 sn |

Karışıklık matrislerinde 1.335 doğru ret, 85 yanlış ret ve 37 yanlış kabul
doğrulandı. Ret öncesi 728 bilinen hatasının 703'ü iki Belkin sınıfı arasında.
[Sınıf sonuçları, ortam ve sınırlılıklar](final-evaluation.md) ayrı kaydedildi.

## 8. Nelerde iyi ilerliyoruz?

1. **Çalışan uçtan uca ML başlangıcı var:** gerçek PCAP → cihaz/pencere → özellik → eğitim → doğrulama → kaydedilmiş model.
2. **Veri işleme kontrol edildi:** yaklaşık 2,28 milyon paket, IEEE 802.3 ayrımı ve pencere sınırları incelendi; bütün özellik satırları ham başlıklardan yeniden hesaplandı.
3. **Karşılaştırma koşulları sabit:** aynı eğitim/doğrulama satırları ve özelliklerle iki model ölçüldü; yeni model ilk RF dosyalarını değiştirmedi.
4. **Tekrarlanabilirlik temeli var:** parametreler, sürümler, SHA256 değerleri, sınıf eşlemeleri ve testler kayıtlı.
5. **Sonuçlar sınıf bazında inceleniyor:** yalnızca toplam skora bakılmıyor; zayıf Belkin sınıfları açıkça görünüyor.
6. **Test disiplini korunuyor:** eğitim komutları test rolünü reddediyor; ilk model çalıştırmaları test dosyasını açmayı engelleyen ek kontrol altında yapıldı.

## 9. Sınırlar ve henüz başaramadıklarımız

- İlk nihai deney bir ağdan üç ardışık kayda dayanır. Çoğu sınıfta tek fiziksel örnek var. Sonraki dönemlerde ve YourThings karşılaştırmasında başarı değişti. Farklı cihaz ve ağlara genelleme açık.
- Pencereler zamansal olarak ilişkili. Binlerce pencere binlerce bağımsız fiziksel deney demek değildir.
- Doğrulama günü geliştirme için tekrar kullanıldıkça ona uyum riski artar. Bütün denemeler kaydedilmeli; nihai test model/eşik seçiminde kullanılmamalı.
- Zamanlama, ilk protokol oranları ve dar kapsamlı IPv4 DNS/hedef özellikleri 23/24 Eylül için eklendi. IPv6 tek gruptur; IPv6 hedefleri, TCP/şifreli DNS, mDNS ve sıkıştırılmış sorular ayrıştırılmaz. Eski 10/15/22 özellikli sonuçlar korunuyor; v6 iyileşme sağlamadı.
- Doğrulamanın ikinci yarısında Echo yanlış reti %30,88, nihai testte %0,63 (9/1.438) oldu. Bu doğrulama yarısında 216 Echo penceresi 23 Eylül maksimumu olan 217 paketi aştı. Testte en yoğun Echo penceresi 211 paket içerdi. Yoğun trafik sorunu açık. Saha yanlış alarm oranı ölçülmedi.
- API tek arka plan işçisiyle çalışır. SQLite veya PostgreSQL son sekiz biten işi saklar. Yarım işler otomatik tekrar çalıştırılmaz. Compose uygulama ve veritabanını başlatır. Ayrı işçi servisi yoktur.
- Son rapor, sunum ve demo videosu hazırlanmadı. Mevcut belge, bitirme raporunun yerine geçmez.
- Otomatik testler ve ham veri doğrulamaları her olası dosyanın hatasız işleneceğini garanti etmez.

## 10. Kod haritası

| Dosya/klasör | İşlev |
| --- | --- |
| [inspect-pcap.py](../scripts/inspect-pcap.py) | Etiket okuma, Ether/Dot3, cihaz envanteri ve pencere özellikleri |
| [analyze-capture.py](../scripts/analyze-capture.py) | Yerel PCAP dosyasından kayıtlı modelle geçici pencere kararları |
| [main.py](../backend/app/main.py) | Token korumalı yerel API ve arka plan analiz işi |
| [analysis_store.py](../backend/app/analysis_store.py) | Yerel SQLite iş durumu ve sonuç saklama |
| [validate-features.py](../scripts/validate-features.py) | Ham başlıklardan bağımsız özellik kontrolü |
| [download-unsw.ps1](../scripts/download-unsw.ps1) | Veri indirme, boyut ve yerel SHA256 kaydı |
| [compare-captures.py](../scripts/compare-captures.py) | Günler arası cihaz/pencere yoğunluğu |
| [training_data.py](../scripts/training_data.py) | Şema başına sabit 10/15/22/26 özellik, SHA256 kontrolü, sınıf/filtre/zaman ayrımı |
| [timing_features.py](../scripts/timing_features.py) | Pencere içi sıralı zaman farkı istatistikleri |
| [protocol_features.py](../scripts/protocol_features.py) | En dış protokol grubunun cihaz/pencere içi oranları |
| [dns_target_features.py](../scripts/dns_target_features.py) | Giden IPv4 hedef/port çeşitliliği, DNS sorgu/ad sayıları |
| [raw_dns_targets.py](../scripts/raw_dns_targets.py) | Bağımsız ham byte-offset DNS/hedef okuyucusu |
| [run-timing-experiment.py](../scripts/run-timing-experiment.py) | Test erişimini engelleyerek ayrı üretim/doğrulama/eğitim/karşılaştırma; `--protocols` v5, `--dns-targets` v6 |
| [train-baseline.py](../scripts/train-baseline.py) | Eğitim, doğrulama, referans, model ve rapor kaydı |
| [model_helpers.py](../scripts/model_helpers.py) | RF/XGBoost üretimi, sınıf kodlama ve adlara dönüş |
| [open_set.py](../scripts/open_set.py) | Sınıf-skor eşlemesi, sıkı eşik reddi, bütün örneklerde ölçütler |
| [evaluate-open-set.py](../scripts/evaluate-open-set.py) | Yalnız doğrulamada kronolojik eşik/model seçimi ve sonraki-yarı kontrolü |
| [probability_calibration.py](../scripts/probability_calibration.py) | Temperature, bilinen NLL/Brier/ECE ve zamansal bölme |
| [evaluate-calibration.py](../scripts/evaluate-calibration.py) | Aynı fit ağırlıklarında ham/kalibre kontroller ve sınıf bazlı ret bütçesi |
| [rehearse_evaluation.py](../scripts/rehearse_evaluation.py) | Öneri ve dosya kontrolleri, 24 Eylül sonraki yarı provası ve tek pencere gecikmesi |
| [final_data.py](../scripts/final_data.py) | Dondurulmuş karar için ayrı v5 CSV üretimi, ham paket ve eski v3 satırlarıyla karşılaştırma |
| [final_evaluation.py](../scripts/final_evaluation.py) | Doğrulanmış tablo üzerinden tek seferlik nihai ölçüm ve gecikme raporu |
| [compare-models.py](../scripts/compare-models.py) | Aynı deney koşullarını doğrulayarak rapor karşılaştırma |
| [configs/](../configs/) | Dondurulmuş başlangıç deneyleri |
| [reports/](../reports/) | Küçük envanterler, metrikler, doğrulama kayıtları |
| [tests/](../tests/) | 48 Python testi |
| [backend/](../backend/), [frontend/](../frontend/) | Yerel FastAPI, SQLite ve React/Vite paneli |
| [ml/](../ml/) | Gelecekte ortak paket; şu an gerçek eğitim kodu scripts altında |

Planlanan uygulama mimarisi [architecture.md](architecture.md) içindedir; oradaki işçi/API/veritabanı anlatımı uygulanmış özellik sanılmamalıdır.

## 11. Ortam ve yerel dosyalar

Windows/PowerShell; proje klasörü `C:/Users/Emincan/Desktop/iot_proje`. Python ortamı `.venv/Scripts/python.exe`, Python 3.14.2.

Sabit paketler [requirements.txt](../requirements.txt) içinde: Scapy 2.8.0, scikit-learn 1.9.1, NumPy 2.5.5, SciPy 1.18.1, joblib 1.6.0, threadpoolctl 3.8.0, XGBoost 3.4.1. Yeni ortamda uyumluluk varsayılmamalı; sürümler ve testler doğrulanmalıdır.

Yerel model örnekleri

- `models/rf-calibration-v1.joblib` (panel)
- `models/rf-baseline-v1.joblib`
- `models/xgb-baseline-v1.joblib`
- `models/xgb-baseline-v1.ubj`

Joblib paketleri model, özellik sırası, ayarlar ve sürümleri içerir; XGBoost paketinde ayrıca etiket kodlayıcısı vardır. Native UBJ dosyası tek başına cihaz adlarını açıklamaz; eşleme rapordaki `label_encoding` veya paket kodlayıcısından alınmalıdır.

Ham PCAP'ler `data/raw/`, büyük özellik tabloları `data/processed/`, geçici çıktılar `data/interim/` altında. Resmî cihaz listesi `data/metadata/List_Of_Devices.txt`. Bu dosyalar ve modeller Git dışında; yeni klon yalnızca kod/ayar/raporları getirir. Yerel dosyalar korunmalı veya aynı kaynaklardan tekrar üretilmelidir. İndirme ve arşiv açma adımları [dataset.md](dataset.md) içindedir.

Scapy, libpcap sağlayıcısı bulunmadığına dair uyarı verebilir; dosyadan okuma bu ortamda çalışıyor. Canlı yakalama gerekmez. İlk ortam incelemesinde Docker ve Wireshark standart konumlarda bulunamadı; kuruldukları varsayılmamalıdır.

## 12. Temel komutlar

Proje kökünde PowerShell kullanılır. Mevcut ortamı yeniden oluşturmak gerekmez.

```powershell
# Yeni klon/ortam için:
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Sağlık kontrolleri:
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
node --test frontend/tests/device-history.test.js

# Kayıtlı RF ve 24 Eylül v5 CSV'siyle salt okunur doğrulama provası:
.\.venv\Scripts\python.exe scripts/rehearse_evaluation.py

# Veri gerekiyorsa:
.\scripts\download-unsw.ps1 -Dates '16-09-23','16-09-24','16-09-25' -IncludeDeviceList

# Bir dosyanın mevcut özellik şemasıyla yeniden üretimi:
.\.venv\Scripts\python.exe scripts/inspect-pcap.py data/raw/16-09-23/16-09-23.pcap --all --features-csv data/processed/16-09-23-features.csv
.\.venv\Scripts\python.exe scripts/validate-features.py data/raw/16-09-23/16-09-23.pcap data/processed/16-09-23-features.csv reports/16-09-23-devices.csv

# Mevcut deneylerin tekrar çalıştırılması:
.\.venv\Scripts\python.exe scripts/train-baseline.py
.\.venv\Scripts\python.exe scripts/train-baseline.py --config configs/xgboost-baseline.json
.\.venv\Scripts\python.exe scripts/compare-models.py reports/rf-baseline-v1.json reports/xgb-baseline-v1.json --csv reports/baseline-model-comparison.csv
```

Tekrar eğitim mevcut deney adının model/raporunu yazar. Var olan başlangıç sonuçları korunacaksa yeni ayarlar ve yeni deney adı kullanılmalıdır. Normal devam için mevcut modelleri tekrar eğitmek şart değildir.

Git bazı oturumlarda sahiplik farkı bildiriyor. Bu projeye özgü komut seçeneği kullanıldı; global güvenlik ayarı değiştirilmedi:

```powershell
git -c safe.directory=C:/Users/Emincan/Desktop/iot_proje status --short
```

## 13. Kaldığımız yer ve sonraki oturum

### 22 Aralık 2026 — Son analizler listesi ve cihaz içi güven/sapma grafiği

Yerel panel ve API'ye iki yeni kullanım ve gözlem özelliği eklendi. Model,
0,50 eşiği, v5 özellikleri, deney sonuçları ve kapalı dönemler değişmedi.
Yeni yerel commit'ler henüz GitHub'a gönderilmedi; gönderim için açık onay
bekleniyor.

- Depolama katmanı (`backend/app/analysis_store.py`) `analyses` tablosunda
  temizlenmiş `capture_name` saklar, eski SQLite/PostgreSQL tablolarını açılışta
  günceller ve `list_recent()` ile cihaz/uyarı sayılarını döndürür.
- `GET /analyses` (ve paketli `/api/analyses`) Bearer token korumasıyla aktif ve
  son sekiz bitmiş analizi listeler; panel sol sütunundaki **Son analizler**
  listesi tek tıkla geri açmayı sağlar.
- Cihaz detay ekranında [device-drift.js](../frontend/src/device-drift.js) ve
  `DeviceConfidenceChart` seçili analizdeki puanlanan dakikaların zaman içi
  güven çizgi grafiğini, 0,50 eşik çizgisini, karar geçişlerini ve ilk/son yarı
  güven farkını gösterir. Bu görünüm yalnızca analiz içi karar kararlılığını
  özetler; yeni model eğitimi veya cihaz güvenliği çıkarımı yapmaz.
- Doğrulama: yerelde 133 Python testinin 129'u geçti (ayrı PostgreSQL veritabanı
  tanımlı olmadığı için 4 PostgreSQL testi atlandı), 23 JavaScript testi,
  `pip check`, Vite üretim derlemesi ve gerçek RF ile `scripts.verify_demo`
  geçti.

### 22 Aralık 2026 — Paylaşım koşulları, gereksinimler ve doğrulama

F3 önerisi `a946ab8` ile GitHub'a gönderildi.
[Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50853538889)
başarılı. Aşağıdaki 21 Aralık kaydı o gönderimden önceki durumu anlatır.
22 Aralık'taki üç değişiklik için gönderim onayı alındı. Sonraki
değişiklikler ayrı onay gerektirir.

- `43e2245` ile [N4 dökümü](data-sharing.md) üç veri kaynağını, atıfları,
  çıktıların saklanmasını ve paylaşım kararlarını kaydetti. Dört eski
  CSV'de 182 satır ve 66 farklı MAC değeri sayıldı. Bu dosyalar ve
  geçmiş korundu. Paylaşım için sentetik örnek ve adres içermeyen
  toplu sonuç kullan. Mevcut CSV'leri yeniden dağıtma.
- `943f919` ile [API testi](../tests/test_analysis_api.py) beş analiz
  işlemini iki adres biçiminde eksik ve geçersiz token ile denetledi.
  5 × 2 × 2 = 20 istek 401 döndü. Geçerli token ile aynı tamamlanmış
  işin durumu, sonucu, cihazları ve uyarıları iki yoldan da okundu.
- Geçici ve ayrı bir PostgreSQL 18.7 ile **129 Python testi** geçti.
  Üç PostgreSQL testi dâhil, atlanan yok. 19 JavaScript testi, `pip check`,
  Vite üretim derlemesi ve gerçek RF ile `scripts.verify_demo` geçti.
  Windows'ta libpcap sağlayıcısı ve Starlette TestClient'ın httpx
  kullanımıyla ilgili uyarılar görüldü. Dosya okuma tamamlandı.
- Chrome'da geçici SQLite ve sentetik kayıtla iki cihaz, altı satır,
  dört puansız pencere ve iki uyarı doğrulandı. Tür, güven ve UTC
  filtreleri, geçmişten dönüş, grafikler ve üç ana tablonun sıralama
  yönleri denetlendi. 320, 390, 768 ve 1366 pikselde sayfa taşmadı.
  Yenilemeyle token alanı boşaldı. Aynı kimlikle, ikinci kez yüklemeden
  sonuç açıldı. [Compose provası](demo.md) 21 Aralık'a ait.

**Devam** — [Gereksinim tablosundaki](requirements.md) F3 maddesi için
[puanlanamayan pencerelerin](window-acceptance.md) nasıl değerlendirileceğini
netleştir. Adresli eski CSV'lerin dağıtım kapsamını teyit et veya adres
içermeyen özet ve mevcut kopyalar için karar al. Model, panel,
eşik ve kayıtlı sonuçlar korunuyor. Yeni başarı ölçümü yapılmadı.
12 Ekim 2016 ile Mart–Nisan 2017 kapalı.

### 21 Aralık 2026 — F3 için önerilen kabul ölçütü

`ae2d1d1` ve `068dcc4` onayla GitHub'a gönderildi. Uzak `main` doğrulandı
ve [Actions kontrolleri](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50852561573)
geçti. Aşağıdaki F3 çalışması yerelde kaldı.

[Kabul metni ve örnek](window-acceptance.md) mevcut davranışı tanımlar.
Her gözlenen cihaz dakikası için bir satır gösterilir. Kaydın sınırları
ve beşten az paketli dakikalar gerekçeyle puansız kalır. Diğer dakikalarda
skor 0,50 ve üstündeyse sınıf adı, altındaysa tek uyarı ve bilinmeyen
adayı kararı verilir. Model, eşik ve panel değişmedi.

İki yeni test kısa kayıtları ve cihazın kayda sonradan girmesini kapsar.
Beş dakikalık örnekte skor, etiket ve uyarı sayısı birlikte denetlendi.
Yerelde 129 Python testinden 126'sı geçti. Ayrı veritabanı olmadığı için
üç PostgreSQL testi atlandı. 19 JavaScript testi, `pip check` ve gerçek
modelle sentetik SQLite demosu geçti. Nihai ölçüm tekrarlanmadı.

**Açık karar** — İlk formdaki “her pencereye tür ve güven skoru”
ifadesinin bu yorumunu danışmanla netleştirmek gerekiyor. N4 için veri
kaynaklarının ve çıktıların paylaşım koşullarını belgelemek sırada.

### 21 Aralık 2026 — Temiz Compose kurulumu ve sistem testleri

`9187f10` sürümüne kadar dört panel commit'i GitHub'a gönderildi.
Actions kontrolleri geçti. Hızlı ekran daraltmalarında zaman grafiği
yeniden çizilene kadar sayfa taşıyordu. `ae2d1d1` grafiğin genişliğini
kapsayıcıyla sınırladı. Chrome'da sekiz boyut geçişinde taşma kalmadı.

**N5** — Docker Engine 29.1.3 ve Compose 2.40.3 ile geçici Ubuntu/WSL2
ortamında `ae2d1d1` Git arşivine yerel model ve geçici `.env` eklendi.
Boş PostgreSQL 18.7 birimiyle `docker compose up --build --wait` iki
servisi de sağlıklı başlattı. RF dosyasının özeti eşleşti, bağlantısı salt
okunurdu. Bu ön koşullarla tek komut ve kalıcılık doğrulandı. Git tek
başına ağırlıkları sağlamaz. Windows'taki mevcut panel ve veritabanı
provanın dışında tutuldu. [Tekrar adımları](demo.md) kaydedildi.

| Chrome ile yüklenen kayıt | Cihaz | Pencere | Bilinen | Uyarı | Puansız |
| --- | ---: | ---: | ---: | ---: | ---: |
| İki cihazlı sentetik demo | 2 | 6 | 0 | 2 | 4 |
| 24 Eylül doğrulama kaydından 15 dakika | 17 | 202 | 107 | 47 | 48 |

- Her iki kayıtta Windows/SQLite ile Compose/PostgreSQL sonuç, cihaz ve
  uyarı alanları eşleşti. Karşılaştırmada analiz kimliği çıkarıldı ve
  ondalıklar 10 basamağa yuvarlandı. `down` ve `up --wait` sonrası iki
  konteyner kimliği değişti. Aynı analiz kimlikleriyle alınan üç yanıtın
  JSON alanları anahtar adına göre sıralandı. Yanıtların SHA-256 özetleri
  yuvarlama veya alan çıkarma olmadan eşleşti.
- Chrome'da filtreler, grafikler, MAC geçmişinden dönüş, tüm sütunların
  iki yönü, dokuz sayfalık paket sırası ve kimlikle yeniden açma sınandı.
  Ekran kontrolü 320–1366 piksel arasında altı genişliği kapsadı.
- Eşdeğer PCAP ve PCAPNG aynı sonucu verdi. Dört paketli dakika uyarı
  üretmedi. Dört etkin iş varken beşinci istek 429, hazır olmayan sonuç
  409 döndürdü. Eksik kayıt hata olarak kaldı. Dokuzuncu iş bitince
  ilk kayıt ve ilişkili satırları silindi. Yedi tamamlanmış ve bir hatalı
  iş, 29 cihaz satırı ve 58 uyarı kaldı. Sahipsiz uyarı bulunmadı.
- Ayrı PostgreSQL test veritabanıyla 127 Python testi ve 19 JavaScript
  testi geçti. Vite derlemesi ve `pip check` başarılı. Dosya boyutu sınırı
  birim testinde küçültülerek sınandı. 512 MiB dosya yüklenmedi.
  Model başarısı yeniden ölçülmedi.

**Sırada** — F3 için puanlanabilir pencere tanımını netleştirmek ve N4
için veri kaynaklarıyla türetilmiş çıktıların paylaşım koşullarını kaydetmek
var. RF, eşik ve kapalı dönemler korunuyor. Yeni yerel değişiklikler için
GitHub gönderim onayı alınmadı.

### 21 Aralık 2026 — Tüm sonuç sütunlarında sıralama

[Panelde](../frontend/README.md) cihazlar MAC adresi, son görülme, son
tahmin, güven, pencere sayısı, uyarı sayısı ve karar gerekçesine göre
iki yönde sıralanabilir. Uyarı, pencere ve cihaz geçmişi tablolarında da
her başlık çalışır. Dar ekranda aynı seçenekler Sıralama menüsündedir.
Sıralama filtrelerden sonra ve sayfalama öncesinde uygulanır. Tarihler
UTC zamanına, gerekçeler görünen kısa başlığa göre sıralanır. Eşit değerler
varsayılan sırayı korur. Uyarı listesinde şu anda tek tür düşük güvendir.

19 JavaScript testi ve üretim derlemesi geçti. Chrome'da geçici SQLite
ile 105 sentetik pencerede dört görünümün tüm başlıkları ve 320–1366 piksel
genişlikler sınandı. 24 Eylül örneğindeki 17 cihaz, 47 uyarı ve 202 pencereyle
iki yön ve dokuz sayfada paket sıralaması doğrulandı. Yerel sunucudaki
HTML, JavaScript ve CSS derlemeyle eşleşti. Model, eşik ve API değişmedi.
Yeni yerel commit'ler için gönderim onayı bekleniyor. F3, N4 ve N5 açık.

### 21 Aralık 2026 — Güven sıralaması ve karar açıklamaları

Önceki beş commit `ec05dcd` sürümüne kadar onayla GitHub'a gönderildi ve
uzak `main` doğrulandı. Sonraki yerel değişiklikler için ayrı onay gerekir.

- `f6c5056` cihaz, uyarı, pencere ve cihaz geçmişini güvene göre iki yönde
  sıralar. Önce filtreler, ardından ham skor sıralaması, en son sayfalama
  uygulanır. Puansızlar her iki yönde sonda. Cihazda son puanlı dakika esas.
- `26fc402` satırın eşik, sınır dakikası veya az paket gerekçesini gösterir.
  Bu, kayıtlı karar kuralının açıklamasıdır. Özellik katkısı veya cihaz
  güvenliği çıkarımı yapılmaz. Eşikte kabul ve puanlama kuralları değişmedi.
- Sonuç ekranında yükleme, filtre ve grafikler daraltılabilir. Cihaz türleri
  etiketli çubuklarla gösterilir. API tokenı korunur ve kullanım amacı giriş
  alanında açıklanır. Model, API ve veritabanı değişmedi.

13 JavaScript testi, üretim derlemesi ve geçici SQLite ile sentetik demo
geçti. Chrome'da ayrı bir oturumda 105 kontrollü pencereyle beş sayfalık
sıralama, eşitlik, puansızlar, cihaz geçmişi ve mobil görünüm sınandı.
24 Eylül doğrulama kaydından alınan 15 dakikalık yerel örnekte 17 cihaz,
202 pencere ve 47 uyarı görüntülendi. Bu bir arayüz kontrolüdür.
Önceki F3, N4 ve N5 teslim adımları açık kalır.

### 21 Aralık 2026 — Cihaz ve uyarı paneli

20 Aralık belgeleri `34f6d38` ve `d1e06ea` ile GitHub'a gönderildi.
Bu bölümdeki çalışmalar `ec05dcd` ile GitHub'a ulaştı.

- `00129d5` ile analiz başına cihaz ve uyarı kayıtları eklendi. İlk açılış
  eski JSON'dan eksik satırları üretir. Analiz, MAC ve UTC dakika başına
  tek uyarı tutulur. Sekiz iş sınırını aşan analizin bağlı satırları da silinir.
  Kayıtlı sonuç tekrar açıldığında model çağrılmaz.
- `4560a8d` cihaz, uyarı ve pencere görünümlerini ekledi. Tür filtresi
  analizdeki son kabul edilmiş sınıfa dayanır. Tarih filtresi iki UTC
  sınır dakikasını içerir. Güven yüzdesi süzülürken puansız satırlar elenir.
- `694f159` ile tür dağılımı her MAC'in filtre içindeki son puanlanan
  kararını gösterir. Puanlanmayanlar ayrı grupta. Zaman grafiği her düşük
  güvenli pencereyi bir kez sayar. Filtreler sayfalama öncesinde uygulanır.
- `1eaf63a` sürükle-bırak, daraltılabilir filtreler ve mobil görünümü ekledi.

**Kriterler** — Formdaki F4, F5 ve F6 için kayıt, filtre ve grafik davranışı
uygulandı. F3'ün “her pencere” ifadesi hâlâ açıklama gerektiriyor.
İlk ve son dakika ile beş paketten az trafik puanlanmaz. Düşük güvenli
pencerede skor gösterilir ancak sınıf atanmaz. Eşitlikte kabul korunur.
Kural ve model değişmedi. Kapalı dönemler ve geçmiş deneyler korunuyor.

**Kontrol** — Geçici PostgreSQL 18.4 ve SQLite ile 127 Python testi,
8 JavaScript testi, Vite derlemesi ve `pip check` geçti. [Demo](demo.md)
gerçek modelle iki sentetik cihaz, altı pencere, iki puanlanan satır ve
iki uyarı üretti. Geçici SQLite yeniden açıldığında üç sonuç da aynıydı.
Chrome'da gerçek modelle sentetik yükleme ayrıca denendi. Kontrollü arayüz
örneğinde 7 cihaz, 105 pencere ve 27 uyarı ile filtreler, grafikler, geri
dönüş, sayfalama ve kimlikle açma sınandı. 325–1440 piksel arasında altı
genişlik kontrol edildi. Bu sayılar model başarısı ölçümü değildir.

**Sonraki adım** — F3 kabul metnini teslim belgesinde açıkça tanımla.
N4 için kaynak ve paylaşım koşullarını, N5 için güncellenmiş panelin temiz
Compose kurulumunu doğrula. Bu turda Compose yeniden çalıştırılmadı.
Yeni model seçimi yapılmadı. 12 Ekim 2016 ve Mart–Nisan 2017 kapalıdır.
Bağımsız değerlendirme için [ayrı veri planı](paired-rf-validation.md) geçerli.

### Önceki oturumlar

**14 Aralık 2026** — Kullanıcı onayıyla [final-test-v1](../configs/final-test-v1.json)
kararı ölçüm öncesinde donduruldu. `e0f23cd` sürümündeki öneri, protokol ve
kalibrasyon raporları korundu. Doğrulamadaki Echo yanlış reti %30,88 ile
sınıf başına %5 sınırını aştı. Bu sınırlılık kabul edildi, sınır değiştirilmedi.
Modelin SHA-256 özeti, gerçek sütun sırası, 22 özellik, T, eşik, günler,
sınıflar ve gecikme yöntemi sabit. Tek aday RF-temperature, eşik 0,50.
API ve demo aynı ağırlıkları eski geçici karar dosyasıyla kullanıyor.

**15 Aralık 2026** — 25 Eylül için ayrı v5 CSV ve bağımsız doğrulama kaydı
hazırlandı (`e0cbd16`). [Tek seferlik ölçümün sonuçları](../reports/final-test-v1.json)
[nihai rapora](final-evaluation.md) ve [README'ye](../README.md) işlendi.
48 Python ve 2 JavaScript testi geçti. `pip check` sorun bildirmedi.
Modeli yeniden çalıştırmadan matrislerden ana ölçütler tekrar hesaplandı.
GitHub `main` üzerinde `e0cbd16` ve birleştirilmiş sonuç kaydı `02fe282`
on dakika arayla gönderilip doğrulandı.

**15 Aralık 2026, ek değerlendirme** — Nihai testi izleyen iki UNSW kaydı
[ölçümden önce ayrıldı](../configs/temporal-check-v1.json). 26 ve 27 Eylül
için 1.100.883 paket, 39.487 etiketli pencere ve filtrelerden sonra 25.652
puanlanan pencere vardı. Model, v5 ve eşik korundu. [Sonuçlara](../reports/temporal-check-v1.json)
göre bilinmeyen F1 sırasıyla %83,53 ve %65,00, bilinen yanlış ret %4,36 ve
%12,31. SmartCam ve Belkin hareket sensörü iki gün de sınıf başına %5
sınırını aştı. 27 Eylül'de 1.438 SmartCam penceresinin 1.306'sı eşik öncesi
Echo olarak tahmin edildi. İki ek günün matrisleri ayrı hesapla doğrulandı.
52 Python ve 2 JavaScript testi geçti. `pip check` sorun bildirmedi.

**15 Aralık akşamı** — Kullanıcı, yedi yerel değişikliğin dört commit halinde
beşer dakika arayla gönderilmesini onayladı. Plan `86c3986`, hazırlama ve ölçüm
kodu `35201a2`, doğrulama ve sonuçlar `564ef1e` içinde. Son grup rapor testlerini
ve belgeleri içeriyor. Raporların `revision` alanları ölçüm anındaki yerel
sürümleri gösteriyor. `82b4e98` ile kullanılan hazırlama betiği ve `20b572a`
ile kullanılan ölçüm kodu `35201a2` içinde aynı haliyle bulunuyor. Bu onay
sonraki çalışmaları kapsamıyor.

### 16 Aralık 2026 — 13 günlük eğitim

Kullanıcı 13 kayıt günüyle eğitim ve doğrulamayı onayladı. Üç günlük taslak
(yerel `82ca6a4`) çalıştırılmadan [yeni planla](../configs/thirteen-day-v1.json)
değiştirildi. Günler tahminlere bakılmadan belirlendi.

| Görev | 2016 kaydı |
| --- | --- |
| Tek günlük kontrol | 23 Eylül |
| 13 günlük eğitim | 23 Eylül ve 28 Eylül–9 Ekim |
| Yalnız bilinenlerle sıcaklık kalibrasyonu | 10 Ekim |
| Model ve eşik seçimi | 11 Ekim kaydının ilk yarısı |
| Seçimi değiştirmeyen doğrulama | 11 Ekim kaydının ikinci yarısı |
| Kapalı bağımsız test | 12 Ekim |

24 Eylül önceki doğrulama olarak kaldı. 25–27 Eylül bu deneye girmedi.
12 Ekim'i indirme veya puanlama. 14 yeni kayıttaki 15.482.082 paket bağımsız
ham başlık kontrollerinden geçti. 13 günlük eğitimde 145.137, kalibrasyonda
10.050, seçimde 5.487 ve sonraki doğrulamada 5.498 pencere kullanıldı.

[Sonuçlar](../reports/thirteen-day-v1.json) ve [yorum](thirteen-day.md)
yerelde kayıtlı. 11 Ekim'in ilk yarısında ret öncesi sabit sekiz sınıflı
Macro-F1, 13 günlük RF için %79,86 ve XGBoost için %79,62 oldu. %85 hedefi
sağlanmadı. İkinci yarıdaki gözlenen yedi sınıfta sırasıyla %91,45 ve %91,75
ölçüldü. İki model de eşik 0,50 ile 720 SmartCam penceresinin tamamını
doğru kabul etti. RF'de 426 hatanın 424'ü Belkin çifti arasındaydı.
Tek bilinmeyen HP Printer için F1 sırasıyla %96,13 ve %23,94 oldu.
Withings, TP-Link ve yoğun Echo doğrulama örneği yoktu.

Dört modelin matrisleri ve eşikleri ayrı bir hesapla doğrulandı. 65 Python
ve 2 JavaScript testi geçti. `pip check` sorun bildirmedi. Yeni Joblib ve UBJ
dosyaları Git dışında. Panel eski RF ve 0,50 eşiğini kullanmaya devam ediyor.

Kullanıcının onayladığı 11 yerel commit, GitHub `main` dalına dört grup
halinde ikişer dakika arayla gönderildi. Plan ve veri hazırlığı `31ef5c0`,
eğitim kodu `4500a56`, ölçümler `292396b`, test ve belgeler `34a79da`
olarak doğrulandı. Özgün yerel sürümler `refs/backup/iot-thirteen-f4e30b2`
altında korundu. Bu onay sonraki işleri kapsamıyor.

### 16 Aralık 2026 — Belkin incelemesi

[Beş dakikalık geçmiş kuralı](../configs/belkin-history-v1.json) 13 günlük
RF ve XGBoost üzerinde denendi. 11 Ekim ikinci bölümünde RF'de ret sonrası
413 karışma 12'ye, XGBoost'ta 408 karışma 6'ya indi. Reddedilen pencereler
birebir aynı kaldı. [Sonuçlar](../reports/belkin-history-v1.json) ayrı bir
zaman sıralı hesapla doğrulandı. 69 Python ve 2 JavaScript testi geçti.
Panel ve ana deney kararı değişmedi.

Bu inceleme GitHub'a `7065038` ve `f182e7e` olarak gönderildi.

### 17 Aralık 2026 — Ocak ve Şubat 2017

[Plan](../configs/iotraffic-2017-v1.json) arşiv açılmadan önce kaydedildi.
Dryad ZIP'inin boyutu ve SHA-256 özeti eşleşti. 26 `.pcap` ile bir
`.pcapng` dosyası doğrulandıktan sonra yalnızca indirilen `pcaps.zip`
silindi. Kayıtlar `data/raw/iotraffic-2017-v1/` altında, 26 aylık tablo
`data/processed/iotraffic-2017-v1/` altında. Her iki dizinde de
`manifest.json` var. Bunlar ve modeller Git dışında kalır. Canary'nin
kaynak dosyasında son blok 104 bayt eksik. Canary ve Awair'den iki ayda
da puanlanabilir pencere çıkmadı. TP-Link priz yalnız Şubat'ta yedi
pencereyle temsil edildi. Withings bebek monitörü kapsaması hâlâ açık.

23 Eylül eğitim kaydında 11.964 pencerenin ve yeni arşivde seçilen 30
Echo penceresinin 22 özelliği önceki okuyucuyla eşleşti. `667dfce` ile
13 günlük RF ve XGBoost, eşik 0,50 ve [Belkin kuralı](belkin-history.md)
değiştirilmeden ölçüldü. [Rapor](../reports/iotraffic-2017-v1.json)
ve sayım testleri `2dabf96` sürümünde. 82 Python ve 2 JavaScript testi
geçti. `pip check` sorun bildirmedi.

| Ay | Bilinen sınıf | RF ret öncesi Macro-F1 (gözlenen) | RF yanlış ret | RF bilinmeyen F1 | XGBoost bilinmeyen F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ocak | 7 | %88,94 | %2,52 | %71,86 | %6,84 |
| Şubat | 4 | %99,18 | %2,01 | %76,04 | %18,49 |

Şubat'taki sınıf eksikleri nedeniyle bu yüzdeler aylık iyileşme
göstermiyor. Ocak'ta RF, Echo ve Dropcam için %5 sınıf sınırını aştı.
Geçmiş kuralı retleri değiştirmedi. [Ayrıntılı karşılaştırma](iotraffic-2017.md)
her iki modelin sabit sekiz sınıflı sonuçlarını, iki bilinmeyen grubunu ve
tek pencere gecikmelerini ayrı veriyor. Bu aylara göre karar değişmedi.

### 17 Aralık 2026 — 43 günlük eğitim ve uygulama

Önceki dokuz commit `cd0b06b` ile `1381fa2` arasında ayrı ayrı GitHub'a
gönderildi. Her gönderim uzak `main` üzerinde doğrulandı. Sonraki
11 commit de ayrı onayla `64f3152` sürümüne kadar gönderildi.

[Kapsama kontrolünde](../reports/extended-development-v1-coverage.json)
15 Ekim–31 Aralık 2016 UTC aralığında 560.042 kullanılabilir pencere vardı.
Her cihazın günlük ilk ve son etkin dakikası ile beşten az paketli
dakikalar çıkarıldı. [Plan](../configs/extended-development-v1.json)
eğitimden önce kaydedildi. İlk 13 güne 15 Ekim–13 Kasım eklendi.
426.543 eğitim ve 14–17 Kasım'dan 26.202 bilinen kalibrasyon penceresi
kullanıldı. HP ve TP-Link yalnız doğrulamaya girdi. 18 Kasım–31 Aralık
doğrulamasında 222.619 pencere vardı. Withings doğrulamada yoktu.

| Model | Ret öncesi Macro-F1, 7 / 8 sınıf | Yoğun Echo doğru / 202 | Belkin hatası, önce / geçmişle | Bilinmeyen F1 | Yanlış ret |
| --- | --- | ---: | --- | ---: | ---: |
| RF 13 gün, özgün | %88,75 / %77,66 | 12 | 17.398 / 9.058 | %94,63 | %1,43 |
| RF 13 gün, yeni kalibrasyon | %88,75 / %77,66 | 30 | 17.510 / 9.318 | %68,04 | %0,32 |
| RF 43 gün | %90,23 / %78,95 | 34 | 14.649 / 4.143 | %71,85 | %0,69 |
| XGBoost 13 gün, özgün | %88,64 / %77,56 | 23 | 17.598 / 9.218 | %28,24 | %0,10 |
| XGBoost 13 gün, yeni kalibrasyon | %88,64 / %77,56 | 23 | 17.602 / 9.223 | %27,75 | %0,10 |
| XGBoost 43 gün | %91,81 / %80,33 | 44 | 11.071 / 1.651 | %16,68 | %0,12 |

[Raporda](../reports/extended-development-v1.json) eşik 0,50 ve v5 aynı.
RF'nin bilinmeyen recall'ı özgün %97,74'ten %58,45'e indi. Yalnız
kalibrasyon değişince de %52,58'e iniyor. Gerilemenin tamamı ek eğitime
bağlanamaz. Panel için yeni aday seçilmedi. 12 Ekim 2016 ile Mart ve
Nisan 2017 kapalı. Ocak ve Şubat sonuçları ayar seçimine girmedi.

Temiz Git kopyasında PostgreSQL dahil 90 Python, 2 JavaScript testi ve
panel derlemesi geçti. `pip check` ve `actionlint` başarılı. [Compose
provasında](demo.md) altı pencerenin ikisi puanlandı ve iki konteyner
yeniden oluşturulunca aynı sonuç okundu. Geçici WSL servisleri kapatıldı.
[GitHub Actions çalışması](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50107852495)
`64f3152` için başarılı oldu.

### 20 Aralık 2026 — Kalibrasyon ve eşik kontrolü

[Plan](../configs/rejection-transfer-v1.json) `9bdff85` sürümünde
kaydedildi. Önceki 222.619 doğrulama penceresi zaman sırasıyla
yeniden bölündü. 18–22 Kasım 2016 tarihli 57.033 pencerede iki ailede
14 kural karşılaştırıldı. [Seçim](../reports/rejection-transfer-v1-selection.json)
`b255851` sürümünde sabitlendi. 23 Kasım–31 Aralık tarihli 165.586
pencerelik [sonraki kontrol](../reports/rejection-transfer-v1-audit.json)
bağımsız test sayılmaz.

- Özgün 13 günlük RF, eşik 0,50 ile seçimde en yüksek bilinmeyen
  macro recall değerini aldı. Sonraki kontrolde bilinmeyen F1 %94,19,
  genel yanlış ret %1,66 ve Dropcam yanlış ret %6,39 oldu. Sınıf
  başına %5 sınırı aşılınca panel için yeni aday önerilmedi.
- 43 günlük RF'nin Belkin tahminlerinde özgün 13 günlük RF'nin en
  yüksek skorunu ret için kullanan karşılaştırmada bilinmeyen F1 %95,88,
  genel yanlış ret %1,01, en yüksek sınıf yanlış reddi %3,33 oldu.
  Kısa geçmişle Belkin karışmaları 10.751'den 4.044'e indi. 140 yoğun Echo
  penceresinde doğru kabul 26'dan 91'e çıktı, 49 ret değişmedi.
  [Ayrıntılı inceleme](rejection-transfer.md) kalibrasyon, maliyet ve
  kapsama sınırlarını içeriyor.

97 Python ve 2 JavaScript testi geçti. Test veritabanı tanımlı olmadığı
için PostgreSQL'e özgü iki test atlandı. `pip check` sorun bildirmedi.
Kullanıcı onayıyla yedi yerel commit, GitHub `main` üzerinde plan
(`9bdff85`), uygulama ve testler (`74213f2`), seçim (`470a673`), sonuç
ve belgeler (`1cebddf`) olarak dört grupta yayımlandı. Dosya ağacı
`9d2d88c` ile aynı. Özgün `b255851` ve onun öncesindeki deney kodu
`rejection-transfer-v1-selection` etiketinde korundu. Temiz yerel klonda
seçim okundu. [GitHub Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50622998986)
`1cebddf` için başarılı oldu.

### 20 Aralık 2026 — İki RF için ayrı doğrulama hazırlığı

[Plan](paired-rf-validation.md) `351de10` ile kaydedildi. 43 günlük RF
etiketi belirler. Yalnızca Belkin tahminlerinde 13 günlük RF kabulü
belirler. Her iki eşik 0,50. Sınıf başına ve genel yanlış ret bütçesi
%5. Aynı pencerelerde 43 günlük kontrolle karşılaştırma yapılacak.
Geçmiş etkisi ayrı incelenecek. Panel veya önceki seçim değişmedi.

- `6e02afb` ile PCAP tarih, özet, etiket ve pencere yeterliliği denetimi
  eklendi. Kapsam kontrolü model yüklemiyor.
- `4036fff` ile iki eski geliştirme bölümünde sınıf sayımları ve geçmiş
  ölçütleri doğrulandı. 13 günlük RF yalnızca 79.154 pencerede çağrıldı.
  Ayrıca sentetik bir PCAP'tan elde edilen tek v5 pencere iki gerçek
  modelden geçirildi. Yeni bir başarı ölçümü yapılmadı.
- Yerelde 107 Python ve 2 JavaScript testi geçti. Ayrı PostgreSQL test
  bağlantısı olmadığı için iki test atlandı. `pip check` temiz.
  Dört hazırlık commit'i onayla gönderildi. [GitHub Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50624677927)
  `37b9fac` sürümünde PostgreSQL dahil başarılı oldu.

### 20 Aralık 2026 — YourThings kapsamı ve yerel depolama

[YourThings](https://yourthings.info/data/) 10 Nisan 2018 arşivi açıldı.
13.372.817.312 baytlık TGZ'nin yerel SHA-256 özeti
`ba0264d20da7f1802d095cc6eb1dfa2be14f21992dafd7c5285df2739d9d8a07`.
288 Ethernet dosyası (28.729.761.573 bayt) doğrulandıktan sonra TGZ silindi.
`data/raw/yourthings-2018-04-10/` altında `10/`, yerel manifest ve
[cihaz eşlemesi](https://yourthings.info/assets/device_mapping.csv) bulunuyor.

`scripts/yourthings_coverage.py` yalnızca kapsamı sayar. IP eşlemesinden
tekil MAC adayları bulunur. Dakikalar paket zamanına göre gruplanır.
Günün ilk ve son aktif dakikası ile beş paketten kısa pencereler dışlanır.
VLAN etiketli ve etiketsiz görünümler aynı trafiği içerebildiği için
toplanmaz. Etiketsiz / etiketli olarak hareket sensörü 600 / 599,
anahtar 545 / 543 ve yoğun Echo 8 / 6 pencere verdi. 20 yoğun pencere
ve tüm sınıflar sağlanmadı. Cihaz modeli eşdeğerliği kanıtlanmadı.
Bu envanter aşamasında başarı ölçülmedi. Aşağıdaki sınırlı deney ayrıdır.

Eski kopyalar temizlenerek 8.874.440.132 bayt boşaltıldı. 23–25 Eylül
PCAP'ları korundu. 28 Eylül–11 Ekim için ham PCAP gerekirse yereldeki
günlük arşivlerden `prepare_temporal.verify_archive` ile geri açılabilir.
26–27 Eylül ve kapalı dönemleri de içeren IoTraffic ham kayıtları duruyor.
451 geliştirme tablosu ile Ocak ve Şubat'a ait 26 tablonun özeti doğrulandı.
111 Python ve 2 JavaScript testi geçti. İki PostgreSQL testi yerelde atlandı.
Envanter GitHub'da `cd00858` ile yayımlandı. [Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50627459954) geçti.

### 20 Aralık 2026 — YourThings'te sınırlı cihaz karşılaştırması

[Plan](../configs/yourthings-transfer-v1.json) `7cf08ff` ile ölçümden önce
sabitlendi. `5b87b1c` ile 288 parçanın özeti ve beş cihazın dakika
sayımları doğrulandı. `9107a9c` ile VLAN etiketi taşımayan çerçevelerden
üretilen 4.468 pencerede panel referansı, 13 günlük RF, 43 günlük RF ve iki RF'li
kural karşılaştırıldı. Donanım eşdeğerliği kanıtlanmadı. Dört bilinen
tür ve tek TP-Link prizi üzerinden elde edilen [sonuçlar](../reports/yourthings-transfer-v1.json)
tam doğrulama veya nihai test olarak kullanılamaz.

- İki RF, 43 günlük modele kıyasla 2 ek doğru TP-Link reddi karşılığında
  193 ek yanlış ret üretti. Geçmiş dört yanlış kabulü düzeltti. Retler
  değişmedi. Hiçbir yöntem %5 ret sınırını sağlayamadı.
- SmartThings'te dakikada en az 1.631 paket gözlendi. 43 günlük eğitim
  maksimumu 495'ti. İki RF tüm 1.438 hub dakikasını reddetti.
  [Karar ve ölçümler](yourthings-transfer.md) kaydedildi. Panel ve
  model ayarları değişmedi. 10 Nisan'ı yeniden seçimde veya bağımsız
  testte kullanma.
- 118 Python ve 2 JavaScript testi geçti. `pip check` temiz. Ayrı
  bağlantı tanımlı olmadığından 2 PostgreSQL testi atlandı.

### 20 Aralık 2026 — Son geliştirme turu, göreli zamanlama

**Karar** — [Önceden kaydedilen koşullardan](../configs/relative-timing-v1.json)
altısının ikisi sağlandı. Yeni RF panele alınmadı. [Rapor](../reports/relative-timing-v1.json)
aynı geliştirme pencerelerinde iki tekil RF'yi karşılaştırıyor.
İki RF'li kural, panel ve YourThings bu deneye girmedi.

`dcfb139` sürümündeki `scripts/relative_timing.py` bir kez eğitim yaptı.
43 günlük referansla eğitim (426.543), bilinen kalibrasyonu (26.202)
ve doğrulama (222.619) satırları ortak. V9 şeması paket boyutu
istatistiklerini, yön paylarını, yön başına ortalama boyutu, protokol
oranlarını ve paket aralığının minimum, maksimum ve standart sapmasının
ortalama aralığa oranlarını kullanır. Payda sıfırsa sonuç sıfırdır.
Mutlak süre ve toplam hacim çıkarıldı. Bu değişikliklerin etkileri
tek tek ayrıştırılamaz. Sıcaklık yeniden öğrenildi (1,11875).
Eşik 0,50 kaldı. Geçmiş kuralı kullanılmadı.

| 18 Kasım–31 Aralık 2016 geliştirme kontrolü | RF 43 gün v5 | RF 43 gün v9 |
| --- | ---: | ---: |
| Gözlenen 7 bilinen sınıfta Macro-F1, ret öncesi / sonrası | %90,23 / %90,03 | %90,15 / %90,14 |
| Bilinmeyen precision / recall / F1 | %93,23 / %58,45 / %71,85 | %97,69 / %93,09 / %95,34 |
| Bilinen yanlış ret, genel / en yüksek sınıf | %0,69 / %2,64 | %0,36 / %1,15 |
| Belkin doğru kabul / karşılıklı karışma | 33.301 / 14.649 | 33.105 / 14.800 |
| Yoğun Echo doğru / yanlış kabul / ret (202 dakika) | 34 / 115 / 53 | 21 / 12 / 169 |
| Smart Things, 28 paketi aşan 1.728 dakikada doğru kabul | 1.722 | 1.712 |
| Tek pencere model medyan / p95 | 16,22 / 19,13 ms | 15,76 / 18,84 ms |

Yoğun Echo'da yanlış kabuller azalırken reddedilen dakikalar arttı.
Smart Things sınırı eğitimin 95. yüzdeliğidir. Dakikada en fazla 495 paket
eğitimde ve 254 paket doğrulamada görüldü. YourThings'teki yüksek trafik
koşulu burada sınanamadı. Withings doğrulamada yoktu. Gecikme yalnızca
200 tek satırlık `predict_proba` çağrısını kapsar.

Kayıtlı v5 sayımları birebir üretildi. V9 dosya özeti ve olasılık sütun
sırası doğrulandı. 28.930 doğru ret, 684 yanlış ret ve 2.147 yanlış
kabulden bilinmeyen F1 yeniden hesaplandı. 121 Python ve 2 JavaScript
testi geçti. İki PostgreSQL testi bağlantı olmadığı için atlandı.
`pip check` geçti.

### 20 Aralık 2026 — GitHub ve demo kontrolü

Onaylanan altı commit (`7cf08ff`, `5b87b1c`, `9107a9c`, `d7046a6`,
`dcfb139`, `049e585`) GitHub'a gönderildi. Uzak `main` üzerinde `049e585`
doğrulandı. [PostgreSQL dahil Actions](https://github.com/emincancebeci/iot-device-fingerprinting/actions/runs/50656321709)
geçti. Yerelde 123 Python testinin 121'i geçti, iki PostgreSQL testi atlandı.
İki JavaScript testi, Vite derlemesi ve `pip check` geçti. `verify_demo`
iki sentetik cihaz, altı pencere, iki puanlama ve SQLite'tan aynı sonucu
yeniden okumayı doğruladı. Gerçek test kayıtları tekrar puanlanmadı.

### 20 Aralık 2026 — İlk gereksinimlerle karşılaştırma

[İnceleme](project-review.md) `049e585` uygulamasını esas alır. Altı işlevsel
maddenin ikisi karşılanıyor, üçü kısmen karşılanıyor ve iki grafiği kapsayan
madde eksik. Kalite hedeflerinde ilk deneyin F1, zaman ayrımı ve model
gecikmesi kanıtları var. Compose için yerel model ve ortam ayarı gerekiyor.
Token korumasının kapsamı ve kaynaklara göre paylaşım koşulları belgede
ayrıldı. Kaynak formun kişisel alanları depoya eklenmedi.

Beş paketli sentetik örneğin 22 değeri okuyucuyla doğrulandı. Yerel model
özeti ve panel ayarları dondurulmuş kararla eşleşti. Panel, deney kararları,
eski çıktılar ve kapalı kayıtlar korundu.

**Önerilen devam** — Önce puanlanabilir pencere ve uyarı tanımını netleştir.
Sonra cihaz özeti, sorgulanabilir uyarı, tarih ve güven aralığı filtreleri
ile iki grafiği ele al. Bunlar henüz uygulanmadı. Yeni gönderim ayrı onay ister.

Tam doğrulama için başka bir ortamdan model eşleşmeleri ve kullanım
koşulları belgeli, görülmemiş kayıt gerekiyor. Özellikle Withings, yoğun Echo,
Dropcam ve iki Belkin eksik kalmamalı. Kapsamı `scripts/paired_capture.py`
ile kontrol et. Veri uygunsa manifest özetini ölçüm öncesinde sabitle ve
ayrı veri raporlamasını tamamla. `scripts/verify_paired_rf.py` sadece
geliştirme provası içindir. Sonraki kontrolden yeniden seçim yapma.
Ocak–Şubat 2017'yi ayar seçimine katma. 12 Ekim 2016 ile Mart–Nisan
2017 kapalı.

### 14 Aralık akşamı devir kaydı

GitHub `main` üzerinde önce `772f6ec`, `c1dc6e9` ve `e0f23cd` doğrulandı.
Aşağıdaki üç commit ve `2ac6ec2` devir notu da daha sonra ayrı onayla gönderildi.

| Commit | Yapılan iş | Kontrol |
| --- | --- | --- |
| `b481aa7` | Nihai RF kararının ve ölçüm yönteminin kaydı | Model özeti, sınıf sırası ve eski karar eşleşti |
| `9fe8879` | Ayrı v5 tablo üretimi ve bağımsız doğrulama kodu | Sentetik PCAP, değişen karar ve eski tabloyla uyuşmazlık sınandı |
| `919dd6f` | Tek seferlik raporlama, sınıf ayrımı ve model gecikmesi | Sentetik raporda 21 doğru ret, 21 yanlış ret ve 21 yanlış kabul ile F1 0,50 çıktı. İkinci yazma reddedildi |

Ölçüm işlevi 24 Eylül sonraki yarının kayıtlı metriklerini birebir üretti.
14 Aralık'ta kontrol için 25 Eylül kaydı açılmadı.

## 14. Kullanıcının çalışma tercihleri

- Her anlamlı adımı ayrı commit olarak kaydet. GitHub'a göndermeden önce değişiklikleri anlatıp ilgili commit'ler için açık onay al. Tamamlanan aşamaları sohbetten bildir.
- Küçük ve incelenebilir değişiklikler; bir kerede çok büyük kod yığını yazılmamalı.
- Yorumlar az ve öz olmalı; yalnızca koddan anlaşılmayan kararları açıklamalı.
- Her anlamlı değişiklik gerçek veri veya uygun küçük örneklerle doğrulanmalı; başarısız sonuç gizlenmemeli.
- Bitirme projesinin bilimsel geçerliliği ve teslim edilebilirliği önemsenmeli; ölçülmeyen başarı iddia edilmemeli.
- Kullanıcı kaldırdığı için 25 günlük plan belgesi/bağlantısı ve depo açıklamasındaki “graduation project” ifadesi geri eklenmemeli.
- Kişisel iletişim bilgileri içeren kaynak proje formu GitHub'a eklenmemeli. Mevcut depo açıklaması genel teknik açıklamadır.

Yeni agent yalnızca sohbetten hatırlamaya güvenmemeli: [AGENTS.md](../AGENTS.md), bu belge, sabit yapılandırmalar ve güncel ölçüm raporları birlikte okunmalıdır.
