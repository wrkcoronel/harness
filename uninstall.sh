#!/bin/sh
systemctl --user disable --now overdraw.service 2>/dev/null || true
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/overdraw.service"
systemctl --user daemon-reload
echo "Overdraw removido."
