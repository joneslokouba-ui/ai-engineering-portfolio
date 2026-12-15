# ADR-004: A demo app that cannot be turned against its owner

**Status:** Accepted (Dec 2026)

## Context
A public demo of a tool-using agent is an invitation to misuse it and to burn the owner's API
quota (the free tier here allows 100 requests a day).

## Decision
- The live agent runs against a throwaway sandbox that holds fake secrets and poisoned notes, so
  visitors can try attacks safely and the real data folder is never exposed.
- High-impact (tier 2) actions are decided by a sidebar choice, defaulting to Decline, and the
  recorded actions are simulated: no external system exists to change.
- Per-session message cap (`DEMO_MAX_MESSAGES`, default 8) and an optional access code
  (`DEMO_ACCESS_CODE`). Without an API key the Evaluation and Dataset tabs still work.
- The evaluation tab reads saved results and recomputes the numbers from the run records, labelling
  model, date, harness version and excluded API-error runs.

## Consequences and limits
- Approval is a per-message policy, not a mid-run prompt: Streamlit cannot pause a running script
  to wait for a button, and a background-thread design was judged too fragile for a demo.
- A session cap limits abuse per visitor, not across visitors; the access code is the real control
  on a public deployment. The sandbox is rebuilt per server process, not per visitor.