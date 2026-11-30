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
[![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macOS%20%7C%20windows-informational)](#installation)

---

## Try it now

```bash
pip install "lrc-tools[fetch,tui] @ git+https://github.com/RicknotDev/lrc-tools.git"
lrc-tools
```

Pick your music folder, fetch lyrics, process them and watch them in real time, all from one menu.

Getting `externally-managed-environment`? Use the [install scripts](#install-scripts-recommended). No Python? Grab a binary from the [latest release](https://github.com/RicknotDev/lrc-tools/releases/latest).

---

## Demo

<!--
  How to add a video: edit this file on GitHub, drag the .mp4/.mov (max 10 MB) or .gif
  into the editor, and GitHub uploads it and inserts a link. Put that link in place of
  the "Video coming soon" line of the matching section. Keep clips short (15-40 s).
-->

### Interactive TUI

<!-- DEMO VIDEO: lrc-tools TUI (setup wizard → fetch → process → visualize) -->
> 🎬 _Video coming soon: the full flow from the `lrc-tools` menu._

### Fetching lyrics

<!-- DEMO VIDEO: lrc-fetch on a music folder -->
> 🎬 _Video coming soon: `lrc-fetch` downloading lyrics for a library._

### Word-level processing

<!-- DEMO VIDEO: lrc-processor turning .lrc into .wlrc -->
> 🎬 _Video coming soon: `lrc-processor` splitting phrases into word timings._

### Real-time visualizer

<!-- DEMO VIDEO: lrc-vis following a song -->
> 🎬 _Video coming soon: `lrc-vis` showing lyrics in sync with the music._

---

## What is this?

| Step | Tool | What it does |
|------|------|-------------|
| 1 | `lrc-fetch` | Batch-download synced `.lrc` lyrics from [LRCLIB](https://lrclib.net) (syncedlyrics as fallback) |
| 2 | `lrc-processor` | Turn `.lrc` into word-level `.wlrc`: split long phrases, optional onset detection |
| 3 | `lrc-vis` | Show the lyrics in big ASCII letters while the song plays |

```
Audio files ──→ lrc-fetch ──→ .lrc ──→ lrc-processor ──→ .wlrc ──→ lrc-vis
```

`lrc-tools` (or `lt`) wraps all three in an interactive TUI.

---

## Installation

### Requirements

- **Python 3.10+**
- **ffmpeg / ffprobe** on every platform (audio duration and playback)
- **playerctl** on Linux only (follows the song playing in Spotify, VLC, mpv…)
- Optional: **mpv** for local playback in the visualizer (ffplay is used otherwise)

| Platform | System packages |
|----------|-----------------|
| Debian / Ubuntu | `sudo apt install ffmpeg playerctl` |
| Fedora | `sudo dnf install ffmpeg playerctl` |
| Arch | `sudo pacman -S ffmpeg playerctl` |
| macOS | `brew install ffmpeg mpv` (Music.app and Spotify are detected through AppleScript) |
| Windows | `winget install ffmpeg` |

The TUI dependency screen (`8`) detects your package manager and can install these for you.

### Install scripts (recommended)

They find a Python 3.10+ and install into the active virtualenv, with `pipx`/a private venv on "externally managed" systems (PEP 668), or with `pip --user` otherwise.

**Linux / macOS / WSL**

```bash
curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash
# with librosa onset detection:
curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash -s -- --full
```

**Windows (PowerShell)** — needs [git](https://git-scm.com/download/win) (`winget install Git.Git`):

```powershell
iwr -useb https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.ps1 | iex
```

The script uses the `python` on your PATH (or the `py` launcher) and adds its user `Scripts` folder to PATH. Restart the terminal afterwards.

**From a clone**

```bash
./setup.sh             # fetch + tui extras
./setup.sh --full      # also librosa
./setup.sh --minimal   # base dependencies only
```
```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Full
```

Or run without installing: `python lrc-tools`, `python lrc-fetch`, `python lrc-processor`, `python lrc-vis`.

### pip

lrc-tools is not on PyPI; install it from GitHub:

```bash
pip install "lrc-tools[fetch,tui] @ git+https://github.com/RicknotDev/lrc-tools.git"   # recommended
pip install "lrc-tools[full] @ git+https://github.com/RicknotDev/lrc-tools.git"        # + librosa (heavy)
pip install "lrc-tools[full] @ git+https://github.com/RicknotDev/lrc-tools.git@v0.6.0" # a given version
```

### Binaries

Every [release](https://github.com/RicknotDev/lrc-tools/releases) ships `lrc-tools`, `lrc-fetch`, `lrc-processor` and `lrc-vis` for Linux (x86_64), macOS (Apple Silicon) and Windows (x86_64). On Linux/macOS run `chmod +x` on the file first.

---

## Usage

Every command accepts `--help` and `--version`.

### `lrc-tools` (TUI)

The menu fits in 80×24 and the status panel shows the next step. Press `?` for all shortcuts.

| Key | Action |
|-----|--------|
| `f` / `2` | Fetch lyrics |
| `p` / `3` | Process `.lrc` → `.wlrc` |
| `v` / `4` | Pick a song and open the visualizer (type to filter) |
| `c` / `5` | Check lyrics: validate every `.lrc` and repair it (a `.bak` is kept) |
| `r` | Quick mode: fetch + process |
| `1`, `6`–`9`, `0` | Setup wizard, download songs, paths, dependencies, settings, delete lyrics |
| `q` | Quit |

While a task runs, `c` cancels it and `Esc` asks before leaving.

### `lrc-fetch`

```bash
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw --dry-run   # preview
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw -y          # download
```

| Option | Meaning |
|--------|---------|
| `--search-threads N`, `--download-threads N` | Parallel workers (default 5) |
| `--overwrite` | Replace existing `.lrc` files |
| `--no-preserve-structure` | Flat output instead of mirroring the music folders |
| `--plain-only` | Prefer plain lyrics over synced |
| `--dry-run` | Show what would be downloaded |
| `-y` | Do not ask for confirmation |
| `--config FILE` | Read defaults from `config.yaml` |

### `lrc-processor`

```bash
lrc-processor --lrc-dir ~/lyrics/raw --audio-dir ~/Music --output-dir ~/lyrics/processed --wlrc
```

| Option | Meaning |
|--------|---------|
| `--wlrc` | Write word-level `.wlrc` |
| `--max-phrase-duration SEC` / `--min-phrase-duration SEC` | Phrase length limits (2.5 / 0.3) |
| `--max-words N` | Split phrases longer than N words (8) |
| `--no-split-commas` | Do not split at commas |
| `--onset-detection` | Use librosa to place words on note onsets |
| `--no-require-audio` | Also process lyrics without a matching audio file |
| `--overwrite`, `--quiet`, `--config FILE` | |

### `lrc-vis`

```bash
lrc-vis --lrc-dir ~/lyrics/processed --wlrc                      # follow the media player
lrc-vis --lrc-dir ~/lyrics/processed --wlrc \
        --lrc-file ~/lyrics/processed/song.wlrc --audio-dir ~/Music   # play one song locally
```

| Option | Meaning |
|--------|---------|
| `--font block\|compact` | Font (default from config, `block`) |
| `--custom-fonts FILE` | JSON file with extra fonts |
| `--refresh-rate SEC` | Redraw interval (0.05) |
| `--lrc-file FILE` | Show this file instead of matching the player |
| `--play` / `--no-play` | Force or disable local playback (mpv / ffplay) |
| `--pin` | Keep `--lrc-file` even if the player changes track |
| `--config FILE` | Read font and refresh rate from `config.yaml` |

### As a Python library

```python
from pathlib import Path
from lrc_tools.parser import validate_lrc, repair_lrc, offset_timestamps
from lrc_tools.exporters import export_srt

song = Path("song.lrc")
if validate_lrc(song):
    repair_lrc(song, Path("fixed.lrc"))
offset_timestamps(song, 2.0, Path("shifted.lrc"))  # +2 seconds
export_srt(song, Path("song.srt"))
```

Full reference: [docs/api.md](docs/api.md).

---

## Default paths

| What | Linux | macOS | Windows |
|------|-------|-------|---------|
| Raw lyrics | `~/.local/share/lrc-tools/lyrics/raw` | `~/Library/Application Support/lrc-tools/lyrics/raw` | `%LOCALAPPDATA%\lrc-tools\lyrics\raw` |
| Processed lyrics | `~/.local/share/lrc-tools/lyrics/processed` | `~/Library/Application Support/lrc-tools/lyrics/processed` | `%LOCALAPPDATA%\lrc-tools\lyrics\processed` |
| Config | `~/.config/lrc-tools/config.yaml` | `~/Library/Preferences/lrc-tools/config.yaml` | `%APPDATA%\lrc-tools\config.yaml` |

See [docs/configuration.md](docs/configuration.md) for every `config.yaml` option.

---

## Known limitations

| Problem | Notes |
|---------|-------|
| LRCLIB rate limits | Many threads can get HTTP 429; lower `--search-threads`. |
| syncedlyrics | May return unsynced lyrics; check the result. |
| mpv on Windows | No `AF_UNIX` IPC, so ffplay is used. |
| ffplay position | Estimated from elapsed time, so it can drift. |
| Large libraries | 1000+ songs take minutes; try `--dry-run` first. |

More in [docs/troubleshooting.md](docs/troubleshooting.md).

---

## Development

```bash
git clone https://github.com/RicknotDev/lrc-tools
cd lrc-tools
pip install -e ".[full]"
python -m unittest discover -s tests
ruff check src tests
```

CI runs the tests on Linux, macOS and Windows with Python 3.10–3.13. See [CONTRIBUTING.md](CONTRIBUTING.md).

Docs: [configuration](docs/configuration.md) · [file formats](docs/file-formats.md) · [troubleshooting](docs/troubleshooting.md) · [API](docs/api.md)

---

## License

MIT
