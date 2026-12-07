# Yapılandırmalar

İlk deneyin pencere süresi, minimum paket sayısı, gün/sınıf ayrımları, rastgelelik tohumu ve model parametreleri [baseline.json](baseline.json) içinde sabitlendi.

60 saniyelik çakışmayan pencereler, minimum 5 paket ve dosya sınırındaki iki pencerenin çıkarılması kullanılır. 23 Eylül eğitim, 24 Eylül doğrulama, 25 Eylül testtir. Test sonuçlarına bakarak yapılandırma değiştirilmeyecek. Yeni deneyler ayrı yapılandırma sürümüyle kaydedilecek.

[xgboost-baseline.json](xgboost-baseline.json), aynı veri/özellik kurallarıyla ilk XGBoost ayarlarını sabitler. RF yapılandırması değiştirilmedi.

[rf-timing-v1.json](rf-timing-v1.json) ve [xgb-timing-v1.json](xgb-timing-v1.json),
15 özellikli zamanlama deneyidir. [rf-protocol-v1.json](rf-protocol-v1.json) ve
[xgb-protocol-v1.json](xgb-protocol-v1.json), bu özelliklere yedi protokol oranı
ekleyen 22 özellikli ayrı deneydir. Günler, sınıflar, filtreler ve model
hiperparametreleri korunur. DNS/hedef çeşitliliği bu sürüme dahil değildir.
Özelliklerin kapsamı ve sınırlılıkları [deney protokolünde](../docs/experiment-protocol.md).

[rf-dns-target-v1.json](rf-dns-target-v1.json) ve
[xgb-dns-target-v1.json](xgb-dns-target-v1.json), önceki 22 özelliğe dört
giden IPv4/DNS çeşitlilik sayısı ekleyen 26 özellikli v6 deneyidir. Sınıf/gün,
filtre ve model ayarları korunur; IP/port/alan adı kimlikleri modele verilmez.
IPv6 hedefleri, TCP DNS, mDNS, sıkıştırılmış sorular ve şifreli DNS bu ilk
kapsamın dışındadır. Tam tanım deney protokolünde kayıtlıdır.

[open-set-v1.json](open-set-v1.json), ortak 22 özellikli iki modeli ilk
maksimum-skor açık-küme deneyinde karşılaştırır. Eşik/model seçimi 24 Eylül
kaydının ilk yarısındadır; kesim, %5 bilinen yanlış ret bütçesi, 0,01 eşik adımı
ve eşitlik kuralları önceden sabittir. Sonraki yarıda tekrar seçim yapılmaz.
HP Printer / TP-Link Smart plug dışındaki bilinmeyenler kullanılmaz. Bu ayrı
deney mevcut model ağırlıklarını değiştirmez; ilk geçici karar nihai test için
dondurulmuş paket değildir. Kalibrasyon yoktur; skor doğruluk olasılığı sayılmaz.

[calibration-v1.json](calibration-v1.json), 23 Eylül içinde ilk 18 saat fit / son
6 saat bilinen temperature kalibrasyonunu tanımlar. İki modelde ham ve kalibre
kontroller aynı yeni ağırlıkları kullanır; eski tam-gün modelleri değişmez.
22 özellik, sınıflar ve ana hiperparametreler korunur. Seçim bölümünde global ve
her gerçek bilinen sınıfın yanlış ret bütçesi %5'tir. 24 Eylül sonraki-yarı
sonuçlarıyla seçim/eşik değiştirilmez; bu bölüm bağımsız test değildir.
Native UBJ yalnız temel modeli içerir; temperature ve cihaz adları için ayrıca
Joblib/karar JSON'u gerekir. Yeni karar da geçicidir; nihai test kapalı kalır.
