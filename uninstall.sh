#!/bin/bash
# Remove os atalhos e ícones do menu. Não apaga as suas configurações (~/.config/aula-controlador.json,
# ~/.config/aula-animacoes/, ~/.config/luzes/) nem as regras udev (essas saem com:
#   sudo rm /etc/udev/rules.d/60-aula-f108.rules /etc/udev/rules.d/60-maono-pd100x.rules && sudo udevadm control --reload).
for id in br.luigi.AulaF108Controlador br.luigi.MaonoPD100XCor br.luigi.LampadaControlador; do
    rm -f "$HOME/.local/share/applications/$id.desktop" "$HOME/.local/share/icons/hicolor/256x256/apps/$id.png"
done
update-desktop-database -q "$HOME/.local/share/applications" 2>/dev/null || true
echo "Atalhos removidos."
