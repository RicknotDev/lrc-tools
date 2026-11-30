"""Configuration management for lrc-tools."""

import json
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
    _HAS_YAML = True
except ImportError:
    _HAS_YAML = False


@dataclass
class ProcessorConfig:
    max_phrase_duration: float = 2.5
    min_phrase_duration: float = 0.3
    max_words_per_phrase: int = 8
    split_on_commas: bool = True
    use_onset_detection: bool = False
    onset_blend_factor: float = 0.5


@dataclass
class VisualizerConfig:
    default_font: str = "block"
    refresh_rate: float = 0.05
    word_display_time: float = 0.3
    transition_style: str = "instant"
    colors_enabled: bool = True
    clear_screen: bool = True


@dataclass
class PullerConfig:
    search_threads: int = 5
    download_threads: int = 5
    request_delay: float = 0.05
    max_retries: int = 3
    retry_backoff: float = 0.5
    prefer_synced: bool = True
    preserve_structure: bool = True
    overwrite: bool = False
    # Transcribe songs with no lyrics online using Whisper (needs the "ai" extra).
    ai_transcribe: bool = False
    ai_model: str = "large-v3"
    ai_language: str = ""  # e.g. "es"; empty = detect per song
    ai_device: str = "auto"  # "auto", "cpu" or "cuda"


class Config:
    def __init__(self, config_file: Path | None = None):
        self.processor = ProcessorConfig()
        self.visualizer = VisualizerConfig()
        self.puller = PullerConfig()
        if config_file and config_file.exists():
            self.load(config_file)

    def load(self, config_file: Path):
        if config_file.suffix in ['.yaml', '.yml']:
            if not _HAS_YAML:
                raise ImportError("PyYAML is required to load .yaml config files")
            with open(config_file, encoding="utf-8") as f:
                data = yaml.safe_load(f)
        elif config_file.suffix == '.json':
            with open(config_file, encoding="utf-8") as f:
                data = json.load(f)
        else:
            raise ValueError(f"Unsupported config file format: {config_file.suffix}")
        self._update(data or {})

    def _update(self, data: dict[str, Any]) -> None:
        # Unknown sections and keys are ignored so old config files keep working.
        for section, values in data.items():
            target = getattr(self, section, None)
            if is_dataclass(target) and isinstance(values, dict):
                for key, value in values.items():
                    if hasattr(target, key):
                        setattr(target, key, value)

    def save(self, config_file: Path):
        data = self.to_dict()
        if config_file.suffix in ['.yaml', '.yml']:
            with open(config_file, 'w', encoding="utf-8") as f:
                yaml.dump(data, f, default_flow_style=False)
        elif config_file.suffix == '.json':
            with open(config_file, 'w', encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        else:
            raise ValueError(f"Unsupported config file format: {config_file.suffix}")

    def to_dict(self) -> dict[str, Any]:
        return {
            'processor': asdict(self.processor),
            'visualizer': asdict(self.visualizer),
            'puller': asdict(self.puller),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'Config':
        config = cls()
        config._update(data)
        return config


def load_config(config_file: Path | None = None) -> Config:
    """Load *config_file*, or the user's config.yaml (written by the TUI) when it is None."""
    if config_file is None:
        from lrc_tools.core import CONFIG_FILE
        config_file = CONFIG_FILE
    return Config(config_file)
