import subprocess
import logging
import platform
from pathlib import Path

from config.settings import VIDEO_FPS, VIDEO_CRF, VIDEO_TYPE_PROFILES, VIDEO_STYLE
from chunk4_video.models import VideoResult

logger = logging.getLogger(__name__)


class VideoAssembler:

    def assemble(self, background_path, audio_path, ass_path,
                 output_path, video_type):
        """Static mode — single background image + ASS subtitles."""
        return self._assemble_static(
            background_path, audio_path, ass_path, output_path, video_type,
        )

    def assemble_animated(self, frame_data, audio_path, output_path,
                          video_type):
        """Animated mode — per-segment frames + audio."""
        return self._assemble_from_frames(
            frame_data, audio_path, output_path, video_type,
        )

    # ──────────────────────────────────────
    # Static Assembly (old approach)
    # ──────────────────────────────────────

    def _assemble_static(self, background_path, audio_path, ass_path,
                         output_path, video_type):
        background_path = Path(background_path)
        audio_path = Path(audio_path)
        ass_path = Path(ass_path)
        output_path = Path(output_path)

        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        resolution = f"{dims['width']}x{dims['height']}"

        logger.info(
            "Static assembly | bg=%s | audio=%s | resolution=%s",
            background_path.name, audio_path.name, resolution,
        )

        ass_escaped = self._escape_path(ass_path)

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", str(background_path),
            "-i", str(audio_path),
            "-vf", f"ass='{ass_escaped}'",
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-r", str(VIDEO_FPS),
            "-crf", str(VIDEO_CRF),
            "-pix_fmt", "yuv420p",
            "-shortest",
            "-movflags", "+faststart",
            str(output_path),
        ]

        return self._run_ffmpeg(cmd, output_path, video_type)

    # ──────────────────────────────────────
    # Animated Assembly (new approach)
    # ──────────────────────────────────────

    def _assemble_from_frames(self, frame_data, audio_path, output_path,
                              video_type):
        audio_path = Path(audio_path)
        output_path = Path(output_path)
        frames_dir = Path(frame_data[0]["path"]).parent
        concat_file = frames_dir.parent / "concat.txt"

        logger.info(
            "Animated assembly | frames=%d | audio=%s",
            len(frame_data), audio_path.name,
        )

        # Write concat file
        lines = []
        for i, fd in enumerate(frame_data):
            escaped = self._escape_path_for_concat(fd["path"])
            duration_s = fd["duration_ms"] / 1000.0

            lines.append(f"file '{escaped}'")
            lines.append(f"duration {duration_s:.4f}")

        # FFmpeg concat needs last file repeated without duration
        if frame_data:
            last_escaped = self._escape_path_for_concat(
                frame_data[-1]["path"]
            )
            lines.append(f"file '{last_escaped}'")

        with open(concat_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info("Concat file written | path=%s | entries=%d",
                     concat_file, len(frame_data))

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-i", str(audio_path),
            "-c:v", "libx264",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-r", str(VIDEO_FPS),
            "-crf", str(VIDEO_CRF),
            "-pix_fmt", "yuv420p",
            "-shortest",
            "-movflags", "+faststart",
            str(output_path),
        ]

        return self._run_ffmpeg(cmd, output_path, video_type)

    # ──────────────────────────────────────
    # Shared
    # ──────────────────────────────────────

    def _run_ffmpeg(self, cmd, output_path, video_type):
        output_path = Path(output_path)

        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        resolution = f"{dims['width']}x{dims['height']}"

        logger.info("FFmpeg command: %s", " ".join(cmd))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=900,
            )

            if result.returncode != 0:
                logger.error(
                    "FFmpeg failed | code=%d | stderr=%s",
                    result.returncode, result.stderr[-800:],
                )
                raise RuntimeError(
                    f"FFmpeg failed (code {result.returncode}): "
                    f"{result.stderr[-300:]}"
                )

            file_size = output_path.stat().st_size
            file_size_mb = round(file_size / (1024 * 1024), 2)

            duration_display = self._get_duration(output_path)

            logger.info(
                "Video assembled | path=%s | size=%.2f MB | "
                "duration=%s | resolution=%s",
                output_path, file_size_mb, duration_display, resolution,
            )

            return VideoResult(
                video_path=str(output_path),
                thumbnail_path="",
                background_path="",
                ass_path="",
                duration_display=duration_display,
                resolution=resolution,
                file_size_mb=file_size_mb,
                video_type=video_type,
            )

        except subprocess.TimeoutExpired:
            logger.error("FFmpeg timed out after 900s")
            raise RuntimeError("FFmpeg timed out")
        except FileNotFoundError:
            logger.error("FFmpeg not found")
            raise

    def _escape_path(self, path):
        path_str = str(Path(path).resolve())
        if platform.system() == "Windows":
            path_str = path_str.replace("\\", "/")
            path_str = path_str.replace(":", "\\:")
        return path_str

    def _escape_path_for_concat(self, path):
        path_str = str(Path(path).resolve())
        if platform.system() == "Windows":
            path_str = path_str.replace("\\", "/")
        return path_str

    def _get_duration(self, video_path):
        try:
            cmd = [
                "ffprobe", "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=10,
            )
            if result.returncode == 0 and result.stdout.strip():
                total = float(result.stdout.strip())
                mins = int(total // 60)
                secs = int(total % 60)
                return f"{mins:02d}:{secs:02d}"
        except Exception as exc:
            logger.warning("Could not get duration: %s", exc)
        return "unknown"