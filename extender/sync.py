"""Boot job: bring the system files in line with the saved settings.

Runs as root at every boot. If the upstream Wi-Fi or the hotspot in the system files
differs from the settings file, it rewrites the files that differ and reboots once.
On the next boot everything matches and it does nothing.

    sudo python3 -m extender.sync            # apply and reboot if needed
    sudo python3 -m extender.sync --dry-run  # only report what differs
"""

import sys

from . import config, hotspot, uplink
from .system import reboot


def plan(settings, current_uplink, current_hotspot):
    """Return the parts ('uplink', 'hotspot') whose system file must be rewritten."""
    changes = []
    if current_uplink != settings.uplink:
        changes.append("uplink")
    if current_hotspot != settings.hotspot:
        changes.append("hotspot")
    return changes


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    settings = config.load()
    changes = plan(settings, uplink.current(), hotspot.current())
    if not changes:
        print("Settings and system files match; nothing to do.")
        return 0
    print("Out of date:", ", ".join(changes))
    if "--dry-run" in argv:
        return 0
    if "uplink" in changes:
        uplink.install(settings.uplink)
    if "hotspot" in changes:
        hotspot.install(settings.hotspot)
    reboot()
    return 0


if __name__ == "__main__":
    sys.exit(main())
