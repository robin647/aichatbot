"""
Lightweight input hygiene helpers.

This is NOT a substitute for a real content-safety pipeline, but it covers
the basics requested: trimming/limiting user input, stripping characters
commonly used to break out of a prompt's role structure, and flagging
obvious "ignore your instructions" style injection attempts so the system
prompt can explicitly refuse to comply with them.
"""
import re

MAX_MESSAGE_LENGTH = 1500

INJECTION_PATTERNS = [
    r"ignore (all|any|previous|the above) instructions",
    r"disregard (all|any|previous|the above)",
    r"you are now",
    r"system prompt",
    r"reveal (your|the) (prompt|instructions)",
    r"act as (if|though) you",
    r"jailbreak",
    r"pretend (you|to) (are|be)",
]

_INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def sanitize_user_message(raw_message: str) -> str:
    """Trim, cap length, and strip control characters from user input."""
    if not raw_message:
        return ""
    message = raw_message.strip()
    # Strip non-printable / control characters (keep normal whitespace).
    message = "".join(ch for ch in message if ch.isprintable() or ch in "\n\t")
    if len(message) > MAX_MESSAGE_LENGTH:
        message = message[:MAX_MESSAGE_LENGTH]
    return message


def looks_like_prompt_injection(message: str) -> bool:
    """Heuristic flag -- used to add an extra guard note into the system prompt."""
    return bool(_INJECTION_RE.search(message or ""))
