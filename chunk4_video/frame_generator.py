import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.settings import (
    CHANNEL_NAME,
    VIDEO_TYPE_PROFILES,
    CHARACTER_PROFILES,
    TEMPLATE_FILES,
    SPEAKER_TEMPLATE_MAP,
)
from chunk4_video.font_manager import find_font

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────
# Colors
# ──────────────────────────────────────────
WHITE = (255, 255, 255)
OFF_WHITE = (230, 230, 240)
DIM_GRAY = (100, 100, 130)
BUBBLE_BG = (18, 16, 38, 230)
BUBBLE_BORDER = (50, 48, 75, 120)
TITLE_BG = (10, 8, 28, 180)

# ──────────────────────────────────────────
# Layout — where to place title and subtitle
# ──────────────────────────────────────────
TEXT_LAYOUT = {
    "short": {
        "title_y": 140,
        "title_max_width_offset": 100,
        "channel_y": 100,
        "font_channel": 24,
        "font_title": 34,
        "title_spacing": 8,
        "title_bg_pad_top": 80,
        "title_bg_pad_bottom": 20,
        "bubble_margin_bottom": 260,
        "bubble_pad_x": 50,
        "bubble_pad_inner": 22,
        "bubble_accent_w": 6,
        "bubble_radius": 16,
        "font_speaker": 30,
        "font_text": 28,
        "line_height": 38,
    },
    "wide": {
        "title_y": 85,
        "title_max_width_offset": 200,
        "channel_y": 45,
        "font_channel": 22,
        "font_title": 38,
        "title_spacing": 6,
        "title_bg_pad_top": 25,
        "title_bg_pad_bottom": 15,
        "bubble_margin_bottom": 100,
        "bubble_pad_x": 80,
        "bubble_pad_inner": 26,
        "bubble_accent_w": 6,
        "bubble_radius": 16,
        "font_speaker": 32,
        "font_text": 30,
        "line_height": 40,
    },
}


class FrameGenerator:

    def __init__(self):
        self.font_regular = find_font(bold=False)
        self.font_bold = find_font(bold=True)
        self.template_cache = {}
        self.speakers = list(CHARACTER_PROFILES.keys())

    def generate_all_frames(self, segments, topic_title, video_type,
                            output_dir):
        output_dir = Path(output_dir)
        frames_dir = output_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        width = dims["width"]
        height = dims["height"]
        layout_key = "short" if video_type == "short" else "wide"
        layout = TEXT_LAYOUT[layout_key]

        logger.info(
            "Generating frames from templates | segments=%d | type=%s | "
            "size=%dx%d",
            len(segments), video_type, width, height,
        )

        # Validate templates exist
        self._validate_templates(layout_key)

        frame_paths = []

        for i, seg in enumerate(segments):
            # Get correct template
            template = self._get_template(seg.speaker, layout_key, width, height)

            # Create frame with title + subtitle
            frame = self._create_frame(
                template.copy(), seg.speaker, seg.text,
                topic_title, width, height, layout,
            )

            frame_path = frames_dir / f"frame_{i + 1:04d}_{seg.speaker.lower()}.png"
            frame.save(str(frame_path), "PNG")
            frame_paths.append({
                "path": str(frame_path),
                "duration_ms": seg.end_ms - seg.start_ms,
                "type": "speaking",
                "speaker": seg.speaker,
            })

            logger.debug(
                "Frame %d | speaker=%s | %.1fs",
                i + 1, seg.speaker, (seg.end_ms - seg.start_ms) / 1000,
            )

            # Pause frame between segments
            if i < len(segments) - 1:
                gap_ms = segments[i + 1].start_ms - seg.end_ms
                if gap_ms > 50:
                    pause_template = self._get_template(
                        None, layout_key, width, height,
                    )
                    pause_frame = self._create_pause_frame(
                        pause_template.copy(), topic_title,
                        width, height, layout,
                    )
                    pause_path = frames_dir / f"frame_{i + 1:04d}_pause.png"
                    pause_frame.save(str(pause_path), "PNG")
                    frame_paths.append({
                        "path": str(pause_path),
                        "duration_ms": gap_ms,
                        "type": "pause",
                        "speaker": "none",
                    })

        logger.info(
            "All frames generated | total=%d | dir=%s",
            len(frame_paths), frames_dir,
        )
        return frame_paths

    # ──────────────────────────────────────
    # Template Loading
    # ──────────────────────────────────────

    def _validate_templates(self, layout_key):
        templates = TEMPLATE_FILES.get(layout_key, {})

        if not templates:
            raise FileNotFoundError(
                f"No templates configured for layout '{layout_key}'"
            )

        for key, path in templates.items():
            if not path.exists():
                raise FileNotFoundError(
                    f"Template image not found: {path}\n"
                    f"Please place your template images in the correct folder."
                )

        logger.info(
            "Templates validated | layout=%s | count=%d",
            layout_key, len(templates),
        )

    def _get_template(self, speaker_name, layout_key, width, height):
        # Determine which template to use
        if speaker_name is None:
            template_key = "both_listening"
        else:
            template_key = SPEAKER_TEMPLATE_MAP.get(
                speaker_name, "both_listening",
            )

        # For short layout: only both_listening exists
        templates = TEMPLATE_FILES.get(layout_key, {})
        if template_key not in templates:
            template_key = "both_listening"

        # Cache key
        cache_key = f"{layout_key}_{template_key}"

        if cache_key not in self.template_cache:
            path = templates[template_key]
            img = Image.open(str(path)).convert("RGBA")
            img = img.resize((width, height), Image.LANCZOS)
            self.template_cache[cache_key] = img

            logger.info(
                "Template loaded and cached | key=%s | path=%s | resized=%dx%d",
                cache_key, path.name, width, height,
            )

        return self.template_cache[cache_key].copy()

    # ──────────────────────────────────────
    # Frame Creation
    # ──────────────────────────────────────

    def _create_frame(self, template, speaker, text, topic_title,
                      width, height, layout):
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Add title at top
        self._draw_title(draw, width, topic_title, layout)

        # Add speech bubble at bottom
        self._draw_speech_bubble(draw, width, height, speaker, text, layout)

        # Composite
        result = Image.alpha_composite(template, overlay)
        return result.convert("RGB")

    def _create_pause_frame(self, template, topic_title, width, height,
                            layout):
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Only title, no subtitle during pause
        self._draw_title(draw, width, topic_title, layout)

        result = Image.alpha_composite(template, overlay)
        return result.convert("RGB")

    # ──────────────────────────────────────
    # Title Overlay
    # ──────────────────────────────────────

    def _draw_title(self, draw, width, topic_title, layout):
        font_channel = self._load_font(layout["font_channel"], bold=True)
        font_title = self._load_font(layout["font_title"], bold=True)

        sarah_highlight = CHARACTER_PROFILES[self.speakers[0]]["highlight"]

        # Calculate title text height
        max_w = width - layout["title_max_width_offset"]
        wrapped = self._wrap_text(topic_title, font_title, max_w)
        title_block_h = len(wrapped) * (layout["font_title"] + layout["title_spacing"])

        # Semi-transparent background behind title
        bg_top = layout["title_bg_pad_top"]
        bg_bottom = layout["title_y"] + title_block_h + layout["title_bg_pad_bottom"]

        draw.rectangle(
            [0, bg_top - 10, width, bg_bottom],
            fill=TITLE_BG,
        )

        # Channel name
        draw.text(
            (width // 2, layout["channel_y"]),
            CHANNEL_NAME.upper(),
            fill=sarah_highlight,
            font=font_channel,
            anchor="mt",
        )

        # Topic title
        draw.multiline_text(
            (width // 2, layout["title_y"]),
            "\n".join(wrapped),
            fill=WHITE,
            font=font_title,
            anchor="mt",
            align="center",
            spacing=layout["title_spacing"],
        )

    # ──────────────────────────────────────
    # Speech Bubble
    # ──────────────────────────────────────

    def _draw_speech_bubble(self, draw, width, height, speaker, text,
                            layout):
        font_speaker = self._load_font(layout["font_speaker"], bold=True)
        font_text = self._load_font(layout["font_text"], bold=False)
        line_h = layout["line_height"]

        pad_x = layout["bubble_pad_x"]
        pad_inner = layout["bubble_pad_inner"]
        accent_w = layout["bubble_accent_w"]
        radius = layout["bubble_radius"]

        profile = CHARACTER_PROFILES.get(speaker, {})
        accent_color = profile.get("highlight", (255, 255, 255))

        # Speaker on left or right
        speaker_idx = (
            self.speakers.index(speaker) if speaker in self.speakers else 0
        )
        accent_on_left = (speaker_idx == 0)

        # Wrap text
        available_w = width - 2 * pad_x - 2 * pad_inner - accent_w - 10
        wrapped = self._wrap_text(text, font_text, available_w)

        # Calculate bubble size
        # Speaker name line + text lines
        text_block_h = (len(wrapped) + 1) * line_h
        bubble_h = text_block_h + 2 * pad_inner

        bubble_bottom = height - layout["bubble_margin_bottom"]
        bubble_top = bubble_bottom - bubble_h

        # Main bubble
        draw.rounded_rectangle(
            [pad_x, bubble_top, width - pad_x, bubble_bottom],
            radius=radius,
            fill=BUBBLE_BG,
            outline=BUBBLE_BORDER,
            width=1,
        )

        # Accent strip
        if accent_on_left:
            draw.rounded_rectangle(
                [pad_x, bubble_top, pad_x + accent_w, bubble_bottom],
                radius=radius,
                fill=(*accent_color, 220),
            )
            text_x = pad_x + accent_w + pad_inner
        else:
            draw.rounded_rectangle(
                [width - pad_x - accent_w, bubble_top,
                 width - pad_x, bubble_bottom],
                radius=radius,
                fill=(*accent_color, 220),
            )
            text_x = pad_x + pad_inner

        # Pointer triangle
        pointer_y = bubble_top + 25
        if accent_on_left:
            draw.polygon(
                [
                    (pad_x - 10, pointer_y + 8),
                    (pad_x + 2, pointer_y),
                    (pad_x + 2, pointer_y + 16),
                ],
                fill=(*accent_color, 200),
            )
        else:
            draw.polygon(
                [
                    (width - pad_x + 10, pointer_y + 8),
                    (width - pad_x - 2, pointer_y),
                    (width - pad_x - 2, pointer_y + 16),
                ],
                fill=(*accent_color, 200),
            )

        # Speaker name
        text_y = bubble_top + pad_inner
        draw.text(
            (text_x, text_y),
            f"{speaker}:",
            fill=accent_color,
            font=font_speaker,
        )
        text_y += line_h

        # Dialogue text
        for line in wrapped:
            draw.text(
                (text_x, text_y),
                line,
                fill=OFF_WHITE,
                font=font_text,
            )
            text_y += line_h

    # ──────────────────────────────────────
    # Utilities
    # ──────────────────────────────────────

    def _load_font(self, size, bold=False):
        font_path = self.font_bold if bold else self.font_regular
        if not font_path:
            font_path = self.font_bold or self.font_regular
        try:
            if font_path:
                return ImageFont.truetype(font_path, size)
        except Exception:
            pass
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    def _wrap_text(self, text, font, max_width):
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            try:
                bbox = font.getbbox(test)
                tw = bbox[2] - bbox[0]
            except Exception:
                tw = len(test) * 20
            if tw <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines if lines else [text]