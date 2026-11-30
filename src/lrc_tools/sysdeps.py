"""Platform helpers for installing dependencies: OS package managers and pip flags.

Kept free of heavy imports so ``lrc_tools/__init__.py`` can use it for error hints.
"""

from __future__ import annotations

import os
import shutil
import sys
import sysconfig
from dataclasses import dataclass
from pathlib import Path

IS_LINUX = sys.platform.startswith("linux")
IS_MACOS = sys.platform.startswith("darwin")
IS_WINDOWS = sys.platform.startswith("win")


@dataclass(frozen=True)
class PackageManager:
    name: str
    install: tuple[str, ...]  # command prefix, without sudo
    needs_sudo: bool
    # Package names that differ from the generic name used by lrc-tools.
    aliases: dict[str, str]

    def package(self, generic: str) -> str:
        return self.aliases.get(generic, generic)

    def command(self, generic: str) -> list[str]:
        """Command to run non-interactively (sudo -n never prompts, so it can't hang a TUI)."""
        prefix = ["sudo", "-n"] if self.needs_sudo and not _is_root() else []
        return prefix + list(self.install) + [self.package(generic)]

    def hint(self, generic: str) -> str:
        """Command for the user to type in a terminal."""
        prefix = "sudo " if self.needs_sudo and not _is_root() else ""
        return prefix + " ".join(self.install) + " " + self.package(generic)


# Order matters: first match wins (e.g. a Fedora box may also have apt-get from a toolbox image).
_LINUX_MANAGERS = [
    PackageManager("pacman", ("pacman", "-S", "--needed", "--noconfirm"), True, {}),
    PackageManager("apt", ("apt-get", "install", "-y"), True, {}),
    PackageManager("dnf", ("dnf", "install", "-y"), True, {}),
    PackageManager("zypper", ("zypper", "--non-interactive", "install"), True, {}),
    PackageManager("apk", ("apk", "add"), True, {}),
]
_BREW = PackageManager("brew", ("brew", "install"), False, {})
_WINGET = PackageManager(
    "winget",
    ("winget", "install", "-e", "--accept-source-agreements", "--accept-package-agreements", "--id"),
    False,
    {"ffmpeg": "Gyan.FFmpeg"},
)
_CHOCO = PackageManager("choco", ("choco", "install", "-y"), False, {})
_SCOOP = PackageManager("scoop", ("scoop", "install"), False, {})


def _is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def package_manager() -> PackageManager | None:
    """The system package manager available on this machine, if any."""
    if IS_LINUX:
        candidates = _LINUX_MANAGERS
    elif IS_MACOS:
        candidates = [_BREW]
    elif IS_WINDOWS:
        candidates = [_WINGET, _SCOOP, _CHOCO]
    else:
        candidates = []
    for pm in candidates:
        if shutil.which(pm.install[0]):
            return pm
    return None


def system_install(generic: str) -> tuple[str, list[str] | None]:
    """(hint, command) to install a system package such as ffmpeg or playerctl."""
    pm = package_manager()
    if pm is None:
        if IS_WINDOWS:
            return f"winget install {_WINGET.package(generic)}", None
        if IS_MACOS:
            return f"brew install {generic}  (https://brew.sh)", None
        return f"Install '{generic}' with your distribution's package manager", None
    return pm.hint(generic), pm.command(generic)


def in_virtualenv() -> bool:
    return sys.prefix != sys.base_prefix or bool(os.environ.get("CONDA_PREFIX"))


def externally_managed() -> bool:
    """True when pip refuses to touch this interpreter (PEP 668: Debian, Ubuntu, Fedora, Arch, Homebrew...)."""
    if in_virtualenv():
        return False
    try:
        return (Path(sysconfig.get_path("stdlib")) / "EXTERNALLY-MANAGED").is_file()
    except (KeyError, TypeError, OSError):
        return False


def pip_install_cmd() -> list[str]:
    """``python -m pip install`` with the flags this interpreter needs."""
    cmd = [sys.executable, "-m", "pip", "install"]
    if not in_virtualenv():
        cmd.append("--user")
        if externally_managed():
            cmd.append("--break-system-packages")
    return cmd
