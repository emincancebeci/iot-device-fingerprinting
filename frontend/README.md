# Yerel React/Vite paneli

1. [Yerel API'yi](../backend/README.md) kendi tokenınla aç (`127.0.0.1:8000`).
2. Depo kökünden paneli başlat:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Vite'ın yazdığı yerel adresi aç (varsayılan `http://127.0.0.1:5173`).
Aynı API tokenı ile PCAP/PCAPNG yükle veya kayıtlı bir analiz kimliğini sorgula.
İstemci analiz durumunu otomatik izler. Özet benzersiz MAC sayısını ve pencere
kararlarını gösterir. Tablo karar, MAC veya sınıfa göre filtrelenir; zaman
sütunu UTC'dir. Token yalnız sayfa belleğinde kalır.

Paketlemek için `npm.cmd --prefix frontend run build`, yerelde paketi önizlemek
için `npm.cmd --prefix frontend run preview`. Her iki Vite çalıştırma biçimi de
`/api` isteklerini yerel API'ye iletir. Bulut dağıtımı yapılmamıştır.

Bilinmeyen, pencere düzeyinde geçici bir **aday kararıdır**, saldırı tespiti değildir.
