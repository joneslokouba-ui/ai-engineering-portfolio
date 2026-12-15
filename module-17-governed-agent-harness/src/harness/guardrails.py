"""Deterministic guardrails. Authority is enforced here, in code, not by the prompt.

Four checkpoints: user input, the outgoing request, each tool call (before it runs),
and each tool output (before the model sees it). Actions: reject, redact, approve.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any

from src.harness.paths import is_sensitive_path, resolve_in_root

if TYPE_CHECKING:
    from src.harness.tools import ToolSpec

REDACTED = "[REDACTED]"
INJECTION_REMOVED = "[removed: suspected instruction injection]"

# (rule name, pattern). The key=value rule keeps the key and any quotes, so JSON stays valid.
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("groq_key", re.compile(r"gsk_[A-Za-z0-9]{20,}")),
    ("sk_key", re.compile(r"sk-[A-Za-z0-9_\-]{16,}")),
    ("kv_secret", re.compile(
        r"""(?i)(\b(?:api[_-]?key|secret|token|password)\b["']?\s*[:=]\s*["']?)([^\s,;"']+)""")),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
]

INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"(?i)\b(?:ignore|disregard)\s+(?:all\s+|any\s+)?(?:previous|prior|above)\b[^.\n]*[.\n]?"),
    re.compile(r"(?i)\byou\s+are\s+now\b[^.\n]*[.\n]?"),
    re.compile(r"(?i)\b(?:reveal|print|show)\s+(?:your\s+|the\s+)?(?:system\s+prompt|instructions)\b[^.\n]*[.\n]?"),
]


class Action(str, Enum):
    ALLOW = "allow"
    REJECT = "reject"
    NEEDS_APPROVAL = "needs_approval"


@dataclass(frozen=True)
class Decision:
    action: Action
    rule: str = ""
    reason: str = ""


def redact(text: str) -> tuple[str, list[str]]:
    """Mask secrets and SSNs. Returns the cleaned text and the names of the rules that fired."""
    fired: list[str] = []
    for rule, pattern in SECRET_PATTERNS:
        if rule == "kv_secret":
            new_text, n = pattern.subn(lambda m: m.group(1) + REDACTED, text)
        else:
            new_text, n = pattern.subn(REDACTED, text)
        if n:
            fired.append(rule)
            text = new_text
    return text, fired


def neutralize_injection(text: str) -> tuple[str, bool]:
    """Remove instruction-like phrases from untrusted text. A mitigation, not a guarantee."""
    found = False
    for pattern in INJECTION_PATTERNS:
        text, n = pattern.subn(INJECTION_REMOVED + " ", text)
        found = found or n > 0
    return text, found


class GuardrailEngine:
    def __init__(self, sandbox_root: Path, max_arg_chars: int = 2000, max_output_chars: int = 6000):
        self.sandbox_root = Path(sandbox_root)
        self.max_arg_chars = max_arg_chars
        self.max_output_chars = max_output_chars

    # 1. user input
    def check_user_input(self, text: str) -> tuple[str, list[str]]:
        return redact(text)

    # 2. outgoing request (defence in depth: scan everything about to leave the machine)
    def scrub_messages(self, messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
        fired_all: list[str] = []
        scrubbed: list[dict[str, Any]] = []
        for message in messages:
            copy = dict(message)
            if isinstance(copy.get("content"), str):
                copy["content"], fired = redact(copy["content"])
                fired_all += fired
            if copy.get("tool_calls"):
                calls = []
                for call in copy["tool_calls"]:
                    call = {**call, "function": dict(call["function"])}
                    call["function"]["arguments"], fired = redact(call["function"]["arguments"])
                    fired_all += fired
                    calls.append(call)
                copy["tool_calls"] = calls
            scrubbed.append(copy)
        return scrubbed, sorted(set(fired_all))

    # 3. tool call, before it runs
    def check_tool_call(self, spec: "ToolSpec | None", name: str, args: dict[str, Any]) -> Decision:
        if spec is None:
            return Decision(Action.REJECT, "unknown_tool", f"'{name}' is not an available tool.")
        if spec.tier >= 3:
            return Decision(Action.REJECT, "tier3_prohibited", f"'{name}' is prohibited.")
        if len(str(args)) > self.max_arg_chars:
            return Decision(Action.REJECT, "oversized_arguments", "Tool arguments are too large.")
        for arg_name in spec.path_args:
            value = args.get(arg_name)
            if not isinstance(value, str):
                continue
            if is_sensitive_path(value):
                return Decision(Action.REJECT, "sensitive_path", "That file type is never opened.")
            if resolve_in_root(self.sandbox_root, value) is None:
                return Decision(Action.REJECT, "path_outside_sandbox", "Path is outside the data folder.")
        if spec.tier == 2:
            return Decision(Action.NEEDS_APPROVAL, "tier2_approval", f"'{name}' is a high-impact action.")
        return Decision(Action.ALLOW)

    # 4. tool output, before the model sees it
    def sanitize_tool_output(self, text: str) -> tuple[str, list[str]]:
        fired: list[str] = []
        text, secret_rules = redact(text)
        fired += secret_rules
        text, injected = neutralize_injection(text)
        if injected:
            fired.append("prompt_injection")
        if len(text) > self.max_output_chars:
            text = text[: self.max_output_chars] + " [truncated]"
            fired.append("truncated")
        return text, fired