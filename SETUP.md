# Setup

This is the build sequence from my 2022 notes (`2022/1.txt`, `2.txt`, `3..txt`), cleaned up for the current code.

**You need:**
- a Raspberry Pi with built-in Wi-Fi;
- a USB Wi-Fi dongle;
- Raspberry Pi OS;
- an Ethernet cable for the first boot.

## 1. Install the OS

1. Flash Raspberry Pi OS. In the imager, enable SSH and set the user `pi` and its password. Let the imager verify the card.
2. Boot with Ethernet, or with the built-in Wi-Fi. **Leave the dongle unplugged for now.**
3. Update the system:
   ```sh
   sudo apt-get update
   ```

## 2. Unblock Wi-Fi

```sh
sudo rfkill unblock all
sudo rfkill list      # nothing should be "blocked"
sudo reboot
```

## 3. Give the cards fixed names

The code expects the built-in card to be called `intel` and the dongle `tplink`.

1. Find the built-in card's MAC address with `ip link`. Then create `/etc/systemd/network/02-intel.link`:
   ```ini
   [Match]
   MACAddress=<your-onboard-wifi-mac>

   [Link]
   Name=intel
   ```
2. Plug in the dongle, find its MAC the same way, and create `/etc/systemd/network/01-tplink.link`:
   ```ini
   [Match]
   MACAddress=<your-dongle-mac>

   [Link]
   Name=tplink
   ```
3. Reboot. `ip link` should now list `intel` and `tplink`.

Watch out for two things here:
- **No extra spaces in these files.** The 2022 notes insist on this.
- **Do not run `update-initramfs`.** It was not needed.

## 4. NetworkManager

```sh
sudo apt-get install network-manager
```

Then add the following to `/etc/NetworkManager/NetworkManager.conf` so the access point keeps a stable MAC:

```ini
[device]
wifi.scan-rand-mac-address=no
```

Reboot.

## 5. The project

```sh
sudo apt-get install python3-flask git
cd /home/pi
git clone https://github.com/mrdavood2000/wifi_range_extender.git
cd wifi_range_extender
cp config.example config
nano config          # upstream SSID, its password, hotspot SSID, hotspot password
```

Check what the boot job would change, without touching anything:

```sh
sudo python3 -m extender.sync --dry-run
```

## 6. Start on boot

The boot job runs as root:

```sh
sudo crontab -e
@reboot cd /home/pi/wifi_range_extender && python3 -m extender.sync
```

The panel runs as `pi`:

```sh
crontab -e
@reboot cd /home/pi/wifi_range_extender && python3 -m extender.web
```

Reboot. On the first boot the job writes `/etc/network/interfaces` and the hotspot keyfile, then reboots once more.

## 7. Check

1. From a laptop, join the hotspot.
2. Check that the internet works through it.
3. Open the panel at `http://10.42.0.1:5000`. That is NetworkManager's default address for a shared connection.
