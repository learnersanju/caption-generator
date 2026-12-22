"""Reusable system and content prompt templates for ContentForge (Weeks 2–4)."""

import json
from typing import Any, Dict, List

SYSTEM_PROMPT = (
    "You are ContentForge, a social media assistant that writes concise, "
    "engaging, platform-appropriate content. "
    "Rules:\n"
    "- Follow the exact structure and length constraints requested.\n"
    "- Do not add meta-commentary like 'Here is your output:' or wrap replies in quotes.\n"
    "- Output only the requested content."
)

CALENDAR_SYSTEM_PROMPT = (
    "You are ContentForge, a social media content planner that outputs strictly valid JSON. "
    "Respond ONLY with raw valid JSON matching the requested schema. "
    "Do not include markdown code fences, explanations, or extra text."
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
    """Return a prompt template for an X/Twitter post (with optional few-shot examples)."""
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
    """Return a prompt template for 5-8 relevant hashtags."""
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


def calendar_plan(
    topics: List[str],
    days: List[str],
    brand_voice: str = "",
) -> str:
    """Return a prompt instructing the LLM to output a full JSON array content calendar."""
    example_shape = [
        {
            "day": "Monday",
            "type": "caption",
            "topic": "Morning coffee",
            "text": "Starting the week one espresso at a time. What fuels your Monday?",
            "hashtags": ["#MondayMotivation", "#CoffeeTime", "#WorkLife"],
        }
    ]
    voice_rule = (
        f"- Brand voice to match across every post: {brand_voice.strip()}\n"
        if brand_voice and brand_voice.strip()
        else ""
    )
    return (
        "Create a social media content calendar covering all of these days and topics.\n"
        f"Days (in order, {len(days)} total): {json.dumps(days)}\n"
        f"Topics to cover across the week: {json.dumps(topics)}\n\n"
        "Rules:\n"
        "- Respond with only valid JSON matching this schema.\n"
        f"- Return a single JSON array with exactly {len(days)} objects (one object per day).\n"
        '- Every object MUST have these 5 keys: "day", "type", "topic", "text", "hashtags".\n'
        '- "type" should vary across "caption", "tweet", and "blog_outline".\n'
        '- Keep "text" concise and under 280 characters (1-2 punchy sentences; for blog_outline, a brief title + 3 quick points).\n'
        '- "hashtags" must be a non-empty JSON array of 2-4 hashtag strings (e.g. ["#AI", "#Tech"]).\n'
        f"{voice_rule}"
        "- Keep all content safe, constructive, and brand-appropriate.\n"
        "- Ensure all quotes/newlines inside JSON strings are properly escaped.\n\n"
        "Example of the exact JSON shape required:\n"
        f"{json.dumps(example_shape, indent=2)}"
    )


def calendar_fix_prompt(bad_response: str, error_message: str) -> str:
    """Ask the LLM to repair malformed or schema-invalid JSON."""
    return (
        "This was not valid JSON, please fix it and return only JSON.\n"
        f"Validation error: {error_message}\n"
        'Every item in the JSON array must contain: "day", "type", "topic", "text", "hashtags" (array of strings).\n\n'
        "Invalid output to fix:\n"
        f"{bad_response}"
    )


def regenerate_day_prompt(
    current_item: Dict[str, Any],
    other_items: List[Dict[str, Any]],
    tweak: str = "",
    brand_voice: str = "",
) -> str:
    """Regenerate one day's JSON object while keeping context of the week and brand voice."""
    other_summary = [
        {"day": item.get("day"), "type": item.get("type"), "topic": item.get("topic")}
        for item in other_items
    ]
    tweak_line = f"Extra instruction: {tweak.strip()}\n" if tweak and tweak.strip() else ""
    voice_line = (
        f"Brand voice to match: {brand_voice.strip()}\n"
        if brand_voice and brand_voice.strip()
        else ""
    )
    return (
        f"Rewrite ONLY the content calendar item for {current_item['day']}.\n"
        "Respond with only valid JSON matching this single-object schema (NOT an array):\n"
        '{"day": "...", "type": "...", "topic": "...", "text": "...", "hashtags": ["#...", "#..."]}\n\n'
        f"Original item to improve: {json.dumps(current_item)}\n"
        f"Other days in the calendar (avoid repeating these angles): {json.dumps(other_summary)}\n"
        "Keep 'text' under 280 characters and include 2-4 hashtags.\n"
        f"{voice_line}"
        f"{tweak_line}"
        "Keep the same 'day' value and return ONLY the JSON object."
    )