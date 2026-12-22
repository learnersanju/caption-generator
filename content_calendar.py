"""Structured JSON content calendar generation, validation, persistence, and table view."""

import json
import re
import textwrap
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

import guardrails
import prompts
from llm_client import BASE_DIR, call_llm

DEFAULT_CALENDAR_PATH = BASE_DIR / "calendar.json"
DEFAULT_DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]
REQUIRED_KEYS = ("day", "type", "topic", "text", "hashtags")


def _strip_code_fences(text: str) -> str:
    """Strip surrounding markdown code fences like ```json ... ``` if present."""
    cleaned = text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def _validate_item(item: Any, index_label: str) -> None:
    """Validate that a single calendar item has all required keys and proper types."""
    if not isinstance(item, dict):
        raise ValueError(f"{index_label} must be a JSON object, got {type(item).__name__}.")

    missing = [key for key in REQUIRED_KEYS if key not in item]
    if missing:
        raise ValueError(f"{index_label} is missing required key(s): {', '.join(missing)}.")

    for str_key in ("day", "type", "topic", "text"):
        val = item[str_key]
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"{index_label}['{str_key}'] must be a non-empty string.")

    hashtags = item["hashtags"]
    if not isinstance(hashtags, list) or not all(isinstance(tag, str) for tag in hashtags):
        raise ValueError(f"{index_label}['hashtags'] must be a list of strings.")


def parse_and_validate(
    response_text: str,
    expected_days: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Parse JSON from an LLM response and validate the calendar schema.
    Raises ValueError with a clear message if JSON or required keys are invalid.
    """
    if not isinstance(response_text, str) or not response_text.strip():
        raise ValueError("Response text is empty.")

    cleaned = _strip_code_fences(response_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as err:
        raise ValueError(f"Invalid JSON: {err}") from err

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Expected a non-empty JSON array of calendar objects.")

    for idx, item in enumerate(data):
        _validate_item(item, f"Item {idx + 1}")

    if expected_days is not None and len(data) != len(expected_days):
        raise ValueError(
            f"Expected {len(expected_days)} calendar items (one per day), got {len(data)}."
        )

    return data


def parse_and_validate_item(response_text: str, expected_day: Optional[str] = None) -> Dict[str, Any]:
    """Parse and validate a single JSON object (used for regenerate_day)."""
    if not isinstance(response_text, str) or not response_text.strip():
        raise ValueError("Response text is empty.")

    cleaned = _strip_code_fences(response_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as err:
        raise ValueError(f"Invalid JSON: {err}") from err

    if isinstance(data, list) and len(data) == 1:
        data = data[0]

    _validate_item(data, "Regenerated item")
    if expected_day:
        data["day"] = expected_day
    return data


def _default_llm_caller(user_prompt: str, system_prompt: str, max_tokens: int) -> Optional[str]:
    return call_llm(
        user_prompt=user_prompt,
        system_prompt=system_prompt,
        max_tokens=max_tokens,
        temperature=0.6,
    )


def generate_calendar(
    topics: Union[List[str], str],
    days: Optional[List[str]] = None,
    llm_fn: Optional[Callable[[str, str, int], Optional[str]]] = None,
    max_retries: int = 2,
    brand_voice: str = "",
) -> Optional[List[Dict[str, Any]]]:
    """
    Generate a multi-day content calendar as validated JSON objects.
    Enforces input guardrails and retries up to `max_retries` times on malformed JSON.
    """
    if isinstance(topics, str):
        clean_topics = [t.strip() for t in topics.split(",") if t.strip()]
    else:
        clean_topics = [str(t).strip() for t in topics if str(t).strip()]

    if not clean_topics:
        print("Oops! Please provide at least one topic for the calendar.")
        return None

    is_safe, blocked_words = guardrails.check_topics(clean_topics)
    if not is_safe:
        print(
            "Guardrail blocked generation: input topic(s) contain banned word(s): "
            f"{', '.join(blocked_words)}"
        )
        return None

    target_days = days if days else DEFAULT_DAYS
    caller = llm_fn or _default_llm_caller
    prompt = prompts.calendar_plan(clean_topics, target_days, brand_voice=brand_voice)

    last_error: Optional[Exception] = None
    last_raw = ""

    for attempt in range(1, max_retries + 2):
        if attempt == 1:
            raw_response = caller(prompt, prompts.CALENDAR_SYSTEM_PROMPT, 1400)
        else:
            print(
                f"Malformed/invalid JSON on attempt {attempt - 1} ({last_error}). "
                f"Retrying ({attempt - 1}/{max_retries})..."
            )
            time.sleep(0.8)
            fix_prompt = prompts.calendar_fix_prompt(last_raw, str(last_error))
            raw_response = caller(fix_prompt, prompts.CALENDAR_SYSTEM_PROMPT, 1400)

        if not raw_response:
            last_error = ValueError("Empty response from model.")
            last_raw = ""
            continue

        last_raw = raw_response
        try:
            items = parse_and_validate(raw_response, expected_days=target_days)
            flagged = guardrails.scan_calendar_items(items)
            if flagged:
                for entry in flagged:
                    print(
                        f"Guardrail flagged {entry['day']} for banned word(s): "
                        f"{', '.join(entry['matches'])}. Attempting clean rewrite..."
                    )
                    rewritten = regenerate_day(
                        day=entry["day"],
                        items=items,
                        tweak=(
                            "Rewrite safely using strictly constructive, brand-safe language. "
                            f"Do NOT use: {', '.join(entry['matches'])}."
                        ),
                        brand_voice=brand_voice,
                        llm_fn=llm_fn,
                        save_to_disk=False,
                    )
                    if rewritten:
                        items = rewritten
            return items
        except ValueError as err:
            last_error = err

    print(f"Could not generate valid calendar JSON after {max_retries + 1} attempts: {last_error}")
    return None


def save_calendar(
    items: List[Dict[str, Any]],
    filepath: Union[str, Path] = DEFAULT_CALENDAR_PATH,
) -> bool:
    """Save the structured content calendar to calendar.json."""
    path = Path(filepath)
    try:
        path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
        return True
    except OSError as err:
        print(f"Error saving calendar to {path.name}: {err}")
        return False


def load_calendar(
    filepath: Union[str, Path] = DEFAULT_CALENDAR_PATH,
) -> List[Dict[str, Any]]:
    """Load the saved content calendar from calendar.json into a list of dicts."""
    path = Path(filepath)
    if not path.exists():
        return []

    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            print(f"Warning: {path.name} does not contain a JSON array.")
            return []
        return [item for item in data if isinstance(item, dict)]
    except (json.JSONDecodeError, OSError) as err:
        print(f"Warning: couldn't read {path.name} ({err}).")
        return []


def regenerate_day(
    day: str,
    items: Optional[List[Dict[str, Any]]] = None,
    tweak: str = "",
    filepath: Union[str, Path] = DEFAULT_CALENDAR_PATH,
    llm_fn: Optional[Callable[[str, str, int], Optional[str]]] = None,
    max_retries: int = 2,
    brand_voice: str = "",
    save_to_disk: bool = True,
) -> Optional[List[Dict[str, Any]]]:
    """Redo a single day's item while keeping the rest of the calendar unchanged."""
    calendar_items = items if items is not None else load_calendar(filepath)
    if not calendar_items:
        print("No saved calendar found. Generate a calendar first.")
        return None

    query = day.strip().lower()
    if not query:
        print("Please enter a day name (e.g., Monday or Mon).")
        return None

    match_idx: Optional[int] = None
    for idx, item in enumerate(calendar_items):
        item_day = str(item.get("day", "")).lower()
        if item_day == query or item_day.startswith(query):
            match_idx = idx
            break

    if match_idx is None:
        available_days = ", ".join(str(item.get("day", "?")) for item in calendar_items)
        print(f"Day '{day}' not found. Available days: {available_days}")
        return None

    target_item = calendar_items[match_idx]
    other_items = [item for i, item in enumerate(calendar_items) if i != match_idx]
    caller = llm_fn or _default_llm_caller
    prompt = prompts.regenerate_day_prompt(
        target_item,
        other_items,
        tweak=tweak,
        brand_voice=brand_voice,
    )

    last_error: Optional[Exception] = None
    last_raw = ""

    for attempt in range(1, max_retries + 2):
        if attempt == 1:
            raw_response = caller(prompt, prompts.CALENDAR_SYSTEM_PROMPT, 450)
        else:
            print(f"Invalid JSON for {target_item['day']} ({last_error}). Retrying ({attempt - 1}/{max_retries})...")
            time.sleep(0.8)
            fix_prompt = (
                "This was not valid JSON for a single calendar object, please fix it and return only JSON.\n"
                f"Error: {last_error}\n\n{last_raw}"
            )
            raw_response = caller(fix_prompt, prompts.CALENDAR_SYSTEM_PROMPT, 450)

        if not raw_response:
            last_error = ValueError("Empty response from model.")
            last_raw = ""
            continue

        last_raw = raw_response
        try:
            new_item = parse_and_validate_item(raw_response, expected_day=target_item["day"])
            updated = list(calendar_items)
            updated[match_idx] = new_item
            if save_to_disk:
                save_calendar(updated, filepath=filepath)
            return updated
        except ValueError as err:
            last_error = err

    print(f"Failed to regenerate {target_item['day']} after {max_retries + 1} attempts: {last_error}")
    return None


def _wrap_cell(text: str, width: int) -> List[str]:
    lines: List[str] = []
    for para in str(text).splitlines() or [""]:
        wrapped = textwrap.wrap(para, width=width)
        lines.extend(wrapped if wrapped else [""])
    return lines or [""]


def display_calendar(items: List[Dict[str, Any]]) -> None:
    """Print the loaded calendar JSON in a readable terminal table."""
    if not items:
        print("\nNo calendar saved yet—use option 5 to generate your weekly calendar!")
        return

    border = "+------------+--------------+----------------------+------------------------------------------------+"
    print("\n=== ContentForge Weekly Content Calendar ===")
    print(border)
    print("| Day        | Type         | Topic                | Content & Hashtags                             |")
    print(border)

    for item in items:
        tags = " ".join(
            tag if str(tag).startswith("#") else f"#{tag}"
            for tag in item.get("hashtags", [])
        )
        content = str(item.get("text", "")).strip()
        if tags:
            content = f"{content}\n{tags}"

        day_lines = _wrap_cell(item.get("day", ""), 10)
        type_lines = _wrap_cell(item.get("type", ""), 12)
        topic_lines = _wrap_cell(item.get("topic", ""), 20)
        content_lines = _wrap_cell(content, 46)

        height = max(len(day_lines), len(type_lines), len(topic_lines), len(content_lines))
        for i in range(height):
            d = day_lines[i] if i < len(day_lines) else ""
            ty = type_lines[i] if i < len(type_lines) else ""
            to = topic_lines[i] if i < len(topic_lines) else ""
            co = content_lines[i] if i < len(content_lines) else ""
            print(f"| {d:<10} | {ty:<12} | {to:<20} | {co:<46} |")
        print(border)