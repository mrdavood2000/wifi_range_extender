"""The two places the code touches the operating system."""

import os
import subprocess


def write_root_file(path, text, mode):
    """Replace a system file atomically with the given permissions (run as root)."""
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def reboot():
    subprocess.run(["systemctl", "reboot"], check=False)
