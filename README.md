# Social Media Caption Generator (Week 1)

A beginner-friendly Python CLI tool that connects to the Groq LLM API safely using `.env` secrets and generates 3 distinct social media caption options for any topic.

## 1. Get a Free Groq API Key
1. Go to https://console.groq.com/ and sign in.
2. Open **API Keys** (`https://console.groq.com/keys`) and create a key.
3. Groq's free tier is rate-limited (typically ~30 requests/minute with daily token/request caps; check Groq's rate-limit docs for exact per-model limits).

## 2. Setup & Run
1. Copy `.env.example` to `.env` and paste your key into `API_KEY=...`.
2. Create a virtual environment and install dependencies:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

3. Run the CLI from the project folder:

    .\.venv\Scripts\python.exe caption_cli.py

Type a topic, pick an optional tone (`upbeat`, `funny`, `professional`, `casual`), and type `quit` to exit.