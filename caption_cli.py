import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq, APIError, RateLimitError, AuthenticationError


load_dotenv(Path(__file__).resolve().parent / ".env")

API_KEY = os.getenv("API_KEY") or os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

client = Groq(api_key=API_KEY) if API_KEY else None

TONES = {
    "upbeat": "energetic and positive",
    "funny": "witty and humorous",
    "professional": "polished and professional",
    "casual": "relaxed and conversational"
}


def generate_caption(topic, tone="upbeat"):
    if not client:
        print("API key missing. Check your .env file.")
        return None

    tone = tone if tone in TONES else "upbeat"

    prompt = f"""
    Write exactly 3 different social media captions about {topic}.
    Tone: {TONES[tone]}.

    Make the first catchy, the second relatable, and the third
    end with an engaging question or call to action.

    Keep them short, use suitable emojis and hashtags.
    Return only the three captions in a numbered list.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_completion_tokens=2048,
            reasoning_effort="low",
            temperature=0.7
        )

        result = response.choices[0].message.content

        if not result or not result.strip():
            print("The model returned an empty response.")
            return None

        return result.strip()

    except AuthenticationError:
        print("Invalid API key. Check your .env file.")
    except RateLimitError:
        print("API rate limit reached. Try again later.")
    except APIError as error:
        print(f"Groq API error: {error}")
    except Exception as error:
        print(f"Something went wrong: {error}")

    return None


def main():
    print("\nAI Social Media Caption Generator")
    print("Available tones:", ", ".join(TONES))
    print("Type 'quit' to exit.")

    while True:
        topic = input("\nEnter a topic: ").strip()

        if topic.lower() == "quit":
            print("Goodbye!")
            break

        if not topic:
            print("Please enter a topic.")
            continue

        tone = input("Choose a tone: ").strip().lower() or "upbeat"

        if tone not in TONES:
            print("Invalid tone. Using upbeat.")
            tone = "upbeat"

        print(f"\nGenerating captions for '{topic}'...")

        captions = generate_caption(topic, tone)

        if captions:
            print("\n" + captions)


if __name__ == "__main__":
    main()