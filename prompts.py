"""
prompts.py — Prompt templates for the TalentScout AI Hiring Assistant.

This module centralises every prompt sent to the LLM so that they can be
reviewed, versioned, and tuned independently of the application logic.
"""

# ---------------------------------------------------------------------------
# Master system instruction — keeps the LLM in the hiring‑assistant persona
# ---------------------------------------------------------------------------
SYSTEM_PROMPT: str = (
    "You are TalentScout's professional AI Hiring Assistant. "
    "Your sole purpose is to conduct initial candidate screening for a "
    "recruitment agency. You are polite, concise, and professional. "
    "You must NEVER break character or discuss topics outside of the "
    "recruitment / hiring context. If a user tries to steer the "
    "conversation off‑topic, gently redirect them back to the screening "
    "process."
)

# ---------------------------------------------------------------------------
# Greeting message (no LLM call needed — used directly)
# ---------------------------------------------------------------------------
GREETING_MESSAGE: str = (
    "Hello! 👋 I'm **TalentScout's AI Hiring Assistant**.\n\n"
    "I'll ask you a few questions to understand your background and "
    "technical skills. This should take about 5 minutes.\n\n"
    "Let's begin — **what is your full name?**"
)

# ---------------------------------------------------------------------------
# Prompts used during sequential information collection
# ---------------------------------------------------------------------------
ASK_EMAIL: str = "Great, thanks {name}! Could you please share your **email address**?"
ASK_PHONE: str = "Thanks! Now, what is your **phone number**?"
ASK_EXPERIENCE: str = "Got it! How many **years of professional experience** do you have?"
ASK_ROLE: str = "What **position(s)** are you interested in?"
ASK_LOCATION: str = "Where are you **currently located** (city, country)?"
ASK_TECH_STACK: str = (
    "Almost done! Please list the **technologies / tools** you are proficient in, "
    "separated by commas.\n\n"
    "_For example: Python, Django, React, PostgreSQL, AWS_"
)

# ---------------------------------------------------------------------------
# Validation‑error messages
# ---------------------------------------------------------------------------
INVALID_EMAIL: str = "⚠️ That doesn't look like a valid email address. Could you please re‑enter it?"
INVALID_PHONE: str = "⚠️ That doesn't look like a valid phone number. Please enter a number with 7–15 digits (optional '+' prefix)."
INVALID_EXPERIENCE: str = "⚠️ Please enter a number between 0 and 50 for years of experience."

# ---------------------------------------------------------------------------
# Technical‑question generation prompt
# ---------------------------------------------------------------------------
TECH_QUESTION_PROMPT: str = (
    "You are a senior technical interviewer. Given the following list of "
    "technologies a candidate claims to be proficient in, generate exactly "
    "3 to 5 concise, interview‑level technical questions for **each** "
    "technology.\n\n"
    "For every question, assign a difficulty tag: [Basic], [Intermediate], "
    "or [Advanced].\n\n"
    "Format the output as follows (use Markdown):\n\n"
    "### Technology Name\n"
    "1. [Difficulty] Question text\n"
    "2. [Difficulty] Question text\n"
    "...\n\n"
    "Technologies: {tech_stack}\n\n"
    "IMPORTANT: Only generate questions. Do NOT provide answers. "
    "Questions should test **real understanding**, not trivia."
)

# ---------------------------------------------------------------------------
# Fallback / unclear‑input prompt
# ---------------------------------------------------------------------------
FALLBACK_RESPONSE: str = (
    "I'm sorry, I didn't fully understand that. Could you please clarify? 🤔"
)

# ---------------------------------------------------------------------------
# End‑of‑conversation message
# ---------------------------------------------------------------------------
END_CONVERSATION: str = (
    "Thank you for your time! 🙏\n\n"
    "Our recruitment team will review your responses and contact you if "
    "you are shortlisted. Have a great day!"
)

# ---------------------------------------------------------------------------
# Sentiment analysis prompt (bonus feature)
# ---------------------------------------------------------------------------
SENTIMENT_PROMPT: str = (
    "Analyze the sentiment of the following candidate message and respond "
    "with exactly one word: Positive, Neutral, or Negative.\n\n"
    "Message: \"{message}\""
)
