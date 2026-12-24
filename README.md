# Ses Değiştirici

Linux ve Android için Türkçe ses değiştirici. 11 efekt (Robot, Canavar, Fısıltı, Telsiz…) ve anime karakterlerinden esinlenen 100 ses profili içerir. Tüm işlem kendi cihazında yapılır, ses hiçbir yere gönderilmez.

| | Linux | Android 10+ |
|---|---|---|
| Discord, OBS ve oyunlarda mikrofon olarak kullanma | Var | Yok (Android izin vermiyor) |
| Kaydet, dinle, paylaş | WAV dosyasıyla | Var |
| Canlı dinleme | Var | Kulaklıkla |

## Linux

PipeWire (pipewire-pulse) ya da PulseAudio gerekir.

```bash
# Debian/Ubuntu/Mint
sudo apt install python3-numpy pulseaudio-utils
# Fedora
sudo dnf install python3-numpy pulseaudio-utils
# Arch/Manjaro
sudo pacman -S python-numpy libpulse

python3 ses_degistirici.py
```

Arayüz tarayıcıda açılır. Discord, OBS ya da oyunda mikrofon olarak **SesDegistirici** seç. Önce **Sesimi ölç**'e basarsan karakterler senin perdene göre ayarlanır.

```bash
python3 ses_degistirici.py --liste                                      # efektler, karakterler, mikrofonlar
python3 ses_degistirici.py --efekt nazuna-nanakusa --ses-hz 120         # arayüzsüz
python3 ses_degistirici.py --dosya girdi.wav cikti.wav --efekt canavar  # dosya işleme (16 bit WAV)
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
