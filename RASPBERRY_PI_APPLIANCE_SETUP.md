# Raspberry Pi Appliance Setup

Project-specific setup for the Raspberry Pi show-floor unit.

Tested hardware:

- Raspberry Pi 3 Model B+
- 5-inch HDMI LCD
- 800x480 pixels
- XPT2046 touch controller
- HDMI video
- SPI touch
- Console-only Raspberry Pi OS

## Base package setup

Clone the repo and run the baseline setup:

```bash
git clone https://github.com/Pontiac76/Ultimate_NFC_Curator.git
cd Ultimate_NFC_Curator
scripts/setup-pi.sh
```

Reboot or log out/in if the script adds the user to `dialout`.

## Console auto-login

Create the systemd override:

```bash
sudo mkdir -p /etc/systemd/system/getty@tty1.service.d
sudo nano /etc/systemd/system/getty@tty1.service.d/autologin.conf
```

Contents:

```ini
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin stephen --noclear %I $TERM
```

Apply:

```bash
sudo systemctl daemon-reload
sudo reboot
```

## Console font

Configure a readable console font for the 800x480 LCD:

```bash
sudo dpkg-reconfigure console-setup
```

Selections:

- Encoding: `UTF-8`
- Character set: `Guess optimal character set`
- Font: `Terminus`
- Font size: `16x32`

Manual config file:

```bash
sudo nano /etc/default/console-setup
```

Set:

```text
FONTFACE="Terminus"
FONTSIZE="16x32"
```

Apply:

```bash
sudo /etc/init.d/console-setup restart
```

## Disable console blanking

Edit:

```bash
sudo nano /boot/firmware/cmdline.txt
```

Add:

```text
consoleblank=0
```

Apply immediately:

```bash
setterm -blank 0 -powerdown 0 -powersave off
```

## 5-inch HDMI LCD display mode

The LCD uses HDMI for display. It is not DSI.

Edit:

```bash
sudo nano /boot/firmware/cmdline.txt
```

Add:

```text
video=HDMI-A-1:800x480M@60D
```

Example:

```text
console=serial0,115200 console=tty1 root=PARTUUID=XXXXXXXX-02 rootfstype=ext4 fsck.repair=yes rootwait video=HDMI-A-1:800x480M@60D consoleblank=0
```

## 5-inch HDMI LCD firmware and touch config

Edit:

```bash
sudo nano /boot/firmware/config.txt
```

Add under `[all]`:

```ini
# 5inch HDMI LCD 800x480 + XPT2046 touch
hdmi_force_hotplug=1
hdmi_drive=2

# Firmware HDMI mode for 5inch HDMI LCD 800x480
hdmi_group=2
hdmi_mode=87
hdmi_cvt=800 480 60 6 0 0 0

# XPT2046 touch controller
dtparam=spi=on
dtoverlay=ads7846,penirq=25,cs=1,speed=50000,penirq_pull=2,swapxy=1,xohms=100,pmax=255
```

Reboot:

```bash
sudo reboot
```

Expected boot/display result:

- RGB splash box appears.
- Raspberry icons appear during kernel boot.
- Console appears on the 5-inch LCD.
- Display mode is 800x480.

Verify:

```bash
cat /proc/cmdline
cat /sys/class/graphics/fb0/modes
cat /sys/class/graphics/fb0/virtual_size
```

## Verify touch controller

Check input devices:

```bash
cat /proc/bus/input/devices
```

Expected device:

```text
ADS7846 Touchscreen
```

A simple local touch test script can read the detected `/dev/input/eventX` device and print raw touch events. Touch currently works with the `ads7846` overlay above.

## Run monitor script as a user service

Create a user systemd service:

```bash
mkdir -p ~/.config/systemd/user
nano ~/.config/systemd/user/u2-monitor.service
```

Contents:

```ini
[Unit]
Description=Ultimate NFC Monitor

[Service]
Type=simple
WorkingDirectory=/home/stephen/Ultimate_NFC_Curator
ExecStart=/usr/bin/python3 /home/stephen/Ultimate_NFC_Curator/u2_tag_monitor.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
```

Enable user services at boot:

```bash
sudo loginctl enable-linger stephen
```

Enable and start:

```bash
systemctl --user daemon-reload
systemctl --user enable u2-monitor.service
systemctl --user start u2-monitor.service
```

Logs:

```bash
journalctl --user -u u2-monitor.service -f
```

## Planned display appliance mode

The help/status display should use minimal X11 rather than the raw text console.

Install likely display packages:

```bash
sudo apt install xserver-xorg xinit openbox unclutter python3-tk python3-pil python3-pil.imagetk
```

Planned architecture:

```text
u2_tag_monitor.py
  -> HTTP POST display update
  -> local fullscreen Pi display app
  -> 5-inch LCD
```

The display app should support:

- idle/sponsor screen
- launch status
- game title
- joystick port diagrams
- multi-page help
- touch paging
- image display
- basic navigation buttons

Proposed local endpoint:

```text
POST http://127.0.0.1:8765/display
```

Example payload:

```json
{
  "title": "Ghostbusters",
  "subtitle": "Use joystick port 2",
  "image": "/home/stephen/Ultimate_NFC_Curator/assets/joystick-port-2.png",
  "pages": [
    "Press F1 to start.",
    "Use joystick port 2.",
    "Press RUN/STOP to pause."
  ]
}
```

The Pi 3B+ is sufficient for a lightweight fullscreen X11 renderer using Tkinter/PIL or pygame.
