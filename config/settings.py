import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────
# Project Paths
# ──────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"
SCRIPTS_DIR = OUTPUT_DIR / "scripts"
AUDIO_DIR = OUTPUT_DIR / "audio"
SUBTITLES_DIR = OUTPUT_DIR / "subtitles"
VIDEOS_DIR = OUTPUT_DIR / "videos"
THUMBNAILS_DIR = OUTPUT_DIR / "thumbnails"
SESSIONS_DIR = OUTPUT_DIR / "sessions"
LOGS_DIR = PROJECT_ROOT / "logs"

ALL_DIRS = [
    SCRIPTS_DIR,
    AUDIO_DIR,
    SUBTITLES_DIR,
    VIDEOS_DIR,
    THUMBNAILS_DIR,
    SESSIONS_DIR,
    LOGS_DIR,
]

for directory in ALL_DIRS:
    directory.mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────
# LLM Configuration
# ──────────────────────────────────────────
LLM_BACKEND = os.getenv("LLM_BACKEND", "openrouter")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

# ──────────────────────────────────────────
# Channel Configuration
# ──────────────────────────────────────────
CHANNEL_NAME = "TalkNerd"
DEFAULT_LANGUAGE = "English"
TARGET_AUDIENCE = "beginner to intermediate English learners"

# ──────────────────────────────────────────
# Speaker Profiles
# ──────────────────────────────────────────
SPEAKERS = {
    "female": {
        "name": "Sarah",
        "role": "English teacher",
        "personality": "warm, encouraging, clear",
    },
    "male": {
        "name": "James",
        "role": "Co-host and learner advocate",
        "personality": "curious, friendly, relatable",
    },
}

# ──────────────────────────────────────────
# Video Type Profiles
# ──────────────────────────────────────────
VIDEO_TYPE_PROFILES = {
    "short": {
        "label": "YouTube Short",
        "min_lines": 10,
        "max_lines": 18,
        "target_duration_seconds": 55,
        "max_tokens": 2000,
        "resolution": {"width": 1080, "height": 1920},
        "has_intro": False,
        "has_outro": False,
        "has_practice": False,
        "has_experience_talk": False,
    },
    "regular": {
        "label": "Regular Video (5-7 min)",
        "min_lines": 45,
        "max_lines": 70,
        "target_duration_seconds": 360,
        "max_tokens": 6000,
        "resolution": {"width": 1920, "height": 1080},
        "has_intro": True,
        "has_outro": True,
        "has_practice": True,
        "has_experience_talk": True,
    },
    "long": {
        "label": "Long Video (15-20 min)",
        "min_lines": 120,
        "max_lines": 180,
        "target_duration_seconds": 1080,
        "max_tokens": 12000,
        "resolution": {"width": 1920, "height": 1080},
        "has_intro": True,
        "has_outro": True,
        "has_practice": True,
        "has_experience_talk": True,
    },
}

VALID_VIDEO_TYPES = list(VIDEO_TYPE_PROFILES.keys())

# ──────────────────────────────────────────
# Thumbnail
# ──────────────────────────────────────────
THUMBNAIL_DIMENSIONS = {"width": 1280, "height": 720}

# ──────────────────────────────────────────
# Video Encoding
# ──────────────────────────────────────────
VIDEO_FPS = 24
VIDEO_CRF = 23

# ──────────────────────────────────────────
# YouTube Settings
# ──────────────────────────────────────────
YOUTUBE_CLIENT_SECRET_FILE = Path(
    os.getenv("YOUTUBE_CLIENT_SECRET_FILE", "client_secret.json")
)
YOUTUBE_TOKEN_FILE = PROJECT_ROOT / "youtube_token.json"

YOUTUBE_DEFAULT_PRIVACY = os.getenv("YOUTUBE_DEFAULT_PRIVACY", "private")
YOUTUBE_DEFAULT_CATEGORY = os.getenv("YOUTUBE_DEFAULT_CATEGORY", "27")
YOUTUBE_DEFAULT_LANGUAGE = os.getenv("YOUTUBE_DEFAULT_LANGUAGE", "en")

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

# ──────────────────────────────────────────
# Character / Animation Settings
# ──────────────────────────────────────────
VIDEO_STYLE = os.getenv("VIDEO_STYLE", "animated")  # "static" or "animated"

CHARACTER_PROFILES = {
    "Sarah": {
        "skin": (244, 194, 162),
        "hair": (90, 55, 35),
        "hair_style": "long",
        "eye": (80, 50, 30),
        "lip": (220, 120, 120),
        "outfit": (230, 140, 60),
        "highlight": (255, 215, 0),
    },
    "James": {
        "skin": (220, 180, 150),
        "hair": (50, 35, 25),
        "hair_style": "short",
        "eye": (60, 40, 25),
        "lip": (200, 130, 120),
        "outfit": (60, 140, 180),
        "highlight": (0, 191, 255),
    },
}

CUSTOM_CHARACTER_DIR = PROJECT_ROOT / "assets" / "characters"
CUSTOM_CHARACTER_DIR.mkdir(parents=True, exist_ok=True)
# ──────────────────────────────────────────
# Template Settings
# ──────────────────────────────────────────
TEMPLATES_DIR = PROJECT_ROOT / "assets" / "templates"
TEMPLATES_WIDE_DIR = TEMPLATES_DIR / "wide"
TEMPLATES_SHORT_DIR = TEMPLATES_DIR / "short"

TEMPLATE_FILES = {
    "wide": {
        # "sarah_speaking": TEMPLATES_WIDE_DIR / "sarah_speaking.png",
        # "james_speaking": TEMPLATES_WIDE_DIR / "james_speaking.png",
        # "both_listening": TEMPLATES_WIDE_DIR / "both_listening.png",
        "sarah_speaking": TEMPLATES_WIDE_DIR / "padcast.png",
        "james_speaking": TEMPLATES_WIDE_DIR / "padcast.png",
        "both_listening": TEMPLATES_WIDE_DIR / "padcast.png",
        "thumbnail": TEMPLATES_WIDE_DIR / "thumbnail.png",
    },
    "short": {
        "both_listening": TEMPLATES_SHORT_DIR / "short.png",
    },
}

# Map speaker names to template keys
SPEAKER_TEMPLATE_MAP = {
    "Sarah": "sarah_speaking",
    "James": "james_speaking",
}
# ──────────────────────────────────────────
# Logging
# ──────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "agent.log"