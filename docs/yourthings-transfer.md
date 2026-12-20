# YourThings üzerinde sınırlı cihaz karşılaştırması

20 Aralık 2026 · [Plan](../configs/yourthings-transfer-v1.json) ·
[Kapsam](../reports/yourthings-2018-04-10-coverage.json) ·
[Özellik kaydı](../reports/yourthings-transfer-v1-features.json) ·
[Sonuç](../reports/yourthings-transfer-v1.json)

**Karar** — İki RF'li adayı panele geçirmiyoruz. 43 günlük RF'ye göre
doğru TP-Link reddi 443'ten 445'e çıkarken bilinen cihazlarda yanlış ret
2.319'dan 2.512'ye çıktı. Mevcut panel modeli de bu ortamda %5 bütçeyi
aştı. Paneli korumak, farklı ağlarda güvenilir çalıştığını göstermez.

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

## Gözlenen sonuçlar

4.021 bilinen ve 447 bilinmeyen dakika değerlendirildi. Bilinen Macro-F1
dört gözlenen sınıfın ortalamasıdır. Ret sonrası hesaplamada reddedilen
bilinenler hatadır. JSON içindeki sabit sekiz sınıflı değer, eksik dört
sınıfa sıfır verdiği için aşağıdaki tablodan farklıdır. Bilinmeyen
precision, tüm retlerin içindeki TP-Link payıdır.

| Yöntem | Bilinen Macro-F1 önce / sonra | Yanlış ret | Bilinmeyen precision | Recall | F1 | Belkin karışması |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Panel modeli | %48,61 / %26,92 | %58,07 | %16,07 | %100,00 | %27,69 | 39 |
| RF 13 gün | %39,08 / %27,72 | %62,92 | %14,96 | %99,55 | %26,01 | 50 |
| RF 43 gün | %40,31 / %32,61 | %57,67 | %16,04 | %99,11 | %27,61 | 163 |
| İki RF | %40,31 / %27,85 | %62,47 | %15,05 | %99,55 | %26,15 | 49 |
| İki RF ve geçmiş | %40,31 / %28,03 | %62,47 | %15,05 | %99,55 | %26,15 | 47 |

**Belkin.** İkinci model yalnızca ret kararını değiştirdi. 43 günlük RF
1.145 Belkin dakikasının 837'sini reddetti ve 116'sını doğru kabul etti.
İki RF ile 1.025 ret ve 42 doğru kabul kaldı. Karışmalar azalırken doğru
kabuller de azaldı. Geçmiş uygulandığında 44 doğru kabul görüldü. Anahtarı
sensör sanma 8'den 7'ye, sensörü anahtar sanma 41'den 40'a indi.

**Echo ve SmartThings.** Sekiz yoğun Echo dakikasında iki RF ile üç
yanlış kabul ve beş ret vardı. Geçmiş bunların ikisini düzeltti.
Toplamda dört doğru düzeltme ve sıfır bozulan doğru kabul vardı.
Ret maskesi değişmedi. İki RF ile yanlış ret oranları Echo'da %3,41,
sensörde %89,17, anahtarda %89,91 ve SmartThings'te %100 oldu.

Ölçüm sonrası açıklayıcı kontrolde 43 günlük eğitimin 60.288 Smart Things
penceresinde dakikada 5–495 paket görüldü (medyan 20). YourThings'teki
1.438 hub dakikasında aralık 1.631–1.975, medyan 1.858 oldu. Bu fark
donanım, kullanım ve kayıt ortamı etkilerini tek başına ayıramaz.
Hiçbir yöntem hub için doğru kabul üretmedi. Bu karşılaştırmadan ayar
seçilmedi.

**Gecikme.** Yerel medyan / p95 model süreleri panelde 16,20 / 20,65 ms,
13 günlük RF'de 16,78 / 21,71 ms, 43 günlük RF'de 16,27 / 19,74 ms,
iki RF ile 27,69 / 41,79 ms oldu. İkinci RF, 4.468 pencerenin 2.899'unda
ve 200 zamanlama çağrısının 135'inde gerekti. Panel referansı aynı
özellik tablosunu kullandı. HTTP veya tarayıcı gecikmesi ölçülmedi.

## Doğrulama ve yeniden üretim

Kapsam ve 288 parçanın toplu SHA-256 özeti iki geçişte kontrol edildi.
Her cihazın her dakika sayımı ilk envanterle eşleşti. Saat 15.40
başlangıçlı parçadaki beş cihazın 22 aktif cihaz-dakikası, paneldeki
`inspect-pcap.py` ile ayrıca kontrol edildi. 22 özelliğin her birinde
mutlak fark 10⁻¹² sınırı içindeydi.

- Plan `7cf08ff` ile sabitlendi. Yerel ham verinin bulunduğu ayrı bir
  kopyada `5b87b1c` ile `scripts/yourthings_data.py` özellikleri hazırlar.
- Kayıtlı RF ağırlıkları ve doğrulanmış tablo ile `9107a9c` sürümündeki
  `scripts/evaluate_yourthings.py` karşılaştırmayı üretir. Mevcut dosyaların
  üzerine yazılmaz. Bu gün gelecekte bağımsız test olarak kullanılamaz.
- Model ve PCAP açmadan sonuçları tekrar hesaplamak için
  `python -m unittest discover -s tests -p test_yourthings_evaluation.py`
  çalıştırılabilir.
