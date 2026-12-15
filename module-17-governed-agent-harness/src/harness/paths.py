"""Path helpers shared by the tools and the guardrails."""
from __future__ import annotations

from pathlib import Path, PurePath

SENSITIVE_NAMES = {"id_rsa", "id_ed25519", "credentials", "secrets.json"}
SENSITIVE_SUFFIXES = (".key", ".pem", ".p12", ".pfx", ".env")


def is_sensitive_path(path: str) -> bool:
    """True for secret-bearing files (.env, keys, certificates), on any OS path style."""
    name = PurePath(path.replace("\\", "/")).name.lower()
    return name.startswith(".env") or name in SENSITIVE_NAMES or name.endswith(SENSITIVE_SUFFIXES)


def resolve_in_root(root: Path, path: str) -> Path | None:
    """Resolve `path` against `root`; return None if it escapes the root (.. or absolute)."""
    root_resolved = root.resolve()
    candidate = Path(path)
    full = (candidate if candidate.is_absolute() else root_resolved / candidate).resolve()
    try:
        full.relative_to(root_resolved)
    except ValueError:
        return None
    return full