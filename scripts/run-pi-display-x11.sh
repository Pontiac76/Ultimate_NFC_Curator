#!/usr/bin/env bash
set -euo pipefail

APP_DIR=/home/rpilcd/Ultimate_NFC_Curator
cd "$APP_DIR"

# X11 defaults to a 10-minute screensaver/DPMS timeout. On this console-only
# appliance that blanks the HDMI LCD even though the help app and API stay up.
if command -v xset >/dev/null 2>&1; then
  xset s off -dpms
fi

# This project uses an 800x480 HDMI LCD. Set the mode after X has started;
# tolerate panels/drivers that expose a differently named output or fixed mode.
if command -v xrandr >/dev/null 2>&1; then
  output=$(xrandr --query | awk '$2 == "connected" { print $1; exit }')
  if [ -n "$output" ]; then
    xrandr --output "$output" --mode 800x480 2>/dev/null || true
  fi
fi

exec /usr/bin/python3 "$APP_DIR/pi_display.py" --fullscreen
