# 🎙️ English Channel Agent

An AI-powered pipeline that automatically generates English learning videos in podcast style and uploads them to YouTube.

Each video features a **male + female dialogue** covering English topics like greetings, grammar, business English, and daily conversations — complete with **natural-sounding voices**, **synced subtitles**, and **auto-generated thumbnails**.

---

## 🎬 What It Produces

- 🗣️ Two-speaker podcast dialogue (Sarah + James)
- 🔊 Natural male & female AI voices (Edge TTS)
- 📝 Synced subtitles burned into video
- 🖼️ Auto-generated background and thumbnail
- 📤 Direct upload to YouTube with metadata, tags, and thumbnail

---

## 📐 Architecture

Topic Queue
↓
[Chunk 1] Script Generation → LLM (Ollama / OpenRouter)
↓
[Chunk 2] Audio Generation → Edge TTS (free, male + female)
↓
[Chunk 3] Subtitle Generation → SRT + JSON from audio timestamps
↓
[Chunk 4] Video Assembly → FFmpeg + Pillow
↓
[Chunk 5] YouTube Upload → YouTube Data API v3


## 📁 Project Structure

english-channel-agent/
├── .env # API keys and config
├── .gitignore
├── README.md
├── requirements.txt
├── main.py # Entry point + pipeline runner
├── session_manager.py # Session-based state management
│
├── config/
│ ├── init.py
│ ├── settings.py # All configuration
│ ├── topics.py # Topic queue
│ └── voices.py # Voice + prosody config
│
├── chunk1_script/
│ ├── init.py
│ ├── llm_client.py # LLM abstraction (Ollama / OpenRouter)
│ ├── prompt_templates.py # Dialogue generation prompts
│ └── script_generator.py # Script generation + validation
│
├── chunk2_audio/
│ ├── init.py
│ ├── models.py # Audio data models
│ ├── audio_utils.py # FFmpeg check, validation
│ ├── tts_engine.py # Edge TTS wrapper
│ └── audio_merger.py # Merge clips with pauses
│
├── chunk3_subtitles/
│ ├── init.py
│ └── subtitle_generator.py # SRT + JSON subtitle generation
│
├── chunk4_video/
│ ├── init.py
│ ├── models.py # Video data models
│ ├── font_manager.py # Cross-platform font detection
│ ├── image_generator.py # Background + thumbnail generation
│ ├── ass_generator.py # ASS subtitle generation
│ └── video_assembler.py # FFmpeg video assembly
│
├── chunk5_upload/
│ ├── init.py
│ ├── models.py # Upload data models
│ ├── auth.py # YouTube OAuth2 authentication
│ ├── metadata_builder.py # Title, description, tags builder
│ └── youtube_uploader.py # YouTube upload + thumbnail
│
├── output/
│ └── sessions/ # All session data stored here
│ └── 001_topic_name_timestamp/
│ ├── session.json # Session state tracker
│ ├── script.json # Generated dialogue
│ ├── upload_result.json
│ ├── audio/
│ │ ├── clips/ # Individual speaker audio files
│ │ ├── merged.mp3 # Full merged audio
│ │ └── timeline.json # Timing data
│ ├── subtitles/
│ │ ├── subtitles.srt
│ │ └── subtitles.json
│ └── video/
│ ├── background.png
│ ├── thumbnail.png
│ ├── subtitles.ass
│ ├── final.mp4 # Final video
│ └── video_result.json
│
└── logs/
└── agent.log # Detailed logs



---

## ⚙️ Prerequisites

### System Dependencies

| Dependency | Install Command |
|---|---|
| **Python 3.10+** | [python.org](https://www.python.org/downloads/) |
| **FFmpeg** | `winget install FFmpeg` (Windows) / `brew install ffmpeg` (Mac) / `sudo apt install ffmpeg` (Linux) |
| **Ollama** (optional) | [ollama.com](https://ollama.com) — only if using local LLM |

### Python Dependencies

```bash
pip install -r requirements.txt


YouTube API Setup (for upload)
Go to Google Cloud Console
Create a new project
Enable YouTube Data API v3
Go to Credentials → Create Credentials → OAuth 2.0 Client ID
Application type: Desktop app
Download the JSON file
Rename to client_secret.json and place in project root


🚀 Quick Start
git clone https://github.com/your-username/english-channel-agent.git
cd english-channel-agent
pip install -r requirements.txt


Configure

Create a .env file:
# LLM: "ollama" (free/local) or "openrouter" (paid/cloud)
LLM_BACKEND=openrouter
OPENROUTER_API_KEY=your-key-here
OPENROUTER_MODEL=openai/gpt-4o-mini

# YouTube
YOUTUBE_CLIENT_SECRET_FILE=client_secret.json
YOUTUBE_DEFAULT_PRIVACY=private
YOUTUBE_DEFAULT_CATEGORY=27

3. Run

# Full pipeline — generate video + upload (private)
python main.py --topic-id 1

# Generate video only (no upload)
python main.py --topic-id 1 --upto 4

# Upload as public
python main.py --topic-id 1 --privacy public

# Custom topic
python main.py --custom "How to order coffee in English"


Fresh Run
# Full pipeline (all 5 chunks)
python main.py --topic-id 1

# Stop at specific chunk
python main.py --topic-id 1 --upto 1    # Script only
python main.py --topic-id 1 --upto 2    # Script + Audio
python main.py --topic-id 1 --upto 3    # Script + Audio + Subtitles
python main.py --topic-id 1 --upto 4    # Everything except upload

# Custom topic
python main.py --custom "When to use Could, Would, Should"

# Set privacy
python main.py --topic-id 1 --privacy public
python main.py --topic-id 1 --privacy unlisted
python main.py --topic-id 1 --privacy private


Resume / Re-run
# Resume from a specific chunk (uses saved session data)
python main.py --session output/sessions/<session-dir> --from-chunk 2
python main.py --session output/sessions/<session-dir> --from-chunk 3
python main.py --session output/sessions/<session-dir> --from-chunk 4
python main.py --session output/sessions/<session-dir> --from-chunk 5

# Re-run only one chunk
python main.py --session output/sessions/<session-dir> --from-chunk 4 --upto 4

# Upload existing video with different privacy
python main.py --session output/sessions/<session-dir> --from-chunk 5 --privacy public


🧱 Pipeline Chunks
Chunk 1 — Script Generation
Uses LLM to generate a natural 2-person dialogue
Outputs structured JSON with speaker, text, emotion
Supports Ollama (free/local) and OpenRouter (paid/cloud)
Validates output with Pydantic models
Auto-retries on invalid JSON (up to 3 attempts)
Chunk 2 — Audio Generation
Converts each dialogue line to speech using Edge TTS
Free, no API key required
Male voice: en-US-GuyNeural
Female voice: en-US-JennyNeural
Adjusts rate and pitch based on emotion
Captures word-level timestamps
Merges clips with natural pauses between speakers
Chunk 3 — Subtitle Generation
Generates .srt and .json subtitle files
Perfectly synced with audio timestamps
Color-coded by speaker (gold for Sarah, blue for James)
Word-wrapped for readability
Chunk 4 — Video Assembly
Creates gradient background with topic title and speaker info
Generates YouTube thumbnail
Converts subtitles to ASS format with styling
Assembles final MP4 using FFmpeg
Supports both Shorts (1080×1920) and Regular (1920×1080)
Chunk 5 — YouTube Upload
OAuth2 authentication (one-time browser login)
Uploads video with title, description, tags
Sets custom thumbnail
Supports private, unlisted, and public uploads
Auto-retries on transient errors
🔄 Session System
Every run creates a session that stores all intermediate outputs. This means:

✅ If chunk 3 fails, you can fix the issue and resume from chunk 3
✅ You can re-generate just the video (chunk 4) without re-running audio
✅ You can upload the same video multiple times with different settings
✅ All session data is saved for debugging and auditing

# Check session status
python main.py --list-sessions

# Output:
#   SESSION ID                                | CHUNKS DONE        | STATUS
#   001_how_to_greet_someone_forma_20250115    | 1, 2, 3, 4, 5     | complete
#   002_understanding_tenses_past_20250116     | 1, 2, 3            | in_progress


🗣️ Available Voices
Speaker	Voice	Style
Sarah (Female)	en-US-JennyNeural	Warm, friendly
James (Male)	en-US-GuyNeural	Clear, professional


Emotion-Based Prosody
Emotion	Rate	Pitch
Cheerful	+5%	+5Hz
Curious	+3%	+10Hz
Excited	+8%	+8Hz
Thoughtful	-8%	-3Hz
Instructive	-5%	+0Hz


🐛 Troubleshooting
Problem	Solution
ModuleNotFoundError: audioop	pip install audioop-lts (Python 3.13 fix)
Cannot connect to Ollama	Run ollama serve in another terminal
FFmpeg not found	Install FFmpeg and restart terminal
client_secret.json not found	Follow YouTube API setup steps above
Thumbnail upload forbidden	Verify your YouTube channel at youtube.com/verify
Upload quota exceeded	Wait 24 hours, YouTube allows 10,000 quota/day