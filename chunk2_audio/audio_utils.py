import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def check_ffmpeg():
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        logger.error("ffmpeg is not installed or not found in PATH")
        raise EnvironmentError(
            "ffmpeg is required but not found.\n"
            "Install it:\n"
            "  Windows: winget install FFmpeg\n"
            "  Mac:     brew install ffmpeg\n"
            "  Linux:   sudo apt install ffmpeg\n"
            "Then restart your terminal."
        )
    logger.info("ffmpeg found | path=%s", ffmpeg_path)
    return True


def format_duration_ms(ms):
    total_seconds = int(ms / 1000)
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:02d}"


def validate_audio_file(filepath):
    path = Path(filepath)
    if not path.exists():
        logger.error("Audio file does not exist | path=%s", path)
        return False
    size = path.stat().st_size
    if size < 1000:
        logger.error("Audio file too small (likely corrupt) | path=%s | size=%d bytes", path, size)
        return False
    logger.debug("Audio file valid | path=%s | size=%d bytes", path, size)
    return True