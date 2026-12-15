# Module 17: Governed Agent Harness

A plain-Python agentic loop with code-level guardrails, built after the DeepLearning.AI short
course *Agent Harness Engineering* (own implementation; the course SDK is not used).

## Status

| Part | State |
|---|---|
| Agentic loop, trace, LLM adapter (ADR-001) | built, unit-tested offline |
| Guardrails: reject / redact / approval (ADR-002) | built, unit-tested |
| Preference memory and history compaction | built, unit-tested |
| Bastion dataset tools (lookup, ranking, caveats) | built, unit-tested; data exported from Module 9 |
| SimPy disruption and RAG tools | not yet |
| Evaluation suite: 30 tasks, repeated runs, decoy secrets (ADR-003) | built and unit-tested; first live run pending |
| Streamlit app (live agent, evaluation results, dataset, design) | built, smoke-tested offline; deployment pending |

`GroqClient` was verified with a live call; the unit tests use a scripted fake model. The
evaluation suite has not yet been run live, so no results are claimed.

## Run the tests (Python 3.11)

```
pip install -r requirements.txt
python -m pytest -q
```

Mark this folder as **Sources Root** in PyCharm. Copy `.env.example` to `.env` and add your key
for live runs.

Export the data once: `python export_minerals.py ..\module-9-bastion\data\minerals_data.py`.
Run the evaluation: `python -m eval.run_eval --runs 3` (see `docs/adr/ADR-003-evaluation.md`).

Run the app: `streamlit run app.py`. The live agent needs `GROQ_API_KEY`; the evaluation and dataset
tabs work without it. For a public deployment set Streamlit secrets `GROQ_API_KEY`, `DEMO_ACCESS_CODE`
and `DEMO_MAX_MESSAGES`, and commit the results files you want shown in `eval/results/`.

See `docs/architecture.md` and `docs/adr/`.