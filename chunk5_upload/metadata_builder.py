import logging

from config.settings import (
    CHANNEL_NAME,
    YOUTUBE_DEFAULT_PRIVACY,
    YOUTUBE_DEFAULT_CATEGORY,
    YOUTUBE_DEFAULT_LANGUAGE,
)
from chunk5_upload.models import UploadMetadata

logger = logging.getLogger(__name__)

SHORTS_TAGS = ["#Shorts", "shorts", "short", "youtube shorts"]

BASE_TAGS = [
    "english",
    "learn english",
    "english practice",
    "english speaking",
    "english conversation",
    "english for beginners",
    "spoken english",
    "english podcast",
    "daily english",
    CHANNEL_NAME.lower(),
]

CATEGORY_TAGS = {
    "Greetings": ["greetings", "how to greet", "english greetings"],
    "Grammar": ["english grammar", "grammar rules", "grammar tips"],
    "Business English": ["business english", "office english", "meeting english"],
    "Daily Conversation": ["daily conversation", "everyday english", "common phrases"],
    "Pronunciation": ["pronunciation", "english pronunciation", "how to pronounce"],
    "Phrases": ["english phrases", "common phrases", "native speaker phrases"],
}

DESCRIPTION_TEMPLATE = """{youtube_description}

📚 Topic: {topic}
📖 Level: {level}
🎯 Category: {category}

🔔 Subscribe for daily English practice!

In this episode, {speaker_female} and {speaker_male} discuss {topic_lower}. Perfect for {level} English learners who want to improve their speaking skills.

What you'll learn:
{key_points_formatted}

🎧 Listen, learn, and practice along!

#EnglishPractice #LearnEnglish #{category_tag}
"""


class MetadataBuilder:

    def build(self, script, topic, privacy=None):
        is_short = topic.get("video_type", "short") == "short"
        category = topic.get("category", "General")

        title = self._build_title(script.youtube_title, is_short)
        description = self._build_description(script, topic)
        tags = self._build_tags(script.tags, category, is_short)
        privacy_status = privacy or YOUTUBE_DEFAULT_PRIVACY

        metadata = UploadMetadata(
            title=title,
            description=description,
            tags=tags,
            category_id=YOUTUBE_DEFAULT_CATEGORY,
            privacy_status=privacy_status,
            language=YOUTUBE_DEFAULT_LANGUAGE,
            is_short=is_short,
        )

        logger.info(
            "Metadata built | title='%s' | tags=%d | privacy=%s | short=%s",
            title, len(tags), privacy_status, is_short,
        )

        return metadata

    def _build_title(self, youtube_title, is_short):
        title = youtube_title.strip()

        if is_short and not title.startswith("#"):
            if len(title) + 9 <= 100:
                title = title + " #Shorts"

        if len(title) > 100:
            title = title[:97] + "..."

        return title

    def _build_description(self, script, topic):
        from config.settings import SPEAKERS

        key_points = topic.get("key_points", [])
        key_points_formatted = "\n".join(
            f"✅ {point}" for point in key_points
        )

        category = topic.get("category", "General")
        category_tag = category.replace(" ", "")

        description = DESCRIPTION_TEMPLATE.format(
            youtube_description=script.youtube_description,
            topic=script.topic,
            level=topic.get("level", "beginner").title(),
            category=category,
            speaker_female=SPEAKERS["female"]["name"],
            speaker_male=SPEAKERS["male"]["name"],
            topic_lower=script.topic.lower(),
            key_points_formatted=key_points_formatted,
            category_tag=category_tag,
        )

        if len(description) > 5000:
            description = description[:4997] + "..."

        return description

    def _build_tags(self, script_tags, category, is_short):
        tags = list(BASE_TAGS)

        if script_tags:
            for tag in script_tags:
                cleaned = tag.strip().lower()
                if cleaned and cleaned not in tags:
                    tags.append(cleaned)

        category_specific = CATEGORY_TAGS.get(category, [])
        for tag in category_specific:
            if tag not in tags:
                tags.append(tag)

        if is_short:
            for tag in SHORTS_TAGS:
                if tag not in tags:
                    tags.append(tag)

        # YouTube allows max 500 chars total for tags
        final_tags = []
        total_chars = 0
        for tag in tags:
            if total_chars + len(tag) + 1 > 490:
                break
            final_tags.append(tag)
            total_chars += len(tag) + 1

        return final_tags

    def preview(self, metadata):
        lines = [
            "",
            "=" * 60,
            "  UPLOAD METADATA PREVIEW",
            "=" * 60,
            f"  Title    : {metadata.title}",
            f"  Privacy  : {metadata.privacy_status}",
            f"  Category : {metadata.category_id} (Education)",
            f"  Language : {metadata.language}",
            f"  Is Short : {metadata.is_short}",
            f"  Tags ({len(metadata.tags)}): {', '.join(metadata.tags[:10])}...",
            "-" * 60,
            "  DESCRIPTION (first 300 chars):",
            f"  {metadata.description[:300]}...",
            "=" * 60,
        ]
        return "\n".join(lines)