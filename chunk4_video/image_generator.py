import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.settings import (
    CHANNEL_NAME,
    SPEAKERS,
    VIDEO_TYPE_PROFILES,
    THUMBNAIL_DIMENSIONS,
)
from chunk4_video.font_manager import find_font

logger = logging.getLogger(__name__)

GRADIENT_TOP = (12, 12, 35)
GRADIENT_BOTTOM = (30, 15, 55)

THUMBNAIL_GRADIENT_TOP = (20, 20, 70)
THUMBNAIL_GRADIENT_BOTTOM = (70, 20, 90)

SARAH_COLOR = (255, 215, 0)
JAMES_COLOR = (0, 191, 255)

WHITE = (255, 255, 255)
LIGHT_GRAY = (180, 180, 200)
DIM_GRAY = (100, 100, 130)
ACCENT_LINE = (80, 80, 120)


class ImageGenerator:

    def __init__(self):
        self.font_regular = find_font(bold=False)
        self.font_bold = find_font(bold=True)

    def create_background(self, topic_title, video_type, output_path):
        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        width = dims["width"]
        height = dims["height"]

        logger.info(
            "Creating background | type=%s | size=%dx%d",
            video_type, width, height,
        )

        image = self._draw_gradient(width, height, GRADIENT_TOP, GRADIENT_BOTTOM)
        draw = ImageDraw.Draw(image)

        if video_type == "short":
            self._draw_short_layout(draw, width, height, topic_title)
        else:
            self._draw_wide_layout(draw, width, height, topic_title, video_type)

        output_path = Path(output_path)
        image.save(str(output_path), "PNG", quality=95)

        logger.info(
            "Background created | path=%s | size=%d bytes",
            output_path, output_path.stat().st_size,
        )
        return output_path

    def create_thumbnail(self, topic_title, video_type, output_path):
        width = THUMBNAIL_DIMENSIONS["width"]
        height = THUMBNAIL_DIMENSIONS["height"]

        logger.info("Creating thumbnail | size=%dx%d | type=%s", width, height, video_type)

        image = self._draw_gradient(
            width, height, THUMBNAIL_GRADIENT_TOP, THUMBNAIL_GRADIENT_BOTTOM,
        )
        draw = ImageDraw.Draw(image)

        # Channel name — top
        font_channel = self._load_font(32, bold=True)
        draw.text(
            (width // 2, 50),
            CHANNEL_NAME.upper(),
            fill=SARAH_COLOR,
            font=font_channel,
            anchor="mt",
        )

        # Video type badge
        if video_type != "short":
            badge_text = "FULL LESSON" if video_type == "long" else "LESSON"
            font_badge = self._load_font(22, bold=True)
            draw.text(
                (width // 2, 90),
                badge_text,
                fill=JAMES_COLOR,
                font=font_badge,
                anchor="mt",
            )

        # Topic title — center
        font_title = self._load_font(72, bold=True)
        wrapped = self._wrap_text(topic_title, font_title, width - 160)
        title_block = "\n".join(wrapped)

        draw.multiline_text(
            (width // 2, height // 2 - 20),
            title_block,
            fill=WHITE,
            font=font_title,
            anchor="mm",
            align="center",
            spacing=16,
        )

        # Duration badge
        if video_type == "regular":
            duration_text = "Upgrade Your English Today"
        elif video_type == "long":
            duration_text = "Upgrade Your English Today"
        else:
            duration_text = "Speak This Instantly"

        font_dur = self._load_font(26, bold=True)
        dur_y = height - 130

        bbox = font_dur.getbbox(duration_text)
        text_w = bbox[2] - bbox[0]
        pad = 16

        draw.rounded_rectangle(
            [width // 2 - text_w // 2 - pad, dur_y - 18,
             width // 2 + text_w // 2 + pad, dur_y + 18],
            radius=10,
            fill=(200, 50, 50),
        )
        draw.text(
            (width // 2, dur_y),
            duration_text,
            fill=WHITE,
            font=font_dur,
            anchor="mm",
        )

        # Speaker names
        font_speaker = self._load_font(36, bold=False)
        sarah_name = SPEAKERS["female"]["name"]
        james_name = SPEAKERS["male"]["name"]

        y_speakers = height - 70

        draw.ellipse(
            [width // 2 - 200, y_speakers - 18, width // 2 - 164, y_speakers + 18],
            fill=SARAH_COLOR,
        )
        draw.text(
            (width // 2 - 148, y_speakers),
            sarah_name,
            fill=SARAH_COLOR,
            font=font_speaker,
            anchor="lm",
        )

        draw.ellipse(
            [width // 2 + 60, y_speakers - 18, width // 2 + 96, y_speakers + 18],
            fill=JAMES_COLOR,
        )
        draw.text(
            (width // 2 + 112, y_speakers),
            james_name,
            fill=JAMES_COLOR,
            font=font_speaker,
            anchor="lm",
        )

        # Accent line
        line_y = height // 2 + 80
        draw.line(
            [(width // 2 - 120, line_y), (width // 2 + 120, line_y)],
            fill=SARAH_COLOR,
            width=4,
        )

        output_path = Path(output_path)
        image.save(str(output_path), "PNG", quality=95)

        logger.info(
            "Thumbnail created | path=%s | size=%d bytes",
            output_path, output_path.stat().st_size,
        )
        return output_path

    # ──────────────────────────────────────
    # Short Layout (1080x1920)
    # ──────────────────────────────────────

    def _draw_short_layout(self, draw, width, height, topic_title):
        draw.line([(60, 100), (width - 60, 100)], fill=ACCENT_LINE, width=2)

        font_channel = self._load_font(32, bold=True)
        draw.text(
            (width // 2, 145),
            CHANNEL_NAME.upper(),
            fill=SARAH_COLOR,
            font=font_channel,
            anchor="mt",
        )

        font_label = self._load_font(22, bold=False)
        draw.text(
            (width // 2, 190),
            "LEARN  •  PRACTICE  •  SPEAK",
            fill=DIM_GRAY,
            font=font_label,
            anchor="mt",
        )

        draw.line([(60, 240), (width - 60, 240)], fill=ACCENT_LINE, width=2)

        font_title = self._load_font(62, bold=True)
        wrapped = self._wrap_text(topic_title, font_title, width - 140)
        title_block = "\n".join(wrapped)

        draw.multiline_text(
            (width // 2, 500),
            title_block,
            fill=WHITE,
            font=font_title,
            anchor="mm",
            align="center",
            spacing=18,
        )

        draw.line(
            [(width // 2 - 100, 700), (width // 2 + 100, 700)],
            fill=SARAH_COLOR,
            width=4,
        )

        self._draw_speakers(draw, width, 780)

        draw.line([(60, 1060), (width - 60, 1060)], fill=ACCENT_LINE, width=2)

        font_hint = self._load_font(26, bold=False)
        draw.text(
            (width // 2, 1110),
            "🎧  Listen and Practice",
            fill=DIM_GRAY,
            font=font_hint,
            anchor="mt",
        )

    # ──────────────────────────────────────
    # Wide Layout (1920x1080) — regular & long
    # ──────────────────────────────────────

    def _draw_wide_layout(self, draw, width, height, topic_title, video_type):
        draw.line([(100, 70), (width - 100, 70)], fill=ACCENT_LINE, width=2)

        font_channel = self._load_font(28, bold=True)
        draw.text(
            (100, 38),
            CHANNEL_NAME.upper(),
            fill=SARAH_COLOR,
            font=font_channel,
            anchor="lm",
        )

        # Video type badge — top right
        if video_type == "long":
            badge = "COMPREHENSIVE LESSON"
        else:
            badge = "ENGLISH LESSON"

        font_badge = self._load_font(22, bold=True)
        draw.text(
            (width - 100, 38),
            badge,
            fill=JAMES_COLOR,
            font=font_badge,
            anchor="rm",
        )

        font_title = self._load_font(68, bold=True)
        wrapped = self._wrap_text(topic_title, font_title, width - 300)
        title_block = "\n".join(wrapped)

        draw.multiline_text(
            (width // 2, height // 2 - 100),
            title_block,
            fill=WHITE,
            font=font_title,
            anchor="mm",
            align="center",
            spacing=16,
        )

        draw.line(
            [(width // 2 - 120, height // 2 + 10), (width // 2 + 120, height // 2 + 10)],
            fill=SARAH_COLOR,
            width=4,
        )

        self._draw_speakers(draw, width, height // 2 + 60)

        # Bottom tagline
        font_bottom = self._load_font(20, bold=False)
        draw.text(
            (width // 2, height - 50),
            "🎧  LEARN  •  PRACTICE  •  SPEAK  •  SUBSCRIBE",
            fill=DIM_GRAY,
            font=font_bottom,
            anchor="mm",
        )

    # ──────────────────────────────────────
    # Shared
    # ──────────────────────────────────────

    def _draw_speakers(self, draw, canvas_width, y_start):
        font_name = self._load_font(32, bold=True)
        font_role = self._load_font(22, bold=False)

        sarah = SPEAKERS["female"]
        james = SPEAKERS["male"]

        left_x = canvas_width // 2 - 160
        right_x = canvas_width // 2 + 160

        draw.ellipse(
            [left_x - 24, y_start, left_x + 24, y_start + 48],
            fill=SARAH_COLOR,
        )
        draw.text(
            (left_x, y_start + 70),
            sarah["name"],
            fill=SARAH_COLOR,
            font=font_name,
            anchor="mt",
        )
        draw.text(
            (left_x, y_start + 108),
            sarah["role"],
            fill=DIM_GRAY,
            font=font_role,
            anchor="mt",
        )

        draw.ellipse(
            [right_x - 24, y_start, right_x + 24, y_start + 48],
            fill=JAMES_COLOR,
        )
        draw.text(
            (right_x, y_start + 70),
            james["name"],
            fill=JAMES_COLOR,
            font=font_name,
            anchor="mt",
        )
        draw.text(
            (right_x, y_start + 108),
            james["role"],
            fill=DIM_GRAY,
            font=font_role,
            anchor="mt",
        )

    def _draw_gradient(self, width, height, color_top, color_bottom):
        image = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(image)

        for y in range(height):
            ratio = y / height
            r = int(color_top[0] * (1 - ratio) + color_bottom[0] * ratio)
            g = int(color_top[1] * (1 - ratio) + color_bottom[1] * ratio)
            b = int(color_top[2] * (1 - ratio) + color_bottom[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        return image

    def _load_font(self, size, bold=False):
        font_path = self.font_bold if bold else self.font_regular
        if not font_path:
            font_path = self.font_bold or self.font_regular

        try:
            if font_path:
                return ImageFont.truetype(font_path, size)
        except Exception as exc:
            logger.warning("Cannot load font %s: %s", font_path, exc)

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
                text_width = bbox[2] - bbox[0]
            except Exception:
                text_width = len(test) * 20

            if text_width <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word

        if current:
            lines.append(current)

        return lines if lines else [text]