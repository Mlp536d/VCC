#!/usr/bin/env bash
# Active la mise a jour automatique du tableau de bord VCC sur le VPS.
# Prerequis : tableau deja installe par installer-tableau.sh (/opt/vcc-tableau, vcctab, vcc-tableau.service).
# A lancer en tant que mathias depuis le clone : bash /opt/vcc-tableau/VCC/deploy/vps/installer-maj-auto.sh
# Le script de mise a jour est COPIE dans /usr/local/sbin : une modification de ce script sur GitHub
# ne s'applique qu'en relancant cet installeur (un commit ne peut pas changer seul ce qui tourne en root).
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ $EUID -ne 0 ]] || { echo "Lance ce script en tant que mathias (pas en root)." >&2; exit 1; }
sudo install -m 755 -o root -g root "$ICI/vcc-maj.sh" /usr/local/sbin/vcc-maj
sudo install -m 644 -o root -g root "$ICI/vcc-maj.service" "$ICI/vcc-maj.timer" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vcc-maj.timer
sudo systemctl start vcc-maj.service || true
echo
systemctl list-timers vcc-maj.timer --no-pager
echo
sudo journalctl -u vcc-maj.service -n 10 --no-pager
