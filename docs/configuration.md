# Configuration Reference

This document describes the `config.yaml` file used by `lrc-tools`.

## Location

- Default path: `~/.config/lrc-tools/config.yaml` (Linux)
- macOS: `~/Library/Preferences/lrc-tools/config.yaml`
- Windows: `%APPDATA%/lrc-tools/config.yaml`
- Override: `--config /path/to/config.yaml`

Every command (`lrc-fetch`, `lrc-processor`, `lrc-vis` and the TUI) reads the default file automatically when it exists. Command-line options always win over the file. The TUI writes this file on first run (with 4 search/download threads).

## Example

```yaml
processor:
  max_phrase_duration: 2.5
  min_phrase_duration: 0.3
  max_words_per_phrase: 8
  split_on_commas: true
  use_onset_detection: false
  onset_blend_factor: 0.5

puller:
  search_threads: 5
  download_threads: 5
  request_delay: 0.05
  max_retries: 3
  retry_backoff: 0.5
  prefer_synced: true
  preserve_structure: true
  overwrite: false
  ai_transcribe: false
  ai_model: large-v3
  ai_language: ""
  ai_device: auto

visualizer:
  default_font: block
  refresh_rate: 0.05
  word_display_time: 0.3
  transition_style: instant
  colors_enabled: true
  clear_screen: true
```

## Sections

### `processor` — LRC processing options

| Key | Default | Description |
|-----|---------|-------------|
| `max_phrase_duration` | `2.5` | Max seconds per phrase before splitting |
| `min_phrase_duration` | `0.3` | Phrases shorter than this are skipped |
| `max_words_per_phrase` | `8` | Max words per phrase before splitting |
| `split_on_commas` | `true` | Split phrases at commas |
| `use_onset_detection` | `false` | Use librosa for word-level timing (only with `--wlrc` and an audio file) |
| `onset_blend_factor` | `0.5` | Blend between even distribution and onset detection (0=even, 1=onsets) |

### `puller` — Lyric fetching options

| Key | Default | Description |
|-----|---------|-------------|
| `search_threads` | `5` | Concurrent search requests |
| `download_threads` | `5` | Concurrent download requests |
| `request_delay` | `0.05` | Delay (seconds) between requests |
| `max_retries` | `3` | Retries on network failure |
| `retry_backoff` | `0.5` | Backoff multiplier between retries |
| `prefer_synced` | `true` | Prefer synced lyrics over plain text |
| `preserve_structure` | `true` | Mirror audio dir structure in output |
| `overwrite` | `false` | Overwrite existing `.lrc` files |
| `ai_transcribe` | `false` | Transcribe songs with no lyrics online using Whisper, same as `lrc-fetch --ai` (needs the `ai` extra) |
| `ai_model` | `large-v3` | Whisper model: `large-v3`, `large-v3-turbo`, `medium`, `small`… Smaller is faster but much less accurate on sung lyrics |
| `ai_language` | `""` | Language code such as `es` or `en`; empty detects it per song |
| `ai_device` | `auto` | `auto` (NVIDIA GPU if available), `cuda` or `cpu` (slow, not recommended) |

### `visualizer` — Display options

| Key | Default | Description |
|-----|---------|-------------|
| `default_font` | `block` | `block`, `compact` (plain text) or a font from `custom_fonts.json` (e.g. `mini`) |
| `refresh_rate` | `0.05` | Terminal refresh interval (seconds) |
| `word_display_time` | `0.3` | Not used yet |
| `transition_style` | `instant` | Not used yet (only `instant` exists) |
| `colors_enabled` | `true` | Not used yet |
| `clear_screen` | `true` | Not used yet (the screen is always cleared) |

## Config file from CLI

You can pass `--config <path>` to any command to use a custom config file. Example:

```bash
lrc-fetch --audio-dir ~/Music --output-dir ./lyrics --config ~/configs/lrc-tools.yaml
```
