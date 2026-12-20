# YourThings üzerinde sınırlı cihaz karşılaştırması

20 Aralık 2026 · [Plan](../configs/yourthings-transfer-v1.json) ·
[Ölçüm öncesi kapsam](../reports/yourthings-2018-04-10-coverage.json)

## Ölçüm öncesi karar

Bu deneyin sorusu, farklı bir laboratuvarda 43 günlük RF'nin Belkin
tahminlerine 13 günlük RF ile ret kontrolü eklenince TP-Link prizinin
daha sık reddedilip reddedilmediği ve bunun bilinen cihazlara maliyeti.
[Tam doğrulama planının](paired-rf-validation.md) koşulları korunuyor.
Eksik sınıflar ve yalnızca sekiz yoğun Echo dakikası nedeniyle bu gün
tam doğrulama, eşik seçimi veya panel değişikliği için kullanılamaz.
Ölçümden sonra bu kaydı görülmemiş veri sayma.

[YourThings, 10 Nisan 2018](https://yourthings.info/data/) ağ değerlendirme
kaydını ve yayımlanan cihaz eşlemesini kullanıyoruz. Kaynak çalışmaları
Alrawi ve arkadaşları, *SoK: Security Evaluation of Home-Based IoT Deployments*
(IEEE S&P 2019) ile Perdisci ve arkadaşları, *IoTFinder* (EuroS&P 2020).
[Veri seti açıklaması](https://www.acsac.org/2022/program/artifacts_competition/YourThings-final.pdf)
cihazlara sabit IP atandığını belirtiyor. Yalnızca toplu sayımları yayımla.

| YourThings etiketi | UNSW karşılığı | Rol | Dakika |
| --- | --- | --- | ---: |
| AmazonEchoGen1 | Amazon Echo | Bilinen | 1.438 |
| BelkinWeMoMotionSensor | Belkin wemo motion sensor | Bilinen | 600 |
| BelkinWeMoSwitch | Belkin Wemo switch | Bilinen | 545 |
| SamsungSmartThingsHub | Smart Things | Bilinen | 1.438 |
| TP-LinkWiFiPlug | TP-Link Smart plug | Bilinmeyen | 447 |

Eşlemeler üretici ve cihaz türüne dayanır. Ürün kodu, donanım ve yazılım
sürümü eşdeğerliği gösterilemedi. Echo Dot, Withings Home ve Nest Camera
gibi diğer kayıtları tabloya katma. TP-Link geliştirmede bilinen bir
bilinmeyen türdür. Tek prizden bütün bilinmeyenlere genelleme yapma.

1. Önce 288 dosyanın toplu özetini, cihaz başına tekil IP–MAC eşlemesini
   ve önceki sayımları doğrula. Sadece etiketsiz görünümü kullan. Böylece
   VLAN başlığı paket boyuna eklenmez ve iki görünüm üst üste sayılmaz.
   Her cihazın gün içindeki ilk ve son aktif dakikasını çıkar. En az beş
   paketli dakikaları tut. Dosya sınırlarında geçmişi kesme. Yalnızca
   sabit 22 sayısal v5 özelliğini sınıflandırıcıya ver.
2. Aynı satırlarda paneldeki RF, özgün 13 günlük RF, 43 günlük RF ve
   iki RF'li kuralı kayıtlı sıcaklıklarla karşılaştır. Skor 0,50'nin
   altındaysa reddet. Birleşik kuralda etiket 43 günlük RF'den gelir.
   Yalnızca Belkin tahminlerinde 13 günlük RF'nin maksimumu kabulü belirler.
   Kayıtlı Belkin ve Echo geçmişini birleşik kuralda ayrı göster.
3. Dört gözlenen bilinen türün ret öncesi ve sonrası Macro-F1'ini yalnız
   bilinen satırlarda hesapla. Genel ve sınıf başına yanlış ret oranını %5
   bütçeyle karşılaştır. TP-Link reddi pozitif olacak şekilde precision,
   recall, F1 ve ham sayıları ver. Belkin karışmalarını iki yönde say.
   Geçmişin düzelttiği ve bozduğu kabulleri, ret maskesinin korunduğunu
   ve yoğun Echo sayımlarını göster. Yeni bir kazanan seçme.
4. Planın tablo sırasında aynı 210 pencereyi tekrarsız seç (NumPy
   default_rng, tohum 42). Tek iş parçacığında 10 ısınma sonrası 200
   çağrıda yalnızca predict_proba sürelerini ölç. İkinci RF gerekiyorsa
   çağrı sürelerini topla. PCAP okuma, özellikler ve geçmiş hariçtir.
