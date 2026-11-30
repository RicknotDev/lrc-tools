"""LRC Visualizer CLI - Display synchronized lyrics."""

import argparse
import os
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.traceback import install as install_traceback

from lrc_tools import __version__
from lrc_tools.config import load_config
from lrc_tools.fonts import FONTS, get_font, load_fonts_from_json, register_font
from lrc_tools.visualizer import run_visualizer

install_traceback(show_locals=False)

console = Console()

EPILOG = """
[bold]Examples:[/]
  [dim]# Auto-match lyrics from media player (playerctl)[/]
  lrc-vis --lrc-dir ~/.local/share/lrc-tools/lyrics/processed --wlrc

  [dim]# Play a specific song with local audio[/]
  lrc-vis --lrc-dir ./processed --wlrc --lrc-file ./processed/song.wlrc \\
          --audio-dir ~/Music --play

  [dim]# Custom display font[/]
  lrc-vis --lrc-dir ./processed --wlrc --font compact --refresh-rate 0.1
"""


def main():
    parser = argparse.ArgumentParser(
        description="LRC Lyrics Visualizer — displays synced lyrics in the terminal",
        epilog=Text.from_markup(EPILOG).plain,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--lrc-dir", type=Path, required=True, help="Directory containing LRC files")
    parser.add_argument("--audio-dir", type=Path, help="Directory containing audio files")
    parser.add_argument("--wlrc", action="store_true", help="Match .wlrc files (from lrc-processor --wlrc) instead of .lrc when following the player")
    parser.add_argument("--font", type=str, default=None, help="Font: block, compact (plain text) or one from --custom-fonts (default: block)")
    parser.add_argument("--custom-fonts", type=Path, help="Custom fonts JSON file (default: custom_fonts.json next to config.yaml, if it exists)")
    parser.add_argument("--refresh-rate", type=float, default=None, help="Display refresh rate in seconds (default: 0.05)")
    parser.add_argument("--config", type=Path, help="Path to config.yaml (default: the lrc-tools config.yaml, if it exists)")
    parser.add_argument("--lrc-file", type=Path, help="Use this lyric file instead of auto-matching from player")
    parser.add_argument("--pin", action="store_true", help="Keep showing --lrc-file even if the player changes track (always on with --lrc-file)")
    parser.add_argument("--play", action="store_true", help="Play the --lrc-file song from --audio-dir locally (mpv/ffplay); on by default with --lrc-file")
    parser.add_argument("--no-play", action="store_true", help="Do not start local playback with --lrc-file (follow the media player instead)")

    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    if not args.lrc_dir.exists():
        console.print(f"[red]Error:[/] LRC directory [bold]{args.lrc_dir}[/] does not exist")
        return 1

    if args.custom_fonts and not args.custom_fonts.exists():
        console.print(f"[red]Error:[/] custom fonts file [bold]{args.custom_fonts}[/] does not exist")
        return 1

    if args.lrc_file and not args.lrc_file.is_file():
        console.print(f"[red]Error:[/] lrc file [bold]{args.lrc_file}[/] does not exist")
        return 1

    if args.config and not args.config.is_file():
        console.print(f"[red]Error:[/] config file [bold]{args.config}[/] does not exist")
        return 1

    if not args.lrc_file:
        if os.name == "nt":
            console.print("[yellow]Warning:[/] following the media player is not supported on Windows; use --lrc-file")
        else:
            console.print("[dim]No --lrc-file: lyrics follow the song playing in your media player[/]")

    if args.play and not (args.lrc_file and args.audio_dir):
        console.print("[yellow]Warning:[/] --play needs both --lrc-file and --audio-dir; not playing audio")

    from lrc_tools.core import CONFIG_DIR

    fonts_file = args.custom_fonts or CONFIG_DIR / "custom_fonts.json"
    if fonts_file.is_file():
        custom = load_fonts_from_json(fonts_file)
        for name, data in custom.items():
            if not name.startswith("_"):
                register_font(name, data)

    cfg = load_config(args.config).visualizer
    font = args.font or cfg.default_font
    if font not in FONTS:
        console.print(f"[yellow]Warning:[/] unknown font [bold]{font}[/], using block (available: {', '.join(FONTS)})")
        font = "block"
    refresh_rate = args.refresh_rate if args.refresh_rate is not None else cfg.refresh_rate
    if refresh_rate <= 0:
        console.print("[red]Error:[/] --refresh-rate must be > 0")
        return 1
    font_data = get_font(font)
    pin = args.pin or (args.lrc_file is not None)
    play_audio = (args.play or not args.no_play) and args.lrc_file is not None and args.audio_dir is not None

    console.print()
    console.print(Panel(
        f"[bold]LRC directory:[/] {args.lrc_dir}\n"
        f"[bold]Font:[/] {font}\n"
        f"[bold]Audio dir:[/] {args.audio_dir or '[dim](none)[/]'}\n"
        f"[bold]Track:[/] {args.lrc_file.name if args.lrc_file else '[dim]auto (media player)[/]'}\n"
        f"[bold]Play audio:[/] {'[green]yes[/]' if play_audio else '[dim]no[/]'}\n"
        f"[dim]Press Ctrl+C to exit[/]",
        title="[bold]LRC VISUALIZER[/]",
        border_style="cyan",
    ))

    try:
        return run_visualizer(
            lrc_dir=args.lrc_dir, audio_dir=args.audio_dir, is_wlrc=args.wlrc,
            font_data=font_data, refresh_rate=refresh_rate,
            fixed_lrc=args.lrc_file, pin_track=pin, play_audio=play_audio,
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Exiting...[/]")
        return 0


if __name__ == "__main__":
    sys.exit(main())
