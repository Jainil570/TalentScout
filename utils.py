"""
utils.py — Utility functions for the TalentScout AI Hiring Assistant.

Provides input validation, data persistence, exit‑intent detection,
and a lightweight sentiment analyser (bonus feature).
"""

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Path to the candidate data store
# ---------------------------------------------------------------------------
DATA_DIR: Path = Path(__file__).resolve().parent / "data"
CANDIDATES_FILE: Path = DATA_DIR / "candidates.json"


# ========================== Validation helpers =============================

def validate_email(email: str) -> bool:
    """Return True if *email* looks like a valid email address."""
    pattern = r"^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_phone(phone: str) -> bool:
    """Return True if *phone* contains 7–15 digits (optional leading '+')."""
    cleaned = phone.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    pattern = r"^\+?\d{7,15}$"
    return bool(re.match(pattern, cleaned))


def validate_experience(experience: str) -> bool:
    """Return True if *experience* is a number between 0 and 50."""
    try:
        value = float(experience.strip())
        return 0 <= value <= 50
    except ValueError:
        return False


# ========================== Data persistence ===============================

def save_candidate(candidate: Dict[str, Any], filepath: Path = CANDIDATES_FILE) -> None:
    """Append a candidate record to the JSON data file.

    Creates the file (and parent directories) if they don't exist.

    Parameters
    ----------
    candidate : dict
        Candidate data dictionary.
    filepath : Path
        Target JSON file (defaults to ``data/candidates.json``).
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    # Load existing records
    if filepath.exists() and filepath.stat().st_size > 0:
        with open(filepath, "r", encoding="utf-8") as fh:
            try:
                records: List[Dict[str, Any]] = json.load(fh)
            except json.JSONDecodeError:
                records = []
    else:
        records = []

    records.append(candidate)

    with open(filepath, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=2, ensure_ascii=False)


# ========================== Exit intent ====================================

EXIT_KEYWORDS: set = {"exit", "quit", "done", "bye", "goodbye", "end"}


def detect_exit_intent(text: str) -> bool:
    """Return True if the user's message signals they want to end the chat."""
    return text.strip().lower() in EXIT_KEYWORDS


# ========================== Sentiment analysis (bonus) =====================

def analyze_sentiment(text: str) -> str:
    """Analyze candidate sentiment using Gemini API with keyword fallback.

    Tries the Gemini LLM first for context-aware analysis. Falls back to
    simple keyword matching if the API call fails or is rate-limited.
    """
    # --- Try Gemini-based analysis first ---
    try:
        from google import genai
        from google.genai import types
        from dotenv import load_dotenv

        load_dotenv()
        api_key = os.getenv("GOOGLE_API_KEY", "")
        if api_key and len(text.strip()) > 2:
            client = genai.Client(api_key=api_key)
            prompt = (
                "Classify the sentiment of this message as exactly one word: "
                "Positive, Negative, or Neutral.\n\n"
                f'Message: "{text}"'
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    max_output_tokens=10,
                ),
            )
            result = response.text.strip().capitalize()
            if result in ("Positive", "Negative", "Neutral"):
                return result
    except Exception:
        pass  # Fall through to keyword-based analysis

    # --- Keyword-based fallback ---
    _POSITIVE_WORDS = {
        "great", "good", "awesome", "excellent", "happy", "love", "wonderful",
        "fantastic", "amazing", "enjoy", "excited", "thank", "thanks", "pleased",
        "glad", "sure", "yes", "absolutely", "perfect", "brilliant", "interested",
        "passionate", "eager", "thrilled", "confident", "ready",
    }
    _NEGATIVE_WORDS = {
        "bad", "hate", "terrible", "awful", "horrible", "sad", "angry", "upset",
        "frustrated", "annoyed", "boring", "poor", "worst", "disappoint",
        "unfortunately", "unhappy", "difficult", "confused", "no", "worried",
        "nervous", "unsure", "struggle", "hard",
    }

    words = set(re.findall(r"[a-z]+", text.lower()))
    pos_count = len(words & _POSITIVE_WORDS)
    neg_count = len(words & _NEGATIVE_WORDS)

    if pos_count > neg_count:
        return "Positive"
    elif neg_count > pos_count:
        return "Negative"
    return "Neutral"


# ========================== Tech stack parsing =============================

def parse_tech_stack(raw: str) -> List[str]:
    """Parse a comma / slash / semicolon separated tech stack string.

    Returns a deduplicated list of trimmed technology names.
    """
    techs = re.split(r"[,;/]+", raw)
    seen: set = set()
    result: List[str] = []
    for t in techs:
        t = t.strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            result.append(t)
    return result
