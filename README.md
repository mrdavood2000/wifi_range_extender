# Wi-Fi Range Extender (Raspberry Pi)

This was my B.Sc. capstone project in Electrical Engineering at K. N. Toosi University of Technology (2022). It was graded 20/20, and my supervisor was Dr. Mohammad Yousef Darmani.

A Raspberry Pi joins an existing Wi-Fi network through a USB dongle and re-broadcasts it as its own hotspot. A small web panel lets you change both networks from a phone, with no terminal needed.

```
  existing router ))) [USB dongle "tplink"]  Raspberry Pi  [built-in Wi-Fi "intel"] ((( phones, laptops
                       ifupdown, DHCP client               NetworkManager access point, shared IPv4 (DHCP + NAT)
```

## How it works

- **Settings** (`extender/config.py`): one four-line file holds the upstream SSID and password and the hotspot SSID and password. The web panel and the boot job both use it.
- **Web panel** (`extender/web.py`): shows both networks with the passwords masked and checks every change against the WPA2 limits before saving it. Saving only updates the settings file.
- **Boot job** (`extender/sync.py`): runs as root on every boot. It compares the settings with what the system files contain:
  - `/etc/network/interfaces` for the dongle (`extender/uplink.py`);
  - the NetworkManager hotspot keyfile (`extender/hotspot.py`).

  It rewrites whatever differs and reboots once. On the next boot everything matches and it does nothing.
- **Why two network stacks:** NetworkManager leaves interfaces listed in `/etc/network/interfaces` alone. So the dongle stays a plain ifupdown client while NetworkManager runs the access point, and the two never fight over a card.
- **Fixed interface names:** systemd `.link` files pin the names `intel` and `tplink` by MAC address, so the roles don't swap when the order of the USB devices changes.

To build one, see [SETUP.md](SETUP.md).

## Layout

```
extender/          the application (Python 3.9+, Flask)
  config.py        settings file: load, save, validate
  uplink.py        /etc/network/interfaces for the dongle
  hotspot.py       NetworkManager keyfile for the access point
  sync.py          boot job
  web.py           web panel (templates/, static/)
  system.py        file writes as root, reboot
tests/             unit tests (python -m unittest)
config.example     settings template
2022/              the original code and setup notes, as submitted
```

## 2022 and now

The `2022/` folder keeps the project as I built it. In 2026 I tidied it up without changing what it does:

- **One settings file.** In 2022 the panel wrote `/home/pi/flask/config` while the boot job read `/home/pi/files/config`, so the two only agreed if the files were synced by hand.
- **Files are read by key, not by line number.** The old job took the password from "line 16" of the keyfile and broke whenever the lines shifted.
- **Input is validated.** The name is 1–32 bytes and the password 8–63 printable characters, and line breaks are refused, so a typo can no longer corrupt a system file. The name and password now have separate fields instead of `name@password`, so `@` is allowed.
- **Safer writes.** Files are written atomically, and the hotspot keyfile is mode 600, as NetworkManager requires.
- **One reboot.** When both networks change, the job reboots once instead of twice.
- **Tests and CI.** There are unit tests for parsing, validation, the boot job and the panel, run on Python 3.9 and 3.12.

The 2026 version has been tested with the unit tests and by running the panel locally. It has not yet been run on the Pi hardware.

## Limits

- The panel has no login. Anyone on the hotspot can open it, so use a strong hotspot password.
- Changes take effect after a restart.

## Stack

Raspberry Pi OS · Python 3 · Flask · NetworkManager · ifupdown · systemd `.link` files · cron

---

*The passwords, network names and MAC addresses in this repository, including in `2022/`, are placeholders (`<your-wifi-password>` and so on).*
