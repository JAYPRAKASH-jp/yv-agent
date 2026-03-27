VOICE_MAP = {
    "female": {
        "primary": "en-US-JennyNeural",
        "fallback": "en-US-AriaNeural",
    },
    "male": {
        "primary": "en-US-GuyNeural",
        "fallback": "en-US-ChristopherNeural",
    },
}

EMOTION_PROSODY = {
    "cheerful": {"rate": "+5%", "pitch": "+5Hz"},
    "curious": {"rate": "+3%", "pitch": "+10Hz"},
    "friendly": {"rate": "+0%", "pitch": "+2Hz"},
    "encouraging": {"rate": "-3%", "pitch": "+5Hz"},
    "thoughtful": {"rate": "-8%", "pitch": "-3Hz"},
    "excited": {"rate": "+8%", "pitch": "+8Hz"},
    "instructive": {"rate": "-5%", "pitch": "+0Hz"},
    "surprised": {"rate": "+5%", "pitch": "+15Hz"},
    "empathetic": {"rate": "-5%", "pitch": "-5Hz"},
    "neutral": {"rate": "+0%", "pitch": "+0Hz"},
    "warm": {"rate": "-2%", "pitch": "+3Hz"},
    "confident": {"rate": "+2%", "pitch": "-2Hz"},
}

# Pause durations in milliseconds
PAUSE_BETWEEN_SPEAKERS_MS = 650
PAUSE_SAME_SPEAKER_MS = 300

# Audio export settings
AUDIO_BITRATE = "192k"
AUDIO_FORMAT = "mp3"