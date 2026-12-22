# Bu projede çalışacak agent için

Önce [proje/ilerleme dosyasını](docs/PROJECT_STATUS.md) ve [deney protokolünü](docs/experiment-protocol.md) oku. Raporlar ve kod bu özetle çelişirse gerçek dosyaları incele; ölçülmemiş sonucu gerçekleşmiş gibi sunma.

## Kullanıcının tercihleri

- Küçük, incelenebilir değişikliklerle ilerle; büyük kod yığınları üretme.
- Her anlamlı adımı ayrı yerel commit olarak kaydet. GitHub'a göndermeden önce içeriğini anlat ve kullanıcıdan o gönderim için açık onay al. Bir grubun onayını sonraki commit'lere taşıma.
- Her aşama tamamlandığında kullanıcıya bu sohbetten kısa bir bildirim gönder.
- Yorum satırlarını az ve öz tut. Açık kodu tekrar anlatan yorumlar ekleme.
- Önemli hesapları elle doğrulanabilir örneklerle ve uygun gerçek veri kontrolleriyle sına.
- Kullanıcı ara verdiğinde yeni işe devam etme. Devam noktasını belgede koru.
- Silinen 25 günlük plan belgesini/bağlantısını ve depo açıklamasındaki “graduation project” ifadesini geri ekleme.

## Bilimsel kurallar

- Eğitim 16-09-23, doğrulama 16-09-24; nihai test 16-09-25. Test verisini model/eşik seçimi için açma.
- 25 Eylül daha önce envanter ve özellik üretiminde işlendi. Dondurulmuş model 15 Aralık 2026'da bir kez değerlendirildi. Nihai ölçümü tekrarlama. Yeni bağımsız test için ayrı veri gerekir.
- Bilinen ve bilinmeyen sınıfların ayrımları yapılandırmalarda sabit. Bilinmeyen test sınıflarıyla eşik seçme.
- MAC, cihaz adı, dosya kimliği ve mutlak zamanı model girdisine katma.
- RF %89,56 ve XGBoost %89,60 değerleri doğrulama Macro-F1'dir; test veya bilinmeyen tespit sonucu değildir.
- Yeni özellik/ayarlar için yeni şema ve deney adı kullan; mevcut başlangıç CSV'lerini, manifestini, modellerini ve raporlarını koru.
- RF/XGBoost karşılaştırmasında aynı örnekler, filtreler ve özellikler kullanılmalı. Sonuç iyileşmiyorsa bunu açıkça kaydet.

## Dosyalar ve doğrulama

- Çalışan ML kodu `scripts/` altında. `backend/` yerel FastAPI ve SQLite, `frontend/` React/Vite panelini içerir. `ml/src/` iskelettir.
- Python ortamı `.venv/Scripts/python.exe`; paketler `requirements.txt` içinde sabit.
- Temel test: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Bağımlılık kontrolü: `.\.venv\Scripts\python.exe -m pip check`
- 22 Aralık kontrolünde geçici PostgreSQL 18.7 dahil 129 Python ve 19 JavaScript testi geçti. PostgreSQL için ayrı `IOT_TEST_POSTGRES_DSN` gerekir. Ham veri, üretilmiş özellikler ve modeller Git dışında. Yeni klonda yerel olduklarını varsayma.
- Sayısal özelliklerin kaynağı ve kuralları `docs/PROJECT_STATUS.md` içinde. Kaynak/hedefi aynı paket, toplamda bir; yön sütunlarının ikisinde sayılır.
- Joblib/UBJ sınıf kodları ile cihaz adlarının eşlemesini koru. Yapılandırmadaki sınıf sırasını doğrudan olasılık sütunu sırası sanma.
- Git sahiplik farkı varsa projeye özgü `git -c safe.directory=C:/Users/Emincan/Desktop/iot_proje ...` kullanıldı; global ayarı kendiliğinden değiştirme.

## Devam noktası

22 Aralık [güncel gereksinimler](docs/requirements.md) ve [N4 paylaşım kaydı](docs/data-sharing.md) hazır. [F3 kabul önerisi](docs/window-acceptance.md) henüz kesinleşmedi. Git'te MAC içeren dört eski CSV izleniyor. Paylaşım kapsamı netleşene kadar sentetik örnek ve adres içermeyen toplu sonuç kullan. F3 çalışması `a946ab8` ile GitHub'a gönderildi. Yeni değişiklikler için ayrı onay gerekir. Güncel kontroller [bölüm 13](docs/PROJECT_STATUS.md) başında.

21 Aralık [temiz Compose provasında](docs/demo.md) `ae2d1d1` sürümü yerel model ve geçici ayarlarla doğrulandı.

21 Aralık [tüm sonuç sütunlarında sıralama ve karar gerekçeleri](frontend/README.md) eklendi. Güven modelin tahminine aittir. Eşiği geçen bir sınıf cihazın güvenli olduğunu göstermez.

21 Aralık [cihaz ve uyarı paneli](frontend/README.md) tamamlandı. SQLite ve PostgreSQL analiz başına cihaz ve düşük güven uyarılarını ayrı tutuyor. UTC, güven, tür ve karar filtreleri ile iki grafik hazır. Eski paneli koruma notları model ve eşik kararlarıyla ilgilidir. Model değişmedi. Sonraki adım ve kontroller [proje durumunun](docs/PROJECT_STATUS.md) 13. bölümünün başında.

20 Aralık [proje incelemesi](docs/project-review.md) ilk formu `049e585` ile karşılaştırır. Altı onaylı commit bu sürüme kadar GitHub'a gönderildi ve Actions geçti. Panel aynı kaldı. Puanlanabilir pencere tanımı, ayrı uyarı kaydı, tarih ve güven filtreleri ile iki grafik için öneriler bölüm 19'da. Güncel devir kaydı `docs/PROJECT_STATUS.md` bölüm 13'te.

20 Aralık [göreli zamanlama denemesi](reports/relative-timing-v1.json) tamamlandı. Bilinmeyen F1 iyileşti ancak yoğun Echo ve Belkin doğru kabulleri geriledi. Yeni model seçilmedi. Paneli koru. Bu turdaki model çalışması bitti. Devam noktası bölüm 13'te.

20 Aralık [sınırlı YourThings karşılaştırması](docs/yourthings-transfer.md) tamamlandı. 10 Nisan 2018 puanlandı. Bu günü yeniden seçimde veya bağımsız testte kullanma. VLAN görünümlerini toplama. İki RF %62,47 yanlış ret üretti. Paneli koru. [Tam doğrulama](docs/paired-rf-validation.md) için yeni veri gerekli. Devam noktası bölüm 13'te.

20 Aralık [kalibrasyon ve eşik kontrolü](docs/rejection-transfer.md) tamamlandı. Seçilen 13 günlük RF sonraki geliştirme döneminde Dropcam sınırını aştı. İki RF'li kural karşılaştırma olarak kaldı. Sonraki dönemden yeniden seçim yapma. Paneli ve kapalı dönemleri koru. Devam noktası bölüm 13'te.

17 Aralık [43 günlük geliştirme karşılaştırması](reports/extended-development-v1.json) tamamlandı. RF'de yoğun Echo ve Belkin iyileşti ama özgün 13 günlük modele göre bilinmeyen F1 düştü. Paneli değiştirme. PostgreSQL ve Compose yerel olarak sınandı. GitHub Actions `64f3152` için başarılı oldu.

17 Aralık 2026'da [Ocak ve Şubat 2017 değerlendirmesi](docs/iotraffic-2017.md) tamamlandı. [Raporu](reports/iotraffic-2017-v1.json) koru. Bu ayları ayar seçimi veya yeni bağımsız ölçüm için kullanma. 12 Ekim 2016 ile Mart ve Nisan 2017 kapalı. Panel değişmedi. Son devam noktası `docs/PROJECT_STATUS.md` bölüm 13'te.

16 Aralık [Belkin geçmişi denemesi](docs/belkin-history.md) 11 Ekim doğrulamasında karışmaları azalttı. Bu etki Ocak 2017'de de görüldü. Şubat'ta Belkin penceresi yoktu. İki modelin ret kararları korundu. Kural panele eklenmedi.

16 Aralık 2026'da [13 günlük eğitim ve doğrulama](docs/thirteen-day.md) tamamlandı. 23 Eylül ve 28 Eylül–9 Ekim eğitim, 10 Ekim kalibrasyon, 11 Ekim seçim ve doğrulama günüdür. 12 Ekim kapalıdır. Yeni aday seçilmedi. Withings, TP-Link ve yoğun Echo doğrulamada yoktu. Belkin hataları açık. Eski panel modelini ve deney kayıtlarını koru.

15 Aralık 2026'da [nihai değerlendirme](docs/final-evaluation.md) tamamlandı. Dondurulmuş RF-temperature, eşik 0,50 ile bilinen ret öncesi Macro-F1 %93,55, bilinmeyen F1 %95,63, global yanlış ret %0,74. Yoğun Echo koşulu testte görülmedi. [Sonuç](reports/final-test-v1.json) ve [özellik doğrulamasını](reports/final-test-v1-features.json) koru. Güncel devam noktası ve gönderim onayları `docs/PROJECT_STATUS.md` bölüm 13'te.

26 ve 27 Eylül kayıtları [ek değerlendirmede](docs/temporal-check.md) puanlandı. 27 Eylül'de bilinen Macro-F1 %71,64'e indi, yanlış ret %12,31'e çıktı. 25–27 Eylül'ü model, özellik veya eşik seçiminde kullanma. Kayıtlı sonuçları model veya PCAP açmadan denetlemek için `tests/test_evaluation_reports.py` kullanılabilir.

### Geçmiş geliştirme notları

Windows'ta `.\scripts\start-local.ps1` yerel paneli derler ve FastAPI ile aynı `127.0.0.1:8000` adresinde sunar. Tarayıcıda sentetik iki cihazlı PCAP ile doğrulandı. Ayrı geliştirme modu çalışır; bu bir Docker Compose kurulumu değildir. Model ve nihai test ayrımı değişmedi.

React/Vite yerel panel [frontend/README.md](frontend/README.md) üzerinden çalışır: PCAP yükleme, durum takibi, analiz kimliğini yeniden açma, pencere tablosu ve filtreler hazır. MAC adresinden cihaz geçmişi ve özet açılır; dönüşte ana tablo filtreleri korunur. Gerçek geçici modelle sentetik iki cihazlı PCAP tarayıcıdan doğrulandı; iki JavaScript özet testi geçti. Token tarayıcı depolamasına yazılmaz. Sonraki açık devamda paketlenmiş yerel çalışma akışı ele alınabilir. Nihai test kapalıdır.

Yerel token korumalı FastAPI yükleme → tek arka plan işçisi → durum ve JSON sonuç hattı çalışıyor. SQLite son sekiz biten işi yeniden başlatma sonrasında saklar; yarım işler `analysis_interrupted` olur. Gerçek kayıtlı model ve sentetik PCAP ile yeniden başlatma doğrulandı; 38 test geçti. PostgreSQL ve ayrı işçi servisi yok. Çalıştırma `backend/README.md` içinde. Model, eşik ve nihai test ayrımı değişmedi.

`echo-robustness-v2`: yön başına ortalama paket boyutu, yoğun 216 Echo penceresinde doğru kabulü artırmadı. Bilinmeyen macro recall iki ailede geriledi, aday seçilmedi; model/eşik ve nihai test ayrımı değişmedi. Ayrı etiketli yoğun veri gelene kadar entegrasyon sürdürülür.

Yerel PCAP → v5 → kayıtlı geçici RF-temperature → pencere JSON akışı `scripts/analyze-capture.py` ile çalışıyor. Cihaz listesi gerekmez; ilk/son ve yetersiz paketli pencereler puanlanmaz. Model/karar ve 25 Eylül ayrımı değişmedi. Sonraki açık devamda yerel analiz sözleşmesini API/işçiye bağla; Echo kapsama açığı çözülmüş sayılmaz.

10 Aralık `echo-robustness-v1` tamamlandı. 18 özellikli yön payları, eğitimdeki Echo maksimumunu aşan 216 pencerenin hiçbirini iki modelde de düzeltmedi. Yeni görünüm seçilmedi; eski kararlar ve 25 Eylül ayrımı korundu. Kapsama açığı için ayrı, etiketli yüksek hacimli geliştirme örnekleri gerekir.

7 Aralık 2026 `calibration-v1` tamamlandı: 22 özellik, 23 Eylül ilk 18 saat fit (8596 örnek) / son 6 saat bilinen kalibrasyonu (2859 örnek); aynı ağırlıklarda ham/temperature RF ve XGB kontrolleri. Global ve sınıf bazlı seçim ret bütçesi %5 olarak sabitlendi. İlk doğrulama yarısında yeni RF-temperature (T≈1,203, eşik 0,50) geçici aday seçildi. Sonraki yarıda bilinmeyen macro recall %96,89, precision %70,51, F1 %81,97, global yanlış ret %4,38; ancak Echo yanlış ret %30,88 ile sınıf bütçesi başarısız. Kalibrasyon bilinen NLL/Brier/ECE'yi iyileştirdi ama Echo sorununu çözmedi. Eski v1'e fark yalnız kalibrasyona bağlanamaz; fit verisi/ret kuralı da değişti. Sonraki yarı bağımsız test değil, seçim/eşik ona göre değiştirilmedi; audit'e göre XGB'ye geçilmedi. Nihai test kapalı, karar dondurulmadı. 10 Aralık Echo teşhisinde 222 reddin 218'i 02:00–06:00 UTC aralığında, 216'sında eşik öncesi tahmin Netatmo Welcome. Yoğun TCP döneminde eşik öncesi sınıflandırma hatası baskın. 40.197 geliştirme satırı ham veriden, sekiz kapalı-küme modelinin ve iki ret deneyinin sonuçları kayıtlı modellerden yeniden doğrulandı; 31 test geçti. Tarih rolleri yükleyicide sabitlendi, eski sonuçlar korundu. Bu deney kayıtları ve test günü/sınıfları korunmalıdır. Ayrıntılar `docs/PROJECT_STATUS.md` içinde. Bu kayıt yeni işe kendiliğinden başlama talimatı değildir.
