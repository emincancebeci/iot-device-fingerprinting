# Veri seti ve ilk PCAP

## Seçim

Başlangıç veri seti: **UNSW IoT Traffic Traces — IEEE TMC 2018 çalışmasının günlük kayıtları**.

Resmî sayfa: https://iotanalytics.unsw.edu.au/iottraces.html

Bu sürüm 20 günlük karma cihaz trafiğini PCAP ve CSV olarak sunar. Günlük dosyalar geliştirmeyi ve zamana göre deney ayrımını kolaylaştırır. Yeni UNSW-IoTraffic 2025 sürümüyle karıştırılmamalı; farklı sürümlerin dosyaları ve etiketleri birleştirilmeyecek.

## Başlangıç dosyaları

1. [23 Eylül 2016 PCAP arşivi](https://iotanalytics.unsw.edu.au/iottestbed/pcap/16-09-23.tar.gz): 263.370.328 bayt, yaklaşık 263 MB / 251 MiB sıkıştırılmış.
2. [Resmî cihaz ve MAC listesi](https://iotanalytics.unsw.edu.au/resources/List_Of_Devices.txt): gerçek etiket eşlemesi için.

Arşiv için hedef: [data/raw/](../data/raw/).

Cihaz listesi için hedef: [data/metadata/](../data/metadata/).

Başlık yanıtları 2 Aralık 2026 tarihinde HTTP 200 olarak doğrulandı. Aynı gün arşiv indirildi, beklenen bayt sayısı denetlendi ve arşiv yolları kontrol edilerek açıldı. Resmî cihaz listesi de indirildi.

## İlk dosya incelemesi

Ham kayıt Git dışında, yerelde `data/raw/16-09-23/16-09-23.pcap` yolunda tutulur.

- Açılmış dosya boyutu: **369.972.064 bayt**.
- Gerçek dosya biçimi: **PCAPNG**; `.pcap` uzantısı biçimi belirlemek için yeterli değil.
- Paket sayısı: **947.072** Enhanced Packet Block.
- Bir section, bir Ethernet arayüzü; zaman çözünürlüğü bir mikrosaniye.
- En erken Unix zaman damgasının UTC karşılığı: **2016-09-22 14:00:02**.
- En geç Unix zaman damgasının UTC karşılığı: **2016-09-23 13:59:59**.

Dosya adındaki gün UTC takvim günüyle aynı değil. Deney ayrımı dosya/oturum grupları ve doğrulanmış zamanlar üzerinden tasarlanacak; adın doğrudan UTC günü olduğu varsayılmayacak.

Geçici .NET tabanlı blok taramasında bütün blok uzunlukları, bitiş uzunlukları, paket uzunlukları ve zaman çözünürlüğü kontrol edildi. Bu, uygulamanın paket/özellik çıkarıcısı değildir; paket içerikleri ve cihaz etiketleri henüz yorumlanmadı. İlk inceleme özeti: [initial-pcap-inspection.json](../data/metadata/initial-pcap-inspection.json). Biçim alanları için [IETF PCAPNG taslağı](https://www.ietf.org/archive/id/draft-ietf-opsawg-pcapng-06.html) esas alındı.

## Yardımcı komut

Proje kökünde PowerShell:

```powershell
.\scripts\download-unsw.ps1 -ListOnly
.\scripts\download-unsw.ps1 -IncludeDeviceList
```

Betik arşiv boyutunu denetler ve yerel SHA256 hesaplar. Sağlayıcının güvenilir SHA256 değeri elimizde olmadığı için bu özet kaynak doğrulaması değil, sonradan dosya değişimini izleme kaydıdır. İndirme başarısız olursa hata verir; mevcut tamamlanmış arşivi değiştirmez.

PowerShell yerel betikleri politika nedeniyle engellerse, aynı bağlantıları tarayıcıdan indirip yukarıdaki klasörlere koyabilirsin.

## Arşivi açma

Windows'ta `tar` mevcutsa proje kökünde:

```powershell
tar -tzf .\data\raw\16-09-23.tar.gz
New-Item -ItemType Directory -Force .\data\raw\16-09-23
tar -xzf .\data\raw\16-09-23.tar.gz -C .\data\raw\16-09-23
```

Önce listedeki dosya yollarını kontrol et; beklenmeyen mutlak veya üst klasöre çıkan yollar varsa açmayı durdur. Alternatif olarak 7-Zip kullanılabilir. Sıkıştırılmış boyut kadar boş alan yeterli olmayabilir; açılmış veri için ayrıca yer bırak.

## Sonraki dosyalar

5 Aralık 2026: Aşağıdaki iki arşiv de indirildi, beklenen boyutları kontrol edilerek açıldı ve tamamen analiz edildi. [Üç günlük karşılaştırma](../reports/README.md) sonuçları depoda bulunur. Ham PCAP'ler yerelde kalır.

| Gün | Doğrudan bağlantı | Sıkıştırılmış boyut |
| --- | --- | --- |
| 24 Eylül 2016 | [16-09-24.tar.gz](https://iotanalytics.unsw.edu.au/iottestbed/pcap/16-09-24.tar.gz) | 248.511.798 bayt, yaklaşık 249 MB |
| 25 Eylül 2016 | [16-09-25.tar.gz](https://iotanalytics.unsw.edu.au/iottestbed/pcap/16-09-25.tar.gz) | 28.960.990 bayt, yaklaşık 29 MB |

İlk deneyde 23 Eylül eğitim, 24 Eylül doğrulama, 25 Eylül ise
[tek seferlik nihai ölçüm](final-evaluation.md) için kullanıldı. Okuyucu
geliştirmek için 23 Eylül kaydını veya sentetik örnekleri kullanın.
25–27 Eylül sonuçlarına göre özellik, model veya eşik seçmeyin.

Ek günleri indirme:

```powershell
.\scripts\download-unsw.ps1 -Dates '16-09-24','16-09-25'
```

## Cihaz başına kayıtlarla 2017 değerlendirmesi

[UNSW-IoTraffic arşivi](https://doi.org/10.5061/dryad.w0vt4b94b)
önceki tarihlerle çakışıyor. Eski eğitim tablolarına eklenmedi.
[Ocak ve Şubat değerlendirmesi](iotraffic-2017.md) tarih sınırlarını,
27 kayıt için yapılan kontrolleri, Canary dosyasındaki kesik son bloğu ve
yeniden üretim adımlarını içeriyor.

## Etiketleme

Resmî listede IoT cihazlarının yanında telefon, dizüstü bilgisayar ve gateway de vardır. Listedeki her cihaz otomatik olarak hedef sınıf sayılmaz. İlk hedef cihaz/model adı; işlevsel kategori eşlemesi ayrı bir inceleme gerektirir. Bir cihazın kablolu/kablosuz birden fazla MAC adresi olabilir.

MAC adresi yalnızca gruplama ve gerçek etiketleme içindir; ham kimlik model girdisine eklenmez. Liste dışındaki MAC adresleri doğrudan deneyin bilinmeyen cihaz etiketi sayılmaz; gerçek kimliği doğrulanmamış trafik ayrı tutulur.

## Kaynak gösterme ve koşullar

Veri sayfasındaki lisans metni ve atıf bilgileri kullanım sırasında korunmalı ve raporda kaynak gösterilmelidir. Bu depo veriyi yeniden dağıtmaz. Kaynak çalışma:

Sivanathan ve diğerleri, *Classifying IoT Devices in Smart Environments Using Network Traffic Characteristics*, IEEE Transactions on Mobile Computing, 2018. Bibliyografik alanlar nihai kaynakça hazırlanırken yayının kaydından doğrulanacak.
