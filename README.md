# lrc-tools

```
  _      ____   ___    _____           _
 | |    |___ \ / _ \  |_   _|_ _  ___| |_
 | |      __) | | | |   | |/ _` |/ _ \ __|
 | |___  / __/| |_| |   | | (_| |  __/ |_
 |_____|_____| \___/    |_|\__,_|\___|\__|
```

Fetch, process, and visualize synced lyrics (`.lrc`) from your terminal.

[![CI](https://img.shields.io/github/actions/workflow/status/RicknotDev/lrc-tools/ci.yml?branch=main&label=CI)](https://github.com/RicknotDev/lrc-tools/actions)
[![Release](https://img.shields.io/github/v/release/RicknotDev/lrc-tools)](https://github.com/RicknotDev/lrc-tools/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20windows-informational)](#)

---

## Try it now

```bash
pip install "lrc-tools[fetch,tui] @ git+https://github.com/RicknotDev/lrc-tools.git"
lrc-tools
```

Getting `externally-managed-environment` or `requires a different Python`? Use the [install scripts](#install-scripts-recommended) below: they pick a suitable Python and set up an isolated environment for you.

No Python? Grab a standalone binary from the [latest release](https://github.com/RicknotDev/lrc-tools/releases/latest).

Pick your music folder in the TUI, fetch lyrics, process them, and see them in real time — all without leaving the terminal.

---

## What is this?

Three operations, one toolkit:

| Step | Tool | What it does |
|------|------|-------------|
| 1 | `lrc-fetch` | Batch-download synced `.lrc` lyrics from [LRCLIB](https://lrclib.net) for your music library |
| 2 | `lrc-processor` | Convert `.lrc` to word-level `.wlrc` — split phrases, detect onsets, adjust timing |
| 3 | `lrc-vis` | Real-time lyric visualizer while music plays (MPRIS / mpv / ffplay) |

Everything is also available through the interactive TUI: `lrc-tools` opens a menu where you configure paths, fetch, process, and visualize without typing commands.

---

## Installation

### Requirements

- **Python 3.10+**
- **ffmpeg / ffprobe** (all platforms — used for audio analysis and playback)
- **playerctl** (Linux only — used for MPRIS media player integration)

### pip from GitHub (Linux / macOS / Windows)

lrc-tools is not published on PyPI; install it straight from this repository:

```bash
pip install "lrc-tools @ git+https://github.com/RicknotDev/lrc-tools.git"

# Recommended extras: lyrics fetching (mutagen, syncedlyrics) + TUI (textual):
pip install "lrc-tools[fetch,tui] @ git+https://github.com/RicknotDev/lrc-tools.git"

# Everything, including librosa onset detection (heavy: pulls numba/llvmlite):
pip install "lrc-tools[full] @ git+https://github.com/RicknotDev/lrc-tools.git"

# A specific version:
pip install "lrc-tools[full] @ git+https://github.com/RicknotDev/lrc-tools.git@v0.6.0"
```

> Windows: works best in PowerShell or Windows Terminal. For best experience install `ffmpeg` via `winget install ffmpeg`.
>
> **Note:** If `lrc-tools` commands are not found after `pip install --user`, the Python `Scripts` directory is not in your PATH. The install script (`install.ps1`) adds it automatically. Otherwise run:
> ```powershell
> $scripts = py -3 -c "import os, sysconfig; print(sysconfig.get_path('scripts', os.name + '_user'))"
> $env:Path += ";$scripts"
> [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";$scripts", "User")
> ```
> Then restart your terminal.

> **macOS:** Works out of the box on Intel and Apple Silicon. Install dependencies via Homebrew:
> ```bash
> brew install ffmpeg
> # Optional: for audio playback in the visualizer
> brew install mpv
> ```
> The visualizer auto-detects Music.app and Spotify via AppleScript.

### Binary release

Download a standalone executable from the [Releases page](https://github.com/RicknotDev/lrc-tools/releases) — no Python needed.
Each release ships `lrc-tools`, `lrc-fetch`, `lrc-processor` and `lrc-vis` for Linux (x86_64), macOS (Apple Silicon) and Windows (x86_64).
On Linux/macOS make it executable first: `chmod +x lrc-tools-linux-x86_64`.

### Install scripts (recommended)

The scripts find a Python 3.10+ interpreter and choose where to install:

- inside the active virtualenv / conda env, if there is one;
- otherwise, when the system Python is "externally managed" (PEP 668: Debian, Ubuntu, Fedora, Arch, Homebrew…), with `pipx` if available, or in a private venv at `~/.local/share/lrc-tools/venv` with the commands linked into `~/.local/bin`;
- otherwise with `pip --user`.

**Linux / macOS / WSL**

```bash
curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash

# Options go after `bash -s --`:
curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash -s -- --full
```

**Windows (PowerShell)**

```powershell
iwr -useb https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.ps1 | iex
```

Windows needs [git](https://git-scm.com/download/win) for the one-liner (`winget install Git.Git`). The script uses the `python` on your PATH (falling back to the `py` launcher) and adds that Python's user `Scripts` folder to your PATH.

**From a clone** (editable install, handy for development):

```bash
./setup.sh                 # or: bash install.sh
./setup.sh --full          # include librosa
./setup.sh --minimal       # base dependencies only
```
```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Full
```

You can also run the tools from a clone without installing anything: `python lrc-tools`, `python lrc-fetch`, `python lrc-processor`, `python lrc-vis` (dependencies must be importable).

---

## Commands

| Command | Entry point | What it does |
|---------|-------------|-------------|
| `lrc-tools` | `lrc_tools.cli.tui:main` | Interactive TUI (rich menu if Textual missing) |
| `lt` | same | Alias for `lrc-tools` |
| `lrc-fetch` | `lrc_tools.cli.fetch:main` | Batch-download `.lrc` from LRCLIB |
| `lrc-processor` | `lrc_tools.cli.process:main` | Split phrases, generate word-level `.wlrc` |
| `lrc-vis` | `lrc_tools.cli.vis:main` | Real-time visualizer in the terminal |

All commands accept `--help` for full options and `--version`.

### `lrc-tools` (TUI)

The interactive menu fits in an 80×24 terminal and shows a **"next step"** hint in the status panel (pick a folder → fetch → process → visualize). Press `?` inside the TUI for the full shortcut list.

| Key | Action |
|-----|--------|
| `f` / `2` | Fetch lyrics from LRCLIB |
| `p` / `3` | Process `.lrc` → `.wlrc` |
| `v` / `4` | Pick a song and open the visualizer (type to filter, `Enter` launches the first match) |
| `c` / `5` | **Check lyrics**: validate every `.lrc`, repair duplicates/unsorted lines (a `.bak` is kept) |
| `r` | Quick mode: fetch + process in one go |
| `1`, `6`–`9`, `0` | Setup wizard, download songs, paths, dependencies, settings, delete lyrics |
| `?` | Shortcut reference |
| `q` | Quit |

While a fetch/process task runs, the screen shows elapsed time; `c` cancels it and `Esc` asks before leaving a running task.

### `lrc-fetch`

```
usage: lrc-fetch --audio-dir DIR --output-dir DIR [options]

Options:
  --audio-dir DIR          Music folder to scan for audio files
  --output-dir DIR         Where to save .lrc files
  --search-threads N       Parallel search queries (default: cpu count)
  --download-threads N     Parallel download workers (default: cpu count)
  --overwrite              Overwrite existing .lrc files
  --no-preserve-structure  Flatten output (don't mirror audio-dir structure)
  --dry-run                Show what would be fetched without downloading
```

### `lrc-processor`

```
usage: lrc-processor --lrc-dir DIR --output-dir DIR [options]

Options:
  --lrc-dir DIR                Folder with .lrc files
  --audio-dir DIR              Audio files for onset detection
  --output-dir DIR             Output folder for processed files
  --wlrc                       Generate word-level .wlrc
  --overwrite                  Overwrite existing files
  --no-require-audio           Skip files without matching audio
  --max-phrase-duration SEC    Maximum seconds per phrase
  --min-phrase-duration SEC    Minimum seconds per phrase
  --max-words N                Max words per phrase before splitting
```

### `lrc-vis`

```
usage: lrc-vis --lrc-dir DIR [options]

Options:
  --lrc-dir DIR          Folder with .lrc/.wlrc files
  --audio-dir DIR        Auto-select matching track
  --wlrc                 Use word-level rendering
  --font FONT            Font name (block / compact)
  --custom-fonts DIR     Custom font directory
  --refresh-rate SEC     Visualizer refresh interval
```

---

## Examples

### 1. Fetch lyrics for your whole music library

```bash
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw
```

### 2. Fetch with dry-run first

```bash
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw --dry-run
```

### 3. Convert raw lyrics to word-level (with onset detection)

```bash
lrc-processor --lrc-dir ~/lyrics/raw --audio-dir ~/Music --output-dir ~/lyrics/processed --wlrc
```

### 4. Visualize while a song plays

```bash
# Start playing any song in your media player (Spotify, mpv, VLC…)
lrc-vis --lrc-dir ~/lyrics/processed --wlrc
```

### 5. Validate and repair a damaged LRC file

```bash
python3 -c "
from lrc_tools.parser import validate_lrc, repair_lrc
import sys
errors = validate_lrc('broken.lrc')
if errors:
    repair_lrc('broken.lrc', 'fixed.lrc')
    print('Repaired', len(errors), 'errors')
"
```

### 6. Export to SRT subtitles

```bash
python3 -c "from lrc_tools.exporters import export_srt; export_srt('song.lrc', 'song.srt')"
```

### 7. Shift all timestamps by +2 seconds

```bash
python3 -c "from lrc_tools.parser import offset_timestamps; offset_timestamps('song.lrc', 'shifted.lrc', 2.0)"
```

---

## Default paths

| What | Linux | macOS | Windows |
|------|-------|-------|---------|
| Raw lyrics | `~/.local/share/lrc-tools/lyrics/raw` | `~/Library/Application Support/lrc-tools/lyrics/raw` | `%LOCALAPPDATA%\lrc-tools\lyrics\raw` |
| Processed lyrics | `~/.local/share/lrc-tools/lyrics/processed` | `~/Library/Application Support/lrc-tools/lyrics/processed` | `%LOCALAPPDATA%\lrc-tools\lyrics\processed` |
| Config | `~/.config/lrc-tools/config.yaml` | `~/Library/Preferences/lrc-tools/config.yaml` | `%APPDATA%\lrc-tools\config.yaml` |

---

## Workflow

```
Audio files  ──→  lrc-fetch  ──→  .lrc (raw)  ──→  lrc-processor  ──→  .wlrc  ──→  lrc-vis
```

Or from the TUI: `lrc-tools` → Configure paths → Fetch → Process → Visualize.

---

## Features

| Area | Feature |
|------|---------|
| Fetch | LRCLIB provider, syncedlyrics fallback, parallel search/download, dry-run |
| Process | Phrase splitting (comma, duration, word count), word-level WLRC, onset detection |
| Visualize | Real-time display, playerctl/mpv/ffplay backends, custom ASCII fonts |
| Formats | LRC, WLRC, SRT export, JSON export/import |
| Tools | LRC validation, repair, timestamp offset, merge, split, auto-backup |
| Platform | Linux, macOS, Windows — same CLI everywhere |
| UI | Interactive TUI (textual if available, rich fallback), progress bars, colored output |

---

## Known problems & limitations

| Problem | Notes |
|---------|-------|
| **LRCLIB API rate limits** | Too many requests may return 429. Reduce `--search-threads`. |
| **syncedlyrics provider** | May return unsynced lyrics. Always check output. |
| **mpv on Windows** | IPC via `AF_UNIX` is not supported. Falls back to ffplay. |
| **playerctl** | Linux-only. On macOS the visualizer uses AppleScript for Music.app/Spotify auto-detection. |
| **ffplay position drift** | Position is estimated via monotonic time, not actual playback position. |
| **Large libraries** | Fetching 1000+ files may take several minutes. Use `--dry-run` first. |

---

## API

lrc-tools is also usable as a Python library:

```python
from lrc_tools.parser import validate_lrc, repair_lrc, offset_timestamps, merge_lrc
from lrc_tools.exporters import export_srt, export_json
from lrc_tools.importers import import_srt, import_json
from lrc_tools.splitter import split_lrc
from lrc_tools.puller import save_lyrics
```

Full API reference at [docs/api.md](docs/api.md).

---

## Development

```bash
git clone https://github.com/RicknotDev/lrc-tools
cd lrc-tools
pip install -e ".[full]"
python -m unittest discover -s tests
```

Tests cover the parser, exporters, splitter, puller, CLI, TUI, and platform helpers; CI runs them on Linux, macOS and Windows with Python 3.10–3.13.

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Docs

- [Configuration](docs/configuration.md)
- [File formats](docs/file-formats.md)
- [Troubleshooting](docs/troubleshooting.md)
- [API reference](docs/api.md)

---

## License

MIT
