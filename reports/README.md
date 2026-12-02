# Deney çıktıları

## İlk tam dosya envanteri

[16-09-23-devices.csv](16-09-23-devices.csv): 947.072 paket üzerinde MAC başına gönderilen/alınan sayılar ve ilk/son UTC zamanları. Ethernet II ve IEEE 802.3 birlikte işlenmiştir; iki yönün toplamı da ayrı ayrı 947.072 olarak doğrulanmıştır.

61 MAC adresinin 22'si resmî listeyle eşleşir; diğerleri 37 multicast, 1 broadcast ve 1 listelenmemiş tekil adrestir. Eşleşen listede gateway ve IoT dışı cihazlar vardır. Bu, etiketli veri envanteridir; model sonucu veya nihai eğitim sınıfı listesi değildir. Bir paketin kaynak ve hedef satırlarında ayrı görünmesi nedeniyle gönderilen ve alınan sütunları birbirine eklenip benzersiz paket sayısı olarak kullanılmaz.

Tekrar üretme komutu [proje README'sinde](../README.md) yer alır. Sınıf uygunluğu yalnızca toplam paket sayısına bakılarak belirlenmez; aktif pencere ve gün kapsaması ayrıca incelenecek.

Nihai değerlendirmede aşağıdakiler tutulacak:

- Model başına Macro-F1, weighted-F1 ve sınıf başına precision/recall/F1.
- Karışıklık matrisi ve sınıf başına pencere sayısı.
- Bilinmeyen cihaz precision/recall/F1 ve bilinenlerde yanlış ret oranı.
- Pencere çıkarım süresi ve PCAP analiz süresi; donanım bilgisi.
- Kullanılan günler, veri/model sürümü, eşik ve deney ayarları.

Henüz deney yürütülmedi; sonuç tablosu yoktur.
