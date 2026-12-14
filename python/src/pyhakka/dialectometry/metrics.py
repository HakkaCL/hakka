"""Dialectometric distance and surprisal metrics for PyHakka.

All functions here are pure-stdlib and read from the packaged SQLite database
through :func:`pyhakka._db.get_connection`.  Distances are deliberately
decomposed into three orthogonal families:

* :func:`phonetic_distance` -- CLTS distinctive-feature syllable distance over
  shared characters (tone-decoupled);
* :func:`cladistic_distance` -- multistate Gower/Hamming distance over Middle
  Chinese innovation features;
* :func:`surprisal_score` -- the 2-D MC/peer surprisal taxonomy from WP4 E4.
"""

from __future__ import annotations

import math
import sqlite3
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from pyhakka._db import get_connection
from pyhakka.dialectometry.clts_features import (
    normalize_ipa_to_broad,
    syllable_distance,
)

# E4 calibration constants (see run_e4_surprisal.py).
MC_ALPHA = 0.5
PEER_ALPHA = 0.10
COMBO_MC_WEIGHT = 0.20
MC_HIGH = 3.76
PEER_HIGH = 3.18
PEER_LOW = 1.90
SISTER_AGREEMENT_Q1 = 0.80

_EMPTY_SLOT = "∅"
_SIMPLIFIED_ONLY_FORMS = ("簡", "简")


@dataclass(frozen=True)
class DialectDistance:
    """One pairwise dialect distance record."""

    dialect_a: str
    dialect_b: str
    distance: float
    metric: str
    shared_items: int


@dataclass(frozen=True)
class SurprisalScore:
    """One reading-level surprisal record in the E4 2-D taxonomy."""

    char: str
    dialect: str
    ipa: str
    mc_surprisal: float | None
    peer_surprisal: float | None
    combined_surprisal: float | None
    quadrant: str
    sister_agreement: float | None
    modal_sister_reflex: str | None


@dataclass(frozen=True, slots=True)
class _DialectRef:
    id: int
    slug: str
    tier: str
    subgroup: str | None


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    return row is not None


def _require_table(connection: sqlite3.Connection, name: str, purpose: str) -> None:
    if not _table_exists(connection, name):
        raise RuntimeError(
            f"The `{name}` table is required for {purpose} but is missing from the "
            "PyHakka database. Rebuild it with `scripts/build_db.py`."
        )


def _resolve_dialect(name: str) -> _DialectRef:
    key = name.strip()
    if not key:
        raise ValueError("Dialect name must not be empty")
    key_lower = key.lower()
    connection = get_connection()
    _require_table(connection, "dialects", "dialect resolution")
    row = connection.execute(
        "SELECT id, slug, tier, subgroup FROM dialects WHERE slug = ? OR lower(slug) = ?",
        (key, key_lower),
    ).fetchone()
    if row is None and _table_exists(connection, "dialect_aliases"):
        row = connection.execute(
            "SELECT d.id, d.slug, d.tier, d.subgroup "
            "FROM dialect_aliases AS a JOIN dialects AS d ON d.id = a.dialect_id "
            "WHERE a.alias = ? OR a.alias = ?",
            (key, key_lower),
        ).fetchone()
    if row is None:
        raise ValueError(f"Unknown dialect: {name!r}")
    return _DialectRef(
        id=int(row[0]),
        slug=str(row[1]),
        tier=str(row[2]),
        subgroup=None if row[3] is None else str(row[3]),
    )


def _char_readings(
    connection: sqlite3.Connection,
    dialect_id: int,
) -> dict[str, tuple[str, ...]]:
    _require_table(connection, "char_readings", "phonetic distance")
    rows = connection.execute(
        "SELECT char, ipa FROM char_readings "
        "WHERE dialect_id = ? AND char <> '□' "
        "AND (form IS NULL OR form NOT IN (?, ?)) "
        "ORDER BY char, seq",
        (dialect_id, *_SIMPLIFIED_ONLY_FORMS),
    ).fetchall()
    grouped: dict[str, list[str]] = {}
    for row in rows:
        char = str(row[0])
        ipa = str(row[1]).strip()
        if not ipa:
            continue
        grouped.setdefault(char, []).append(ipa)
    return {
        char: tuple(dict.fromkeys(readings))
        for char, readings in grouped.items()
        if readings
    }


def _phonetic_from_readings(
    ref_a: _DialectRef,
    readings_a: dict[str, tuple[str, ...]],
    ref_b: _DialectRef,
    readings_b: dict[str, tuple[str, ...]],
    *,
    chars: Sequence[str] | None,
    min_overlap: int,
    max_chars: int,
) -> DialectDistance:
    shared = set(readings_a) & set(readings_b)
    if chars is not None:
        shared &= {str(char) for char in chars}
    if len(shared) < min_overlap:
        raise ValueError(
            f"Insufficient character overlap between {ref_a.slug} and {ref_b.slug}: "
            f"{len(shared)} shared characters < min_overlap={min_overlap}"
        )

    selected = sorted(shared)[:max_chars]
    if not selected:
        return DialectDistance(ref_a.slug, ref_b.slug, 0.0, "phonetic", 0)

    total = 0.0
    for char in selected:
        best = min(
            syllable_distance(ipa_a, ipa_b)
            for ipa_a in readings_a[char]
            for ipa_b in readings_b[char]
        )
        total += best
    distance = min(1.0, max(0.0, total / len(selected)))
    return DialectDistance(ref_a.slug, ref_b.slug, distance, "phonetic", len(selected))


def phonetic_distance(
    dialect_a: str,
    dialect_b: str,
    *,
    chars: Sequence[str] | None = None,
    min_overlap: int = 50,
    max_chars: int = 2000,
) -> DialectDistance:
    """Mean minimum-pairwise syllable distance over shared characters.

    Simplified-only readings (``form == '簡'``) and the placeholder character
    ``□`` are excluded.  A ``ValueError`` is raised when fewer than
    ``min_overlap`` characters are shared, so callers never silently compare
    two lects on a handful of accidental matches.
    """
    if min_overlap < 0:
        raise ValueError(f"min_overlap must be >= 0, got {min_overlap}")
    if max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars}")

    ref_a = _resolve_dialect(dialect_a)
    ref_b = _resolve_dialect(dialect_b)
    connection = get_connection()
    readings_a = _char_readings(connection, ref_a.id)
    readings_b = _char_readings(connection, ref_b.id)
    return _phonetic_from_readings(
        ref_a,
        readings_a,
        ref_b,
        readings_b,
        chars=chars,
        min_overlap=min_overlap,
        max_chars=max_chars,
    )


def cladistic_distance(
    dialect_a: str,
    dialect_b: str,
    *,
    exclude_isogloss: bool = True,
) -> DialectDistance:
    """Multistate Gower/Hamming distance over mutual MC innovation states."""
    ref_a = _resolve_dialect(dialect_a)
    ref_b = _resolve_dialect(dialect_b)
    connection = get_connection()
    _require_table(connection, "mc_dialect_features", "cladistic distance")
    if exclude_isogloss:
        _require_table(connection, "mc_features", "cladistic distance")
        rows = connection.execute(
            "SELECT a.state_code, b.state_code "
            "FROM mc_dialect_features AS a "
            "JOIN mc_dialect_features AS b ON b.feature_id = a.feature_id "
            "JOIN mc_features AS f ON f.feature_id = a.feature_id "
            "WHERE a.dialect_id = ? AND b.dialect_id = ? "
            "AND a.state_code <> '?' AND b.state_code <> '?' "
            "AND f.domain <> 'isogloss'",
            (ref_a.id, ref_b.id),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT a.state_code, b.state_code "
            "FROM mc_dialect_features AS a "
            "JOIN mc_dialect_features AS b ON b.feature_id = a.feature_id "
            "WHERE a.dialect_id = ? AND b.dialect_id = ? "
            "AND a.state_code <> '?' AND b.state_code <> '?'",
            (ref_a.id, ref_b.id),
        ).fetchall()
    shared = len(rows)
    if shared == 0:
        return DialectDistance(ref_a.slug, ref_b.slug, 0.0, "cladistic", 0)
    mismatches = sum(1 for state_a, state_b in rows if state_a != state_b)
    distance = min(1.0, max(0.0, mismatches / shared))
    return DialectDistance(ref_a.slug, ref_b.slug, distance, "cladistic", shared)


def _load_cladistic_states(
    connection: sqlite3.Connection,
    dialect_ids: Sequence[int],
    *,
    exclude_isogloss: bool,
) -> dict[int, dict[str, str]]:
    if not dialect_ids:
        return {}
    placeholders = ",".join("?" for _ in dialect_ids)
    if exclude_isogloss:
        rows = connection.execute(
            "SELECT df.dialect_id, df.feature_id, df.state_code "
            "FROM mc_dialect_features AS df "
            "JOIN mc_features AS f ON f.feature_id = df.feature_id "
            f"WHERE df.dialect_id IN ({placeholders}) "
            "AND df.state_code <> '?' AND f.domain <> 'isogloss'",
            tuple(dialect_ids),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT df.dialect_id, df.feature_id, df.state_code "
            "FROM mc_dialect_features AS df "
            f"WHERE df.dialect_id IN ({placeholders}) "
            "AND df.state_code <> '?'",
            tuple(dialect_ids),
        ).fetchall()
    states: dict[int, dict[str, str]] = {int(dialect_id): {} for dialect_id in dialect_ids}
    for dialect_id, feature_id, state_code in rows:
        states[int(dialect_id)][str(feature_id)] = str(state_code)
    return states


def _cladistic_neighbours(
    target: _DialectRef,
    k: int,
    tier: str,
    *,
    exclude_isogloss: bool,
) -> list[DialectDistance]:
    connection = get_connection()
    _require_table(connection, "mc_dialect_features", "cladistic distance")
    if exclude_isogloss:
        _require_table(connection, "mc_features", "cladistic distance")

    query = "SELECT id, slug FROM dialects WHERE id <> ?"
    parameters: list[object] = [target.id]
    if tier != "all":
        query += " AND tier = ?"
        parameters.append(tier)
    query += " ORDER BY slug"
    candidates = connection.execute(query, tuple(parameters)).fetchall()
    if not candidates:
        return []

    ids = [target.id, *(int(row[0]) for row in candidates)]
    states = _load_cladistic_states(connection, ids, exclude_isogloss=exclude_isogloss)
    target_states = states.get(target.id, {})
    distances: list[DialectDistance] = []
    for row in candidates:
        dialect_id = int(row[0])
        slug = str(row[1])
        other_states = states.get(dialect_id, {})
        shared = 0
        mismatches = 0
        for feature_id, state in target_states.items():
            other = other_states.get(feature_id)
            if other is None:
                continue
            shared += 1
            if state != other:
                mismatches += 1
        distance = 0.0 if shared == 0 else mismatches / shared
        distances.append(
            DialectDistance(target.slug, slug, distance, "cladistic", shared)
        )
    distances.sort(key=lambda item: (item.distance, item.dialect_b))
    return distances[:k]


def _phonetic_neighbours(
    target: _DialectRef,
    k: int,
    tier: str,
) -> list[DialectDistance]:
    connection = get_connection()
    query = "SELECT id, slug, tier, subgroup FROM dialects WHERE id <> ?"
    parameters: list[object] = [target.id]
    if tier != "all":
        query += " AND tier = ?"
        parameters.append(tier)
    query += " ORDER BY slug"
    candidates = connection.execute(query, tuple(parameters)).fetchall()
    readings_target = _char_readings(connection, target.id)

    distances: list[DialectDistance] = []
    for row in candidates:
        candidate = _DialectRef(
            id=int(row[0]),
            slug=str(row[1]),
            tier=str(row[2]),
            subgroup=None if row[3] is None else str(row[3]),
        )
        try:
            readings = _char_readings(connection, candidate.id)
            result = _phonetic_from_readings(
                target,
                readings_target,
                candidate,
                readings,
                chars=None,
                min_overlap=50,
                max_chars=2000,
            )
        except ValueError:
            continue
        distances.append(result)
    distances.sort(key=lambda item: (item.distance, item.dialect_b))
    return distances[:k]


def nearest_dialects(
    dialect: str,
    *,
    k: int = 5,
    metric: str = "cladistic",
    tier: str = "all",
) -> list[DialectDistance]:
    """Return the ``k`` nearest dialects, sorted by ascending distance."""
    if k <= 0:
        return []
    target = _resolve_dialect(dialect)
    if metric == "cladistic":
        return _cladistic_neighbours(target, k, tier, exclude_isogloss=True)
    if metric == "phonetic":
        return _phonetic_neighbours(target, k, tier)
    raise ValueError(f"Unsupported metric: {metric!r} (expected 'cladistic' or 'phonetic')")


def distance_matrix(
    dialects: Sequence[str],
    *,
    metric: str = "cladistic",
) -> tuple[list[str], list[list[float]]]:
    """Return a symmetric, zero-diagonal dialect distance matrix."""
    if metric not in ("cladistic", "phonetic"):
        raise ValueError(f"Unsupported metric: {metric!r} (expected 'cladistic' or 'phonetic')")
    slugs = [_resolve_dialect(dialect).slug for dialect in dialects]
    size = len(slugs)
    matrix = [[0.0 for _ in range(size)] for _ in range(size)]
    for i in range(size):
        for j in range(i + 1, size):
            if metric == "cladistic":
                result = cladistic_distance(slugs[i], slugs[j])
            else:
                result = phonetic_distance(slugs[i], slugs[j])
            matrix[i][j] = result.distance
            matrix[j][i] = result.distance
    return slugs, matrix


def _format_reflex(reflex: tuple[str, str, str, str, str]) -> str:
    return "|".join(part if part else _EMPTY_SLOT for part in reflex)


def _mc_positions(
    connection: sqlite3.Connection,
    char: str,
) -> list[tuple[str, str, str, str, str, str]]:
    _require_table(connection, "mc_positions", "MC surprisal")
    _require_table(connection, "mc_char_positions", "MC surprisal")
    variants = [char]
    if len(char) == 1 and _table_exists(connection, "simp_trad"):
        for trad in connection.execute(
            "SELECT trad FROM simp_trad WHERE simp = ? ORDER BY trad",
            (char,),
        ):
            variants.append(str(trad[0]))
        for simp in connection.execute(
            "SELECT simp FROM simp_trad WHERE trad = ? ORDER BY simp",
            (char,),
        ):
            variants.append(str(simp[0]))
    unique = tuple(dict.fromkeys(variants))
    placeholders = ",".join("?" for _ in unique)
    rows = connection.execute(
        "SELECT p.mc_initial, p.mc_voicing, p.mc_she, p.mc_division, "
        "p.mc_kaihe, p.mc_tone "
        "FROM mc_positions AS p "
        "JOIN mc_char_positions AS cp ON cp.mc_pos_id = p.id "
        f"WHERE cp.char IN ({placeholders}) "
        "ORDER BY p.id",
        unique,
    ).fetchall()
    return [
        (str(row[0]), str(row[1]), str(row[2]), str(row[3]), str(row[4]), str(row[5]))
        for row in rows
    ]


def _slot_vocabulary(connection: sqlite3.Connection, dialect_id: int, slot: str) -> int:
    row = connection.execute(
        "SELECT COUNT(DISTINCT reflex) FROM mc_reflex_priors "
        "WHERE dialect_id = ? AND slot = ?",
        (dialect_id, slot),
    ).fetchone()
    return max(1, int(row[0]) if row is not None else 1)


def _slot_probability(
    connection: sqlite3.Connection,
    dialect_id: int,
    slot: str,
    key: str,
    observed: str,
    *,
    coarse_slot: str | None = None,
    coarse_key: str | None = None,
) -> float:
    rows = connection.execute(
        "SELECT reflex, count, total FROM mc_reflex_priors "
        "WHERE dialect_id = ? AND slot = ? AND mc_key = ? "
        "ORDER BY count DESC, reflex ASC",
        (dialect_id, slot, key),
    ).fetchall()
    used_slot = slot
    if not rows and coarse_slot is not None and coarse_key is not None:
        rows = connection.execute(
            "SELECT reflex, count, total FROM mc_reflex_priors "
            "WHERE dialect_id = ? AND slot = ? AND mc_key = ? "
            "ORDER BY count DESC, reflex ASC",
            (dialect_id, coarse_slot, coarse_key),
        ).fetchall()
        used_slot = coarse_slot
    if not rows:
        return 1.0

    total = float(rows[0][2])
    if total <= 0.0:
        return 1.0
    count = 0.0
    for reflex, reflex_count, _ in rows:
        if str(reflex) == observed:
            count = float(reflex_count)
            break
    vocabulary = _slot_vocabulary(connection, dialect_id, used_slot)
    return (count + MC_ALPHA) / (total + MC_ALPHA * vocabulary)


def _mc_surprisal_for_reading(
    connection: sqlite3.Connection,
    dialect_id: int,
    positions: Sequence[tuple[str, str, str, str, str, str]],
    reading: tuple[str, str, str, str, str],
) -> float | None:
    if not positions:
        return None
    onset, medial, nucleus, coda, tone = reading
    rhyme = f"{medial}{nucleus}{coda}"
    candidates: list[float] = []
    for initial, voicing, she, division, kaihe, mc_tone in positions:
        ru_shen = "入" if mc_tone == "入" else "舒"
        onset_probability = _slot_probability(
            connection,
            dialect_id,
            "onset",
            f"{initial}|{division}|{kaihe}",
            onset,
            coarse_slot="onset_coarse",
            coarse_key=initial,
        )
        rhyme_probability = _slot_probability(
            connection,
            dialect_id,
            "rhyme",
            f"{she}|{division}|{kaihe}|{ru_shen}",
            rhyme,
            coarse_slot="rhyme_coarse",
            coarse_key=f"{she}|{ru_shen}",
        )
        tone_probability = _slot_probability(
            connection,
            dialect_id,
            "tone",
            f"{mc_tone}|{voicing}",
            tone,
        )
        bits = (
            -math.log2(onset_probability)
            - math.log2(rhyme_probability)
            - math.log2(tone_probability)
        )
        candidates.append(max(0.0, bits))
    return min(candidates) if candidates else None


def _same_subgroup_peers(
    connection: sqlite3.Connection,
    target: _DialectRef,
    k: int,
) -> list[str]:
    rows: list[tuple[str]] = []
    if target.subgroup is not None:
        rows = connection.execute(
            "SELECT slug FROM dialects WHERE id <> ? AND subgroup = ? ORDER BY slug LIMIT ?",
            (target.id, target.subgroup, k),
        ).fetchall()
    if not rows:
        rows = connection.execute(
            "SELECT slug FROM dialects WHERE id <> ? ORDER BY slug LIMIT ?",
            (target.id, k),
        ).fetchall()
    return [str(row[0]) for row in rows]


def _peer_slugs(target: _DialectRef, k: int) -> list[str]:
    connection = get_connection()
    mc_ready = all(
        _table_exists(connection, name)
        for name in ("mc_dialect_features", "mc_features")
    )
    if k <= 0:
        return []
    try:
        metric = "cladistic" if mc_ready else "phonetic"
        neighbours = nearest_dialects(target.slug, k=k, metric=metric)
        if neighbours and neighbours[0].shared_items > 0:
            return [item.dialect_b for item in neighbours]
    except (RuntimeError, ValueError, sqlite3.Error):
        pass
    if mc_ready:
        try:
            peers = [
                item.dialect_b
                for item in nearest_dialects(target.slug, k=k, metric="phonetic")
            ]
            if peers:
                return peers
        except (RuntimeError, ValueError, sqlite3.Error):
            pass
    return _same_subgroup_peers(connection, target, k)


def _peer_counter(
    connection: sqlite3.Connection,
    char: str,
    peer_slugs: Sequence[str],
) -> tuple[Counter[tuple[str, str, str, str, str]], float]:
    if not peer_slugs:
        return Counter(), 0.0
    placeholders = ",".join("?" for _ in peer_slugs)
    rows = connection.execute(
        "SELECT d.slug, cr.ipa "
        "FROM char_readings AS cr "
        "JOIN dialects AS d ON d.id = cr.dialect_id "
        f"WHERE cr.char = ? AND d.slug IN ({placeholders}) "
        "AND (cr.form IS NULL OR cr.form NOT IN (?, ?)) "
        "ORDER BY d.slug, cr.seq",
        (char, *peer_slugs, *_SIMPLIFIED_ONLY_FORMS),
    ).fetchall()
    grouped: dict[str, list[str]] = {}
    for slug, ipa in rows:
        text = str(ipa).strip()
        if text:
            grouped.setdefault(str(slug), []).append(text)

    counter: Counter[tuple[str, str, str, str, str]] = Counter()
    total_weight = 0.0
    for readings in grouped.values():
        unique = tuple(dict.fromkeys(readings))
        weight = 1.0 / len(unique)
        total_weight += 1.0
        for ipa in unique:
            counter[normalize_ipa_to_broad(ipa)] += weight
    return counter, total_weight


def _classify_quadrant(
    mc_surprisal: float | None,
    peer_surprisal: float | None,
    sister_agreement: float | None,
) -> str:
    if (
        mc_surprisal is not None
        and peer_surprisal is not None
        and mc_surprisal > MC_HIGH
        and peer_surprisal > PEER_HIGH
        and sister_agreement is not None
        and sister_agreement >= SISTER_AGREEMENT_Q1
    ):
        return "Q1_BUG"
    if (
        mc_surprisal is not None
        and peer_surprisal is not None
        and mc_surprisal > MC_HIGH
        and peer_surprisal <= PEER_LOW
    ):
        return "Q2_SUBSTRATUM"
    high_mc = mc_surprisal is not None and mc_surprisal > MC_HIGH
    high_peer = peer_surprisal is not None and peer_surprisal > PEER_HIGH
    if high_mc or high_peer:
        return "Q3_LOCAL"
    return "NORMAL"


def surprisal_score(
    char: str,
    dialect: str,
    *,
    k_peers: int = 10,
) -> list[SurprisalScore]:
    """Score every reading of ``char`` in ``dialect`` against MC and peer priors.

    Component A is the minimum hierarchical Laplace-smoothed MC surprisal over
    the character's Middle Chinese positions.  Component B compares the target
    broad reflex with the readings of ``k_peers`` nearest dialects.  The two
    components are combined as ``0.20 * MC + 0.80 * Peer`` and classified into
    ``Q1_BUG`` / ``Q2_SUBSTRATUM`` / ``Q3_LOCAL`` / ``NORMAL``.
    """
    if k_peers < 0:
        raise ValueError(f"k_peers must be >= 0, got {k_peers}")
    target = _resolve_dialect(dialect)
    connection = get_connection()
    _require_table(connection, "char_readings", "peer surprisal")
    rows = connection.execute(
        "SELECT ipa FROM char_readings "
        "WHERE dialect_id = ? AND char = ? "
        "AND (form IS NULL OR form NOT IN (?, ?)) "
        "ORDER BY seq",
        (target.id, char, *_SIMPLIFIED_ONLY_FORMS),
    ).fetchall()
    readings = [str(row[0]).strip() for row in rows if str(row[0]).strip()]
    if not readings:
        return []

    peer_slugs = _peer_slugs(target, k_peers)
    peer_counter, peer_total = _peer_counter(connection, char, peer_slugs)
    peer_vocabulary = max(1, len(peer_counter))
    mc_ready = all(
        _table_exists(connection, name)
        for name in ("mc_positions", "mc_char_positions", "mc_reflex_priors")
    )
    positions = _mc_positions(connection, char) if mc_ready else []

    scores: list[SurprisalScore] = []
    for ipa in readings:
        reflex = normalize_ipa_to_broad(ipa)
        mc_surprisal = _mc_surprisal_for_reading(connection, target.id, positions, reflex)

        peer_surprisal: float | None = None
        sister_agreement: float | None = None
        modal_reflex: str | None = None
        if peer_total > 0.0 and peer_counter:
            matching = float(peer_counter.get(reflex, 0.0))
            probability = (matching + PEER_ALPHA) / (
                peer_total + PEER_ALPHA * peer_vocabulary
            )
            peer_surprisal = max(0.0, -math.log2(probability))
            modal = max(
                peer_counter.items(),
                key=lambda item: (item[1], _format_reflex(item[0])),
            )
            modal_reflex = _format_reflex(modal[0])
            sister_agreement = modal[1] / peer_total

        combined: float | None = None
        if mc_surprisal is not None and peer_surprisal is not None:
            combined = COMBO_MC_WEIGHT * mc_surprisal + (1.0 - COMBO_MC_WEIGHT) * peer_surprisal

        scores.append(
            SurprisalScore(
                char=char,
                dialect=target.slug,
                ipa=ipa,
                mc_surprisal=mc_surprisal,
                peer_surprisal=peer_surprisal,
                combined_surprisal=combined,
                quadrant=_classify_quadrant(mc_surprisal, peer_surprisal, sister_agreement),
                sister_agreement=sister_agreement,
                modal_sister_reflex=modal_reflex,
            )
        )
    return scores
