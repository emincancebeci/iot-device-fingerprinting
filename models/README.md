# Model çıktıları

İlk model: `rf-baseline-v1.joblib`. Model, sayısal özellik sırası, deney yapılandırması ve çekirdek paket sürümleri aynı paket içinde kaydedildi. Sınıflar modelde ve yapılandırmada bulunur. Güven eşiği henüz seçilmedi.

Model dosyaları Git dışında tutulur. İlk model kaydedildikten sonra yeniden yüklendi ve bütün doğrulama tahminlerinin aynı olduğu kontrol edildi. [Rapor](../reports/rf-baseline-v1.json) SHA256 özetini içerir; [eğitim komutuyla](../scripts/train-baseline.py) yeniden üretilebilir. Modeli üretildiği paket sürümleriyle yüklemek gerekir: [scikit-learn model kaydetme belgesi](https://scikit-learn.org/stable/model_persistence.html).

İkinci model `xgb-baseline-v1.joblib`; ayrıca native `xgb-baseline-v1.ubj` üretildi. Joblib paketi sayısal sınıf kodlarını cihaz adlarına döndüren `label_encoder` içerir. Native dosyayı kullanırken de bu kod eşlemesi gerekir; [XGBoost raporunda](../reports/xgb-baseline-v1.json) `label_encoding` olarak kayıtlıdır. Her iki biçimin yeniden yükleme kontrolü geçti. Native dosya [XGBoost model IO](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html) önerisine göre saklanır.
