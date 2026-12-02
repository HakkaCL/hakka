"""Internal read-only SQLite connection manager and Simplified/Traditional bridging."""

from __future__ import annotations

import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_DB_PATH = DATA_DIR / "hakka.sqlite3"
MANIFEST_PATH = DATA_DIR / "manifest.json"

_CONNECTION: sqlite3.Connection | None = None


def get_db_path() -> Path:
    return DEFAULT_DB_PATH


def get_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def get_connection() -> sqlite3.Connection:
    global _CONNECTION
    if _CONNECTION is None:
        db_path = get_db_path()
        if not db_path.exists():
            raise FileNotFoundError(
                f"PyHakka database not found at {db_path}. "
                "Run `python3 scripts/build_db.py` to compile it."
            )
        conn = sqlite3.connect(
            f"file:{db_path}?mode=ro",
            uri=True,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        _CONNECTION = conn
    return _CONNECTION


@lru_cache(maxsize=8192)
def expand_char_variants(ch: str) -> tuple[str, ...]:
    """Return `(ch, ...)` including mapped Traditional candidates for a Simplified char."""
    if len(ch) != 1:
        return (ch,)
    conn = get_connection()
    rows = conn.execute(
        "SELECT trad FROM simp_trad WHERE simp = ? ORDER BY trad",
        (ch,),
    ).fetchall()
    if not rows:
        return (ch,)
    seen = {ch}
    out = [ch]
    for r in rows:
        t = r["trad"]
        if t not in seen:
            seen.add(t)
            out.append(t)
    return tuple(out)


@lru_cache(maxsize=8192)
def to_simplified_char(ch: str) -> str:
    """Return Simplified equivalent of a Traditional char if unique in simp_trad."""
    if len(ch) != 1:
        return ch
    conn = get_connection()
    rows = conn.execute("SELECT simp FROM simp_trad WHERE trad = ?", (ch,)).fetchall()
    if len(rows) == 1:
        return str(rows[0]["simp"])
    return ch


def to_simplified_text(text: str) -> str:
    return "".join(to_simplified_char(ch) for ch in text)
