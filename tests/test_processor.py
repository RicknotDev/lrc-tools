"""Tests for processor.py options (no audio, no librosa)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lrc_tools import processor, puller
from lrc_tools.processor import process_long_phrases, process_lrc_file


class TestProcessorOptions(unittest.TestCase):
    LINES = [{"timestamp": 1.0, "text": "Hello, world"}, {"timestamp": 3.0, "text": "End"}]

    def test_split_on_commas(self):
        out = process_long_phrases(self.LINES, 6.0, split_on_commas=True)
        self.assertEqual([line["text"] for line in out], ["Hello", "world", "End"])

    def test_no_split_on_commas(self):
        out = process_long_phrases(self.LINES, 6.0, split_on_commas=False)
        self.assertEqual([line["text"] for line in out], ["Hello, world", "End"])

    def test_onset_detection_only_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "song.lrc").write_text("[00:01.00]one two\n[00:03.00]three\n", encoding="utf-8")
            (root / "song.mp3").write_bytes(b"")
            with mock.patch.object(processor, "detect_onset_positions") as onset, \
                 mock.patch("lrc_tools.audio.get_audio_duration", return_value=6.0):
                process_lrc_file(root / "song.lrc", root, root / "out", output_wlrc=True, verbose=False)
                onset.assert_not_called()
                onset.return_value = [0.0, 0.5]
                process_lrc_file(root / "song.lrc", root, root / "out", output_wlrc=True, verbose=False,
                                 overwrite=True, use_onset_detection=True)
                onset.assert_called()


class TestSearchSongNetworkError(unittest.TestCase):
    def test_unreachable_lrclib_is_an_error(self):
        song = (Path("a.mp3"), {"artist": "A", "title": "B"})
        with mock.patch.object(puller, "search_lrclib", return_value=None), \
             mock.patch.object(puller, "search_syncedlyrics", return_value=None):
            self.assertEqual(puller.search_song(song, request_delay=0)["status"], "error")

    def test_no_results_is_not_found(self):
        song = (Path("a.mp3"), {"artist": "A", "title": "B"})
        with mock.patch.object(puller, "search_lrclib", return_value=[]), \
             mock.patch.object(puller, "search_syncedlyrics", return_value=None):
            self.assertEqual(puller.search_song(song, request_delay=0)["status"], "not_found")


if __name__ == "__main__":
    unittest.main()
