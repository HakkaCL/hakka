"""Dialect registry, metadata models, and alias resolution for PyHakka."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from pyhakka._db import get_connection

DEFAULT_DIALECT = "huiyang"
DEFAULT_SCHEME = "hpp"


@dataclass(frozen=True)
class ToneSpec:
    """Description of one tone class in a Hakka variety."""

    tone_class: str
    name: str
    value: str = ""


@dataclass(frozen=True)
class DialectInfo:
    """Metadata record for a standard, curated core, or MCPDict Hakka variety."""

    id: int
    slug: str
    name_trad: str
    name_simp: str
    tier: str  # "standard" | "core" | "taiwan" | "mcpdict"
    subgroup: str | None
    location: str | None
    lat: float | None
    lon: float | None
    is_island: bool
    is_historical: bool
    tones: dict[str, ToneSpec]
    use_tone_value: bool
    has_words: bool
    char_count: int
    word_count: int
    source_license: str
    reference: str | None

    def tone_value_for(self, tone_class: str) -> str:
        spec = self.tones.get(tone_class)
        return spec.value if spec else ""

    def tone_class_for_value(self, tone_value: str) -> str:
        """Inverse lookup from 5-level tone value (e.g. '44') to tone class ('1')."""
        if not tone_value:
            return ""
        for cls, spec in self.tones.items():
            if spec.value == tone_value:
                return cls
        return ""


def _row_to_dialect(row: Any) -> DialectInfo:
    raw_tones = json.loads(row["tones_json"]) if row["tones_json"] else {}
    tones = {
        str(k): ToneSpec(
            tone_class=str(k),
            name=str(v.get("name", "")),
            value=str(v.get("value", "")),
        )
        for k, v in raw_tones.items()
    }
    return DialectInfo(
        id=int(row["id"]),
        slug=str(row["slug"]),
        name_trad=str(row["name_trad"]),
        name_simp=str(row["name_simp"]),
        tier=str(row["tier"]),
        subgroup=row["subgroup"],
        location=row["location"],
        lat=float(row["lat"]) if row["lat"] is not None else None,
        lon=float(row["lon"]) if row["lon"] is not None else None,
        is_island=bool(row["is_island"]),
        is_historical=bool(row["is_historical"]),
        tones=tones,
        use_tone_value=bool(row["use_tone_value"]),
        has_words=bool(row["has_words"]),
        char_count=int(row["char_count"]),
        word_count=int(row["word_count"]),
        source_license=str(row["source_license"]),
        reference=row["reference"],
    )


@lru_cache(maxsize=512)
def get_dialect(name: str = DEFAULT_DIALECT) -> DialectInfo:
    """Resolve a dialect slug, Chinese name (Trad/Simp), or alias to `DialectInfo`."""
    key = name.strip().lower()
    if not key:
        key = DEFAULT_DIALECT
    conn = get_connection()
    row = conn.execute(
        """
        SELECT d.*
        FROM dialect_aliases a
        JOIN dialects d ON d.id = a.dialect_id
        WHERE a.alias = ?
        """,
        (key,),
    ).fetchone()
    if row is None:
        # Try direct slug match just in case
        row = conn.execute("SELECT * FROM dialects WHERE lower(slug) = ?", (key,)).fetchone()
    if row is None:
        suggestions = [
            r["slug"]
            for r in conn.execute(
                """
                SELECT DISTINCT d.slug
                FROM dialects d
                LEFT JOIN dialect_aliases a ON a.dialect_id = d.id
                WHERE lower(d.slug) LIKE ? OR lower(d.name_trad) LIKE ? OR lower(d.name_simp) LIKE ?
                LIMIT 5
                """,
                (f"%{key}%", f"%{key}%", f"%{key}%"),
            ).fetchall()
        ]
        hint = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
        raise KeyError(f"Unknown Hakka dialect: {name!r}.{hint}")
    return _row_to_dialect(row)


def list_dialects(
    *,
    tier: str | None = None,
    subgroup: str | None = None,
    has_words: bool | None = None,
    historical_only: bool = False,
    islands_only: bool = False,
) -> list[DialectInfo]:
    """List available Hakka varieties with optional filtering."""
    clauses: list[str] = []
    params: list[Any] = []
    if tier is not None:
        clauses.append("tier = ?")
        params.append(tier)
    if subgroup is not None:
        clauses.append("subgroup LIKE ?")
        params.append(f"%{subgroup}%")
    if has_words is not None:
        clauses.append("has_words = ?")
        params.append(1 if has_words else 0)
    if historical_only:
        clauses.append("is_historical = 1")
    if islands_only:
        clauses.append("is_island = 1")

    sql = "SELECT * FROM dialects"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY CASE tier WHEN 'standard' THEN 0 WHEN 'core' THEN 1 WHEN 'taiwan' THEN 2 ELSE 3 END, id"

    conn = get_connection()
    return [_row_to_dialect(r) for r in conn.execute(sql, params).fetchall()]
