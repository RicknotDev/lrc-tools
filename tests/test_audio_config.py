import tempfile
import unittest
from pathlib import Path

from lrc_tools.audio import find_audio_for_lrc, get_audio_files
from lrc_tools.config import Config


class TestAudioFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "Album").mkdir()
        (self.root / "Album" / "Song.MP3").write_bytes(b"")
        (self.root / "top.flac").write_bytes(b"")
        (self.root / "notes.txt").write_text("x")

    def tearDown(self):
        self.tmp.cleanup()

    def test_get_audio_files_recurses_and_filters(self):
        names = sorted(p.name for p in get_audio_files(self.root))
        self.assertEqual(names, ["Song.MP3", "top.flac"])

    def test_find_audio_direct_and_nested_case_insensitive(self):
        self.assertEqual(find_audio_for_lrc(Path("top.lrc"), self.root), self.root / "top.flac")
        self.assertEqual(find_audio_for_lrc(Path("song.lrc"), self.root), self.root / "Album" / "Song.MP3")
        self.assertIsNone(find_audio_for_lrc(Path("missing.lrc"), self.root))


class TestConfigMerge(unittest.TestCase):
    def test_from_dict_ignores_unknown_sections_and_keys(self):
        cfg = Config.from_dict({
            "processor": {"max_words_per_phrase": 3, "nope": 1},
            "puller": {"overwrite": True},
            "unknown": {"x": 1},
            "visualizer": "not-a-dict",
        })
        self.assertEqual(cfg.processor.max_words_per_phrase, 3)
        self.assertTrue(cfg.puller.overwrite)
        self.assertFalse(hasattr(cfg.processor, "nope"))
        self.assertEqual(cfg.visualizer.default_font, "block")

    def test_yaml_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "c.yaml"
            cfg = Config()
            cfg.puller.search_threads = 9
            cfg.save(path)
            self.assertEqual(Config(path).puller.search_threads, 9)


if __name__ == "__main__":
    unittest.main()
