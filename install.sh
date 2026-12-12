#!/bin/bash
# Instala os controladores no menu de aplicativos do usuário (sem sudo), cria o .venv com as dependências pip
# e, se você aceitar, instala as regras udev (essas pedem sudo) para acessar os aparelhos sem root.
#
#   ./install.sh            instala tudo (teclado, microfone, lâmpada)
#   ./install.sh --sem-udev não mexe nas regras udev
set -e
D="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APPS="$HOME/.local/share/applications"
ICONES="$HOME/.local/share/icons/hicolor/256x256/apps"

echo "== Verificando dependências do sistema"
falta=()
python3 -c 'import gi; gi.require_version("Gtk", "4.0"); from gi.repository import Gtk' 2>/dev/null || falta+=("GTK 4 + PyGObject")
python3 -c 'import gi; gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0"); from gi.repository import Gst, GstApp' 2>/dev/null || falta+=("GStreamer (gir1.2-gst-plugins-base-1.0)")
python3 -c 'import cairo' 2>/dev/null || falta+=("python3-cairo")
python3 -c 'import PIL' 2>/dev/null || falta+=("python3-pil")
command -v pw-record >/dev/null || falta+=("pipewire (pw-record, para as animações de música)")
if [ ${#falta[@]} -gt 0 ]; then
    echo "   Faltam: ${falta[*]}"
    echo "   Ubuntu/Debian: sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-pipewire python3-pil python3-venv pipewire-bin"
    echo "   Fedora:        sudo dnf install python3-gobject gtk4 gstreamer1-plugins-base python3-pillow pipewire-utils"
    echo "   Arch:          sudo pacman -S python-gobject gtk4 gst-plugins-base python-pillow pipewire"
    exit 1
fi
echo "   ok"

echo "== Criando o .venv (tinytuya para a lâmpada)"
if [ ! -x "$D/.venv/bin/python" ]; then python3 -m venv "$D/.venv"; fi
"$D/.venv/bin/pip" install -q --upgrade pip >/dev/null
"$D/.venv/bin/pip" install -q -r "$D/requirements.txt"
echo "   ok"

echo "== Atalhos e ícones no menu"
mkdir -p "$APPS" "$ICONES"
chmod +x "$D/aula-controlador" "$D/maono-controlador" "$D/lampada-controlador" "$D/luzes"
atalho() {   # id  nome  comentário  executável
    cp "$D/assets/icons/$1.png" "$ICONES/$1.png"
    cat > "$APPS/$1.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=$2
Comment=$3
Exec=$D/$4
Icon=$ICONES/$1.png
Terminal=false
Categories=Utility;
StartupWMClass=$1
EOF
}
# o nome do arquivo .desktop é o mesmo application_id dos programas: assim o dock mostra o ícone certo na janela aberta
atalho br.luigi.AulaF108Controlador "AULA F108 Pro controlador" "Luzes, cor por tecla, animações e tela do teclado AULA F108 Pro" aula-controlador
atalho br.luigi.MaonoPD100XCor "Maono PD100X" "Luzes do microfone Maono PD100X" maono-controlador
atalho br.luigi.LampadaControlador "Lâmpada controlador" "Cor, horários, animações e sincronia com o teclado de uma lâmpada Tuya" lampada-controlador
gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$APPS" 2>/dev/null || true
echo "   ok (menu de aplicativos: AULA F108 Pro controlador, Maono PD100X, Lâmpada controlador)"

if [ "$1" != "--sem-udev" ]; then
    echo "== Regras udev (acesso aos aparelhos sem root)"
    echo "   Vai copiar udev/60-aula-f108.rules e udev/60-maono-pd100x.rules para /etc/udev/rules.d/ (pede a senha do sudo)."
    read -r -p "   Instalar agora? [s/N] " r
    if [[ "$r" =~ ^[sSyY] ]]; then
        sudo cp "$D/udev/60-aula-f108.rules" "$D/udev/60-maono-pd100x.rules" /etc/udev/rules.d/
        sudo udevadm control --reload
        sudo udevadm trigger --subsystem-match=hidraw --action=add
        echo "   ok. Se o teclado já estava conectado e ainda der 'sem permissão', desconecte e conecte o cabo."
    else
        echo "   pulado. Para instalar depois:"
        echo "   sudo cp udev/*.rules /etc/udev/rules.d/ && sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw --action=add"
    fi
fi
echo
echo "Pronto. Lâmpada: antes do primeiro uso rode  .venv/bin/python configurar_lampada.py  (ver docs/TUYA-LAMP.md)."
