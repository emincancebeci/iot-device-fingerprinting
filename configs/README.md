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
