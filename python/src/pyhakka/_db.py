"""Internal read-only SQLite connection manager and Simplified/Traditional bridging."""

from __future__ import annotations

import json
import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_DB_PATH = DATA_DIR / "hakka.sqlite3"
MANIFEST_PATH = DATA_DIR / "manifest.json"

_CONNECTION: sqlite3.Connection | None = None
_CONNECTION_PATH: Path | None = None


def get_db_path() -> Path:
    """Return the active database path, honouring ``PYHAKKA_DB_PATH``.

    The environment variable lets downstream applications and isolated tests use
    a compiled database outside the installed package (for example a freshly
    built ``build_out/hakka.sqlite3``).
    """
    override = os.environ.get("PYHAKKA_DB_PATH", "").strip()
    if override:
        return Path(override).expanduser()
    return DEFAULT_DB_PATH


def get_manifest_path() -> Path:
    """Return the manifest path that belongs to the active database."""
    override = os.environ.get("PYHAKKA_MANIFEST_PATH", "").strip()
    if override:
        return Path(override).expanduser()
    db_override = os.environ.get("PYHAKKA_DB_PATH", "").strip()
    if db_override:
        candidate = Path(db_override).expanduser().parent / "manifest.json"
        if candidate.exists():
            return candidate
    return MANIFEST_PATH


def get_manifest() -> dict[str, Any]:
    return json.loads(get_manifest_path().read_text(encoding="utf-8"))


def reset_connection() -> None:
    """Close and forget the cached connection plus all per-connection caches.

    Tests and long-lived processes can point ``PYHAKKA_DB_PATH`` at another
    database and call this helper to force a clean reconnect.
    """
    global _CONNECTION, _CONNECTION_PATH
    if _CONNECTION is not None:
        try:
            _CONNECTION.close()
        finally:
            _CONNECTION = None
            _CONNECTION_PATH = None
    expand_char_variants.cache_clear()
    to_simplified_char.cache_clear()
    # Dialect metadata is also connection-dependent; import lazily to avoid a
    # module-level import cycle (`pyhakka.dialects` imports this module).
    try:
        from pyhakka.dialects import get_dialect
    except ImportError:  # pragma: no cover - only during partial imports
        pass
    else:
        get_dialect.cache_clear()
    try:
        from pyhakka.g2p.engine import _clear_caches as _clear_g2p_caches
    except ImportError:  # pragma: no cover - only during partial imports
        pass
    else:
        _clear_g2p_caches()


def get_connection() -> sqlite3.Connection:
    global _CONNECTION, _CONNECTION_PATH
    db_path = get_db_path()
    if _CONNECTION is not None and _CONNECTION_PATH != db_path:
        reset_connection()
    if _CONNECTION is None:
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
        _CONNECTION_PATH = db_path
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
