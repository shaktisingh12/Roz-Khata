"""All Geniffy code for Digital Khata lives in this one file.

Server-side only: GENIFFY_API_KEY is read by the Geniffy SDK from the
environment / .env file and is never sent to the browser.

One shared Geniffy() client per process. Per customer we use a bound
space client:  client.space(f"shop_{shop_id}_cust_{customer_id}")
Never call memory methods directly on the base client -- that would read
or write the shop owner's own memory instead of the customer's space.
"""
from __future__ import annotations

import contextvars
import logging
import threading
from typing import Any, Dict, List, Optional

from geniffy import Geniffy

logger = logging.getLogger("digital-khata.memory")

NOTHING_KNOWN = "Nothing is known about this customer yet."

# Set by FastAPI middleware in main.py so every error log line carries the
# current X-Request-ID (and the same id is returned in the response header).
_request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "digital_khata_request_id", default="-"
)


def set_request_id(request_id: str):
    """Bind the current request id for logging. Returns the context token."""
    return _request_id_var.set(request_id or "-")


def _request_id() -> str:
    return _request_id_var.get()


_client: Optional[Geniffy] = None
_client_lock = threading.Lock()
_client_error: Optional[str] = None


def _get_client() -> Optional[Geniffy]:
    """Lazily create the one shared client. Degrades to None (app still runs
    on the local ledger) if GENIFFY_API_KEY is missing/invalid, logging the
    reason with the request id instead of crashing startup."""
    global _client, _client_error
    if _client is not None:
        return _client
    with _client_lock:
        if _client is not None:
            return _client
        try:
            _client = Geniffy()  # reads GENIFFY_API_KEY from env / .env
            _client_error = None
        except Exception as exc:  # AuthenticationError when no key is set
            _client_error = str(exc)
            logger.error(
                "Geniffy client unavailable request_id=%s error=%s",
                _request_id(),
                exc,
            )
            return None
    return _client


def _space_name(shop_id: str, customer_id: str) -> str:
    return f"shop_{shop_id}_cust_{customer_id}"


def space_for(shop_id: str, customer_id: str):
    """Return the per-customer bound Geniffy client (space), or None if
    Geniffy is not configured/reachable."""
    client = _get_client()
    if client is None:
        return None
    try:
        return client.space(_space_name(shop_id, customer_id))
    except Exception as exc:
        logger.error(
            "space_for failed request_id=%s shop_id=%s customer_id=%s error=%s",
            _request_id(), shop_id, customer_id, exc,
        )
        return None


def recall(shop_id: str, customer_id: str, cue: str) -> str:
    """Briefing for this customer relevant to `cue`. Returns the standard
    nothing-known sentence when Geniffy is empty, unconfigured, or errors."""
    mem = space_for(shop_id, customer_id)
    if mem is None:
        return NOTHING_KNOWN
    try:
        text = (mem.briefing(cue=cue) or "").strip()
        return text or NOTHING_KNOWN
    except Exception as exc:
        logger.error(
            "recall failed request_id=%s shop_id=%s customer_id=%s error=%s",
            _request_id(), shop_id, customer_id, exc,
        )
        return NOTHING_KNOWN


def remember(shop_id: str, customer_id: str, user_message: str):
    """Save a user/shopkeeper message (role=user, so the customer's words
    become facts about them). Returns the Geniffy Source, or None on error.
    Never pass the assistant's drafted text here as if the user said it."""
    mem = space_for(shop_id, customer_id)
    if mem is None:
        return None
    try:
        return mem.memories.add(
            messages=[{"role": "user", "content": user_message}]
        )
    except Exception as exc:
        logger.error(
            "remember failed request_id=%s shop_id=%s customer_id=%s error=%s",
            _request_id(), shop_id, customer_id, exc,
        )
        return None


def correct(shop_id: str, customer_id: str, memory_id, new_text: str) -> Dict[str, Any]:
    """Mark a wrong memory wrong and learn the right text in its place
    (e.g. an old '₹450 due' fact after the balance changes)."""
    mem = space_for(shop_id, customer_id)
    if mem is None:
        return {}
    try:
        return mem.memories.correct(int(memory_id), new_text) or {}
    except Exception as exc:
        logger.error(
            "correct failed request_id=%s shop_id=%s customer_id=%s memory_id=%s error=%s",
            _request_id(), shop_id, customer_id, memory_id, exc,
        )
        return {}


def context(shop_id: str, customer_id: str) -> List[Dict[str, Any]]:
    """Stored memories for this customer, newest first, as plain dicts for
    the 'What do you remember?' view."""
    mem = space_for(shop_id, customer_id)
    if mem is None:
        return []
    try:
        page = mem.memories.list(limit=50)
        return [
            {
                "id": m.id,
                "text": m.text,
                "kind": m.kind,
                "status": m.status,
                "about": m.about,
                "date": m.date,
                "said_at": m.said_at,
                "learned_at": m.learned_at,
            }
            for m in page.memories
        ]
    except Exception as exc:
        logger.error(
            "context failed request_id=%s shop_id=%s customer_id=%s error=%s",
            _request_id(), shop_id, customer_id, exc,
        )
        return []


def forget(shop_id: str, customer_id: str) -> Dict[str, Any]:
    """Forget everything about this customer: calls client.forget_space(...)
    on the shared base client. Irreversible."""
    client = _get_client()
    if client is None:
        return {}
    try:
        return client.forget_space(_space_name(shop_id, customer_id)) or {}
    except Exception as exc:
        logger.error(
            "forget failed request_id=%s shop_id=%s customer_id=%s error=%s",
            _request_id(), shop_id, customer_id, exc,
        )
        return {}
