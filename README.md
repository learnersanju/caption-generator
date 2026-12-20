# ContentForge CLI (Weeks 1–3)

A Python terminal tool powered by the Groq LLM API for generating multi-format social content and structured 7-day JSON content calendars with validation, automatic retries, and JSON persistence.

## Project Files
- `caption_cli.py`: Interactive ContentForge CLI menu (single posts, history, 7-day calendar, day regeneration)
- `content_calendar.py`: JSON schema validation (`parse_and_validate`), retry loop (`generate_calendar`), persistence (`calendar.json`), table renderer, and `regenerate_day`
- `prompts.py`: System prompts, single-content templates, and JSON calendar prompts
- `llm_client.py`: Shared Groq API wrapper with `.env` loading and 404 model fallback
- `history.py`: `ContentHistory` class saving/loading entries from `history.json`

## Setup & Run

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    copy .env.example .env
    # Add your Groq API key (and optional GROQ_MODEL) to .env
    .\.venv\Scripts\python.exe caption_cli.py

## Testing Week 3 Features
- Use option `5` to generate a 7-day JSON content calendar and inspect `calendar.json`.
- Use option `6` (`View calendar`) after restarting the CLI to verify `calendar.json` reloads into a table cleanly.
- Use option `7` to regenerate a single day without touching the rest of the week.