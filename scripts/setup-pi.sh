#!/usr/bin/env bash
set -euo pipefail

# Raspberry Pi / Debian system prep for Ultimate NFC Curator.
# Installs OS packages used by the curator, NFC serial tooling, SQLite, and
# Commodore disk-image inspection. Safe to rerun.

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'EOF'
Usage: scripts/setup-pi.sh

Prepares Raspberry Pi OS / Debian for Ultimate NFC Curator:
  - installs python3, sqlite3, vice/c1541, usbutils, git
  - installs non-comment Python requirements when present
  - adds the application user to dialout for /dev/ttyUSB* access

Set PI_USER to override automatic application-user selection. Safe to rerun.
EOF
  exit 0
fi

PACKAGES=(
  python3
  python3-pip
  python3-venv
  sqlite3
  vice
  usbutils
  git
)

if ! command -v apt-get >/dev/null 2>&1; then
  echo "This setup script expects a Debian/Raspberry Pi OS system with apt-get." >&2
  exit 1
fi

echo "Updating apt package lists..."
sudo apt-get update

echo "Installing system packages: ${PACKAGES[*]}"
sudo apt-get install -y "${PACKAGES[@]}"

if [ -f requirements.txt ] && grep -Eq '^[[:space:]]*[^#[:space:]]' requirements.txt; then
  echo "Python requirements are present, but this system uses externally-managed Python (PEP 668)."
  echo "Install runtime packages through apt, or set up a project virtual environment; refusing to use pip --user."
  exit 1
else
  echo "No third-party Python requirements; skipping pip installation."
fi

# When invoked via su from the appliance account, USER is root. Prefer the
# dedicated rpilcd account when present; otherwise honor PI_USER/SUDO_USER.
if [ -n "${PI_USER:-}" ]; then
  APP_USER="$PI_USER"
elif id rpilcd >/dev/null 2>&1; then
  APP_USER="rpilcd"
elif [ -n "${SUDO_USER:-}" ] && id "$SUDO_USER" >/dev/null 2>&1; then
  APP_USER="$SUDO_USER"
else
  APP_USER="$USER"
fi

if ! id "$APP_USER" >/dev/null 2>&1; then
  echo "Application user does not exist: $APP_USER" >&2
  exit 1
fi

if id -nG "$APP_USER" | tr ' ' '\n' | grep -qx dialout; then
  echo "User $APP_USER is already in dialout."
else
  echo "Adding $APP_USER to dialout so NFC serial devices can be opened without sudo..."
  sudo usermod -aG dialout "$APP_USER"
  NEED_RELOGIN=1
fi

echo
echo "Tool checks:"
python3 --version || true
sqlite3 --version || true
if command -v c1541 >/dev/null 2>&1; then
  c1541 -version 2>&1 | head -1 || true
else
  echo "WARN: c1541 not found. Disk directory inspection will be limited."
fi

echo
echo "NFC serial device check, if reader is plugged in:"
lsusb | grep -Ei '1a86:7523|ch340|qin' || true
ls -l /dev/serial/by-id/* /dev/ttyUSB* 2>/dev/null || true

echo
echo "Setup complete."
if [ "${NEED_RELOGIN:-0}" = "1" ]; then
  echo "IMPORTANT: log out/in or reboot before running NFC tools so dialout membership applies."
fi