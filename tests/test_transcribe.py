"""Tests for transcribe.py (no Whisper model needed)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from lrc_tools.parser import parse_lrc, parse_metadata
from lrc_tools.transcribe import segments_to_lrc, transcribe_to_lrc


def seg(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text)


class TestSegmentsToLrc(unittest.TestCase):
    def test_builds_parsable_lrc(self):
        lrc = segments_to_lrc(
            [seg(1.0, 3.5, " Hola mundo "), seg(65.25, 70.0, "Segunda  línea")],
            artist="Artista", title="Canción", model="large-v3",
        )
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "song.lrc"
            path.write_text(lrc, encoding="utf-8")
            lines = parse_lrc(path)
            meta = parse_metadata(path)
        self.assertEqual([(x["timestamp"], x["text"]) for x in lines],
                         [(1.0, "Hola mundo"), (65.25, "Segunda línea")])
        self.assertEqual(meta["ar"], "Artista")
        self.assertEqual(meta["ti"], "Canción")
        self.assertIn("whisper large-v3", meta["by"])

    def test_no_text_returns_empty(self):
        self.assertEqual(segments_to_lrc([seg(0, 1, "  ")], artist="A", title="T"), "")
        self.assertEqual(segments_to_lrc([]), "")


class TestTranscribeToLrc(unittest.TestCase):
    def test_passes_language_and_uses_segments(self):
        calls = {}

        class FakeModel:
            def transcribe(self, path, **kwargs):
                calls["path"] = path
                calls.update(kwargs)
                return iter([seg(2.0, 4.0, "Texto")]), None

        lrc = transcribe_to_lrc(FakeModel(), Path("a.mp3"), language="es", model_name="medium")
        self.assertEqual(calls["language"], "es")
        self.assertEqual(calls["path"], "a.mp3")
        self.assertIn("[00:02.00]Texto", lrc)
        self.assertIn("whisper medium", lrc)


if __name__ == "__main__":
    unittest.main()


class TestUpdateConfig(unittest.TestCase):
    def test_keeps_other_keys(self):
        from unittest import mock

        import yaml

        from lrc_tools import core

        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "config.yaml"
            cfg.write_text("puller:\n  search_threads: 3\nvisualizer:\n  default_font: mini\n", encoding="utf-8")
            with mock.patch.object(core, "CONFIG_DIR", Path(d)), mock.patch.object(core, "CONFIG_FILE", cfg):
                core.update_config("puller", ai_transcribe=True, ai_device="cpu")
            data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
        self.assertEqual(data["puller"], {"search_threads": 3, "ai_transcribe": True, "ai_device": "cpu"})
        self.assertEqual(data["visualizer"]["default_font"], "mini")

    def test_tui_fetch_never_downloads_model(self):
        from lrc_tools import core

        self.assertIn("--ai-no-download", core.fetch_cmd(core.AppState(music_dir=Path.home())))
