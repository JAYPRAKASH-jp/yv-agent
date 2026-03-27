import logging
from pathlib import Path

from PIL import Image, ImageDraw

from config.settings import CHARACTER_PROFILES, CUSTOM_CHARACTER_DIR

logger = logging.getLogger(__name__)

PORTRAIT_SIZE = 350
STATES = ["speaking", "listening"]


class CharacterGenerator:

    def __init__(self):
        self.portraits = {}

    def generate_all(self, output_dir):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        for name, profile in CHARACTER_PROFILES.items():
            self.portraits[name] = {}

            for state in STATES:
                # Check for custom image first
                custom_path = CUSTOM_CHARACTER_DIR / f"{name.lower()}_{state}.png"
                if custom_path.exists():
                    logger.info(
                        "Using custom character image | name=%s | state=%s | path=%s",
                        name, state, custom_path,
                    )
                    img = Image.open(str(custom_path)).convert("RGBA")
                    img = img.resize((PORTRAIT_SIZE, PORTRAIT_SIZE), Image.LANCZOS)
                    self.portraits[name][state] = img
                    continue

                # Auto-generate
                img = self._draw_character(name, profile, state)
                save_path = output_dir / f"{name.lower()}_{state}.png"
                img.save(str(save_path), "PNG")
                self.portraits[name][state] = img

                logger.info(
                    "Character generated | name=%s | state=%s | size=%d",
                    name, state, PORTRAIT_SIZE,
                )

        logger.info(
            "All characters generated | count=%d | states=%d",
            len(CHARACTER_PROFILES), len(STATES),
        )
        return self.portraits

    def get_portrait(self, name, state):
        if name not in self.portraits:
            logger.warning("Character '%s' not found, using first available", name)
            name = list(self.portraits.keys())[0]
        if state not in self.portraits[name]:
            state = "listening"
        return self.portraits[name][state]

    def _draw_character(self, name, profile, state):
        size = PORTRAIT_SIZE
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        cx = size // 2
        skin = profile["skin"]
        hair_color = profile["hair"]
        eye_color = profile["eye"]
        lip_color = profile["lip"]
        outfit = profile["outfit"]
        hair_style = profile["hair_style"]

        # ── Chair back ──
        chair_color = (55, 50, 70)
        draw.rounded_rectangle(
            [cx - 120, 180, cx + 120, size],
            radius=20,
            fill=chair_color,
        )

        # ── Body / Shoulders ──
        body_top = 230
        draw.ellipse(
            [cx - 110, body_top, cx + 110, body_top + 180],
            fill=outfit,
        )

        # Collar / neckline
        draw.ellipse(
            [cx - 35, body_top - 5, cx + 35, body_top + 40],
            fill=skin,
        )

        # ── Neck ──
        draw.rectangle(
            [cx - 25, 195, cx + 25, body_top + 15],
            fill=skin,
        )

        # ── Head ──
        head_cy = 140
        head_r = 85
        draw.ellipse(
            [cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
            fill=skin,
        )

        # ── Hair ──
        self._draw_hair(draw, cx, head_cy, head_r, hair_color, hair_style)

        # ── Eyes ──
        eye_y = head_cy - 5
        eye_spacing = 30

        for ex in [cx - eye_spacing, cx + eye_spacing]:
            # White
            draw.ellipse(
                [ex - 14, eye_y - 10, ex + 14, eye_y + 10],
                fill=(255, 255, 255),
            )
            # Iris
            draw.ellipse(
                [ex - 8, eye_y - 8, ex + 8, eye_y + 8],
                fill=eye_color,
            )
            # Pupil
            draw.ellipse(
                [ex - 4, eye_y - 4, ex + 4, eye_y + 4],
                fill=(10, 10, 10),
            )
            # Eye shine
            draw.ellipse(
                [ex - 2, eye_y - 6, ex + 2, eye_y - 2],
                fill=(255, 255, 255, 200),
            )

        # ── Eyebrows ──
        brow_y = eye_y - 18
        for bx in [cx - eye_spacing, cx + eye_spacing]:
            draw.arc(
                [bx - 16, brow_y - 6, bx + 16, brow_y + 10],
                start=200, end=340,
                fill=hair_color, width=3,
            )

        # ── Nose ──
        nose_y = head_cy + 12
        draw.ellipse(
            [cx - 5, nose_y - 3, cx + 5, nose_y + 5],
            fill=self._darken(skin, 0.85),
        )

        # ── Mouth (state-dependent) ──
        mouth_y = head_cy + 30
        self._draw_mouth(draw, cx, mouth_y, lip_color, state)

        # ── Ears ──
        ear_y = head_cy
        for ear_x in [cx - head_r + 5, cx + head_r - 5]:
            draw.ellipse(
                [ear_x - 8, ear_y - 12, ear_x + 8, ear_y + 12],
                fill=skin,
            )

        return img

    def _draw_hair(self, draw, cx, head_cy, head_r, color, style):
        if style == "long":
            # Top hair volume
            draw.ellipse(
                [cx - head_r - 8, head_cy - head_r - 15,
                 cx + head_r + 8, head_cy - 10],
                fill=color,
            )
            # Side hair left
            draw.ellipse(
                [cx - head_r - 15, head_cy - 30,
                 cx - head_r + 35, head_cy + head_r + 50],
                fill=color,
            )
            # Side hair right
            draw.ellipse(
                [cx + head_r - 35, head_cy - 30,
                 cx + head_r + 15, head_cy + head_r + 50],
                fill=color,
            )

        elif style == "short":
            # Top hair volume
            draw.ellipse(
                [cx - head_r - 5, head_cy - head_r - 12,
                 cx + head_r + 5, head_cy - 20],
                fill=color,
            )
            # Slight side coverage
            draw.ellipse(
                [cx - head_r - 5, head_cy - head_r - 5,
                 cx - head_r + 40, head_cy + 10],
                fill=color,
            )
            draw.ellipse(
                [cx + head_r - 40, head_cy - head_r - 5,
                 cx + head_r + 5, head_cy + 10],
                fill=color,
            )

    def _draw_mouth(self, draw, cx, mouth_y, lip_color, state):
        if state == "speaking":
            # Open mouth
            draw.ellipse(
                [cx - 18, mouth_y - 10, cx + 18, mouth_y + 14],
                fill=lip_color,
            )
            # Inside mouth (dark)
            draw.ellipse(
                [cx - 12, mouth_y - 4, cx + 12, mouth_y + 10],
                fill=(80, 30, 30),
            )
            # Teeth hint
            draw.rectangle(
                [cx - 10, mouth_y - 4, cx + 10, mouth_y + 2],
                fill=(250, 250, 250),
            )
        else:
            # Closed smile
            draw.arc(
                [cx - 20, mouth_y - 12, cx + 20, mouth_y + 12],
                start=10, end=170,
                fill=lip_color, width=3,
            )

    def _darken(self, color, factor):
        return tuple(int(c * factor) for c in color)