"""ContentForge CLI — Week 2: Prompt Templates, History & Regeneration."""

import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

import prompts
from history import ContentHistory

BASE_DIR = Path(__file__).resolve().parent
load_dotenv()
load_dotenv(BASE_DIR / ".env")

NON_CHAT_KEYWORDS = ("whisper", "tts", "orpheus", "playai", "guard", "embed")
PREFERRED_MODELS = (
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3-32b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
)

ACTIVE_MODEL: Optional[str] = os.getenv("GROQ_MODEL") or None


def get_client() -> Groq:
    """Create a Groq client using API_KEY (or GROQ_API_KEY) from .env."""
    api_key = os.getenv("API_KEY") or os.getenv("GROQ_API_KEY")
    if not api_key or api_key.strip() in {"", "your_groq_api_key_here"}:
        raise ValueError(
            "Missing API key! Set API_KEY=... in your .env file and run from this folder."
        )
    return Groq(api_key=api_key.strip(), timeout=20.0)


def pick_available_chat_model(client: Groq) -> Optional[str]:
    """Query Groq for an active text-chat model available to this API key."""
    models_resp = client.models.list()
    available = [
        m.id
        for m in models_resp.data
        if getattr(m, "active", True)
        and not any(bad in m.id.lower() for bad in NON_CHAT_KEYWORDS)
    ]
    if not available:
        return None
    for preferred in PREFERRED_MODELS:
        if preferred in available:
            return preferred
    return available[0]


def call_llm(user_prompt: str, max_tokens: int = 700) -> Optional[str]:
    """Send a prompt using ContentForge's system prompt, with safe error handling."""
    global ACTIVE_MODEL

    try:
        client = get_client()
        if not ACTIVE_MODEL:
            ACTIVE_MODEL = pick_available_chat_model(client)
            if not ACTIVE_MODEL:
                print("No active chat models found for your API key.")
                return None

        try:
            response = client.chat.completions.create(
                model=ACTIVE_MODEL,
                messages=[
                    {"role": "system", "content": prompts.SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.75,
                max_tokens=max_tokens,
            )
        except APIError as err:
            if getattr(err, "status_code", None) == 404:
                fallback = pick_available_chat_model(client)
                if fallback and fallback != ACTIVE_MODEL:
                    print(f"Model '{ACTIVE_MODEL}' unavailable; switching to '{fallback}'.")
                    ACTIVE_MODEL = fallback
                    response = client.chat.completions.create(
                        model=ACTIVE_MODEL,
                        messages=[
                            {"role": "system", "content": prompts.SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=0.75,
                        max_tokens=max_tokens,
                    )
                else:
                    raise
            else:
                raise

        reply = response.choices[0].message.content
        if not reply or not reply.strip():
            print("The model returned an empty response. Please try again.")
            return None
        return reply.strip()

    except ValueError as err:
        print(f"Configuration error: {err}")
    except AuthenticationError:
        print("Authentication failed: check API_KEY in your .env file.")
    except RateLimitError:
        print("Free-tier rate limit reached! Wait a few seconds and try again.")
    except APIConnectionError:
        print("Network error: couldn't reach Groq. Check your internet connection.")
    except APIError as err:
        status = getattr(err, "status_code", "unknown")
        print(f"API error (status {status}): {err}")
    except Exception as err:
        print(f"Unexpected error: {err}")

    return None


def prompt_non_empty(label: str) -> Optional[str]:
    """Ask for non-empty input; return None if user cancels or enters empty text."""
    value = input(label).strip()
    if not value:
        print("Topic can't be empty. Please try again.")
        return None
    return value


def generate_and_store(
    history: ContentHistory,
    content_type: str,
    topic: str,
    user_prompt: str,
    append_hashtags: bool = False,
    cached_hashtags: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Run generation, optionally append hashtags, print output, and save to history."""
    print(f"\nGenerating {content_type} for '{topic}'...")
    output = call_llm(user_prompt)
    if not output:
        return None

    hashtags = cached_hashtags
    if append_hashtags:
        if not hashtags:
            time.sleep(0.5)
            hashtags = call_llm(prompts.hashtag_suggestions(topic), max_tokens=120)
        if hashtags:
            output = f"{output}\n\nHashtags: {hashtags}"

    print("\n" + "-" * 60)
    print(output)
    print("-" * 60)

    history.add(content_type=content_type, topic=topic, output=output)
    return {
        "type": content_type,
        "topic": topic,
        "prompt": user_prompt,
        "append_hashtags": append_hashtags,
        "hashtags": hashtags,
    }


def display_history(history: ContentHistory) -> None:
    """Print recent generations stored in ContentHistory."""
    entries = history.recent(limit=10)
    if not entries:
        print("\nHistory is empty—generate a caption, tweet, or blog outline first!")
        return

    print(f"\n=== ContentForge History (showing last {len(entries)} of {len(history.entries)}) ===")
    for idx, item in enumerate(entries, start=1):
        print(f"\n[{idx}] {item['timestamp']} | {item['type'].upper()} | Topic: {item['topic']}")
        print(item["output"])
        print("-" * 60)


def handle_regenerate(history: ContentHistory, last_request: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Rerun the last prompt with a user-selected adjustment instruction."""
    if not last_request:
        print("Nothing to regenerate yet! Generate a caption, tweet, or blog outline first.")
        return last_request

    print(f"\nLast request: {last_request['type']} about '{last_request['topic']}'")
    print("Quick tweaks: [1] Make it shorter  [2] More energetic  [3] Simpler wording")
    tweak_choice = input("Pick 1-3 or type your own tweak [Enter = Make it shorter]: ").strip()

    preset_tweaks = {
        "": "Make it noticeably shorter and punchier.",
        "1": "Make it noticeably shorter and punchier.",
        "2": "Make it more energetic, vivid, and engaging.",
        "3": "Use simpler, everyday language with zero jargon.",
    }
    tweak = preset_tweaks.get(tweak_choice, tweak_choice)

    tweaked_prompt = prompts.with_tweak(last_request["prompt"], tweak)
    updated = generate_and_store(
        history=history,
        content_type=f"{last_request['type']} (regenerated)",
        topic=last_request["topic"],
        user_prompt=tweaked_prompt,
        append_hashtags=last_request["append_hashtags"],
        cached_hashtags=last_request.get("hashtags"),
    )
    return updated or last_request


def main() -> None:
    history = ContentHistory(filepath=str(BASE_DIR / "history.json"))
    last_request: Optional[Dict[str, Any]] = None

    print("=" * 60)
    print("  ContentForge CLI — Multi-Format AI Content Studio (Week 2)")
    if history.entries:
        print(f"  Loaded {len(history.entries)} saved item(s) from history.json.")
    print("=" * 60)

    try:
        while True:
            print("\nMenu:")
            print("  1) Caption (+ auto hashtags)")
            print("  2) Tweet (few-shot vs zero-shot)")
            print("  3) Blog outline")
            print("  4) View history")
            print("  5) Quit")
            if last_request:
                print(f"  R) Regenerate last ({last_request['type']}: '{last_request['topic']}')")

            choice = input("\nSelect an option: ").strip().lower()

            if choice in {"5", "quit", "q"}:
                break

            elif choice == "1":
                topic = prompt_non_empty("Enter topic: ")
                if not topic:
                    continue
                tone_in = input(
                    f"Choose tone {list(prompts.VALID_TONES)} [Enter = upbeat]: "
                ).strip().lower()
                tone = tone_in if tone_in in prompts.VALID_TONES else "upbeat"
                if tone_in and tone_in not in prompts.VALID_TONES:
                    print(f"Unknown tone '{tone_in}', using 'upbeat'.")

                prompt_text = prompts.caption(topic, tone)
                result = generate_and_store(
                    history, "caption", topic, prompt_text, append_hashtags=True
                )
                if result:
                    last_request = result

            elif choice == "2":
                topic = prompt_non_empty("Enter topic: ")
                if not topic:
                    continue
                fs_in = input("Use few-shot examples? [Y/n]: ").strip().lower()
                use_few_shot = fs_in not in {"n", "no"}
                label = "tweet (few-shot)" if use_few_shot else "tweet (no examples)"

                prompt_text = prompts.tweet(topic, use_few_shot=use_few_shot)
                result = generate_and_store(history, label, topic, prompt_text)
                if result:
                    last_request = result

            elif choice == "3":
                topic = prompt_non_empty("Enter topic: ")
                if not topic:
                    continue
                prompt_text = prompts.blog_outline(topic)
                result = generate_and_store(history, "blog_outline", topic, prompt_text)
                if result:
                    last_request = result

            elif choice == "4":
                display_history(history)

            elif choice in {"r", "regenerate"}:
                last_request = handle_regenerate(history, last_request)

            else:
                print("Invalid option—please choose 1, 2, 3, 4, 5, or R.")

            time.sleep(0.5)

    except (EOFError, KeyboardInterrupt):
        print("\nInterrupted—saving history before exit...")
    finally:
        history.save()
        print(f"Saved {len(history.entries)} item(s) to history.json. Goodbye!")


if __name__ == "__main__":
    main()