import json
import logging
from pathlib import Path

from pydub import AudioSegment

from config.voices import (
    PAUSE_BETWEEN_SPEAKERS_MS,
    PAUSE_SAME_SPEAKER_MS,
    AUDIO_BITRATE,
    AUDIO_FORMAT,
)
from chunk2_audio.models import AudioResult
from chunk2_audio.audio_utils import format_duration_ms, validate_audio_file

logger = logging.getLogger(__name__)


class AudioMerger:

    def merge(self, segments, output_path):
        output_path = Path(output_path)

        logger.info(
            "Starting audio merge | segments=%d | output=%s",
            len(segments), output_path,
        )

        combined = AudioSegment.empty()
        current_time_ms = 0.0

        for i, segment in enumerate(segments):
            # Add pause before this segment (except first)
            if i > 0:
                previous_speaker = segments[i - 1].speaker
                if previous_speaker == segment.speaker:
                    pause_ms = PAUSE_SAME_SPEAKER_MS
                    pause_type = "same_speaker"
                else:
                    pause_ms = PAUSE_BETWEEN_SPEAKERS_MS
                    pause_type = "speaker_change"

                silence = AudioSegment.silent(duration=pause_ms)
                combined += silence
                current_time_ms += pause_ms

                logger.debug(
                    "Pause added | type=%s | duration=%dms | position=%.1fs",
                    pause_type, pause_ms, current_time_ms / 1000,
                )

            # Set segment start time in merged audio
            segment.start_ms = current_time_ms

            # Load and append audio clip
            clip = AudioSegment.from_mp3(segment.clip_path)
            combined += clip

            current_time_ms += segment.clip_duration_ms
            segment.end_ms = current_time_ms

            # Shift word timestamps to merged audio positions
            for wt in segment.word_timestamps:
                wt.offset_ms += segment.start_ms

            logger.info(
                "Segment merged | line=%d | speaker=%s | "
                "start=%.1fs | end=%.1fs | duration=%.1fs",
                i + 1, segment.speaker,
                segment.start_ms / 1000,
                segment.end_ms / 1000,
                segment.clip_duration_ms / 1000,
            )

        # Export merged audio
        combined.export(
            str(output_path),
            format=AUDIO_FORMAT,
            bitrate=AUDIO_BITRATE,
        )

        total_ms = float(len(combined))
        duration_display = format_duration_ms(total_ms)

        if not validate_audio_file(output_path):
            raise RuntimeError(f"Merged audio file is invalid: {output_path}")

        logger.info(
            "Audio merge complete | total_duration=%s | "
            "segments=%d | file_size=%d bytes",
            duration_display, len(segments),
            output_path.stat().st_size,
        )

        result = AudioResult(
            merged_path=str(output_path),
            total_duration_ms=total_ms,
            total_duration_display=duration_display,
            session_dir=str(output_path.parent),
            segments=segments,
        )

        return result

    def save_timeline(self, result, session_dir):
        session_dir = Path(session_dir)
        timeline_path = session_dir / "timeline.json"

        timeline_data = result.model_dump()

        with open(timeline_path, "w", encoding="utf-8") as f:
            json.dump(timeline_data, f, indent=2, ensure_ascii=False)

        logger.info(
            "Timeline saved | path=%s | size=%d bytes",
            timeline_path, timeline_path.stat().st_size,
        )

        return timeline_path