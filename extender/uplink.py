"""Upstream Wi-Fi: the USB dongle (interface `tplink`) joins the existing network.

The dongle is configured through ifupdown's /etc/network/interfaces. NetworkManager
leaves interfaces listed there alone, so the two sides never fight over the dongle.
"""

from .config import Network
from .system import write_root_file

INTERFACE = "tplink"
INTERFACES_PATH = "/etc/network/interfaces"


def render(network):
    return (
        "source-directory /etc/network/interfaces.d\n"
        f"auto {INTERFACE}\n"
        f"iface {INTERFACE} inet dhcp\n"
        f"        wpa-ssid {network.ssid}\n"
        f"        wpa-psk  {network.password}\n"
    )


def parse(text):
    """Read the SSID and password back from an interfaces file, or None if absent."""
    ssid = password = None
    for line in text.splitlines():
        key, _, value = line.strip().partition(" ")
        if key == "wpa-ssid":
            ssid = value.strip()
        elif key == "wpa-psk":
            password = value.strip()
    if ssid is None or password is None:
        return None
    return Network(ssid, password)


def current(path=None):
    path = path or INTERFACES_PATH
    try:
        with open(path, encoding="utf-8") as f:
            return parse(f.read())
    except FileNotFoundError:
        return None


def install(network, path=None):
    path = path or INTERFACES_PATH
    write_root_file(path, render(network), mode=0o600)
