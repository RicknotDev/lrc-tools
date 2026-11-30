"""Audio file utilities."""

import subprocess
from pathlib import Path

AUDIO_EXTENSIONS = {'.mp3', '.flac', '.m4a', '.ogg', '.opus', '.wav', '.wma', '.aac'}


def get_audio_duration(audio_path: Path) -> float | None:
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', str(audio_path)],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception:
        pass
    return None


def find_audio_for_lrc(lrc_path: Path, audio_dir: Path) -> Path | None:
    base_name = lrc_path.stem
    for ext in AUDIO_EXTENSIONS:
        audio_path = audio_dir / f"{base_name}{ext}"
        if audio_path.exists():
            return audio_path
    # Anywhere below audio_dir, ignoring case of name and extension.
    for audio_file in get_audio_files(audio_dir):
        if audio_file.stem.lower() == base_name.lower():
            return audio_file
    return None


def get_audio_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*") if p.suffix.lower() in AUDIO_EXTENSIONS and p.is_file())


def find_lrc_for_audio(audio_path: Path, lrc_dir: Path,
                       artist: str = None, title: str = None,
                       is_wlrc: bool = False) -> Path | None:
    if not lrc_dir.exists():
        return None

    def normalize(s):
        return ''.join(c.lower() for c in s if c.isalnum())

    extension = '.wlrc' if is_wlrc else '.lrc'

    lrc_exact = audio_path.with_suffix(extension)
    if lrc_exact.exists():
        return lrc_exact

    lrc_in_dir = lrc_dir / f"{audio_path.stem}{extension}"
    if lrc_in_dir.exists():
        return lrc_in_dir

    if artist and title:
        normalized_target = normalize(f"{artist}{title}")
        for lrc_file in lrc_dir.rglob(f"*{extension}"):
            normalized_file = normalize(lrc_file.stem)
            if normalized_file == normalized_target:
                return lrc_file

    audio_normalized = normalize(audio_path.stem)
    for lrc_file in lrc_dir.rglob(f"*{extension}"):
        lrc_normalized = normalize(lrc_file.stem)
        if lrc_normalized == audio_normalized:
            return lrc_file

    return None
