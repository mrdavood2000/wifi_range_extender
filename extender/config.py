"""The extender's settings: the upstream Wi-Fi it joins and the hotspot it broadcasts.

They live in one plain-text file of four lines, shared by the web panel and the boot job:

    upstream SSID
    upstream password
    hotspot SSID
    hotspot password
"""

import os
from dataclasses import dataclass

HOME = os.environ.get("EXTENDER_HOME", "/home/pi/wifi_range_extender")
CONFIG_PATH = os.path.join(HOME, "config")


@dataclass(frozen=True)
class Network:
    ssid: str
    password: str


@dataclass(frozen=True)
class Settings:
    uplink: Network
    hotspot: Network


def check(network):
    """Return a list of problems with a network's SSID and password (empty if valid).

    WPA2-PSK limits: SSID 1-32 bytes, passphrase 8-63 printable ASCII characters.
    Line breaks are refused because each value ends up on one line of a system file.
    """
    problems = []
    ssid_bytes = len(network.ssid.encode("utf-8"))
    if not 1 <= ssid_bytes <= 32:
        problems.append("The network name must be 1 to 32 bytes long.")
    if any(ch in network.ssid for ch in "\r\n\0"):
        problems.append("The network name cannot contain line breaks.")
    if not 8 <= len(network.password) <= 63:
        problems.append("The password must be 8 to 63 characters long.")
    if not all(32 <= ord(ch) <= 126 for ch in network.password):
        problems.append("The password may only use printable ASCII characters.")
    return problems


def load(path=None):
    path = path or CONFIG_PATH
    with open(path, encoding="utf-8") as f:
        lines = [line.rstrip("\r\n") for line in f]
    if len(lines) < 4:
        raise ValueError(f"{path}: expected 4 lines, found {len(lines)}")
    return Settings(Network(lines[0], lines[1]), Network(lines[2], lines[3]))


def save(settings, path=None):
    """Write the settings atomically, so a power cut never leaves a half-written file."""
    path = path or CONFIG_PATH
    for network in (settings.uplink, settings.hotspot):
        problems = check(network)
        if problems:
            raise ValueError(" ".join(problems))
    text = "\n".join([settings.uplink.ssid, settings.uplink.password,
                      settings.hotspot.ssid, settings.hotspot.password]) + "\n"
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
