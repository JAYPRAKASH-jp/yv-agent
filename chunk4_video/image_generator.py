import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.settings import (
    CHANNEL_NAME,
    SPEAKERS,
    VIDEO_TYPE_PROFILES,
    THUMBNAIL_DIMENSIONS,
    TEMPLATE_FILES,
    CHARACTER_PROFILES,
)
from chunk4_video.font_manager import find_font

logger = logging.getLogger(__name__)

WHITE = (255, 255, 255)
DIM_GRAY = (100, 100, 130)
TITLE_BG = (10, 8, 28, 200)


class ImageGenerator:

    def __init__(self):
        self.font_regular = find_font(bold=False)
        self.font_bold = find_font(bold=True)
        self.speakers = list(CHARACTER_PROFILES.keys())

    def create_thumbnail(self, topic_title, video_type, output_path):
        width = THUMBNAIL_DIMENSIONS["width"]
        height = THUMBNAIL_DIMENSIONS["height"]

        logger.info(
            "Creating thumbnail | size=%dx%d | type=%s",
            width, height, video_type,
        )

        # Step 1: Load template image FIRST
        base_img = self._load_thumbnail_template(video_type, width, height)

        # Step 2: Create RGBA overlay for text
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Light darken for text readability
        draw.rectangle(
            [0, 0, width, height],
            fill=(0, 0, 0, 90),
        )

        sarah_color = CHARACTER_PROFILES[self.speakers[0]]["highlight"]
        james_color = CHARACTER_PROFILES[self.speakers[1]]["highlight"]

        # Channel name — top
        font_channel = self._load_font(32, bold=True)
        draw.text(
            (width // 2, 50),
            CHANNEL_NAME.upper(),
            fill=sarah_color,
            font=font_channel,
            anchor="mt",
        )

        # Topic title — center with dark panel behind
        font_title = self._load_font(72, bold=True)
        wrapped = self._wrap_text(topic_title, font_title, width - 160)

        title_h = len(wrapped) * 80 + 40
        title_top = height // 2 - title_h // 2

        draw.rounded_rectangle(
            [60, title_top, width - 60, title_top + title_h],
            radius=20,
            fill=TITLE_BG,
        )

        draw.multiline_text(
            (width // 2, height // 2),
            "\n".join(wrapped),
            fill=WHITE,
            font=font_title,
            anchor="mm",
            align="center",
            spacing=14,
        )

        # Duration badge
        if video_type == "regular":
            dur_text = "Upgrade Your English Today"
        elif video_type == "long":
            dur_text = "Upgrade Your English Today"
        else:
            dur_text = "Speak This Instantly"

        font_dur = self._load_font(26, bold=True)
        dur_y = height - 120

        bbox = font_dur.getbbox(dur_text)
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
            dur_text,
            fill=WHITE,
            font=font_dur,
            anchor="mm",
        )

        # Speaker names at bottom
        font_speaker = self._load_font(30, bold=True)
        y_names = height - 60

        draw.text(
            (width // 2 - 120, y_names),
            SPEAKERS["female"]["name"],
            fill=sarah_color,
            font=font_speaker,
            anchor="mm",
        )
        draw.text(
            (width // 2, y_names),
            "&",
            fill=DIM_GRAY,
            font=font_speaker,
            anchor="mm",
        )
        draw.text(
            (width // 2 + 120, y_names),
            SPEAKERS["male"]["name"],
            fill=james_color,
            font=font_speaker,
            anchor="mm",
        )

        # Step 3: Composite — base image FIRST, then text overlay on top
        result = Image.alpha_composite(base_img, overlay)

        output_path = Path(output_path)
        final = result.convert("RGB")
        final.save(str(output_path), "PNG", quality=95)

        logger.info(
            "Thumbnail created | path=%s | size=%d bytes",
            output_path, output_path.stat().st_size,
        )
        return output_path

    def _load_thumbnail_template(self, video_type, width, height):
        layout_key = "short" if video_type == "short" else "wide"
        templates = TEMPLATE_FILES.get(layout_key, {})

        # Priority: thumbnail.png → sarah_speaking → both_listening → fallback
        priority = ["thumbnail", "sarah_speaking", "both_listening", "james_speaking"]

        for key in priority:
            path = templates.get(key)
            if path and path.exists():
                try:
                    img = Image.open(str(path)).convert("RGBA")
                    img = img.resize((width, height), Image.LANCZOS)
                    logger.info(
                        "Thumbnail template loaded | key=%s | file=%s | "
                        "resized=%dx%d",
                        key, path.name, width, height,
                    )
                    return img
                except Exception as exc:
                    logger.warning(
                        "Failed to load template '%s': %s", key, exc,
                    )

        logger.warning("No template found, using fallback gradient")
        return self._create_fallback_bg(width, height)

    def _create_fallback_bg(self, width, height):
        img = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(img)
        top = (20, 20, 70)
        bottom = (70, 20, 90)
        for y in range(height):
            ratio = y / height
            r = int(top[0] * (1 - ratio) + bottom[0] * ratio)
            g = int(top[1] * (1 - ratio) + bottom[1] * ratio)
            b = int(top[2] * (1 - ratio) + bottom[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
        return img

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