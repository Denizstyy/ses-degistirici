#!/usr/bin/env python3
"""Ses Değiştirici - Linux için gerçek zamanlı ses değiştirici.

Mikrofonu işler ve sonucu "SesDegistirici" adlı sanal bir mikrofona verir.
PipeWire (pipewire-pulse) ve PulseAudio ile çalışır.

    python3 ses_degistirici.py                         uygulama penceresini açar
    python3 ses_degistirici.py --tarayici              arayüzü tarayıcıda açar
    python3 ses_degistirici.py --efekt robot           arayüzsüz, terminalden
    python3 ses_degistirici.py --efekt nazuna-nanakusa --ses-hz 120
    python3 ses_degistirici.py --liste                 efektleri ve mikrofonları listeler
    python3 ses_degistirici.py --dosya a.wav b.wav --efekt canavar

Gerekenler: python3, numpy, PyGObject + GTK 3, pactl/parec/pacat (pulseaudio-utils ya da libpulse)
"""
import argparse
import fcntl
import json
import math
import os
import secrets
import select
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import numpy as np
except ImportError:
    sys.exit("numpy eksik. Kurmak için:\n"
             "  Debian/Ubuntu/Mint : sudo apt install python3-numpy pulseaudio-utils\n"
             "  Fedora             : sudo dnf install python3-numpy pulseaudio-utils\n"
             "  Arch/Manjaro       : sudo pacman -S python-numpy libpulse")

HIZ = 48000          # örnekleme hızı
N = 2048             # analiz penceresi (~43 ms)
H = 512              # adım (~11 ms)
CIKIS = "ses_degistirici_cikis"
MIK = "ses_degistirici_mik"
MIK_AD = "SesDegistirici"

# --------------------------------------------------------------------------
# Ayarlar ve hazır efektler
# --------------------------------------------------------------------------
# ad: (varsayılan, en az, en çok)
SINIR = {
    "perde":     (0.0, -24, 24),   # yarım ton
    "tini":      (0.0, -12, 12),   # formant kaydırma, yarım ton
    "nefes":     (0.0, 0, 1),      # nefesli/kısık ses
    "parlak":    (0.0, -1, 1),     # koyu <-> parlak
    "metal":     (0.0, 0, 1),      # halka modülasyonu
    "bozulma":   (0.0, 0, 1),
    "yanki":     (0.0, 0, 1),
    "mekan":     (0.0, 0, 1),      # reverb
    "kazanc":    (0.0, -12, 18),   # dB
    "kapi":      (0.15, 0, 1),     # gürültü kapısı
    "taban":     (120.0, 70, 300), # kullanıcının kendi ses perdesi, Hz
}
KIPLER = ("normal", "robot", "fisilti")
VARSAYILAN = {**{k: v[0] for k, v in SINIR.items()}, "kip": "normal", "telsiz": False}
# Efekt değişince korunan, kullanıcının mikrofonuna ait ayarlar
KALICI = ("kazanc", "kapi", "taban")

EFEKTLER = {
    "normal":   ("Normal", {}),
    "kalin":    ("Kalın ses", {"perde": -4, "tini": -2}),
    "ince":     ("İnce ses", {"perde": 5, "tini": 2.5}),
    "sincap":   ("Sincap", {"perde": 11, "tini": 6}),
    "canavar":  ("Canavar", {"perde": -9, "tini": -5, "bozulma": 0.25, "mekan": 0.2}),
    "robot":    ("Robot", {"kip": "robot", "metal": 0.15}),
    "uzayli":   ("Uzaylı", {"perde": 4, "tini": -4, "metal": 0.6}),
    "telsiz":   ("Telsiz", {"telsiz": True, "bozulma": 0.45}),
    "magara":   ("Mağara", {"perde": -1, "yanki": 0.45, "mekan": 0.7}),
    "fisilti":  ("Fısıltı", {"kip": "fisilti"}),
    "hayalet":  ("Hayalet", {"kip": "fisilti", "tini": -3, "yanki": 0.5, "mekan": 0.8}),
}

# Anime karakterlerinden esinlenen ses profilleri. Kayıttan alınmış ya da
# klonlanmış ses değildir; değerler kulak tahminidir, istediğin gibi değiştir.
# ad | dizi | hedef perde (Hz) | tını | nefes | parlaklık | ek efektler
ANIME_VERI = """
Nazuna Nanakusa|Call of the Night|215|3|.28|-.1
Kou Yamori|Call of the Night|190|2|.12|0
Akira Asai|Call of the Night|235|3.5|.1|0
Naruto Uzumaki|Naruto|245|3|.15|.25
Sasuke Uchiha|Naruto|135|.5|.1|-.1
Sakura Haruno|Naruto|275|4|.05|.25
Kakashi Hatake|Naruto|115|0|.2|-.2
Hinata Hyuga|Naruto|270|4|.35|-.1
Itachi Uchiha|Naruto|105|-.5|.2|-.25
Gaara|Naruto|125|.5|.25|-.2
Jiraiya|Naruto|120|-1.5|.05|.15
Monkey D. Luffy|One Piece|255|3|.1|.35
Roronoa Zoro|One Piece|105|-1.5|.05|-.1
Nami|One Piece|255|3.5|.05|.2
Sanji|One Piece|125|-.5|.15|0
Tony Tony Chopper|One Piece|330|6.5|.05|.2
Nico Robin|One Piece|195|2|.2|-.15
Brook|One Piece|135|-1|.1|.2|mekan=.15
Son Goku|Dragon Ball|250|2.5|.1|.3
Vegeta|Dragon Ball|130|-1|.1|.15|bozulma=.06
Piccolo|Dragon Ball|95|-2.5|.05|-.15
Frieza|Dragon Ball|200|1|.15|.3
Bulma|Dragon Ball|265|3.5|.05|.3
Ichigo Kurosaki|Bleach|140|0|.08|.1
Rukia Kuchiki|Bleach|205|2.5|.08|0
Sosuke Aizen|Bleach|100|-1|.15|-.2
Orihime Inoue|Bleach|290|4.5|.15|.15
Eren Yeager|Attack on Titan|155|.5|.1|.2
Mikasa Ackerman|Attack on Titan|205|2.5|.15|-.15
Armin Arlert|Attack on Titan|225|3|.15|.05
Levi Ackerman|Attack on Titan|125|0|.15|-.1
Hange Zoe|Attack on Titan|235|2.5|.08|.25
Erwin Smith|Attack on Titan|110|-2|.05|.1
Tanjiro Kamado|Demon Slayer|165|1|.12|.1
Nezuko Kamado|Demon Slayer|300|4.5|.2|0
Zenitsu Agatsuma|Demon Slayer|195|1.5|.1|.4
Inosuke Hashibira|Demon Slayer|125|-1.5|.05|.2|bozulma=.1
Giyu Tomioka|Demon Slayer|115|-.5|.15|-.25
Shinobu Kocho|Demon Slayer|255|3.5|.35|0
Kyojuro Rengoku|Demon Slayer|140|-1|.03|.3
Muzan Kibutsuji|Demon Slayer|110|-1|.2|-.15
Yuji Itadori|Jujutsu Kaisen|150|.5|.08|.15
Megumi Fushiguro|Jujutsu Kaisen|120|0|.15|-.2
Nobara Kugisaki|Jujutsu Kaisen|235|3|.06|.2
Satoru Gojo|Jujutsu Kaisen|135|0|.15|.1
Ryomen Sukuna|Jujutsu Kaisen|90|-3|.1|-.05|bozulma=.08,mekan=.12
Izuku Midoriya|My Hero Academia|225|2.5|.15|.15
Katsuki Bakugo|My Hero Academia|145|-.5|.12|.3|bozulma=.12
Ochaco Uraraka|My Hero Academia|280|4.5|.12|.1
Shoto Todoroki|My Hero Academia|120|.5|.15|-.2
All Might|My Hero Academia|125|-3|.03|.25
Himiko Toga|My Hero Academia|295|4.5|.25|.2
Light Yagami|Death Note|125|0|.12|0
L Lawliet|Death Note|120|.5|.25|-.25
Misa Amane|Death Note|300|4.5|.08|.35
Ryuk|Death Note|85|-4|.2|0|bozulma=.12
Edward Elric|Fullmetal Alchemist|230|2.5|.1|.25
Alphonse Elric|Fullmetal Alchemist|290|4|.08|0|metal=.12,mekan=.15
Roy Mustang|Fullmetal Alchemist|110|-1|.12|-.1
Winry Rockbell|Fullmetal Alchemist|255|3.5|.06|.15
Gon Freecss|Hunter x Hunter|290|4.5|.06|.2
Killua Zoldyck|Hunter x Hunter|245|3.5|.12|.1
Kurapika|Hunter x Hunter|210|2.5|.1|0
Hisoka Morow|Hunter x Hunter|130|0|.3|.05
Lelouch Lamperouge|Code Geass|130|-.5|.1|.05
C.C.|Code Geass|210|2.5|.2|-.15
Spike Spiegel|Cowboy Bebop|105|-1.5|.18|-.1
Faye Valentine|Cowboy Bebop|205|2|.18|0
Shinji Ikari|Neon Genesis Evangelion|230|3|.2|-.05
Rei Ayanami|Neon Genesis Evangelion|215|3.5|.38|-.3
Asuka Langley|Neon Genesis Evangelion|280|4|.05|.35
Misato Katsuragi|Neon Genesis Evangelion|230|2.5|.08|.1
Usagi Tsukino|Sailor Moon|315|5|.08|.3
Edogawa Conan|Detective Conan|260|4|.08|.15
Saitama|One Punch Man|125|-.5|.1|-.15
Genos|One Punch Man|125|-.5|.06|.05|metal=.08
Tatsumaki|One Punch Man|290|5|.05|.35
Shigeo Kageyama|Mob Psycho 100|175|1.5|.25|-.3
Reigen Arataka|Mob Psycho 100|130|-.5|.08|.15
Rem|Re:Zero|270|4|.25|0
Emilia|Re:Zero|275|4|.2|.05
Subaru Natsuki|Re:Zero|155|.5|.08|.25
Megumin|KonoSuba|275|4.5|.05|.2
Aqua|KonoSuba|290|4|.05|.35
Kazuma Sato|KonoSuba|145|.5|.1|.15
Asuna Yuuki|Sword Art Online|265|3.5|.15|.1
Kirito|Sword Art Online|140|.5|.15|-.05
Zero Two|Darling in the Franxx|225|3|.28|0
Kaguya Shinomiya|Kaguya-sama|250|3.5|.12|.05
Chika Fujiwara|Kaguya-sama|320|5|.08|.25
Anya Forger|Spy x Family|350|7|.08|.15
Loid Forger|Spy x Family|115|-.5|.12|-.1
Yor Forger|Spy x Family|245|3|.25|0
Denji|Chainsaw Man|150|.5|.1|.25|bozulma=.05
Power|Chainsaw Man|245|3|.05|.35|bozulma=.05
Makima|Chainsaw Man|205|2.5|.28|-.2
Frieren|Frieren|220|3.5|.25|-.2
Fern|Frieren|225|3|.2|-.25
Marin Kitagawa|My Dress-Up Darling|255|3.5|.1|.25
Violet Evergarden|Violet Evergarden|225|3.5|.25|-.2
"""


def kisa_ad(ad):
    s = unicodedata.normalize("NFKD", ad).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in s).split())


ANIME = {}
for _satir in ANIME_VERI.strip().splitlines():
    _ad, _dizi, _hz, _tini, _nefes, _parlak, *_ek = _satir.split("|")
    ANIME[kisa_ad(_ad)] = (_ad, _dizi, float(_hz), {
        "tini": float(_tini), "nefes": float(_nefes), "parlak": float(_parlak),
        **{k: float(v) for k, v in (e.split("=") for e in (_ek[0].split(",") if _ek else []))}})


def temizle(ham, taban):
    """Dışarıdan gelen ayarları doğrular ve sınırlar."""
    ayar = dict(taban)
    for k, v in ham.items():
        if k in SINIR and isinstance(v, (int, float)) and math.isfinite(v):
            ayar[k] = float(min(max(v, SINIR[k][1]), SINIR[k][2]))
        elif k == "kip" and v in KIPLER:
            ayar[k] = v
        elif k == "telsiz":
            ayar[k] = bool(v)
    return ayar


def efekt_ayari(ad, onceki=None):
    ayar = dict(VARSAYILAN)
    if onceki:
        ayar.update({k: onceki[k] for k in KALICI})
    if ad in EFEKTLER:
        return {**ayar, **EFEKTLER[ad][1]}
    _, _, hedef, ek = ANIME[ad]
    ayar.update(ek)
    # Hedef sabit, kaydırma miktarı kullanıcının kendi sesine göre değişir.
    # Tını değerleri kalın sese göredir; zaten ince olan seste daha az kaydırılır.
    taban = ayar["taban"]
    return temizle({"perde": 12 * math.log2(hedef / taban),
                    "tini": ek["tini"] - 3 * min(max((taban - 120) / 90, 0), 1)}, ayar)


def perde_olc(x, hiz):
    """Konuşmanın ortanca perdesi (Hz); yeterli sesli bölüm yoksa None."""
    x = np.asarray(x, dtype=np.float64)
    n, bulunan = int(hiz * 0.05), []
    if len(x) < n:
        return None
    alt, ust = int(hiz / 450), int(hiz / 65)
    pen = np.hanning(n)
    boy = 2 * n
    duzelt = np.fft.irfft(np.abs(np.fft.rfft(pen, boy)) ** 2)[:ust + 1]
    esik = max(0.003, 0.3 * float(np.sqrt(np.mean(x * x))))
    for i in range(0, len(x) - n + 1, n // 2):
        c = x[i:i + n] - x[i:i + n].mean()
        if math.sqrt(float(np.mean(c * c))) < esik:
            continue
        o = np.fft.irfft(np.abs(np.fft.rfft(c * pen, boy)) ** 2)[:ust + 1]
        o = o / (o[0] + 1e-12) / (duzelt / duzelt[0])
        d = o[alt:ust]
        tepe = np.flatnonzero((d[1:-1] > d[:-2]) & (d[1:-1] >= d[2:])) + 1
        if len(tepe) and d[tepe].max() > 0.6:
            # Bir oktav aşağı yanılmamak için yeterince güçlü ilk tepeyi al
            bulunan.append(hiz / (alt + tepe[d[tepe] > 0.88 * d[tepe].max()][0]))
    return float(np.median(bulunan)) if len(bulunan) >= 12 else None


# --------------------------------------------------------------------------
# Ses işleme
# --------------------------------------------------------------------------
class Gecikme:
    """Geri beslemeli gecikme hattı. Gecikme bir bloktan kısa olamaz."""

    def __init__(self, ornek):
        self.b = np.zeros(max(int(ornek), H))
        self.i = 0

    def oku(self):
        self.ix = (self.i + np.arange(H)) % len(self.b)
        return self.b[self.ix]

    def yaz(self, x):
        self.b[self.ix] = x
        self.i = (self.i + H) % len(self.b)


class Isleyici:
    """H örneklik bloklar alır, aynı boyda işlenmiş blok döndürür.

    Perde: tepe kilitli faz vokoderi. Tını (formant) kepstral zarfla perdeden
    ayrı tutulur; böylece ses inceldiğinde kendiliğinden "sincap" olmaz.
    """

    def __init__(self, hiz=HIZ):
        self.hiz = hiz
        self.k = np.arange(N // 2 + 1)
        self.pencere = np.sqrt(0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N) / N))
        self.giris = np.zeros(N)
        self.cikis = np.zeros(N)
        self.son_faz = np.zeros(N // 2 + 1)
        self.sentez = np.zeros(N // 2 + 1)
        self.lif = int(hiz / 530)      # zarf düzgünlüğü: ~530 Hz üstü perde taşmaz
        f = self.k * hiz / N
        self.telsiz = 1 / (1 + (350 / np.maximum(f, 1)) ** 8) / (1 + (f / 3200) ** 10)
        self.f_khz = np.maximum(f, 100) / 1000
        self.nefes_f = np.clip(f / 2500, 0.1, 1)       # nefes gürültüsü tizde yoğundur
        self.rng = np.random.default_rng()
        self.t = 0
        self.kapi_k = 1.0
        self.kapi_acik = 0
        self.yanki = Gecikme(0.28 * hiz)
        self.tarak = [Gecikme(s * hiz) for s in (0.0297, 0.0371, 0.0411, 0.0437)]
        self.gecir = [Gecikme(s * hiz) for s in (0.0127, 0.0173)]

    def _kapi(self, x, esik):
        if esik <= 0:
            hedef = 1.0
        else:
            db = 20 * math.log10(math.sqrt(float(np.mean(x * x))) + 1e-9)
            sinir = -70 + 40 * esik
            if db > sinir:
                self.kapi_acik = int(0.2 * self.hiz / H)   # 200 ms açık tut
            elif self.kapi_acik:
                self.kapi_acik -= 1
            hedef = 1.0 if self.kapi_acik else 0.0
        yeni = self.kapi_k + (hedef - self.kapi_k) * (0.7 if hedef else 0.15)
        x = x * np.linspace(self.kapi_k, yeni, H)
        self.kapi_k = yeni
        return x

    def _spektrum(self, a):
        k = self.k
        X = np.fft.rfft(np.fft.fftshift(self.giris * self.pencere))
        perde, tini, kip = a["perde"], a["tini"], a["kip"]
        gen, faz = np.abs(X), np.angle(X)
        fark = faz - self.son_faz - 2 * np.pi * H / N * k
        self.son_faz = faz
        if kip != "normal" or abs(perde) > 0.01 or abs(tini) > 0.01 or a["nefes"] > 0 or a["parlak"]:
            # Zarf (ağız/boğaz rezonansı) ile kaynağı (ses telleri) ayır
            kep = np.fft.irfft(np.log(gen + 1e-7))
            kep[self.lif + 1:N - self.lif] = 0
            zarf = np.exp(np.fft.rfft(kep).real)
            duz = gen / zarf
            if kip == "robot":
                duz, faz = np.ones_like(duz), np.zeros_like(faz)
                # Sabit perdeli darbeler; perde ayarı robotta tınıya eklenir
                tini = tini + perde * 0.5
            elif kip == "fisilti":
                faz = self.rng.uniform(-np.pi, np.pi, len(k))
                duz = np.ones_like(duz)
                tini = tini + perde * 0.5
            elif abs(perde) > 0.01:
                duz, faz = self._perde(duz, faz, fark, 2 ** (perde / 12), gen)
            zarf = np.interp(k / 2 ** (tini / 12), k, zarf, right=0.0)
            enerji = float(np.sum(gen * gen))
            if a["parlak"]:
                zarf = zarf * self.f_khz ** a["parlak"]
            uyari = duz * np.exp(1j * faz)
            if a["nefes"] > 0:
                n = a["nefes"]
                gurultu = self.rng.standard_normal((2, len(k)))
                uyari = uyari * (1 - 0.5 * n) + (gurultu[0] + 1j * gurultu[1]) * self.nefes_f * n
            X = uyari * zarf
            # Efektler arasında ses yüksekliği aynı kalsın
            X *= math.sqrt(enerji / (float(np.sum(np.abs(X) ** 2)) + 1e-12))
            if kip == "fisilti":
                X *= 1.6                              # rastgele fazlar birbirini kısmen söndürür
        self.sentez = faz
        if a["telsiz"]:
            X = X * self.telsiz
        return np.fft.fftshift(np.fft.irfft(X)) * self.pencere

    def _perde(self, duz, faz, fark, r, gen):
        k = self.k
        fark -= 2 * np.pi * np.round(fark / (2 * np.pi))
        gercek = k + fark * N / (2 * np.pi * H)       # her kutunun gerçek frekansı
        c = gen[2:-2]
        tepe = 2 + np.flatnonzero((c > gen[1:-3]) & (c >= gen[3:-1]) &
                                  (c > gen[:-4]) & (c >= gen[4:]))
        yeni = np.round(tepe * r).astype(int)
        al = yeni < len(k)
        if not al.any():
            return np.zeros_like(duz), faz
        orta = (tepe[1:] + tepe[:-1]) // 2
        alt = np.concatenate(([0], orta + 1))[al]
        ust = np.concatenate((orta, [len(k) - 1]))[al]
        tepe, yeni = tepe[al], yeni[al]
        tepe_faz = self.sentez[yeni] + 2 * np.pi * H / N * gercek[tepe] * r
        # Her çıkış kutusu en yakın tepeyi, tepenin çevresini bozmadan izler
        i = np.searchsorted((yeni[1:] + yeni[:-1]) / 2, k)
        s = tepe[i] + k - yeni[i]
        gecerli = (s >= alt[i]) & (s <= ust[i])
        s = np.clip(s, 0, len(k) - 1)
        yeni_faz = tepe_faz[i] + faz[s] - faz[tepe[i]]
        return np.where(gecerli, duz[s], 0.0), np.angle(np.exp(1j * yeni_faz))

    def isle(self, x, a):
        x = np.nan_to_num(np.asarray(x, dtype=np.float64))
        x = self._kapi(x * 10 ** (a["kazanc"] / 20), a["kapi"])
        self.giris = np.concatenate((self.giris[H:], x))
        self.cikis = np.concatenate((self.cikis[H:], np.zeros(H)))
        self.cikis += self._spektrum(a) * (2 * H / N)
        y = self.cikis[:H].copy()

        t = (self.t + np.arange(H)) / self.hiz
        self.t = (self.t + H) % (self.hiz * 60)
        if a["metal"] > 0:
            m = a["metal"]
            y = y * (1 - m) + y * np.sin(2 * np.pi * 70 * t) * m * 1.4
        if a["bozulma"] > 0:
            g = 1 + 24 * a["bozulma"]
            y = np.tanh(y * g) / g ** 0.65
        # Kuyruklar kapatılınca da sönsün diye hatlar hep çalışır
        d = self.yanki.oku()
        self.yanki.yaz(y * a["yanki"] + d * 0.45)
        y = y + d * 0.8
        g, top = y * a["mekan"], 0.0
        for hat, geri in zip(self.tarak, (0.84, 0.82, 0.80, 0.78)):
            d = hat.oku()
            hat.yaz(g + d * geri)
            top = top + d * 0.16
        for hat in self.gecir:
            d = hat.oku()
            v = top + d * 0.6
            hat.yaz(v)
            top = d - v * 0.6
        y = y + top
        # Yumuşak sınırlayıcı: 0.7 altına dokunmaz, 1.0'ı geçmez
        b = np.abs(y)
        return np.where(b > 0.7, np.sign(y) * (0.7 + 0.3 * np.tanh((b - 0.7) / 0.3)), y)


# --------------------------------------------------------------------------
# PipeWire / PulseAudio
# --------------------------------------------------------------------------
class SesHatasi(Exception):
    pass


ORTAM = {**os.environ, "LC_ALL": "C.UTF-8", "LANGUAGE": ""}


def pactl(*arg):
    try:
        s = subprocess.run(["pactl", *arg], capture_output=True, text=True,
                           errors="replace", env=ORTAM, timeout=8)
    except FileNotFoundError:
        raise SesHatasi("pactl bulunamadı. pulseaudio-utils (Arch'ta libpulse) paketini kur.")
    except subprocess.TimeoutExpired:
        raise SesHatasi("Ses sunucusu yanıt vermiyor.")
    if s.returncode:
        raise SesHatasi("Ses sunucusu hatası: " + (s.stderr.strip() or "bilinmiyor"))
    return s.stdout.strip()


def arac_denetle():
    eksik = [a for a in ("pactl", "parec", "pacat") if not shutil.which(a)]
    if eksik:
        raise SesHatasi(
                 f"Eksik araç: {', '.join(eksik)}. Kurmak için:\n"
                 "  Debian/Ubuntu/Mint : sudo apt install pulseaudio-utils\n"
                 "  Fedora             : sudo dnf install pulseaudio-utils\n"
                 "  Arch/Manjaro       : sudo pacman -S libpulse")


def mikrofonlar():
    """[(ad, açıklama)] - monitörler ve kendi sanal mikrofonumuz hariç."""
    liste, ad = [], None
    for satir in pactl("list", "sources").splitlines():
        satir = satir.strip()
        if satir.startswith("Name: "):
            ad = satir[6:]
        elif satir.startswith("Description: ") and ad:
            if not ad.endswith(".monitor") and ad != MIK:
                liste.append((ad, satir[13:]))
            ad = None
    return liste


def varsayilan_mik():
    adlar = [a for a, _ in mikrofonlar()]
    if not adlar:
        raise SesHatasi("Mikrofon bulunamadı.")
    for satir in pactl("info").splitlines():
        if satir.startswith("Default Source: ") and satir[16:] in adlar:
            return satir[16:]
    return adlar[0]


class SanalMikrofon:
    def __init__(self):
        self.moduller = []

    def ac(self):
        self.artik_temizle()
        try:
            self.moduller.append(pactl(
                "load-module", "module-null-sink", f"sink_name={CIKIS}", f"rate={HIZ}",
                "channels=1", "channel_map=mono",
                f"sink_properties=device.description={MIK_AD}_Dahili"))
            self.moduller.append(pactl(
                "load-module", "module-remap-source", f"source_name={MIK}",
                f"master={CIKIS}.monitor",
                f"source_properties=device.description={MIK_AD}"))
        except SesHatasi:
            self.kapat()
            raise

    def artik_temizle(self):
        """Önceki çalışma çökmüşse geride kalan aygıtları kaldırır."""
        for satir in reversed(pactl("list", "short", "modules").splitlines()):
            if f"sink_name={CIKIS}" in satir or f"source_name={MIK}" in satir:
                self._kaldir(satir.split()[0])

    @staticmethod
    def _kaldir(no):
        try:
            pactl("unload-module", no)
        except SesHatasi:
            pass

    def kapat(self):
        while self.moduller:
            self._kaldir(self.moduller.pop())


class Motor:
    """Mikrofon -> Isleyici -> sanal mikrofon (ve istenirse kulaklık)."""

    def __init__(self):
        self.ayar = dict(VARSAYILAN)
        self.efekt = "normal"
        self.dinle = False
        self.olcum = None                           # ölçüm sürerken toplanan bloklar
        self.olcum_bilgi = ""
        self.mik = None
        self.hata = ""
        self.seviye = (0.0, 0.0)
        self.is_parcasi = None
        self.dur_olay = threading.Event()
        self.kilit = threading.RLock()

    @property
    def calisiyor(self):
        return bool(self.is_parcasi and self.is_parcasi.is_alive())

    def baslat(self):
        with self.kilit:
            if self.calisiyor:
                return
            self.hata = ""
            if self.mik not in [a for a, _ in mikrofonlar()]:
                self.mik = varsayilan_mik()
            self.dur_olay.clear()
            self.is_parcasi = threading.Thread(target=self._dongu, args=(self.mik,), daemon=True)
            self.is_parcasi.start()

    def durdur(self):
        with self.kilit:
            self.dur_olay.set()
            if self.is_parcasi:
                self.is_parcasi.join(timeout=4)
            self.seviye = (0.0, 0.0)

    def mik_sec(self, ad):
        with self.kilit:
            if ad == self.mik or ad not in [a for a, _ in mikrofonlar()]:
                return
            acikti = self.calisiyor
            self.durdur()
            self.mik = ad
            if acikti:
                self.baslat()

    def olc_baslat(self):
        if self.olcum is None:
            self.baslat()
            self.olcum_bilgi = "Dinliyorum, normal sesinle konuş…"
            self.olcum = []

    def efekt_sec(self, ad):
        self.efekt, self.ayar = ad, efekt_ayari(ad, self.ayar)

    def ayarla(self, ham):
        self.ayar = temizle(ham, self.ayar)
        if set(ham) - set(KALICI):
            self.efekt = ""                         # artık özel ayar
        elif "taban" in ham and self.efekt in ANIME:
            self.ayar = efekt_ayari(self.efekt, self.ayar)

    def _olcum_ekle(self, x):
        self.olcum.append(x)
        if len(self.olcum) * H >= 5 * HIZ:
            veri, self.olcum = np.concatenate(self.olcum), None
            threading.Thread(target=self._olcum_bitir, args=(veri,), daemon=True).start()

    def _olcum_bitir(self, veri):
        hz = perde_olc(veri, HIZ)
        if hz is None:
            self.olcum_bilgi = "Yeterince ses duyamadım. Tekrar dene ve 5 saniye boyunca konuş."
        else:
            self.ayarla({"taban": round(hz)})
            self.olcum_bilgi = f"Ses perden {round(hz)} Hz. Karakterler buna göre ayarlandı."

    @staticmethod
    def _komut(arac, aygit, ms):
        k = [arac, "--raw", "--format=float32le", f"--rate={HIZ}", "--channels=1",
             f"--latency-msec={ms}", f"--client-name={MIK_AD}"]
        return k + ([f"--device={aygit}"] if aygit else [])

    def _cal(self, aygit):
        p = subprocess.Popen(self._komut("pacat", aygit, 30) + ["--playback"],
                             stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        # Küçük ve bloklamayan boru: çıkış yavaş kalırsa gecikme birikmez, blok atlanır
        fcntl.fcntl(p.stdin, getattr(fcntl, "F_SETPIPE_SZ", 1031), 8192)
        os.set_blocking(p.stdin.fileno(), False)
        return p

    @staticmethod
    def _yaz(p, veri):
        """Blok 4096 bayttan küçük olduğundan yazma ya tamdır ya hiç."""
        try:
            os.write(p.stdin.fileno(), veri)
            return True
        except BlockingIOError:
            return True
        except OSError:
            return False

    @staticmethod
    def _bitir(p):
        if p is None:
            return
        p.terminate()
        try:
            p.wait(timeout=1)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        for b in (p.stdin, p.stdout, p.stderr):
            if b:
                try:
                    b.close()
                except OSError:
                    pass

    def _dongu(self, mik):
        kayit = cikis = kulak = None
        try:
            kayit = subprocess.Popen(self._komut("parec", mik, 10), bufsize=0,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            cikis = self._cal(CIKIS)
            isleyici, tampon, boy = Isleyici(), b"", H * 4
            son = time.monotonic()
            while not self.dur_olay.is_set():
                hazir, _, _ = select.select([kayit.stdout], [], [], 0.25)
                if not hazir:
                    if time.monotonic() - son > 5:
                        self.hata = "Mikrofondan ses gelmiyor. Başka bir mikrofon seçmeyi dene."
                        self.seviye = (0.0, 0.0)
                    continue
                parca = os.read(kayit.stdout.fileno(), 65536)
                if not parca:
                    ayrinti = kayit.stderr.read().decode(errors="replace").strip()
                    raise SesHatasi("Mikrofon bağlantısı koptu. " + ayrinti)
                if time.monotonic() - son > 5:
                    self.hata = ""
                son = time.monotonic()
                tampon += parca
                while len(tampon) >= boy:
                    x = np.frombuffer(tampon[:boy], "<f4")
                    tampon = tampon[boy:]
                    if self.olcum is not None:
                        self._olcum_ekle(x)
                    y = isleyici.isle(x, self.ayar)
                    veri = y.astype("<f4").tobytes()
                    if not self._yaz(cikis, veri):
                        raise SesHatasi("Sanal mikrofon bağlantısı koptu.")
                    if self.dinle and kulak is None:
                        kulak = self._cal(None)
                    elif not self.dinle and kulak is not None:
                        self._bitir(kulak)
                        kulak = None
                    if kulak and not self._yaz(kulak, veri):
                        self._bitir(kulak)
                        kulak, self.dinle = None, False
                        self.hata = "Kulaklık çıkışı açılamadı."
                    self.seviye = (max(float(np.abs(x).max()), self.seviye[0] * 0.85),
                                   max(float(np.abs(y).max()), self.seviye[1] * 0.85))
        except (SesHatasi, OSError) as e:
            self.hata = str(e)
        except Exception as e:                      # ses iş parçacığı sessizce ölmesin
            self.hata = f"Beklenmeyen hata: {e!r}"
        finally:
            if self.hata:
                print("Ses hatası:", self.hata, file=sys.stderr, flush=True)
            for p in (kayit, cikis, kulak):
                self._bitir(p)
            self.seviye = (0.0, 0.0)
            if self.olcum is not None:
                self.olcum, self.olcum_bilgi = None, ""


# --------------------------------------------------------------------------
# --tarayici arayüzü (yalnızca 127.0.0.1 üzerinde)
# --------------------------------------------------------------------------
SAYFA = r"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ses Değiştirici</title>
<style>
:root{--zemin:#17211f;--yuzey:#20302c;--cizgi:#38504a;--yazi:#eef3ec;--soluk:#a3b8b0;--vurgu:#ffb84d;--koyu:#241a08;--hata:#ff9a85}
*{box-sizing:border-box}
body{margin:0;background:var(--zemin);color:var(--yazi);font:16px/1.45 Ubuntu,Cantarell,"Noto Sans",system-ui,sans-serif}
main{max-width:860px;margin:auto;padding:28px 20px 40px}
header{display:flex;gap:20px;align-items:center;justify-content:space-between;flex-wrap:wrap}
h1{font-size:28px;margin:0;letter-spacing:-.02em}
h2{font-size:16px;margin:32px 0 12px;font-weight:600}
#durum{color:var(--soluk);margin:2px 0 0}
button,select{font:inherit;color:inherit;background:var(--yuzey);border:1px solid var(--cizgi);border-radius:8px;padding:11px 14px;cursor:pointer}
button:hover,select:hover{border-color:var(--soluk)}
:focus-visible{outline:2px solid var(--vurgu);outline-offset:2px}
#ac{font-weight:700;min-width:130px;background:var(--vurgu);border-color:var(--vurgu);color:var(--koyu)}
#ac.acik{background:transparent;color:var(--vurgu)}
#hata{color:var(--hata);margin:16px 0 0}#hata:empty{display:none}
.metre{display:grid;grid-template-columns:60px 1fr;gap:8px 12px;align-items:center;margin:24px 0;color:var(--soluk);font-size:14px}
.metre div{height:10px;background:var(--yuzey);border-radius:5px;overflow:hidden}
.metre i{display:block;height:100%;background:var(--vurgu);transform-origin:left;transform:scaleX(0);transition:transform .1s linear}
.girdi{display:flex;gap:12px 24px;flex-wrap:wrap;align-items:center}
.girdi select{flex:1 1 280px;min-width:0;max-width:100%}
label.kutu{display:flex;gap:9px;align-items:center;cursor:pointer}
input{accent-color:var(--vurgu)}input[type=checkbox]{width:18px;height:18px}
#efektler{display:grid;grid-template-columns:repeat(auto-fill,minmax(124px,1fr));gap:8px}
#efektler button[aria-pressed=true]{background:var(--vurgu);border-color:var(--vurgu);color:var(--koyu);font-weight:700}
#ayarlar{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px 36px}
.ayar{display:grid;grid-template-columns:1fr auto;gap:4px}
.ayar input{grid-column:1/-1;width:100%;margin:0;height:24px}
.ayar output{color:var(--soluk);font-variant-numeric:tabular-nums}
.bas{display:flex;gap:12px 20px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin:32px 0 12px}.bas h2{margin:0}
#ara{font:inherit;color:inherit;background:var(--yuzey);border:1px solid var(--cizgi);border-radius:8px;padding:9px 12px;flex:0 1 280px;min-width:0}#ara::placeholder{color:var(--soluk)}
#anime{display:grid;grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:8px;max-height:372px;overflow:auto;padding:3px}
#anime button{text-align:left;padding:9px 12px}#anime small{display:block;color:var(--soluk);font-size:13px}
#anime button[aria-pressed=true]{background:var(--vurgu);border-color:var(--vurgu);color:var(--koyu)}#anime button[aria-pressed=true] small{color:inherit}
[hidden]{display:none!important}.not{color:var(--soluk);margin:10px 0 0}
#taban{display:grid;grid-template-columns:1fr auto;gap:12px 20px;align-items:end;margin-bottom:14px}
footer{margin-top:32px;padding-top:18px;border-top:1px solid var(--cizgi);display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap;color:var(--soluk)}
footer p{margin:0;max-width:56ch}b{color:var(--yazi)}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style></head><body><main>
<header><div><h1>Ses Değiştirici</h1><p id="durum" role="status">Bağlanıyor…</p></div><button id="ac">Başlat</button></header>
<p id="hata" role="alert"></p>
<div class="metre"><span>Giriş</span><div><i id="g"></i></div><span>Çıkış</span><div><i id="c"></i></div></div>
<div class="girdi"><select id="mik" aria-label="Mikrofon"></select>
<label class="kutu"><input type="checkbox" id="dinle">Kendimi duy (kulaklık tak)</label></div>
<h2>Efekt</h2><div id="efektler"></div>
<div class="bas"><h2>Anime karakterleri</h2><input id="ara" type="search" placeholder="Karakter ya da dizi ara" aria-label="Karakter ya da dizi ara"></div>
<div id="taban"><button id="olc">Sesimi ölç</button></div>
<div id="anime"></div><p class="not" id="yok" hidden>Eşleşen karakter yok.</p>
<p class="not" id="olcum" role="status">Önce sesini ölç: karakterler senin perdene göre ayarlanır.</p>
<h2>İnce ayar</h2><div id="ayarlar"></div>
<footer><p>Discord, OBS ya da oyunda mikrofon olarak <b>SesDegistirici</b> seç.</p><button id="kapat">Programı kapat</button></footer>
</main><script>
const ANAHTAR="__ANAHTAR__",ANIME=__ANIME__,$=i=>document.getElementById(i);
const yt=v=>(v>0?"+":"")+Math.round(v*10)/10+" yarım ton",yz=v=>"%"+Math.round(v*100);
const AYAR=[["taban","Senin ses perden",70,300,1,v=>v+" Hz"],["perde","Perde",-24,24,.5,yt],["tini","Tını (ses rengi)",-12,12,.5,yt],["nefes","Nefes",0,1,.05,yz],["parlak","Parlaklık",-1,1,.05,v=>(v>0?"+":"")+yz(v).replace("%-","-%")],["metal","Metalik",0,1,.05,yz],["bozulma","Bozulma",0,1,.05,yz],["yanki","Yankı",0,1,.05,yz],["mekan","Mekân",0,1,.05,yz],["kazanc","Mikrofon kazancı",-12,18,1,v=>(v>0?"+":"")+v+" dB"],["kapi","Gürültü kapısı",0,1,.05,v=>v?yz(v):"Kapalı"]];
let D=null,bitti=false,mikImza="",bekle=null,gidecek={};
async function iste(veri){
  const r=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Anahtar":ANAHTAR},body:JSON.stringify(veri||{})});
  if(!r.ok)throw Error(r.status);ciz(await r.json());
}
const yolla=v=>iste(v).catch(koptu);
function koptu(){if(!bitti){$("durum").textContent="Programla bağlantı kesildi. Terminalden yeniden başlat.";$("g").style.transform=$("c").style.transform="scaleX(0)"}}
for(const [k,ad,a,u,s,f] of AYAR){
  const l=document.createElement("label");l.className="ayar";
  l.innerHTML=`<span>${ad}</span><output></output><input type="range" min="${a}" max="${u}" step="${s}">`;
  const i=l.querySelector("input");i.id="a_"+k;
  i.oninput=()=>{l.querySelector("output").textContent=f(+i.value);gidecek[k]=+i.value;
    bekle??=setTimeout(()=>{const v=gidecek;gidecek={};bekle=null;yolla({ayar:v})},50)};
  k==="taban"?$("taban").prepend(l):$("ayarlar").append(l);
}
const sade=s=>s.toLocaleLowerCase("tr").replaceAll("ı","i").normalize("NFKD").replace(/[\u0300-\u036f]/g,"");
for(const [k,ad,dizi] of ANIME){
  const b=document.createElement("button"),s=document.createElement("small");
  s.textContent=dizi;b.append(ad,s);b.dataset.k=k;b.dataset.ara=sade(ad+" "+dizi);b.onclick=()=>yolla({efekt:k});$("anime").append(b);
}
$("ara").oninput=()=>{const q=sade($("ara").value).trim().split(/\s+/);let n=0;
  for(const b of $("anime").children){b.hidden=!q.every(x=>b.dataset.ara.includes(x));n+=!b.hidden}$("yok").hidden=n>0};
$("olc").onclick=()=>yolla({olc:true});
function ciz(d){
  D=d;
  $("durum").textContent=d.calisiyor?"Açık: sanal mikrofona ses gidiyor":"Kapalı: sanal mikrofon sessiz";
  $("ac").textContent=d.calisiyor?"Durdur":"Başlat";$("ac").className=d.calisiyor?"acik":"";
  $("hata").textContent=d.hata;$("dinle").checked=d.dinle;
  const m=v=>v<=0?0:Math.max(0,Math.min(1,1+20*Math.log10(v)/60));
  $("g").style.transform=`scaleX(${m(d.seviye[0])})`;$("c").style.transform=`scaleX(${m(d.seviye[1])})`;
  if(!$("efektler").children.length)for(const [k,ad] of d.efektler){
    const b=document.createElement("button");b.textContent=ad;b.dataset.k=k;b.onclick=()=>yolla({efekt:k});$("efektler").append(b)}
  for(const b of [...$("efektler").children,...$("anime").children])b.setAttribute("aria-pressed",b.dataset.k===d.efekt);
  $("olc").disabled=d.olcuyor;$("olc").textContent=d.olcuyor?"Dinliyor…":"Sesimi ölç";
  if(d.olcum_bilgi&&$("olcum").textContent!==d.olcum_bilgi)$("olcum").textContent=d.olcum_bilgi;
  const im=JSON.stringify(d.mikrofonlar);
  if(im!==mikImza){mikImza=im;$("mik").replaceChildren(...d.mikrofonlar.map(([a,b])=>new Option(b,a)))}
  if(document.activeElement!==$("mik"))$("mik").value=d.mik;
  if(bekle===null)for(const [k,,,,,f] of AYAR){const i=$("a_"+k);
    if(!i.matches(":active")){i.value=d.ayar[k];i.previousElementSibling.textContent=f(d.ayar[k])}}
}
$("ac").onclick=()=>yolla({calis:!D?.calisiyor});
$("dinle").onchange=e=>yolla({dinle:e.target.checked});
$("mik").onchange=e=>{e.target.blur();yolla({mik:e.target.value})};
$("kapat").onclick=async()=>{bitti=true;try{await iste({kapat:true})}catch{}$("durum").textContent="Program kapandı. Bu sekmeyi kapatabilirsin.";document.querySelectorAll("button,input,select").forEach(e=>e.disabled=true)};
(async function dongu(){if(bitti)return;try{await iste()}catch{koptu()}setTimeout(dongu,document.hidden?1500:120)})();
</script></body></html>"""


def sunucu_kur(motor, port, kapat):
    anahtar = secrets.token_urlsafe(24)
    onbellek = {"t": 0.0, "liste": []}

    def mik_listesi():
        if time.monotonic() - onbellek["t"] > 3:
            onbellek["t"] = time.monotonic()
            try:
                onbellek["liste"] = mikrofonlar()
            except SesHatasi as e:
                motor.hata = str(e)
        return onbellek["liste"]

    def uygula(v):
        if isinstance(v.get("efekt"), str) and (v["efekt"] in EFEKTLER or v["efekt"] in ANIME):
            motor.efekt_sec(v["efekt"])
        if isinstance(v.get("ayar"), dict):
            motor.ayarla(v["ayar"])
        if "dinle" in v:
            motor.dinle = bool(v["dinle"])
        try:
            if isinstance(v.get("mik"), str):
                motor.mik_sec(v["mik"])
            if v.get("olc"):
                motor.olc_baslat()
            if "calis" in v:
                motor.baslat() if v["calis"] else motor.durdur()
        except SesHatasi as e:
            motor.hata = str(e)

    class Istek(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _yolla(self, kod, tur, veri):
            self.send_response(kod)
            self.send_header("Content-Type", tur + "; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(veri)

        def _yerel(self):
            """Başka sitelerin (DNS rebinding dahil) mikrofona erişmesini önler."""
            p = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{p}", f"localhost:{p}")

        def do_GET(self):
            if not self._yerel():
                return self._yolla(403, "text/plain", b"")
            if self.path != "/":
                return self._yolla(404, "text/plain", b"")
            self._yolla(200, "text/html", SAYFA.replace("__ANAHTAR__", anahtar).replace(
                "__ANIME__", json.dumps([(k, a[0], a[1]) for k, a in ANIME.items()])).encode())

        def do_POST(self):
            if not self._yerel() or not secrets.compare_digest(
                    self.headers.get("X-Anahtar", "").encode(), anahtar.encode()):
                return self._yolla(403, "text/plain", b"")
            try:
                boy = int(self.headers.get("Content-Length", 0))
                v = json.loads(self.rfile.read(boy)) if 0 < boy < 10000 else {}
                if not isinstance(v, dict):
                    raise ValueError
            except ValueError:
                return self._yolla(400, "text/plain", b"")
            uygula(v)
            self._yolla(200, "application/json", json.dumps({
                "calisiyor": motor.calisiyor, "hata": motor.hata, "dinle": motor.dinle,
                "seviye": motor.seviye, "ayar": motor.ayar, "efekt": motor.efekt,
                "olcuyor": motor.olcum is not None, "olcum_bilgi": motor.olcum_bilgi,
                "mik": motor.mik, "mikrofonlar": mik_listesi(),
                "efektler": [(k, e[0]) for k, e in EFEKTLER.items()]}).encode())
            if v.get("kapat"):
                kapat.set()

    class Sunucu(ThreadingHTTPServer):
        daemon_threads = True

    return Sunucu(("127.0.0.1", port), Istek)


# --------------------------------------------------------------------------
# Uygulama penceresi
# --------------------------------------------------------------------------
UYGULAMA = "ses-degistirici"
AYAR_ADLARI = (
    ("perde", "Perde", 0.5, "yarım ton"), ("tini", "Tını (ses rengi)", 0.5, "yarım ton"),
    ("nefes", "Nefes", 0.05, "%"), ("parlak", "Parlaklık", 0.05, "%"),
    ("metal", "Metalik", 0.05, "%"), ("bozulma", "Bozulma", 0.05, "%"),
    ("yanki", "Yankı", 0.05, "%"), ("mekan", "Mekân", 0.05, "%"),
    ("kazanc", "Mikrofon kazancı", 1, "dB"), ("kapi", "Gürültü kapısı", 0.05, "%"),
)


def gtk_yukle():
    """(Gtk, GLib) ya da kurulu değilse None."""
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import GLib, Gtk
    except (ImportError, ValueError):
        return None
    GLib.set_prgname(UYGULAMA)                      # pencere, menüdeki simgeyle eşleşsin
    GLib.set_application_name("Ses Değiştirici")
    return (Gtk, GLib) if Gtk.init_check(None)[0] else None


def arama_sadesi(s):
    s = unicodedata.normalize("NFKD", s.replace("İ", "i").replace("I", "i").lower().replace("ı", "i"))
    return "".join(c for c in s if not unicodedata.combining(c))


class Pencere:
    """Uygulamanın kendi penceresi; sistem temasını kullanır."""

    def __init__(self, kit, motor, kapat, one_getir):
        self.Gtk, self.GLib = kit
        self.motor, self.kapat, self.one_getir = motor, kapat, one_getir
        self.yenileniyor = False                    # programın kendi değişiklikleri olay sayılmasın
        self.efekt_dugme, self.kaydirici = {}, {}
        self.mikler, self.yeni_mikler = [], None
        Gtk = self.Gtk

        self.p = Gtk.Window(title="Ses Değiştirici")
        self.p.set_default_size(880, 820)
        try:
            self.p.set_icon_from_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "simge.svg"))
        except self.GLib.Error:
            pass                                    # simge yoksa ya da SVG okunamıyorsa
        self.p.connect("destroy", lambda *_: kapat.set())
        self.baslik = Gtk.HeaderBar(title="Ses Değiştirici", show_close_button=True)
        self.ac = Gtk.Button(label="Durdur")
        self.ac.connect("clicked", lambda *_: self.arka(
            motor.durdur if motor.calisiyor else motor.baslat))
        self.baslik.pack_start(self.ac)
        self.p.set_titlebar(self.baslik)

        dis = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.p.add(dis)
        dis.pack_start(self._ust(), False, False, 0)
        dis.pack_start(Gtk.Separator(), False, False, 0)
        kaydir = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        dis.pack_start(kaydir, True, True, 0)
        ic = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=18)
        kaydir.add(ic)

        ic.add(self._yazi("Efekt", True))
        ic.add(self._dugmeler([(k, ad, "") for k, (ad, _) in EFEKTLER.items()]))
        satir = Gtk.Box(spacing=12, margin_top=14)
        satir.pack_start(self._yazi("Anime karakterleri", True), True, True, 0)
        self.ara = Gtk.SearchEntry(placeholder_text="Karakter ya da dizi ara", width_chars=26)
        satir.pack_end(self.ara, False, False, 0)
        ic.add(satir)
        satir = Gtk.Box(spacing=12)
        satir.pack_start(self._yazi("Senin ses perden"), False, False, 0)
        satir.pack_start(self._kaydirici("taban", 1, "Hz"), True, True, 0)
        self.olc = Gtk.Button(label="Sesimi ölç", valign=Gtk.Align.CENTER)
        self.olc.connect("clicked", lambda *_: self.arka(motor.olc_baslat))
        satir.pack_end(self.olc, False, False, 0)
        ic.add(satir)
        self.olcum = self._yazi("Önce sesini ölç: karakterler senin perdene göre ayarlanır.")
        ic.add(self.olcum)
        karakterler = self._dugmeler([(k, v[0], v[1]) for k, v in ANIME.items()])
        ic.add(karakterler)
        self.yok = self._yazi("Eşleşen karakter yok.")
        self.yok.set_no_show_all(True)
        ic.add(self.yok)
        self.ara.connect("search-changed", self._ara, karakterler)

        ic.add(self._yazi("İnce ayar", True, 14))
        izgara = Gtk.Grid(column_spacing=28, row_spacing=6, column_homogeneous=True)
        for i, (k, ad, adim, birim) in enumerate(AYAR_ADLARI):
            kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            kutu.add(self._yazi(ad))
            kutu.add(self._kaydirici(k, adim, birim))
            izgara.attach(kutu, i % 2, i // 2, 1, 1)
        ic.add(izgara)

        self.p.show_all()
        self.yenile()
        self.GLib.timeout_add(100, self._bak)
        threading.Thread(target=self._mik_izle, daemon=True).start()

    # -- parçalar
    def _yazi(self, metin, baslik=False, ust=0):
        y = self.Gtk.Label(xalign=0, margin_top=ust, wrap=True)
        y.set_markup(f"<b><big>{metin}</big></b>") if baslik else y.set_text(metin)
        return y

    def _ust(self):
        Gtk = self.Gtk
        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=18)
        self.hata = Gtk.InfoBar(message_type=Gtk.MessageType.ERROR, no_show_all=True)
        self.hata_yazi = Gtk.Label(xalign=0, wrap=True, visible=True)
        self.hata.get_content_area().add(self.hata_yazi)
        kutu.add(self.hata)
        izgara = Gtk.Grid(column_spacing=12, row_spacing=8)
        self.metre = []
        for i, ad in enumerate(("Giriş", "Çıkış")):
            m = Gtk.ProgressBar(hexpand=True, valign=Gtk.Align.CENTER)
            m.get_accessible().set_name(ad)
            izgara.attach(self._yazi(ad), 0, i, 1, 1)
            izgara.attach(m, 1, i, 1, 1)
            self.metre.append(m)
        kutu.add(izgara)
        satir = Gtk.Box(spacing=12)
        satir.pack_start(self._yazi("Mikrofon"), False, False, 0)
        self.mik = Gtk.ComboBoxText()
        for h in self.mik.get_cells():
            h.set_property("ellipsize", 3)          # Pango.EllipsizeMode.END
        self.mik.connect("changed", self._mik_sec)
        satir.pack_start(self.mik, True, True, 0)
        self.dinle = Gtk.CheckButton(label="Kendimi duy (kulaklık tak)")
        self.dinle.connect("toggled", self._dinle)
        satir.pack_end(self.dinle, False, False, 0)
        kutu.add(satir)
        kutu.add(self._yazi("Discord, OBS ya da oyunda mikrofon olarak SesDegistirici seç. "
                            "Kullanırken bu pencereyi kapatma, küçült."))
        return kutu

    def _dugmeler(self, liste):
        Gtk = self.Gtk
        kutu = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=4,
                           row_spacing=4, min_children_per_line=2, max_children_per_line=6)
        for k, ad, alt in liste:
            y = Gtk.Label(xalign=0 if alt else 0.5, ellipsize=3)
            kacis = self.GLib.markup_escape_text
            y.set_markup(kacis(ad) + (f"\n<small>{kacis(alt)}</small>" if alt else ""))
            d = Gtk.ToggleButton(width_request=125 if alt else 100)
            d.add(y)
            d.connect("toggled", self._sec, k)
            self.efekt_dugme[k] = d
            c = Gtk.FlowBoxChild(can_focus=False)
            c.aranan = arama_sadesi(ad + " " + alt)
            c.add(d)
            kutu.add(c)
        return kutu

    def _kaydirici(self, k, adim, birim):
        carpan = 100 if birim == "%" else 1
        _, en_az, en_cok = SINIR[k]
        s = self.Gtk.Scale.new_with_range(self.Gtk.Orientation.HORIZONTAL, en_az, en_cok, adim)
        s.set_value_pos(self.Gtk.PositionType.RIGHT)
        s.connect("format-value", lambda _, v: f"%{v * carpan:.0f}".replace("%-", "-%") if birim == "%"
                  else f"{round(v, 1):g} {birim}")
        s.connect("value-changed", self._ayar, k)
        self.kaydirici[k] = s
        return s

    # -- olaylar
    def arka(self, is_, *arg):
        """Bekletebilen ses işlerini pencereyi dondurmadan yapar."""
        def yap():
            try:
                is_(*arg)
            except SesHatasi as e:
                self.motor.hata = str(e)
        threading.Thread(target=yap, daemon=True).start()

    def _sec(self, _, k):
        if not self.yenileniyor:
            self.motor.efekt_sec(k)
            self.yenile()

    def _ayar(self, s, k):
        if not self.yenileniyor:
            self.motor.ayarla({k: s.get_value()})
            self.yenile()

    def _dinle(self, d):
        if not self.yenileniyor:
            self.motor.dinle = d.get_active()

    def _mik_sec(self, c):
        if not self.yenileniyor and c.get_active_id():
            self.arka(self.motor.mik_sec, c.get_active_id())

    def _ara(self, giris, kutu):
        kelimeler, say = arama_sadesi(giris.get_text()).split(), 0
        for c in kutu.get_children():
            uygun = all(x in c.aranan for x in kelimeler)
            c.set_visible(uygun)
            say += uygun
        self.yok.set_visible(not say)

    def _mik_izle(self):
        while not self.kapat.is_set():
            try:
                self.yeni_mikler = mikrofonlar()
            except SesHatasi as e:
                self.motor.hata = str(e)
            self.kapat.wait(3)

    # -- ekranı güncelle
    def yenile(self):
        self.yenileniyor = True
        m = self.motor
        for k, d in self.efekt_dugme.items():
            if d.get_active() != (k == m.efekt):
                d.set_active(k == m.efekt)
        for k, s in self.kaydirici.items():
            if abs(s.get_value() - m.ayar[k]) > 1e-6:
                s.set_value(m.ayar[k])
        self.yenileniyor = False

    def _bak(self):
        if self.kapat.is_set():
            self.Gtk.main_quit()
            return False
        if self.one_getir.is_set():
            self.one_getir.clear()
            self.p.present()
        m = self.motor
        self.baslik.set_subtitle("Açık: sanal mikrofona ses gidiyor" if m.calisiyor
                                 else "Kapalı: sanal mikrofon sessiz")
        self.ac.set_label("Durdur" if m.calisiyor else "Başlat")
        for cubuk, v in zip(self.metre, m.seviye):
            cubuk.set_fraction(min(max(1 + math.log10(v) / 3, 0), 1) if v > 0 else 0)
        self.hata_yazi.set_text(m.hata)
        self.hata.set_visible(bool(m.hata))
        self.olc.set_sensitive(m.olcum is None)
        if m.olcum_bilgi:
            self.olcum.set_text(m.olcum_bilgi)
        self.yenile()
        self.yenileniyor = True
        self.dinle.set_active(m.dinle)
        if self.yeni_mikler is not None and self.yeni_mikler != self.mikler:
            self.mikler = self.yeni_mikler
            self.mik.remove_all()
            for ad, aciklama in self.mikler:
                self.mik.append(ad, aciklama)
        if self.mik.get_active_id() != m.mik and not self.mik.get_property("popup-shown"):
            self.mik.set_active_id(m.mik)
        self.yenileniyor = False
        return True


def eski_kopyalar():
    """Bu kullanıcının çalışan diğer Ses Değiştirici süreçleri."""
    bulunan = []
    for no in filter(str.isdigit, os.listdir("/proc")):
        try:
            if int(no) == os.getpid() or os.stat(f"/proc/{no}").st_uid != os.getuid():
                continue
            with open(f"/proc/{no}/cmdline", "rb") as f:
                arg = f.read().split(b"\0")
        except OSError:
            continue
        if b"python" in os.path.basename(arg[0]) and \
                any(os.path.basename(x) == b"ses_degistirici.py" for x in arg[1:3]):
            bulunan.append(int(no))
    return bulunan


def kilit_al(pencereli):
    """Aynı anda tek kopya çalışır.

    Pencere zaten açıksa onu öne getirip None döner. Penceresiz ya da eski
    sürümden kalan bir kopya varsa onu kapatıp yerine geçer.
    """
    yol = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~"),
                       ".ses_degistirici.lock")
    kilit = open(yol, "a+")
    for deneme in range(60):
        try:
            fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            pass
        if not pencereli:
            raise SesHatasi("Ses Değiştirici zaten çalışıyor.")
        if deneme == 0:
            kilit.seek(0)
            no, _, tur = kilit.read().strip().partition(" ")
            if tur == "pencere" and no.isdigit():
                print("Zaten açık, pencere öne getiriliyor.", file=sys.stderr)
                os.kill(int(no), signal.SIGUSR2)
                return None
        if deneme in (0, 40):
            for no in eski_kopyalar():
                print("Eski kopya kapatılıyor:", no, file=sys.stderr)
                try:
                    os.kill(no, signal.SIGTERM if deneme == 0 else signal.SIGKILL)
                except OSError:
                    pass
        time.sleep(0.15)
    else:
        raise SesHatasi("Başka bir Ses Değiştirici açık ve kapanmıyor. Bilgisayarı yeniden başlatmayı dene.")
    kilit.truncate(0)
    kilit.write(f"{os.getpid()} {'pencere' if pencereli else 'diger'}")
    kilit.flush()
    return kilit


def gunluk_ac():
    """Menüden açılınca çıktı kaybolmasın: gunluk.txt'ye yazılır."""
    if sys.stderr is not None and sys.stderr.isatty():
        return
    try:
        yer = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), UYGULAMA)
        os.makedirs(yer, exist_ok=True)
        yol = os.path.join(yer, "gunluk.txt")
        eski = os.path.exists(yol) and os.path.getsize(yol) > 200_000
        f = open(yol, "w" if eski else "a", buffering=1, encoding="utf-8")
        os.dup2(f.fileno(), 1)
        os.dup2(f.fileno(), 2)
        print(time.strftime("\n== %Y-%m-%d %H:%M:%S"), sys.version.split()[0], flush=True)
    except OSError:
        pass


def hata_goster(mesaj, kit=None):
    """Menüden açılınca terminal olmadığından hatayı ekranda da gösterir."""
    print("Hata:", mesaj, file=sys.stderr)
    if os.isatty(2):
        return
    if kit:
        d = kit[0].MessageDialog(text="Ses Değiştirici açılamadı", secondary_text=mesaj,
                                 message_type=kit[0].MessageType.ERROR, buttons=kit[0].ButtonsType.CLOSE)
        d.run()
        d.destroy()
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", "-i", UYGULAMA, "Ses Değiştirici açılamadı", mesaj], check=False)


# --------------------------------------------------------------------------
def dosya_isle(giris, cikis, efekt, taban):
    try:
        with wave.open(giris, "rb") as w:
            if w.getsampwidth() != 2:
                sys.exit("Yalnızca 16 bit WAV. Çevirmek için: ffmpeg -i girdi -c:a pcm_s16le girdi.wav")
            hiz, kanal = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, kanal).mean(1) / 32768
    except (OSError, wave.Error, EOFError) as e:
        sys.exit(f"{giris} okunamadı: {e}")
    taban = taban or perde_olc(x, hiz) or VARSAYILAN["taban"]
    ayar = efekt_ayari(efekt, temizle({"kapi": 0.0, "taban": taban}, VARSAYILAN))
    kuyruk = hiz if ayar["yanki"] or ayar["mekan"] else 0
    gecik = N - H                                   # işleyicinin gecikmesi, baştan kırpılır
    x = np.concatenate((x, np.zeros(kuyruk)))
    boy = len(x)
    x = np.concatenate((x, np.zeros(gecik + H)))
    p = Isleyici(hiz)
    y = np.concatenate([p.isle(x[i:i + H], ayar) for i in range(0, len(x) - H + 1, H)])
    y = y[gecik:gecik + boy]
    with wave.open(cikis, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hiz)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print(f"Yazıldı: {cikis}")


def main():
    ap = argparse.ArgumentParser(description="Linux için gerçek zamanlı ses değiştirici")
    ap.add_argument("--efekt", metavar="AD", help="arayüz açmadan bu efekt ya da karakterle başlat (--liste)")
    ap.add_argument("--ses-hz", type=float, metavar="HZ", help="kendi ses perden, 70-300 (arayüzde ölçülür)")
    ap.add_argument("--mikrofon", help="kullanılacak mikrofonun adı (--liste ile bak)")
    ap.add_argument("--dinle", action="store_true", help="kendini kulaklıktan duy")
    ap.add_argument("--dosya", nargs=2, metavar=("GİRDİ", "ÇIKTI"), help="16 bit WAV dosyası işle")
    ap.add_argument("--liste", action="store_true", help="efektleri ve mikrofonları göster")
    ap.add_argument("--port", type=int, default=0, help="arayüz portu (varsayılan: boş bir port)")
    ap.add_argument("--tarayici", action="store_true", help="pencere yerine tarayıcı sekmesi aç")
    a = ap.parse_args()
    if a.efekt and a.efekt not in EFEKTLER and a.efekt not in ANIME:
        ap.error(f"efekt yok: {a.efekt} (--liste ile bak)")

    if a.dosya:
        return dosya_isle(*a.dosya, a.efekt or "normal", a.ses_hz)
    if a.liste:
        print("Efektler:")
        for k, (ad, _) in EFEKTLER.items():
            print(f"  {k:10} {ad}")
        print("Anime karakterleri:")
        for k, v in ANIME.items():
            print(f"  {k:22} {v[0]} ({v[1]})")

    pencereli = not (a.efekt or a.liste or a.tarayici)
    if pencereli:
        gunluk_ac()
    kit = gtk_yukle() if pencereli else None
    kapat, one_getir = threading.Event(), threading.Event()
    sanal, motor = SanalMikrofon(), Motor()
    try:
        if pencereli and not kit:
            raise SesHatasi("Pencere için GTK gerekli. Kurmak için:\n"
                            "  Debian/Ubuntu/Mint : sudo apt install python3-gi gir1.2-gtk-3.0\n"
                            "  Fedora             : sudo dnf install python3-gobject gtk3\n"
                            "  Arch/Manjaro       : sudo pacman -S python-gobject gtk3\n"
                            "Ya da --tarayici ile aç.")
        arac_denetle()
        if a.liste:
            print("Mikrofonlar:")
            for ad, aciklama in mikrofonlar():
                print(f"  {ad}\n      {aciklama}")
            return 0
        if a.mikrofon and a.mikrofon not in [m for m, _ in mikrofonlar()]:
            raise SesHatasi(f"Mikrofon yok: {a.mikrofon} (--liste ile bak)")
        motor.mik, motor.dinle = a.mikrofon or varsayilan_mik(), a.dinle
    except SesHatasi as e:
        hata_goster(str(e), kit)
        return 1

    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: kapat.set())
    signal.signal(signal.SIGUSR2, lambda *_: one_getir.set())
    try:
        kilit = kilit_al(pencereli)
    except SesHatasi as e:
        hata_goster(str(e), kit)
        return 1
    if kilit is None:                               # açık pencere öne getirildi
        return 0

    sunucu = None
    try:
        sanal.ac()
        if a.ses_hz:
            motor.ayarla({"taban": a.ses_hz})
        if a.efekt:
            motor.efekt_sec(a.efekt)
        motor.baslat()
        print(f"Sanal mikrofon hazır: {MIK_AD}\nDiscord/OBS/oyunda mikrofon olarak bunu seç. "
              "Kapatmak için Ctrl+C.")
        if pencereli:
            Pencere(kit, motor, kapat, one_getir)
            kit[0].main()
        elif not a.efekt:
            sunucu = sunucu_kur(motor, a.port, kapat)
            threading.Thread(target=sunucu.serve_forever, daemon=True).start()
            adres = f"http://127.0.0.1:{sunucu.server_address[1]}/"
            print("Arayüz:", adres, flush=True)
            threading.Thread(target=webbrowser.open, args=(adres,), daemon=True).start()
        while not kapat.wait(0.5):
            if a.efekt and not motor.calisiyor:
                raise SesHatasi(motor.hata or "Ses akışı durdu.")
    except SesHatasi as e:
        hata_goster(str(e), kit)
        return 1
    except Exception as e:                          # menüden açılınca sessizce kaybolmasın
        traceback.print_exc()
        hata_goster(f"Beklenmeyen hata: {e!r}", kit)
        return 1
    finally:
        if sunucu:
            sunucu.shutdown()
        motor.durdur()
        sanal.kapat()
        print("Kapandı, sanal mikrofon kaldırıldı.")


if __name__ == "__main__":
    sys.exit(main())
