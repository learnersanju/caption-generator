# ContentForge CLI (Week 1 + Week 2)

A Python terminal tool powered by the Groq LLM API using reusable prompt templates, few-shot prompting, automatic hashtag suggestions, and persistent generation history.

## Project Files
- `caption_cli.py`: Interactive ContentForge menu (`Caption`, `Tweet`, `Blog outline`, `View history`, `Regenerate`, `Quit`)
- `prompts.py`: System prompt and template functions (`caption`, `tweet`, `blog_outline`, `hashtag_suggestions`, `with_tweak`)
- `history.py`: `ContentHistory` class saving/loading entries from `history.json`
- `.env.example`: Environment template (`API_KEY`, optional `GROQ_MODEL`)

## Setup & Run

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    copy .env.example .env
    # Add your Groq API key (and optional GROQ_MODEL) to .env
    .\.venv\Scripts\python.exe caption_cli.py

## Testing Week 2 Features
- Run options `1`, `2`, and `3` on the same topic (e.g. `Artificial intelligence`) to compare format and length across platforms.
- In option `2` (Tweet), test once with few-shot examples (`Y`) and once without (`n`) to see format consistency improvements.
- Press `R` after any generation to test prompt tweaks (e.g. `1` for shorter output).
- Quit (`5`) and restart the CLI, then press `4` to verify `history.json` persisted across restarts.