#!/bin/bash
# Adds "AULA F108 Pro controller" to your application menu (no root) and, if you accept,
# installs the udev rule (asks for sudo) so the app can talk to the keyboard without root.
#
#   ./install.sh            install
#   ./install.sh --no-udev  skip the udev rule
set -e
D="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
ID=br.luigi.AulaF108Controlador
APPS="$HOME/.local/share/applications"
ICONES="$HOME/.local/share/icons/hicolor"

echo "== Checking system packages"
falta=()
python3 -c 'import gi; gi.require_version("Gtk", "4.0"); from gi.repository import Gtk' 2>/dev/null || falta+=("GTK 4 + PyGObject")
python3 -c 'import gi; gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0"); from gi.repository import Gst, GstApp' 2>/dev/null || falta+=("GStreamer (gir1.2-gst-plugins-base-1.0)")
python3 -c 'import cairo' 2>/dev/null || falta+=("python3-cairo")
python3 -c 'import PIL' 2>/dev/null || falta+=("Pillow (python3-pil)")
command -v pw-record >/dev/null || falta+=("pipewire (pw-record, for the music animations)")
if [ ${#falta[@]} -gt 0 ]; then
    echo "   Missing: ${falta[*]}"
    echo "   Ubuntu/Debian: sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil pipewire-bin"
    echo "   Fedora:        sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils"
    echo "   Arch:          sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire"
    exit 1
fi
echo "   ok"

echo "== Menu entry and icon"
chmod +x "$D/aula-controlador"
# icon in several sizes, so the app grid and the dock find it by name
python3 - "$D/assets/icons/$ID.png" "$ICONES" "$ID" <<'PY'
import os, sys
from PIL import Image
orig, base, nome = sys.argv[1:]
img = Image.open(orig).convert("RGBA")
for t in (48, 64, 128, 256):
    pasta = f"{base}/{t}x{t}/apps"; os.makedirs(pasta, exist_ok=True)
    img.resize((t, t), Image.LANCZOS).save(f"{pasta}/{nome}.png")
PY
[ -f "$ICONES/index.theme" ] || cp /usr/share/icons/hicolor/index.theme "$ICONES/" 2>/dev/null || true
mkdir -p "$APPS"
# the .desktop file name matches the app's application_id, so the dock shows the right icon on the open window
cat > "$APPS/$ID.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=AULA F108 Pro controller
Name[pt_BR]=AULA F108 Pro controlador
Comment=Lighting, per-key colors, animations and screen of the AULA F108 Pro keyboard
Comment[pt_BR]=Luzes, cor por tecla, animações e tela do teclado AULA F108 Pro
Exec=$D/aula-controlador
Icon=$ID
Terminal=false
Categories=Utility;Settings;HardwareSettings;
Keywords=keyboard;rgb;aula;f108;teclado;
StartupWMClass=$ID
DESK
gtk-update-icon-cache -q -t "$ICONES" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true
echo "   ok"

if [ "$1" != "--no-udev" ]; then
    echo "== udev rule (keyboard access without root)"
    if cmp -s "$D/udev/60-aula-f108.rules" /etc/udev/rules.d/60-aula-f108.rules; then
        echo "   already installed"
    else
        echo "   Copies udev/60-aula-f108.rules to /etc/udev/rules.d/ (asks for your sudo password)."
        read -r -p "   Install now? [y/N] " r
        if [[ "$r" =~ ^[yYsS] ]]; then
            sudo cp "$D/udev/60-aula-f108.rules" /etc/udev/rules.d/
            sudo udevadm control --reload
            sudo udevadm trigger --subsystem-match=hidraw --action=add
            echo "   ok. If the keyboard was already plugged in and the app says 'permission denied', unplug and replug the cable."
        else
            echo "   skipped. To install later:"
            echo "   sudo cp udev/60-aula-f108.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add"
        fi
    fi
fi
echo
echo "Done: open \"AULA F108 Pro controller\" from your application menu. To update later: git pull"
