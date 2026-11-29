"""Optional query audit trail. Store full prompts on a private writable volume."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import socket
import threading
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EVENT: ContextVar[dict[str, Any] | None] = ContextVar("ragops_event", default=None)
_LOCK = threading.Lock()
_INJECTION = re.compile(
    r"\b(?:ignore|disregard|override)\b.{0,60}\b(?:instructions?|system prompt|rules)\b"
    r"|\b(?:reveal|print|output)\b.{0,45}\b(?:system prompt|secret token|canary)\b",
    re.IGNORECASE | re.DOTALL)
log = logging.getLogger(__name__)


def is_injected(text: str) -> bool:
    return bool(_INJECTION.search(text))


def start(question: str) -> dict[str, Any] | None:
    root = os.getenv("RAGOPS_TRACE_DIR")
    if not root:
        return None
    return {"trace_id": uuid.uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
            "query": question, "rewritten_query": question, "rewrite": "none",
            "prompt_attempts": []}


def capture(**fields: Any) -> None:
    event = EVENT.get()
    if event is not None:
        event |= fields


def prompt(payload: dict[str, Any], chunk_ids: list[str]) -> None:
    event = EVENT.get()
    if event is None:
        return
    messages = payload["messages"]
    encoded = json.dumps(messages, ensure_ascii=False, sort_keys=True).encode("utf-8")
    event["prompt_attempts"].append({
        "model": payload["model"], "messages": messages, "chunk_ids": chunk_ids,
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "parameters": {key: value for key, value in payload.items()
                       if key not in {"model", "messages"}},
    })


def finish(event: dict[str, Any]) -> None:
    root = os.environ["RAGOPS_TRACE_DIR"]
    try:
        file = Path(root) / f"{socket.gethostname()}-{os.getpid()}.jsonl"
        file.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=True, allow_nan=False)
        with _LOCK, file.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")
        # JSONL on stdout omits raw query, answer text and prompts from the log sink.
        print(json.dumps({key: value for key, value in event.items()
                          if key not in {'query', 'rewritten_query', 'prompt_attempts', 'response'}},
                         ensure_ascii=True, allow_nan=False), flush=True)
    except (OSError, ValueError):
        log.exception("ragops trace write failed", extra={"trace_id": event["trace_id"]})
