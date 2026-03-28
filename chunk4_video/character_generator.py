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
                custom_path = CUSTOM_CHARACTER_DIR / f"{name.lower()}_{state}.png"
                if custom_path.exists():
                    logger.info(
                        "Using custom character | name=%s | state=%s",
                        name, state,
                    )
                    img = Image.open(str(custom_path)).convert("RGBA")
                    img = img.resize((PORTRAIT_SIZE, PORTRAIT_SIZE), Image.LANCZOS)
                    self.portraits[name][state] = img
                    continue

                img = self._draw_character(name, profile, state)
                save_path = output_dir / f"{name.lower()}_{state}.png"
                img.save(str(save_path), "PNG")
                self.portraits[name][state] = img

                logger.info(
                    "Character generated | name=%s | state=%s", name, state,
                )

        return self.portraits

    def get_portrait(self, name, state):
        if name not in self.portraits:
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

        # ── Chair ──
        chair_color = (55, 50, 70)
        chair_back = (45, 40, 60)

        # Chair back
        draw.rounded_rectangle(
            [cx - 130, 160, cx + 130, size],
            radius=25,
            fill=chair_back,
        )

        # Chair arms
        draw.rounded_rectangle(
            [cx - 140, 260, cx - 110, 340],
            radius=8,
            fill=chair_color,
        )
        draw.rounded_rectangle(
            [cx + 110, 260, cx + 140, 340],
            radius=8,
            fill=chair_color,
        )

        # ── Body / Shoulders ──
        body_top = 220
        draw.ellipse(
            [cx - 105, body_top, cx + 105, body_top + 180],
            fill=outfit,
        )

        # Collar
        draw.polygon(
            [(cx - 30, body_top + 5), (cx, body_top + 35), (cx + 30, body_top + 5)],
            fill=self._lighten(outfit, 1.2),
        )

        # Neck
        draw.rectangle(
            [cx - 22, 190, cx + 22, body_top + 15],
            fill=skin,
        )

        # ── Head ──
        head_cy = 130
        head_r = 80
        draw.ellipse(
            [cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
            fill=skin,
        )

        # Ears
        for ear_x in [cx - head_r + 5, cx + head_r - 5]:
            draw.ellipse(
                [ear_x - 8, head_cy - 10, ear_x + 8, head_cy + 10],
                fill=skin,
            )

        # Hair
        self._draw_hair(draw, cx, head_cy, head_r, hair_color, hair_style)

        # ── Eyes ──
        eye_y = head_cy - 5
        spacing = 28

        for ex in [cx - spacing, cx + spacing]:
            # Eye white
            draw.ellipse(
                [ex - 13, eye_y - 9, ex + 13, eye_y + 9],
                fill=(255, 255, 255),
            )
            # Iris
            draw.ellipse(
                [ex - 7, eye_y - 7, ex + 7, eye_y + 7],
                fill=eye_color,
            )
            # Pupil
            draw.ellipse(
                [ex - 3, eye_y - 3, ex + 3, eye_y + 3],
                fill=(10, 10, 10),
            )
            # Shine
            draw.ellipse(
                [ex + 1, eye_y - 6, ex + 5, eye_y - 2],
                fill=(255, 255, 255, 220),
            )

        # Eyebrows
        brow_y = eye_y - 16
        for bx in [cx - spacing, cx + spacing]:
            if state == "speaking":
                # Slightly raised eyebrows when speaking
                draw.arc(
                    [bx - 14, brow_y - 8, bx + 14, brow_y + 8],
                    start=200, end=340,
                    fill=hair_color, width=3,
                )
            else:
                draw.arc(
                    [bx - 14, brow_y - 4, bx + 14, brow_y + 8],
                    start=200, end=340,
                    fill=hair_color, width=3,
                )

        # Nose
        nose_y = head_cy + 10
        draw.ellipse(
            [cx - 4, nose_y - 2, cx + 4, nose_y + 4],
            fill=self._darken(skin, 0.85),
        )

        # Cheek blush (subtle)
        for cheek_x in [cx - 30, cx + 25]:
            draw.ellipse(
                [cheek_x - 8, head_cy + 8, cheek_x + 8, head_cy + 18],
                fill=(*self._darken(skin, 0.9), 60),
            )

        # Mouth
        mouth_y = head_cy + 28
        self._draw_mouth(draw, cx, mouth_y, lip_color, state)

        return img

    def _draw_hair(self, draw, cx, head_cy, head_r, color, style):
        if style == "long":
            draw.ellipse(
                [cx - head_r - 8, head_cy - head_r - 15,
                 cx + head_r + 8, head_cy - 10],
                fill=color,
            )
            draw.ellipse(
                [cx - head_r - 15, head_cy - 30,
                 cx - head_r + 35, head_cy + head_r + 50],
                fill=color,
            )
            draw.ellipse(
                [cx + head_r - 35, head_cy - 30,
                 cx + head_r + 15, head_cy + head_r + 50],
                fill=color,
            )
        elif style == "short":
            draw.ellipse(
                [cx - head_r - 5, head_cy - head_r - 12,
                 cx + head_r + 5, head_cy - 20],
                fill=color,
            )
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
            draw.ellipse(
                [cx - 16, mouth_y - 8, cx + 16, mouth_y + 12],
                fill=lip_color,
            )
            draw.ellipse(
                [cx - 10, mouth_y - 2, cx + 10, mouth_y + 8],
                fill=(80, 30, 30),
            )
            draw.rectangle(
                [cx - 8, mouth_y - 2, cx + 8, mouth_y + 3],
                fill=(248, 248, 248),
            )
        else:
            draw.arc(
                [cx - 18, mouth_y - 10, cx + 18, mouth_y + 10],
                start=10, end=170,
                fill=lip_color, width=3,
            )

    def _darken(self, color, factor):
        return tuple(int(c * factor) for c in color[:3])

    def _lighten(self, color, factor):
        return tuple(min(255, int(c * factor)) for c in color[:3])