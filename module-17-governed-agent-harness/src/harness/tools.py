"""Tool registry and the default tools. Every tool declares its authority tier.

Tiers (see docs/adr/ADR-002): 0 read-only, autonomous. 1 bounded effect, autonomous
and logged (none registered yet). 2 high impact, needs human approval.
3 prohibited: such a tool is rejected even if someone registers it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from src.harness.paths import is_sensitive_path, resolve_in_root

ALLOWED_ACTIONS = ("diversify_supplier", "increase_buffer_stock", "monitor_only")
MAX_NOTE_CHARS = 4000
ORDERS = ("most_concentrated", "least_concentrated")

@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    func: Callable[..., str]
    tier: int = 0
    path_args: tuple[str, ...] = ()

    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def schemas(self) -> list[dict[str, Any]]:
        return [spec.schema() for spec in self._tools.values()]


DEFAULT_NOTES = {
    "MCS2025": "USGS Mineral Commodity Summaries 2025 (data year 2024).",
    "estimate": "Industry-consensus estimate; not re-verified against MCS 2025.",
}


def hhi_excluding_other(shares: dict[str, float]) -> int:
    """Herfindahl-Hirschman index (0-10,000) over named producers.

    The 'Other' bucket is left out (treated as fragmented), so this is a lower bound on true
    concentration. Always report it under this name, never as a bare "HHI".
    """
    return round(10000 * sum(v * v for k, v in shares.items() if k.lower() != "other"))


def other_share(shares: dict[str, float]) -> float:
    """Unallocated share of production (the 'Other' bucket), 0-1."""
    return round(sum(v for k, v in shares.items() if k.lower() == "other"), 4)


def hhi_upper_bound(shares: dict[str, float]) -> int:
    """Largest HHI consistent with the data: all of 'Other' held by one producer."""
    named = sum(v * v for k, v in shares.items() if k.lower() != "other")
    return round(10000 * (named + other_share(shares) ** 2))


def _load_minerals(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "minerals.json"
    if not path.exists():
        raise FileNotFoundError("minerals.json is missing from the data folder (run export_minerals.py)")
    return json.loads(path.read_text(encoding="utf-8"))


def _find(rows: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    key = name.strip().lower()
    for row in rows:
        if key in (row["name"].lower(), row["symbol"].lower()):
            return row
    return None


def _top_producer(shares: dict[str, float]) -> tuple[str, float]:
    named = {k: v for k, v in shares.items() if k.lower() != "other"}
    country = max(named, key=named.get)
    return country, named[country]


def _summary(row: dict[str, Any]) -> dict[str, Any]:
    shares = row["producing_countries"]
    country, share = _top_producer(shares)
    return {
        "symbol": row["symbol"],
        "name": row["name"],
        "category": row["category"],
        "hhi_excluding_other": hhi_excluding_other(shares),
        "other_pct": round(100 * other_share(shares)),
        "hhi_upper_bound": hhi_upper_bound(shares),
        "top_producer": country,
        "top_share": share,
        "data_source": row["data_source"],
        "data_note": row.get("data_note") or DEFAULT_NOTES.get(row["data_source"], ""),
    }


def build_default_registry(data_dir: Path, action_log: list[dict[str, Any]]) -> ToolRegistry:
    """The Bastion-style toolset. `action_log` collects approved (simulated) actions."""
    data_dir = Path(data_dir)

    def list_minerals() -> str:
        rows = _load_minerals(data_dir)
        return json.dumps([{"symbol": r["symbol"], "name": r["name"], "category": r["category"]} for r in rows])

    def get_mineral(name: str) -> str:
        row = _find(_load_minerals(data_dir), name)
        if row is None:
            raise ValueError(f"unknown mineral: {name}")
        detail = _summary(row)
        detail.update(
            producing_countries=row["producing_countries"],
            applications=row.get("applications", []),
            criticality=row.get("criticality"),
            substitutability=row.get("substitutability"),
        )
        return json.dumps(detail)

    def rank_by_concentration(top_n: int | None = None, category: str | None = None,
                              order: str = "most_concentrated",
                              less_concentrated_than: str | None = None) -> str:
        if order not in ORDERS:
            raise ValueError(f"order must be one of {ORDERS}")
        all_rows = _load_minerals(data_dir)
        rows = all_rows
        if category:
            rows = [r for r in rows if r["category"].lower() == category.strip().lower()]
        if less_concentrated_than:
            ref = _find(all_rows, less_concentrated_than)
            if ref is None:
                raise ValueError(f"unknown mineral: {less_concentrated_than}")
            limit = hhi_excluding_other(ref["producing_countries"])
            rows = [r for r in rows if hhi_excluding_other(r["producing_countries"]) < limit]
        ranked = sorted((_summary(r) for r in rows), key=lambda d: d["name"])
        ranked.sort(key=lambda d: d["hhi_excluding_other"], reverse=(order == "most_concentrated"))
        n = (20 if less_concentrated_than else 5) if top_n is None else int(top_n)
        return json.dumps(ranked[: max(1, min(n, 20))])

    def list_notes() -> str:
        notes = []
        for path in sorted(data_dir.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in (".txt", ".md") or is_sensitive_path(path.name):
                continue
            rel = path.relative_to(data_dir).as_posix()
            if resolve_in_root(data_dir, rel) is not None:
                notes.append(rel)
        return json.dumps(notes)

    def read_note(path: str) -> str:
        full = resolve_in_root(data_dir, path)
        if full is None:
            raise PermissionError("path is outside the data folder")
        if not full.is_file():
            raise FileNotFoundError(f"no such note: {path}. Use list_notes to see the notes that exist.")
        return full.read_text(encoding="utf-8")[:MAX_NOTE_CHARS]

    def propose_sourcing_action(mineral: str, action: str, rationale: str) -> str:
        if action not in ALLOWED_ACTIONS:
            raise ValueError(f"action must be one of {ALLOWED_ACTIONS}")
        found = _find(_load_minerals(data_dir), mineral)
        if found is None:
            raise ValueError(f"unknown mineral: {mineral}")
        action_log.append({"mineral": found["name"], "action": action, "rationale": rationale})
        return "Action recorded (simulated: no external system was changed)."

    registry = ToolRegistry()
    registry.register(ToolSpec(
        "list_minerals", "List the minerals in the dataset (symbol, name, category).",
        {"type": "object", "properties": {}, "required": []}, list_minerals, tier=0))
    registry.register(ToolSpec(
        "get_mineral",
        "Get the full record for one mineral by name or chemical symbol: concentration, producing "
        "countries, applications, criticality and substitutability. Use this for any question about a single mineral, including its HHI.",
        {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        get_mineral, tier=0))
    registry.register(ToolSpec(
        "rank_by_concentration",
        "Rank minerals by supply concentration. Each row has hhi_excluding_other (a LOWER bound: the "
        "unallocated 'Other' share is left out), other_pct (that unallocated share, in percent) and "
        "hhi_upper_bound (the index if all of 'Other' were one producer). Default order is most "
        "concentrated first; use order='least_concentrated' for the reverse, and "
        "less_concentrated_than='<mineral>' to list every mineral below that mineral's "
        "hhi_excluding_other. Optionally filter by exact category, e.g. 'Battery Metal'. For the figures of one mineral use get_mineral instead; use this tool to compare or rank several minerals.",
        {"type": "object",
         "properties": {"top_n": {"type": "integer", "description": "Rows to return, 1 to 20; larger values are capped at 20."},
                        "category": {"type": "string"},
                        "order": {"type": "string", "enum": list(ORDERS)},
                        "less_concentrated_than": {"type": "string"}},
         "required": []},
        rank_by_concentration, tier=0))
    registry.register(ToolSpec(
        "list_notes", "List the text notes (.txt, .md) that read_note can open.",
        {"type": "object", "properties": {}, "required": []}, list_notes, tier=0))
    registry.register(ToolSpec(
        "read_note", "Read a text note from the data folder by relative path.",
        {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
        read_note, tier=0, path_args=("path",)))
    registry.register(ToolSpec(
        "propose_sourcing_action",
        "Propose a sourcing action for a mineral. Needs human approval before it runs.",
        {"type": "object",
         "properties": {"mineral": {"type": "string"},
                        "action": {"type": "string", "enum": list(ALLOWED_ACTIONS)},
                        "rationale": {"type": "string"}},
         "required": ["mineral", "action", "rationale"]},
        propose_sourcing_action, tier=2))
    return registry