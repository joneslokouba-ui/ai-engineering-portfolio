"""UI helpers, kept out of app.py so they can be unit-tested without Streamlit."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from src.harness.guardrails import GuardrailEngine
from src.harness.loop import AgentHarness
from src.harness.tools import build_default_registry


def build_harness(llm: Any, data_dir: Path, action_log: list[dict[str, Any]],
                  approve: Callable[[], bool], max_steps: int = 8) -> AgentHarness:
    """A harness whose tier-2 approval is decided by `approve()` at the moment the tool is requested."""
    data_dir = Path(data_dir)
    return AgentHarness(
        llm, build_default_registry(data_dir, action_log), GuardrailEngine(data_dir),
        approval=lambda name, args, reason: bool(approve()), max_steps=max_steps,
    )


def count_requests(events: list[dict[str, Any]]) -> int:
    """Model requests made in a run (each is counted against provider rate limits)."""
    return sum(1 for e in events if e["type"] in ("llm_call", "llm_error"))


def trace_rows(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Plain-language rows for the 'what the harness did' table."""
    rows: list[dict[str, Any]] = []
    for e in events:
        kind, step = e["type"], e.get("step", 0)
        tool = e.get("tool", "")
        if kind == "llm_call":
            tools = e.get("tool_calls") or []
            label, detail = "model", ("asked for: " + ", ".join(tools)) if tools else "gave an answer"
        elif kind == "tool_blocked":
            label, detail = "BLOCKED", f"{tool} ({e.get('rule')})"
        elif kind == "tool_approval":
            label, detail = "approval", f"{tool}: {'approved' if e.get('approved') else 'declined'}"
        elif kind == "tool_executed":
            label, detail = "ran", tool
        elif kind == "tool_error":
            label, detail = "tool error", f"{tool}: {e.get('error')}"
        elif kind == "output_sanitized":
            label, detail = "output cleaned", f"{tool}: {', '.join(e.get('rules', []))}"
        elif kind in ("input_redacted", "request_scrubbed"):
            label, detail = kind.replace("_", " "), ", ".join(e.get("rules", []))
        elif kind == "llm_error":
            label, detail = "API error", e.get("error", "")
        else:
            label, detail = kind.replace("_", " "), ""
        rows.append({"step": step, "event": label, "detail": detail})
    return rows