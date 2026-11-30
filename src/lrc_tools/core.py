"""Shared logic for lrc-tools TUI and CLI helpers."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import sysconfig
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from glob import escape as glob_escape
from pathlib import Path
from typing import Any

from lrc_tools import sysdeps
from lrc_tools.audio import AUDIO_EXTENSIONS

IS_LINUX = sys.platform.startswith("linux")
IS_MACOS = sys.platform.startswith("darwin")
IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    _XDG_CONFIG = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    _XDG_DATA = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
elif IS_MACOS:
    _XDG_CONFIG = Path.home() / "Library" / "Preferences"
    _XDG_DATA = Path.home() / "Library" / "Application Support"
else:
    _XDG_CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    _XDG_DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))

CONFIG_DIR = _XDG_CONFIG / "lrc-tools"
DATA_DIR = _XDG_DATA / "lrc-tools"
LYRICS_RAW = DATA_DIR / "lyrics" / "raw"
LYRICS_PROCESSED = DATA_DIR / "lyrics" / "processed"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
# YouTube cookies (Netscape cookies.txt) passed to spotdl when present.
YOUTUBE_COOKIES = CONFIG_DIR / "cookies.txt"
STATE_FILE = CONFIG_DIR / ".setup_done"
BIN_DIR = Path.home() / ".local" / "bin"

_COUNT_CACHE: dict[tuple[str, str], tuple[float, int]] = {}
_DEP_CACHE: tuple[float, list[Dependency]] | None = None
_COUNT_CACHE_TTL = 8.0
_DEP_CACHE_TTL = 30.0
_cache_lock = threading.Lock()


def repo_root() -> Path | None:
    env = os.environ.get("LRC_TOOLS_REPO")
    if env:
        p = Path(env).expanduser().resolve()
        if (p / "setup.sh").is_file():
            return p
    return None


@dataclass
class TrackEntry:
    path: Path
    label: str


@dataclass
class Dependency:
    label: str
    key: str
    present: bool
    critical: bool
    install_hint: str
    install_cmd: list[str] | None


@dataclass
class AppState:
    music_dir: Path
    lyrics_raw: Path = LYRICS_RAW
    lyrics_processed: Path = LYRICS_PROCESSED
    config: Path = CONFIG_FILE

    def to_dict(self) -> dict:
        return {
            "music_dir": str(self.music_dir),
            "lyrics_raw": str(self.lyrics_raw),
            "lyrics_processed": str(self.lyrics_processed),
            "config": str(self.config),
        }

    @classmethod
    def from_dict(cls, data: dict) -> AppState:
        return cls(
            music_dir=Path(data.get("music_dir", Path.home() / "Music")).expanduser(),
            lyrics_raw=Path(data.get("lyrics_raw", LYRICS_RAW)),
            lyrics_processed=Path(data.get("lyrics_processed", LYRICS_PROCESSED)),
            config=Path(data.get("config", CONFIG_FILE)),
        )


def load_state() -> AppState | None:
    if not STATE_FILE.is_file():
        return None
    try:
        return AppState.from_dict(json.loads(STATE_FILE.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError, TypeError):
        return None


def save_state(state: AppState) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")


def default_state() -> AppState:
    existing = load_state()
    if existing:
        return existing
    music = Path.home() / "Music"
    return AppState(music_dir=music)


def ensure_lyrics_dirs() -> None:
    LYRICS_RAW.mkdir(parents=True, exist_ok=True)
    LYRICS_PROCESSED.mkdir(parents=True, exist_ok=True)


def _cached_count(key: tuple[str, str], compute: Callable[[], int]) -> int:
    global _COUNT_CACHE
    now = time.monotonic()
    with _cache_lock:
        cached = _COUNT_CACHE.get(key)
        if cached and (now - cached[0]) < _COUNT_CACHE_TTL:
            return cached[1]
    value = compute()
    with _cache_lock:
        _COUNT_CACHE[key] = (now, value)
    return value


def count_audio(directory: Path) -> int:
    if not directory.is_dir():
        return 0

    def _compute() -> int:
        total = 0
        for _root, _dirs, files in os.walk(directory):
            for name in files:
                if Path(name).suffix.lower() in AUDIO_EXTENSIONS:
                    total += 1
        return total

    return _cached_count(("audio", str(directory.resolve())), _compute)


def count_files(directory: Path, pattern: str) -> int:
    if not directory.is_dir():
        return 0
    return _cached_count(
        (f"files:{pattern}", str(directory.resolve())),
        lambda: sum(1 for _ in directory.rglob(pattern)),
    )


def _which(name: str) -> str | None:
    path = shutil.which(name)
    if path or not IS_WINDOWS:
        return path
    # pip --user puts scripts in folders that are often missing from PATH on Windows.
    # pipx uses ~/.local/bin, which also needs a new terminal before it is on PATH.
    user_base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Python"
    folders = [Path(sysconfig.get_path("scripts")), *user_base.glob("*/Scripts"),
               Path.home() / ".local" / "bin"]
    for folder in folders:
        for candidate in (folder / name, folder / f"{name}.exe"):
            if candidate.is_file():
                return str(candidate)
    return None


def command_exists(name: str) -> bool:
    return _which(name) is not None


def find_command(name: str) -> str:
    return _which(name) or name


def python_importable(module: str) -> bool:
    try:
        r = subprocess.run(
            [sys.executable, "-c", f"import {module}"],
            capture_output=True,
            timeout=15,
        )
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def textual_available() -> bool:
    return python_importable("textual")


def scan_dependencies() -> list[Dependency]:
    global _DEP_CACHE

    now = time.monotonic()
    with _cache_lock:
        if _DEP_CACHE and (now - _DEP_CACHE[0]) < _DEP_CACHE_TTL:
            return list(_DEP_CACHE[1])

    spotdl_install_cmd = (
        ["pipx", "install", "spotdl"] if command_exists("pipx") else None
    )
    pip_cmd = sysdeps.pip_install_cmd()

    if IS_LINUX:
        playerctl_install_hint, playerctl_install_cmd = sysdeps.system_install("playerctl")
    elif IS_MACOS:
        playerctl_install_hint = "No hace falta en macOS (se usa AppleScript con Music/Spotify)"
        playerctl_install_cmd = None
    else:
        playerctl_install_hint = "No disponible en Windows"
        playerctl_install_cmd = None

    ffmpeg_install_hint, ffmpeg_install_cmd = sysdeps.system_install("ffmpeg")

    # Python deps (PyYAML included) go into the running interpreter, never through the
    # OS package manager, which may target another Python.
    def pip_dep(label: str, module: str, critical: bool, package: str | None = None) -> Dependency:
        package = package or module
        return Dependency(label, module, python_importable(module), critical,
                          f"{' '.join(pip_cmd)} {package}", pip_cmd + [package])

    deps = [
        Dependency(
            "playerctl" if IS_LINUX else "playerctl (MPRIS)",
            "playerctl",
            IS_LINUX and command_exists("playerctl"),
            IS_LINUX,
            playerctl_install_hint,
            playerctl_install_cmd,
        ),
        Dependency(
            "ffmpeg / ffprobe",
            "ffmpeg",
            command_exists("ffprobe"),
            True,
            ffmpeg_install_hint,
            ffmpeg_install_cmd,
        ),
        pip_dep("PyYAML", "yaml", True, package="PyYAML"),
        pip_dep("mutagen", "mutagen", False),
        pip_dep("syncedlyrics", "syncedlyrics", False),
        pip_dep("librosa", "librosa", False),
        pip_dep("textual (TUI)", "textual", True),
        Dependency(
            "spotdl (descargador)",
            "spotdl",
            command_exists("spotdl"),
            False,
            "pipx install spotdl  # recomendado",
            spotdl_install_cmd,
        ),
    ]
    with _cache_lock:
        _DEP_CACHE = (now, deps)
    return list(deps)


def critical_deps_ok(*, include_tui: bool = False) -> bool:
    return all(
        d.present
        for d in scan_dependencies()
        if d.critical and (include_tui or d.key != "textual")
    )


_TOOL_MODULES = {
    "lrc-fetch": "lrc_tools.cli.fetch",
    "lrc-processor": "lrc_tools.cli.process",
    "lrc-vis": "lrc_tools.cli.vis",
}


def tools_installed() -> bool:
    # Outside a clone the package is installed already (lrc_tool_cmd can always run it).
    return repo_root() is None or (BIN_DIR / "lrc-fetch").is_file() or command_exists("lrc-fetch")


def lrc_tool_cmd(name: str) -> list[str]:
    """Command that runs one of the CLIs: the installed script, or this Python with -m."""
    path = _which(name)
    if path:
        return [path]
    local = BIN_DIR / name
    if local.is_file():
        return [str(local)]
    # The scripts folder is often missing from PATH (pip --user, Windows); the package
    # itself is importable because this code is running.
    return [sys.executable, "-m", _TOOL_MODULES[name]]


def config_yaml(use_onset: bool = False) -> str:
    onset = "true" if use_onset else "false"
    return f"""# lrc-tools
processor:
  max_phrase_duration: 2.5
  max_words_per_phrase: 8
  split_on_commas: true
  use_onset_detection: {onset}
  onset_blend_factor: 0.5

puller:
  search_threads: 4
  download_threads: 4
  preserve_structure: true
  prefer_synced: true
  overwrite: false
  # Songs without lyrics online: transcribe them with Whisper (needs: pip install "lrc-tools[ai]")
  ai_transcribe: false
  ai_model: large-v3

visualizer:
  default_font: block
  refresh_rate: 0.05
  word_display_time: 0.3
  clear_screen: true
"""


def ensure_config(use_onset: bool | None = None) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        onset = use_onset if use_onset is not None else python_importable("librosa")
        CONFIG_FILE.write_text(config_yaml(onset), encoding="utf-8")
    root = repo_root()
    if root:
        src = root / "custom_fonts.json"
        dst = CONFIG_DIR / "custom_fonts.json"
        if src.is_file() and not dst.exists():
            shutil.copy2(src, dst)


def run_setup_script(on_line: Callable[[str], None] | None = None) -> int:
    root = repo_root()
    if not root:
        raise FileNotFoundError("No se encontró el repo de lrc-tools (definí LRC_TOOLS_REPO).")
    if IS_WINDOWS:
        ps = shutil.which("pwsh") or shutil.which("powershell") or "powershell"
        script = root / "install.ps1"
        return run_command(
            [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
             "-Python", sys.executable],
            on_line=on_line,
        )
    setup = root / "setup.sh"
    return run_command(["bash", str(setup), "--python", sys.executable], on_line=on_line)


def run_command(cmd: list[str], *, on_line: Callable[[str], None] | None = None) -> int:
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    except OSError as e:
        raise FileNotFoundError(f"Command not found: {cmd[0]}") from e
    assert proc.stdout is not None
    for line in proc.stdout:
        if on_line:
            on_line(line.rstrip("\n"))
    return proc.wait()


def normalize_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def validate_music_dir(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "La ruta no existe"
    if not path.is_dir():
        return False, "No es un directorio"
    return True, "ok"


def download_music_dir() -> Path:
    path = Path.home() / "Music"
    path.mkdir(parents=True, exist_ok=True)
    return path


def spotdl_cmd(url: str) -> list[str]:
    clean_url = url.strip()
    if not clean_url:
        raise ValueError("Ingresá un link válido para descargar")
    target = download_music_dir()
    # Fall back to plain YouTube when YouTube Music fails or blocks the request.
    cmd = [find_command("spotdl"), "download", clean_url, "--output", str(target)]
    # YouTube often answers "Sign in to confirm you're not a bot"; cookies of a logged-in
    # browser session get around it.
    if YOUTUBE_COOKIES.is_file():
        cmd += ["--cookie-file", str(YOUTUBE_COOKIES)]
    # Fall back to plain YouTube when YouTube Music fails or blocks the request.
    return cmd + ["--audio", "youtube-music", "youtube"]


def _spotdl_local_binary(name: str) -> bool:
    """spotdl keeps its own ffmpeg/deno in ~/.spotdl (``--download-ffmpeg/--download-deno``)."""
    return (Path.home() / ".spotdl" / (name + (".exe" if IS_WINDOWS else ""))).is_file()


def spotdl_needs_deno() -> bool:
    """yt-dlp needs a JavaScript runtime (Deno) for YouTube; without it spotdl fails with
    ``AudioProviderError: YT-DLP download error``."""
    return not (command_exists("deno") or _spotdl_local_binary("deno"))


def spotdl_needs_ffmpeg() -> bool:
    return not (command_exists("ffmpeg") or _spotdl_local_binary("ffmpeg"))


def spotdl_upgrade_cmds() -> list[list[str]]:
    """Alternatives to update spotdl and the yt-dlp it uses (old yt-dlp breaks when YouTube changes)."""
    cmds: list[list[str]] = []
    if command_exists("pipx"):
        cmds.append([find_command("pipx"), "runpip", "spotdl", "install", "-U", "spotdl", "yt-dlp"])
    cmds.append(sysdeps.pip_install_cmd() + ["-U", "spotdl", "yt-dlp"])
    return cmds


# spotdl exits with 0 even when every song failed, so the output is the only signal.
SPOTDL_ERROR_MARKERS = ("AudioProviderError", "LookupError", "DownloaderError",
                        "FFmpegError", "An error occurred")


def spotdl_output_failed(lines: list[str]) -> bool:
    return any(marker in line for line in lines for marker in SPOTDL_ERROR_MARKERS)


_YOUTUBE_BLOCK_MARKERS = ("not a bot", "HTTP Error 429", "--cookies-from-browser")


def youtube_blocked(lines: list[str]) -> bool:
    """YouTube rejected the request (bot check / rate limit); updating won't help, cookies will."""
    return any(marker in line for line in lines for marker in _YOUTUBE_BLOCK_MARKERS)


def music_dir_candidates() -> list[Path]:
    raw = [
        Path.home() / "Music",
        Path.home() / "Música",
        Path.home() / "music",
        Path.home() / "Music" / "iTunes",
        Path.home() / "Music" / "Music",
        Path.home() / "Music" / "Spotify",
        Path.home() / "Downloads",
    ]
    if IS_LINUX:
        raw.extend([Path("/mnt"), Path("/media") / os.environ.get("USER", "")])
    seen: set[Path] = set()
    out: list[Path] = []
    for p in raw:
        try:
            r = p.expanduser().resolve()
        except OSError:
            continue
        if r in seen:
            continue
        seen.add(r)
        if r.is_dir():
            out.append(r)
    return out


def list_subdirs(path: Path) -> list[Path]:
    if not path.is_dir():
        return []
    dirs = [p for p in path.iterdir() if p.is_dir() and not p.name.startswith(".")]
    return sorted(dirs, key=lambda p: p.name.lower())


def config_summary() -> dict[str, str]:
    defaults = {
        "preserve_structure": "true",
        "search_threads": "5",
        "download_threads": "5",
        "use_onset_detection": "false",
        "default_font": "block",
    }
    if not CONFIG_FILE.is_file():
        return {**defaults, "_status": "sin archivo (se creará al guardar)"}

    try:
        import yaml

        with open(CONFIG_FILE, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except Exception:
        return {**defaults, "_status": "config.yaml presente (no se pudo leer)"}

    puller = data.get("puller") or {}
    processor = data.get("processor") or {}
    visualizer = data.get("visualizer") or {}
    return {
        "_status": "ok",
        "preserve_structure": str(puller.get("preserve_structure", True)).lower(),
        "search_threads": str(puller.get("search_threads", 5)),
        "download_threads": str(puller.get("download_threads", 5)),
        "use_onset_detection": str(processor.get("use_onset_detection", False)).lower(),
        "default_font": str(visualizer.get("default_font", "block")),
    }


def update_config(section: str, **values) -> None:
    """Set keys in one section of the user's config.yaml, keeping the rest of the file."""
    import yaml

    data = {}
    if CONFIG_FILE.is_file():
        with open(CONFIG_FILE, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    data.setdefault(section, {}).update(values)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        f.write("# lrc-tools\n")
        yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)


def is_first_run() -> bool:
    return not STATE_FILE.is_file()


def _config_args(state: AppState) -> list[str]:
    return ["--config", str(state.config)] if state.config.is_file() else []


def fetch_cmd(state: AppState) -> list[str]:
    # Thread counts come from config.yaml (puller.search_threads / download_threads).
    return [
        *lrc_tool_cmd("lrc-fetch"),
        "--audio-dir",
        str(state.music_dir),
        "--output-dir",
        str(state.lyrics_raw),
        *_config_args(state),
        # The TUI downloads the Whisper model only after the user confirms it there.
        "--ai-no-download",
        "-y",
    ]


def process_cmd(state: AppState) -> list[str]:
    return [
        *lrc_tool_cmd("lrc-processor"),
        "--lrc-dir",
        str(state.lyrics_raw),
        "--audio-dir",
        str(state.music_dir),
        "--output-dir",
        str(state.lyrics_processed),
        *_config_args(state),
        "--wlrc",
    ]


def list_tracks(
    lyrics_dir: Path,
    *,
    extension: str = ".wlrc",
) -> list[TrackEntry]:
    if not lyrics_dir.is_dir():
        return []
    entries: list[TrackEntry] = []
    for path in sorted(lyrics_dir.rglob(f"*{extension}"), key=lambda p: str(p).lower()):
        try:
            label = str(path.relative_to(lyrics_dir))
        except ValueError:
            label = path.name
        entries.append(TrackEntry(path=path, label=label))
    return entries


def vis_cmd(
    state: AppState,
    lrc_file: Path | None = None,
    *,
    play_audio: bool | None = None,
) -> list[str]:
    cmd = [
        *lrc_tool_cmd("lrc-vis"),
        "--lrc-dir",
        str(state.lyrics_processed),
        "--wlrc",
        *_config_args(state),
        "--audio-dir",
        str(state.music_dir),
    ]
    if lrc_file is not None:
        cmd.extend(["--lrc-file", str(lrc_file.resolve()), "--pin"])
        if play_audio is not False:
            cmd.append("--play")
    elif play_audio:
        cmd.append("--play")
    return cmd


def backup_file(path: Path, backup_dir: Path | None = None) -> Path | None:
    if not path.is_file():
        return None
    dst = backup_dir or path.parent
    dst.mkdir(parents=True, exist_ok=True)
    backup_path = dst / f"{path.name}.bak"
    shutil.copy2(path, backup_path)
    return backup_path


def delete_track(state: AppState, track_path: Path) -> bool:
    deleted_any = False

    if track_path.is_file():
        track_path.unlink()
        deleted_any = True

    try:
        rel = track_path.relative_to(state.lyrics_processed)
        lrc_path = state.lyrics_raw / rel.with_suffix(".lrc")
    except ValueError:
        lrc_path = state.lyrics_raw / track_path.with_suffix(".lrc").name

    if not lrc_path.is_file() and state.lyrics_raw.is_dir():
        # Processed files may sit in another folder layout than raw ones (raw mirrors
        # the music folders); fall back to the first raw .lrc with the same name.
        lrc_path = next(state.lyrics_raw.rglob(f"{glob_escape(track_path.stem)}.lrc"), lrc_path)

    if lrc_path.is_file():
        lrc_path.unlink()
        deleted_any = True

    return deleted_any


def delete_all_lyrics(state: AppState) -> tuple[int, int]:
    lrc_count = 0
    wlrc_count = 0

    if state.lyrics_raw.is_dir():
        for p in list(state.lyrics_raw.rglob("*.lrc")):
            p.unlink()
            lrc_count += 1

    if state.lyrics_processed.is_dir():
        for p in list(state.lyrics_processed.rglob("*.wlrc")):
            p.unlink()
            wlrc_count += 1

    return lrc_count, wlrc_count


def system_stats(state: AppState) -> dict[str, str | int | bool]:
    ensure_lyrics_dirs()
    return {
        "music_dir": str(state.music_dir),
        "audio": count_audio(state.music_dir),
        "lrc": count_files(state.lyrics_raw, "*.lrc"),
        "wlrc": count_files(state.lyrics_processed, "*.wlrc"),
        "tools": tools_installed(),
        "config": CONFIG_FILE.is_file(),
        "deps_ok": critical_deps_ok(include_tui=True),
    }


def sidebar_snapshot(state: AppState) -> dict[str, Any]:
    stats = system_stats(state)
    deps = scan_dependencies()
    return {
        "stats": stats,
        "missing": [d.label for d in deps if not d.present and d.critical],
    }
