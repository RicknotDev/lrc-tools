"""Optional AI fallback: transcribe a song with Whisper to build a synced .lrc.

Needs the ``ai`` extra (``pip install "lrc-tools[ai]"``), which installs
faster-whisper. It runs on CPU or an NVIDIA GPU on Windows, macOS and Linux,
without PyTorch, and decodes audio itself (no ffmpeg needed).
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import shutil
import sys
from pathlib import Path

from lrc_tools.parser import format_timestamp

# Small models mishear sung lyrics badly, so the big one is the default.
DEFAULT_MODEL = "large-v3"
# Models offered in the TUI, with their download size.
MODELS = {
    "large-v3": "~3 GB, el más preciso (recomendado)",
    "large-v3-turbo": "~1.6 GB, bastante más rápido, algo menos preciso",
    "medium": "~1.5 GB, rápido pero se equivoca bastante con música",
}
INSTALL_HINT = 'python -m pip install "lrc-tools[ai]"  (or: python -m pip install faster-whisper)'
# Same pins as the "ai" extra in pyproject.toml.
PIP_PACKAGES = ["faster-whisper>=1.0", "av>=11,<19"]
# CUDA libraries CTranslate2 needs to use an NVIDIA GPU (wheels for Windows and Linux).
CUDA_PACKAGES = ["nvidia-cublas-cu12", "nvidia-cudnn-cu12==9.*"]
# Error text that means the GPU could not be used (missing CUDA libraries, old driver...).
_GPU_ERRORS = ("cuda", "cublas", "cudnn")


def whisper_available() -> bool:
    # The TUI may have just installed it, maybe into a user site folder that didn't exist at startup.
    import site

    user_site = site.getusersitepackages()
    if os.path.isdir(user_site) and user_site not in sys.path:
        site.addsitedir(user_site)
    importlib.invalidate_caches()
    return importlib.util.find_spec("faster_whisper") is not None


def has_nvidia_gpu() -> bool:
    """True when an NVIDIA GPU usable by CTranslate2 (or at least its driver) is present."""
    if sys.platform == "darwin":
        return False  # CTranslate2 has no Apple GPU backend
    if importlib.util.find_spec("ctranslate2") is not None:
        try:
            import ctranslate2

            return ctranslate2.get_cuda_device_count() > 0
        except Exception:
            pass
    return shutil.which("nvidia-smi") is not None


def is_gpu_error(error: BaseException) -> bool:
    return any(word in str(error).lower() for word in _GPU_ERRORS)


def model_downloaded(model: str) -> bool:
    if not whisper_available():
        return False
    try:
        from faster_whisper import download_model

        download_model(model, local_files_only=True)
        return True
    except Exception:
        return False


def install_command(pip_cmd: list[str], gpu: bool) -> list[str]:
    return pip_cmd + PIP_PACKAGES + (CUDA_PACKAGES if gpu else [])


def download_command(model: str) -> list[str]:
    code = f"from faster_whisper import download_model; print(download_model({model!r}))"
    return [sys.executable, "-c", code]


def _use_pip_cuda_libs() -> None:
    """Make the CUDA libraries from the nvidia-* pip wheels visible to CTranslate2."""
    for name in ("cublas", "cudnn"):
        try:
            module = importlib.import_module(f"nvidia.{name}")
        except ImportError:
            continue
        for root in getattr(module, "__path__", []):
            if os.name == "nt":
                bin_dir = Path(root) / "bin"
                if bin_dir.is_dir():
                    os.add_dll_directory(str(bin_dir))
                    os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
            else:
                import ctypes

                for lib in sorted((Path(root) / "lib").glob("lib*.so*")):
                    try:
                        ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
                    except OSError:
                        pass


def load_model(model: str = DEFAULT_MODEL, device: str = "auto", allow_download: bool = True):
    """Load a Whisper model once (downloaded on first use and cached, unless *allow_download* is False)."""
    if device != "cpu":
        try:
            _use_pip_cuda_libs()
        except Exception:
            pass
    from faster_whisper import WhisperModel

    # "auto" picks the GPU when CTranslate2 finds one and the fastest
    # precision the device supports (int8 on most CPUs).
    return WhisperModel(model, device=device, compute_type="auto", local_files_only=not allow_download)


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
