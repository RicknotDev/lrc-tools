"""LRC Puller CLI - Batch download synchronized lyrics from LRCLIB."""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeRemainingColumn
from rich.prompt import Confirm, IntPrompt
from rich.table import Table
from rich.text import Text
from rich.traceback import install as install_traceback

from lrc_tools import __version__
from lrc_tools.audio import get_audio_files
from lrc_tools.config import load_config
from lrc_tools.puller import (
    MUTAGEN_AVAILABLE,
    SYNCEDLYRICS_AVAILABLE,
    extract_metadata,
    resolve_output_path,
    save_lyrics,
    search_song,
)
from lrc_tools.transcribe import (
    DEFAULT_MODEL,
    INSTALL_HINT,
    is_gpu_error,
    load_model,
    model_downloaded,
    transcribe_to_lrc,
    whisper_available,
)

install_traceback(show_locals=False)

console = Console()

EPILOG = """
[bold]Examples:[/]
  [dim]# Fetch lyrics for all songs in ~/Music[/]
  lrc-fetch --audio-dir ~/Music --output-dir ~/.local/share/lrc-tools/lyrics/raw

  [dim]# Fetch with custom thread count[/]
  lrc-fetch --audio-dir ~/Music --output-dir ./lyrics --search-threads 8

  [dim]# Overwrite existing .lrc files[/]
  lrc-fetch --audio-dir ~/Music --output-dir ./lyrics --overwrite -y

  [dim]# Transcribe songs with no lyrics online using Whisper (needs the "ai" extra)[/]
  lrc-fetch --audio-dir ~/Music --output-dir ./lyrics --ai --ai-language es
"""


def main():
    parser = argparse.ArgumentParser(
        description="Batch download LRC lyrics from LRCLIB (with syncedlyrics fallback)",
        epilog=Text.from_markup(EPILOG).plain,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--audio-dir", type=Path, required=True, help="Directory containing audio files")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory to save .lrc files")
    parser.add_argument("--search-threads", type=int, default=None, help="Concurrent search threads (default: 5)")
    parser.add_argument("--download-threads", type=int, default=None, help="Concurrent download threads (default: 5)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing .lrc files")
    parser.add_argument("--no-preserve-structure", action="store_true", help="Flatten output dir instead of mirroring audio dir structure")
    parser.add_argument("--plain-only", action="store_true", help="Prefer plain lyrics over synced")
    parser.add_argument("--config", type=Path, help="Path to config.yaml (default: the lrc-tools config.yaml, if it exists)")
    parser.add_argument("-y", "--yes", action="store_true", help="Download without confirmation prompt")
    parser.add_argument("--ai", action="store_true",
                        help='Transcribe songs not found online with Whisper (needs: pip install "lrc-tools[ai]")')
    parser.add_argument("--ai-model", default=None,
                        help="Whisper model for --ai (default: large-v3; smaller ones such as medium are faster but much less accurate)")
    parser.add_argument("--ai-language", default=None, help="Language code for --ai, e.g. es or en (default: detect per song)")
    parser.add_argument("--ai-device", choices=["auto", "cuda", "cpu"], default=None,
                        help="Where --ai runs: auto (NVIDIA GPU if available), cuda or cpu (slow)")
    parser.add_argument("--ai-no-download", action="store_true",
                        help="Fail instead of downloading the Whisper model when it is not cached yet")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be downloaded without downloading")

    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    audio_dir = args.audio_dir
    output_dir = args.output_dir

    if not audio_dir.exists():
        console.print(f"[red]Error:[/] audio directory [bold]{audio_dir}[/] does not exist")
        return 1

    if args.config and not args.config.is_file():
        console.print(f"[red]Error:[/] config file [bold]{args.config}[/] does not exist")
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)

    # Built-in defaults < config.yaml < CLI flags.
    cfg = load_config(args.config).puller
    prefer_synced = cfg.prefer_synced and not args.plain_only
    preserve_structure = cfg.preserve_structure and not args.no_preserve_structure
    overwrite = args.overwrite or cfg.overwrite
    use_ai = args.ai or cfg.ai_transcribe
    ai_model = args.ai_model or cfg.ai_model or DEFAULT_MODEL
    ai_language = args.ai_language or cfg.ai_language or None
    ai_device = args.ai_device or cfg.ai_device or "auto"
    if use_ai and not whisper_available():
        console.print("[yellow]--ai needs faster-whisper, which is not installed.[/] "
                      f"Install it with: [bold]{INSTALL_HINT}[/]")
        console.print("[dim]Continuing without AI transcription.[/]")
        use_ai = False

    def prompt_threads(label, value, default_val):
        if value is not None:
            return max(1, value)
        # Never block on a prompt when running non-interactively (cron, pipes, CI) or with -y.
        if args.yes or not sys.stdin.isatty():
            return default_val
        try:
            return max(1, IntPrompt.ask(f"  [bold]{label}[/] threads", default=default_val))
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Cancelled[/]")
            sys.exit(0)

    search_threads = prompt_threads("Search", args.search_threads, cfg.search_threads or 5)
    download_threads = prompt_threads("Download", args.download_threads, cfg.download_threads or 5)

    info = Table.grid(padding=(0, 2))
    info.add_column(style="bold cyan")
    info.add_column()
    info.add_row("Audio dir:", str(audio_dir))
    info.add_row("Output dir:", str(output_dir))
    info.add_row("Threads:", f"{search_threads} search / {download_threads} download")
    info.add_row("Overwrite:", "[green]yes[/]" if overwrite else "[dim]no[/]")
    info.add_row("Struct mirror:", "[green]yes[/]" if preserve_structure else "[dim]no[/]")
    info.add_row("Mutagen:", "[green]yes[/]" if MUTAGEN_AVAILABLE else "[yellow]no[/]")
    info.add_row("Syncedlyrics:", "[green]yes[/]" if SYNCEDLYRICS_AVAILABLE else "[yellow]no[/]")
    if use_ai:
        info.add_row("AI (Whisper):", f"[green]{ai_model}[/] on {ai_device}" + (f" ({ai_language})" if ai_language else ""))
    console.print(Panel(info, title="[bold]LRC PULLER[/]", border_style="cyan"))

    with console.status("[bold]Scanning for audio files...[/]"):
        audio_files = get_audio_files(audio_dir)

    if not audio_files:
        console.print("[yellow]No audio files found.[/]")
        return 0

    songs = []
    skipped = 0
    for f in audio_files:
        out_path = resolve_output_path(f, audio_dir, output_dir, preserve_structure)
        if out_path.exists() and not overwrite:
            skipped += 1
            continue
        songs.append((f, extract_metadata(f)))

    console.print(f"Found [bold]{len(audio_files)}[/] audio files "
                  f"([dim]{skipped}[/] skipped, [bold]{len(songs)}[/] to fetch)")

    if not songs:
        console.print("[yellow]Nothing to do.[/]")
        return 0

    sample = Table(title="Sample metadata", box=None)
    sample.add_column("#", style="dim")
    sample.add_column("Artist", style="cyan")
    sample.add_column("Title", style="white")
    for i, (_fp, meta) in enumerate(songs[:5], 1):
        sample.add_row(str(i), meta.get("artist") or "(no artist)", meta.get("title") or "?")
    if len(songs) > 5:
        sample.add_row("...", f"and {len(songs) - 5} more", "")
    console.print(sample)

    found_results = []
    missing = []
    errors = 0

    search_progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console,
    )

    with search_progress:
        task = search_progress.add_task("[cyan]Searching lyrics...", total=len(songs))
        with ThreadPoolExecutor(max_workers=search_threads) as executor:
            futures = {executor.submit(
                    search_song, song, prefer_synced,
                    cfg.request_delay, cfg.max_retries, cfg.retry_backoff,
                ): song for song in songs}
            for future in as_completed(futures):
                result = future.result()
                if result["status"] == "found":
                    found_results.append(result)
                elif result["status"] == "error":
                    errors += 1
                else:
                    missing.append(result["song"])
                search_progress.update(task, advance=1,
                                       description=f"[cyan]Searching... found {len(found_results)}, errors {errors}")

    console.print(f"\nFound lyrics for [bold]{len(found_results)}/{len(songs)}[/] songs")
    if missing:
        console.print(f"  [yellow]Not found: {len(missing)}[/]" + (" [dim](will be transcribed with AI)[/]" if use_ai else ""))
    if errors:
        console.print(f"  [red]Errors: {errors}[/] [dim](network problems or LRCLIB rate limit; try fewer --search-threads)[/]")

    to_transcribe = missing if use_ai else []
    if not found_results and not to_transcribe:
        console.print("[yellow]Nothing to download.[/]")
        return 0

    if args.dry_run:
        console.print(f"\n[bold]Dry run:[/] would download [bold]{len(found_results)}[/] files to [bold]{output_dir}[/]")
        for r in found_results:
            filepath, _ = r["song"]
            console.print(f"  {filepath.stem}")
        if to_transcribe:
            console.print(f"\n[bold]Dry run:[/] would transcribe [bold]{len(to_transcribe)}[/] songs with Whisper {ai_model}")
            for filepath, _ in to_transcribe:
                console.print(f"  {filepath.stem}")
        return 0

    if args.yes:
        confirm = True
    else:
        try:
            question = f"\nDownload [bold]{len(found_results)}[/] lyrics files"
            if to_transcribe:
                question += f" and transcribe [bold]{len(to_transcribe)}[/] songs with AI"
            confirm = Confirm.ask(question + "?")
        except KeyboardInterrupt:
            console.print("\n[yellow]Cancelled[/]")
            return 0
        if not confirm:
            console.print("[yellow]Cancelled[/]")
            return 0

    tally = {"success": 0, "error": 0}
    sources = {"lrclib": 0, "syncedlyrics": 0, "whisper": 0}

    def _save_result(search_result):
        filepath, _ = search_result["song"]
        out_path = resolve_output_path(filepath, audio_dir, output_dir, preserve_structure)
        ok = save_lyrics(search_result["content"], out_path)
        return {"file": filepath.name, "status": "success" if ok else "error", "source": search_result.get("source", "lrclib")}

    save_progress = Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    )

    if found_results:
        with save_progress:
            stask = save_progress.add_task("[green]Saving lyrics...", total=len(found_results))
            with ThreadPoolExecutor(max_workers=download_threads) as executor:
                futures = {executor.submit(_save_result, r): r for r in found_results}
                for future in as_completed(futures):
                    result = future.result()
                    status = result["status"]
                    tally[status] = tally.get(status, 0) + 1
                    if status == "success":
                        sources[result["source"]] = sources.get(result["source"], 0) + 1
                    save_progress.update(stask, advance=1)

    no_vocals = 0
    if to_transcribe:
        no_vocals = _transcribe_missing(
            to_transcribe, audio_dir, output_dir, preserve_structure,
            ai_model, ai_language, ai_device, not args.ai_no_download, tally, sources,
        )

    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="bold green")
    summary.add_column()
    summary.add_row("Saved:", str(tally["success"]))
    if sources.get("lrclib"):
        summary.add_row("  lrclib:", str(sources["lrclib"]))
    if sources.get("syncedlyrics"):
        summary.add_row("  syncedlyrics:", str(sources["syncedlyrics"]))
    if sources.get("whisper"):
        summary.add_row("  AI (Whisper):", str(sources["whisper"]))
    if no_vocals:
        summary.add_row("[yellow]No vocals heard:[/]", str(no_vocals))
    if tally.get("error"):
        summary.add_row("[red]Errors:[/]", str(tally["error"]))
    summary.add_row("Output:", str(output_dir))

    console.print()
    console.print(Panel(summary, title="[bold]Done![/]", border_style="green"))

    return 0


def _transcribe_missing(songs, audio_dir, output_dir, preserve_structure,
                        model_name, language, device, allow_download, tally, sources) -> int:
    """Transcribe *songs* one by one (the model is too big to run in parallel).

    Updates *tally* / *sources* and returns how many songs had no audible lyrics.
    """
    console.print(f"\n[bold]AI transcription[/] of {len(songs)} songs with Whisper [bold]{model_name}[/]")
    if device == "cpu":
        console.print("[yellow]Running on the CPU (not recommended): expect several minutes per song.[/]")
    if allow_download:
        console.print("[dim]The first run downloads the model (large-v3 is about 3 GB).[/]")

    def _load(dev):
        with console.status(f"[bold]Loading Whisper {model_name} ({dev})...[/]"):
            return load_model(model_name, dev, allow_download)

    try:
        model = _load(device)
    except Exception as e:
        if not allow_download and not model_downloaded(model_name):
            console.print(f"[red]Whisper model '{model_name}' is not downloaded.[/] "
                          "Download it from the TUI (Letras con IA) or run lrc-fetch --ai once without --ai-no-download.")
        else:
            console.print(f"[red]Could not load Whisper model '{model_name}':[/] {e}")
        tally["error"] = tally.get("error", 0) + len(songs)
        return 0

    def _run(model, filepath, meta, label):
        with console.status(f"[bold cyan]Transcribing[/] {label}"):
            return transcribe_to_lrc(
                model, filepath, meta.get("artist") or "", meta.get("title") or "",
                language, model_name,
            )

    no_vocals = 0
    for i, (filepath, meta) in enumerate(songs, 1):
        label = f"[{i}/{len(songs)}] {filepath.stem}"
        try:
            try:
                content = _run(model, filepath, meta, label)
            except Exception as e:
                # CUDA libraries load lazily, so a broken GPU setup shows up here, not at load time.
                if device == "cpu" or not is_gpu_error(e):
                    raise
                console.print(f"[yellow]The GPU could not be used ({e}). Switching to the CPU (much slower).[/]")
                device = "cpu"
                model = _load(device)
                content = _run(model, filepath, meta, label)
        except KeyboardInterrupt:
            console.print("\n[yellow]AI transcription cancelled[/]")
            break
        except Exception as e:
            console.print(f"  [red]✗[/] {label}: {e}")
            tally["error"] = tally.get("error", 0) + 1
            continue
        if not content:
            console.print(f"  [yellow]–[/] {label}: no lyrics heard")
            no_vocals += 1
            continue
        out_path = resolve_output_path(filepath, audio_dir, output_dir, preserve_structure)
        if save_lyrics(content, out_path):
            console.print(f"  [green]✓[/] {label}")
            tally["success"] += 1
            sources["whisper"] += 1
        else:
            tally["error"] = tally.get("error", 0) + 1
    return no_vocals


if __name__ == "__main__":
    sys.exit(main())
