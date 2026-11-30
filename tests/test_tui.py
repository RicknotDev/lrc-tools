"""TUI smoke tests (require textual)."""

from __future__ import annotations

import unittest
from pathlib import Path

from lrc_tools import core


@unittest.skipUnless(core.textual_available(), "textual not installed")
class TestTuiSmoke(unittest.IsolatedAsyncioTestCase):
    async def test_app_mounts_main_menu(self) -> None:
        from lrc_tools.tui.app import LrcToolsApp

        app = LrcToolsApp(core.AppState(music_dir=Path.home()))
        async with app.run_test(size=(100, 40)) as pilot:
            self.assertTrue(pilot.app.is_running)
            menu = pilot.app.query("#menu")
            self.assertIsNotNone(menu)

    async def test_confirm_dialog_dismiss(self) -> None:
        from lrc_tools.tui.app import LrcToolsApp
        from lrc_tools.tui.widgets.confirm_dialog import ConfirmDialog

        app = LrcToolsApp()
        async with app.run_test() as pilot:
            pilot.app.push_screen(ConfirmDialog("\u00bfProbar?"))
            await pilot.pause()
            await pilot.click("#yes")
            await pilot.pause()


@unittest.skipUnless(core.textual_available(), "textual not installed")
class TestDirectoryBrowser(unittest.IsolatedAsyncioTestCase):
    async def test_browser_lists_home(self) -> None:
        from lrc_tools.tui.app import LrcToolsApp
        from lrc_tools.tui.dir_browser import DirectoryBrowserScreen

        app = LrcToolsApp()
        async with app.run_test() as pilot:
            pilot.app.push_screen(DirectoryBrowserScreen(Path.home()))
            await pilot.pause()
            dirs = pilot.app.query("#dirs")
            self.assertIsNotNone(dirs)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(core.textual_available(), "textual not installed")
class TestAIScreen(unittest.IsolatedAsyncioTestCase):
    async def test_enable_without_gpu_asks_for_cpu(self) -> None:
        import tempfile
        from unittest import mock

        from lrc_tools import transcribe
        from lrc_tools.tui.app import LrcToolsApp
        from lrc_tools.tui.screens.ai import AIScreen
        from lrc_tools.tui.widgets.confirm_dialog import ConfirmDialog

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(core, "CONFIG_DIR", Path(d)), \
                mock.patch.object(core, "CONFIG_FILE", Path(d) / "config.yaml"), \
                mock.patch.object(transcribe, "whisper_available", return_value=True), \
                mock.patch.object(transcribe, "model_downloaded", return_value=True), \
                mock.patch.object(transcribe, "has_nvidia_gpu", return_value=False):
            app = LrcToolsApp()
            async with app.run_test(size=(110, 40)) as pilot:
                app.push_screen(AIScreen())
                await pilot.pause(1)
                await pilot.click("#ai-toggle")
                await pilot.pause()
                self.assertIsInstance(app.screen, ConfirmDialog)
                self.assertIn("CPU", app.screen.message)
                await pilot.press("y")
                await pilot.pause()
            text = (Path(d) / "config.yaml").read_text(encoding="utf-8")
        self.assertIn("ai_transcribe: true", text)
        self.assertIn("ai_device: cpu", text)
