"""Reusable system and content prompt templates for ContentForge."""

SYSTEM_PROMPT = (
    "You are ContentForge, a social media assistant that writes concise, "
    "engaging, platform-appropriate content. "
    "Rules:\n"
    "- Follow the exact structure and length constraints requested.\n"
    "- Do not add meta-commentary like 'Here is your output:' or wrap replies in quotes.\n"
    "- Output only the requested content."
)

TONE_INSTRUCTIONS = {
    "upbeat": "short, upbeat, energetic, and enthusiastic",
    "funny": "short, witty, humorous, and playful without being cheesy",
    "professional": "short, polished, insightful, and brand/LinkedIn-friendly",
    "casual": "short, relaxed, conversational, and relatable like texting a friend",
}
VALID_TONES = tuple(TONE_INSTRUCTIONS.keys())


def caption(topic: str, tone: str = "upbeat") -> str:
    """Return a prompt template for 3 varied social media captions."""
    tone_desc = TONE_INSTRUCTIONS.get(tone.strip().lower(), TONE_INSTRUCTIONS["upbeat"])
    return (
        f"Write 3 distinct Instagram/social media caption options about: {topic}\n"
        f"Tone: {tone_desc}\n"
        "Rules:\n"
        "- Make each option genuinely different in angle: "
        "(1) punchy one-liner, (2) relatable observation, (3) engaging question or CTA.\n"
        "- Keep each caption 1-2 sentences with at most 1-2 fitting emojis.\n"
        "- Do NOT include hashtags (hashtags will be appended separately).\n"
        "Format:\n"
        "1. <caption 1>\n"
        "2. <caption 2>\n"
        "3. <caption 3>"
    )


def tweet(topic: str, use_few_shot: bool = True) -> str:
    """
    Return a prompt template for an X/Twitter post.
    Includes 2 few-shot examples by default to lock length and style;
    pass use_few_shot=False to compare zero-shot vs few-shot consistency.
    """
    if not use_few_shot:
        return f"Write a short tweet about {topic}."

    return (
        "Write a single X/Twitter post about the given topic.\n"
        "Rules: Under 240 characters, crisp hook, concrete takeaway, max 1-2 hashtags, "
        "no surrounding quotation marks.\n\n"
        "Example 1:\n"
        "Topic: Morning coffee\n"
        "Tweet: My brain doesn't boot up until the first espresso hits. Everything before 9 AM is just buffering. ☕ #MorningRoutine #CoffeeTime\n\n"
        "Example 2:\n"
        "Topic: Learning Git for the first time\n"
        "Tweet: Adding .env to .gitignore BEFORE your first git add saves you from the longest Friday night of your internship. Always run git status twice. 🚀 #DevTips #Git\n\n"
        f"Topic: {topic}\n"
        "Tweet:"
    )


def blog_outline(topic: str) -> str:
    """Return a prompt template for a blog title and 5 numbered sections."""
    return (
        f"Create a structured blog post outline about: {topic}\n"
        "Requirements:\n"
        "- 1 compelling blog title\n"
        "- Exactly 5 numbered section headings (4-6 range)\n"
        "- Exactly one concise one-line description under each heading\n\n"
        "Follow this exact format:\n"
        "Title: <Blog Title>\n\n"
        "1. <Section Heading>\n"
        "   - <One-line description of what this section covers>\n"
        "2. <Section Heading>\n"
        "   - <One-line description>\n"
        "3. <Section Heading>\n"
        "   - <One-line description>\n"
        "4. <Section Heading>\n"
        "   - <One-line description>\n"
        "5. <Section Heading>\n"
        "   - <One-line description>"
    )


def hashtag_suggestions(topic: str) -> str:
    """Stretch goal: return a prompt template for 5-8 relevant hashtags."""
    return (
        f"Suggest 6 relevant social media hashtags for the topic: {topic}\n"
        "Rules:\n"
        "- Return between 5 and 8 hashtags.\n"
        "- Mix broad discovery tags and specific niche tags.\n"
        "- Output ONLY the hashtags on a single line separated by spaces "
        "(example: #Tech #Learning #BuildInPublic)."
    )


def with_tweak(base_prompt: str, tweak: str) -> str:
    """Append a regeneration instruction to an existing prompt."""
    return (
        f"{base_prompt}\n\n"
        f"Important adjustment for this new version: {tweak}\n"
        "Keep the exact same output format."
    )