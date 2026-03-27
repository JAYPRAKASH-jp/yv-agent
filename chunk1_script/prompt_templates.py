from config.settings import SPEAKERS, TARGET_AUDIENCE, VIDEO_TYPE_PROFILES


def get_dialogue_prompt(topic):
    video_type = topic.get("video_type", "short")
    profile = VIDEO_TYPE_PROFILES.get(video_type, VIDEO_TYPE_PROFILES["short"])

    if video_type == "short":
        return _build_short_prompt(topic, profile)
    elif video_type == "regular":
        return _build_regular_prompt(topic, profile)
    elif video_type == "long":
        return _build_long_prompt(topic, profile)

    return _build_short_prompt(topic, profile)


# ──────────────────────────────────────────
# SHORT (< 1 min, 10-18 lines)
# ──────────────────────────────────────────

def _build_short_prompt(topic, profile):
    female = SPEAKERS["female"]
    male = SPEAKERS["male"]
    key_points_str = "\n".join(f"  - {p}" for p in topic["key_points"])

    prompt = (
        "You are a professional script writer for an English learning YouTube Shorts channel.\n"
        "\n"
        "Write a SHORT, focused, engaging podcast-style dialogue between two speakers.\n"
        "\n"
        f"SPEAKER 1: {female['name']} — {female['role']} ({female['personality']})\n"
        f"SPEAKER 2: {male['name']} — {male['role']} ({male['personality']})\n"
        "\n"
        f"TOPIC: {topic['topic']}\n"
        f"CATEGORY: {topic['category']}\n"
        f"LEVEL: {topic['level']}\n"
        f"TARGET AUDIENCE: {TARGET_AUDIENCE}\n"
        f"VIDEO TYPE: YouTube Short (under 60 seconds)\n"
        "\n"
        f"KEY POINTS TO COVER:\n{key_points_str}\n"
        "\n"
        "RULES:\n"
        f"1. Write exactly {profile['min_lines']} to {profile['max_lines']} dialogue lines\n"
        "2. Keep it quick, punchy, and focused\n"
        "3. Start with a one-line greeting and jump into the topic\n"
        "4. End with a quick tip or encouragement\n"
        f"5. Use simple clear English for {topic['level']} learners\n"
        "6. Include 2-3 practical example sentences\n"
        "7. Keep each line under 25 words\n"
        "8. No long introductions or outros\n"
        "\n"
        + _json_format_instruction(topic, female, male)
    )
    return prompt


# ──────────────────────────────────────────
# REGULAR (5-7 min, 45-70 lines)
# ──────────────────────────────────────────

def _build_regular_prompt(topic, profile):
    female = SPEAKERS["female"]
    male = SPEAKERS["male"]
    key_points_str = "\n".join(f"  - {p}" for p in topic["key_points"])

    prompt = (
        "You are a professional script writer for an English learning YouTube channel.\n"
        "\n"
        "Write a 5-7 minute podcast-style dialogue between two speakers.\n"
        "This is a REGULAR length educational video for English learners.\n"
        "\n"
        f"SPEAKER 1: {female['name']} — {female['role']} ({female['personality']})\n"
        f"SPEAKER 2: {male['name']} — {male['role']} ({male['personality']})\n"
        "\n"
        f"TOPIC: {topic['topic']}\n"
        f"CATEGORY: {topic['category']}\n"
        f"LEVEL: {topic['level']}\n"
        f"TARGET AUDIENCE: {TARGET_AUDIENCE}\n"
        f"VIDEO TYPE: Regular YouTube Video (5-7 minutes)\n"
        "\n"
        f"KEY POINTS TO COVER:\n{key_points_str}\n"
        "\n"
        "THE SCRIPT MUST FOLLOW THIS STRUCTURE:\n"
        "\n"
        "SECTION 1 — WELCOME (3-4 lines):\n"
        f"- {female['name']} warmly welcomes learners to the channel\n"
        f"- {male['name']} greets the audience enthusiastically\n"
        "- Mention what they will learn today\n"
        "- Encourage new viewers to subscribe and turn on notifications\n"
        "\n"
        "SECTION 2 — INTRODUCTION TO TOPIC (5-7 lines):\n"
        "- Explain why this topic matters\n"
        f"- {male['name']} shares a relatable situation where learners struggle\n"
        f"- {female['name']} promises to make it easy and clear\n"
        "\n"
        "SECTION 3 — CORE TEACHING (15-20 lines):\n"
        "- Cover each key point one by one\n"
        "- Give 2-3 real-life example sentences per point\n"
        f"- {male['name']} asks questions that a typical learner would ask\n"
        f"- {female['name']} explains with patience and clarity\n"
        "- Share personal experiences and stories related to the topic\n"
        "- Mention common mistakes and how to avoid them\n"
        "\n"
        "SECTION 4 — PRACTICE TOGETHER (8-12 lines):\n"
        f"- {female['name']} and {male['name']} do a role-play or practice exercise\n"
        "- Create a realistic conversation scenario\n"
        "- Pause for the learner to try (say 'Now you try!' or 'Repeat after me')\n"
        "- Give both correct and incorrect examples\n"
        "\n"
        "SECTION 5 — EXPERIENCE SHARING (5-8 lines):\n"
        f"- {male['name']} shares a funny or interesting personal experience about this topic\n"
        f"- {female['name']} shares a teaching moment or student story\n"
        "- Make it relatable and memorable\n"
        "\n"
        "SECTION 6 — QUICK REVIEW (3-5 lines):\n"
        "- Summarize the key points briefly\n"
        "- Give one golden rule or tip to remember\n"
        "\n"
        "SECTION 7 — OUTRO (3-4 lines):\n"
        f"- {female['name']} thanks the learners for watching\n"
        f"- {male['name']} says something encouraging like 'You're doing great!'\n"
        "- Ask viewers to leave a comment with their practice sentence\n"
        "- Remind to like, subscribe, share, and hit the notification bell\n"
        "- Warmly say goodbye\n"
        "\n"
        "RULES:\n"
        f"1. Write exactly {profile['min_lines']} to {profile['max_lines']} dialogue lines total\n"
        f"2. Use simple clear English for {topic['level']} learners\n"
        "3. Keep each line under 30 words for clear subtitles\n"
        "4. Make it sound like a real conversation, not a lecture\n"
        "5. Be warm, encouraging, and positive throughout\n"
        "6. Include humor where appropriate\n"
        "7. Use transition phrases like 'Great question!', 'Exactly!', 'Let me give you an example'\n"
        "\n"
        + _json_format_instruction(topic, female, male)
    )
    return prompt


# ──────────────────────────────────────────
# LONG (15-20 min, 120-180 lines)
# ──────────────────────────────────────────

def _build_long_prompt(topic, profile):
    female = SPEAKERS["female"]
    male = SPEAKERS["male"]
    key_points_str = "\n".join(f"  - {p}" for p in topic["key_points"])

    prompt = (
        "You are a professional script writer for an English learning YouTube channel.\n"
        "\n"
        "Write a 15-20 minute COMPREHENSIVE podcast-style dialogue between two speakers.\n"
        "This is a LONG, in-depth educational video — like a full mini-lesson.\n"
        "\n"
        f"SPEAKER 1: {female['name']} — {female['role']} ({female['personality']})\n"
        f"SPEAKER 2: {male['name']} — {male['role']} ({male['personality']})\n"
        "\n"
        f"TOPIC: {topic['topic']}\n"
        f"CATEGORY: {topic['category']}\n"
        f"LEVEL: {topic['level']}\n"
        f"TARGET AUDIENCE: {TARGET_AUDIENCE}\n"
        f"VIDEO TYPE: Long YouTube Video (15-20 minutes)\n"
        "\n"
        f"KEY POINTS TO COVER:\n{key_points_str}\n"
        "\n"
        "THE SCRIPT MUST FOLLOW THIS DETAILED STRUCTURE:\n"
        "\n"
        "SECTION 1 — WARM WELCOME (5-7 lines):\n"
        f"- {female['name']} warmly welcomes learners: 'Hello wonderful learners! Welcome back to {female['name']} and {male['name']}'s English Practice!'\n"
        f"- {male['name']} greets enthusiastically and asks how everyone is doing\n"
        "- Mention this is a comprehensive deep-dive lesson\n"
        "- Tell new viewers to subscribe and hit the bell for daily lessons\n"
        "- Preview what they will learn in this episode\n"
        "\n"
        "SECTION 2 — WHY THIS MATTERS (8-10 lines):\n"
        "- Explain why this topic is important for English learners\n"
        f"- {male['name']} shares a relatable story about struggling with this topic\n"
        f"- {female['name']} validates the struggle and promises to make it crystal clear\n"
        "- Mention real-world situations where this knowledge is needed\n"
        "- Set expectations for the lesson\n"
        "\n"
        "SECTION 3 — CORE TEACHING PART 1 (20-25 lines):\n"
        "- Cover the first half of key points in depth\n"
        "- Give 3-4 real-life example sentences per point\n"
        "- Compare correct vs incorrect usage\n"
        f"- {male['name']} asks thoughtful questions like a curious student\n"
        f"- {female['name']} explains with multiple examples and analogies\n"
        "- Use phrases like 'Here is a trick to remember this...'\n"
        "- Share memory tips and shortcuts\n"
        "\n"
        "SECTION 4 — PRACTICE ROUND 1 (10-12 lines):\n"
        "- Do a guided practice exercise together\n"
        "- Create a realistic conversation scenario\n"
        f"- {female['name']} says 'Let's practice! I will say a situation, and you try to respond'\n"
        "- Give the learner time: 'Pause the video and try!'\n"
        "- Then reveal the correct answer\n"
        "- Celebrate: 'Great job if you got it right!'\n"
        "\n"
        "SECTION 5 — CORE TEACHING PART 2 (20-25 lines):\n"
        "- Cover the remaining key points in depth\n"
        "- Build on what was taught in Part 1\n"
        "- Show how concepts connect together\n"
        "- Give advanced examples for intermediate learners\n"
        "- Discuss common mistakes and how to fix them\n"
        "- Use comparisons: 'Many learners confuse X with Y. Here is the difference...'\n"
        "\n"
        "SECTION 6 — PRACTICE ROUND 2 (10-12 lines):\n"
        "- More challenging practice exercises\n"
        f"- {male['name']} and {female['name']} do a full role-play scenario\n"
        "- Create a mini conversation (like at a restaurant, office, or airport)\n"
        "- Encourage learner to speak along\n"
        "- Give variations: formal vs informal versions\n"
        "\n"
        "SECTION 7 — EXPERIENCE AND STORIES (12-15 lines):\n"
        f"- {male['name']} shares a funny personal experience related to this topic\n"
        f"- {female['name']} shares a memorable moment from teaching\n"
        "- Tell a story about a student who improved using these tips\n"
        "- Share cultural insights about how native speakers use these phrases\n"
        "- Make the learner feel that making mistakes is normal and part of learning\n"
        "- Be vulnerable and relatable\n"
        "\n"
        "SECTION 8 — COMMON MISTAKES DEEP DIVE (8-10 lines):\n"
        "- List the top 3-5 mistakes learners make with this topic\n"
        "- Show the wrong way, then the right way\n"
        f"- {male['name']} intentionally says it wrong, {female['name']} gently corrects\n"
        "- Make it fun and memorable\n"
        "\n"
        "SECTION 9 — FULL REVIEW AND SUMMARY (8-10 lines):\n"
        "- Go through every key point one more time quickly\n"
        "- Create a 'cheat sheet' style summary\n"
        "- Give one golden rule to remember everything\n"
        f"- {female['name']}: 'If you remember nothing else, remember this...'\n"
        "\n"
        "SECTION 10 — HOMEWORK AND CHALLENGE (5-7 lines):\n"
        "- Give the learner a homework challenge\n"
        "- Example: 'Try using 3 of these phrases tomorrow'\n"
        "- Ask them to write their practice sentence in the comments\n"
        f"- {male['name']} shares what he will practice\n"
        "\n"
        "SECTION 11 — WARM OUTRO (5-7 lines):\n"
        f"- {female['name']} sincerely thanks every learner for their time\n"
        f"- {male['name']}: 'You are amazing for investing in yourself!'\n"
        "- Remind: 'Drop a comment, we read every single one!'\n"
        "- Ask to like, share with a friend who is learning English\n"
        "- Subscribe reminder: 'Subscribe and hit the bell so you never miss a lesson'\n"
        "- Warm goodbye: 'See you in the next lesson! Keep practicing!'\n"
        "\n"
        "RULES:\n"
        f"1. Write exactly {profile['min_lines']} to {profile['max_lines']} dialogue lines total\n"
        f"2. Use simple clear English for {topic['level']} learners\n"
        "3. Keep each line under 30 words for clear subtitles\n"
        "4. Make it sound like a real, warm conversation between friends\n"
        "5. Be encouraging, positive, and never condescending\n"
        "6. Include humor and light moments\n"
        "7. Use transition phrases naturally\n"
        "8. Alternate speakers frequently — no one speaks more than 3 lines in a row\n"
        "9. Include at least 15-20 example sentences throughout\n"
        "10. The tone should make learners feel supported and motivated\n"
        "\n"
        + _json_format_instruction(topic, female, male)
    )
    return prompt


# ──────────────────────────────────────────
# JSON Format (shared)
# ──────────────────────────────────────────

def _json_format_instruction(topic, female, male):
    return (
        "RESPOND ONLY WITH VALID JSON in this exact format:\n"
        "\n"
        "{\n"
        f'  "topic": "{topic["topic"]}",\n'
        f'  "category": "{topic["category"]}",\n'
        f'  "level": "{topic["level"]}",\n'
        '  "youtube_title": "a catchy YouTube title",\n'
        '  "youtube_description": "a 2-3 sentence YouTube description",\n'
        '  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],\n'
        '  "dialogue": [\n'
        "    {\n"
        f'      "speaker": "{female["name"]}",\n'
        '      "gender": "female",\n'
        '      "text": "dialogue line here",\n'
        '      "emotion": "cheerful"\n'
        "    },\n"
        "    {\n"
        f'      "speaker": "{male["name"]}",\n'
        '      "gender": "male",\n'
        '      "text": "dialogue line here",\n'
        '      "emotion": "curious"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "\n"
        "IMPORTANT:\n"
        "- Return ONLY the JSON object\n"
        "- No markdown code blocks\n"
        "- No extra explanation\n"
        "- Emotions can be: cheerful, curious, friendly, encouraging, "
        "thoughtful, excited, instructive, surprised, empathetic, warm, confident\n"
        "- JSON must be valid and parseable\n"
    )


def get_retry_prompt(previous_response, error_message):
    prompt = (
        "The previous response was not valid JSON.\n"
        "\n"
        f"ERROR: {error_message}\n"
        "\n"
        "PREVIOUS RESPONSE (first 500 chars):\n"
        f"{previous_response[:500]}\n"
        "\n"
        "Fix the JSON and return ONLY a valid JSON object with this structure:\n"
        "{\n"
        '  "topic": "string",\n'
        '  "category": "string",\n'
        '  "level": "string",\n'
        '  "youtube_title": "string",\n'
        '  "youtube_description": "string",\n'
        '  "tags": ["string"],\n'
        '  "dialogue": [\n'
        "    {\n"
        '      "speaker": "string",\n'
        '      "gender": "male or female",\n'
        '      "text": "string",\n'
        '      "emotion": "string"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "\n"
        "Return ONLY the JSON. No other text.\n"
    )
    return prompt