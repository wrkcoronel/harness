#!/bin/sh
set -e
DIR=$(cd "$(dirname "$0")/.." && pwd)
PYTHON=$(command -v python3 || true)
if [ -z "$PYTHON" ] || ! "$PYTHON" -c "import tkinter, PIL, Xlib" 2>/dev/null; then
    echo "Faltam dependencias. Instale: sudo apt install python3-tk && pip install -r requirements.txt" >&2
    exit 1
fi
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/overdraw.service" <<UNIT
[Unit]
Description=Overdraw - desenho sobre a tela
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart="$PYTHON" "$DIR/overdraw.py"
Restart=on-failure
RestartSec=3

[Install]
WantedBy=graphical-session.target
UNIT
systemctl --user import-environment DISPLAY XAUTHORITY || true
systemctl --user daemon-reload
systemctl --user enable --now overdraw.service
echo "Overdraw instalado. Status: systemctl --user status overdraw"
