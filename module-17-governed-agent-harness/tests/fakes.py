"""Scripted stand-in for the LLM so every test is deterministic and offline."""
from __future__ import annotations

import copy
import json

from src.harness.core import LLMResponse, ToolCall


def reply(text: str) -> LLMResponse:
    return LLMResponse(content=text, prompt_tokens=10, completion_tokens=5)


def call(name: str, args: dict | str, call_id: str = "c1") -> LLMResponse:
    raw = args if isinstance(args, str) else json.dumps(args)
    return LLMResponse(content=None, tool_calls=[ToolCall(call_id, name, raw)],
                       prompt_tokens=10, completion_tokens=5)


class ScriptedLLM:
    def __init__(self, script):
        self.script = list(script)
        self.received: list[list[dict]] = []

    def chat(self, messages, tools):
        self.received.append(copy.deepcopy(messages))
        if not self.script:
            raise AssertionError("scripted LLM ran out of responses")
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def all_text_sent(self) -> str:
        return json.dumps(self.received)