# Yapılandırmalar

İlk deneyin pencere süresi, minimum paket sayısı, gün/sınıf ayrımları, rastgelelik tohumu ve model parametreleri [baseline.json](baseline.json) içinde sabitlendi.

60 saniyelik çakışmayan pencereler, minimum 5 paket ve dosya sınırındaki iki pencerenin çıkarılması kullanılır. 23 Eylül eğitim, 24 Eylül doğrulama, 25 Eylül testtir. Test sonuçlarına bakarak yapılandırma değiştirilmeyecek. Yeni deneyler ayrı yapılandırma sürümüyle kaydedilecek.

[xgboost-baseline.json](xgboost-baseline.json), aynı veri/özellik kurallarıyla ilk XGBoost ayarlarını sabitler. RF yapılandırması değiştirilmedi.
