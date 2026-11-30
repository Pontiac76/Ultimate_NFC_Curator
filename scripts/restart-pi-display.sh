#!/usr/bin/env bash
set -euo pipefail

APP_DIR=/home/rpilcd/Ultimate_NFC_Curator
UNIT_DIR=/etc/systemd/system
UNITS=(pi-display.service u2-monitor.service pi-display-test.service)

if [ "${EUID}" -ne 0 ]; then
  echo "This script needs root for systemd/X cleanup. Run it as root, e.g.:" >&2
  echo "  ssh root@RPiLCD '$APP_DIR/scripts/restart-pi-display.sh'" >&2
  exit 1
fi
if [ ! -f "$APP_DIR/pi_display.py" ] || [ ! -f "$APP_DIR/u2_tag_monitor.py" ]; then
  echo "Project checkout not found at $APP_DIR" >&2
  exit 1
fi
for cmd in startx Xorg xrandr; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Required display command is missing: $cmd" >&2
    exit 1
  fi
done

stop_unit_hard() {
  local unit="$1" state i
  if ! systemctl list-unit-files "$unit" --no-legend 2>/dev/null | grep -q . && ! systemctl is-active --quiet "$unit" 2>/dev/null; then
    return 0
  fi
  systemctl stop --no-block "$unit" >/dev/null 2>&1 || true
  for i in {1..5}; do
    state=$(systemctl show -p ActiveState --value "$unit" 2>/dev/null || true)
    [[ "$state" == "inactive" || "$state" == "failed" || -z "$state" ]] && return 0
    sleep 1
  done
  echo "Force-stopping stuck unit $unit"
  systemctl kill --kill-who=all --signal=SIGKILL "$unit" >/dev/null 2>&1 || true
  sleep 1
}

# Stop NFC first so it cannot send new requests while the display is restarting.
stop_unit_hard u2-monitor.service
stop_unit_hard pi-display-test.service
stop_unit_hard pi-display.service

# Clean up an orphaned X server on the dedicated appliance display (:0).
mapfile -t stale_x < <(pgrep -f '^/usr/lib/xorg/Xorg :0([[:space:]]|$)' || true)
if ((${#stale_x[@]})); then
  echo "Terminating orphaned Xorg process(es): ${stale_x[*]}"
  kill -TERM "${stale_x[@]}" 2>/dev/null || true
  sleep 2
  for pid in "${stale_x[@]}"; do
    if kill -0 "$pid" 2>/dev/null; then
      echo "Xorg PID $pid did not stop; sending SIGKILL"
      kill -KILL "$pid" 2>/dev/null || true
    fi
  done
fi

install -d -m 755 "$UNIT_DIR"
install -m 644 "$APP_DIR/systemd/pi-display.service" "$UNIT_DIR/pi-display.service"
install -m 644 "$APP_DIR/systemd/u2-monitor.service" "$UNIT_DIR/u2-monitor.service"
systemctl daemon-reload
systemctl enable pi-display.service u2-monitor.service

# Start the X/Tk display first and wait until its local API is accepting requests.
systemctl start pi-display.service
ready=0
for _ in {1..20}; do
  if /usr/bin/python3 - <<'PY' >/dev/null 2>&1
import urllib.request
urllib.request.urlopen("http://127.0.0.1:8765/health", timeout=1).read()
PY
  then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" -ne 1 ]; then
  echo "LCD display API did not become ready; display service status follows:" >&2
  systemctl status pi-display.service --no-pager >&2 || true
  journalctl -u pi-display.service -n 60 --no-pager >&2 || true
  exit 1
fi

systemctl start u2-monitor.service
echo "LCD display and NFC monitor are running."
echo "Display: $(systemctl is-active pi-display.service); monitor: $(systemctl is-active u2-monitor.service)"
echo "Logs: journalctl -fu pi-display.service -u u2-monitor.service"
