"""Middle Chinese (MC) positions, 105-feature profiles, reflex priors, and prediction.

All data lives in the optional five-table MC extension of ``hakka.sqlite3``
(``mc_positions``, ``mc_char_positions``, ``mc_features``, ``mc_dialect_features``,
``mc_reflex_priors``).  The module is pure stdlib and degrades with a clear
``RuntimeError`` when the extension is absent (for example a database built
without ``--mc-dir``).
"""

from __future__ import annotations

import json
import math
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from pyhakka._db import expand_char_variants, get_connection
from pyhakka.dialects import DEFAULT_DIALECT, DialectInfo, get_dialect

MC_TABLES: tuple[str, ...] = (
    "mc_positions",
    "mc_char_positions",
    "mc_features",
    "mc_dialect_features",
    "mc_reflex_priors",
)
MC_SLOTS: tuple[str, ...] = ("onset", "onset_coarse", "rhyme", "rhyme_coarse", "tone")
MC_SLOT_ORDER: dict[str, int] = {slot: index for index, slot in enumerate(MC_SLOTS)}
MC_DOMAINS: tuple[str, ...] = ("tone", "initial", "final", "coda", "isogloss")
MC_TIERS: tuple[str, ...] = ("all", "standard", "core", "taiwan", "mcpdict")

# Laplace smoothing for the reflex probabilities used by `predict_mc_reflex`.
_LAPLACE_ALPHA = 0.5
_BACKOFF_PENALTY = 0.85
_MISSING_SLOT_PROB = 0.25
_MIN_CONFIDENCE = 0.01
_SAMPLE_CHARS = 12


@dataclass(frozen=True)
class MCPosition:
    """One Middle Chinese phonological position (``mc_pos``) and its features."""

    id: int
    mc_pos: str
    initial: str
    voicing: str
    she: str
    division: str
    kaihe: str
    tone: str


@dataclass(frozen=True)
class MCFeatureInfo:
    """Metadata for one of the 105 MC innovation features."""

    feature_id: str
    name: str
    domain: str
    description: str
    mc_condition: str
    target_slot: str
    codes: tuple[dict[str, str], ...]


@dataclass(frozen=True)
class MCFeatureValue:
    """Per-dialect state of one MC feature."""

    dialect: str
    feature_id: str
    state_code: str
    dominant_reflex: str | None
    support_count: int
    total_count: int
    dominant_ratio: float
    secondary_reflex: str | None
    secondary_ratio: float
    entropy_bits: float


@dataclass(frozen=True)
class MCReflexSummary:
    """Aggregated reflex distribution for one dialect under an MC query."""

    dialect: str
    modal_reflex: str
    total_readings: int
    reflex_counts: dict[str, int] = field(default_factory=dict)
    sample_chars: tuple[str, ...] = ()


@dataclass(frozen=True)
class MCPrediction:
    """A predicted modern reflex for a character/position, tagged as a prediction."""

    onset: str
    rhyme: str
    tone: str
    ipa: str
    hpp: str
    confidence: float
    mc_pos: str


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _require_mc(conn: Any) -> None:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'mc_positions'"
    ).fetchone()
    if row is None:
        raise RuntimeError(
            "The Middle Chinese extension is not present in this database. "
            "Rebuild with `python3 scripts/build_db.py --mc-dir data/mc`."
        )


def _position_from_row(row: Any) -> MCPosition:
    return MCPosition(
        id=int(row["id"]),
        mc_pos=str(row["mc_pos"]),
        initial=str(row["mc_initial"]),
        voicing=str(row["mc_voicing"]),
        she=str(row["mc_she"]),
        division=str(row["mc_division"]),
        kaihe=str(row["mc_kaihe"]),
        tone=str(row["mc_tone"]),
    )


def _feature_from_row(row: Any) -> MCFeatureInfo:
    raw_codes = json.loads(row["codes_json"]) if row["codes_json"] else []
    codes: list[dict[str, str]] = []
    for code in raw_codes:
        if isinstance(code, dict):
            codes.append({str(key): str(value) for key, value in code.items()})
    return MCFeatureInfo(
        feature_id=str(row["feature_id"]),
        name=str(row["name"]),
        domain=str(row["domain"]),
        description=str(row["description"]),
        mc_condition=str(row["mc_condition"]),
        target_slot=str(row["target_slot"]),
        codes=tuple(codes),
    )


def _feature_value_from_row(row: Any) -> MCFeatureValue:
    return MCFeatureValue(
        dialect=str(row["slug"]),
        feature_id=str(row["feature_id"]),
        state_code=str(row["state_code"]),
        dominant_reflex=row["dominant_reflex"],
        support_count=int(row["support_count"]),
        total_count=int(row["total_count"]),
        dominant_ratio=float(row["dominant_ratio"]),
        secondary_reflex=row["secondary_reflex"],
        secondary_ratio=float(row["secondary_ratio"]),
        entropy_bits=float(row["entropy_bits"]),
    )


def _validate_domain(domain: str | None) -> None:
    if domain is not None and domain not in MC_DOMAINS:
        raise ValueError(f"Unknown MC feature domain: {domain!r}. Expected one of {MC_DOMAINS}.")


def _validate_tier(tier: str) -> None:
    if tier not in MC_TIERS:
        raise ValueError(f"Unknown MC tier: {tier!r}. Expected one of {MC_TIERS}.")


def _resolve_dialects(
    dialects: Sequence[str] | None, tier: str
) -> list[tuple[int, str, str]]:
    """Resolve dialect selectors into ordered ``(id, slug, tier)`` triples."""
    _validate_tier(tier)
    conn = get_connection()
    rows = conn.execute("SELECT id, slug, tier FROM dialects ORDER BY id").fetchall()
    available = {str(row["slug"]): (int(row["id"]), str(row["tier"])) for row in rows}

    if dialects is None:
        return [
            (int(row["id"]), str(row["slug"]), str(row["tier"]))
            for row in rows
            if tier == "all" or str(row["tier"]) == tier
        ]

    selected: list[tuple[int, str, str]] = []
    seen: set[int] = set()
    for name in dialects:
        info: DialectInfo = get_dialect(name)
        if info.id in seen:
            continue
        if tier != "all" and info.tier != tier:
            continue
        if info.slug not in available:
            raise KeyError(f"Dialect not found in database: {name!r}")
        seen.add(info.id)
        selected.append((info.id, info.slug, info.tier))
    selected.sort(key=lambda item: item[0])
    return selected


def _infer_slot(
    *,
    initial: str | None,
    voicing: str | None,
    she: str | None,
    division: str | None,
    kaihe: str | None,
    tone: str | None,
) -> str:
    """Choose the most specific frozen prior slot supported by a filter set.

    Onset filters win over rhyme filters, which win over tone-only filters.
    A bare ``voicing`` filter describes the initial series (e.g. 全濁 -> aspiration),
    while ``voicing`` combined with ``tone`` describes a tone register (濁去).
    """
    if initial is not None:
        return "onset"
    if she is not None or division is not None or kaihe is not None:
        return "rhyme"
    if tone is not None:
        return "tone"
    if voicing is not None:
        return "onset"
    return "rhyme"


def _slot_key(slot: str, position: MCPosition) -> str:
    """Build the frozen ``mc_key`` for *position* under *slot* (WP2 contract, section 1)."""
    ru = "入" if position.tone == "入" else "舒"
    if slot == "onset":
        return f"{position.initial}|{position.division}|{position.kaihe}"
    if slot == "onset_coarse":
        return position.initial
    if slot == "rhyme":
        return f"{position.she}|{position.division}|{position.kaihe}|{ru}"
    if slot == "rhyme_coarse":
        return f"{position.she}|{ru}"
    if slot == "tone":
        return f"{position.tone}|{position.voicing}"
    raise ValueError(f"Unknown MC reflex-prior slot: {slot!r}")


def _matching_positions(
    *,
    initial: str | None = None,
    voicing: str | None = None,
    she: str | None = None,
    division: str | None = None,
    kaihe: str | None = None,
    tone: str | None = None,
    mc_pos: str | None = None,
) -> list[MCPosition]:
    conn = get_connection()
    _require_mc(conn)
    clauses: list[str] = []
    params: list[Any] = []
    for column, value in (
        ("mc_initial", initial),
        ("mc_voicing", voicing),
        ("mc_she", she),
        ("mc_division", division),
        ("mc_kaihe", kaihe),
        ("mc_tone", tone),
        ("mc_pos", mc_pos),
    ):
        if value is not None:
            clauses.append(f"{column} = ?")
            params.append(value)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        "SELECT id, mc_pos, mc_initial, mc_voicing, mc_she, mc_division, mc_kaihe, mc_tone "
        f"FROM mc_positions{where} ORDER BY id",
        params,
    ).fetchall()
    return [_position_from_row(row) for row in rows]


def _sample_chars(position_ids: Iterable[int], limit: int = _SAMPLE_CHARS) -> tuple[str, ...]:
    ids = list(dict.fromkeys(position_ids))
    if not ids:
        return ()
    if len(ids) > 500:
        ids = ids[:500]
    placeholders = ",".join("?" for _ in ids)
    rows = get_connection().execute(
        f"SELECT DISTINCT char FROM mc_char_positions WHERE mc_pos_id IN ({placeholders}) "
        "ORDER BY char LIMIT ?",
        (*ids, limit),
    ).fetchall()
    return tuple(str(row["char"]) for row in rows)


def _position_ids_for_char(char: str) -> list[int]:
    variants = expand_char_variants(char)
    placeholders = ",".join("?" for _ in variants)
    rows = get_connection().execute(
        f"SELECT DISTINCT mc_pos_id FROM mc_char_positions WHERE char IN ({placeholders}) "
        "ORDER BY mc_pos_id",
        variants,
    ).fetchall()
    return [int(row["mc_pos_id"]) for row in rows]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def lookup_mc(char: str) -> list[MCPosition]:
    """Return all Middle Chinese positions attested for *char*.

    Traditional and Simplified characters are bridged through ``simp_trad`` so
    ``lookup_mc("见")`` and ``lookup_mc("見")`` return the same positions.
    """
    if not char:
        return []
    conn = get_connection()
    _require_mc(conn)
    variants = expand_char_variants(char)
    placeholders = ",".join("?" for _ in variants)
    rows = conn.execute(
        "SELECT DISTINCT p.id, p.mc_pos, p.mc_initial, p.mc_voicing, p.mc_she, "
        "p.mc_division, p.mc_kaihe, p.mc_tone "
        "FROM mc_char_positions AS cp "
        "JOIN mc_positions AS p ON p.id = cp.mc_pos_id "
        f"WHERE cp.char IN ({placeholders}) ORDER BY p.id",
        variants,
    ).fetchall()
    return [_position_from_row(row) for row in rows]


def query_mc_chars(
    *,
    initial: str | None = None,
    voicing: str | None = None,
    she: str | None = None,
    division: str | None = None,
    kaihe: str | None = None,
    tone: str | None = None,
    mc_pos: str | None = None,
    limit: int = 500,
) -> list[tuple[str, MCPosition]]:
    """Return ``(char, MCPosition)`` pairs matching any combination of MC filters."""
    if limit <= 0:
        return []
    positions = _matching_positions(
        initial=initial,
        voicing=voicing,
        she=she,
        division=division,
        kaihe=kaihe,
        tone=tone,
        mc_pos=mc_pos,
    )
    if not positions:
        return []
    by_id = {position.id: position for position in positions}
    placeholders = ",".join("?" for _ in by_id)
    rows = get_connection().execute(
        f"SELECT char, mc_pos_id FROM mc_char_positions WHERE mc_pos_id IN ({placeholders}) "
        "ORDER BY mc_pos_id, char LIMIT ?",
        (*by_id, limit),
    ).fetchall()
    return [(str(row["char"]), by_id[int(row["mc_pos_id"])]) for row in rows]


def _convert_reflex_fragment(reflex: str, scheme: str, dialect: str) -> str:
    """Best-effort conversion of a broad-IPA reflex fragment to another scheme."""
    if scheme == "ipa" or not reflex:
        return reflex
    from pyhakka.phon import format_syllable, parse_syllable

    try:
        syllable = parse_syllable(reflex.replace(" ", ""), scheme="ipa", dialect=dialect)
        converted = format_syllable(syllable, scheme=scheme, dialect=dialect)
    except (KeyError, ValueError):
        return reflex
    return converted or reflex


def query_mc_reflexes(
    *,
    initial: str | None = None,
    voicing: str | None = None,
    she: str | None = None,
    division: str | None = None,
    kaihe: str | None = None,
    tone: str | None = None,
    dialects: Sequence[str] | None = None,
    tier: str = "all",
    scheme: str = "ipa",
) -> dict[str, MCReflexSummary]:
    """Aggregate modern reflexes for the MC positions selected by the filters.

    The slot is inferred from the filters: onset-oriented filters
    (``initial``/``voicing``) use ``onset`` priors, rhyme-oriented filters
    (``she``/``division``/``kaihe``) use ``rhyme`` priors, and a tone-only query
    uses ``tone`` priors.  With no filters the broad ``rhyme`` distribution is
    returned.  ``scheme="ipa"`` (the default) returns CLTS broad IPA; other
    schemes are converted on a best-effort basis, falling back to IPA.
    """
    conn = get_connection()
    _require_mc(conn)
    from pyhakka.phon import normalize_scheme

    canonical_scheme = normalize_scheme(scheme)
    slot = _infer_slot(
        initial=initial,
        voicing=voicing,
        she=she,
        division=division,
        kaihe=kaihe,
        tone=tone,
    )
    positions = _matching_positions(
        initial=initial,
        voicing=voicing,
        she=she,
        division=division,
        kaihe=kaihe,
        tone=tone,
    )
    if not positions:
        return {}
    keys = {_slot_key(slot, position) for position in positions}
    selected = _resolve_dialects(dialects, tier)
    if not selected:
        return {}
    by_id = {position.id: position for position in positions}
    samples = _sample_chars(by_id)

    selected_ids = {dialect_id for dialect_id, _, _ in selected}
    rows = conn.execute(
        "SELECT dialect_id, mc_key, reflex, count, total FROM mc_reflex_priors WHERE slot = ?",
        (slot,),
    ).fetchall()

    counts: dict[int, Counter[str]] = {dialect_id: Counter() for dialect_id in selected_ids}
    totals: dict[int, int] = {dialect_id: 0 for dialect_id in selected_ids}
    seen_keys: set[tuple[int, str]] = set()
    for row in rows:
        dialect_id = int(row["dialect_id"])
        if dialect_id not in selected_ids:
            continue
        mc_key = str(row["mc_key"])
        if mc_key not in keys:
            continue
        reflex = str(row["reflex"])
        counts[dialect_id][reflex] += int(row["count"])
        marker = (dialect_id, mc_key)
        if marker not in seen_keys:
            seen_keys.add(marker)
            totals[dialect_id] += int(row["total"])

    result: dict[str, MCReflexSummary] = {}
    for dialect_id, slug, _ in selected:
        reflex_counts = counts[dialect_id]
        if not reflex_counts:
            continue
        ordered = dict(sorted(reflex_counts.items(), key=lambda item: (-item[1], item[0])))
        if canonical_scheme != "ipa":
            converted_counts: Counter[str] = Counter()
            for reflex, count in ordered.items():
                converted_counts[_convert_reflex_fragment(reflex, canonical_scheme, slug)] += count
            ordered = dict(sorted(converted_counts.items(), key=lambda item: (-item[1], item[0])))
        modal = next(iter(ordered))
        result[slug] = MCReflexSummary(
            dialect=slug,
            modal_reflex=modal,
            total_readings=totals[dialect_id],
            reflex_counts=ordered,
            sample_chars=samples,
        )
    return result


def list_mc_features(domain: str | None = None) -> list[MCFeatureInfo]:
    """Return the 105 MC innovation features, optionally filtered by *domain*."""
    _validate_domain(domain)
    conn = get_connection()
    _require_mc(conn)
    if domain is None:
        rows = conn.execute("SELECT * FROM mc_features ORDER BY feature_id").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM mc_features WHERE domain = ? ORDER BY feature_id",
            (domain,),
        ).fetchall()
    return [_feature_from_row(row) for row in rows]


def get_dialect_features(
    dialect: str = DEFAULT_DIALECT,
    *,
    domain: str | None = None,
) -> dict[str, MCFeatureValue]:
    """Return ``{feature_id: MCFeatureValue}`` for one dialect."""
    _validate_domain(domain)
    info = get_dialect(dialect)
    conn = get_connection()
    _require_mc(conn)
    if domain is None:
        rows = conn.execute(
            "SELECT f.*, d.slug FROM mc_dialect_features AS f "
            "JOIN dialects AS d ON d.id = f.dialect_id "
            "WHERE f.dialect_id = ? ORDER BY f.feature_id",
            (info.id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT f.*, d.slug FROM mc_dialect_features AS f "
            "JOIN dialects AS d ON d.id = f.dialect_id "
            "JOIN mc_features AS m ON m.feature_id = f.feature_id "
            "WHERE f.dialect_id = ? AND m.domain = ? ORDER BY f.feature_id",
            (info.id, domain),
        ).fetchall()
    return {str(row["feature_id"]): _feature_value_from_row(row) for row in rows}


def compare_mc_feature(
    feature_id: str,
    dialects: Sequence[str] | None = None,
    *,
    tier: str = "all",
) -> dict[str, MCFeatureValue]:
    """Return one feature's value across dialects (default: every dialect in *tier*)."""
    conn = get_connection()
    _require_mc(conn)
    exists = conn.execute(
        "SELECT 1 FROM mc_features WHERE feature_id = ?", (feature_id,)
    ).fetchone()
    if exists is None:
        raise ValueError(f"Unknown MC feature: {feature_id!r}")
    selected = _resolve_dialects(dialects, tier)
    if not selected:
        return {}
    selected_ids = {dialect_id for dialect_id, _, _ in selected}
    rows = conn.execute(
        "SELECT f.*, d.slug FROM mc_dialect_features AS f "
        "JOIN dialects AS d ON d.id = f.dialect_id "
        "WHERE f.feature_id = ? ORDER BY f.dialect_id",
        (feature_id,),
    ).fetchall()
    result: dict[str, MCFeatureValue] = {}
    for row in rows:
        if int(row["dialect_id"]) not in selected_ids:
            continue
        value = _feature_value_from_row(row)
        result[value.dialect] = value
    return result


def _top_prior(
    conn: Any, dialect_id: int, slot: str, mc_key: str
) -> tuple[str, int, int] | None:
    row = conn.execute(
        "SELECT reflex, count, total FROM mc_reflex_priors "
        "WHERE dialect_id = ? AND slot = ? AND mc_key = ? "
        "ORDER BY count DESC, reflex ASC LIMIT 1",
        (dialect_id, slot, mc_key),
    ).fetchone()
    if row is None:
        return None
    return str(row["reflex"]), int(row["count"]), int(row["total"])


def _slot_prediction(
    conn: Any,
    dialect_id: int,
    fine_slot: str,
    coarse_slot: str,
    fine_key: str,
    coarse_key: str,
) -> tuple[str, float, int]:
    """Return ``(reflex, probability, backoff_level)`` for one phonological slot."""
    hit = _top_prior(conn, dialect_id, fine_slot, fine_key)
    if hit is not None:
        reflex, count, total = hit
        return reflex, (count + _LAPLACE_ALPHA) / (total + 1.0), 0
    hit = _top_prior(conn, dialect_id, coarse_slot, coarse_key)
    if hit is not None:
        reflex, count, total = hit
        return reflex, (count + _LAPLACE_ALPHA) / (total + 1.0), 1
    return "", _MISSING_SLOT_PROB, 2


def _assemble_ipa(onset: str, rhyme: str, tone: str) -> str:
    segments = "".join(part.replace(" ", "") for part in (onset, rhyme))
    return f"{segments}{tone}" if segments else ""


def _to_hpp(ipa: str, tone: str, dialect: str) -> str:
    """Best-effort broad-IPA -> H++ conversion, falling back to the IPA string."""
    if not ipa:
        return ipa
    from pyhakka.phon import format_syllable, parse_syllable

    try:
        syllable = parse_syllable(ipa, scheme="ipa", dialect=dialect)
        if tone and syllable.tone != tone:
            return ipa
        converted = format_syllable(syllable, scheme="hpp", dialect=dialect)
    except (KeyError, ValueError):
        return ipa
    return converted or ipa


def predict_mc_reflex(
    char_or_pos: str | MCPosition,
    dialect: str = DEFAULT_DIALECT,
) -> MCPrediction | None:
    """Predict a modern reflex from hierarchical MC reflex priors.

    Backoff runs ``onset`` -> ``onset_coarse`` and ``rhyme`` -> ``rhyme_coarse``;
    the tone slot uses ``{mc_tone}|{mc_voicing}``.  Probabilities are Laplace
    smoothed and multiplied across slots, with a deterministic penalty for each
    backoff step, yielding a calibrated confidence in ``(0, 1]``.  H++ output is
    produced via :func:`pyhakka.phon.parse_syllable`/``format_syllable`` and
    gracefully falls back to broad IPA when no H++ mapping is available.
    """
    conn = get_connection()
    _require_mc(conn)
    info = get_dialect(dialect)

    if isinstance(char_or_pos, MCPosition):
        position = char_or_pos
    elif isinstance(char_or_pos, str):
        text = char_or_pos.strip()
        if not text:
            return None
        candidates = lookup_mc(text)
        if not candidates and len(text) > 1:
            candidates = _matching_positions(mc_pos=text)
        if not candidates:
            return None
        position = candidates[0]
    else:
        raise TypeError(f"Expected str or MCPosition, got {type(char_or_pos).__name__}")

    onset, onset_prob, onset_backoff = _slot_prediction(
        conn,
        info.id,
        "onset",
        "onset_coarse",
        _slot_key("onset", position),
        _slot_key("onset_coarse", position),
    )
    rhyme, rhyme_prob, rhyme_backoff = _slot_prediction(
        conn,
        info.id,
        "rhyme",
        "rhyme_coarse",
        _slot_key("rhyme", position),
        _slot_key("rhyme_coarse", position),
    )
    tone, tone_prob, tone_backoff = _slot_prediction(
        conn,
        info.id,
        "tone",
        "tone",
        _slot_key("tone", position),
        _slot_key("tone", position),
    )
    if not onset and not rhyme:
        return None

    steps = onset_backoff + rhyme_backoff + tone_backoff
    confidence = onset_prob * rhyme_prob * tone_prob * (_BACKOFF_PENALTY**steps)
    confidence = max(_MIN_CONFIDENCE, min(1.0, confidence))
    if not math.isfinite(confidence):
        confidence = _MIN_CONFIDENCE

    ipa = _assemble_ipa(onset, rhyme, tone)
    hpp = _to_hpp(ipa, tone, info.slug)
    return MCPrediction(
        onset=onset,
        rhyme=rhyme,
        tone=tone,
        ipa=ipa,
        hpp=hpp,
        confidence=confidence,
        mc_pos=position.mc_pos,
    )
