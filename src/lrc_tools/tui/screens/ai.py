"""AI lyrics screen: install Whisper, download a model and turn the fetch fallback on or off."""

from __future__ import annotations

from textual import on, work
from textual.binding import Binding
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, RichLog, Select, Static

from lrc_tools import core, sysdeps, transcribe
from lrc_tools.config import load_config
from lrc_tools.tui.widgets.confirm_dialog import ConfirmDialog


def _read_ai_config() -> dict:
    cfg = load_config().puller
    return {
        "enabled": bool(cfg.ai_transcribe),
        "model": cfg.ai_model if cfg.ai_model in transcribe.MODELS else transcribe.DEFAULT_MODEL,
        "device": cfg.ai_device or "auto",
    }


class AIScreen(Screen):
    BINDINGS = [Binding("escape", "back", "Volver")]

    def __init__(self) -> None:
        super().__init__()
        self.cfg = _read_ai_config()
        self.installed = False
        self.downloaded = False
        self.gpu = False
        self.busy = False

    def compose(self):
        yield Header()
        yield Static("[bold #7aa2f7]Letras con IA (Whisper)[/]")
        yield Static(
            "[dim]Cuando una canción no tiene letra en internet, «Descargar letras» la escucha con "
            "Whisper y escribe un .lrc sincronizado. Es opcional: nada se instala ni se descarga "
            "hasta que lo confirmes aquí.[/]"
        )
        yield Static("[dim]Revisando…[/]", id="ai-status")
        yield Select(
            [(f"{name}  ({desc})", name) for name, desc in transcribe.MODELS.items()],
            value=self.cfg["model"], allow_blank=False, id="ai-model",
        )
        with Horizontal(id="ai-buttons"):
            yield Button("Instalar y descargar modelo", id="ai-install", variant="primary")
            yield Button("Activar", id="ai-toggle", variant="success")
        yield RichLog(id="log", highlight=True, markup=True, wrap=True)
        yield Footer()

    def on_mount(self) -> None:
        self._check()

    def action_back(self) -> None:
        if self.busy:
            self.app.notify("Espera a que termine la instalación", severity="warning")
            return
        self.dismiss(None)

    # ── status ─────────────────────────────────────────────────────
    @work(thread=True, exclusive=True, group="ai-check")
    def _check(self) -> None:
        installed = transcribe.whisper_available()
        downloaded = installed and transcribe.model_downloaded(self.cfg["model"])
        gpu = transcribe.has_nvidia_gpu()
        self.app.call_from_thread(self._show, installed, downloaded, gpu)

    def _show(self, installed: bool, downloaded: bool, gpu: bool) -> None:
        self.installed, self.downloaded, self.gpu = installed, downloaded, gpu
        ok, no = "[green]✓[/]", "[red]✗[/]"
        if gpu:
            device = "[green]Usa la GPU (NVIDIA)[/]"
        elif self.cfg["device"] == "cpu":
            device = "[yellow]Usa la CPU (no recomendado: varios minutos por canción)[/]"
        else:
            device = "[yellow]No se detectó una GPU NVIDIA. Solo se puede usar la CPU (no recomendado)[/]"
        state = "[green]activada[/]" if self.cfg["enabled"] else "[dim]desactivada[/]"
        lines = [
            f"{ok if installed else no} faster-whisper {'instalado' if installed else 'no instalado'}",
            f"{ok if downloaded else no} Modelo {self.cfg['model']} {'descargado' if downloaded else 'no descargado'}",
            f"  {device}",
            f"  IA en «Descargar letras»: {state}",
        ]
        self.query_one("#ai-status", Static).update("\n".join(lines))
        self.query_one("#ai-install", Button).disabled = installed and downloaded
        self.query_one("#ai-toggle", Button).label = "Desactivar" if self.cfg["enabled"] else "Activar"

    @on(Select.Changed, "#ai-model")
    def model_changed(self, event: Select.Changed) -> None:
        if event.value == self.cfg["model"] or event.value is Select.BLANK:
            return
        self.cfg["model"] = str(event.value)
        core.update_config("puller", ai_model=self.cfg["model"])
        self._check()

    # ── install + download ─────────────────────────────────────────
    @on(Button.Pressed, "#ai-install")
    def install_pressed(self) -> None:
        if not self.busy:
            self._install_flow()

    def _install_summary(self) -> str:
        model = self.cfg["model"]
        size = transcribe.MODELS[model].split(",")[0]
        parts = []
        if not self.installed:
            extra = " y las librerías CUDA para la GPU (~1 GB)" if self.gpu else ""
            parts.append(f"instalar faster-whisper{extra}")
        if not self.downloaded:
            parts.append(f"descargar el modelo [bold]{model}[/] ({size})")
        device = ("Se usará tu GPU NVIDIA." if self.gpu else
                  "[yellow]No se detectó una GPU NVIDIA: se usará la CPU (no recomendado, "
                  "varios minutos por canción).[/]")
        return f"Se va a {' y '.join(parts)}.\n\n{device}"

    @work(exclusive=True, group="ai-install")
    async def _install_flow(self) -> None:
        if not await self.app.push_screen_wait(ConfirmDialog(self._install_summary() + "\n\n¿Continuar?")):
            return
        if not await self.app.push_screen_wait(ConfirmDialog(
            "Confirma otra vez: son varios GB de descarga y espacio en disco.\n\n¿Instalar y descargar ahora?",
            default_yes=False,
        )):
            return
        self.busy = True
        self.query_one("#ai-install", Button).disabled = True
        self._run_install()

    @work(thread=True, exclusive=True, group="ai-run")
    def _run_install(self) -> None:
        log = self.query_one("#log", RichLog)

        def write(line: str) -> None:
            self.app.call_from_thread(log.write, line)

        steps = []
        if not self.installed:
            steps.append(("Instalando faster-whisper",
                          transcribe.install_command(sysdeps.pip_install_cmd(), self.gpu)))
        if not self.downloaded:
            steps.append((f"Descargando el modelo {self.cfg['model']}",
                          transcribe.download_command(self.cfg["model"])))
        ok = True
        for title, cmd in steps:
            write(f"[bold cyan]── {title} ──[/]")
            write(f"[dim]$ {' '.join(cmd)}[/]")
            try:
                code = core.run_command(cmd, on_line=write)
            except Exception as e:
                write(f"[red]{e}[/]")
                code = 1
            if code != 0:
                write(f"[red]✗ Falló (código {code})[/]")
                ok = False
                break
        if ok:
            write("[green]✓ Listo[/]")
            # The user already confirmed twice, so turn the fallback on with the right device.
            self.cfg["enabled"] = True
            self.cfg["device"] = "auto" if self.gpu else "cpu"
            core.update_config("puller", ai_transcribe=True, ai_model=self.cfg["model"],
                               ai_device=self.cfg["device"])
            write("IA activada en «Descargar letras».")
        self.busy = False
        self.app.call_from_thread(self._check)

    # ── on / off ───────────────────────────────────────────────────
    @on(Button.Pressed, "#ai-toggle")
    def toggle_pressed(self) -> None:
        if not self.busy:
            self._toggle_flow()

    @work(exclusive=True, group="ai-toggle")
    async def _toggle_flow(self) -> None:
        if self.cfg["enabled"]:
            self.cfg["enabled"] = False
            core.update_config("puller", ai_transcribe=False)
            self._check()
            return
        if not (self.installed and self.downloaded):
            self.app.notify("Primero instala y descarga el modelo", severity="warning")
            return
        device = "auto"
        if not self.gpu:
            if not await self.app.push_screen_wait(ConfirmDialog(
                "No se detectó una GPU NVIDIA.\n\n¿Usar la CPU? [yellow](no recomendado: "
                "varios minutos por canción)[/]",
                default_yes=False,
            )):
                return
            device = "cpu"
        self.cfg.update(enabled=True, device=device)
        core.update_config("puller", ai_transcribe=True, ai_model=self.cfg["model"], ai_device=device)
        self._check()
