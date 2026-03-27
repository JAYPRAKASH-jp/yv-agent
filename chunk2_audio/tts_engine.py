import asyncio
import logging
from pathlib import Path

import edge_tts
from pydub import AudioSegment

from config.voices import VOICE_MAP, EMOTION_PROSODY
from chunk2_audio.models import AudioSegmentInfo, WordTimestamp
from chunk2_audio.audio_utils import validate_audio_file

logger = logging.getLogger(__name__)


class TTSEngine:

    MAX_RETRIES_PER_LINE = 2

    def __init__(self):
        logger.info("TTS engine initialized | engine=edge-tts")

    def generate_all_lines(self, dialogue_lines, clips_dir):
        clips_dir = Path(clips_dir)
        clips_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            "Starting TTS generation | total_lines=%d | output=%s",
            len(dialogue_lines), clips_dir,
        )

        segments = asyncio.run(
            self._async_generate_all(dialogue_lines, clips_dir)
        )

        logger.info(
            "TTS generation complete | total_lines=%d | total_clips=%d",
            len(dialogue_lines), len(segments),
        )
        return segments

    async def _async_generate_all(self, dialogue_lines, clips_dir):
        segments = []
        for index, line in enumerate(dialogue_lines):
            segment = await self._async_generate_one(line, index, clips_dir)
            segments.append(segment)
        return segments

    async def _async_generate_one(self, line, index, clips_dir):
        voice = self._get_voice(line.gender)
        rate, pitch = self._get_prosody(line.emotion)
        clip_path = clips_dir / f"line_{index + 1:03d}_{line.speaker.lower()}.mp3"

        logger.info(
            "Generating line %d | speaker=%s | voice=%s | emotion=%s | rate=%s | pitch=%s",
            index + 1, line.speaker, voice, line.emotion, rate, pitch,
        )

        last_error = None
        for attempt in range(1, self.MAX_RETRIES_PER_LINE + 1):
            try:
                word_timestamps = await self._synthesize(
                    text=line.text,
                    voice=voice,
                    rate=rate,
                    pitch=pitch,
                    output_path=clip_path,
                )

                if not validate_audio_file(clip_path):
                    raise RuntimeError(f"Generated audio file is invalid: {clip_path}")

                audio = AudioSegment.from_mp3(str(clip_path))
                duration_ms = float(len(audio))

                logger.info(
                    "Line %d generated | speaker=%s | duration=%.1fs | words=%d",
                    index + 1, line.speaker, duration_ms / 1000, len(word_timestamps),
                )

                return AudioSegmentInfo(
                    index=index,
                    speaker=line.speaker,
                    gender=line.gender,
                    text=line.text,
                    emotion=line.emotion,
                    clip_path=str(clip_path),
                    clip_duration_ms=duration_ms,
                    word_timestamps=word_timestamps,
                )

            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Line %d attempt %d failed | speaker=%s | error=%s",
                    index + 1, attempt, line.speaker, exc,
                )

        logger.error(
            "Line %d generation failed after %d attempts | last_error=%s",
            index + 1, self.MAX_RETRIES_PER_LINE, last_error,
        )
        raise RuntimeError(
            f"Failed to generate audio for line {index + 1} "
            f"(speaker={line.speaker}): {last_error}"
        )

    async def _synthesize(self, text, voice, rate, pitch, output_path):
        communicate = edge_tts.Communicate(
            text=text,
            voice=voice,
            rate=rate,
            pitch=pitch,
        )

        word_timestamps = []
        audio_data = bytearray()

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                word_timestamps.append(
                    WordTimestamp(
                        word=chunk["text"],
                        offset_ms=chunk["offset"] / 10000.0,
                        duration_ms=chunk["duration"] / 10000.0,
                    )
                )

        if not audio_data:
            raise RuntimeError("No audio data received from edge-tts")

        with open(output_path, "wb") as f:
            f.write(audio_data)

        return word_timestamps

    def _get_voice(self, gender):
        gender_key = gender.lower()
        if gender_key not in VOICE_MAP:
            logger.warning("Unknown gender '%s', defaulting to female", gender)
            gender_key = "female"
        return VOICE_MAP[gender_key]["primary"]

    def _get_prosody(self, emotion):
        emotion_key = emotion.lower()
        if emotion_key not in EMOTION_PROSODY:
            logger.debug("Unknown emotion '%s', using neutral prosody", emotion)
            emotion_key = "neutral"
        settings = EMOTION_PROSODY[emotion_key]
        return settings["rate"], settings["pitch"]