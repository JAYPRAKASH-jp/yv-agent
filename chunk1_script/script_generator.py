import json
import re
import logging
from datetime import datetime
from typing import List
from pydantic import BaseModel, Field, field_validator

from config.settings import SCRIPTS_DIR, VIDEO_TYPE_PROFILES
from chunk1_script.llm_client import LLMClient
from chunk1_script.prompt_templates import get_dialogue_prompt, get_retry_prompt

logger = logging.getLogger(__name__)

VALID_EMOTIONS = [
    "cheerful", "curious", "friendly", "encouraging",
    "thoughtful", "excited", "instructive", "surprised",
    "empathetic", "neutral", "warm", "confident",
]


# ──────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────

class DialogueLine(BaseModel):
    speaker: str
    gender: str
    text: str
    emotion: str = "neutral"

    @field_validator("gender")
    @classmethod
    def check_gender(cls, value):
        cleaned = value.strip().lower()
        if cleaned not in ("male", "female"):
            raise ValueError(
                f"Gender must be 'male' or 'female', got '{value}'"
            )
        return cleaned

    @field_validator("text")
    @classmethod
    def check_text(cls, value):
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Dialogue text is too short")
        return cleaned

    @field_validator("emotion")
    @classmethod
    def check_emotion(cls, value):
        cleaned = value.strip().lower()
        if cleaned not in VALID_EMOTIONS:
            return "neutral"
        return cleaned


class Script(BaseModel):
    topic: str
    category: str
    level: str
    youtube_title: str
    youtube_description: str
    tags: List[str] = Field(default_factory=list)
    dialogue: List[DialogueLine]


# ──────────────────────────────────────────
# Generator
# ──────────────────────────────────────────

class ScriptGenerator:

    MAX_RETRIES = 3

    def __init__(self, llm_client=None):
        self.llm = llm_client or LLMClient()

    def generate(self, topic):
        video_type = topic.get("video_type", "short")
        profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])

        logger.info(
            "Starting script generation | topic='%s' | type=%s | "
            "target_lines=%d-%d | max_tokens=%d",
            topic["topic"], video_type,
            profile["min_lines"], profile["max_lines"],
            profile["max_tokens"],
        )

        prompt = get_dialogue_prompt(topic)
        raw_response = ""
        last_error = ""

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.info(
                    "Generation attempt %d/%d", attempt, self.MAX_RETRIES
                )

                if attempt == 1:
                    raw_response = self.llm.generate(
                        prompt,
                        max_tokens=profile["max_tokens"],
                    )
                else:
                    retry_prompt = get_retry_prompt(raw_response, last_error)
                    raw_response = self.llm.generate(
                        retry_prompt,
                        max_tokens=profile["max_tokens"],
                    )

                cleaned = self._extract_json(raw_response)
                data = json.loads(cleaned)
                script = Script(**data)

                # Validate line count against video type
                line_count = len(script.dialogue)
                if line_count < profile["min_lines"]:
                    logger.warning(
                        "Script has %d lines, minimum for '%s' is %d. Accepting anyway.",
                        line_count, video_type, profile["min_lines"],
                    )

                logger.info(
                    "Script generated | title='%s' | lines=%d | type=%s | attempt=%d",
                    script.youtube_title, line_count, video_type, attempt,
                )
                return script

            except json.JSONDecodeError as exc:
                last_error = f"JSON parse error: {exc}"
                logger.warning(
                    "Attempt %d failed | reason=invalid_json | detail=%s",
                    attempt, exc,
                )

            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    "Attempt %d failed | reason=validation_error | detail=%s",
                    attempt, exc,
                )

        logger.error(
            "Script generation failed after %d attempts | last_error=%s",
            self.MAX_RETRIES, last_error,
        )
        raise RuntimeError(
            f"Failed to generate valid script after {self.MAX_RETRIES} attempts. "
            f"Last error: {last_error}"
        )

    def _extract_json(self, response):
        text = response.strip()

        pattern = r"```(?:json)?\s*\n?(.*?)\n?\s*```"
        match = re.search(pattern, text, re.DOTALL)
        if match:
            text = match.group(1).strip()

        start = text.find("{")
        end = text.rfind("}")

        if start == -1 or end == -1 or end <= start:
            logger.warning(
                "Could not find JSON boundaries | length=%d", len(response),
            )
            raise json.JSONDecodeError(
                "No JSON object found in response", text, 0
            )

        extracted = text[start:end + 1]
        logger.debug(
            "JSON extracted | original=%d chars | extracted=%d chars",
            len(response), len(extracted),
        )
        return extracted

    def save(self, script, topic_id=None):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        slug = re.sub(r"[^a-z0-9]+", "_", script.topic.lower())[:40]

        if topic_id:
            filename = f"{topic_id:03d}_{slug}_{timestamp}.json"
        else:
            filename = f"{slug}_{timestamp}.json"

        filepath = SCRIPTS_DIR / filename

        output = script.model_dump()
        output["_metadata"] = {
            "generated_at": timestamp,
            "total_lines": len(script.dialogue),
            "topic_id": topic_id,
            "generator_version": "2.0.0",
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        logger.info(
            "Script saved | path=%s | size=%d bytes",
            filepath, filepath.stat().st_size,
        )
        return filepath

    def preview(self, script):
        lines = [
            "",
            "=" * 60,
            f"  TITLE    : {script.youtube_title}",
            f"  TOPIC    : {script.topic}",
            f"  CATEGORY : {script.category}",
            f"  LEVEL    : {script.level}",
            f"  LINES    : {len(script.dialogue)}",
            f"  TAGS     : {', '.join(script.tags)}",
            "=" * 60,
            f"  {script.youtube_description}",
            "-" * 60,
            f"  DIALOGUE ({len(script.dialogue)} lines)",
            "-" * 60,
        ]

        for i, line in enumerate(script.dialogue, 1):
            lines.append(
                f"  {i:3d}. {line.speaker} [{line.emotion}]: {line.text}"
            )

        lines.append("=" * 60)
        return "\n".join(lines)