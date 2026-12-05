# Bu projede çalışacak agent için

Önce [proje/ilerleme dosyasını](docs/PROJECT_STATUS.md) ve [deney protokolünü](docs/experiment-protocol.md) oku. Raporlar ve kod bu özetle çelişirse gerçek dosyaları incele; ölçülmemiş sonucu gerçekleşmiş gibi sunma.

## Kullanıcının tercihleri

- Küçük, incelenebilir değişikliklerle ilerle; büyük kod yığınları üretme.
- Yorum satırlarını az ve öz tut. Açık kodu tekrar anlatan yorumlar ekleme.
- Önemli hesapları elle doğrulanabilir örneklerle ve uygun gerçek veri kontrolleriyle sına.
- Kullanıcı ara verdiğinde yeni işe devam etme. Devam noktasını belgede koru.
- Silinen 25 günlük plan belgesini/bağlantısını ve depo açıklamasındaki “graduation project” ifadesini geri ekleme.

## Bilimsel kurallar

- Eğitim 16-09-23, doğrulama 16-09-24; nihai test 16-09-25. Test verisini model/eşik seçimi için açma.
- 25 Eylül daha önce envanter/özellik üretimi için işlendi; bu dosyanın hiç incelenmediğini iddia etme. Model başarısı henüz testte ölçülmedi.
- Bilinen ve bilinmeyen sınıfların ayrımları yapılandırmalarda sabit. Bilinmeyen test sınıflarıyla eşik seçme.
- MAC, cihaz adı, dosya kimliği ve mutlak zamanı model girdisine katma.
- RF %89,56 ve XGBoost %89,60 değerleri doğrulama Macro-F1'dir; test veya bilinmeyen tespit sonucu değildir.
- Yeni özellik/ayarlar için yeni şema ve deney adı kullan; mevcut başlangıç CSV'lerini, manifestini, modellerini ve raporlarını koru.
- RF/XGBoost karşılaştırmasında aynı örnekler, filtreler ve özellikler kullanılmalı. Sonuç iyileşmiyorsa bunu açıkça kaydet.

## Dosyalar ve doğrulama

- Gerçek çalışan ML kodu şu an `scripts/` altında. `backend/`, `frontend/`, `ml/src/` büyük ölçüde iskelettir.
- Python ortamı `.venv/Scripts/python.exe`; paketler `requirements.txt` içinde sabit.
- Temel test: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Bağımlılık kontrolü: `.\.venv\Scripts\python.exe -m pip check`
- Son doğrulamada 7 test geçti. Ham veri, üretilmiş özellikler ve modeller Git dışında; yeni klonda yerel olduklarını varsayma.
- Sayısal özelliklerin kaynağı ve kuralları `docs/PROJECT_STATUS.md` içinde. Kaynak/hedefi aynı paket, toplamda bir; yön sütunlarının ikisinde sayılır.
- Joblib/UBJ sınıf kodları ile cihaz adlarının eşlemesini koru. Yapılandırmadaki sınıf sırasını doğrudan olasılık sütunu sırası sanma.
- Git sahiplik farkı varsa projeye özgü `git -c safe.directory=C:/Users/Emincan/Desktop/iot_proje ...` kullanıldı; global ayarı kendiliğinden değiştirme.

## Devam noktası

Kullanıcı son oturumda durmayı istedi. Sonraki açık devam talebinde: mevcut 10 özellikli sonuçları koruyarak pencere içi zamanlama özelliklerini geliştir, test et ve aynı doğrulama ayrımında iki modelle karşılaştır. Bugünkü dokümantasyon isteği yeni özellik uygulama yetkisi olarak yorumlanmamalıdır.
