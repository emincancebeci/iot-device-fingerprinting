# Kalibrasyon, ret eşiği ve kısa geçmiş

## Ölçüm öncesi plan

[43 günlük deneyin](../reports/extended-development-v1.json) ortak
doğrulamasını yeniden kullanıyoruz. [Plan](../configs/rejection-transfer-v1.json)
18–22 Kasım 2016 UTC günlerini seçim, 23 Kasım–31 Aralık aralığını
sonraki kontrol için ayırıyor. Her bölümde iki Belkin cihazı, yoğun Echo,
HP ve TP-Link bulunuyor. Bu ayrımın amacı geç dönemde yeniden ayar yapmayı
önlemek. İki bölüm de daha önce toplu değerlendirmede görüldü.
Withings yok. Yeni bir bağımsız başarı iddiası veya panel değişikliği yok.

1. RF ve XGBoost'un aynı 13 ve 43 günlük ağırlıklarını, aynı v5
   pencerelerinde çalıştır. Ham olasılığı ve kayıtlı sıcaklıkları 0,50
   kontrolünde ve ayrı eşiklerle karşılaştır. 13 gün için eski ve yeni
   kalibrasyonu ayır. Bilinenlerde NLL, Brier ve 10 kutulu ECE'yi raporla.
2. Önceki doğrulamada HP ve TP-Link sıkça Belkin olarak kabul edildi.
   Bu yüzden iki ek kuralda yalnız 43 günlük modelin Belkin tahmini
   verdiği pencerelerin eşiğini tara. Birinde aynı modelin, diğerinde aynı
   aileden özgün 13 günlük modelin en yüksek kalibre olasılığını kullan.
   İkincisi yalnız kabul veya ret verir. Etiket 43 günlük modelden gelir.
   Diğer tahminlerde 43 günlük modelin 0,50 eşiği sabit kalır.
3. Her kuralda 0,00–1,00 aralığını 0,01 adımla tara. Hem genel hem de
   gözlenen her gerçek bilinen sınıfta en fazla %5 yanlış ret koşuluyla
   HP ve TP-Link recall ortalamasını en yükseğe çıkar. Eşitlikte küçük
   eşiği seç. Uygun eşik yoksa kural elenir. Kurallar arasında sırasıyla
   bu ortalama, ret sonrası gözlenen bilinen Macro-F1, düşük genel yanlış
   ret ve plan sırasını kullan. Kararı geç dönem açılmadan kaydet.
4. Geç dönemde eşikleri sabit tut. Sınıf bütçesini, her bilinmeyenin
   recall değerini, yoğun Echo doğru kabul, yanlış kabul ve ret sayılarını,
   Belkin karışmalarını ve sabit sekiz sınıflı Macro-F1'i ayrıca kontrol et.
   Sınıf eksikliği nedeniyle panel için yeterli kanıt oluşmaz.
5. Seçimden bağımsız olarak mevcut beş dakikalık Belkin kuralını ve bir
   Echo kuralını karşılaştır. Dakikada 217 paketi aşan kabul edilmiş bir
   pencerede aynı cihazın önceki beş kesintisiz dakikasının en az dördü
   Echo olarak kabul edildiyse Echo de. Düzeltilmiş kararları oy olarak
   tekrar kullanma. Geçmişi bölüm sınırında sıfırla. İki kural da reddi
   değiştiremez. Başka cihazlarda bozulan doğru tahminleri de say.

Model yalnızca 22 sayısal özelliği alır. Cihaz anahtarı ve dakika sadece
sıralama ve geçmiş içindir. Model sütunları model ve kodlayıcıdan okunur.
Hiçbir sınıflandırıcı veya kalibratör yeniden eğitilmez.
