"""Memory: a preference list (persisted, redacted on save) and history compaction."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from src.harness.guardrails import redact


class MemoryList:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._items: list[str] = []
        if self.path and self.path.exists():
            self._items = json.loads(self.path.read_text(encoding="utf-8"))

    def add(self, text: str) -> int:
        clean, _ = redact(text)
        self._items.append(clean)
        self._save()
        return len(self._items) - 1

    def list(self) -> list[str]:
        return list(self._items)

    def delete(self, index: int) -> None:
        del self._items[index]
        self._save()

    def as_context(self) -> str | None:
        if not self._items:
            return None
        return "Saved user preferences:\n" + "\n".join(f"- {item}" for item in self._items)

    def _save(self) -> None:
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self._items, indent=2), encoding="utf-8")


def default_summary(old: list[dict[str, Any]]) -> str:
    goal = next((m["content"] for m in old if m.get("role") == "user" and m.get("content")), "")
    tools = Counter(
        call["function"]["name"] for m in old for call in (m.get("tool_calls") or [])
    )
    used = ", ".join(f"{name} x{n}" for name, n in sorted(tools.items())) or "none"
    return f"first request: {goal[:120]!r}; tools used: {used}; {len(old)} messages folded."


def compact_history(
    messages: list[dict[str, Any]],
    keep_last: int = 6,
    summarizer: Callable[[list[dict[str, Any]]], str] | None = None,
) -> list[dict[str, Any]]:
    """Fold old messages into one summary, never splitting a tool call from its result."""
    has_system = bool(messages) and messages[0].get("role") == "system"
    head = messages[:1] if has_system else []
    body = messages[1:] if has_system else list(messages)
    if len(body) <= keep_last:
        return list(messages)
    cut = len(body) - keep_last
    while cut > 0 and body[cut].get("role") == "tool":
        cut -= 1
    old, recent = body[:cut], body[cut:]
    if not old:
        return list(messages)
    summary, _ = redact((summarizer or default_summary)(old))
    return head + [{"role": "system", "content": f"Summary of earlier conversation: {summary}"}] + recent