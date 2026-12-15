import json

import pytest

from export_minerals import export

SOURCE = '''
MINERALS = [
    {"symbol": "Nd", "name": "Neodymium", "category": "Rare Earth Element",
     "producing_countries": {"China": 0.69, "USA": 0.13, "Australia": 0.07, "Myanmar": 0.06, "Other": 0.05},
     "data_source": "MCS2025"},
    {"symbol": "Pt", "name": "Platinum", "category": "Platinum Group Metal",
     "producing_countries": {"South Africa": 0.71, "Russia": 0.12, "Other": 0.17},
     "data_source": "estimate"},
]
'''


def write_source(tmp_path, text=SOURCE):
    path = tmp_path / "minerals_data.py"
    path.write_text(text, encoding="utf-8")
    return path


def test_export_writes_json_and_ree_note(tmp_path):
    dest = tmp_path / "out" / "minerals.json"
    assert export(write_source(tmp_path), dest) == 2
    rows = json.loads(dest.read_text(encoding="utf-8"))
    assert rows[0]["data_source"] == "MCS2025" and "REE aggregate" in rows[0]["data_note"]
    assert "data_note" not in rows[1]


def test_export_rejects_shares_that_do_not_sum_to_one(tmp_path):
    bad = SOURCE.replace('"Other": 0.17', '"Other": 0.40')
    with pytest.raises(ValueError, match="sum"):
        export(write_source(tmp_path, bad), tmp_path / "m.json")


def test_export_rejects_missing_keys(tmp_path):
    bad = SOURCE.replace('"data_source": "estimate"', '"note": "x"')
    with pytest.raises(ValueError, match="missing keys"):
        export(write_source(tmp_path, bad), tmp_path / "m.json")


def test_export_rejects_duplicate_symbols(tmp_path):
    bad = SOURCE.replace('"symbol": "Pt"', '"symbol": "Nd"')
    with pytest.raises(ValueError, match="duplicate"):
        export(write_source(tmp_path, bad), tmp_path / "m.json")