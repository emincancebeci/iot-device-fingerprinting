# Gereksinimler ve doğrulama kanıtları

22 Aralık 2026 · [Uygulama a946ab8](https://github.com/emincancebeci/iot-device-fingerprinting/tree/a946ab8e918150f17dee082950abbddc660c5a9f) · [Mimari](architecture.md) · [Yerel doğrulama](demo.md)

Altı işlev ve beş kalite hedefi kontrol edildi.
F1–F6 ve N1–N5 burada kullanılan madde numaralarıdır. Beş işlev uygulamada
gösterilebiliyor. **F3 için kabul ölçütü, N4 için adres içeren eski
çıktıların paylaşım kapsamı açık.** N5 yerel ağırlıklar ve ayarlar
hazırlandığında doğrulandı. Bu tablo teknik değerlendirmedir.

## İşlevler

| Madde | Güncel karar | Nasıl doğrulanır? |
| --- | --- | --- |
| F1 · PCAP yükleme ve durum | Karşılandı | [Panel](../frontend/src/main.jsx) dosyayı gönderir, iş kimliğini alır ve durumu izler. [API testi](../tests/test_analysis_api.py) bekleme, çalışma, başarı ve hata durumlarını denetler. Tamamlanan işe kimlikle dönülebilir. |
| F2 · Cihaz pencereleri ve özellikler | Karşılandı | [Okuyucu](../scripts/inspect-pcap.py) Ethernet trafiğini adres ve 60 saniyelik UTC aralığına böler. [Panel kararı](../reports/calibration-v1-decision.json) 22 sayısal özellik kullanır. MAC, mutlak zaman, dosya ve cihaz kimliği model girdisinin dışında kalır. |
| F3 · Her pencereye tür ve güven | Kabul ölçütü açık | Gözlenen her cihaz dakikası görünür. Sınır pencerelerinde ve beşten az paket içeren pencerelerde yalnızca gerekçe gösterilir. Güven 0,50'nin altındaysa cihaz türü boş kalır, puan görünür. [Kabul önerisi ve beş satırlık örnek](window-acceptance.md) bu istisnaları açıklar. |
| F4 · Eşik altında işaret ve uyarı | Karşılandı | [Uyarı üretimi](../backend/app/observations.py) her düşük güvenli satır için bir kayıt çıkarır. [Depo](../backend/app/analysis_store.py) analiz, MAC ve UTC dakika anahtarıyla saklar. [Kayıt testleri](../tests/test_analysis_store.py) yeniden açılışta tekilliği denetler. Sınıra eşit puan kabul edilir. |
| F5 · Tür, güven ve tarih filtresi | Karşılandı | [Filtreler](../frontend/src/analysis.js) cihazlar ve uyarılar için birlikte uygulanır. Tür tüm analizdeki son kabul edilen modeldir. UTC ve güven aralığı iki sınırı da içerir. [Testler](../frontend/tests/analysis.test.js) puansız satırları ve hatalı aralıkları kapsar. |
| F6 · İki grafik | Karşılandı | [Cihaz dağılımı](../frontend/src/charts.jsx) filtrelenmiş her MAC için son puanlı kararı bir kez sayar. Hiç puan yoksa ayrı grup kullanır. [Zaman grafiği](../frontend/src/chart-data.js) her düşük güvenli dakikayı sayar. Bir cihaz birden çok uyarı üretebilir. |

## Kalite ve işletim

| Madde | Güncel karar | Kanıt ve sınır |
| --- | --- | --- |
| N1 · Test F1 en az %85 | İlk testte karşılandı | [Önceden belirlenen](../configs/final-test-v1.json) sekiz bilinen sınıfın ret öncesi Macro-F1'i [25 Eylül'de %93,55](final-evaluation.md). Bilinmeyen F1 %95,63 ve yanlış ret %0,74 ayrı ölçütlerdir. [27 Eylül ek kontrolünde](temporal-check.md) bilinen Macro-F1 %71,64'e düştü. |
| N2 · Gün ayrımı ve ortak pencere olmaması | Karşılandı | 23 Eylül eğitim, 24 Eylül seçim ve doğrulama, 25 Eylül tek seferlik test. [Yükleyici](../scripts/training_data.py), [test tablosu doğrulaması](../reports/final-test-v1-features.json) ve [kayıtlı sayım kontrolleri](../tests/test_evaluation_reports.py) ayrımı belgeler. Aynı fiziksel cihaz farklı günlerde görülebilir. |
| N3 · Tek pencere tahmini 1 saniyeden kısa | Ölçülen kapsamda karşılandı | [Hazır tek satırda](final-evaluation.md) 10 ısınma sonrası 200 model çağrısı. Medyan 17,23 ms, p95 19,94 ms, en yüksek 23,07 ms. PCAP okuma ve özellik üretimi ayrıca 112,37 saniye sürdü. Uçtan uca web süresi için bu deneyden bir sınır çıkmaz. |
| N4 · Token, akademik kullanım ve lisanslar | Kısmen karşılandı | [Erişim testi](../tests/test_analysis_api.py) iki yol biçimindeki beş analiz işlemini kapsar. Statik panel ve API belgeleri açıktır. [Veri kaydı](data-sharing.md) üç kaynağın kapsamını ve atıflarını verir. Git'te izlenen dört adresli CSV için paylaşım teyidi açık. |
| N5 · Compose ile tek komut | Ön koşullarla karşılandı | [21 Aralık provasında](demo.md) yerel RF dosyası, iki gizli değer, boş 8000 portu ve Docker Compose hazırken `docker compose up --build --wait` çalıştı. Boş PostgreSQL biriminde başlayan sistem konteynerler yeniden oluşturulunca kayıtları korudu. Model Git'ten gelmez. |

## Doğrulama örnekleri

- **F3 ve F4 için kontrollü hesap.** Beş dakikada 5, 5, 6, 4 ve 5 paket olsun.
  İki uygun dakikaya test modeli 0,50 ve 0,49 verir. Bir bilinen, bir aday,
  üç puansız satır ve tek uyarı beklenir. [Karar testleri](../tests/test_analyze_capture.py)
  tam eşik durumunu böyle denetler.
- **Gerçek modelle sentetik dosya.** İki cihaz × üç dakika = altı satır.
  Dört sınır satırı ve iki düşük güvenli satır vardır. En düşük güveni
  %0 yapınca yalnız iki puanlı satır kalır. Filtreyi temizleyince altı
  satır geri gelir. Bu dosyada bilinen kabul yoktur.
- **Etiketli gerçek veri.** Başarı için önceden kaydedilen raporları
  kullanın. Yoğun Echo koşulu ana testte görülmedi. İki Belkin modeli
  arasındaki karışma ve farklı ortamlardaki yanlış retler devam ediyor.
  Bilinmeyen adayı bir saldırı veya cihaz güvenliği kararı vermez.

## Kapsam sınırı

Sistem kayıtlı trafiği analiz eder. Canlı ağ izleme, otomatik engelleme,
çok kullanıcılı yetkilendirme ve buluta dağıtım proje kapsamı dışındadır.
İsteğe bağlı sürekli davranış sapması izleme uygulanmadı. DNS ve hedef
çeşitliliği [ayrı deneyde](../reports/dns-target-ablation-v1.json)
denendi. Panel mevcut 22 özelliği koruyor.

[20 Aralık incelemesi](project-review.md) önceki sürümdeki açıkları
ve yöntemlerin ayrıntılarını anlatır. Son testlerin kapsamı ve sonraki kararlar
[proje durumunda](PROJECT_STATUS.md#13-kaldığımız-yer-ve-sonraki-oturum).
