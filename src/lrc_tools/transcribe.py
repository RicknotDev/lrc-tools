"""Optional AI fallback: transcribe a song with Whisper to build a synced .lrc.

Needs the ``ai`` extra (``pip install "lrc-tools[ai]"``), which installs
faster-whisper. It runs on CPU or an NVIDIA GPU on Windows, macOS and Linux,
without PyTorch, and decodes audio itself (no ffmpeg needed).
"""

from __future__ import annotations

from pathlib import Path

from lrc_tools.parser import format_timestamp

# Small models mishear sung lyrics badly, so the big one is the default.
DEFAULT_MODEL = "large-v3"
INSTALL_HINT = 'python -m pip install "lrc-tools[ai]"  (or: python -m pip install faster-whisper)'


def whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return True


def load_model(model: str = DEFAULT_MODEL, device: str = "auto"):
    """Load a Whisper model once (it is downloaded on first use and cached)."""
    from faster_whisper import WhisperModel

    # "auto" picks the GPU when CTranslate2 finds one and the fastest
    # precision the device supports (int8 on most CPUs).
    return WhisperModel(model, device=device, compute_type="auto")


def segments_to_lrc(segments, artist: str = "", title: str = "", model: str = DEFAULT_MODEL) -> str:
    """Turn Whisper segments (objects with ``start``, ``end``, ``text``) into LRC text."""
    lines = []
    if artist:
        lines.append(f"[ar:{artist}]")
    if title:
        lines.append(f"[ti:{title}]")
    lines.append(f"[by:lrc-tools whisper {model}]")
    header = len(lines)
    for seg in segments:
        text = " ".join(seg.text.split())
        if not text:
            continue
        lines.append(f"{format_timestamp(seg.start)}{text}")
    if len(lines) == header:
        return ""  # nothing was sung (instrumental or unreadable audio)
    return "\n".join(lines) + "\n"


def transcribe_to_lrc(
    whisper_model,
    audio_path: Path,
    artist: str = "",
    title: str = "",
    language: str | None = None,
    model_name: str = DEFAULT_MODEL,
) -> str:
    """Transcribe *audio_path* and return LRC text, or "" when no lyrics were heard."""
    segments, _info = whisper_model.transcribe(
        str(audio_path),
        language=language or None,
        beam_size=5,
        vad_filter=True,  # skip instrumental parts, where Whisper tends to invent text
        condition_on_previous_text=False,  # avoids the same line repeating in loops
    )
    return segments_to_lrc(segments, artist, title, model_name)
