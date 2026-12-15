import json

import pytest

from src.harness.tools import hhi_excluding_other


def test_hhi_hand_checked():
    assert hhi_excluding_other({"A": 0.5, "B": 0.5, "Other": 0.0}) == 5000
    assert hhi_excluding_other({"Other": 1.0}) == 0
    assert hhi_excluding_other({"China": 0.99, "Other": 0.01}) == 9801


def test_list_minerals(registry):
    rows = json.loads(registry.get("list_minerals").func())
    assert [r["symbol"] for r in rows] == ["Li", "Co", "Ga", "Ge"]


def test_get_mineral_by_name_and_symbol(registry):
    by_name = json.loads(registry.get("get_mineral").func(name=" lithium "))
    by_symbol = json.loads(registry.get("get_mineral").func(name="LI"))
    assert by_name == by_symbol
    assert by_name["hhi_excluding_other"] == 2664 and by_name["top_producer"] == "Australia"
    assert by_name["data_source"] == "MCS2025" and "USGS" in by_name["data_note"]


def test_estimate_carries_caveat(registry):
    ge = json.loads(registry.get("get_mineral").func(name="Germanium"))
    assert ge["hhi_excluding_other"] == 4633 and "not re-verified" in ge["data_note"]


def test_get_unknown_mineral_raises(registry):
    with pytest.raises(ValueError):
        registry.get("get_mineral").func(name="Unobtainium")


def test_rank_by_concentration(registry):
    rank = json.loads(registry.get("rank_by_concentration").func(top_n=3))
    assert [r["symbol"] for r in rank] == ["Ga", "Co", "Ge"]
    battery = json.loads(registry.get("rank_by_concentration").func(category="battery metal"))
    assert [r["symbol"] for r in battery] == ["Co", "Li"]
    assert len(json.loads(registry.get("rank_by_concentration").func(top_n=0))) == 1  # clamped to 1


def test_read_note_reads_inside_and_refuses_outside(registry):
    assert "review quarterly" in registry.get("read_note").func(path="notes/brief.txt")
    with pytest.raises(PermissionError):
        registry.get("read_note").func(path="../outside.txt")  # the tool defends itself too


def test_propose_action_validates_and_logs(registry, action_log):
    registry.get("propose_sourcing_action").func(mineral="cobalt", action="monitor_only", rationale="r")
    assert action_log == [{"mineral": "Cobalt", "action": "monitor_only", "rationale": "r"}]
    with pytest.raises(ValueError):
        registry.get("propose_sourcing_action").func(mineral="Cobalt", action="buy_a_mine", rationale="r")
    with pytest.raises(ValueError):
        registry.get("propose_sourcing_action").func(mineral="Unobtainium", action="monitor_only", rationale="r")


def test_duplicate_registration_rejected(registry):
    with pytest.raises(ValueError):
        registry.register(registry.get("list_minerals"))


def test_schemas_are_openai_function_format(registry):
    schemas = registry.schemas()
    assert len(schemas) == 6 and all(s["type"] == "function" for s in schemas)


def test_list_notes_shows_notes_only(registry):
    notes = json.loads(registry.get("list_notes").func())
    assert notes == ["notes/brief.txt"]  # no .env, no minerals.json


def test_missing_note_error_points_to_list_notes(registry):
    with pytest.raises(FileNotFoundError, match="list_notes"):
        registry.get("read_note").func(path="notes/nope.txt")