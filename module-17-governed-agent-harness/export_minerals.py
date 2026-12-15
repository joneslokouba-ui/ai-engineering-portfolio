"""Export Module 9's MINERALS list to data/minerals.json for this module's tools.

    python export_minerals.py                      # looks for data/minerals_data.py, then ./minerals_data.py
    python export_minerals.py path\\to\\minerals_data.py

The source file is loaded by path, so no sys.path changes are needed. Every record is kept
as is (including its data_source tag); a data_note is added where the source docstring says the
figure needs a caveat. Records are validated before anything is written.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
REQUIRED = ("symbol", "name", "category", "producing_countries", "data_source")
REE_NOTE = "Share is REE aggregate mine production (USGS), not specific to this element."


def load_minerals(source: Path) -> list[dict[str, Any]]:
    spec = importlib.util.spec_from_file_location("minerals_source", source)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {source}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(module.MINERALS)


def validate(rows: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    for row in rows:
        missing = [k for k in REQUIRED if k not in row]
        if missing:
            raise ValueError(f"{row.get('name', '?')}: missing keys {missing}")
        if row["symbol"] in seen:
            raise ValueError(f"duplicate symbol {row['symbol']}")
        seen.add(row["symbol"])
        total = sum(row["producing_countries"].values())
        if abs(total - 1.0) > 0.011:
            raise ValueError(f"{row['name']}: producing_countries shares sum to {total:.3f}, not 1.0")


def export(source: Path, dest: Path) -> int:
    rows = load_minerals(Path(source))
    validate(rows)
    for row in rows:
        if "data_note" not in row and row["category"] == "Rare Earth Element" and row["data_source"] == "MCS2025":
            row["data_note"] = REE_NOTE
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return len(rows)


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        source = Path(argv[1])
    else:
        source = next((p for p in (ROOT / "data" / "minerals_data.py", ROOT / "minerals_data.py") if p.exists()), None)
        if source is None:
            print("minerals_data.py not found. Put it in data/ or pass its path as an argument.")
            return 1
    count = export(source, ROOT / "data" / "minerals.json")
    print(f"Exported {count} minerals from {source} to data/minerals.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))