#!/usr/bin/env bash
# Ses Değiştirici kurulumu (Fedora, Ubuntu, Debian, Arch).
# Kur ya da güncelle: bash ses-degistirici-kur.sh      Kaldır: bash ses-degistirici-kur.sh kaldir
set -euo pipefail
[ "$(id -u)" != 0 ] || { echo "Bunu sudo olmadan çalıştır. Gerekirse şifreni kendisi sorar."; exit 1; }
KAYNAK="${SES_KAYNAK:-https://raw.githubusercontent.com/Denizstyy/ses-degistirici/main}"
uyg="${XDG_DATA_HOME:-$HOME/.local/share}"
KOK="$uyg/ses-degistirici"
menu="$uyg/applications/ses-degistirici.desktop"
simge="$uyg/icons/hicolor/scalable/apps/ses-degistirici.svg"
komut="$HOME/.local/bin/ses-degistirici"
tazele() {
  gtk-update-icon-cache -qtf "$uyg/icons/hicolor" 2>/dev/null || true
  update-desktop-database -q "$uyg/applications" 2>/dev/null || true
}

if [ "${1:-}" = kaldir ]; then
  rm -rf "$KOK"
  rm -f "$menu" "$simge" "$komut"
  tazele
  echo "Ses Değiştirici kaldırıldı."
  exit 0
fi

echo "== 1/2 Sistem parçaları (şifreni sorabilir)"
if [ -n "${SES_PAKETSIZ:-}" ]; then echo "atlandı"
elif command -v apt-get >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y python3 python3-numpy pulseaudio-utils curl python3-gi gir1.2-gtk-3.0
  sudo apt-get install -y gir1.2-webkit2-4.1 || sudo apt-get install -y gir1.2-webkit2-4.0 || pencere_yok=1
elif command -v dnf >/dev/null; then
  sudo dnf install -y python3 python3-numpy pulseaudio-utils curl python3-gobject gtk3
  sudo dnf install -y webkit2gtk4.1 || pencere_yok=1
elif command -v pacman >/dev/null; then
  sudo pacman -S --needed --noconfirm python python-numpy libpulse curl python-gobject gtk3
  sudo pacman -S --needed --noconfirm webkit2gtk-4.1 || pencere_yok=1
else
  echo "Bu dağıtımı tanımıyorum. Şunları kendin kur: python3, numpy, pactl/parec/pacat, PyGObject, GTK 3, WebKitGTK."
fi
[ -z "${pencere_yok:-}" ] || echo "Pencere bileşeni kurulamadı. Uygulama Chrome penceresinde ya da tarayıcıda açılacak."

echo "== 2/2 Uygulama"
gecici="$(mktemp -d)"
trap 'rm -rf "$gecici"' EXIT
for d in ses_degistirici.py simge.svg; do curl -fsSL --retry 3 -o "$gecici/$d" "$KAYNAK/$d"; done
# Dağıtımın kendi Python'u: numpy ve GTK oraya kuruldu
py=/usr/bin/python3
"$py" -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$gecici/ses_degistirici.py"
mkdir -p "$KOK" "$(dirname "$menu")" "$(dirname "$simge")" "$(dirname "$komut")"
install -m 644 "$gecici/ses_degistirici.py" "$gecici/simge.svg" "$KOK/"
install -m 644 "$gecici/simge.svg" "$simge"
cat >"$komut" <<BASLAT
#!/bin/sh
exec $py "$KOK/ses_degistirici.py" "\$@"
BASLAT
chmod +x "$komut"
cat >"$menu" <<MENU
[Desktop Entry]
Type=Application
Name=Ses Değiştirici
Comment=Mikrofon sesini gerçek zamanlı değiştirir
Exec="$komut"
Icon=$simge
Terminal=false
Categories=AudioVideo;Audio;
Keywords=ses;mikrofon;voice;changer;anime;discord;
StartupWMClass=ses-degistirici
MENU
tazele
# Eski sürüm açık kaldıysa kapat, yenisi açılabilsin
pkill -u "$(id -u)" -f '^[^ ]*python[^ ]* [^ ]*ses_degistirici\.py' 2>/dev/null || true
printf '\nHazır! Uygulama menüsünden "Ses Değiştirici" yazıp açabilirsin.\n'
