"""Tests for sysdeps.py: package-manager detection and pip flags (no real installs)."""

from __future__ import annotations

import sys
import unittest
from unittest import mock

from lrc_tools import sysdeps


def _which_only(*present: str):
    return lambda name: f"/usr/bin/{name}" if name in present else None


class TestPackageManager(unittest.TestCase):
    def _detect(self, *present: str, platform: str = "linux"):
        with mock.patch.multiple(
            sysdeps,
            IS_LINUX=platform == "linux",
            IS_MACOS=platform == "darwin",
            IS_WINDOWS=platform == "win32",
        ), mock.patch.object(sysdeps.shutil, "which", side_effect=_which_only(*present)):
            return sysdeps.package_manager()

    def test_linux_managers(self) -> None:
        for binary, name in [("apt-get", "apt"), ("dnf", "dnf"), ("pacman", "pacman"),
                             ("zypper", "zypper"), ("apk", "apk")]:
            with self.subTest(binary=binary):
                pm = self._detect(binary)
                self.assertIsNotNone(pm)
                self.assertEqual(pm.name, name)

    def test_linux_none(self) -> None:
        self.assertIsNone(self._detect())

    def test_macos_brew(self) -> None:
        pm = self._detect("brew", platform="darwin")
        self.assertEqual(pm.name, "brew")
        self.assertEqual(pm.command("ffmpeg"), ["brew", "install", "ffmpeg"])

    def test_windows_winget_alias(self) -> None:
        pm = self._detect("winget", "choco", platform="win32")
        self.assertEqual(pm.name, "winget")
        self.assertEqual(pm.command("ffmpeg")[-1], "Gyan.FFmpeg")

    def test_sudo_is_non_interactive(self) -> None:
        pm = self._detect("apt-get")
        with mock.patch.object(sysdeps, "_is_root", return_value=False):
            self.assertEqual(pm.command("playerctl")[:2], ["sudo", "-n"])
            self.assertTrue(pm.hint("playerctl").startswith("sudo apt-get install"))
        with mock.patch.object(sysdeps, "_is_root", return_value=True):
            self.assertEqual(pm.command("playerctl")[0], "apt-get")


class TestPipFlags(unittest.TestCase):
    def test_venv_has_no_user_flag(self) -> None:
        with mock.patch.object(sysdeps, "in_virtualenv", return_value=True):
            self.assertEqual(sysdeps.pip_install_cmd(), [sys.executable, "-m", "pip", "install"])

    def test_system_python_uses_user(self) -> None:
        with mock.patch.object(sysdeps, "in_virtualenv", return_value=False), \
             mock.patch.object(sysdeps, "externally_managed", return_value=False):
            self.assertEqual(sysdeps.pip_install_cmd()[-1], "--user")

    def test_externally_managed_python(self) -> None:
        with mock.patch.object(sysdeps, "in_virtualenv", return_value=False), \
             mock.patch.object(sysdeps, "externally_managed", return_value=True):
            cmd = sysdeps.pip_install_cmd()
            self.assertIn("--user", cmd)
            self.assertIn("--break-system-packages", cmd)


if __name__ == "__main__":
    unittest.main()
