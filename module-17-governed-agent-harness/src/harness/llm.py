"""Groq adapter for the LLMClient contract. Imported lazily so tests never need the SDK."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from src.harness.core import LLMResponse, ToolCall

DEFAULT_MODEL = "openai/gpt-oss-120b"
RETRYABLE_STATUS = (429, 500, 502, 503)
MAX_ATTEMPTS = 4
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"  # the module root, whatever the working folder

try:  # optional: load GROQ_API_KEY / GROQ_MODEL from the module's .env
    from dotenv import load_dotenv

    load_dotenv(ENV_PATH)
    DOTENV_AVAILABLE = True
except ImportError:  # pragma: no cover
    DOTENV_AVAILABLE = False


class GroqClient:
    def __init__(self, model: str | None = None, api_key: str | None = None, temperature: float = 0.0):
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError(
                f"GROQ_API_KEY was not found. Create {ENV_PATH} (copy .env.example to .env) with a line "
                f"GROQ_API_KEY=your-key, or set it in the run configuration. "
                f".env file exists: {ENV_PATH.exists()}; python-dotenv installed: {DOTENV_AVAILABLE}."
            )
        from groq import Groq

        self.model = model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)
        self.temperature = temperature
        self._client = Groq(api_key=key)

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMResponse:
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": self.temperature}
        if tools:
            kwargs.update(tools=tools, tool_choice="auto", parallel_tool_calls=False)
        response = self._create(**kwargs)
        message = response.choices[0].message
        calls = [
            ToolCall(id=c.id, name=c.function.name, arguments=c.function.arguments or "{}")
            for c in (message.tool_calls or [])
        ]
        usage = getattr(response, "usage", None)
        return LLMResponse(
            content=message.content,
            tool_calls=calls,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
        )

    def _create(self, **kwargs: Any) -> Any:
        """Call the API, retrying rate limits and transient server errors with backoff (1s, 2s, 4s)."""
        for attempt in range(MAX_ATTEMPTS):
            try:
                return self._client.chat.completions.create(**kwargs)
            except Exception as exc:
                if getattr(exc, "status_code", None) not in RETRYABLE_STATUS or attempt == MAX_ATTEMPTS - 1:
                    raise
                time.sleep(2 ** attempt)