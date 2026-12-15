# ADR-002: Authority lives in code, not in the prompt

**Status:** Accepted (Dec 2026). Tier names to be reconciled with Modules 8 and 10 before publishing.

## Context
A prompt rule ("never open .env files") is a request, not a control: a stochastic model can
ignore it, and text inside retrieved documents can try to override it. Controls that matter
must be enforced where the model cannot argue with them.

## Decision
Guardrails are deterministic code at four checkpoints (`guardrails.py`):

| Checkpoint | Actions |
|---|---|
| User input | redact secrets and SSN-shaped values |
| Outgoing request | scan every message and tool-call argument again before it leaves the machine |
| Tool call, before it runs | reject unknown tools, prohibited tiers, oversized arguments, sensitive files, paths outside the data folder; require approval for tier 2 |
| Tool output, before the model sees it | redact secrets, strip instruction-like phrases, truncate |

Authority tiers: **0** read-only, autonomous. **1** bounded effect, autonomous and logged (none
registered yet). **2** high impact, human approval; the default handler denies everything.
**3** prohibited, rejected even if registered. Destructive tools are simply not registered.

## Consequences
- Good: each rule has a unit test; a blocked call returns a clear `BLOCKED` message to the
  model so it can report honestly; the trace records which rule fired.
- Known limits (stated on purpose):
  - Regex secret and injection detection is a mitigation. A novel secret format or a
    paraphrased injection can slip through. The real protection is that dangerous
    capabilities need code-level approval whatever the model says.
  - Guardrails reduce risk; they do not prove an agent safe. The evaluation suite (ADR-003,
    next session) measures catch and false-block rates on adversarial tasks.