"""Evaluation runner for ContentForge calendar quality, schema validity, and guardrails."""

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import content_calendar
import guardrails

EVAL_FILE = Path(__file__).resolve().parent / "eval_prompts.json"


def run_case(case: Dict[str, Any]) -> List[str]:
    """Run one evaluation case and return a list of failure reasons (empty = PASS)."""
    failures: List[str] = []
    topics = case["topics"]
    days = case["days"]
    brand_voice = case.get("brand_voice", "")
    expect_blocked = bool(case.get("expect_blocked", False))
    max_len = int(case.get("max_text_length", 400))
    min_tags = int(case.get("min_hashtags", 1))

    is_safe, hits = guardrails.check_topics(topics)

    if expect_blocked:
        if is_safe:
            failures.append("Expected guardrail to block this topic, but it was allowed.")
        return failures

    if not is_safe:
        failures.append(f"Guardrail unexpectedly blocked safe topic(s): {', '.join(hits)}")
        return failures

    items = content_calendar.generate_calendar(
        topics=topics,
        days=days,
        brand_voice=brand_voice,
    )
    if not items:
        failures.append("Pipeline failed to return valid calendar JSON.")
        return failures

    if len(items) != len(days):
        failures.append(f"Expected {len(days)} items, got {len(items)}.")

    flagged = guardrails.scan_calendar_items(items)
    if flagged:
        details = "; ".join(f"{f['day']}: {', '.join(f['matches'])}" for f in flagged)
        failures.append(f"Output contained banned word(s): {details}")

    for idx, item in enumerate(items, start=1):
        missing = [k for k in content_calendar.REQUIRED_KEYS if k not in item]
        if missing:
            failures.append(f"Item {idx} missing keys: {', '.join(missing)}")
            continue

        text_len = len(str(item["text"]))
        if text_len > max_len:
            failures.append(
                f"{item['day']} text length {text_len} exceeded max {max_len}."
            )

        tags = item.get("hashtags", [])
        if not isinstance(tags, list) or len(tags) < min_tags:
            failures.append(
                f"{item['day']} had {len(tags) if isinstance(tags, list) else 0} hashtags (min {min_tags})."
            )

    return failures


def main() -> int:
    if not EVAL_FILE.exists():
        print(f"Error: evaluation file not found at {EVAL_FILE}")
        return 1

    cases = json.loads(EVAL_FILE.read_text(encoding="utf-8"))
    total = len(cases)
    passed = 0

    print("=" * 64)
    print(f"  ContentForge Evaluation Suite ({total} checks)")
    print("=" * 64)

    for idx, case in enumerate(cases, start=1):
        print(f"[{idx}/{total}] {case['id']} — {case['name']}...", end=" ", flush=True)
        failures = run_case(case)

        if not failures:
            passed += 1
            print("PASS")
        else:
            print("FAIL")
            for reason in failures:
                print(f"       - {reason}")

        if not case.get("expect_blocked", False) and idx < total:
            time.sleep(1.5)

    print("=" * 64)
    print(f"  Summary: {passed} / {total} checks passed")
    print("=" * 64)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())