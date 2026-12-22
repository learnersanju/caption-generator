# ContentForge — AI Content & Calendar Studio (Weeks 1–4)

ContentForge is a Python + Streamlit GenAI application powered by the Groq API. It plans, generates, validates, guards, edits, and exports structured multi-day social media content calendars alongside single-post templates and an automated evaluation suite.

## Features Across Weeks 1–4
- **Safe API Integration (`llm_client.py`):** `.env` secret management with `python-dotenv`, friendly error handling, and automatic 404 model fallback.
- **Reusable Prompt Templates (`prompts.py`):** System voice rules, few-shot tweets, blog outlines, hashtag suggestions, brand-voice conditioning, and JSON calendar prompts.
- **Structured JSON Calendar (`content_calendar.py`):** Schema validation (`parse_and_validate`), up-to-2-retry JSON repair loop (`generate_calendar`), single-day regeneration (`regenerate_day`), and `calendar.json` persistence.
- **Streamlit Web UI (`app.py`):** Topic & day-count form, editable `st.data_editor` table, per-row `Regenerate` buttons, `calendar.json` / `calendar.txt` exports, and a Brand Voice before/after comparison tab.
- **Guardrails (`guardrails.py`):** Whole-word banned-term checks before generation and post-generation scanning with automatic rewrite attempts.
- **Evaluation Suite (`eval_prompts.json`, `evaluate.py`):** Automated 10-case benchmark scoring schema compliance, guardrail blocking, length limits, and hashtag coverage.

## Setup

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    copy .env.example .env
    # Add your Groq API key (and optional GROQ_MODEL) to .env

## Usage

### 1. Launch the Streamlit UI (recommended)

    .\.venv\Scripts\streamlit.exe run app.py

### 2. Run the Automated Evaluation Suite

    .\.venv\Scripts\python.exe evaluate.py

### 3. Run the Terminal CLI (Weeks 1–3 mode)

    .\.venv\Scripts\python.exe caption_cli.py

## Evaluation Findings & Improvements Made
- **Word-boundary matching fix:** Early substring matching could false-flag legitimate words (e.g., `"kill"` matching inside `"SkillMe"`). Switching `guardrails.py` to `\b...\b` regex boundaries fixed false positives while keeping banned-word detection accurate.
- **Tighter character & hashtag instructions:** Added explicit `under 280 characters` and `2-4 hashtags` constraints in `prompts.py` so outputs consistently meet length budgets in `evaluate.py`.
- **Table state synchronization:** In `app.py`, bumping the `st.data_editor` widget key after `regenerate_day` prevents stale cached cells from hiding newly regenerated content.

## Known Limitations
- **Keyword-based guardrails:** `guardrails.py` checks an explicit `BANNED_WORDS` list; it is fast and transparent, but will not catch subtle sarcasm, coded phrasing, or nuanced policy violations the way a dedicated moderation classifier would.
- **Free-tier rate limits:** Groq free-tier RPM/TPM limits can throttle rapid back-to-back runs in `evaluate.py` or multi-day regenerations if delays are removed.
- **Prompted JSON reliability:** Relies on prompt instructions + `parse_and_validate` retries (up to 2), so unusually adversarial inputs can still occasionally exhaust retries.
- **Single-user local storage:** `calendar.json` and `history.json` store state locally on disk rather than in a multi-user database.