#!/usr/bin/env bash
set -euo pipefail

APP_DIR=/home/rpilcd/Ultimate_NFC_Curator
SYSTEMCTL=/usr/bin/systemctl
SUDO=/usr/bin/sudo

if [ ! -f "$APP_DIR/pi_display.py" ] || [ ! -f "$APP_DIR/u2_tag_monitor.py" ]; then
  echo "Project checkout not found at $APP_DIR" >&2
  exit 1
fi
if [ ! -f /etc/systemd/system/pi-display.service ] || [ ! -f /etc/systemd/system/u2-monitor.service ]; then
  echo "System services are not installed. Run scripts/install-pi-services.sh once as root." >&2
  exit 1
fi

# As rpilcd, sudoers grants only the fixed systemctl operations below.
# Running directly as root is also supported for initial testing.
run_systemctl() {
  if [ "$EUID" -eq 0 ]; then
    "$SYSTEMCTL" "$@"
  else
    "$SUDO" -n "$SYSTEMCTL" "$@"
  fi
}

# Stop NFC reads while the X server is restarted.
run_systemctl stop u2-monitor.service

# Retire the temporary development unit from earlier manual tests. If its
# startx/Xorg children ignore a normal stop, force-kill only that unit's cgroup.
run_systemctl stop --no-block pi-display-test.service 2>/dev/null || true
sleep 2
state=$("$SYSTEMCTL" show -p ActiveState --value pi-display-test.service 2>/dev/null || true)
if [[ "$state" != "inactive" && "$state" != "failed" && -n "$state" ]]; then
  run_systemctl kill --kill-who=all --signal=SIGKILL pi-display-test.service 2>/dev/null || true
  sleep 1
fi

# The permanent unit has TimeoutStopSec=5 and SendSIGKILL=yes, so systemd
# escalates to SIGKILL itself if Tk/Xorg will not exit cleanly.
run_systemctl restart pi-display.service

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
  echo "LCD display API did not become ready; see: journalctl -u pi-display.service" >&2
  "$SYSTEMCTL" status pi-display.service --no-pager >&2 || true
  exit 1
fi

run_systemctl start u2-monitor.service
echo "LCD display and NFC monitor are running."
echo "Logs: journalctl -fu pi-display.service -u u2-monitor.service"
