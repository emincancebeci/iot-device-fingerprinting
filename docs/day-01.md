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
- [ ] Python yorumlayıcısını seçip proje sanal ortamını yapılandır.
- [ ] İsteğe bağlı görsel inceleme için Wireshark'ı kur veya mevcut kurulum konumunu belirle.

İlk ortam kontrolü: Node.js `v26.13.1`, npm `11.20.0`; `py` başlatıcısı mevcut. Docker PATH'te, Wireshark/tshark ise PATH ve standart `C:/Program Files/Wireshark` konumunda bulunamadı. Bu sonuç diğer kurulum konumlarında bulunmadıklarını kanıtlamaz. Python sürümü ve proje yorumlayıcısı henüz seçilmedi.

## Bugünün bitiş ölçütü

GitHub bağlantısı, düzenli dosya yapısı ve yerelde okunabilir ilk PCAP hazır olmalı. Bugün model eğitimi veya panel geliştirmeye geçilmesi gerekmiyor.

## Yarın

Seçili Python ortamını yapılandır; paket sayısı, zaman aralığı, görülen MAC adresleri ve etiket kapsamasını çıkar. Az trafikli cihazları ve altyapı cihazlarını belirle. Etiket ve gün yeterliliği doğrulanmadan sınıf listesini sabitleme.
