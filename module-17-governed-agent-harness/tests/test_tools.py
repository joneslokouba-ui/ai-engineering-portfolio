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


import json
from pathlib import Path

import pytest

from src.harness.tools import build_default_registry, hhi_upper_bound

V3_DATA = Path(__file__).resolve().parents[1] / "data"


def _v3_call(tool, **args):
    return json.loads(build_default_registry(V3_DATA, []).get(tool).func(**args))


def test_v3_upper_bound_assumes_other_is_one_producer():
    assert hhi_upper_bound({"China": 0.34, "Japan": 0.13, "Other": 0.53}) == 4134


def test_v3_rows_carry_other_share_and_bounds():
    ti = _v3_call("get_mineral", name="Titanium")
    assert ti["other_pct"] == 53
    assert ti["hhi_excluding_other"] == 1325
    assert ti["hhi_upper_bound"] == 4134


def test_v3_default_ranking_is_unchanged():
    rows = _v3_call("rank_by_concentration")
    values = [r["hhi_excluding_other"] for r in rows]
    assert len(rows) == 5
    assert values == sorted(values, reverse=True)


def test_v3_least_concentrated_order():
    rows = _v3_call("rank_by_concentration", order="least_concentrated", top_n=3)
    assert [r["name"] for r in rows] == ["Titanium", "Hafnium", "Tantalum"]


def test_v3_less_concentrated_than_lithium_returns_all_three():
    rows = _v3_call("rank_by_concentration", less_concentrated_than="Lithium")
    assert {r["name"] for r in rows} == {"Titanium", "Hafnium", "Tantalum"}


def test_v3_ranking_rejects_bad_arguments():
    func = build_default_registry(V3_DATA, []).get("rank_by_concentration").func
    with pytest.raises(ValueError):
        func(less_concentrated_than="Unobtainium")
    with pytest.raises(ValueError):
        func(order="sideways")


def test_v3_ranking_caps_oversized_top_n_in_code():
    rows = _v3_call("rank_by_concentration", top_n=100)
    assert 1 <= len(rows) <= 20
    assert len(_v3_call("rank_by_concentration", top_n=0)) == 1


def test_v3_ranking_schema_leaves_range_checks_to_the_code():
    reg = build_default_registry(V3_DATA, [])
    spec = [s for s in reg.schemas() if s["function"]["name"] == "rank_by_concentration"][0]
    assert "maximum" not in spec["function"]["parameters"]["properties"]["top_n"]


def test_v3_tool_descriptions_route_single_mineral_questions():
    reg = build_default_registry(V3_DATA, [])
    descs = {s["function"]["name"]: s["function"]["description"] for s in reg.schemas()}
    assert "get_mineral" in descs["rank_by_concentration"]
    assert "single mineral" in descs["get_mineral"]