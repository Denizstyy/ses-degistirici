#!/usr/bin/env bash
# Kurulu uygulamayı gerçek PulseAudio ve GTK penceresiyle uçtan uca sınar (CI'da çalışır).
set -euo pipefail
export DISPLAY=:77 XDG_RUNTIME_DIR="$(mktemp -d)"
Xvfb :77 -screen 0 1280x1000x24 >/dev/null 2>&1 &
if command -v pipewire-pulse >/dev/null; then
  pipewire >/tmp/pw.log 2>&1 & sleep 1
  wireplumber >/tmp/wp.log 2>&1 & pipewire-pulse >/tmp/pp.log 2>&1 & sleep 2
else
  pulseaudio --daemonize=yes --exit-idle-time=-1
fi
openbox >/dev/null 2>&1 &
sleep 2
pactl info | grep "Server Name"
# Sahte mikrofon: 130 Hz'lik ünlü çalan bir aygıt
pactl load-module module-null-sink sink_name=kaynak rate=48000 >/dev/null
pactl load-module module-remap-source source_name=test_mik master=kaynak.monitor >/dev/null
pactl set-default-source test_mik
python=/usr/bin/python3
$python - <<'P' >/tmp/ton.raw
import sys; sys.path[:0] = ["testler", "."]
from test import unlu
sys.stdout.buffer.write(unlu(130, 60).astype("<f4").tobytes())
P
pacat -d kaynak --format=float32le --rate=48000 --channels=1 /tmp/ton.raw &
menu="$HOME/.local/share/applications/ses-degistirici.desktop"
desktop-file-validate "$menu"
# Terminalde açık kalmış eski sürüm (v1.0): yenisi onu kapatıp açılmalı
mkdir -p /tmp/eski
git -c safe.directory='*' show 6480bff623b653d0e4c473319668bb95b4bdbf59:ses_degistirici.py >/tmp/eski/ses_degistirici.py
BROWSER=true $python /tmp/eski/ses_degistirici.py >/tmp/eski.log 2>&1 &
sleep 4; cat /tmp/eski.log
gio launch "$menu" >/tmp/uygulama.log 2>&1 &
for _ in $(seq 60); do xdotool search --name "^Ses Değiştirici$" >/dev/null 2>&1 && break; sleep 0.5; done
xdotool search --name "^Ses Değiştirici$" >/dev/null || { cat "$HOME/.local/share/ses-degistirici/gunluk.txt" /tmp/uygulama.log; echo "pencere açılmadı"; exit 1; }
echo "pencere açıldı, sınıfı: $(xprop -id "$(xdotool search --name '^Ses Değiştirici$' | tail -1)" WM_CLASS)"
sleep 5
"$HOME/.local/bin/ses-degistirici" --liste >/dev/null
import -window root /tmp/pencere.png
echo "penceredeki renk sayısı: $(identify -format '%k' /tmp/pencere.png)"
[ "$(identify -format '%k' /tmp/pencere.png)" -gt 50 ] || { echo "pencere boş"; exit 1; }
if ps -eo args | grep -iE "webkit|--app=http" | grep -v grep; then echo "tarayıcı açılmış"; exit 1; fi
"$HOME/.local/bin/ses-degistirici"            # ikinci açılış: yeni kopya değil
[ "$(pactl list short sources | grep -c ses_degistirici_mik)" = 1 ]
temiz() { if pactl list short modules | grep ses_degistirici; then echo "sanal mikrofon kalkmadı"; exit 1; fi; }
olc() { timeout 4 parec -d ses_degistirici_mik --format=float32le --rate=48000 --channels=1 >/tmp/c.raw || true
  $python -c "
import sys; sys.path.insert(0, '.')
import numpy as np, ses_degistirici as s
x = np.fromfile('/tmp/c.raw', '<f4')
print('kayıt:', len(x) / 48000, 'sn, tepe', np.abs(x).max(initial=0))
hz = s.perde_olc(x[24000:], 48000)
print('sanal mikrofonda perde:', hz, 'beklenen', $1)
sys.exit(hz is None or abs(hz / $1 - 1) > 0.04)"; }
olc 130 || {
  cat "$HOME/.local/share/ses-degistirici/gunluk.txt" /tmp/uygulama.log; pactl --version; which -a parec pacat; ps aux | grep -E "p[a]rec|p[a]cat"
  timeout 2 parec --raw --format=float32le --rate=48000 --channels=1 --latency-msec=10 --client-name=x --device=test_mik | wc -c || true
  head -c 200000 /dev/zero | timeout 3 pacat --raw --format=float32le --rate=48000 --channels=1 --latency-msec=30 --client-name=x --device=ses_degistirici_cikis --playback && echo pacat tamam || echo "pacat $?"
  pactl info | grep Default; pactl list short sources; pactl list short sink-inputs; pactl list short source-outputs
  pactl list sinks | grep -E "Name|Mute|Volume"; pactl list sources | grep -E "Name|Mute|Volume"
  for k in kaynak.monitor test_mik ses_degistirici_cikis.monitor; do
    timeout 2 parec -d $k --format=float32le --rate=48000 --channels=1 >/tmp/d.raw || true
    $python -c "import numpy as np; x = np.fromfile('/tmp/d.raw', '<f4'); print('$k', len(x), np.abs(x).max(initial=0))"
  done
  exit 1
}
# Pencereyi kapatınca program ve sanal mikrofon da gitmeli
wmctrl -c "Ses Değiştirici"
for _ in $(seq 20); do pactl list short modules | grep -q ses_degistirici || break; sleep 0.5; done
temiz
"$HOME/.local/bin/ses-degistirici" --efekt nazuna-nanakusa --ses-hz 130 & uyg=$!
sleep 4; olc 215
kill $uyg; wait $uyg || true
temiz
echo "Masaüstü testi geçti."
