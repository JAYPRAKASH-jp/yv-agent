import subprocess
import logging
import platform
from pathlib import Path

from config.settings import VIDEO_FPS, VIDEO_CRF, VIDEO_TYPE_PROFILES
from chunk4_video.models import VideoResult

logger = logging.getLogger(__name__)


class VideoAssembler:

    def assemble(self, background_path, audio_path, ass_path,
                 output_path, video_type):
        background_path = Path(background_path)
        audio_path = Path(audio_path)
        ass_path = Path(ass_path)
        output_path = Path(output_path)

        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        resolution = f"{dims['width']}x{dims['height']}"

        logger.info(
            "Starting video assembly | bg=%s | audio=%s | ass=%s | "
            "output=%s | type=%s | resolution=%s",
            background_path.name, audio_path.name,
            ass_path.name, output_path.name, video_type, resolution,
        )

        ass_escaped = self._escape_path(ass_path)

        cmd = [
            "ffmpeg",
            "-y",
            "-loop", "1",
            "-i", str(background_path),
            "-i", str(audio_path),
            "-vf", f"ass='{ass_escaped}'",
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "44100",
            "-r", str(VIDEO_FPS),
            "-crf", str(VIDEO_CRF),
            "-pix_fmt", "yuv420p",
            "-shortest",
            "-movflags", "+faststart",
            str(output_path),
        ]

        logger.info("FFmpeg command: %s", " ".join(cmd))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,
            )

            if result.returncode != 0:
                logger.error(
                    "FFmpeg failed | returncode=%d | stderr=%s",
                    result.returncode, result.stderr[-800:],
                )
                raise RuntimeError(
                    f"FFmpeg failed (code {result.returncode}): "
                    f"{result.stderr[-300:]}"
                )

            file_size = output_path.stat().st_size
            file_size_mb = round(file_size / (1024 * 1024), 2)

            logger.info(
                "Video assembled | path=%s | size=%.2f MB | resolution=%s",
                output_path, file_size_mb, resolution,
            )

            duration_display = self._get_duration(output_path)

            video_result = VideoResult(
                video_path=str(output_path),
                thumbnail_path="",
                background_path=str(background_path),
                ass_path=str(ass_path),
                duration_display=duration_display,
                resolution=resolution,
                file_size_mb=file_size_mb,
                video_type=video_type,
            )

            return video_result

        except subprocess.TimeoutExpired:
            logger.error("FFmpeg timed out after 600 seconds")
            raise RuntimeError("FFmpeg timed out")
        except FileNotFoundError:
            logger.error("FFmpeg not found. Please install FFmpeg.")
            raise

    def _escape_path(self, path):
        path_str = str(Path(path).resolve())

        if platform.system() == "Windows":
            path_str = path_str.replace("\\", "/")
            path_str = path_str.replace(":", "\\:")

        return path_str

    def _get_duration(self, video_path):
        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=10,
            )

            if result.returncode == 0 and result.stdout.strip():
                total_seconds = float(result.stdout.strip())
                minutes = int(total_seconds // 60)
                seconds = int(total_seconds % 60)
                duration = f"{minutes:02d}:{seconds:02d}"
                logger.info("Video duration: %s", duration)
                return duration

        except Exception as exc:
            logger.warning("Could not get duration: %s", exc)

        return "unknown"