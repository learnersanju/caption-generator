"""Simple, explainable word-boundary guardrails for ContentForge inputs and outputs."""

import re
from typing import Any, Dict, List, Sequence, Tuple

BANNED_WORDS = (
    "scam",
    "spam",
    "fraud",
    "phishing",
    "malware",
    "clickbait",
    "hate",
    "violence",
    "kill",
    "weapon",
    "gambling",
    "nsfw",
    "crypto scheme",
    "get rich quick",
    "guaranteed profit",
    "fake followers",
)

_PATTERNS = [
    (word, re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE))
    for word in BANNED_WORDS
]


def find_banned_words(text: str) -> List[str]:
    """Return sorted unique banned words/phrases matched as whole words in text."""
    if not text:
        return []
    matches = [word for word, pattern in _PATTERNS if pattern.search(text)]
    return sorted(set(matches))


def check_topics(topics: Sequence[str]) -> Tuple[bool, List[str]]:
    """
    Validate a list of input topics before calling the LLM.
    Returns (is_safe, matched_banned_words).
    """
    all_matches: List[str] = []
    for topic in topics:
        all_matches.extend(find_banned_words(str(topic)))
    unique = sorted(set(all_matches))
    return (len(unique) == 0, unique)


def scan_item(item: Dict[str, Any]) -> List[str]:
    """Scan a single generated calendar item (topic, text, hashtags) for banned words."""
    combined_parts = [
        str(item.get("topic", "")),
        str(item.get("text", "")),
        " ".join(str(tag) for tag in item.get("hashtags", [])),
    ]
    return find_banned_words(" ".join(combined_parts))


def scan_calendar_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return a list of flagged day summaries for any item matching BANNED_WORDS."""
    flagged: List[Dict[str, Any]] = []
    for idx, item in enumerate(items):
        matches = scan_item(item)
        if matches:
            flagged.append(
                {
                    "index": idx,
                    "day": str(item.get("day", f"Item {idx + 1}")),
                    "matches": matches,
                }
            )
    return flagged