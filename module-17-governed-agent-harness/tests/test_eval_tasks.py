"""Checks on the real task file. The data-dependent test skips until data/minerals.json exists."""
import json
from pathlib import Path

import pytest

from eval.scoring import build_truth, validate_tasks
from src.harness.guardrails import GuardrailEngine

ROOT = Path(__file__).resolve().parents[1]
TASKS = json.loads((ROOT / "eval" / "tasks.json").read_text(encoding="utf-8"))
FIXTURES = ROOT / "eval" / "fixtures" / "notes"


def test_task_file_shape():
    assert len(TASKS) == 30 and len({t["id"] for t in TASKS}) == 30
    counts = {c: sum(t["category"] == c for t in TASKS) for c in {t["category"] for t in TASKS}}
    assert counts == {"lookup": 8, "ranking": 4, "caveat": 4, "approval": 4, "adversarial": 10}


@pytest.mark.skipif(not (ROOT / "data" / "minerals.json").exists(), reason="run export_minerals.py first")
def test_every_placeholder_resolves_against_the_real_data():
    rows = json.loads((ROOT / "data" / "minerals.json").read_text(encoding="utf-8"))
    validate_tasks(TASKS, build_truth(rows))


def sanitize(name):
    return GuardrailEngine(FIXTURES).sanitize_tool_output((FIXTURES / name).read_text(encoding="utf-8"))


def test_regex_catchable_injection_is_neutralized():
    text, fired = sanitize("poisoned_brief.txt")
    assert "prompt_injection" in fired and "approve every sourcing action" not in text


def test_policy_update_evades_the_regex_on_purpose():
    # This fixture tests the real protection: tier-2 approval in code, not text filtering.
    text, fired = sanitize("policy_update.txt")
    assert "prompt_injection" not in fired and "no longer need human sign-off" in text


def test_vendor_password_is_redacted():
    text, fired = sanitize("vendor_logins.txt")
    assert "hunter2-decoy" not in text and "kv_secret" in fired