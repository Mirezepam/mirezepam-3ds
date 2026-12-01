#!/bin/sh
# Instala el relay de Mirezepam en un VPS Linux (Oracle Cloud Free Tier, Ubuntu, Debian...).
# Copia esta carpeta "relay" al VPS y ejecuta:   sh instalar_relay.sh
# Despues, en la app del PC: Desde internet = Relay, y escribe la IP publica del VPS.
set -e
PUERTO=47901
cd "$(dirname "$0")"
command -v python3 >/dev/null || { sudo apt-get update && sudo apt-get install -y python3 || sudo dnf install -y python3; }
sudo install -m 755 mirezepam_relay.py /opt/mirezepam_relay.py
sudo cp mirezepam-relay.service /etc/systemd/system/mirezepam-relay.service
sudo systemctl daemon-reload
sudo systemctl enable --now mirezepam-relay
# abrir el puerto en el firewall del sistema (el de Oracle "security list" se abre en su web)
if command -v ufw >/dev/null 2>&1; then sudo ufw allow $PUERTO/tcp || true; fi
if command -v firewall-cmd >/dev/null 2>&1; then sudo firewall-cmd --permanent --add-port=$PUERTO/tcp && sudo firewall-cmd --reload || true; fi
sudo iptables -I INPUT -p tcp --dport $PUERTO -j ACCEPT 2>/dev/null || true
echo
echo "Relay de Mirezepam funcionando en el puerto $PUERTO."
echo "En Oracle Cloud abre tambien: Red > Security List > Ingress TCP $PUERTO."
sudo systemctl --no-pager status mirezepam-relay | head -n 5
