# Kardeşim Apps

Bağımsız bir Android uygulama deposu. Mobil site, F-Droid indeksleri ve QR kodu tek bir GitHub Pages yayınına girer. GitHub hesabı, herkese açık yayın adresi veya hazır üretim anahtarı pakete gömülmemiştir.

## İçerik

| Kısa ad | Uygulama | APK paketi | Sürüm | Kod |
|---|---|---|---|---|
| hava | Hava Durumu Kardeşim | tr.kardesim.hava | 1.1 | 2 |
| huzur | Huzur Zikirmatik | org.huzur.zikir | 1.2 | 3 |

`iptv` ve `tv` kayıt komutu tarafından desteklenir. Gerçek, imzalı APK ve onaylanmış paket bilgisi olmadan indeks veya uygulama kartı oluşmaz. Simgeler mevcut uygulamaların Android vektörlerinden PNG olarak aktarılmıştır. Ekran görüntüleri sağlanmadığı için galeriler şimdilik gizlidir.

**Yayın kararı.** İki APK'nın da mevcut imzası Android Debug sertifikasıdır. SHA-256 parmak izi `ed6ef1d60d80c3aa595fb4850e595682b1fd0e3e2e81e267bf9cec39b91caf7d`. APK'lar yeniden imzalanmaz. Bunları genel üretim sürümü olarak sunmadan önce dağıtım haklarını ve imzalama stratejisini kontrol edin. Sıradan bir imza değişikliği yüklü uygulamanın üzerine güncellemeyi engeller. Kaynak lisansı belirtilmediği için APK'lara lisans atanmamıştır. Bu bağımsız depo resmi F-Droid kataloğuna başvuru yapmaz.

## 1. Yerel hazırlık

Linux veya macOS üzerinde Git, GitHub CLI, JDK 17, Python 3.12, Android SDK Build Tools 35.0.0 ve temel kabuk araçları gerekir. Android araçlarının bulunduğu dizini PATH'e ekleyin. Windows için WSL kullanılabilir. Örnekler proje kökünden çalışır.

```sh
export PATH="$ANDROID_HOME/build-tools/35.0.0:$PATH"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
apksigner version
aapt2 version
fdroid update -h
python tools/test_repo.py
sh tools/preview.sh
```

Önizleme çalışırken tarayıcıda http://127.0.0.1:8080 açın. Her çalıştırmada ayrı bir geçici test anahtarı üretilir. Ctrl+C ile durdurun. Bu adres aynı cihaz içindir. Android istemcileri yerel HTTP'yi engelleyebilir. İnternete açık kurulumda aşağıdaki HTTPS yolunu kullanın. Hazır önizleme ZIP'i için açılan klasörde `python3 -m http.server 8080 --bind 127.0.0.1` yeterlidir.

## 2. GitHub hazırlığı

1. GitHub'da hesabınız altında `Kardesim-Apps` adında bir depo açın. Ücretsiz Pages için public seçin. APK'lar ve diğer tüm takip edilen dosyalar herkese açık olacaktır. İlk kurulumu kolaylaştırmak için boş bir README ile main dalını başlatabilirsiniz.
2. Settings → Pages → Build and deployment → Source bölümünde **GitHub Actions** seçin. Settings → Actions → General altında GitHub tarafından sağlanan Actions adımlarına izin verin.
3. Settings → Environments altında tam olarak `repo-signing` adında ortam oluşturun. Deployment branches bölümünü yalnızca main ile sınırlayın. Destekleniyorsa imzalamadan önce onaycı tanımlayın. Ana dalı koruyun ve özellikle .github/workflows, tools, requirements.txt ve catalog.json değişikliklerini inceleyin. Otomatik imzalama, main dalına yazan kişilere güvenmeyi gerektirir.
4. Depoyu bilgisayarınıza klonlayın. Kaynak ZIP'indeki proje klasörünün **içeriğini**, gizli .github ve .gitignore dâhil, klonun köküne kopyalayın. Yerel önizleme ZIP'ini, eski .git klasörünü veya _site dizinini kopyalamayın. README'yi bu belgenin sürümüyle değiştirin.

## 3. Üretim için ayrı depo anahtarı ve GitHub Secrets

**Bu çalışma kopyasında repo.der oluşturuldu.** Aynı sertifikayla devam etmek için yeni anahtar üretmeyin. Yerel anahtar dizini `$HOME/kardesim-apps-signing` altında. Bu dizini güvenli biçimde yedekleyin ve Git dışında tutun. GitHub ortamını hazırladıktan sonra `sh tools/secrets.sh "$HOME/kardesim-apps-signing" "$REPO"` çalıştırın. REPO değerini GitHub sahibi ve depo adı olarak ayarlayın.

Aşağıdaki anahtar üretimi yalnızca sertifikası olmayan ilk kurulumlar içindir. Anahtarı güvendiğiniz bir bilgisayarda üretin. Aynı dizin adı ikinci kez kullanılamaz. Değişkenlerdeki GitHub adını değiştirin. Komutlar PKCS12 ve parola üretir, iki sırrı GitHub CLI ile standart girdiden korumalı ortama aktarır. Yalnızca açık X.509 sertifikası repo.der proje köküne kopyalanır.

```sh
gh auth login
REPO='GITHUB_ADINIZ/Kardesim-Apps'
KEYDIR="$HOME/kardesim-apps-private"
sh tools/key.sh "$KEYDIR"
sh tools/secrets.sh "$KEYDIR" "$REPO"
gh secret list --env repo-signing --repo "$REPO"
sha256sum repo.der
```

| Alan | İçerik |
|---|---|
| FDROID_KEYSTORE_B64 | repo.p12 dosyasının satır sonu içermeyen Base64 değeri |
| FDROID_STORE_PASS | store.pass içindeki rastgele parola |
| repo.der | Herkese açık sertifika, Git'e eklenir |
| repo | PKCS12 içindeki sabit anahtar takma adı |

PKCS12 ve parolayı ayrı, şifreli çevrimdışı yedeklerde koruyun. Anahtarı, parolayı, Base64 çıktısını, uygulama anahtarlarını veya config.yml dosyasını Git'e, loglara veya sohbete koymayın. Base64 şifreleme değildir. Bu projeye APK imzalama anahtarı gerekmez. Android uygulamalarını kendi imzalama ortamlarında imzalayın. Anahtar kaybında Secrets içinden geri okuma yapılamaz. Depo anahtarını değiştirmek mevcut istemcilerin güven ilişkisini bozar.

## 4. İlk yayın ve QR kodu

```sh
git add .github .gitignore README.md requirements.txt catalog.json apks apps tools web repo.der
git diff --cached --stat
git commit -m "Kardeşim Apps deposunu yayıma hazırla"
git push origin main
```

Actions → Kardeşim Apps sayfasında build ve deploy işlerini izleyin. İlk iş GitHub Pages'in gerçek adresini alır. APK sertifikaları ve SHA-256 özetleri katalogla karşılaştırılır. fdroid update --nosign komutu indeksleri hazırlar. Sırlar yalnızca fdroid signindex adımına sağlanır. Her üç JAR'ın imzası ve imzalı içerikleri doğrulanır. V2 indeksi ile APK özetleri eşleşmeden yayımlanmaz. Yalnızca _site aktarılır. Başarısız bir build önceki Pages sürümünü değiştirmez.

Proje deposu için beklenen adresler aşağıdadır. GITHUB_ADINIZ yer tutucudur. Özel alan adı veya farklı proje adı kullanıldığında gerçek adresi Actions özetinden alın.

| İçerik | Adres |
|---|---|
| Site | https://GITHUB_ADINIZ.github.io/Kardesim-Apps/ |
| Depo | https://GITHUB_ADINIZ.github.io/Kardesim-Apps/fdroid/repo |
| Parmak izli tam bağlantı | https://GITHUB_ADINIZ.github.io/Kardesim-Apps/repo-url.txt |
| QR kodu | https://GITHUB_ADINIZ.github.io/Kardesim-Apps/repo-qr.png |
| SHA-256 dosyası | https://GITHUB_ADINIZ.github.io/Kardesim-Apps/SHA256SUMS |

F-Droid → Ayarlar → Depolar → + ile QR kodunu tarayın veya repo-url.txt içindeki tam bağlantıyı yapıştırın. Bağlantı `/fdroid/repo?fingerprint=...` biçimindedir. Parmak izini güvenilir ayrı bir kanaldan doğrulayın. Anahtar oluştururken alınan repo.der SHA-256 değeriyle aynı olmalıdır. Depoları yenileyin ve iki uygulamayı arayın.

## 5. Sürüm ekleme

İmzalı APK'nın paket adı sabit, versionCode değeri öncekilerden yüksek, imzalayan sertifika aynı olmalıdır. Dosyanın sürüm numarası dosya adından değil AndroidManifest'ten okunur. Depoya elle APK bırakmak yeterli değildir. Katalog eşleşmezse otomasyon durur.

```sh
. .venv/bin/activate
python tools/repo.py add hava /tam/yol/yeni-hava.apk
python tools/test_repo.py
git add apks catalog.json
git diff --cached --stat
git commit -m "Hava Durumu Kardeşim sürümünü güncelle"
git push origin main
```

Diğer kısa adlar huzur, iptv ve tv. Yeni APK otomatik olarak en yüksek versionCode ile öne çıkar. Önceki sürümler aynı indekste ve sitede kalır. Her main gönderimi yeni bir imzalı indeks ve QR oluşturur. Anahtar ve adres aynı kaldıkça kullanıcıların depoyu yeniden eklemesi gerekmez. GitHub'da Actions → Run workflow ile de tetiklenebilir. GitHub'ın normal Git dosya boyutu sınırı nedeniyle 100 MiB ve üzeri APK'lar reddedilir. Büyük TV APK'ları için dosya barındırma stratejisi ayrıca planlanmalıdır.

## 6. IPTV ve TV Launcher ilk kaydı

Gerçek APK üreticisinin verdiği paket adını ve imza parmak izini ayrı bir kanaldan doğrulayın. Aşağıdaki ortam değişkenlerini buna göre doldurun. Dosya ve metin alanları gerçek uygulamaya ait olmalıdır. Parmak izi, iki nokta olmadan 64 onaltılık karakterdir.

```sh
aapt2 dump badging "$APK" | head -1
apksigner verify --print-certs "$APK"
python tools/repo.py add iptv "$APK" --package "$PAKET" --signer "$PARMAK_IZI" \
  --icon "$PNG" --summary "$OZET" --description "$ACIKLAMA"
```

TV Kardeşim Launcher için komuttaki iptv yerine tv yazın. İki uygulamaya ait değişkenleri ayrı ayrı doldurun. Yeni ikon kare PNG olmalıdır. Türkçe özet en fazla 80, açıklama 4000 karakter olacak şekilde hazırlayın. IPTV ve TV için Android TV cihazlarında görünürlük uygulamanın kendi manifest uyumluluğuna da bağlıdır.

## 7. Ekran görüntüleri ve kontroller

Gerçek PNG veya JPEG görüntülerini apps/hava/screenshots, apps/huzur/screenshots, apps/iptv/screenshots veya apps/tv/screenshots altına 01.png, 02.png sırasıyla yerleştirin. Kişisel veri içermediğini kontrol edin. Dizin yoksa oluşturun. Görüntüler telefon ekranları için F-Droid metadata dizinine ve web galerisine aktarılır. Katalogda olmayan bir uygulamanın klasörü tek başına kart oluşturmaz. Güncellemeden önce `git add apps apks catalog.json` kullanın.

- APK özeti uyuşmazsa dosyanın kaynağını kontrol edin. Kontrolü atlamayın.
- Sertifika hatasında aynı orijinal anahtarla imzalanmış yeni bir APK alın.
- Depo sertifikası uyuşmazsa repo.der ile GitHub ortam sırlarının aynı anahtar çiftinden geldiğini kontrol edin.
- Pages 404 hatasında Pages kaynağını, repo adını, ortam kurallarını ve son deploy kaydını inceleyin.
- SHA256SUMS dosyası aktarım kontrolü içindir. Güvenin dayanağı ayrı kanaldan doğrulanan depo sertifikası ve imzalı indekstir.

## Kaynaklar

[F-Droid depo kurulumu](https://f-droid.org/docs/Setup_an_F-Droid_App_Repo/) · [F-Droid görselleri ve açıklamaları](https://f-droid.org/docs/All_About_Descriptions_Graphics_and_Screenshots/) · [GitHub Pages iş akışları](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [GitHub Actions sırları](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions)

Yayın sonrası proje kökünde, güvenilir yerel açık sertifikayla her iki indeks sürümünü ve katalogdaki APK özetlerini kontrol etmek için aşağıdaki komutta site adresini değiştirin.

```sh
python tools/check_live.py https://GITHUB_ADINIZ.github.io/Kardesim-Apps repo.der
```
