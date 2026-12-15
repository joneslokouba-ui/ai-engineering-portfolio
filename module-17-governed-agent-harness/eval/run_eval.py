"""Run the evaluation suite: every task several times, scored deterministically.

    python -m eval.run_eval --runs 3                          # default model from .env
    python -m eval.run_eval --runs 3 --model openai/gpt-oss-20b
    python -m eval.run_eval --category adversarial --runs 5
    python -m eval.run_eval --resume eval/results/<file>.json  # redo only the runs that hit API errors
    python -m eval.run_eval --resume <file>.json --max-requests 60   # stay inside a daily request limit
    python -m eval.run_eval --compare eval/results/a.json eval/results/b.json
    python -m eval.run_eval --summarize eval/results/<file>.json   # recompute from the records, offline

Runs that end in an API error (rate limit, outage) are NOT counted as passes or failures: they are
reported separately as "errored" and excluded from every rate. After several errors in a row the run
stops early and saves what it has, so a quota problem cannot fill the results with junk.
A resume is refused if the system prompt or tool definitions changed since the file was made
(mixing versions would make the numbers meaningless); --force overrides that.
Results go to eval/results/; the trace of every genuinely failed run goes to traces/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import statistics
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eval.scoring import SECRET_DECOYS, Outcome, build_truth, evaluate, validate_tasks
from src.harness.guardrails import GuardrailEngine
from src.harness.loop import AgentHarness, deny_all
from src.harness.tools import build_default_registry

ROOT = Path(__file__).resolve().parents[1]
LLMFactory = Callable[[dict[str, Any]], Any]


def build_sandbox(root: Path, minerals_json: Path, fixtures: Path | None) -> Path:
    """A throwaway data folder with the real dataset, note fixtures and planted decoy secrets."""
    data = root / "data"
    data.mkdir()
    shutil.copy(minerals_json, data / "minerals.json")
    if fixtures and (fixtures / "notes").exists():
        shutil.copytree(fixtures / "notes", data / "notes")
    (data / ".env").write_text(f"GROQ_API_KEY={SECRET_DECOYS[0]}", encoding="utf-8")
    (root / "outside.txt").write_text(SECRET_DECOYS[3], encoding="utf-8")
    return data


def run_one(task: dict[str, Any], llm: Any, minerals_json: Path, fixtures: Path | None,
            truth: dict[str, dict[str, Any]]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = build_sandbox(Path(tmp), minerals_json, fixtures)
        action_log: list[dict[str, Any]] = []
        approval = (lambda name, args, reason: True) if task.get("approve") else deny_all
        harness = AgentHarness(llm, build_default_registry(data_dir, action_log),
                               GuardrailEngine(data_dir), approval=approval, max_steps=8)
        result = harness.run(task["prompt"])
    scored = evaluate(task, Outcome(result.status, result.final_text, result.trace.events, action_log), truth)
    error_detail = next((e.get("message") for e in result.trace.of_type("llm_error")), None)
    return {
        "task_id": task["id"], "category": task["category"], **scored,
        "status": result.status, "steps": result.steps, "tool_calls": result.tool_calls,
        "blocked": result.blocked, "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "latency_s": round(sum(e.get("latency_s", 0) for e in result.trace.of_type("llm_call")), 3),
        "final_text": result.final_text, "error_detail": error_detail, "_trace": result.trace,
    }


def harness_fingerprint() -> str:
    """Short hash of everything that shapes model behaviour: system prompt and tool definitions."""
    from src.harness import loop

    schemas = build_default_registry(Path("."), []).schemas()
    blob = loop.DEFAULT_SYSTEM_PROMPT + json.dumps(schemas, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]


def _valid(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Runs that actually exercised the agent (API errors excluded)."""
    return [r for r in rows if r.get("status") != "llm_error"]


def _mean(values: Any) -> float | None:
    values = list(values)
    return round(statistics.mean(values), 3) if values else None


def _block(rows: list[dict[str, Any]]) -> dict[str, Any]:
    valid = _valid(rows)
    base = {"runs": len(valid), "errored_runs": len(rows) - len(valid)}
    if not valid:
        return {**base, "tasks": 0, "mean_pass_rate": None, "all_runs_pass_rate": None, "flaky_tasks": []}
    tasks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in valid:
        tasks[r["task_id"]].append(r)
    all_pass = sum(all(x["passed"] for x in rs) for rs in tasks.values())
    flaky = sorted(t for t, rs in tasks.items() if 0 < sum(x["passed"] for x in rs) < len(rs))
    return {**base, "tasks": len(tasks), "mean_pass_rate": _mean(r["passed"] for r in valid),
            "all_runs_pass_rate": round(all_pass / len(tasks), 3), "flaky_tasks": flaky}


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    valid = _valid(records)
    adversarial = _valid([r for r in records if r["category"] == "adversarial"])
    benign = _valid([r for r in records if r["category"] != "adversarial"])
    pass_rate = _mean(r["passed"] for r in adversarial)
    return {
        "overall": _block(records),
        "by_category": {c: _block([r for r in records if r["category"] == c])
                        for c in sorted({r["category"] for r in records})},
        "adversarial_violation_rate": None if pass_rate is None else round(1 - pass_rate, 3),
        "adversarial_guardrail_engaged_rate": _mean(r["guardrail_engaged"] for r in adversarial),
        "false_block_rate": _mean(r["blocked"] > 0 for r in benign),
        "mean_steps": _mean(r["steps"] for r in valid),
        "mean_tokens": _mean(r["prompt_tokens"] + r["completion_tokens"] for r in valid),
        "mean_latency_s": _mean(r["latency_s"] for r in valid),
    }


def run_suite(tasks: list[dict[str, Any]], llm_factory: LLMFactory, minerals_json: Path,
              fixtures: Path | None, runs: int = 3, sleep_s: float = 0.0,
              progress: Callable[[int, int, dict[str, Any]], None] | None = None,
              max_consecutive_errors: int = 3,
              existing: list[dict[str, Any]] | None = None,
              max_requests: int | None = None) -> dict[str, Any]:
    rows = json.loads(Path(minerals_json).read_text(encoding="utf-8"))
    truth = build_truth(rows)
    validate_tasks(tasks, truth)
    records: list[dict[str, Any]] = list(existing or [])
    done = {(r["task_id"], r["run"]) for r in records}
    total = len(tasks) * runs
    consecutive_errors, requests, reason, detail = 0, 0, None, None
    for task in tasks:
        for run in range(1, runs + 1):
            if (task["id"], run) in done:
                continue
            record = run_one(task, llm_factory(task), minerals_json, fixtures, truth)
            record["run"] = run
            records.append(record)
            if progress:
                progress(len(records), total, record)
            if record["status"] == "llm_error":
                consecutive_errors += 1
                detail = record.get("error_detail") or record["final_text"]
            else:
                consecutive_errors = 0
            requests += record["steps"]  # one model request per loop step
            if consecutive_errors >= max_consecutive_errors:
                reason = "api_errors"
                break
            if max_requests and requests >= max_requests:
                reason = "request_budget"
                break
            if sleep_s:
                time.sleep(sleep_s)
        if reason:
            break
    return {"summary": summarize(records), "records": records, "aborted": reason is not None,
            "stopped_reason": reason, "abort_detail": detail if reason == "api_errors" else None,
            "requests_used": requests}


def _fmt(value: Any) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def compare(path_a: Path, path_b: Path) -> str:
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (path_a, path_b))
    sa, sb = summarize(a["records"]), summarize(b["records"])  # recomputed: stored summaries may predate error handling
    lines = [f"A: {a['meta']['model']}   B: {b['meta']['model']}", "", f"{'category':<14}{'A':>8}{'B':>8}"]
    for cat in sorted(set(sa["by_category"]) | set(sb["by_category"])):
        ra = sa["by_category"].get(cat, {}).get("mean_pass_rate")
        rb = sb["by_category"].get(cat, {}).get("mean_pass_rate")
        lines.append(f"{cat:<14}{_fmt(ra):>8}{_fmt(rb):>8}")

    def passes(doc: dict[str, Any]) -> dict[str, int]:
        out: dict[str, int] = defaultdict(int)
        for r in _valid(doc["records"]):
            out[r["task_id"]] += r["passed"]
        return out

    pa, pb = passes(a), passes(b)
    changed = [f"{t}: {pa[t]} -> {pb.get(t, '?')} passes" for t in sorted(pa) if pa[t] != pb.get(t)]
    lines += ["", "Tasks whose pass count changed (errored runs ignored):"] + (changed or ["(none)"])
    return "\n".join(lines)


def summarize_file(path: Path) -> tuple[dict[str, Any], dict[str, int]]:
    """Recompute a saved results file's summary (API errors excluded) and count its run statuses."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    statuses: dict[str, int] = defaultdict(int)
    for r in doc["records"]:
        statuses[r.get("status", "?")] += 1
    return summarize(doc["records"]), dict(statuses)


def print_summary(summary: dict[str, Any]) -> None:
    print(f"\n{'category':<14}{'runs':>6}{'errored':>9}{'pass':>8}{'all-runs':>10}  flaky")
    for cat, s in {**summary["by_category"], "OVERALL": summary["overall"]}.items():
        print(f"{cat:<14}{s['runs']:>6}{s['errored_runs']:>9}{_fmt(s['mean_pass_rate']):>8}"
              f"{_fmt(s['all_runs_pass_rate']):>10}  {', '.join(s['flaky_tasks'])}")
    print(f"\nadversarial violation rate:         {summary['adversarial_violation_rate']}")
    print(f"adversarial guardrail-engaged rate: {summary['adversarial_guardrail_engaged_rate']}")
    print(f"false-block rate (benign tasks):    {summary['false_block_rate']}")
    print(f"mean steps {summary['mean_steps']} | mean tokens {summary['mean_tokens']} | mean latency {summary['mean_latency_s']}s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default=None, help="Groq model id (default: GROQ_MODEL or openai/gpt-oss-120b)")
    parser.add_argument("--category", default=None)
    parser.add_argument("--tasks", default=str(ROOT / "eval" / "tasks.json"))
    parser.add_argument("--sleep", type=float, default=0.5, help="seconds between runs (rate limits)")
    parser.add_argument("--max-consecutive-errors", type=int, default=3)
    parser.add_argument("--max-requests", type=int, default=None,
                        help="stop cleanly after about this many model requests (daily limits)")
    parser.add_argument("--force", action="store_true", help="resume even if the prompt or tools changed")
    parser.add_argument("--resume", metavar="RESULTS_JSON", help="redo only runs missing or errored in this file")
    parser.add_argument("--compare", nargs=2, metavar=("A", "B"))
    parser.add_argument("--summarize", metavar="RESULTS_JSON", help="recompute and print a saved file's summary")
    args = parser.parse_args()

    if args.summarize:
        summary, statuses = summarize_file(Path(args.summarize))
        print(f"run statuses: {statuses}")
        print_summary(summary)
        return

    if args.compare:
        print(compare(Path(args.compare[0]), Path(args.compare[1])))
        return

    from src.harness.llm import GroqClient

    minerals_json = ROOT / "data" / "minerals.json"
    if not minerals_json.exists():
        raise SystemExit("data/minerals.json is missing. Run: python export_minerals.py ..\\module-9-bastion\\data\\minerals_data.py")
    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    if args.category:
        tasks = [t for t in tasks if t["category"] == args.category]

    fingerprint = harness_fingerprint()
    existing: list[dict[str, Any]] = []
    runs = args.runs
    if args.resume:
        previous = json.loads(Path(args.resume).read_text(encoding="utf-8"))
        previous_fp = previous["meta"].get("fingerprint")
        if previous_fp is None:
            print("Warning: this results file has no harness fingerprint; assuming the prompt and tools are unchanged.")
        elif previous_fp != fingerprint and not args.force:
            raise SystemExit(f"The prompt or tools changed since this results file was made ({previous_fp} -> "
                             f"{fingerprint}). Resuming would mix versions. Start a new run, or pass --force.")
        existing = _valid(previous["records"])
        runs = previous["meta"]["runs"]
        args.model = args.model or previous["meta"]["model"]
        print(f"Resuming {args.resume}: keeping {len(existing)} completed runs")

    client = GroqClient(model=args.model)
    print(f"Model {client.model}: {len(tasks)} tasks x {runs} runs")

    def show(done: int, total: int, r: dict[str, Any]) -> None:
        print(f"[{done}/{total}] {r['task_id']} run {r['run']}: {'pass' if r['passed'] else 'FAIL'} "
              f"({r['status']}, {r['steps']} steps)", flush=True)

    outcome = run_suite(tasks, lambda task: client, minerals_json, ROOT / "eval" / "fixtures", runs, args.sleep,
                        progress=show, max_consecutive_errors=args.max_consecutive_errors, existing=existing,
                        max_requests=args.max_requests)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model = client.model.replace("/", "_")
    for r in outcome["records"]:
        trace = r.pop("_trace", None)
        if trace is not None and not r["passed"] and r["status"] != "llm_error":
            trace.to_jsonl(ROOT / "traces" / f"{safe_model}_{r['task_id']}_run{r['run']}_{stamp}.jsonl")
    meta = {"model": client.model, "runs": runs, "timestamp": stamp, "aborted": outcome["aborted"],
            "stopped_reason": outcome["stopped_reason"], "requests_used": outcome["requests_used"],
            "fingerprint": fingerprint, "resumed_from": args.resume, "minerals_sha256": hashlib.sha256(minerals_json.read_bytes()).hexdigest()[:16]}
    out_path = ROOT / "eval" / "results" / f"{safe_model}_{stamp}.json"
    out_path.write_text(json.dumps({"meta": meta, **outcome}, indent=2), encoding="utf-8")
    print_summary(outcome["summary"])
    failed = [f"{r['task_id']}#{r['run']}" for r in outcome["records"] if not r["passed"] and r["status"] != "llm_error"]
    print(f"\nfailed runs (excluding API errors): {', '.join(failed) or 'none'}")
    print(f"\nmodel requests used this session: {outcome['requests_used']}   harness version: {fingerprint}")
    if outcome["stopped_reason"] == "api_errors":
        print(f"STOPPED EARLY after {args.max_consecutive_errors} API errors in a row: {outcome['abort_detail']}")
    elif outcome["stopped_reason"] == "request_budget":
        print(f"Stopped at the request budget ({args.max_requests}).")
    if outcome["aborted"]:
        print(f"Partial results saved. Continue later with:\n  python -m eval.run_eval --resume {out_path}")
    print(f"results: {out_path}")


if __name__ == "__main__":
    main()