# Gün 1: depo ve veriye başlangıç

## Tamamlanan hazırlık

- [x] Proje klasörünü incele ve Git kurulumunu kontrol et.
- [x] Backend, frontend, ortak ML, veri, model, test ve belge dizinlerini oluştur.
- [x] Büyük veri ve gizli bilgileri Git dışında tut.
- [x] Veri kaynağını, ilk üç arşivin erişimini ve boyutlarını doğrula.
- [x] İlk veri indirme yardımcısını hazırla.
- [x] Günlük planı, mimariyi ve deney kurallarını kaydet.

## Birlikte tamamlanacaklar

- [x] GitHub'da oturum aç; depo adı ve görünürlüğünü belirle.
- [x] Yerel depoyu uzak depoya bağla ve ilk dosyaları gönder: [GitHub deposu](https://github.com/emincancebeci/iot-device-fingerprinting).
- [x] Ana günlük arşivi ve resmî cihaz listesini indir.
- [x] Arşiv yollarını kontrol et, ayrı bir alt klasöre aç ve dosya bloklarının okunabildiğini programatik olarak doğrula.
- [x] İlk biçim/paket sayısı/zaman incelemesini kaydet: [inceleme özeti](../data/metadata/initial-pcap-inspection.json).
- [x] Node.js, Docker, Wireshark ve Python başlatıcısı için ilk kullanılabilirlik kontrolünü yap.
- [x] Python 3.14.2 ile proje sanal ortamını yapılandır; Scapy 2.8.0 kur.
- [x] İlk 1.000 paketi okuyan küçük CLI'ı çalıştır: 36 farklı MAC, Ethernet başlığı olmayan paket yok. MAC sayısı fiziksel cihaz sayısı değildir. Küçük PCAP ile yön sayımları, limit, kısa dosya ve geçersiz girdiler de kontrol edildi.
- [x] Resmî listedeki 31 MAC etiketini oku; ilk 1.000 pakette 14 MAC eşleştir. Broadcast/multicast/listede olmayan adresleri ayır; çoklu MAC devam satırı, büyük harf, BOM ve hatalı liste kontrollerini yap.
- [x] Tam dosyayı tara: 947.072 paket, 61 MAC ve 22 etiket eşleşmesi. IEEE 802.3 desteğini ekle; yön toplamlarını ham kayıt sayısıyla doğrula. UTC ilk/son görülme zamanlarını [CSV'ye](../reports/16-09-23-devices.csv) kaydet; sırasız zaman damgalarını küçük örnekle kontrol et.
- [x] 60 saniyelik aktif pencereleri ve 5/10/20 paket eşiklerine göre yoğunluğu ölç; [veri yeterliliği notlarını](../reports/README.md) kaydet. Pencere sınırı ve aynı MAC için çift sayımı önleyen regresyon testi geçti.
- [ ] İsteğe bağlı görsel inceleme için Wireshark'ı kur veya mevcut kurulum konumunu belirle.

İlk ortam kontrolü: Node.js `v26.13.1`, npm `11.20.0`; `py` başlatıcısı mevcut. Docker PATH'te, Wireshark/tshark ise PATH ve standart `C:/Program Files/Wireshark` konumunda bulunamadı. Bu sonuç diğer kurulum konumlarında bulunmadıklarını kanıtlamaz. Proje yorumlayıcısı `.venv/Scripts/python.exe`; Python 3.14.2 ve Scapy 2.8.0 ile ilk dosya okuması doğrulandı.

## Bugünün bitiş ölçütü

GitHub bağlantısı, düzenli dosya yapısı ve yerelde okunabilir ilk PCAP hazır olmalı. Bugün model eğitimi veya panel geliştirmeye geçilmesi gerekmiyor.

## Yarın

Daha geniş veride paket sayısı, zaman aralığı ve etiket kapsamasını çıkar. Az trafikli cihazları ve altyapı cihazlarını belirle. Etiket ve gün yeterliliği doğrulanmadan sınıf listesini sabitleme.
