"""
chatbot.py — Core conversation engine for the TalentScout AI Hiring Assistant.

Implements a finite‑state machine that drives the candidate screening
conversation, validates user input at each step, and calls the Google
Gemini API to generate technical interview questions.
"""

from __future__ import annotations

import os
import time
from enum import Enum, auto
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types
from dotenv import load_dotenv

import prompts
from utils import (
    validate_email,
    validate_phone,
    validate_experience,
    parse_tech_stack,
    detect_exit_intent,
    analyze_sentiment,
    save_candidate,
)

# Load environment variables from .env (if present)
load_dotenv()


# ========================== Conversation States ============================

class State(Enum):
    """Finite‑state machine states for the hiring assistant conversation."""

    GREETING = auto()
    COLLECT_NAME = auto()
    COLLECT_EMAIL = auto()
    COLLECT_PHONE = auto()
    COLLECT_EXPERIENCE = auto()
    COLLECT_ROLE = auto()
    COLLECT_LOCATION = auto()
    COLLECT_TECH_STACK = auto()
    GENERATE_QUESTIONS = auto()
    ENDED = auto()


# ========================== Gemini wrapper =================================

def _get_client() -> genai.Client:
    """Return a Google GenAI client configured with the API key."""
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        raise EnvironmentError(
            "GOOGLE_API_KEY is not set. Please add it to a .env file "
            "or export it as an environment variable."
        )
    return genai.Client(api_key=api_key)


def get_llm_response(
    messages: List[Dict[str, str]],
    model: str = "gemini-2.5-flash",
    temperature: float = 0.7,
    max_tokens: int = 2048,
    max_retries: int = 3,
) -> str:
    """Send a prompt to the Google Gemini API and return the model's reply.

    Includes automatic retry with exponential backoff for rate-limit errors.

    Parameters
    ----------
    messages : list[dict]
        List of message dicts with 'role' and 'content' keys.
        System messages are passed as system_instruction.
    model : str
        Gemini model identifier (default: gemini-2.0-flash).
    temperature : float
        Sampling temperature.
    max_tokens : int
        Maximum response length.
    max_retries : int
        Number of retry attempts for rate-limit errors.

    Returns
    -------
    str
        The model's reply text.
    """
    client = _get_client()

    # Separate system instructions from user content
    system_parts = []
    user_parts = []
    for msg in messages:
        if msg["role"] == "system":
            system_parts.append(msg["content"])
        else:
            user_parts.append(msg["content"])

    config = types.GenerateContentConfig(
        system_instruction="\n".join(system_parts) if system_parts else None,
        temperature=temperature,
        max_output_tokens=max_tokens,
    )

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents="\n\n".join(user_parts),
                config=config,
            )
            return response.text.strip()
        except Exception as exc:
            error_str = str(exc)
            # Retry on rate-limit (429) errors with exponential backoff
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                if attempt < max_retries - 1:
                    wait = 2 ** (attempt + 1)  # 2s, 4s, 8s
                    time.sleep(wait)
                    continue
            return f"⚠️ Sorry, I encountered an error while processing: {exc}"

    return "⚠️ Rate limit exceeded. Please wait a minute and try again."


# ========================== Question generation ============================

def generate_tech_questions(tech_stack: List[str]) -> str:
    """Call the LLM to produce 3–5 interview questions per technology.

    Parameters
    ----------
    tech_stack : list[str]
        List of technology names provided by the candidate.

    Returns
    -------
    str
        Markdown‑formatted questions grouped by technology.
    """
    tech_str = ", ".join(tech_stack)
    messages = [
        {"role": "system", "content": prompts.SYSTEM_PROMPT},
        {
            "role": "user",
            "content": prompts.TECH_QUESTION_PROMPT.format(tech_stack=tech_str),
        },
    ]
    return get_llm_response(messages, temperature=0.5)


# ========================== State machine ==================================

def _empty_candidate() -> Dict[str, Any]:
    """Return a blank candidate data dictionary."""
    return {
        "name": "",
        "email": "",
        "phone": "",
        "experience": "",
        "desired_role": "",
        "location": "",
        "tech_stack": [],
        "questions_generated": [],
    }


def process_user_input(
    user_msg: str,
    state: State,
    candidate: Dict[str, Any],
) -> tuple[str, State, Dict[str, Any]]:
    """Process one round of user input and advance the state machine.

    Parameters
    ----------
    user_msg : str
        The latest message from the user.
    state : State
        The current conversation state.
    candidate : dict
        The candidate data collected so far.

    Returns
    -------
    tuple[str, State, dict]
        (bot_reply, next_state, updated_candidate)
    """
    user_msg = user_msg.strip()

    # --- Global: check for exit intent at any state ----
    if detect_exit_intent(user_msg):
        # Save whatever we have collected so far
        if candidate.get("name"):
            save_candidate(candidate)
        return prompts.END_CONVERSATION, State.ENDED, candidate

    # --- State‑specific handling ---
    if state == State.GREETING or state == State.COLLECT_NAME:
        # Expecting: full name
        if len(user_msg) < 2:
            return prompts.FALLBACK_RESPONSE, State.COLLECT_NAME, candidate
        candidate["name"] = user_msg.title()
        reply = prompts.ASK_EMAIL.format(name=candidate["name"])
        return reply, State.COLLECT_EMAIL, candidate

    elif state == State.COLLECT_EMAIL:
        if not validate_email(user_msg):
            return prompts.INVALID_EMAIL, State.COLLECT_EMAIL, candidate
        candidate["email"] = user_msg.lower().strip()
        return prompts.ASK_PHONE, State.COLLECT_PHONE, candidate

    elif state == State.COLLECT_PHONE:
        if not validate_phone(user_msg):
            return prompts.INVALID_PHONE, State.COLLECT_PHONE, candidate
        candidate["phone"] = user_msg.strip()
        return prompts.ASK_EXPERIENCE, State.COLLECT_EXPERIENCE, candidate

    elif state == State.COLLECT_EXPERIENCE:
        if not validate_experience(user_msg):
            return prompts.INVALID_EXPERIENCE, State.COLLECT_EXPERIENCE, candidate
        candidate["experience"] = user_msg.strip()
        return prompts.ASK_ROLE, State.COLLECT_ROLE, candidate

    elif state == State.COLLECT_ROLE:
        if len(user_msg) < 2:
            return prompts.FALLBACK_RESPONSE, State.COLLECT_ROLE, candidate
        candidate["desired_role"] = user_msg
        return prompts.ASK_LOCATION, State.COLLECT_LOCATION, candidate

    elif state == State.COLLECT_LOCATION:
        if len(user_msg) < 2:
            return prompts.FALLBACK_RESPONSE, State.COLLECT_LOCATION, candidate
        candidate["location"] = user_msg
        return prompts.ASK_TECH_STACK, State.COLLECT_TECH_STACK, candidate

    elif state == State.COLLECT_TECH_STACK:
        techs = parse_tech_stack(user_msg)
        if not techs:
            return prompts.FALLBACK_RESPONSE, State.COLLECT_TECH_STACK, candidate
        candidate["tech_stack"] = techs

        # Generate questions (this calls the LLM)
        questions = generate_tech_questions(techs)
        candidate["questions_generated"] = [questions]

        reply = (
            f"Excellent! Based on your tech stack (**{', '.join(techs)}**), "
            f"here are some screening questions:\n\n{questions}\n\n"
            "---\n\n"
            "Take your time to think about these. When you're ready, "
            "type **done** to finish the screening."
        )
        # Save completed candidate data
        save_candidate(candidate)
        return reply, State.GENERATE_QUESTIONS, candidate

    elif state == State.GENERATE_QUESTIONS:
        # After questions are shown, any non‑exit input gets a gentle nudge
        return (
            "If you'd like to end the screening, type **done** or **exit**. "
            "Otherwise, feel free to ask me anything about the process!"
        ), State.GENERATE_QUESTIONS, candidate

    elif state == State.ENDED:
        return prompts.END_CONVERSATION, State.ENDED, candidate

    # Fallback — should not be reached
    return prompts.FALLBACK_RESPONSE, state, candidate
