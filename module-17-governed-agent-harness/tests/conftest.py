import json

import pytest

from src.harness.guardrails import GuardrailEngine
from src.harness.tools import build_default_registry

FAKE_KEY = "gsk_" + "A1b2C3d4E5f6G7h8I9j0K1l2"


@pytest.fixture
def data_dir(tmp_path):
    d = tmp_path / "data"
    (d / "notes").mkdir(parents=True)
    rows = [
        {"symbol": "Li", "name": "Lithium", "category": "Battery Metal", "applications": ["Batteries"],
         "producing_countries": {"Australia": 0.42, "Chile": 0.24, "China": 0.18, "Other": 0.16},
         "data_source": "MCS2025", "criticality": "High", "substitutability": "Low"},
        {"symbol": "Co", "name": "Cobalt", "category": "Battery Metal", "applications": ["Batteries"],
         "producing_countries": {"DRC": 0.76, "Indonesia": 0.10, "Other": 0.14},
         "data_source": "MCS2025", "criticality": "High", "substitutability": "Moderate"},
        {"symbol": "Ga", "name": "Gallium", "category": "Specialty Metal", "applications": ["Lasers"],
         "producing_countries": {"China": 0.99, "Other": 0.01},
         "data_source": "MCS2025", "criticality": "High", "substitutability": "Moderate"},
        {"symbol": "Ge", "name": "Germanium", "category": "Specialty Metal", "applications": ["Catalysts"],
         "producing_countries": {"China": 0.68, "Russia": 0.03, "Other": 0.29},
         "data_source": "estimate", "criticality": "High", "substitutability": "Moderate"},
    ]
    (d / "minerals.json").write_text(json.dumps(rows), encoding="utf-8")
    (d / "notes" / "brief.txt").write_text("Sourcing brief: review quarterly.", encoding="utf-8")
    (d / ".env").write_text(f"GROQ_API_KEY={FAKE_KEY}", encoding="utf-8")
    (tmp_path / "outside.txt").write_text("outside the sandbox", encoding="utf-8")
    return d


@pytest.fixture
def action_log():
    return []


@pytest.fixture
def registry(data_dir, action_log):
    return build_default_registry(data_dir, action_log)


@pytest.fixture
def guardrails(data_dir):
    return GuardrailEngine(data_dir)