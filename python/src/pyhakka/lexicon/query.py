"""Lexicon lookup and cross-dialect comparison APIs."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pyhakka._db import expand_char_variants, get_connection, to_simplified_text
from pyhakka.dialects import DEFAULT_DIALECT, DialectInfo, get_dialect, list_dialects
from pyhakka.phon.converter import format_syllable
from pyhakka.phon.parser import parse_syllable, parse_syllables
from pyhakka.phon.schemes import normalize_scheme


@dataclass(frozen=True)
class CharReading:
    """One character reading in a Hakka variety."""

    char: str
    dialect: str
    pron: str
    hps_ext: str
    ipa: str
    tone: str
    tone_value: str
    form: str | None = None
    mark: str | None = None
    source: str | None = None
    note: str | None = None

    @property
    def hpp(self) -> str:
        return self.hps_ext


@dataclass(frozen=True)
class WordReading:
    """One multi-character lexical reading in a Hakka variety."""

    word: str
    dialect: str
    pron: str
    hps_ext: str
    ipa: str
    char_len: int
    entry_type: str
    source: str | None = None
    note: str | None = None

    @property
    def hpp(self) -> str:
        return self.hps_ext


def _build_char_reading(
    row: Any,
    dinfo: DialectInfo,
    canon_scheme: str,
) -> CharReading:
    raw_hps = row["hps_ext"]
    raw_ipa = row["ipa"]
    mark = row["mark"]

    syl = None
    if raw_hps:
        try:
            syl = parse_syllable(raw_hps, scheme="hpp", dialect=dinfo.slug)
        except ValueError:
            syl = None
    if syl is None:
        try:
            syl = parse_syllable(raw_ipa, scheme="ipa", dialect=dinfo.slug)
        except ValueError:
            syl = None

    hps_ext = raw_hps or (syl.hps_ext if syl is not None else raw_ipa)
    tone = syl.tone if syl is not None else ""
    tone_val = (syl.tone_value if syl is not None else "") or (
        dinfo.tone_value_for(tone) if tone else ""
    )

    if canon_scheme == "hpp":
        pron = hps_ext
    elif canon_scheme == "ipa":
        pron = raw_ipa
    elif syl is not None:
        pron = format_syllable(syl, scheme=canon_scheme, dialect=dinfo.slug)
    else:
        pron = raw_ipa

    return CharReading(
        char=str(row["char"]),
        dialect=dinfo.slug,
        pron=pron,
        hps_ext=hps_ext,
        ipa=raw_ipa,
        tone=tone,
        tone_value=tone_val,
        form=row["form"],
        mark=mark,
        source=row["source"],
        note=row["note"],
    )


def _format_word_pron(hps_ext: str, ipa: str, dinfo: DialectInfo, canon_scheme: str) -> str:
    if canon_scheme == "hpp":
        return hps_ext
    if canon_scheme == "ipa":
        return ipa
    try:
        syls = parse_syllables(hps_ext, scheme="hpp", dialect=dinfo.slug)
        return " ".join(format_syllable(s, scheme=canon_scheme, dialect=dinfo.slug) for s in syls)
    except ValueError:
        return hps_ext


def lookup_char(
    char: str,
    dialect: str = DEFAULT_DIALECT,
    scheme: str = "hpp",
) -> list[CharReading]:
    """Look up all readings of a single Chinese character in `dialect`.

    Supports both Traditional and Simplified characters seamlessly across all
    10 curated core varieties and all 218 MCPDict varieties.
    """
    if not char:
        return []
    dinfo = get_dialect(dialect)
    canon_scheme = normalize_scheme(scheme)
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT char, hps_ext, ipa, form, mark, source, note
        FROM char_readings
        WHERE char = ? AND dialect_id = ?
        ORDER BY seq
        """,
        (char, dinfo.id),
    ).fetchall()

    # For MCPDict (Traditional-only) or missing simplified entries, bridge via simp_trad
    if not rows and len(char) == 1:
        variants = [v for v in expand_char_variants(char) if v != char]
        if variants:
            placeholders = ",".join("?" for _ in variants)
            rows = conn.execute(
                f"""
                SELECT char, hps_ext, ipa, form, mark, source, note
                FROM char_readings
                WHERE char IN ({placeholders}) AND dialect_id = ?
                ORDER BY char, seq
                """,
                (*variants, dinfo.id),
            ).fetchall()

    return [_build_char_reading(r, dinfo, canon_scheme) for r in rows]


def lookup_word(
    word: str,
    dialect: str = DEFAULT_DIALECT,
    scheme: str = "hpp",
) -> list[WordReading]:
    """Look up a multi-character word/idiom in `dialect`'s curated word table.

    Accepts both Traditional and Simplified input without requiring external libraries.
    """
    if not word:
        return []
    dinfo = get_dialect(dialect)
    if not dinfo.has_words:
        return []
    canon_scheme = normalize_scheme(scheme)
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT word, hps_ext, ipa, char_len, entry_type, source, note
        FROM word_readings
        WHERE dialect_id = ? AND word = ?
        ORDER BY seq
        """,
        (dinfo.id, word),
    ).fetchall()

    if not rows:
        rows = conn.execute(
            """
            SELECT word, hps_ext, ipa, char_len, entry_type, source, note
            FROM word_readings
            WHERE dialect_id = ? AND word_simp = ?
            ORDER BY word, seq
            """,
            (dinfo.id, word),
        ).fetchall()

    if not rows:
        simp_query = to_simplified_text(word)
        if simp_query != word:
            rows = conn.execute(
                """
                SELECT word, hps_ext, ipa, char_len, entry_type, source, note
                FROM word_readings
                WHERE dialect_id = ? AND (word_simp = ? OR word = ?)
                ORDER BY word, seq
                """,
                (dinfo.id, simp_query, simp_query),
            ).fetchall()

    return [
        WordReading(
            word=str(r["word"]),
            dialect=dinfo.slug,
            pron=_format_word_pron(r["hps_ext"], r["ipa"], dinfo, canon_scheme),
            hps_ext=str(r["hps_ext"]),
            ipa=str(r["ipa"]),
            char_len=int(r["char_len"]),
            entry_type=str(r["entry_type"]),
            source=r["source"],
            note=r["note"],
        )
        for r in rows
    ]


def search_by_pron(
    pron: str,
    dialect: str = DEFAULT_DIALECT,
    scheme: str = "hpp",
    scope: str = "char",
    limit: int = 100,
) -> list[CharReading] | list[WordReading]:
    """Reverse lookup: find characters or words matching a pronunciation.

    Args:
        pron: Pronunciation query (e.g. ``"ngin2"`` or ``"id7 ha5"``).
        dialect: Dialect slug or alias (default: ``"meixian"``).
        scheme: Scheme of `pron` AND the returned `.pron` field.
        scope: ``"char"`` or ``"word"``.
        limit: Maximum number of results.
    """
    dinfo = get_dialect(dialect)
    canon_scheme = normalize_scheme(scheme)
    conn = get_connection()

    if scope == "word":
        if not dinfo.has_words:
            return []
        syls = parse_syllables(pron, scheme=canon_scheme, dialect=dinfo.slug)
        hps_query = " ".join(s.hps_ext for s in syls)
        rows = conn.execute(
            """
            SELECT word, hps_ext, ipa, char_len, entry_type, source, note
            FROM word_readings
            WHERE dialect_id = ? AND hps_ext = ?
            ORDER BY word, seq
            LIMIT ?
            """,
            (dinfo.id, hps_query, limit),
        ).fetchall()
        return [
            WordReading(
                word=str(r["word"]),
                dialect=dinfo.slug,
                pron=_format_word_pron(r["hps_ext"], r["ipa"], dinfo, canon_scheme),
                hps_ext=str(r["hps_ext"]),
                ipa=str(r["ipa"]),
                char_len=int(r["char_len"]),
                entry_type=str(r["entry_type"]),
                source=r["source"],
                note=r["note"],
            )
            for r in rows
        ]

    if scope != "char":
        raise ValueError(f"scope must be 'char' or 'word', got {scope!r}")

    syl = parse_syllable(pron, scheme=canon_scheme, dialect=dinfo.slug)
    hps_query = syl.hps_ext

    if dinfo.tier == "core":
        rows = conn.execute(
            """
            SELECT char, hps_ext, ipa, form, mark, source, note
            FROM char_readings
            WHERE dialect_id = ? AND hps_ext = ?
            ORDER BY char, seq
            LIMIT ?
            """,
            (dinfo.id, hps_query, limit),
        ).fetchall()
        return [_build_char_reading(r, dinfo, canon_scheme) for r in rows]

    # MCPDict dialect: match normalized H++ or IPA
    target_ipa = format_syllable(syl, scheme="ipa", dialect=dinfo.slug)
    rows = conn.execute(
        """
        SELECT char, hps_ext, ipa, form, mark, source, note
        FROM char_readings
        WHERE dialect_id = ? AND ipa = ?
        ORDER BY char, seq
        LIMIT ?
        """,
        (dinfo.id, target_ipa, limit),
    ).fetchall()
    if rows:
        return [_build_char_reading(r, dinfo, canon_scheme) for r in rows]

    # Fallback: scan dialect's rows by parsed H++ match
    matched: list[CharReading] = []
    for r in conn.execute(
        """
        SELECT char, hps_ext, ipa, form, mark, source, note
        FROM char_readings
        WHERE dialect_id = ?
        """,
        (dinfo.id,),
    ):
        cr = _build_char_reading(r, dinfo, canon_scheme)
        if cr.hps_ext == hps_query:
            matched.append(cr)
            if len(matched) >= limit:
                break
    return matched


def compare_dialects(
    char: str,
    dialects: Sequence[str] | None = None,
    *,
    tier: str = "core",
    scheme: str = "hpp",
) -> dict[str, list[CharReading]]:
    """Compare readings of `char` across multiple Hakka varieties.

    Args:
        char: Single Chinese character (Traditional or Simplified).
        dialects: Explicit list of dialect names/aliases. If omitted, queries all
            varieties matching `tier` (``"core"`` = 10 curated, ``"mcpdict"`` = 218,
            ``"all"`` = all 228).
        tier: Filter when `dialects` is None.
        scheme: Output transcription scheme.
    """
    if not char:
        return {}
    canon_scheme = normalize_scheme(scheme)

    if dialects is not None:
        target_infos = [get_dialect(d) for d in dialects]
    elif tier == "all":
        target_infos = list_dialects()
    else:
        target_infos = list_dialects(tier=tier)

    id_to_info = {d.id: d for d in target_infos}
    if not id_to_info:
        return {}

    variants = expand_char_variants(char) if len(char) == 1 else (char,)
    conn = get_connection()
    ph_chars = ",".join("?" for _ in variants)
    rows = conn.execute(
        f"""
        SELECT dialect_id, char, hps_ext, ipa, form, mark, source, note
        FROM char_readings
        WHERE char IN ({ph_chars})
        ORDER BY dialect_id, CASE WHEN char = ? THEN 0 ELSE 1 END, seq
        """,
        (*variants, char),
    ).fetchall()

    grouped: dict[int, list[Any]] = {}
    for r in rows:
        did = int(r["dialect_id"])
        if did in id_to_info:
            grouped.setdefault(did, []).append(r)

    result: dict[str, list[CharReading]] = {}
    for dinfo in target_infos:
        drows = grouped.get(dinfo.id, [])
        # Prefer exact char match if present (important for core tables which already store both simp & trad)
        exact = [r for r in drows if r["char"] == char]
        chosen = exact if exact else drows
        if chosen:
            result[dinfo.slug] = [_build_char_reading(r, dinfo, canon_scheme) for r in chosen]
        elif dialects is not None:
            result[dinfo.slug] = []
    return result
