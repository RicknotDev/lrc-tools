"""Downloader screen — download songs via spotdl."""

from __future__ import annotations

import asyncio
import os

from rich.text import Text
from textual import on, work
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, RichLog, Static

from lrc_tools import core, sysdeps


class DownloaderScreen(Screen):
    BINDINGS = [
        Binding("escape", "back", "Volver"),
        Binding("ctrl+s", "download", "Descargar"),
    ]

    def __init__(self, state: core.AppState) -> None:
        super().__init__()
        self.state = state
        self._output: list[str] = []

    def compose(self):
        yield Header()
        yield Static("[bold #7aa2f7]Descargar canciones[/]")
        yield Static(
            "Pegá un link de Spotify / YouTube / playlist. Se descargará con spotdl en ~/Music.",
            classes="hint",
        )
        yield Input(placeholder="https://…", id="song-url")
        yield Static(f"[dim]Destino: {core.download_music_dir()}[/]")
        yield Button("Descargar", id="download", variant="primary")
        yield RichLog(id="log", highlight=True, markup=True)
        yield Footer()

    def action_back(self) -> None:
        self.dismiss(None)

    def action_download(self) -> None:
        self._start_download()

    @on(Button.Pressed, "#download")
    def download_btn(self) -> None:
        self._start_download()

    def _start_download(self) -> None:
        self._run_download()

    @work(exclusive=True)
    async def _run_download(self) -> None:
        log = self.query_one("#log", RichLog)
        url = self.query_one("#song-url", Input).value.strip()
        if not url:
            self.app.notify("Pegá un link primero", severity="warning")
            return

        if not core.command_exists("spotdl"):
            log.write("[yellow]spotdl no encontrado — instalando automáticamente…[/]")
            ok = await self._stream_cmd(log, self._spotdl_install_cmds())
            if not ok:
                log.write("[red]\u2717 No se pudo instalar spotdl[/]")
                self.app.notify("No se pudo instalar spotdl", severity="error")
                return
            log.write("[green]\u2713 spotdl instalado[/]\n")

        spotdl = core.find_command("spotdl")
        if core.spotdl_needs_ffmpeg():
            log.write("[yellow]ffmpeg no encontrado — descargándolo con spotdl…[/]")
            await self._stream_cmd(log, [[spotdl, "--download-ffmpeg"]])
        if core.spotdl_needs_deno():
            log.write("[yellow]Deno no encontrado (YouTube lo necesita) — descargándolo con spotdl…[/]")
            await self._stream_cmd(log, [[spotdl, "--download-deno"]])

        destination = core.download_music_dir()
        destination.mkdir(parents=True, exist_ok=True)
        self.state.music_dir = destination
        core.save_state(self.state)

        try:
            cmd = core.spotdl_cmd(url)
        except ValueError as e:
            self.app.notify(str(e), severity="error")
            return

        log.write(f"[bold]Descargando en[/] {destination}")
        ok = await self._stream_cmd(log, [cmd]) and not core.spotdl_output_failed(self._output)
        if not ok and not core.youtube_blocked(self._output):
            log.write("\n[yellow]Falló la descarga — actualizando spotdl y yt-dlp y reintentando…[/]")
            if await self._stream_cmd(log, core.spotdl_upgrade_cmds()):
                ok = await self._stream_cmd(log, [cmd]) and not core.spotdl_output_failed(self._output)
        if ok:
            log.write("\n[green]\u2713 Descarga completada[/]")
            self.app.notify("Canción descargada en ~/Music")
        elif core.youtube_blocked(self._output):
            log.write("\n[red]\u2717 YouTube bloqueó la descarga (pide confirmar que no sos un bot)[/]")
            if core.YOUTUBE_COOKIES.is_file():
                log.write(Text("Las cookies de YouTube que hay vencieron o no sirven: exportalas de nuevo "
                               f"a {core.YOUTUBE_COOKIES}"))
            else:
                log.write(Text(
                    "Solución: abrí YouTube en tu navegador con tu cuenta, exportá las cookies con una "
                    "extensión como \"Get cookies.txt LOCALLY\" y guardalas en "
                    f"{core.YOUTUBE_COOKIES} — lrc-tools las usa solo. "
                    "Si no, probá más tarde o con otra red/VPN."
                ))
            self.app.notify("YouTube bloqueó la descarga — mirá el log", severity="error")
        else:
            log.write("\n[red]\u2717 La descarga falló[/]")
            log.write(Text(
                "Si sigue fallando: YouTube puede estar bloqueando tu conexión. "
                "Probá más tarde, con otra red/VPN, o guardá tus cookies de YouTube en "
                f"{core.YOUTUBE_COOKIES}.", style="dim",
            ))
            self.app.notify("La descarga falló", severity="error")

    def _spotdl_install_cmds(self) -> list[list[str]]:
        cmds: list[list[str]] = []
        if core.command_exists("pipx"):
            cmds.append(["pipx", "install", "spotdl"])
        cmds.append(sysdeps.pip_install_cmd() + ["spotdl"])
        return cmds

    async def _stream_cmd(self, log: RichLog, cmds: list[list[str]]) -> bool:
        """Run the first command of *cmds* that succeeds, streaming its output to *log*."""
        # Force UTF-8 so song titles don't crash spotdl on Windows consoles (cp1252).
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        for cmd in cmds:
            self._output = []
            log.write(Text(" ".join(cmd), style="dim"))
            try:
                proc = await asyncio.create_subprocess_exec(
                    *cmd, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT, env=env,
                )
                assert proc.stdout
                while True:
                    line = await proc.stdout.readline()
                    if not line:
                        break
                    text = line.decode("utf-8", errors="replace").rstrip()
                    if text:
                        self._output.append(text)
                        # Plain Text: tool output may contain "[...]" that breaks Rich markup.
                        log.write(Text(text))
                if await proc.wait() == 0:
                    return True
            except FileNotFoundError:
                log.write(Text(f"No se encontró {cmd[0]}", style="red"))
        return False
