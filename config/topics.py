TOPIC_QUEUE = [
    {
        "id": 1,
        "category": "Greetings",
        "topic": "How to Greet Someone Formally and Informally",
        "key_points": [
            "Formal: Good morning, Good afternoon",
            "Informal: Hey, What's up, Hi there",
            "When to use each",
            "Common mistakes",
        ],
        "level": "beginner",
        "video_type": "short",
    },
    {
        "id": 2,
        "category": "Grammar",
        "topic": "Understanding Tenses - Past, Present, Future",
        "key_points": [
            "Simple present vs present continuous",
            "When to use past tense",
            "Future with will vs going to",
            "Real-life examples",
        ],
        "level": "beginner",
        "video_type": "regular",
    },
    {
        "id": 3,
        "category": "Business English",
        "topic": "How to Behave and Speak in Office Meetings",
        "key_points": [
            "Starting a meeting",
            "Agreeing and disagreeing politely",
            "Asking questions",
            "Ending a meeting professionally",
        ],
        "level": "intermediate",
        "video_type": "regular",
    },
    {
        "id": 4,
        "category": "Grammar",
        "topic": "When to Use Could, Would, and Should",
        "key_points": [
            "Could for ability and possibility",
            "Would for hypothetical situations",
            "Should for advice",
            "Common confusion between them",
        ],
        "level": "intermediate",
        "video_type": "long",
    },
    {
        "id": 5,
        "category": "Daily Conversation",
        "topic": "Ordering Food at a Restaurant",
        "key_points": [
            "How to call a waiter",
            "Asking about the menu",
            "Making special requests",
            "Asking for the bill",
        ],
        "level": "beginner",
        "video_type": "short",
    },
    {
        "id": 6,
        "category": "Pronunciation",
        "topic": "Words That Sound Similar but Mean Different Things",
        "key_points": [
            "Their vs There vs They're",
            "Your vs You're",
            "Accept vs Except",
            "How to remember the difference",
        ],
        "level": "beginner",
        "video_type": "regular",
    },
    {
        "id": 7,
        "category": "Daily Conversation",
        "topic": "How to Introduce Yourself Confidently",
        "key_points": [
            "In a job interview",
            "At a social party",
            "In a classroom",
            "Online meeting",
        ],
        "level": "beginner",
        "video_type": "short",
    },
    {
        "id": 8,
        "category": "Phrases",
        "topic": "10 Phrases Native Speakers Use Every Day",
        "key_points": [
            "That makes sense",
            "I'm looking forward to it",
            "Let me get back to you",
            "No worries",
            "By the way",
        ],
        "level": "intermediate",
        "video_type": "long",
    },
]


def get_next_topic(topic_id=None):
    if topic_id is not None:
        for topic in TOPIC_QUEUE:
            if topic["id"] == topic_id:
                return topic
        raise ValueError(f"Topic ID {topic_id} not found in queue")
    return TOPIC_QUEUE[0]


def get_all_topics():
    return TOPIC_QUEUE