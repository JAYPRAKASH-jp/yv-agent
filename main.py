import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from config.settings import LLM_BACKEND, OLLAMA_BASE_URL, OLLAMA_MODEL

from config.settings import (
    LOG_LEVEL, LOG_FILE, SESSIONS_DIR,
    VIDEO_TYPE_PROFILES, VALID_VIDEO_TYPES,
)
from config.topics import get_next_topic, get_all_topics
from session_manager import SessionManager


# ──────────────────────────────────────────
# Logging
# ──────────────────────────────────────────

def setup_logging():
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    console_handler.setFormatter(console_format)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_format)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


setup_logging()
logger = logging.getLogger("main")
sm = SessionManager()


# ──────────────────────────────────────────
# Chunk 1 — Script
# ──────────────────────────────────────────

def run_chunk1(topic, session_dir):
    video_type = topic.get("video_type", "short")
    profile = VIDEO_TYPE_PROFILES[video_type]

    logger.info("=" * 60)
    logger.info("CHUNK 1 — SCRIPT GENERATION — STARTED")
    logger.info(
        "  Video Type: %s | %s | Target Lines: %d-%d",
        video_type, profile["label"],
        profile["min_lines"], profile["max_lines"],
    )
    logger.info("=" * 60)

    logger.info("[Step 1/4] Checking LLM connection...")

    from chunk1_script.llm_client import LLMClient
    llm = LLMClient()

    if not llm.health_check():
        logger.error("LLM backend is not reachable")
        return None

    logger.info("[Step 1/4] LLM backend healthy ✓")

    logger.info("[Step 2/4] Generating script | topic='%s' | type=%s", topic["topic"], video_type)

    from chunk1_script.script_generator import ScriptGenerator
    generator = ScriptGenerator(llm_client=llm)
    script = generator.generate(topic)

    logger.info("[Step 2/4] Script generated ✓ | lines=%d", len(script.dialogue))

    logger.info("[Step 3/4] Preview:")
    print(generator.preview(script))

    logger.info("[Step 4/4] Saving...")
    sm.save_script(session_dir, script)
    sm.mark_chunk_complete(session_dir, "chunk1", "script.json")
    logger.info("[Step 4/4] Saved ✓")

    logger.info("=" * 60)
    logger.info("CHUNK 1 — COMPLETE ✓")
    logger.info("=" * 60)
    return script


# ──────────────────────────────────────────
# Chunk 2 — Audio
# ──────────────────────────────────────────

def run_chunk2(script, session_dir):
    logger.info("=" * 60)
    logger.info("CHUNK 2 — AUDIO GENERATION — STARTED")
    logger.info("=" * 60)

    logger.info("[Step 1/4] Checking dependencies...")

    from chunk2_audio.audio_utils import check_ffmpeg
    check_ffmpeg()

    logger.info("[Step 1/4] Dependencies verified ✓")

    logger.info("[Step 2/4] Generating clips | lines=%d", len(script.dialogue))

    clips_dir = sm.get_clips_dir(session_dir)

    from chunk2_audio.tts_engine import TTSEngine
    tts = TTSEngine()
    segments = tts.generate_all_lines(script.dialogue, clips_dir)

    logger.info("[Step 2/4] Clips generated ✓ | count=%d", len(segments))

    logger.info("[Step 3/4] Merging audio...")

    audio_dir = sm.get_audio_dir(session_dir)
    merged_path = audio_dir / "merged.mp3"

    from chunk2_audio.audio_merger import AudioMerger
    merger = AudioMerger()
    audio_result = merger.merge(segments, merged_path)

    logger.info("[Step 3/4] Merged ✓ | duration=%s", audio_result.total_duration_display)

    logger.info("[Step 4/4] Saving timeline...")
    sm.save_audio_result(session_dir, audio_result)
    sm.mark_chunk_complete(session_dir, "chunk2", "audio/timeline.json")

    print(_audio_summary(audio_result))

    logger.info("=" * 60)
    logger.info("CHUNK 2 — COMPLETE ✓")
    logger.info("=" * 60)
    return audio_result


def _audio_summary(result):
    lines = [
        "",
        "=" * 60,
        "  AUDIO SUMMARY",
        "=" * 60,
        f"  Duration  : {result.total_duration_display}",
        f"  Segments  : {len(result.segments)}",
        f"  File      : {result.merged_path}",
        "-" * 60,
    ]

    for seg in result.segments:
        lines.append(
            f"  {seg.index + 1:3d}. {seg.speaker:<8s} | "
            f"{seg.clip_duration_ms / 1000:5.1f}s | "
            f"[{seg.start_ms / 1000:.1f}s - {seg.end_ms / 1000:.1f}s] | "
            f"{seg.text[:50]}"
        )

    lines.append("=" * 60)
    return "\n".join(lines)


# ──────────────────────────────────────────
# Chunk 3 — Subtitles
# ──────────────────────────────────────────

def run_chunk3(audio_result, session_dir):
    logger.info("=" * 60)
    logger.info("CHUNK 3 — SUBTITLE GENERATION — STARTED")
    logger.info("=" * 60)

    logger.info("[Step 1/2] Generating subtitles | segments=%d", len(audio_result.segments))

    subtitle_dir = sm.get_subtitle_dir(session_dir)

    from chunk3_subtitles.subtitle_generator import SubtitleGenerator
    generator = SubtitleGenerator()
    subtitle_result = generator.generate(audio_result, subtitle_dir)

    logger.info("[Step 1/2] Subtitles generated ✓")

    sm.mark_chunk_complete(session_dir, "chunk3", "subtitles/subtitles.srt")

    logger.info("[Step 2/2] Preview:")
    print(generator.preview(subtitle_result))

    logger.info("=" * 60)
    logger.info("CHUNK 3 — COMPLETE ✓")
    logger.info("=" * 60)
    return subtitle_result


# ──────────────────────────────────────────
# Chunk 4 — Video Assembly
# ──────────────────────────────────────────
def run_chunk4(script, audio_result, session_dir, topic):
    from config.settings import VIDEO_STYLE

    video_type = topic.get("video_type", "short")
    profile = VIDEO_TYPE_PROFILES[video_type]

    logger.info("=" * 60)
    logger.info("CHUNK 4 — VIDEO ASSEMBLY — STARTED")
    logger.info(
        "  Type: %s | %s | Style: %s | Resolution: %dx%d",
        video_type, profile["label"], VIDEO_STYLE,
        profile["resolution"]["width"], profile["resolution"]["height"],
    )
    logger.info("=" * 60)

    video_dir = sm.get_video_dir(session_dir)

    # Step 1: Thumbnail (always generated)
    logger.info("[Step 1/4] Creating thumbnail...")

    from chunk4_video.image_generator import ImageGenerator
    img_gen = ImageGenerator()

    thumb_path = video_dir / "thumbnail.png"
    img_gen.create_thumbnail(script.youtube_title, video_type, thumb_path)

    logger.info("[Step 1/4] Thumbnail created ✓")

    from chunk4_video.video_assembler import VideoAssembler
    assembler = VideoAssembler()

    if VIDEO_STYLE == "animated":
        # ── Animated: per-segment character frames ──
        logger.info("[Step 2/4] Generating character frames...")

        from chunk4_video.frame_generator import FrameGenerator
        frame_gen = FrameGenerator()

        frame_data = frame_gen.generate_all_frames(
            segments=audio_result.segments,
            topic_title=script.topic,
            video_type=video_type,
            output_dir=video_dir,
        )

        logger.info(
            "[Step 2/4] Frames generated ✓ | count=%d", len(frame_data),
        )

        logger.info("[Step 3/4] Assembling animated video...")

        audio_dir = sm.get_audio_dir(session_dir)
        merged_audio = audio_dir / "merged.mp3"
        output_video = video_dir / "final.mp4"

        video_result = assembler.assemble_animated(
            frame_data=frame_data,
            audio_path=merged_audio,
            output_path=output_video,
            video_type=video_type,
        )

    else:
        # ── Static: single background + ASS subtitles ──
        logger.info("[Step 2/4] Creating background image...")

        bg_path = video_dir / "background.png"
        img_gen.create_background(script.topic, video_type, bg_path)

        logger.info("[Step 2/4] Background created ✓")

        logger.info("[Step 3/4] Generating ASS subtitles + assembling...")

        subtitle_json = sm.get_subtitle_json_path(session_dir)

        from chunk4_video.ass_generator import ASSGenerator
        ass_gen = ASSGenerator()

        ass_path = video_dir / "subtitles.ass"
        ass_gen.generate(subtitle_json, video_type, ass_path)

        audio_dir = sm.get_audio_dir(session_dir)
        merged_audio = audio_dir / "merged.mp3"
        output_video = video_dir / "final.mp4"

        video_result = assembler.assemble(
            background_path=bg_path,
            audio_path=merged_audio,
            ass_path=ass_path,
            output_path=output_video,
            video_type=video_type,
        )

    video_result.thumbnail_path = str(thumb_path)

    logger.info("[Step 3/4] Video assembled ✓")

    logger.info("[Step 4/4] Saving result...")
    sm.save_video_result(session_dir, video_result)
    sm.mark_chunk_complete(session_dir, "chunk4", "video/final.mp4")

    print(_video_summary(video_result))

    logger.info("=" * 60)
    logger.info("CHUNK 4 — COMPLETE ✓")
    logger.info("=" * 60)
    return video_result

def _video_summary(result):
    lines = [
        "",
        "=" * 60,
        "  VIDEO SUMMARY",
        "=" * 60,
        f"  Video      : {result.video_path}",
        f"  Thumbnail  : {result.thumbnail_path}",
        f"  Duration   : {result.duration_display}",
        f"  Resolution : {result.resolution}",
        f"  Size       : {result.file_size_mb} MB",
        f"  Type       : {result.video_type}",
        "=" * 60,
    ]
    return "\n".join(lines)


# ──────────────────────────────────────────
# Chunk 5 — YouTube Upload
# ──────────────────────────────────────────

def run_chunk5(script, video_result, session_dir, topic, privacy=None):
    logger.info("=" * 60)
    logger.info("CHUNK 5 — YOUTUBE UPLOAD — STARTED")
    logger.info("=" * 60)

    logger.info("[Step 1/5] Authenticating with YouTube...")

    from chunk5_upload.auth import YouTubeAuth
    auth = YouTubeAuth()
    service = auth.get_authenticated_service()

    logger.info("[Step 1/5] Authenticated ✓")

    logger.info("[Step 2/5] Verifying YouTube channel...")

    channel_info = auth.verify_channel(service)
    logger.info(
        "[Step 2/5] Channel verified ✓ | name='%s' | subs=%s",
        channel_info["channel_title"],
        channel_info["subscriber_count"],
    )

    logger.info("[Step 3/5] Building upload metadata...")

    from chunk5_upload.metadata_builder import MetadataBuilder
    builder = MetadataBuilder()
    metadata = builder.build(script, topic, privacy=privacy)

    print(builder.preview(metadata))

    logger.info("[Step 3/5] Metadata built ✓")

    logger.info("[Step 4/5] Uploading video...")

    from chunk5_upload.youtube_uploader import YouTubeUploader
    uploader = YouTubeUploader(service)

    upload_result = uploader.upload(
        video_path=video_result.video_path,
        metadata=metadata,
        thumbnail_path=video_result.thumbnail_path,
    )

    logger.info("[Step 4/5] Upload complete ✓")

    logger.info("[Step 5/5] Saving upload result...")

    sm.save_upload_result(session_dir, upload_result)
    sm.mark_chunk_complete(session_dir, "chunk5", "upload_result.json")

    print(_upload_summary(upload_result, channel_info))

    logger.info("=" * 60)
    logger.info("CHUNK 5 — COMPLETE ✓")
    logger.info("=" * 60)
    return upload_result


def _upload_summary(result, channel_info):
    lines = [
        "",
        "=" * 60,
        "  YOUTUBE UPLOAD SUMMARY",
        "=" * 60,
        f"  Video ID    : {result.video_id}",
        f"  Video URL   : {result.video_url}",
        f"  Title       : {result.title}",
        f"  Privacy     : {result.privacy_status}",
        f"  Thumbnail   : {'Set ✓' if result.thumbnail_set else 'Not set (verify channel)'}",
        f"  Channel     : {channel_info['channel_title']}",
        f"  Status      : {result.upload_status}",
        "-" * 60,
    ]

    if result.privacy_status == "private":
        lines.append("  ℹ️  Video is PRIVATE. Use --privacy public to make it public")

    lines.append("=" * 60)
    return "\n".join(lines)


# ──────────────────────────────────────────
# Pipeline Runner
# ──────────────────────────────────────────

def run_pipeline(topic, session_dir, from_chunk, upto_chunk, privacy=None):
    script = None
    audio_result = None
    video_result = None

    if from_chunk > 1:
        logger.info("Loading chunk 1 output (script)...")
        script = sm.load_script(session_dir)

    if from_chunk > 2:
        logger.info("Loading chunk 2 output (audio)...")
        audio_result = sm.load_audio_result(session_dir)

    if from_chunk > 4:
        logger.info("Loading chunk 4 output (video)...")
        video_result = sm.load_video_result(session_dir)

    # Chunk 1
    if from_chunk <= 1 and upto_chunk >= 1:
        script = run_chunk1(topic, session_dir)
        if not script:
            logger.error("Pipeline failed at Chunk 1")
            return False

    # Chunk 2
    if from_chunk <= 2 and upto_chunk >= 2:
        if not script:
            script = sm.load_script(session_dir)
        audio_result = run_chunk2(script, session_dir)
        if not audio_result:
            logger.error("Pipeline failed at Chunk 2")
            return False

    # Chunk 3
    if from_chunk <= 3 and upto_chunk >= 3:
        if not audio_result:
            audio_result = sm.load_audio_result(session_dir)
        subtitle_result = run_chunk3(audio_result, session_dir)
        if not subtitle_result:
            logger.error("Pipeline failed at Chunk 3")
            return False

    # Chunk 4
    if from_chunk <= 4 and upto_chunk >= 4:
        if not script:
            script = sm.load_script(session_dir)
        if not audio_result:
            audio_result = sm.load_audio_result(session_dir)
        video_result = run_chunk4(script, audio_result, session_dir, topic)
        if not video_result:
            logger.error("Pipeline failed at Chunk 4")
            return False

    # Chunk 5
    if from_chunk <= 5 and upto_chunk >= 5:
        if not script:
            script = sm.load_script(session_dir)
        if not video_result:
            video_result = sm.load_video_result(session_dir)
        upload_result = run_chunk5(
            script, video_result, session_dir, topic, privacy=privacy,
        )
        if not upload_result:
            logger.error("Pipeline failed at Chunk 5")
            return False

    return True


# ──────────────────────────────────────────
# CLI
# ──────────────────────────────────────────
def auto_generate_key_points(topic_text, video_type):
    logger.info("Auto-generating key points for: '%s'", topic_text)

    from chunk1_script.llm_client import LLMClient
    import json

    llm = LLMClient()

    if video_type == "short":
        count = "4 to 5"
    elif video_type == "regular":
        count = "6 to 8"
    else:
        count = "8 to 12"

    prompt = (
        f"You are an English learning content planner.\n"
        f"\n"
        f"Topic: {topic_text}\n"
        f"Video Type: {video_type}\n"
        f"\n"
        f"Generate {count} specific key learning points for this topic.\n"
        f"Each point should be a clear, specific thing the learner will understand.\n"
        f"Not generic — make them specific to this topic.\n"
        f"\n"
        f"Respond ONLY with this JSON format:\n"
        f'{{"key_points": ["point 1", "point 2", "point 3"]}}\n'
    )

    try:
        response = llm.generate(prompt, max_tokens=500)
        data = json.loads(response)
        points = data.get("key_points", [])

        if points and len(points) >= 3:
            logger.info(
                "Key points generated | count=%d | points=%s",
                len(points), points,
            )
            return points

    except Exception as exc:
        logger.warning("Auto key-point generation failed: %s", exc)

    # Fallback — generic but better than before
    logger.info("Using fallback key points")
    return [
        f"What is {topic_text} and why it matters",
        "Real-life examples and usage",
        "Common mistakes learners make",
        "Practice sentences to try today",
        "Tips to remember easily",
    ]


def build_topic(args):
    if args.custom:
        video_type = args.type or "short"

        if args.key_points:
            key_points = args.key_points
        else:
            key_points = auto_generate_key_points(args.custom, video_type)

        return {
            "id": 0,
            "category": "General",
            "topic": args.custom,
            "key_points": key_points,
            "level": args.level or "beginner",
            "video_type": video_type,
        }

    topic = get_next_topic(args.topic_id)

    if args.type:
        topic = dict(topic)
        topic["video_type"] = args.type

    return topic


def print_sessions():
    sessions = sm.list_sessions()
    if not sessions:
        print("\n  No sessions found.\n")
        return

    print("\n  Available Sessions")
    print("  " + "-" * 90)
    print(
        f"  {'SESSION ID':<45s} | {'CHUNKS DONE':<20s} | {'STATUS':<12s}"
    )
    print("  " + "-" * 90)

    for s in sessions:
        chunks_str = ", ".join(
            c.replace("chunk", "") for c in s["chunks_done"]
        )
        if not chunks_str:
            chunks_str = "none"
        print(
            f"  {s['session_id']:<45s} | {chunks_str:<20s} | {s['status']:<12s}"
        )

    print("  " + "-" * 90)
    print(f"\n  Session dir: {SESSIONS_DIR}")
    print()


def print_types():
    print("\n  Available Video Types")
    print("  " + "-" * 70)
    for key, profile in VIDEO_TYPE_PROFILES.items():
        res = profile["resolution"]
        print(
            f"  {key:<10s} | {profile['label']:<30s} | "
            f"{res['width']}x{res['height']} | "
            f"{profile['min_lines']}-{profile['max_lines']} lines"
        )
    print()


def main():
    parser = argparse.ArgumentParser(
        description="English Channel Agent — AI Video Pipeline",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --topic-id 1                                    Short video\n"
            "  python main.py --topic-id 2 --type regular                     5-7 min video\n"
            "  python main.py --topic-id 4 --type long                        15-20 min video\n"
            "  python main.py --custom 'How to order coffee' --type regular   Custom regular\n"
            "  python main.py --custom 'English tenses' --type long           Custom long\n"
            "  python main.py --session <dir> --from-chunk 4                  Resume chunk 4\n"
            "  python main.py --list-types                                    Show video types\n"
        ),
    )

    parser.add_argument("--topic-id", type=int, default=None, help="Topic ID")
    parser.add_argument("--custom", type=str, default=None, help="Custom topic")
    parser.add_argument(
        "--type", type=str, default=None,
        choices=VALID_VIDEO_TYPES,
        help="Video type: short, regular, long",
    )
    parser.add_argument(
        "--key-points", type=str, nargs="+", default=None,
        help="Key points for custom topic (space separated, use quotes)",
    )
    parser.add_argument(
        "--level", type=str, default=None,
        choices=["beginner", "intermediate", "advanced"],
        help="Difficulty level (for custom topics)",
    )
    parser.add_argument("--session", type=str, default=None, help="Resume session dir")
    parser.add_argument("--from-chunk", type=int, default=1, help="Start chunk (default: 1)")
    parser.add_argument("--upto", type=int, default=5, help="End chunk (default: 5)")
    parser.add_argument(
        "--privacy", type=str, default=None,
        choices=["private", "unlisted", "public"],
        help="YouTube privacy",
    )
    parser.add_argument("--list-topics", action="store_true", help="List topics")
    parser.add_argument("--list-sessions", action="store_true", help="List sessions")
    parser.add_argument("--list-types", action="store_true", help="List video types")

    args = parser.parse_args()

    if args.list_topics:
        print("\n  Available Topics")
        print("  " + "-" * 80)
        for t in get_all_topics():
            profile = VIDEO_TYPE_PROFILES.get(t["video_type"], {})
            print(
                f"  ID {t['id']:2d} | {t['category']:<20s} | "
                f"{t['topic']:<40s} | {t['level']:<12s} | {t['video_type']}"
            )
        print()
        return

    if args.list_sessions:
        print_sessions()
        return

    if args.list_types:
        print_types()
        return

    from_chunk = args.from_chunk
    upto_chunk = args.upto

    if from_chunk < 1 or from_chunk > 5:
        print("Error: --from-chunk must be 1 to 5")
        sys.exit(1)

    if upto_chunk < from_chunk:
        print("Error: --upto must be >= --from-chunk")
        sys.exit(1)

    # Determine session
    if args.session:
        session_dir = Path(args.session)
        session_data = sm.load(session_dir)
        topic = session_data["topic"]

        logger.info(
            "Resuming session | id=%s | chunks %d→%d",
            session_data["session_id"], from_chunk, upto_chunk,
        )

        if from_chunk > 1:
            sm.validate_dependencies(session_dir, from_chunk)
    else:
        topic = build_topic(args)
        session_dir = sm.create(topic)

        video_type = topic.get("video_type", "short")
        profile = VIDEO_TYPE_PROFILES[video_type]

        logger.info(
            "New session | topic='%s' | type=%s (%s) | chunks %d→%d",
            topic["topic"], video_type, profile["label"],
            from_chunk, upto_chunk,
        )

    # Run
    logger.info("Pipeline started at %s", datetime.now().isoformat())

    success = run_pipeline(
        topic, session_dir, from_chunk, upto_chunk,
        privacy=args.privacy,
    )

    if success:
        logger.info("Pipeline finished | session=%s", session_dir)
        print(f"\n  ✅ Pipeline complete! Session: {session_dir}\n")
    else:
        logger.error("Pipeline failed | session=%s", session_dir)
        print(f"\n  ❌ Pipeline failed. Logs: {LOG_FILE}\n")
        sys.exit(1)


if __name__ == "__main__":
    print(f"DEBUG: Backend={LLM_BACKEND}, URL={OLLAMA_BASE_URL}, Model={OLLAMA_MODEL}")
    main()