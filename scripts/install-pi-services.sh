#!/usr/bin/env bash
set -euo pipefail

APP_DIR=/home/rpilcd/Ultimate_NFC_Curator
UNIT_DIR=/etc/systemd/system
SUDOERS_TMP=/tmp/rpilcd-pi-services.sudoers.$$

if [ "$EUID" -ne 0 ]; then
  echo "Run this one-time installer as root." >&2
  exit 1
fi
if [ ! -f "$APP_DIR/pi_display.py" ] || [ ! -f "$APP_DIR/u2_tag_monitor.py" ]; then
  echo "Project checkout not found at $APP_DIR" >&2
  exit 1
fi
for path in "$APP_DIR/systemd/pi-display.service" "$APP_DIR/systemd/u2-monitor.service" "$APP_DIR/scripts/run-pi-display-x11.sh"; do
  if [ ! -f "$path" ]; then
    echo "Required project file missing: $path" >&2
    exit 1
  fi
done

install -d -m 755 "$UNIT_DIR"
install -m 644 "$APP_DIR/systemd/pi-display.service" "$UNIT_DIR/pi-display.service"
install -m 644 "$APP_DIR/systemd/u2-monitor.service" "$UNIT_DIR/u2-monitor.service"

# Grant rpilcd only the service controls needed by restart-pi-display.sh.
cat > "$SUDOERS_TMP" <<'EOF'
rpilcd ALL=(root) NOPASSWD: /usr/bin/systemctl stop u2-monitor.service
rpilcd ALL=(root) NOPASSWD: /usr/bin/systemctl stop --no-block pi-display-test.service
rpilcd ALL=(root) NOPASSWD: /usr/bin/systemctl kill --kill-who=all --signal=SIGKILL pi-display-test.service
rpilcd ALL=(root) NOPASSWD: /usr/bin/systemctl restart pi-display.service
rpilcd ALL=(root) NOPASSWD: /usr/bin/systemctl start u2-monitor.service
EOF
chmod 440 "$SUDOERS_TMP"
if ! visudo -cf "$SUDOERS_TMP"; then
  rm -f "$SUDOERS_TMP"
  echo "Invalid sudoers fragment; nothing installed." >&2
  exit 1
fi
install -o root -g root -m 440 "$SUDOERS_TMP" /etc/sudoers.d/rpilcd-pi-services
rm -f "$SUDOERS_TMP"

systemctl daemon-reload
systemctl enable pi-display.service u2-monitor.service

echo "Installed and enabled pi-display.service and u2-monitor.service."
echo "rpilcd received only the fixed service-control sudo permissions."
echo "Start or restart them with: $APP_DIR/scripts/restart-pi-display.sh"
