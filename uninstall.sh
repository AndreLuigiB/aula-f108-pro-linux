#!/bin/bash
# Removes the menu entry and icons. Keeps your settings (~/.config/aula-controlador.json, ~/.config/aula-animacoes/,
# ~/.config/aula-f108-pro-linux.json) and the udev rule (remove it with:
#   sudo rm /etc/udev/rules.d/60-aula-f108.rules && sudo udevadm control --reload).
ID=br.luigi.AulaF108Controlador
rm -f "$HOME/.local/share/applications/$ID.desktop" "$HOME"/.local/share/icons/hicolor/*/apps/$ID.png
gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
echo "Menu entry removed."
