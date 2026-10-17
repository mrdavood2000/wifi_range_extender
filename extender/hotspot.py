"""Hotspot: the Pi's built-in Wi-Fi (interface `intel`) broadcasts its own network.

It is a NetworkManager access-point connection with shared IPv4, so NetworkManager
runs DHCP for the clients and NATs their traffic out through the dongle.
"""

import configparser

from .config import Network
from .system import write_root_file

INTERFACE = "intel"
CONNECTION_ID = "intel-extender"
CONNECTION_UUID = "7b13be08-5bca-42fe-99db-44244c92b7de"
CONNECTION_PATH = f"/etc/NetworkManager/system-connections/{CONNECTION_ID}.nmconnection"


def render(network):
    return (
        "[connection]\n"
        f"id={CONNECTION_ID}\n"
        f"uuid={CONNECTION_UUID}\n"
        "type=wifi\n"
        f"interface-name={INTERFACE}\n"
        "permissions=\n"
        "\n"
        "[wifi]\n"
        "band=bg\n"
        "mac-address-blacklist=\n"
        "mode=ap\n"
        f"ssid={network.ssid}\n"
        "\n"
        "[wifi-security]\n"
        "key-mgmt=wpa-psk\n"
        f"psk={network.password}\n"
        "\n"
        "[ipv4]\n"
        "dns-search=\n"
        "method=shared\n"
        "\n"
        "[ipv6]\n"
        "addr-gen-mode=stable-privacy\n"
        "dns-search=\n"
        "method=auto\n"
    )


def parse(text):
    """Read the SSID and password back from a connection file, or None if absent."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(text)
        return Network(parser["wifi"]["ssid"], parser["wifi-security"]["psk"])
    except (configparser.Error, KeyError):
        return None


def current(path=None):
    path = path or CONNECTION_PATH
    try:
        with open(path, encoding="utf-8") as f:
            return parse(f.read())
    except FileNotFoundError:
        return None


def install(network, path=None):
    path = path or CONNECTION_PATH
    # NetworkManager ignores keyfiles that are not owned by root with mode 600.
    write_root_file(path, render(network), mode=0o600)
