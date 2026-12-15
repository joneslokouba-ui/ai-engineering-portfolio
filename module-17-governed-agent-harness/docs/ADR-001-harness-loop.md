# ADR-001: A hand-built agentic loop behind a provider-agnostic interface

**Status:** Accepted (Dec 2026)

## Context
An agent harness is the code around an LLM: the request/response loop, tool execution,
guardrails and memory. Modules 1-2 used LangGraph, which hides the loop. This module needs
the loop visible, so that every guardrail checkpoint and every trace event is explicit.

## Decision
- Write the loop in plain Python (`src/harness/loop.py`), about 150 lines.
- Talk to the model only through a small `LLMClient` protocol (`core.py`): messages and tool
  schemas in, text and/or tool calls out. `GroqClient` is one adapter (default model
  `openai/gpt-oss-120b`, overridable with `GROQ_MODEL`). Tests use a scripted fake, so the whole
  suite runs offline and deterministically.
- Tool calls run one at a time (`parallel_tool_calls=False`, the setting that kept Groq tool use
  stable in earlier modules), and the loop has a hard step budget.
- Every action (LLM call, blocked call, approval, execution, redaction, compaction) is written
  to a structured `Trace`, exportable as JSONL for the evaluation suite.

## Consequences
- Good: behaviour is testable without a network; guardrails sit at named checkpoints; a model
  swap is a one-line change.
- Cost: no framework features for free (streaming, retries, parallel calls). Accepted for now.
- Limit: only Groq is implemented and it has not been exercised against the live API in the
  test suite; live behaviour is covered by the evaluation module, not by unit tests.