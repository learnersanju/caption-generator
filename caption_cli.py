"""ContentForge CLI — Weeks 1-3: Templates, History, and Structured JSON Calendar."""

import time
from typing import Any, Dict, Optional

import content_calendar
import prompts
from history import ContentHistory
from llm_client import BASE_DIR, call_llm


def prompt_non_empty(label: str) -> Optional[str]:
    """Ask for non-empty input; return None if user leaves it blank."""
    value = input(label).strip()
    if not value:
        print("Input can't be empty. Please try again.")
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
    """Run single-item generation, optionally append hashtags, print output, and save to history."""
    print(f"\nGenerating {content_type} for '{topic}'...")
    output = call_llm(user_prompt=user_prompt, system_prompt=prompts.SYSTEM_PROMPT)
    if not output:
        return None

    hashtags = cached_hashtags
    if append_hashtags:
        if not hashtags:
            time.sleep(0.5)
            hashtags = call_llm(
                user_prompt=prompts.hashtag_suggestions(topic),
                system_prompt=prompts.SYSTEM_PROMPT,
                max_tokens=120,
            )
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


def handle_regenerate(
    history: ContentHistory,
    last_request: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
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


def handle_generate_calendar() -> None:
    """Prompt for topics, generate a 7-day JSON calendar with retry validation, and save."""
    print("\nEnter comma-separated topics for your week (or press Enter for sample topics):")
    raw_topics = input("Topics: ").strip()
    if not raw_topics:
        topics = [
            "Morning productivity routines",
            "Python tips for beginners",
            "Behind the scenes of an AI internship",
            "Weekend recharge ideas",
        ]
        print(f"Using sample topics: {topics}")
    else:
        topics = [t.strip() for t in raw_topics.split(",") if t.strip()]

    print("\nGenerating 7-day structured JSON calendar...")
    items = content_calendar.generate_calendar(topics, content_calendar.DEFAULT_DAYS)
    if not items:
        return

    if content_calendar.save_calendar(items):
        print(f"Saved {len(items)}-day calendar to calendar.json!")
    content_calendar.display_calendar(items)


def handle_view_calendar() -> None:
    """Load calendar.json and print it in a readable table."""
    items = content_calendar.load_calendar()
    content_calendar.display_calendar(items)


def handle_regenerate_day() -> None:
    """Stretch goal: regenerate one day in calendar.json while keeping others unchanged."""
    items = content_calendar.load_calendar()
    if not items:
        print("\nNo saved calendar found. Use option 5 to generate a calendar first!")
        return

    available = ", ".join(str(item.get("day", "")) for item in items)
    print(f"\nSaved calendar days: {available}")
    day = prompt_non_empty("Which day do you want to regenerate? (e.g. Wednesday): ")
    if not day:
        return

    tweak = input("Optional instruction (e.g. 'make it funny') [Enter = default]: ").strip()
    print(f"\nRegenerating {day}...")
    updated = content_calendar.regenerate_day(day=day, items=items, tweak=tweak)
    if updated:
        print("Updated calendar saved to calendar.json!")
        content_calendar.display_calendar(updated)


def main() -> None:
    history = ContentHistory(filepath=str(BASE_DIR / "history.json"))
    saved_calendar = content_calendar.load_calendar()
    last_request: Optional[Dict[str, Any]] = None

    print("=" * 64)
    print("  ContentForge CLI — AI Content & Weekly Calendar Studio (Week 3)")
    if history.entries:
        print(f"  Loaded {len(history.entries)} item(s) from history.json.")
    if saved_calendar:
        print(f"  Loaded {len(saved_calendar)}-day plan from calendar.json.")
    print("=" * 64)

    try:
        while True:
            print("\nMenu:")
            print("  1) Caption (+ auto hashtags)")
            print("  2) Tweet (few-shot vs zero-shot)")
            print("  3) Blog outline")
            print("  4) View history")
            print("  5) Generate 7-day content calendar ")
            print("  6) View calendar")
            print("  7) Regenerate one calendar day")
            print("  8) Quit")
            if last_request:
                print(f"  R) Regenerate last ({last_request['type']}: '{last_request['topic']}')")

            choice = input("\nSelect an option: ").strip().lower()

            if choice in {"8", "quit", "q"}:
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

            elif choice == "5":
                handle_generate_calendar()

            elif choice == "6":
                handle_view_calendar()

            elif choice == "7":
                handle_regenerate_day()

            elif choice in {"r", "regenerate"}:
                last_request = handle_regenerate(history, last_request)

            else:
                print("Invalid option—please choose 1-8 or R.")

            time.sleep(0.5)

    except (EOFError, KeyboardInterrupt):
        print("\nInterrupted—saving history before exit...")
    finally:
        history.save()
        print(f"Saved {len(history.entries)} item(s) to history.json. Goodbye!")


if __name__ == "__main__":
    main()