# Troubleshooting

Common issues and fixes for `lrc-tools`.

## `error: externally-managed-environment`

**Symptom:** `pip install` refuses to run (PEP 668). Happens with the system Python on Debian/Ubuntu, Fedora, Arch and with Homebrew's Python on macOS.

**Fix:** use the install script, which installs into an isolated environment instead of the system Python:
```bash
curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash
```
Or do it yourself with `pipx install "lrc-tools[fetch,tui] @ git+https://github.com/RicknotDev/lrc-tools.git"`, or inside a virtualenv.

## `requires a different Python` / `No matching distribution found`

**Symptom:** pip says the package needs a newer Python.

**Fix:** lrc-tools needs Python 3.10 or newer. Check with `python3 --version` (Windows: `py -3 --version`).
- macOS: `brew install python`
- Ubuntu 20.04 or older: install a newer Python (e.g. from the deadsnakes PPA) and pass it to the script: `bash install.sh --python python3.11`
- Windows: `winget install Python.Python.3.12`

## `Can not perform a '--user' install`

**Symptom:** pip complains about `--user` inside a virtualenv. Run `pip install` without `--user` there, or use `bash install.sh`, which detects the venv.

## Installing `[full]` fails while building `llvmlite` / `numba`

`[full]` includes librosa, which depends on numba/llvmlite. Those have no prebuilt wheels for every Python version and platform. Install the recommended extras instead, `lrc-tools[fetch,tui]` (the install scripts' default); everything works except onset detection, which falls back to evenly distributed timestamps.

## A dependency "install" in the TUI fails with a sudo error

The TUI runs system installs with `sudo -n` so it never stops to ask for a password. If your sudo needs one, run the command shown under the dependency in a normal terminal.

## `playerctl` not found

**Symptom:** The visualizer cannot detect the active player.

**Fix:**
- Linux: `sudo pacman -S playerctl` or `sudo apt install playerctl`
- macOS: `brew install playerctl`
- Windows: not available (use `lrc-vis --lrc-file song.wlrc --play --audio-dir ./music` instead)

Verify with `playerctl status`.

## `ffprobe` not found

**Symptom:** The processor cannot read audio duration.

**Fix:**
- Linux: `sudo pacman -S ffmpeg` or `sudo apt install ffmpeg`
- macOS: `brew install ffmpeg`
- Windows: `choco install ffmpeg` or `winget install ffmpeg`

## `textual` is not installed

**Symptom:** The TUI does not launch (falls back to simple terminal menu).

**Fix:**
```bash
pip install --user "lrc-tools[tui] @ git+https://github.com/RicknotDev/lrc-tools.git"
# Or full:
pip install --user "lrc-tools[full] @ git+https://github.com/RicknotDev/lrc-tools.git"
```

## `librosa` is not installed

**Symptom:** Word-level onset detection is unavailable. Processor falls back to evenly distributed timestamps.

**Fix:**
```bash
pip install --user "lrc-tools[timing] @ git+https://github.com/RicknotDev/lrc-tools.git"
```

## No lyrics match found

**Symptom:** `lrc-fetch` scans files but downloads few or no lyrics.

**Check:**
- Embedded metadata tags are present (mutagen helps)
- Filenames follow `Artist - Title` pattern
- The song exists on [LRCLIB](https://lrclib.net) or fallback providers
- Your network connection is working
- Try `--search-threads 8` for faster scanning
- Use `--dry-run` to preview matches before downloading

## Visualizer shows nothing

**Check:**
- The selected lyrics directory contains `.wlrc` files
- The current player exposes MPRIS metadata (Linux only)
- The filename stem matches the audio track
- You passed `--wlrc` when using word-level output
- Try `lrc-vis --lrc-dir ./out --wlrc --lrc-file song.wlrc` to bypass playerctl

## Visualizer exits immediately

If using playerctl auto-match, the visualizer exits when no player is detected.
Use `--lrc-file` to pin a specific file:

```bash
lrc-vis --lrc-dir ./out --wlrc --lrc-file ./out/song.wlrc
```

## `AudioProviderError: YT-DLP download error` when downloading songs

spotdl uses yt-dlp to get the audio from YouTube. This error usually means:

- **Deno is missing.** yt-dlp needs a JavaScript runtime for YouTube. Run `spotdl --download-deno` (the TUI does it for you).
- **spotdl / yt-dlp are outdated.** YouTube changes often. Update with `pipx runpip spotdl install -U spotdl yt-dlp` (or `python -m pip install -U spotdl yt-dlp`). The TUI updates and retries once on failure.
- **YouTube is blocking you** (`Sign in to confirm you're not a bot`, `HTTP Error 429`). This is the most common case and updating doesn't help. Open YouTube in your browser while logged in, export the cookies in Netscape format (for example with the "Get cookies.txt LOCALLY" extension) and save them as `cookies.txt` in the lrc-tools config folder (`%APPDATA%\lrc-tools\cookies.txt` on Windows, `~/.config/lrc-tools/cookies.txt` on Linux, `~/Library/Preferences/lrc-tools/cookies.txt` on macOS). The TUI passes it to spotdl with `--cookie-file`. Otherwise try later or from another network/VPN.

The TUI also falls back from YouTube Music to plain YouTube (`--audio youtube-music youtube`).

## Command not found after install

**Fix:** Add the Python scripts directory to your shell `PATH`.

**Linux/macOS:**
```bash
export PATH="$HOME/.local/bin:$PATH"
```
Add this line to your `~/.bashrc`, `~/.zshrc`, or equivalent.

**Windows (PowerShell):**
```powershell
$scripts = python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";$scripts", "User")
```
Then restart your terminal. The `install.ps1` script does this automatically.

## Permission denied (Linux)

If you see `externally-managed-environment` error:

```bash
pip install --user --break-system-packages "lrc-tools @ git+https://github.com/RicknotDev/lrc-tools.git"
```

Or use a virtual environment:

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install "lrc-tools @ git+https://github.com/RicknotDev/lrc-tools.git"
```

## Windows-specific

- `playerctl` is not available on Windows. Use `lrc-vis` with `--lrc-file` and `--play` instead.
- `ffprobe` requires manual PATH configuration or install via Chocolatey: `choco install ffmpeg`
- If the terminal shows garbled characters, ensure your terminal font supports Unicode and enable ANSI escape sequences (Windows Terminal recommended).

## macOS-specific

- The visualizer auto-detects Music.app and Spotify via AppleScript (no `playerctl` needed).
- Install dependencies: `brew install ffmpeg mpv`
- If auto-detection doesn't work, use `lrc-vis` with `--lrc-file` and `--play` + mpv.
- On Apple Silicon, ensure you're using the ARM64 build of Python (`python --version` should show 3.10+).

## Still stuck?

Open an issue at [github.com/RicknotDev/lrc-tools](https://github.com/RicknotDev/lrc-tools/issues/new/choose).
