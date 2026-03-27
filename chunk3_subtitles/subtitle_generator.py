import json
import logging
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

SPEAKER_COLORS = {
    "Sarah": "#FFD700",
    "James": "#00BFFF",
}

DEFAULT_COLOR = "#FFFFFF"
MAX_CHARS_PER_LINE = 42


# ──────────────────────────────────────────
# Models
# ──────────────────────────────────────────

class SubtitleEntry(BaseModel):
    index: int
    start_ms: float
    end_ms: float
    start_srt: str
    end_srt: str
    speaker: str
    gender: str
    text: str
    text_display: str
    color: str


class SubtitleResult(BaseModel):
    srt_path: str
    json_path: str
    total_entries: int
    total_duration_ms: float
    total_duration_display: str


# ──────────────────────────────────────────
# Generator
# ──────────────────────────────────────────

class SubtitleGenerator:

    def generate(self, audio_result, output_dir):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "Starting subtitle generation | segments=%d | output=%s",
            len(audio_result.segments), output_dir,
        )

        entries = self._build_entries(audio_result.segments)

        srt_path = output_dir / "subtitles.srt"
        self._write_srt(entries, srt_path)

        json_path = output_dir / "subtitles.json"
        self._write_json(entries, audio_result, json_path)

        total_duration_ms = audio_result.total_duration_ms
        duration_display = audio_result.total_duration_display

        result = SubtitleResult(
            srt_path=str(srt_path),
            json_path=str(json_path),
            total_entries=len(entries),
            total_duration_ms=total_duration_ms,
            total_duration_display=duration_display,
        )

        logger.info(
            "Subtitles generated | entries=%d | duration=%s | srt=%s",
            len(entries), duration_display, srt_path,
        )

        return result

    def _build_entries(self, segments):
        entries = []

        for i, seg in enumerate(segments):
            speaker = seg.speaker
            color = SPEAKER_COLORS.get(speaker, DEFAULT_COLOR)

            display_text = f"{speaker}: {seg.text}"
            wrapped = self._word_wrap(display_text)
            text_display = "\n".join(wrapped)

            start_srt = self._ms_to_srt_time(seg.start_ms)
            end_srt = self._ms_to_srt_time(seg.end_ms)

            entry = SubtitleEntry(
                index=i + 1,
                start_ms=seg.start_ms,
                end_ms=seg.end_ms,
                start_srt=start_srt,
                end_srt=end_srt,
                speaker=speaker,
                gender=seg.gender,
                text=seg.text,
                text_display=text_display,
                color=color,
            )

            entries.append(entry)

            logger.debug(
                "Subtitle entry %d | speaker=%s | %s --> %s | chars=%d",
                i + 1, speaker, start_srt, end_srt, len(seg.text),
            )

        return entries

    def _write_srt(self, entries, output_path):
        lines = []

        for entry in entries:
            lines.append(str(entry.index))
            lines.append(f"{entry.start_srt} --> {entry.end_srt}")
            lines.append(entry.text_display)
            lines.append("")

        srt_content = "\n".join(lines)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(srt_content)

        logger.info(
            "SRT file written | path=%s | entries=%d | size=%d bytes",
            output_path, len(entries), output_path.stat().st_size,
        )

    def _write_json(self, entries, audio_result, output_path):
        data = {
            "total_entries": len(entries),
            "total_duration_ms": audio_result.total_duration_ms,
            "total_duration_display": audio_result.total_duration_display,
            "speaker_colors": SPEAKER_COLORS,
            "entries": [entry.model_dump() for entry in entries],
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(
            "Subtitle JSON written | path=%s | entries=%d",
            output_path, len(entries),
        )

    def _ms_to_srt_time(self, ms):
        if ms < 0:
            ms = 0

        hours = int(ms // 3600000)
        remaining = ms % 3600000
        minutes = int(remaining // 60000)
        remaining = remaining % 60000
        seconds = int(remaining // 1000)
        millis = int(remaining % 1000)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"

    def _word_wrap(self, text):
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            if current_line:
                test = f"{current_line} {word}"
            else:
                test = word

            if len(test) <= MAX_CHARS_PER_LINE:
                current_line = test
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        return lines

    def preview(self, subtitle_result, entries_to_show=5):
        lines = [
            "",
            "=" * 60,
            "  SUBTITLE GENERATION SUMMARY",
            "=" * 60,
            f"  Total Entries   : {subtitle_result.total_entries}",
            f"  Total Duration  : {subtitle_result.total_duration_display}",
            f"  SRT File        : {subtitle_result.srt_path}",
            f"  JSON File       : {subtitle_result.json_path}",
            "-" * 60,
            f"  FIRST {entries_to_show} ENTRIES",
            "-" * 60,
        ]

        json_path = Path(subtitle_result.json_path)
        if json_path.exists():
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            for entry in data["entries"][:entries_to_show]:
                time_range = (
                    f"{entry['start_srt']} --> {entry['end_srt']}"
                )
                lines.append(f"  [{entry['index']:2d}] {time_range}")
                for text_line in entry["text_display"].split("\n"):
                    lines.append(f"       {text_line}")
                lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)