"""Canonical Event Log.

Provider-neutral event vocabulary that normalizes runtime events
(UserPromptSubmit / PostToolUse / Stop, plugin execute hooks) into one shape so
WireAdapters can build provider payloads without runtime-specific knowledge.

Event types: session_open, session_close, user_intent, assistant_message,
assistant_reasoning, tool_call, tool_result.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

from jsonschema import Draft202012Validator, FormatChecker

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "canonical-event-log.schema.json"

VALID_TYPES = {
    "session_open",
    "session_close",
    "user_intent",
    "assistant_message",
    "assistant_reasoning",
    "tool_call",
    "tool_result",
    "verification_eval",
    "hard_violation",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _load_schema() -> dict[str, Any]:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_events(events: Iterable[Mapping[str, Any]]) -> list[str]:
    validator = Draft202012Validator(_load_schema(), format_checker=FormatChecker())
    errors: list[str] = []
    for err in validator.iter_errors(list(events)):
        path = ".".join(str(p) for p in err.path)
        errors.append(f"{'event[' + path + ']' if path else 'events'}: {err.message}")
    return errors


def make_event(event_type: str, *, seq: int, session_id: Optional[str] = None, **kwargs: Any) -> dict[str, Any]:
    if event_type not in VALID_TYPES:
        raise ValueError(f"unknown event type: {event_type!r}")
    ev: dict[str, Any] = {"seq": seq, "type": event_type, "at": _now()}
    if session_id:
        ev["session_id"] = session_id
    ev.update(kwargs)
    return ev


class EventLog:
    """Append-only JSONL canonical event log.

    ``backend``/``profile`` are optional instance-level tags applied to every
    event (unless overridden per call), so a single event-log schema cleanly
    supports cross-backend / cross-profile A/B filtering.
    """

    def __init__(self, path: Path, *, backend: Optional[str] = None, profile: Optional[str] = None):
        self.path = path
        self.backend = backend
        self.profile = profile
        self._seq = 0

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def append(self, event_type: str, *, session_id: Optional[str] = None, **kwargs: Any) -> dict[str, Any]:
        ev = make_event(event_type, seq=self._next_seq(), session_id=session_id, **kwargs)
        # Tag with instance-level backend/profile unless overridden per event.
        if self.backend is not None and "backend" not in ev:
            ev["backend"] = self.backend
        if self.profile is not None and "profile" not in ev:
            ev["profile"] = self.profile
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, default=str) + "\n")
        return ev

    def user_intent(self, content: str, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append("user_intent", session_id=session_id, role="user", content=content, **kw)

    def assistant_message(self, content: str, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append("assistant_message", session_id=session_id, role="assistant", content=content, **kw)

    def assistant_reasoning(self, reasoning: Any, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append("assistant_reasoning", session_id=session_id, role="assistant", reasoning=reasoning, **kw)

    def tool_call(self, tool_name: str, arguments: Mapping[str, Any], tool_call_id: str, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append(
            "tool_call", session_id=session_id, tool_name=tool_name,
            arguments=dict(arguments), tool_call_id=tool_call_id, **kw,
        )

    def tool_result(self, tool_call_id: str, output: str, session_id: Optional[str] = None, *, is_error: bool = False, offload_ref: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        kwargs: dict[str, Any] = dict(kw)
        # Only include offload_ref when present so the event stays schema-valid
        # (offload_ref is a string-or-omitted field, never null).
        if offload_ref is not None:
            kwargs["offload_ref"] = offload_ref
        return self.append(
            "tool_result", session_id=session_id, tool_call_id=tool_call_id,
            output=output, is_error=is_error, **kwargs,
        )

    def verification_eval(self, criterion: str, passed: bool, *, verdict_on_failure: Optional[str] = None, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append(
            "verification_eval", session_id=session_id,
            verification_criterion=criterion, passed=passed,
            verdict_on_failure=verdict_on_failure, **kw,
        )

    def hard_violation(self, violation: str, session_id: Optional[str] = None, **kw: Any) -> dict[str, Any]:
        return self.append("hard_violation", session_id=session_id, violation=violation, **kw)


def read_events(path: Path) -> list[dict[str, Any]]:
    """Read a JSONL canonical event log; returns events in order."""
    events: list[dict[str, Any]] = []
    if not path.exists():
        return events
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def offload_oversized(path: Path, payload: str, threshold: int = 20_000) -> Optional[str]:
    """Spill oversized tool output to a scratchpad file; returns an offload ref.

    Used to keep the canonical event log compact ("scratchpad offloading for
    oversized tool outputs").
    """
    if len(payload) <= threshold:
        return None
    import hashlib
    digest = hashlib.sha256(payload.encode("utf-8", errors="replace")).hexdigest()[:16]
    offload = path / "offload" / f"{digest}.json"
    offload.parent.mkdir(parents=True, exist_ok=True)
    offload.write_text(json.dumps({"digest": digest, "bytes": len(payload), "content": payload}), encoding="utf-8")
    return f"offload/{digest}.json"
