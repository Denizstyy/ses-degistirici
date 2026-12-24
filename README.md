# Ses Değiştirici

Linux ve Android için Türkçe ses değiştirici. 11 efekt (Robot, Canavar, Fısıltı, Telsiz…) ve anime karakterlerinden esinlenen 100 ses profili içerir. Tüm işlem kendi cihazında yapılır, ses hiçbir yere gönderilmez.

| | Linux | Android 10+ |
|---|---|---|
| Discord, OBS ve oyunlarda mikrofon olarak kullanma | Var | Yok (Android izin vermiyor) |
| Kaydet, dinle, paylaş | WAV dosyasıyla | Var |
| Canlı dinleme | Var | Kulaklıkla |

## Linux

Fedora, Ubuntu, Debian ya da Arch. Terminale şunu yaz:

```bash
curl -fLO https://raw.githubusercontent.com/Denizstyy/ses-degistirici/main/ses-degistirici-kur.sh && bash ses-degistirici-kur.sh
```

Başına `sudo` yazma, gerekince şifreni kendisi sorar. Sonra uygulama menüsünden **Ses Değiştirici**'yi aç. Güncellemek için aynı komutu tekrar çalıştır. Kaldırmak için: `bash ses-degistirici-kur.sh kaldir`

Discord, OBS ya da oyunda mikrofon olarak **SesDegistirici** seç. Önce **Sesimi ölç**'e basarsan karakterler senin perdene göre ayarlanır. Kullanırken pencereyi simge durumuna küçült; kapatırsan sanal mikrofon da kalkar.

Terminalden de kullanılabilir:

```bash
ses-degistirici --liste                                      # efektler, karakterler, mikrofonlar
ses-degistirici --efekt nazuna-nanakusa --ses-hz 120         # penceresiz
ses-degistirici --dosya girdi.wav cikti.wav --efekt canavar  # dosya işleme (16 bit WAV)
ses-degistirici --tarayici                                   # arayüzü tarayıcıda aç
```

Robot ya da Fısıltı Discord'da kesik geliyorsa Discord'un gürültü engellemesini kapat.

## Android

`SesDegistirici.apk` dosyasını [Releases](../../releases) sayfasından indir. Orada yoksa Actions sekmesindeki son derlemenin **Artifacts** bölümünde bulunur.

Sesini kaydet, bir ses seç, dinle ve WhatsApp, Discord gibi uygulamalarda paylaş. Kayıtlar `Müzik/SesDegistirici` klasörüne `.m4a` olarak yazılır. Uygulamanın internet izni yoktur.

APK geçici bir anahtarla imzalanır. Yeni sürümü kurarken "uygulama yüklenmedi" hatası alırsan önce eskisini kaldır.

## Geliştirme

```bash
python3 testler/test.py          # Python ve Java ses motorlarını sınar, karşılaştırır
python3 araclar/veri_uret.py     # efekt/karakter listesi değişince Android'e aktarır
gradle -p android assembleDebug  # APK
```

## Not

Karakter profilleri kulak tahminiyle seçilmiş perde ve tını ayarlarıdır. Kayıttan alınmış ya da klonlanmış ses içermez. Karakter ve dizi adları sahiplerine aittir; bu proje onlarla bağlantılı değildir.
