# Ortak trafik ve model paketi

Gelecekteki paket kökü: [src/iot_fingerprint/](src/iot_fingerprint/).

| Alt modül | Sorumluluk |
| --- | --- |
| ingestion | PCAP okuma, cihaz eşleme, yön ve zaman penceresi oluşturma |
| features | Eğitim ve API'nin ortak kullandığı özellik çıkarma |
| training | Random Forest, XGBoost ve model kaydetme |
| evaluation | Zamansal ayrım, bilinen/bilinmeyen metrikleri, süre ölçümü |
| inference | Model yükleme, şema doğrulama, güven eşiği |

İlk özellik çıkarma ve eğitim CLI'ları [scripts/](../scripts/) altında çalışıyor; Python ortamı ve sabit bağımlılıklar hazır. [Eğitim komutu](../scripts/train-baseline.py) ilk Random Forest modelini kaydeder. Ortak pakete taşıma ve API entegrasyonu sonraki aşamadır.
