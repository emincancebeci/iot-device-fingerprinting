# F3 · Pencere başına karar ve güven skoru

**Önerilen kabul metni** — Sistem, gözlenen her cihaz dakikası için bir
sonuç gösterir. Puanlanabilir dakikalarda güven skoru ve karar, diğer
dakikalarda puanlanmama gerekçesi gösterilir. Skor kabul eşiğine ulaşırsa
cihaz sınıfı belirtilir. Eşiğin altında sınıf adı boş bırakılır ve o dakika
için tek bir düşük güven uyarısı kaydedilir.

Bu yorum, ilk formdaki [her pencereye tür ve güven skoru](project-review.md)
ifadesini açıklığa kavuşturmak için önerildi. Mevcut uygulama aşağıdaki
kuralları kullanıyor. Formun bu yorumla kabulü danışmanla netleştirilecek.

## Bir pencere ne zaman puanlanır?

Bir pencere, aynı analizde bir MAC adresinin paketlerinin gözlendiği
60 saniyelik UTC aralığıdır. Trafik görülmeyen dakika için satır üretilmez.
Sınırlar, analizdeki tüm cihaz satırlarının en erken ve en geç dakikalarıdır.
Arada görünen bir cihazın kendi ilk veya son dakikası puanlanabilir.

Kurallar yukarıdan aşağıya uygulanır. Karşılaştırmada yuvarlanmamış,
kalibre edilmiş en yüksek sınıf olasılığı kullanılır. Panelin mevcut eşiği
0,50’dir.

| İlk geçerli koşul | Paneldeki karar | Güven | Sınıf adı | Uyarı |
| --- | --- | --- | --- | --- |
| Kaydın ilk veya son dakikası | Sınır penceresi | — | Boş | Yok |
| Diğer dakikada 1–4 paket | Yetersiz veri | — | Boş | Yok |
| En az 5 paket ve skor < 0,50 | Bilinmeyen adayı | Skor | Boş | 1 |
| En az 5 paket ve skor ≥ 0,50 | Bilinen sınıf | Skor | En yüksek skorlu sınıf | Yok |

Puansız satırlarda API, `confidence` ve `label` için `null` döndürür.
`boundary_window` ve `insufficient_data` durumları gerekçeyi belirler.
`unknown_candidate` durumunda skor vardır. `known` durumunda skor ve
sınıf adı birlikte gelir. Güven skoru modelin tahminine aittir. Bu
kararlardan cihazın güvenliğine ilişkin bir sonuç çıkarılamaz.

## Elle kontrol edilebilen kabul örneği

Tek cihazın art arda beş dakikada 5, 5, 6, 4 ve 5 paketi olsun. Kontrollü
test modeli iki puanlanabilir dakikaya sırasıyla 0,50 ve 0,49 skorlarını
veriyor. İkinci dakikanın skoru eşiğe eşit olduğu için sınıf adı gösterilir.
Yalnız üçüncü dakika
uyarı üretir. Dördüncü dakikada veri yetersizdir. İlk ve son dakikalar
sınırdır. Sonuç **5 satır = 1 bilinen + 1 aday + 3 puansız** ve **1 uyarı**.

[Python testleri](../tests/test_analyze_capture.py) bu örneği, arada
görünen ikinci cihazı ve yalnız sınır dakikaları olan kısa kayıtları
sınar. [Panel testleri](../frontend/tests/decision.test.js) eşik
yakınındaki gösterimi ve puansız satırların gerekçelerini denetler.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_analyze_capture.py -v
node --test frontend/tests/decision.test.js
```

[Gerçek modelle demo](demo.md) ayrı bir kontroldür. Sentetik dosyada
iki cihaz, altı pencere, dört puansız satır ve iki uyarı beklenir.
