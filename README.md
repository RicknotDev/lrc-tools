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
- **playerctl** on Linux only (follows the song playing in Spotify, VLC, mpv…). On macOS Spotify, Music and VLC are followed through AppleScript; on Windows there is no player integration, so you pick the song and it plays locally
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
pip install "lrc-tools[fetch,tui,ai] @ git+https://github.com/RicknotDev/lrc-tools.git" # + AI lyrics (very heavy, see below)
```

With the install scripts: `install.sh --extras fetch,tui,ai` or `install.ps1 -Extras fetch,tui,ai`. The `ai` extra is never installed by default, not even with `full`.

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
| `v` / `4` | Pick a song and open the visualizer (type to filter, `a` = follow the media player, `d` = delete a song's lyrics) |
| `c` / `5` | Check lyrics: validate every `.lrc` and repair it (a `.bak` is kept) |
| `r` | Quick mode: fetch + process |
| `i` | AI lyrics: install Whisper, download the model and turn it on for songs with no lyrics online (see [below](#ai-lyrics-for-songs-that-arent-online-optional)) |
| `1`, `6`–`9`, `0` | Setup wizard, download songs (spotdl), paths, dependencies, settings, delete all lyrics |
| `q` | Quit |

While a task runs, `c` cancels it and `Esc` asks before leaving. Thread counts and the other options come from `config.yaml` (see [Default paths](#default-paths)).

### `lrc-fetch`

```bash
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw --dry-run   # preview
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw -y          # download
```

| Option | Meaning |
|--------|---------|
| `--search-threads N`, `--download-threads N` | Parallel workers (default: `config.yaml`, else 5; asked interactively when omitted and not using `-y`) |
| `--overwrite` | Replace existing `.lrc` files (a `.bak` copy is kept) |
| `--no-preserve-structure` | Flat output instead of mirroring the music folders |
| `--plain-only` | Prefer plain (untimed) lyrics over synced |
| `--dry-run` | Show what would be downloaded |
| `-y` | Do not ask for confirmation |
| `--config FILE` | Use another `config.yaml` |
| `--ai` | Transcribe songs not found online with Whisper (optional, see below) |
| `--ai-model NAME` | Whisper model for `--ai` (default: `large-v3`) |
| `--ai-language CODE` | Language of the songs, e.g. `es` or `en` (default: detected per song) |
| `--ai-device auto\|cuda\|cpu` | Where Whisper runs (default: `auto`, the NVIDIA GPU if there is one) |
| `--ai-no-download` | Fail instead of downloading the model if it isn't cached yet |

Songs whose lyrics can't be found are listed as *not found*; network failures or LRCLIB rate limits are counted as *errors*.

#### AI lyrics for songs that aren't online (optional)

When a song isn't on LRCLIB or syncedlyrics, `lrc-fetch --ai` can listen to it with [Whisper](https://github.com/SYSTRAN/faster-whisper) and write a synced `.lrc` line by line. It is optional because it is heavy, and nothing is installed or downloaded until you ask for it.

**From the TUI** (easiest): press `i` (*Letras con IA*). The screen shows whether Whisper is installed, whether the model is downloaded and whether an NVIDIA GPU was found. Pick the model and press *Instalar y descargar modelo*: it asks **twice** before installing faster-whisper (plus the CUDA libraries when there is a GPU) and downloading the model, then turns the AI on for *Descargar letras*. Without an NVIDIA GPU it warns that it will run on the CPU (not recommended); turning it on later asks again before using the CPU. The TUI's fetch never downloads a model by itself.

**From the command line:**

```bash
pip install "lrc-tools[fetch,ai] @ git+https://github.com/RicknotDev/lrc-tools.git"
lrc-fetch --audio-dir ~/Music --output-dir ~/lyrics/raw --ai --ai-language es
```

- The default model is `large-v3`: smaller models mishear sung lyrics too often to be useful. The first run downloads it (about 3 GB) to the Hugging Face cache.
- It uses an NVIDIA GPU when there is one, otherwise the CPU. For the GPU, install the CUDA libraries too (`pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"`; the TUI does it for you). If the GPU fails, it says so and continues on the CPU. On a CPU expect several minutes per song; `--ai-model large-v3-turbo` is several times faster with a small accuracy cost, and `medium` is faster still but worse.
- Set the language with `--ai-language` when you know it: detection on music sometimes picks the wrong one.
- Works on Windows, macOS and Linux with no PyTorch or ffmpeg needed. Only songs that were *not found* are transcribed (not network errors), one at a time, after the normal downloads.
- The result is a transcription, not the official lyrics: check it. Files are tagged `[by:lrc-tools whisper <model>]` so you can tell them apart. Instrumental songs with no audible vocals are skipped.
- The TUI stores its choices under `puller:` in `config.yaml` (`ai_transcribe`, `ai_model`, `ai_device`); you can also add `ai_language` there.

### `lrc-processor`

```bash
lrc-processor --lrc-dir ~/lyrics/raw --audio-dir ~/Music --output-dir ~/lyrics/processed --wlrc
```

| Option | Meaning |
|--------|---------|
| `--wlrc` | Write word-level `.wlrc` (one line per word); without it, a phrase-level `.lrc` |
| `--max-phrase-duration SEC` / `--max-words N` | A line is split when it lasts longer than SEC **and** has more than N words (2.5 / 8) |
| `--min-phrase-duration SEC` | Lines shorter than this are dropped (0.3) |
| `--no-split-commas` | Do not split at commas |
| `--onset-detection` | Place words on note onsets with librosa (needs `--wlrc`, `--audio-dir` and `pip install librosa`); otherwise words are spread evenly |
| `--no-require-audio` | Also process lyrics without a matching audio file (song length is estimated) |
| `--overwrite`, `--quiet`, `--config FILE` | Replace existing output, less output, another `config.yaml` |

Audio is matched by file name (`Song.lrc` ↔ `Song.mp3`, anywhere under `--audio-dir`). All output files go straight into `--output-dir`.

### `lrc-vis`

```bash
lrc-vis --lrc-dir ~/lyrics/processed --wlrc                      # follow the media player (Linux/macOS)
lrc-vis --lrc-dir ~/lyrics/processed \
        --lrc-file ~/lyrics/processed/song.wlrc --audio-dir ~/Music   # play one song locally
```

| Option | Meaning |
|--------|---------|
| `--wlrc` | When following the player, look for `.wlrc` files instead of `.lrc` |
| `--font NAME` | `block` (big letters), `compact` (plain text) or a font from `--custom-fonts` (default from config, `block`) |
| `--custom-fonts FILE` | JSON file with extra fonts (default: `custom_fonts.json` next to `config.yaml`, if present; the repo's [custom_fonts.json](custom_fonts.json) adds `mini`) |
| `--refresh-rate SEC` | Redraw interval (0.05) |
| `--lrc-file FILE` | Show this file instead of matching the player |
| `--no-play` | With `--lrc-file` and `--audio-dir` the song plays locally (mpv / ffplay); this follows the media player's position instead |
| `--config FILE` | Use another `config.yaml` |

### As a Python library

```python
from pathlib import Path
from lrc_tools.parser import validate_lrc, repair_lrc, offset_timestamps
from lrc_tools.exporters import export_srt

song = Path("song.lrc")
if validate_lrc(song):                   # returns the list of problems found
    repair_lrc(song, Path("fixed.lrc"))   # drops duplicates, sorts lines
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

The TUI creates `config.yaml` on first run. Every command reads it automatically (`--config` picks another file) and command-line options win over it. See [docs/configuration.md](docs/configuration.md) for every option.

---

## Known limitations

| Problem | Notes |
|---------|-------|
| LRCLIB rate limits | Many threads can get HTTP 429; lower `--search-threads`. |
| syncedlyrics | May return unsynced lyrics; check the result. |
| AI lyrics (`--ai`) | A transcription, so words can be wrong, and slow without a GPU. |
| Windows | No media player integration: pick a song (or use `--lrc-file`). mpv has no `AF_UNIX` IPC there, so ffplay is used. |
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
