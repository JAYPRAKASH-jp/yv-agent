import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.settings import (
    CHANNEL_NAME,
    SPEAKERS,
    VIDEO_TYPE_PROFILES,
    CHARACTER_PROFILES,
)
from chunk4_video.font_manager import find_font
from chunk4_video.character_generator import CharacterGenerator, PORTRAIT_SIZE

logger = logging.getLogger(__name__)

# Colors
BG_TOP = (12, 12, 35)
BG_BOTTOM = (30, 15, 55)
WHITE = (255, 255, 255)
DIM_GRAY = (100, 100, 130)
DARK_PANEL = (20, 18, 40, 200)
SUBTITLE_BG = (15, 12, 30, 220)
SPEAKING_LABEL_COLOR = (50, 200, 80)
LISTENING_LABEL_COLOR = (120, 120, 140)


class FrameGenerator:

    def __init__(self):
        self.font_regular = find_font(bold=False)
        self.font_bold = find_font(bold=True)
        self.char_gen = CharacterGenerator()
        self.bg_cache = {}

    def generate_all_frames(self, segments, topic_title, video_type,
                            output_dir):
        output_dir = Path(output_dir)
        frames_dir = output_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])
        dims = profile["resolution"]
        width = dims["width"]
        height = dims["height"]

        logger.info(
            "Generating frames | segments=%d | type=%s | size=%dx%d",
            len(segments), video_type, width, height,
        )

        # Generate character portraits
        char_dir = output_dir / "characters"
        self.char_gen.generate_all(char_dir)

        # Generate background base
        bg_base = self._create_background(width, height, topic_title, video_type)

        frame_paths = []

        for i, seg in enumerate(segments):
            # Speaking frame
            frame = self._create_frame(
                bg_base.copy(), seg, width, height, video_type,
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
                "Frame %d generated | speaker=%s | duration=%.1fs",
                i + 1, seg.speaker,
                (seg.end_ms - seg.start_ms) / 1000,
            )

            # Transition frame (pause between segments)
            if i < len(segments) - 1:
                next_seg = segments[i + 1]
                gap_ms = next_seg.start_ms - seg.end_ms

                if gap_ms > 50:
                    trans_frame = self._create_transition_frame(
                        bg_base.copy(), width, height, video_type,
                    )
                    trans_path = frames_dir / f"frame_{i + 1:04d}_pause.png"
                    trans_frame.save(str(trans_path), "PNG")
                    frame_paths.append({
                        "path": str(trans_path),
                        "duration_ms": gap_ms,
                        "type": "pause",
                        "speaker": "none",
                    })

        logger.info(
            "All frames generated | total=%d | dir=%s",
            len(frame_paths), frames_dir,
        )
        return frame_paths

    def _create_background(self, width, height, topic_title, video_type):
        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)

        for y in range(height):
            ratio = y / height
            r = int(BG_TOP[0] * (1 - ratio) + BG_BOTTOM[0] * ratio)
            g = int(BG_TOP[1] * (1 - ratio) + BG_BOTTOM[1] * ratio)
            b = int(BG_TOP[2] * (1 - ratio) + BG_BOTTOM[2] * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        if video_type == "short":
            self._draw_bg_header_short(draw, width, topic_title)
        else:
            self._draw_bg_header_wide(draw, width, topic_title)

        return img

    # ──────────────────────────────────────
    # UPDATED: Shifted Down Header
    # ──────────────────────────────────────
    def _draw_bg_header_short(self, draw, width, topic_title):
        font_channel = self._load_font(28, bold=True)
        font_topic = self._load_font(36, bold=True)

        # Shifted Y from 60 to 140
        draw.text(
            (width // 2, 140),
            CHANNEL_NAME.upper(),
            fill=CHARACTER_PROFILES["Sarah"]["highlight"],
            font=font_channel,
            anchor="mt",
        )

        wrapped = self._wrap_text(topic_title, font_topic, width - 100)
        # Shifted Y from 120 to 200
        draw.multiline_text(
            (width // 2, 200),
            "\n".join(wrapped),
            fill=WHITE,
            font=font_topic,
            anchor="mt",
            align="center",
            spacing=8,
        )

    # ──────────────────────────────────────
    # UPDATED: Shifted Down Header (Regular/Long)
    # ──────────────────────────────────────
    def _draw_bg_header_wide(self, draw, width, topic_title):
        font_channel = self._load_font(24, bold=True)
        font_topic = self._load_font(38, bold=True)

        # Shifted Y from 35 to 80
        draw.text(
            (60, 80),
            CHANNEL_NAME.upper(),
            fill=CHARACTER_PROFILES["Sarah"]["highlight"],
            font=font_channel,
            anchor="lm",
        )

        wrapped = self._wrap_text(topic_title, font_topic, width - 200)
        draw.text(
            (width // 2, 80),
            " — ".join(wrapped[:1]),
            fill=WHITE,
            font=font_topic,
            anchor="mm",
        )

        # Shifted line Y from 65 to 130
        draw.line([(40, 130), (width - 40, 130)], fill=(60, 60, 90), width=2)

    def _create_frame(self, bg, segment, width, height, video_type):
        img = bg.convert("RGBA")
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        speaker = segment.speaker
        text = segment.text

        speakers_list = list(CHARACTER_PROFILES.keys())
        active_name = speaker
        inactive_name = [s for s in speakers_list if s != speaker][0]

        if video_type == "short":
            self._place_characters_vertical(
                overlay, draw, active_name, inactive_name,
                width, height,
            )
            self._draw_subtitle_short(draw, width, height, speaker, text)
        else:
            self._place_characters_horizontal(
                overlay, draw, active_name, inactive_name,
                width, height,
            )
            self._draw_subtitle_wide(draw, width, height, speaker, text)

        img = Image.alpha_composite(img, overlay)
        return img.convert("RGB")

    def _create_transition_frame(self, bg, width, height, video_type):
        img = bg.convert("RGBA")
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        speakers_list = list(CHARACTER_PROFILES.keys())

        if video_type == "short":
            self._place_characters_vertical(
                overlay, draw, None, None,
                width, height, both_listening=True,
            )
        else:
            self._place_characters_horizontal(
                overlay, draw, None, None,
                width, height, both_listening=True,
            )

        img = Image.alpha_composite(img, overlay)
        return img.convert("RGB")

    def _place_characters_horizontal(self, overlay, draw,
                                     active_name, inactive_name,
                                     width, height,
                                     both_listening=False):
        speakers = list(CHARACTER_PROFILES.keys())
        portrait_size = min(PORTRAIT_SIZE, height // 2 - 40)
        center_y = height // 2 - 20

        positions = [
            (width // 4, center_y),
            (3 * width // 4, center_y),
        ]

        for idx, name in enumerate(speakers):
            px, py = positions[idx]
            profile = CHARACTER_PROFILES[name]

            if both_listening:
                is_active = False
                state = "listening"
            else:
                is_active = (name == active_name)
                state = "speaking" if is_active else "listening"

            ring_color = profile["highlight"]
            if is_active:
                glow_r = portrait_size // 2 + 25
                draw.ellipse(
                    [px - glow_r, py - glow_r, px + glow_r, py + glow_r],
                    fill=(*ring_color, 40),
                    outline=(*ring_color, 180),
                    width=4,
                )

            circle_r = portrait_size // 2 + 8
            if is_active:
                circle_fill = (*ring_color, 60)
            else:
                circle_fill = (40, 40, 60, 150)

            draw.ellipse(
                [px - circle_r, py - circle_r, px + circle_r, py + circle_r],
                fill=circle_fill,
            )

            portrait = self.char_gen.get_portrait(name, state)
            portrait = portrait.resize(
                (portrait_size, portrait_size), Image.LANCZOS,
            )

            if not is_active and not both_listening:
                portrait = self._dim_image(portrait, 0.6)

            paste_x = px - portrait_size // 2
            paste_y = py - portrait_size // 2
            overlay.paste(portrait, (paste_x, paste_y), portrait)

            font_name = self._load_font(28, bold=True)
            name_y = py + portrait_size // 2 + 20
            draw.text(
                (px, name_y),
                name,
                fill=ring_color if is_active else DIM_GRAY,
                font=font_name,
                anchor="mt",
            )

            font_status = self._load_font(18, bold=False)
            status_y = name_y + 32
            if is_active:
                draw.text(
                    (px, status_y),
                    "🎤 SPEAKING",
                    fill=SPEAKING_LABEL_COLOR,
                    font=font_status,
                    anchor="mt",
                )
            else:
                draw.text(
                    (px, status_y),
                    "listening...",
                    fill=LISTENING_LABEL_COLOR,
                    font=font_status,
                    anchor="mt",
                )

    # ──────────────────────────────────────
    # UPDATED: Shifted Down Characters in Shorts
    # ──────────────────────────────────────
    def _place_characters_vertical(self, overlay, draw,
                                   active_name, inactive_name,
                                   width, height,
                                   both_listening=False):
        speakers = list(CHARACTER_PROFILES.keys())
        portrait_size = min(PORTRAIT_SIZE - 60, width // 3)
        cx = width // 2

        # Shifted Y down by about 80px to accommodate shifted header
        positions = [
            (cx, 500), # Old was 420
            (cx, 900), # Old was 820
        ]

        for idx, name in enumerate(speakers):
            px, py = positions[idx]
            profile = CHARACTER_PROFILES[name]

            if both_listening:
                is_active = False
                state = "listening"
            else:
                is_active = (name == active_name)
                state = "speaking" if is_active else "listening"

            ring_color = profile["highlight"]
            if is_active:
                glow_r = portrait_size // 2 + 20
                draw.ellipse(
                    [px - glow_r, py - glow_r, px + glow_r, py + glow_r],
                    fill=(*ring_color, 40),
                    outline=(*ring_color, 180),
                    width=4,
                )

            circle_r = portrait_size // 2 + 6
            if is_active:
                circle_fill = (*ring_color, 60)
            else:
                circle_fill = (40, 40, 60, 150)

            draw.ellipse(
                [px - circle_r, py - circle_r, px + circle_r, py + circle_r],
                fill=circle_fill,
            )

            portrait = self.char_gen.get_portrait(name, state)
            portrait = portrait.resize(
                (portrait_size, portrait_size), Image.LANCZOS,
            )

            if not is_active and not both_listening:
                portrait = self._dim_image(portrait, 0.6)

            paste_x = px - portrait_size // 2
            paste_y = py - portrait_size // 2
            overlay.paste(portrait, (paste_x, paste_y), portrait)

            font_name = self._load_font(26, bold=True)
            name_y = py + portrait_size // 2 + 16
            draw.text(
                (px, name_y),
                name,
                fill=ring_color if is_active else DIM_GRAY,
                font=font_name,
                anchor="mt",
            )

            font_status = self._load_font(16, bold=False)
            status_y = name_y + 28
            if is_active:
                draw.text(
                    (px, status_y),
                    "🎤 SPEAKING",
                    fill=SPEAKING_LABEL_COLOR,
                    font=font_status,
                    anchor="mt",
                )
            else:
                draw.text(
                    (px, status_y),
                    "listening...",
                    fill=LISTENING_LABEL_COLOR,
                    font=font_status,
                    anchor="mt",
                )

    # ──────────────────────────────────────
    # UPDATED: Shifted Up Subtitles (Wide)
    # ──────────────────────────────────────
    def _draw_subtitle_wide(self, draw, width, height, speaker, text):
        font_sub = self._load_font(36, bold=False)
        font_name = self._load_font(36, bold=True)

        display = f"{speaker}: {text}"
        wrapped = self._wrap_text(display, font_sub, width - 160)
        block = "\n".join(wrapped)

        line_count = len(wrapped)
        line_height = 44
        total_text_h = line_count * line_height + 40

        # Subtitle panel was shifted up from bottom (from -30 to -120)
        panel_y = height - total_text_h - 120 
        draw.rounded_rectangle(
            [60, panel_y, width - 60, panel_y + total_text_h],
            radius=16,
            fill=SUBTITLE_BG,
        )

        speaker_color = CHARACTER_PROFILES.get(speaker, {}).get(
            "highlight", WHITE,
        )

        text_y = panel_y + 20
        for line in wrapped:
            if line.startswith(f"{speaker}:"):
                name_part = f"{speaker}:"
                rest_part = line[len(name_part):]

                name_w = font_name.getbbox(name_part)[2]

                draw.text(
                    (90, text_y),
                    name_part,
                    fill=speaker_color,
                    font=font_name,
                )
                draw.text(
                    (90 + name_w + 4, text_y),
                    rest_part,
                    fill=WHITE,
                    font=font_sub,
                )
            else:
                draw.text(
                    (90, text_y),
                    line,
                    fill=WHITE,
                    font=font_sub,
                )
            text_y += line_height

    # ──────────────────────────────────────
    # UPDATED: Shifted Up Subtitles (Shorts)
    # ──────────────────────────────────────
    def _draw_subtitle_short(self, draw, width, height, speaker, text):
        font_sub = self._load_font(32, bold=False)
        font_name = self._load_font(32, bold=True)

        display = f"{speaker}: {text}"
        wrapped = self._wrap_text(display, font_sub, width - 100)
        block = "\n".join(wrapped)

        line_count = len(wrapped)
        line_height = 40
        total_text_h = line_count * line_height + 40

        # Subtitle panel shifted up significantly for Shorts (from -50 to -240) 
        panel_y = height - total_text_h - 240
        draw.rounded_rectangle(
            [40, panel_y, width - 40, panel_y + total_text_h],
            radius=14,
            fill=SUBTITLE_BG,
        )

        speaker_color = CHARACTER_PROFILES.get(speaker, {}).get(
            "highlight", WHITE,
        )

        text_y = panel_y + 20
        for line in wrapped:
            if line.startswith(f"{speaker}:"):
                name_part = f"{speaker}:"
                rest_part = line[len(name_part):]
                name_w = font_name.getbbox(name_part)[2]

                draw.text(
                    (60, text_y),
                    name_part,
                    fill=speaker_color,
                    font=font_name,
                )
                draw.text(
                    (60 + name_w + 4, text_y),
                    rest_part,
                    fill=WHITE,
                    font=font_sub,
                )
            else:
                draw.text(
                    (60, text_y),
                    line,
                    fill=WHITE,
                    font=font_sub,
                )
            text_y += line_height


    def _dim_image(self, img, factor):
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Brightness(img)
        return enhancer.enhance(factor)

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