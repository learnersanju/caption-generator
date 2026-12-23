"""Shared Groq API client supporting .env locally and Streamlit Secrets in cloud."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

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

ACTIVE_MODEL: Optional[str] = None


def _get_setting(key: str) -> Optional[str]:
    """Read setting from environment/.env first, falling back to Streamlit Secrets."""
    val = os.getenv(key)
    if val and val.strip():
        return val.strip()
    try:
        import streamlit as st

        if key in st.secrets:
            secret_val = str(st.secrets[key]).strip()
            if secret_val:
                return secret_val
    except Exception:
        pass
    return None


def get_client() -> Groq:
    """Create a Groq client using API_KEY (or GROQ_API_KEY)."""
    api_key = _get_setting("API_KEY") or _get_setting("GROQ_API_KEY")
    if not api_key or api_key in {"your_groq_api_key_here"}:
        raise ValueError(
            "Missing API key! Set API_KEY in .env (local) or Streamlit App Secrets (cloud)."
        )
    return Groq(api_key=api_key, timeout=30.0)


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


def call_llm(
    user_prompt: str,
    system_prompt: str,
    max_tokens: int = 700,
    temperature: float = 0.75,
) -> Optional[str]:
    """Send a chat completion request to Groq with safe retries on 404 model mismatch."""
    global ACTIVE_MODEL

    try:
        client = get_client()
        if not ACTIVE_MODEL:
            ACTIVE_MODEL = _get_setting("GROQ_MODEL") or pick_available_chat_model(client)
            if not ACTIVE_MODEL:
                print("No active chat models found for your API key.")
                return None

        try:
            response = client.chat.completions.create(
                model=ACTIVE_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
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
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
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
        print("Authentication failed: check API_KEY in .env or Streamlit Secrets.")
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