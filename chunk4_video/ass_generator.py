import json
import logging
from pathlib import Path

from config.settings import VIDEO_TYPE_PROFILES, SPEAKERS
from chunk4_video.font_manager import get_ass_font_name

logger = logging.getLogger(__name__)

SPEAKER_ASS_COLORS = {
    SPEAKERS["female"]["name"]: "&H0000D7FF",
    SPEAKERS["male"]["name"]: "&H00FFBF00",
}

WHITE_ASS = "&H00FFFFFF"
BLACK_ASS = "&H00000000"
SHADOW_ASS = "&H80000000"


class ASSGenerator:

    def generate(self, subtitle_json_path, video_type, output_path):
        subtitle_json_path = Path(subtitle_json_path)
        output_path = Path(output_path)

        logger.info(
            "Generating ASS subtitles | source=%s | type=%s",
            subtitle_json_path, video_type,
        )

        with open(subtitle_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        entries = data["entries"]
        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        width = dims["width"]
        height = dims["height"]

        font_name = get_ass_font_name()

        if video_type == "short":
            font_size = 40
            margin_v = 280
            margin_lr = 60
        elif video_type == "regular":
            font_size = 44
            margin_v = 60
            margin_lr = 80
        else:
            font_size = 44
            margin_v = 60
            margin_lr = 100

        ass_content = self._build_ass(
            entries=entries,
            width=width,
            height=height,
            font_name=font_name,
            font_size=font_size,
            margin_v=margin_v,
            margin_lr=margin_lr,
        )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(ass_content)

        logger.info(
            "ASS file generated | path=%s | entries=%d | size=%d bytes",
            output_path, len(entries), output_path.stat().st_size,
        )
        return output_path

    def _build_ass(self, entries, width, height, font_name,
                   font_size, margin_v, margin_lr):
        lines = []

        lines.append("[Script Info]")
        lines.append("Title: TalkNerd")
        lines.append("ScriptType: v4.00+")
        lines.append("WrapStyle: 0")
        lines.append(f"PlayResX: {width}")
        lines.append(f"PlayResY: {height}")
        lines.append("ScaledBorderAndShadow: yes")
        lines.append("")

        lines.append("[V4+ Styles]")
        lines.append(
            "Format: Name, Fontname, Fontsize, PrimaryColour, "
            "SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, "
            "BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding"
        )

        for speaker_name, color in SPEAKER_ASS_COLORS.items():
            lines.append(
                f"Style: {speaker_name},{font_name},{font_size},"
                f"{WHITE_ASS},{color},{BLACK_ASS},{SHADOW_ASS},"
                f"0,0,0,0,"
                f"100,100,0,0,"
                f"1,2,1,2,"
                f"{margin_lr},{margin_lr},{margin_v},1"
            )

        lines.append(
            f"Style: Default,{font_name},{font_size},"
            f"{WHITE_ASS},{WHITE_ASS},{BLACK_ASS},{SHADOW_ASS},"
            f"0,0,0,0,"
            f"100,100,0,0,"
            f"1,2,1,2,"
            f"{margin_lr},{margin_lr},{margin_v},1"
        )

        lines.append("")

        lines.append("[Events]")
        lines.append(
            "Format: Layer, Start, End, Style, Name, "
            "MarginL, MarginR, MarginV, Effect, Text"
        )

        for entry in entries:
            start = self._ms_to_ass_time(entry["start_ms"])
            end = self._ms_to_ass_time(entry["end_ms"])
            speaker = entry["speaker"]
            text = entry["text"]

            style = speaker if speaker in SPEAKER_ASS_COLORS else "Default"

            speaker_color = SPEAKER_ASS_COLORS.get(speaker, WHITE_ASS)
            ass_text = (
                f"{{\\c{speaker_color}}}{speaker}: "
                f"{{\\c{WHITE_ASS}}}{text}"
            )

            lines.append(
                f"Dialogue: 0,{start},{end},{style},"
                f"{speaker},0,0,0,,{ass_text}"
            )

        return "\n".join(lines)

    def _ms_to_ass_time(self, ms):
        if ms < 0:
            ms = 0

        hours = int(ms // 3600000)
        remaining = ms % 3600000
        minutes = int(remaining // 60000)
        remaining = remaining % 60000
        seconds = int(remaining // 1000)
        centiseconds = int((remaining % 1000) / 10)

        return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"