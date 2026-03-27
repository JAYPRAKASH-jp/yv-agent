import platform
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

FONT_SEARCH_PATHS = {
    "Windows": [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf"),
    ],
    "Darwin": [
        Path("/Library/Fonts/Arial.ttf"),
        Path("/Library/Fonts/Arial Bold.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
        Path("/System/Library/Fonts/SFNSDisplay.ttf"),
    ],
    "Linux": [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ],
}

BOLD_KEYWORDS = ["bold", "Bold", "bd", "Bd"]


def find_font(bold=False):
    system = platform.system()
    candidates = FONT_SEARCH_PATHS.get(system, [])

    for font_path in candidates:
        if not font_path.exists():
            continue

        is_bold = any(kw in font_path.name for kw in BOLD_KEYWORDS)

        if bold and is_bold:
            logger.info("Bold font found | path=%s", font_path)
            return str(font_path)

        if not bold and not is_bold:
            logger.info("Regular font found | path=%s", font_path)
            return str(font_path)

    # Fallback: return any font that exists
    for font_path in candidates:
        if font_path.exists():
            logger.warning(
                "Exact font match not found, using fallback | path=%s",
                font_path,
            )
            return str(font_path)

    logger.warning("No system font found, Pillow will use default")
    return None


def get_ass_font_name():
    system = platform.system()
    if system == "Windows":
        return "Arial"
    elif system == "Darwin":
        return "Helvetica"
    else:
        return "DejaVu Sans"