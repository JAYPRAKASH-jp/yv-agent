import json
import re
import logging
from datetime import datetime
from pathlib import Path

from config.settings import SESSIONS_DIR

logger = logging.getLogger(__name__)


class SessionManager:

    def create(self, topic):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        topic_id = topic.get("id", 0)
        slug = re.sub(r"[^a-z0-9]+", "_", topic["topic"].lower())[:30]
        session_name = f"{topic_id:03d}_{slug}_{timestamp}"

        session_dir = SESSIONS_DIR / session_name
        session_dir.mkdir(parents=True, exist_ok=True)

        session_data = {
            "session_id": session_name,
            "created_at": datetime.now().isoformat(),
            "topic": topic,
            "status": "in_progress",
            "chunks": {
                "chunk1": {"status": "pending"},
                "chunk2": {"status": "pending"},
                "chunk3": {"status": "pending"},
                "chunk4": {"status": "pending"},
                "chunk5": {"status": "pending"},
            },
        }

        self._save_session_data(session_dir, session_data)

        logger.info(
            "Session created | id=%s | dir=%s", session_name, session_dir,
        )
        return session_dir

    def load(self, session_path):
        session_dir = Path(session_path)

        if not session_dir.exists():
            raise FileNotFoundError(
                f"Session directory not found: {session_dir}"
            )

        session_file = session_dir / "session.json"
        if not session_file.exists():
            raise FileNotFoundError(
                f"session.json not found in: {session_dir}"
            )

        with open(session_file, "r", encoding="utf-8") as f:
            session_data = json.load(f)

        logger.info(
            "Session loaded | id=%s | status=%s",
            session_data.get("session_id", "unknown"),
            session_data.get("status", "unknown"),
        )
        return session_data

    def mark_chunk_complete(self, session_dir, chunk_name, output_file=None):
        session_dir = Path(session_dir)
        session_data = self._load_session_data(session_dir)

        session_data["chunks"][chunk_name] = {
            "status": "complete",
            "completed_at": datetime.now().isoformat(),
            "output_file": output_file,
        }

        all_complete = all(
            c.get("status") == "complete"
            for c in session_data["chunks"].values()
        )
        if all_complete:
            session_data["status"] = "complete"

        self._save_session_data(session_dir, session_data)

        logger.info(
            "Chunk marked complete | chunk=%s | output=%s",
            chunk_name, output_file,
        )

    def is_chunk_complete(self, session_dir, chunk_name):
        session_dir = Path(session_dir)
        session_data = self._load_session_data(session_dir)
        chunk_info = session_data.get("chunks", {}).get(chunk_name, {})
        return chunk_info.get("status") == "complete"

    def validate_dependencies(self, session_dir, from_chunk):
        session_dir = Path(session_dir)
        chunk_order = ["chunk1", "chunk2", "chunk3", "chunk4", "chunk5"]

        from_index = from_chunk - 1
        required = chunk_order[:from_index]

        missing = []
        for chunk_name in required:
            if not self.is_chunk_complete(session_dir, chunk_name):
                missing.append(chunk_name)

        if missing:
            missing_str = ", ".join(missing)
            raise RuntimeError(
                f"Cannot start from chunk {from_chunk}. "
                f"These chunks are not complete: {missing_str}."
            )

        logger.info(
            "Dependencies validated | from_chunk=%d | all_ok=True",
            from_chunk,
        )

    # ──────────────────────────────────────
    # Script (Chunk 1)
    # ──────────────────────────────────────

    def save_script(self, session_dir, script):
        session_dir = Path(session_dir)
        script_path = session_dir / "script.json"

        script_dict = script.model_dump()
        script_dict["_metadata"] = {
            "saved_at": datetime.now().isoformat(),
            "total_lines": len(script.dialogue),
        }

        with open(script_path, "w", encoding="utf-8") as f:
            json.dump(script_dict, f, indent=2, ensure_ascii=False)

        logger.info("Script saved | path=%s", script_path)
        return script_path

    def load_script(self, session_dir):
        session_dir = Path(session_dir)
        script_path = session_dir / "script.json"

        if not script_path.exists():
            raise FileNotFoundError(
                f"Script not found: {script_path}. Run chunk 1 first."
            )

        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        data.pop("_metadata", None)

        from chunk1_script.script_generator import Script
        script = Script(**data)

        logger.info(
            "Script loaded | lines=%d | topic='%s'",
            len(script.dialogue), script.topic,
        )
        return script

    # ──────────────────────────────────────
    # Audio (Chunk 2)
    # ──────────────────────────────────────

    def save_audio_result(self, session_dir, audio_result):
        session_dir = Path(session_dir)
        timeline_path = self.get_audio_dir(session_dir) / "timeline.json"

        with open(timeline_path, "w", encoding="utf-8") as f:
            json.dump(audio_result.model_dump(), f, indent=2, ensure_ascii=False)

        logger.info("Audio timeline saved | path=%s", timeline_path)
        return timeline_path

    def load_audio_result(self, session_dir):
        session_dir = Path(session_dir)
        timeline_path = self.get_audio_dir(session_dir) / "timeline.json"

        if not timeline_path.exists():
            raise FileNotFoundError(
                f"Audio timeline not found: {timeline_path}. Run chunk 2 first."
            )

        with open(timeline_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        from chunk2_audio.models import AudioResult
        audio_result = AudioResult(**data)

        logger.info(
            "Audio loaded | duration=%s | segments=%d",
            audio_result.total_duration_display, len(audio_result.segments),
        )
        return audio_result

    # ──────────────────────────────────────
    # Subtitles (Chunk 3)
    # ──────────────────────────────────────

    def get_subtitle_json_path(self, session_dir):
        return Path(session_dir) / "subtitles" / "subtitles.json"

    # ──────────────────────────────────────
    # Video (Chunk 4)
    # ──────────────────────────────────────

    def save_video_result(self, session_dir, video_result):
        session_dir = Path(session_dir)
        result_path = self.get_video_dir(session_dir) / "video_result.json"

        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(video_result.model_dump(), f, indent=2, ensure_ascii=False)

        logger.info("Video result saved | path=%s", result_path)
        return result_path

    def load_video_result(self, session_dir):
        session_dir = Path(session_dir)
        result_path = self.get_video_dir(session_dir) / "video_result.json"

        if not result_path.exists():
            raise FileNotFoundError(
                f"Video result not found: {result_path}. Run chunk 4 first."
            )

        with open(result_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        from chunk4_video.models import VideoResult
        return VideoResult(**data)

    # ──────────────────────────────────────
    # Upload (Chunk 5)
    # ──────────────────────────────────────

    def save_upload_result(self, session_dir, upload_result):
        session_dir = Path(session_dir)
        upload_path = session_dir / "upload_result.json"

        with open(upload_path, "w", encoding="utf-8") as f:
            json.dump(upload_result.model_dump(), f, indent=2, ensure_ascii=False)

        logger.info("Upload result saved | path=%s", upload_path)
        return upload_path

    # ──────────────────────────────────────
    # Directory Helpers
    # ──────────────────────────────────────

    def get_audio_dir(self, session_dir):
        d = Path(session_dir) / "audio"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_clips_dir(self, session_dir):
        d = Path(session_dir) / "audio" / "clips"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_subtitle_dir(self, session_dir):
        d = Path(session_dir) / "subtitles"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_video_dir(self, session_dir):
        d = Path(session_dir) / "video"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ──────────────────────────────────────
    # Session Listing
    # ──────────────────────────────────────

    def list_sessions(self):
        sessions = []
        if not SESSIONS_DIR.exists():
            return sessions

        for item in sorted(SESSIONS_DIR.iterdir()):
            if not item.is_dir():
                continue
            session_file = item / "session.json"
            if not session_file.exists():
                continue

            with open(session_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            completed = [
                name for name, info in data.get("chunks", {}).items()
                if info.get("status") == "complete"
            ]

            sessions.append({
                "dir": str(item),
                "session_id": data.get("session_id", "unknown"),
                "topic": data.get("topic", {}).get("topic", "unknown"),
                "status": data.get("status", "unknown"),
                "created_at": data.get("created_at", "unknown"),
                "chunks_done": completed,
            })

        return sessions

    # ──────────────────────────────────────
    # Internal
    # ──────────────────────────────────────

    def _save_session_data(self, session_dir, data):
        session_file = Path(session_dir) / "session.json"
        with open(session_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _load_session_data(self, session_dir):
        session_file = Path(session_dir) / "session.json"
        with open(session_file, "r", encoding="utf-8") as f:
            return json.load(f)