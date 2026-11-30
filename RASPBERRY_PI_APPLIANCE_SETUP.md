# Raspberry Pi Appliance Setup

Project-specific setup for the Raspberry Pi show-floor unit.

Tested hardware:

- Raspberry Pi 3 Model B+
- 5-inch HDMI LCD
- 800x480 pixels
- XPT2046 touch controller
- HDMI video
- SPI touch
- Raspberry Pi OS / Debian 13 Trixie (64-bit ARM)
- Console-only installation, no desktop environment

Current appliance account is `rpilcd`; use it to own the checkout and run application services. Use `stephen` for maintenance, with root privileges only when explicitly required. The inspected unit is a Pi 3 Model B+ (`RPiLCD`) with a 5-inch 800×480 HDMI LCD.

## Base package setup

Clone the repo as `rpilcd` (or pull the appliance branch into the existing checkout). Run the package setup from the maintenance account `stephen` with its normal sudo access, or from a root shell:

```bash
sudo -u rpilcd git clone --branch feature/external-display-help https://github.com/Pontiac76/Ultimate_NFC_Curator.git /home/rpilcd/Ultimate_NFC_Curator
cd /home/rpilcd/Ultimate_NFC_Curator
sudo bash ./scripts/setup-pi.sh
```

The setup script chooses `rpilcd` for `dialout` when that account exists, even if launched through `sudo` or `su`. Reboot or log out/in if it adds the account to `dialout`.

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
ExecStart=-/sbin/agetty --autologin rpilcd --noclear %I $TERM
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

## Appliance account, packages, and checkout

Use `/home/rpilcd/Ultimate_NFC_Curator` as the checkout location. `rpilcd` owns and runs the project; it is a normal service account, not a general-purpose root account. `stephen` is the maintenance account. Reserve root access for setup and narrowly scoped administration.

Base project packages are installed by:

```bash
cd /home/rpilcd/Ultimate_NFC_Curator
sudo bash ./scripts/setup-pi.sh
```

If running the script from a root shell, it detects the `rpilcd` account and adds that account—not root—to `dialout`. The current `requirements.txt` has no active package entries, so the script skips pip. Debian 13 enforces PEP 668; do not use `pip install --user` against system Python. Install OS packages with apt or use a project virtual environment if Python packages are added later.

Install the lightweight X11/Tk stack as the maintenance administrator (`stephen` with sudo) or root; a full desktop environment is not required:

```bash
sudo apt install xserver-xorg xinit x11-xserver-utils openbox unclutter \
  python3-tk python3-pil python3-pil.imagetk
```

Tkinter and Pillow are used by the display. Openbox and unclutter are optional support tools; the display service runs the Tk app fullscreen directly.

The 2026 appliance was inspected as a Pi 3 Model B+ running 64-bit Debian 13 (Trixie), with Python 3.13, an 800×480 HDMI panel, and an NFC reader at `/dev/ttyUSB0`. `rpilcd` must be in `dialout` for reader access.

## Install and run the system services

The monitor and display are **system services**, not user units. This avoids requiring a logged-in D-Bus user session. Their processes run as `rpilcd`; the display gets a login/PAM session on VT2 so Xorg can own the console and HDMI device.

After the checkout contains the service files, perform the one-time privileged installation:

```bash
cd /home/rpilcd/Ultimate_NFC_Curator
sudo bash ./scripts/install-pi-services.sh
```

The installer copies `systemd/pi-display.service` and `systemd/u2-monitor.service` into `/etc/systemd/system`, enables them for `multi-user.target`, and installs a sudoers allowlist for the exact service operations needed by `rpilcd`. It does **not** grant `rpilcd` general root access.

To restart the LCD and monitor as `rpilcd`:

```bash
cd /home/rpilcd/Ultimate_NFC_Curator
bash ./scripts/restart-pi-display.sh
```

This stops NFC monitoring, stops the temporary X test unit if present, restarts `pi-display.service`, waits for `http://127.0.0.1:8765/health`, and then starts `u2-monitor.service`. The display unit escalates to SIGKILL after its stop timeout if Tk/Xorg do not exit cleanly. The display starts fullscreen, applies 800×480 with `xrandr`, and uses the project checkout as its working directory.

To run the restart script remotely as the appliance account:

```bash
ssh rpilcd@192.168.4.28 \
  'cd /home/rpilcd/Ultimate_NFC_Curator && bash ./scripts/restart-pi-display.sh'
```

Service status can be checked as `rpilcd`:

```bash
systemctl status pi-display.service u2-monitor.service --no-pager
```

Read logs as `stephen` or root (or grant `rpilcd` a read-only journal group if desired):

```bash
sudo journalctl -fu pi-display.service -u u2-monitor.service
```

The monitor's stdout/stderr go to journald; they do not overwrite the LCD. The LCD is rendered by `pi_display.py`, and the NFC monitor asks it to show help via `POST /showhelp` with the approved SQLite image ID.

## Relative paths and help files

`pi_display.conf` uses relative `curator.db` and `help_content` paths. The service's `WorkingDirectory` must therefore be `/home/rpilcd/Ultimate_NFC_Curator`; launching the program from `/` makes it look for the database in the wrong location. Help files are resolved beneath `help_content/<database image path>/help.xml`, so directory depth follows the database path. Shared XML include paths are relative to each individual help file.

Keep the display fullscreen on the Pi. Windowed development mode has a temporary WSL placement offset and can position a window off-screen on the appliance.

## Ultimate-II+ discovery on a wide LAN

The inspected Pi receives a `/16` address (`192.168.4.28/16`). Automatic discovery initially scans only the `/24` containing the Pi's address (`192.168.4.0/24`), plus neighbor-table and `u2_hosts.txt` candidates. The interactive curator offers `R` to retry the bounded `/24` scan or `F` to scan the broader network as sequential `/24` subnets. The full scan stops after three consecutive `/24`s have no HTTP/FTP responders and never scans a network broader than `/16`.

`u2_hosts.txt` is local and ignored by Git. On this appliance it includes the verified Ultimate-II+ address `192.168.4.99`. Keep local addresses and credentials out of tracked configuration.

## Current bring-up notes (November 2026)

- Host: `RPiLCD`, `192.168.4.28`; appliance account: `rpilcd`; maintenance account: `stephen`.
- The Pi is on `192.168.0.0/16`, but discovery first probes only the Pi's own `/24`. In the curator, `R` retries that bounded scan and `F` opts into the wider scan, which proceeds by `/24` and stops after three consecutive subnets with no HTTP/FTP responders.
- Running `pi_display.py` directly from an SSH shell fails if there is no `DISPLAY`. The display service starts Xorg on local VT2 and launches the app fullscreen; don't try to make the LCD GUI use the SSH session's display.
- `pi_display.conf` paths (`curator.db`, `help_content`) are relative, not absolute. Always set `WorkingDirectory=/home/rpilcd/Ultimate_NFC_Curator`; launching from `/` caused `unable to open database file` during early testing.
- Windowed mode has a temporary WSL development placement at `+1920+0`, which is off-panel on the Pi. Use the fullscreen launcher.
- The monitor does not draw on the LCD. systemd captures its stdout/stderr in journald; the monitor POSTs an approved database image ID to the display's `/showhelp` endpoint.
- The gray-bars incident was traced to X11 power management, not a stopped app: after about 10 minutes, `xset q` showed the default 600-second screensaver/DPMS timeout and `Monitor is Off`; the display service, Tk process, and `/health` API were still alive. The current X session was unblanked and DPMS disabled with `xset s off -dpms`. `scripts/run-pi-display-x11.sh` now applies this on each start so the LCD stays on after service restarts.
- The Pi has about 900 MiB total RAM and showed over 640 MiB available during the incident; there was no OOM event, and the display API/process were still healthy. Memory pressure was not the cause.
- A separate power warning remains: the kernel reported undervoltage at boot and `vcgencmd get_throttled` returned `0x50005` (current undervoltage/throttling flags plus historical flags). Check the Pi's 5 V supply/cable and peripheral power if this persists; this is not yet confirmed as the cause of the bars.
- The PEP 668 error came from trying to pip-install an empty `requirements.txt`. `setup-pi.sh` now skips pip for an empty/comment-only file and selects `rpilcd` for `dialout` when run as root.
- `scripts/install-pi-services.sh` performs the one-time root installation of the display/monitor units and restricted sudoers rules. `scripts/restart-pi-display.sh` is intended to be run as `rpilcd` and restarts both services without granting that account general root access.
