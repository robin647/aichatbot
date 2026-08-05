"""
Conversation orchestration service.

This is the single entry point views.py calls: given a session and a raw
user message, it runs the full pipeline --

    sanitize -> retrieve relevant products -> build prompt -> call Groq
    -> parse recommended products -> persist -> return a structured result

-- and handles every failure mode gracefully so the view never has to deal
with raw exceptions.
"""
import logging
import re
from dataclasses import dataclass, field

from django.db.models import Q

from chat.models import ChatSession, ChatMessage
from chat.services import groq_client
from chat.services.prompt_builder import build_system_prompt, build_messages
from chat.services.security import sanitize_user_message
from products.models import Product
from products.services.search import product_search_service

logger = logging.getLogger("chat")

RECOMMENDED_LINE_RE = re.compile(r"RECOMMENDED_PRODUCTS:\s*(\[.*?\])\s*$", re.DOTALL)

FRIENDLY_FALLBACKS = {
    "config": (
        "I'm not fully set up yet -- the store's AI key hasn't been configured. "
        "Please ask the site administrator to add a valid GROQ_API_KEY."
    ),
    "request": (
        "Sorry, I'm having trouble connecting to my AI brain right now. "
        "Please try again in a moment!"
    ),
    "empty_catalog": (
        "It looks like the store catalog is empty at the moment, so I don't have any products "
        "to tell you about yet. Please check back soon!"
    ),
}


@dataclass
class ConversationResult:
    reply_text: str
    products: list = field(default_factory=list)  # list[Product]
    was_error: bool = False
    latency_ms: int = 0


def get_or_create_session(django_session) -> ChatSession:
    if not django_session.session_key:
        django_session.create()
    session_key = django_session.session_key
    session, _ = ChatSession.objects.get_or_create(
        session_key=session_key, defaults={"session_key": session_key}
    )
    return session


def get_history(session: ChatSession) -> list[dict]:
    messages = session.message_set.filter(role__in=[ChatMessage.Role.USER, ChatMessage.Role.ASSISTANT])
    return [{"role": m.role, "content": m.content} for m in messages]


def handle_user_message(session: ChatSession, raw_message: str) -> ConversationResult:
    clean_message = sanitize_user_message(raw_message)
    if not clean_message:
        return ConversationResult(reply_text="Could you tell me a bit more about what you're looking for?")

    # Persist the user's turn immediately so history stays consistent even
    # if the AI call fails below.
    ChatMessage.objects.create(session=session, role=ChatMessage.Role.USER, content=clean_message)

    if not Product.objects.filter(is_active=True).exists():
        reply = FRIENDLY_FALLBACKS["empty_catalog"]
        ChatMessage.objects.create(
            session=session, role=ChatMessage.Role.ASSISTANT, content=reply, was_error=True
        )
        return ConversationResult(reply_text=reply, was_error=True)

    relevant_products = product_search_service.search(clean_message)
    history = get_history(session)[:-1]  # exclude the message we just saved

    system_prompt = build_system_prompt(relevant_products, user_message=clean_message)
    messages = build_messages(system_prompt, history, clean_message)

    try:
        ai_response = groq_client.get_ai_reply(messages)
    except groq_client.GroqConfigError as exc:
        logger.error("Groq config error: %s", exc)
        return _save_error_and_return(session, FRIENDLY_FALLBACKS["config"], str(exc))
    except groq_client.GroqRequestError as exc:
        logger.warning("Groq request error: %s", exc)
        return _save_error_and_return(session, str(exc) or FRIENDLY_FALLBACKS["request"], str(exc))
    except Exception as exc:  # pragma: no cover - absolute last resort safety net
        logger.exception("Unexpected error calling Groq")
        return _save_error_and_return(session, FRIENDLY_FALLBACKS["request"], str(exc))

    reply_text, recommended_names = _parse_reply(ai_response.content)
    matched_products = _resolve_products(recommended_names, relevant_products)

    ChatMessage.objects.create(
        session=session,
        role=ChatMessage.Role.ASSISTANT,
        content=reply_text,
        referenced_products=[p.slug for p in matched_products],
        latency_ms=ai_response.latency_ms,
    )

    return ConversationResult(
        reply_text=reply_text,
        products=matched_products,
        latency_ms=ai_response.latency_ms,
    )


def _save_error_and_return(session: ChatSession, friendly_message: str, detail: str) -> ConversationResult:
    ChatMessage.objects.create(
        session=session,
        role=ChatMessage.Role.ASSISTANT,
        content=friendly_message,
        was_error=True,
        error_detail=detail[:1000],
    )
    return ConversationResult(reply_text=friendly_message, was_error=True)


def _parse_reply(raw_content: str) -> tuple[str, list[str]]:
    """Strip the trailing RECOMMENDED_PRODUCTS marker line and return (text, names)."""
    match = RECOMMENDED_LINE_RE.search(raw_content)
    if not match:
        return raw_content.strip(), []

    reply_text = raw_content[: match.start()].strip()
    raw_list = match.group(1)
    names = []
    try:
        import json
        names = json.loads(raw_list)
        if not isinstance(names, list):
            names = []
    except (ValueError, TypeError):
        # Best-effort fallback: pull quoted strings out manually.
        names = re.findall(r'"([^"]+)"', raw_list)

    return reply_text, [str(n) for n in names]


def _resolve_products(names: list[str], candidate_pool: list[Product]) -> list[Product]:
    """Match AI-mentioned product names back to real Product rows, preferring
    the already-retrieved candidate pool (cheap, no extra query) before
    falling back to a direct DB lookup."""
    if not names:
        return []

    by_name = {p.name.lower(): p for p in candidate_pool}
    resolved = []
    remaining = []
    for name in names:
        product = by_name.get(name.lower())
        if product:
            resolved.append(product)
        else:
            remaining.append(name)

    if remaining:
        q = Q()
        for name in remaining:
            q |= Q(name__icontains=name)
        extra = Product.objects.filter(q, is_active=True).select_related("category", "brand")
        resolved.extend(extra)

    # de-duplicate while preserving order
    seen = set()
    unique = []
    for p in resolved:
        if p.id not in seen:
            seen.add(p.id)
            unique.append(p)
    return unique
