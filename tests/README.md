# Doğrulama planı

Kod geliştikçe aşağıdaki anlamlı davranışlar sınanacak:

- Sınır zamanındaki paket doğru pencereye yerleşir.
- Cihaz yönü doğru belirlenir; hedef cihaz kimlikleri özelliklere sızmaz.
- Küçük, elle hesaplanmış paket örneğinin özellikleri beklenen değerlerle eşleşir.
- Eğitim ve test gün/pencere kimlikleri kesişmez.
- Eğitim ve servis aynı özellik şemasını üretir.
- Yetersiz veri, bilinmeyen cihaz ve başarısız analiz ayrı durumlardır.
- Yetkisiz API isteği reddedilir; geçersiz dosya analizi kontrollü başarısız olur.

[test_inspect_pcap.py](test_inspect_pcap.py), 60 saniyelik pencere sınırını, IEEE 802.3 paketlerini ve kaynak/hedefi aynı olan paketin tek sayılmasını küçük bir PCAP ile kontrol eder.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
