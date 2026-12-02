# Ortak trafik ve model paketi

Gelecekteki paket kökü: [src/iot_fingerprint/](src/iot_fingerprint/).

| Alt modül | Sorumluluk |
| --- | --- |
| ingestion | PCAP okuma, cihaz eşleme, yön ve zaman penceresi oluşturma |
| features | Eğitim ve API'nin ortak kullandığı özellik çıkarma |
| training | Random Forest, XGBoost ve model kaydetme |
| evaluation | Zamansal ayrım, bilinen/bilinmeyen metrikleri, süre ölçümü |
| inference | Model yükleme, şema doğrulama, güven eşiği |

Paketleme, bağımlılıklar ve Python ortamı sonraki uygulama adımında hazırlanacak. Şu anda çalışan eğitim/çıkarım kodu yoktur.
