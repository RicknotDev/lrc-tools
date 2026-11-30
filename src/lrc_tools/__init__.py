"""lrc-tools — terminal lyrics visualizer and LRC processing suite."""

from __future__ import annotations

import importlib
import io
import os
import sys
from types import ModuleType

__version__ = "0.6.0"

if os.name == "nt" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True,
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True,
        )
__all__ = [
    "__version__", "check_optional", "print_missing_optional",
    "AppState", "Dependency", "TrackEntry",
    "parse_lrc", "parse_lrc_simple", "write_lrc", "format_timestamp",
    "parse_metadata", "validate_lrc", "repair_lrc", "offset_timestamps",
    "merge_lrc", "split_lrc",
    "get_audio_duration", "find_audio_for_lrc", "find_lrc_for_audio", "get_audio_files",
    "export_srt", "export_json", "import_srt", "import_json",
    "backup_file",
]


def print_missing_optional(
    package_name: str, install_hint: str, description: str | None = None
) -> None:
    message = f"'{package_name}' is not installed"
    if description:
        message += f" — needed for {description}."
    print(message, file=sys.stderr)
    print(f"  Install it with: {install_hint}", file=sys.stderr)
    # Distro packages exist only for some of these, mostly on Arch (some in the AUR).
    if sys.platform.startswith("linux"):
        from lrc_tools.sysdeps import package_manager

        pm = package_manager()
        arch_pkgs = {"textual": "python-textual", "librosa": "python-librosa", "mutagen": "python-mutagen"}
        if pm and pm.name == "pacman" and package_name in arch_pkgs:
            print(f"  Or: sudo pacman -S {arch_pkgs[package_name]}", file=sys.stderr)


def check_optional(
    package_name: str, install_hint: str, description: str | None = None
) -> ModuleType | None:
    try:
        return importlib.import_module(package_name)
    except ImportError:
        print_missing_optional(package_name, install_hint, description)
        return None
