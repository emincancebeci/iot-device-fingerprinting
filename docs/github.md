# GitHub başlangıcı

Depo: https://github.com/emincancebeci/iot-device-fingerprinting

2 Aralık 2026: public depo oluşturuldu; ilk proje iskeleti `main` dalına gönderildi. Yerel `main`, `origin/main` dalını takip ediyor.

Depo adı: `iot-device-fingerprinting`.

Önerilen açıklama: `IoT device identification and unknown-device detection from network traffic fingerprints — graduation project.`

## Depoyu oluşturma

1. https://github.com/new adresinde kendi hesabında oturum aç.
2. Depo adını ve public/private tercihini belirle.
3. Yerelde README ve ignore kuralları hazır olduğu için GitHub'da başlangıç README, .gitignore veya lisans eklemeden boş depo oluştur.
4. Oluşan depo bağlantısını paylaş; uzak adresi bu bağlantıyla ayarlayabiliriz.

Parola veya erişim token'ını sohbete yazma; oturum açmayı GitHub üzerinden tamamla.

## İlk gönderim

Yerel depo başlangıcından sonra, gerçek kullanıcı adıyla düzenleyerek proje kökünde:

```powershell
git status
git add .
git commit -m "chore: initialize graduation project structure"
git remote add origin https://github.com/emincancebeci/iot-device-fingerprinting.git
git push -u origin main
```

İlk gönderim tamamlandı; `remote add` yeniden çalıştırılmaz. Sonraki değişikliklerde `git add`, `git commit` ve `git push` kullanılır. Kullanıcı kimliği eksikliği nedeniyle commit başarısız olursa kişisel tercihlerinle yalnızca bu depoya ait Git adı/e-postası ayarlanır; global yapılandırma kendiliğinden değiştirilmez.

Göndermeden önce `git status` ve `git diff --cached` ile içerik gözden geçirilir. PCAP, şifre, telefon/e-posta içeren proje formu ve yerel ortam dosyaları paylaşılmaz.

GitHub Pages bugün gerekli değil. Kaynak kod deposu proje sayfası işlevini görür; React/FastAPI/PostgreSQL sisteminin çalışması ayrı bir yerel kurulum gerektirir.
