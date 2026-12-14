"""Four-stage, multi-dialect Hakka grapheme-to-phoneme (G2P) engine.

The cascade implemented here is deliberately *evidence first*:

1. **Segmentation** -- contiguous Han runs are segmented with a deterministic
   weighted dynamic program over the dialect's attested ``word_readings`` and
   any user supplied ``custom_lexicon``.  Multi-character words receive a
   ``len ** 2 * 10`` bonus, which reproduces longest-match behaviour while
   still resolving overlapping candidates optimally.
2. **Single-character disambiguation** -- standalone Han characters are read
   from ``char_readings``.  No Mandarin frequency data is consulted.  The
   curated ``seq`` order of the dialect dictionary is authoritative; a
   bounded bonus derived from the dialect's own multi-character reading mass
   ``M(reading, char)`` only confirms a reading within that order.  Reading
   marks (``* ? @ + = -``) are penalised explicitly.
3. **Traceable OOV fallback** -- missing Han characters are either left
   empty (``fallback="none"``) or, when the Middle Chinese tables are present,
   predicted from hierarchical ``mc_reflex_priors`` and tagged
   ``provenance="mc_predicted"``.  Predicted readings never impersonate
   attested lexicon readings (D-007).
4. **Optional sandhi** -- citation forms are never modified.  When
   ``sandhi=True`` a parallel surface layer is populated by
   :func:`pyhakka.sandhi.rules.apply_sandhi`, one contiguous Han clause at a
   time.

Only the Python standard library and existing :mod:`pyhakka` modules are used.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache

from pyhakka._db import expand_char_variants, get_connection, to_simplified_char
from pyhakka.dialects import DEFAULT_DIALECT, DEFAULT_SCHEME, DialectInfo, get_dialect
from pyhakka.phon.converter import format_syllable
from pyhakka.phon.parser import parse_syllable, parse_syllables
from pyhakka.phon.schemes import get_phon_profile, normalize_scheme
from pyhakka.phon.syllable import Syllable
from pyhakka.sandhi.rules import apply_sandhi, list_sandhi_dialects

PROVENANCE_VALUES: tuple[str, ...] = (
    "attested_word",
    "attested_char",
    "custom",
    "mc_predicted",
    "oov",
    "non_han",
)

# CJK unified ideographs, compatibility ideographs, and extensions B-H.
_HAN_RANGES: tuple[tuple[int, int], ...] = (
    (0x3007, 0x3007),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x20000, 0x2FA1F),
    (0x30000, 0x323AF),
)

# Custom entries outrank every attested word.  The length term keeps longest
# match behaviour among custom entries themselves.
_CUSTOM_BONUS = 1_000_000.0
_WORD_LENGTH_WEIGHT = 10.0
# Bounded productivity confirmation: < 1.0, i.e. never enough to overturn a
# one-step difference in the dialect dictionary's own ``seq`` order.
_MASS_CAP = 30
_MASS_WEIGHT = 0.03
_SEQ_WEIGHT = 1.0
_MARK_PENALTIES: dict[str, float] = {
    "-": 0.0,
    "": 0.0,
    "*": -400.0,
    "?": -400.0,
    "@": -150.0,
    "+": -150.0,
    "=": -80.0,
}


def _is_han_char(ch: str) -> bool:
    """Return ``True`` for a single CJK unified ideograph (including extensions)."""
    if not ch:
        return False
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _HAN_RANGES)


def _split_han_runs(text: str) -> list[tuple[bool, str]]:
    """Split text into maximal ``(is_han, run)`` chunks preserving everything."""
    runs: list[tuple[bool, str]] = []
    for ch in text:
        is_han = _is_han_char(ch)
        if runs and runs[-1][0] is is_han:
            runs[-1] = (is_han, runs[-1][1] + ch)
        else:
            runs.append((is_han, ch))
    return runs


@dataclass(frozen=True)
class G2PToken:
    """One aligned unit of a G2P result.

    ``text`` is always the exact input substring.  Citation fields (``pron``,
    ``hpp``, ``ipa``) are immutable; the ``surface_*`` fields carry the
    sandhi-modified form (equal to the citation when no rule applied).
    ``candidates`` lists deduplicated readings in the requested scheme, best
    first; for multi-character word tokens it lists the attested word variants.
    """

    text: str
    pron: str
    hpp: str
    ipa: str
    surface_pron: str
    surface_hpp: str
    surface_ipa: str
    provenance: str
    is_han: bool
    sandhi_applied: bool = False
    word: str | None = None
    candidates: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.provenance not in PROVENANCE_VALUES:
            raise ValueError(
                f"Invalid provenance {self.provenance!r}; expected one of {PROVENANCE_VALUES}"
            )


@dataclass(frozen=True)
class G2PResult:
    """Sentence-level G2P output with both citation and surface layers."""

    text: str
    dialect: str
    scheme: str
    tokens: tuple[G2PToken, ...]
    sandhi: bool

    def _joined(self, attribute: str) -> str:
        return " ".join(
            value for tok in self.tokens if (value := getattr(tok, attribute))
        )

    @property
    def pron(self) -> str:
        """Citation pronunciation in the requested scheme (syllables only)."""
        return self._joined("pron")

    @property
    def surface_pron(self) -> str:
        """Surface pronunciation in the requested scheme (syllables only)."""
        return self._joined("surface_pron")

    @property
    def hpp(self) -> str:
        """Citation pronunciation in H++."""
        return self._joined("hpp")

    @property
    def surface_hpp(self) -> str:
        """Surface pronunciation in H++."""
        return self._joined("surface_hpp")

    @property
    def ipa(self) -> str:
        """Citation pronunciation in IPA."""
        return self._joined("ipa")

    @property
    def surface_ipa(self) -> str:
        """Surface pronunciation in IPA."""
        return self._joined("surface_ipa")

    def inline(self, surface: bool = False) -> str:
        """Return the input text annotated as ``text(pron)`` per token.

        Non-Han and OOV tokens are emitted verbatim, so concatenating the
        tokens always reproduces ``G2PResult.text``.
        """
        attribute = "surface_pron" if surface else "pron"
        parts: list[str] = []
        for tok in self.tokens:
            pron = getattr(tok, attribute)
            parts.append(f"{tok.text}({pron})" if pron else tok.text)
        return "".join(parts)

    @property
    def oov_chars(self) -> tuple[str, ...]:
        """Unique Han characters that could not be resolved (in first-seen order)."""
        seen: set[str] = set()
        chars: list[str] = []
        for token in self.tokens:
            if token.provenance != "oov":
                continue
            for char in token.text:
                if char not in seen:
                    seen.add(char)
                    chars.append(char)
        return tuple(chars)

    @property
    def coverage(self) -> float:
        """Fraction of Han characters with a citation reading (0.0-1.0)."""
        total = sum(len(tok.text) for tok in self.tokens if tok.is_han)
        if total == 0:
            return 1.0
        covered = sum(
            len(tok.text)
            for tok in self.tokens
            if tok.is_han and tok.provenance != "oov"
        )
        return covered / total


# ---------------------------------------------------------------------------
# Internal caches and data records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Reading:
    char: str
    hpp: str
    ipa: str
    mark: str | None
    seq: int


@dataclass(frozen=True)
class _WordEntry:
    word: str
    hpp: str
    ipa: str
    entry_type: str
    seq: int


@dataclass(frozen=True)
class _CustomEntry:
    word: str
    hpp: str
    ipa: str


@dataclass(frozen=True)
class _CustomLexicon:
    entries: Mapping[str, _CustomEntry]
    max_len: int


@dataclass(frozen=True)
class _DialectLexicon:
    words: Mapping[str, tuple[_WordEntry, ...]]
    mass: Mapping[tuple[str, str], int]
    max_len: int


@dataclass(frozen=True)
class _MCPrediction:
    hpp: str
    ipa: str
    pron: str


def _clear_caches() -> None:
    """Clear module caches (used by tests that swap the active SQLite database)."""
    _simplify_map.cache_clear()
    _dialect_lexicon.cache_clear()
    _char_readings.cache_clear()


@lru_cache(maxsize=4)
def _simplify_map() -> Mapping[str, str]:
    """Return a Traditional -> Simplified map for unambiguous mappings only."""
    conn = get_connection()
    buckets: dict[str, set[str]] = {}
    for row in conn.execute("SELECT trad, simp FROM simp_trad").fetchall():
        buckets.setdefault(str(row["trad"]), set()).add(str(row["simp"]))
    return {trad: next(iter(simps)) for trad, simps in buckets.items() if len(simps) == 1}


def _simplify_text(text: str, mapping: Mapping[str, str]) -> str:
    return "".join(mapping.get(ch, ch) for ch in text)


@lru_cache(maxsize=8)
def _dialect_lexicon(dialect_id: int) -> _DialectLexicon:
    """Build (and cache) the word lexicon plus multi-character reading mass."""
    conn = get_connection()
    simplify = _simplify_map()
    words: dict[str, list[_WordEntry]] = {}
    mass: dict[tuple[str, str], int] = {}
    counted: set[tuple[str, str]] = set()
    max_len = 0

    rows = conn.execute(
        """
        SELECT word, word_simp, hpp, ipa, char_len, entry_type, seq
        FROM word_readings
        WHERE dialect_id = ?
        ORDER BY seq, word
        """,
        (dialect_id,),
    ).fetchall()

    for row in rows:
        hpp = " ".join(str(row["hpp"] or "").split())
        if not hpp:
            continue
        char_len = int(row["char_len"])
        word = str(row["word"])
        if char_len < 2 or len(word) != char_len:
            continue
        syllables = hpp.split()
        if len(syllables) != char_len:
            continue
        entry = _WordEntry(
            word=word,
            hpp=hpp,
            ipa=" ".join(str(row["ipa"] or "").split()),
            entry_type=str(row["entry_type"] or ""),
            seq=int(row["seq"]),
        )

        forms: list[str] = [word]
        word_simp = row["word_simp"]
        if word_simp and len(str(word_simp)) == char_len:
            forms.append(str(word_simp))
        simplified = _simplify_text(word, simplify)
        if len(simplified) == char_len:
            forms.append(simplified)
        forms = list(dict.fromkeys(forms))

        for form in forms:
            if len(form) != char_len:
                continue
            words.setdefault(form, []).append(entry)
            max_len = max(max_len, char_len)
            for index, ch in enumerate(form):
                key = (form, syllables[index])
                if key in counted:
                    continue
                counted.add(key)
                mass[(ch, syllables[index])] = mass.get((ch, syllables[index]), 0) + 1

    frozen_words = {
        form: tuple(sorted(entries, key=lambda e: (e.seq, e.entry_type, e.word)))
        for form, entries in words.items()
    }
    return _DialectLexicon(words=frozen_words, mass=mass, max_len=max_len)


@lru_cache(maxsize=8192)
def _char_readings(dialect_id: int, char: str, slug: str) -> tuple[_Reading, ...]:
    """Return all readings for ``char`` in deterministic preference order.

    Core tables also contain generated Simplified duplicates whose ``seq``
    order does not always mirror the Traditional headword (for example
    ``发`` bod7/fad7 vs ``發`` fad7/bod7).  When the input is Simplified we
    therefore order readings by its primary Traditional variant, then append
    readings that only exist on the exact Simplified rows.  This keeps
    Simplified/Traditional parity without discarding genuine variants.
    """
    conn = get_connection()
    exact_rows = conn.execute(
        """
        SELECT char, seq, hpp, ipa, mark
        FROM char_readings
        WHERE char = ? AND dialect_id = ?
        ORDER BY seq
        """,
        (char, dialect_id),
    ).fetchall()

    variants = tuple(v for v in expand_char_variants(char) if v != char) if len(char) == 1 else ()
    variant_rows: list[sqlite3.Row] = []
    if variants:
        placeholders = ",".join("?" for _ in variants)
        variant_rows = conn.execute(
            f"""
            SELECT char, seq, hpp, ipa, mark
            FROM char_readings
            WHERE char IN ({placeholders}) AND dialect_id = ?
            ORDER BY char, seq
            """,
            (*variants, dialect_id),
        ).fetchall()

    if exact_rows or variant_rows:
        grouped: dict[str, list[sqlite3.Row]] = {}
        for row in variant_rows:
            grouped.setdefault(str(row["char"]), []).append(row)

        def raw_key(row: sqlite3.Row) -> str:
            return str(row["hpp"] or row["ipa"] or "")

        primary_rows = grouped.get(variants[0], []) if variants else []
        seen_keys = {raw_key(row) for row in primary_rows}
        rows = list(primary_rows)
        for row in exact_rows:
            key = raw_key(row)
            if key not in seen_keys:
                seen_keys.add(key)
                rows.append(row)
        for variant in variants[1:]:
            for row in grouped.get(variant, []):
                key = raw_key(row)
                if key not in seen_keys:
                    seen_keys.add(key)
                    rows.append(row)
    else:
        # Some MCPDict slices store only the Simplified glyph; bridge back so
        # Traditional input still resolves (and parity is preserved).
        simplified = to_simplified_char(char) if len(char) == 1 else char
        if simplified != char:
            rows = list(
                conn.execute(
                    """
                    SELECT char, seq, hpp, ipa, mark
                    FROM char_readings
                    WHERE char = ? AND dialect_id = ?
                    ORDER BY seq
                    """,
                    (simplified, dialect_id),
                ).fetchall()
            )
        else:
            rows = []

    readings: list[_Reading] = []
    seen: set[str] = set()
    for row in rows:
        raw_hpp = " ".join(str(row["hpp"] or "").split())
        raw_ipa = " ".join(str(row["ipa"] or "").split())
        hpp = raw_hpp
        syllable: Syllable | None = None
        try:
            if raw_hpp:
                syllable = parse_syllable(raw_hpp, scheme="hpp", dialect=slug)
            elif raw_ipa:
                syllable = parse_syllable(raw_ipa, scheme="ipa", dialect=slug)
        except ValueError:
            syllable = None
        if syllable is not None:
            hpp = syllable.hpp
            if not raw_hpp:
                # MCPDict stores some romanized forms in the ``ipa`` column;
                # regenerate IPA from the parsed H++ syllable for consistency.
                raw_ipa = format_syllable(syllable, scheme="ipa", dialect=slug)
        if not hpp:
            hpp = raw_ipa
        if not hpp or hpp in seen:
            continue
        seen.add(hpp)
        mark = row["mark"]
        readings.append(
            _Reading(
                char=str(row["char"]),
                hpp=hpp,
                ipa=raw_ipa,
                mark=str(mark) if mark is not None else None,
                seq=int(row["seq"]),
            )
        )
    return tuple(readings)


def _build_custom_lexicon(
    overrides: Mapping[str, str],
    dinfo: DialectInfo,
) -> _CustomLexicon:
    """Parse and index user overrides (H++ values, exact syllable count)."""
    simplify = _simplify_map()
    entries: dict[str, _CustomEntry] = {}
    for key, value in overrides.items():
        if not isinstance(key, str) or not key or not isinstance(value, str) or not value.strip():
            continue
        if not all(_is_han_char(ch) for ch in key):
            continue
        try:
            syllables = parse_syllables(value, scheme="hpp", dialect=dinfo.slug)
        except ValueError:
            continue
        if len(syllables) != len(key):
            continue
        hpp = " ".join(syl.hpp for syl in syllables)
        ipa = " ".join(format_syllable(syl, scheme="ipa", dialect=dinfo.slug) for syl in syllables)
        entry = _CustomEntry(word=key, hpp=hpp, ipa=ipa)
        forms = {key, _simplify_text(key, simplify)}
        if len(key) == 1:
            forms.update(expand_char_variants(key))
        for form in forms:
            if form:
                entries[form] = entry
    max_len = max((len(form) for form in entries), default=0)
    return _CustomLexicon(entries=entries, max_len=max_len)


def _pron_from_parts(
    hpp: str,
    ipa: str,
    scheme: str,
    slug: str,
) -> str:
    """Render a citation reading (stored H++/IPA) in ``scheme``."""
    if scheme == "hpp":
        return hpp
    if scheme == "ipa" and ipa:
        return ipa
    try:
        syllables = parse_syllables(hpp, scheme="hpp", dialect=slug)
    except ValueError:
        return hpp
    return " ".join(format_syllable(syl, scheme=scheme, dialect=slug) for syl in syllables)


def _syllable_in_scheme(syllable: Syllable, scheme: str, slug: str) -> str:
    if scheme == "hpp":
        return syllable.hpp
    return format_syllable(syllable, scheme=scheme, dialect=slug)


def _reading_score(reading: _Reading, char: str, mass: Mapping[tuple[str, str], int]) -> float:
    """Deterministic, zero-Mandarin-prior reading score.

    ``seq`` is the dialect dictionary's curated order and is authoritative
    (e.g. Huiyang ``發`` fad7 seq 0 vs bod7 seq 1; ``分`` fun1 seq 0 vs fun5
    seq 1).  The mass bonus is capped below one ``seq`` step, so it confirms
    a reading without overturning the dictionary's own ranking.
    """
    lexical_mass = max(
        mass.get((char, reading.hpp), 0),
        mass.get((reading.char, reading.hpp), 0),
    )
    productivity = min(lexical_mass, _MASS_CAP) * _MASS_WEIGHT
    mark_penalty = _MARK_PENALTIES.get(reading.mark or "", 0.0)
    return mark_penalty - _SEQ_WEIGHT * reading.seq + productivity


def _ordered_readings(
    readings: tuple[_Reading, ...],
    char: str,
    mass: Mapping[tuple[str, str], int],
) -> tuple[_Reading, ...]:
    return tuple(
        sorted(
            readings,
            key=lambda rd: (
                -_reading_score(rd, char, mass),
                rd.seq,
                rd.char != char,
                rd.hpp,
            ),
        )
    )


def _make_token(
    text: str,
    pron: str,
    hpp: str,
    ipa: str,
    provenance: str,
    *,
    word: str | None = None,
    candidates: tuple[str, ...] = (),
) -> G2PToken:
    return G2PToken(
        text=text,
        pron=pron,
        hpp=hpp,
        ipa=ipa,
        surface_pron=pron,
        surface_hpp=hpp,
        surface_ipa=ipa,
        provenance=provenance,
        is_han=True,
        word=word,
        candidates=candidates,
    )


def _non_han_token(text: str) -> G2PToken:
    return G2PToken(
        text=text,
        pron="",
        hpp="",
        ipa="",
        surface_pron="",
        surface_hpp="",
        surface_ipa="",
        provenance="non_han",
        is_han=False,
    )


def _oov_token(text: str) -> G2PToken:
    return G2PToken(
        text=text,
        pron="",
        hpp="",
        ipa="",
        surface_pron="",
        surface_hpp="",
        surface_ipa="",
        provenance="oov",
        is_han=True,
    )


def _derived_word_readings(
    char: str,
    mass: Mapping[tuple[str, str], int],
    slug: str,
) -> tuple[_Reading, ...]:
    """Derive a character reading from attested multi-character word alignments.

    Some dialect slices list a character only inside ``word_readings`` (for
    example Wuhua ``𠊎`` in ``𠊎兜``).  Those are still attested readings, not
    OOV and definitely not MC predictions, so they are used as a last resort
    before returning an OOV token.
    """
    candidates: list[tuple[int, str, str]] = []
    for (word_char, hpp), count in mass.items():
        if word_char != char:
            continue
        try:
            syllable = parse_syllable(hpp, scheme="hpp", dialect=slug)
        except ValueError:
            continue
        candidates.append(
            (count, syllable.hpp, format_syllable(syllable, scheme="ipa", dialect=slug))
        )
    if not candidates:
        return ()
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    return tuple(
        _Reading(char=char, hpp=hpp, ipa=ipa, mark=None, seq=rank)
        for rank, (_, hpp, ipa) in enumerate(candidates)
    )


def _token_for_char(
    char: str,
    dinfo: DialectInfo,
    scheme: str,
    mass: Mapping[tuple[str, str], int],
) -> G2PToken:
    readings = _char_readings(dinfo.id, char, dinfo.slug)
    if not readings:
        readings = _derived_word_readings(char, mass, dinfo.slug)
    if not readings:
        return _oov_token(char)
    ordered = _ordered_readings(readings, char, mass)
    chosen = ordered[0]
    pron = _pron_from_parts(chosen.hpp, chosen.ipa, scheme, dinfo.slug)
    candidates: list[str] = []
    for reading in ordered:
        rendered = _pron_from_parts(reading.hpp, reading.ipa, scheme, dinfo.slug)
        if rendered and rendered not in candidates:
            candidates.append(rendered)
    return _make_token(
        text=char,
        pron=pron,
        hpp=chosen.hpp,
        ipa=chosen.ipa,
        provenance="attested_char",
        candidates=tuple(candidates),
    )


def _token_for_word(
    text: str,
    entries: tuple[_WordEntry, ...],
    dinfo: DialectInfo,
    scheme: str,
) -> G2PToken:
    entry = entries[0]
    pron = _pron_from_parts(entry.hpp, entry.ipa, scheme, dinfo.slug)
    candidates: list[str] = []
    for variant in entries:
        rendered = _pron_from_parts(variant.hpp, variant.ipa, scheme, dinfo.slug)
        if rendered and rendered not in candidates:
            candidates.append(rendered)
    return _make_token(
        text=text,
        pron=pron,
        hpp=entry.hpp,
        ipa=entry.ipa,
        provenance="attested_word",
        word=entry.word,
        candidates=tuple(candidates),
    )


def _token_for_custom(
    text: str,
    entry: _CustomEntry,
    dinfo: DialectInfo,
    scheme: str,
) -> G2PToken:
    pron = _pron_from_parts(entry.hpp, entry.ipa, scheme, dinfo.slug)
    return _make_token(
        text=text,
        pron=pron,
        hpp=entry.hpp,
        ipa=entry.ipa,
        provenance="custom",
        word=entry.word,
        candidates=(pron,),
    )


# ---------------------------------------------------------------------------
# Stage 1 + 2: segmentation and single-character disambiguation
# ---------------------------------------------------------------------------


def _segment_han_run(
    run: str,
    dinfo: DialectInfo,
    lexicon: _DialectLexicon,
    custom: _CustomLexicon,
    scheme: str,
) -> list[G2PToken]:
    """Segment one contiguous Han run with a weighted Viterbi dynamic program."""
    length = len(run)
    if length == 0:
        return []
    simplify = _simplify_map()
    simplified = _simplify_text(run, simplify)

    best_score: list[float] = [float("-inf")] * (length + 1)
    choice: list[
        tuple[int, str, _CustomEntry | tuple[_WordEntry, ...] | None] | None
    ] = [None] * (length + 1)
    best_score[length] = 0.0

    for start in range(length - 1, -1, -1):
        best_key: tuple[float, int, int] | None = None
        best_pick: tuple[int, str, _CustomEntry | tuple[_WordEntry, ...] | None] | None = None

        custom_limit = min(custom.max_len, length - start)
        for span_len in range(1, custom_limit + 1):
            end = start + span_len
            entry = custom.entries.get(run[start:end])
            if entry is None:
                entry = custom.entries.get(simplified[start:end])
            if entry is None:
                continue
            total = _CUSTOM_BONUS + span_len * span_len * _WORD_LENGTH_WEIGHT + best_score[end]
            key = (total, span_len, 0)
            if best_key is None or key > best_key:
                best_key = key
                best_pick = (span_len, "custom", entry)

        word_limit = min(lexicon.max_len, length - start)
        for span_len in range(2, word_limit + 1):
            end = start + span_len
            entries = lexicon.words.get(run[start:end])
            if entries is None:
                entries = lexicon.words.get(simplified[start:end])
            if not entries:
                continue
            total = span_len * span_len * _WORD_LENGTH_WEIGHT + best_score[end]
            key = (total, span_len, 1)
            if best_key is None or key > best_key:
                best_key = key
                best_pick = (span_len, "word", entries)

        # A single attested character is always available as the final fallback.
        total = best_score[start + 1]
        key = (total, 1, 2)
        if best_key is None or key > best_key:
            best_key = key
            best_pick = (1, "char", None)

        best_score[start] = best_key[0]
        choice[start] = best_pick

    tokens: list[G2PToken] = []
    position = 0
    while position < length:
        picked = choice[position]
        if picked is None:  # pragma: no cover - defensive, DP always fills choice
            raise RuntimeError("G2P segmentation failed to produce a path")
        span_len, kind, payload = picked
        text = run[position : position + span_len]
        if kind == "custom" and isinstance(payload, _CustomEntry):
            tokens.append(_token_for_custom(text, payload, dinfo, scheme))
        elif kind == "word" and isinstance(payload, tuple):
            tokens.append(_token_for_word(text, payload, dinfo, scheme))
        else:
            tokens.append(_token_for_char(text, dinfo, scheme, lexicon.mass))
        position += span_len
    return tokens


# ---------------------------------------------------------------------------
# Stage 3: traceable Middle Chinese OOV fallback
# ---------------------------------------------------------------------------


_MC_TABLES = ("mc_positions", "mc_char_positions", "mc_reflex_priors")


def _mc_tables_available(conn: sqlite3.Connection) -> bool:
    placeholders = ",".join("?" for _ in _MC_TABLES)
    rows = conn.execute(
        f"SELECT name FROM sqlite_master WHERE type = 'table' AND name IN ({placeholders})",
        _MC_TABLES,
    ).fetchall()
    return {str(row["name"]) for row in rows} == set(_MC_TABLES)


def _pick_reflex(
    conn: sqlite3.Connection,
    dialect_id: int,
    slot: str,
    mc_key: str,
) -> tuple[str, float] | None:
    row = conn.execute(
        """
        SELECT reflex, count, total
        FROM mc_reflex_priors
        WHERE dialect_id = ? AND slot = ? AND mc_key = ?
        ORDER BY count DESC, reflex ASC
        LIMIT 1
        """,
        (dialect_id, slot, mc_key),
    ).fetchone()
    if row is None:
        return None
    total = float(row["total"] or 0)
    ratio = float(row["count"] or 0) / total if total else 0.0
    return str(row["reflex"] or ""), ratio


def _predict_mc(
    char: str,
    dinfo: DialectInfo,
    scheme: str,
    conn: sqlite3.Connection,
) -> _MCPrediction | None:
    """Predict one reading from hierarchical MC reflex priors, if available."""
    variants = tuple(v for v in expand_char_variants(char) if v != char)
    if variants:
        placeholders = ",".join("?" for _ in variants)
        rows = conn.execute(
            f"""
            SELECT p.id, p.mc_pos, p.mc_initial, p.mc_voicing, p.mc_she,
                   p.mc_division, p.mc_kaihe, p.mc_tone
            FROM mc_char_positions cp
            JOIN mc_positions p ON p.id = cp.mc_pos_id
            WHERE cp.char IN ({placeholders})
            ORDER BY CASE cp.char WHEN ? THEN 0 ELSE 1 END, p.id
            """,
            (*variants, char),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT p.id, p.mc_pos, p.mc_initial, p.mc_voicing, p.mc_she,
                   p.mc_division, p.mc_kaihe, p.mc_tone
            FROM mc_char_positions cp
            JOIN mc_positions p ON p.id = cp.mc_pos_id
            WHERE cp.char = ?
            ORDER BY p.id
            """,
            (char,),
        ).fetchall()
    if not rows:
        simplified = to_simplified_char(char) if len(char) == 1 else char
        if simplified != char:
            rows = conn.execute(
                """
                SELECT p.id, p.mc_pos, p.mc_initial, p.mc_voicing, p.mc_she,
                       p.mc_division, p.mc_kaihe, p.mc_tone
                FROM mc_char_positions cp
                JOIN mc_positions p ON p.id = cp.mc_pos_id
                WHERE cp.char = ?
                ORDER BY p.id
                """,
                (simplified,),
            ).fetchall()
    if not rows:
        return None

    best: tuple[float, int, _MCPrediction] | None = None
    for row in rows:
        initial = str(row["mc_initial"])
        division = str(row["mc_division"])
        kaihe = str(row["mc_kaihe"])
        she = str(row["mc_she"])
        tone = str(row["mc_tone"])
        voicing = str(row["mc_voicing"])
        opened = "入" if tone == "入" else "舒"

        onset = _pick_reflex(conn, dinfo.id, "onset", f"{initial}|{division}|{kaihe}")
        onset_ratio = 0.0
        if onset is None:
            onset = _pick_reflex(conn, dinfo.id, "onset_coarse", initial)
        if onset is None:
            continue

        rhyme = _pick_reflex(conn, dinfo.id, "rhyme", f"{she}|{division}|{kaihe}|{opened}")
        if rhyme is None:
            rhyme = _pick_reflex(conn, dinfo.id, "rhyme_coarse", f"{she}|{opened}")
        if rhyme is None:
            continue

        tone_reflex = _pick_reflex(conn, dinfo.id, "tone", f"{tone}|{voicing}")
        if tone_reflex is None:
            continue

        onset_value, onset_ratio = onset
        rhyme_value, rhyme_ratio = rhyme
        tone_value, tone_ratio = tone_reflex
        # CLTS reflexes may contain several space-separated segments ("a k",
        # "t sʰ"); concatenate them into one IPA syllable.
        onset_segments = "".join(onset_value.split())
        rhyme_segments = "".join(rhyme_value.split())
        tone_segments = "".join(tone_value.split())
        if not rhyme_segments:
            continue
        ipa_raw = f"{onset_segments}{rhyme_segments}{tone_segments}"
        try:
            syllable = parse_syllable(ipa_raw, scheme="ipa", dialect=dinfo.slug)
        except ValueError:
            continue
        confidence = (onset_ratio + rhyme_ratio + tone_ratio) / 3.0
        prediction = _MCPrediction(
            hpp=syllable.hpp,
            ipa=format_syllable(syllable, scheme="ipa", dialect=dinfo.slug),
            pron=_syllable_in_scheme(syllable, scheme, dinfo.slug),
        )
        key = (confidence, -int(row["id"]))
        if best is None or key > (best[0], best[1]):
            best = (confidence, -int(row["id"]), prediction)

    return best[2] if best is not None else None


def _apply_mc_fallback(
    tokens: list[G2PToken],
    dinfo: DialectInfo,
    scheme: str,
    fallback: str,
) -> list[G2PToken]:
    if fallback != "mc":
        return tokens
    conn = get_connection()
    if not _mc_tables_available(conn):
        return tokens

    resolved: list[G2PToken] = []
    for token in tokens:
        if token.provenance != "oov" or not token.is_han:
            resolved.append(token)
            continue
        prediction = _predict_mc(token.text, dinfo, scheme, conn)
        if prediction is None:
            resolved.append(token)
            continue
        resolved.append(
            replace(
                token,
                pron=prediction.pron,
                hpp=prediction.hpp,
                ipa=prediction.ipa,
                surface_pron=prediction.pron,
                surface_hpp=prediction.hpp,
                surface_ipa=prediction.ipa,
                provenance="mc_predicted",
                candidates=(prediction.pron,),
            )
        )
    return resolved


# ---------------------------------------------------------------------------
# Stage 4: optional tone sandhi
# ---------------------------------------------------------------------------


def _sandhi_spans(tokens: list[G2PToken]) -> list[list[tuple[int, G2PToken]]]:
    spans: list[list[tuple[int, G2PToken]]] = []
    current: list[tuple[int, G2PToken]] = []
    for index, token in enumerate(tokens):
        if token.is_han and token.provenance != "oov" and token.hpp:
            current.append((index, token))
        else:
            if current:
                spans.append(current)
                current = []
    if current:
        spans.append(current)
    return spans


def _apply_sandhi_stage(
    tokens: list[G2PToken],
    dinfo: DialectInfo,
    sandhi_style: str,
    scheme: str,
) -> list[G2PToken]:
    supported = list_sandhi_dialects()
    slug = dinfo.slug
    # MCPDict aliases such as ``mcp:臺灣四縣腔`` share a phonetic profile with
    # the canonical Taiwan slug; use that profile for capability/profile checks
    # while still passing the original slug to ``apply_sandhi``.
    sandhi_key = get_phon_profile(slug).slug
    if sandhi_key not in supported:
        return tokens
    if sandhi_style not in supported[sandhi_key]:
        valid = ", ".join(supported[sandhi_key])
        raise ValueError(f"Unknown sandhi profile {sandhi_style!r} for {slug!r}. Supported: {valid}")

    updated = list(tokens)
    for span in _sandhi_spans(tokens):
        chars = "".join(token.text for _, token in span)
        hpp_parts = [token.hpp for _, token in span]
        try:
            originals: list[Syllable] = []
            for part in hpp_parts:
                originals.extend(parse_syllables(part, scheme="hpp", dialect=slug))
        except ValueError:
            continue
        if len(chars) != len(originals):
            continue
        try:
            result = apply_sandhi(
                " ".join(hpp_parts),
                dialect=slug,
                chars=chars,
                profile=sandhi_style,
                scheme="hpp",
            )
        except ValueError:
            continue
        if len(result.syllables) != len(originals):
            continue

        changed = any(new != old for new, old in zip(result.syllables, originals, strict=True))
        if not changed:
            continue

        cursor = 0
        for index, token in span:
            count = len(token.hpp.split())
            new_slice = result.syllables[cursor : cursor + count]
            old_slice = originals[cursor : cursor + count]
            cursor += count
            if all(new == old for new, old in zip(new_slice, old_slice, strict=True)):
                continue
            citation_ipa = token.ipa.split()
            citation_pron = token.pron.split()
            ipa_parts: list[str] = []
            pron_parts: list[str] = []
            for offset, (new, old) in enumerate(zip(new_slice, old_slice, strict=True)):
                same_hpp = new.hpp == old.hpp
                if same_hpp and len(citation_ipa) == count:
                    ipa_parts.append(citation_ipa[offset])
                else:
                    ipa_parts.append(format_syllable(new, scheme="ipa", dialect=slug))
                reflect_value = scheme in ("ipa_value", "ipa_chao") and new != old
                if same_hpp and not reflect_value and len(citation_pron) == count:
                    pron_parts.append(citation_pron[offset])
                else:
                    pron_parts.append(_syllable_in_scheme(new, scheme, slug))
            surface_hpp = " ".join(new.hpp for new in new_slice)
            updated[index] = replace(
                token,
                surface_pron=" ".join(pron_parts),
                surface_hpp=surface_hpp,
                surface_ipa=" ".join(ipa_parts),
                sandhi_applied=surface_hpp != token.hpp,
            )
    return updated


# ---------------------------------------------------------------------------
# Public converter API
# ---------------------------------------------------------------------------


class G2PConverter:
    """Reusable four-stage G2P converter for one Hakka variety."""

    def __init__(
        self,
        dialect: str = DEFAULT_DIALECT,
        *,
        custom_lexicon: Mapping[str, str] | None = None,
    ) -> None:
        dinfo = get_dialect(dialect)
        self._dinfo = dinfo
        self._dialect = dinfo.slug
        self._custom_source: dict[str, str] = dict(custom_lexicon or {})
        self._custom = _build_custom_lexicon(self._custom_source, dinfo)

    @property
    def dialect(self) -> str:
        """Canonical dialect slug used by this converter."""
        return self._dialect

    def customize(self, overrides: Mapping[str, str]) -> G2PConverter:
        """Return a new converter with extra overrides merged into this one.

        Values are H++ transcriptions; a value with a syllable count different
        from the key is ignored.  Passing ``None`` for a key removes it.
        """
        merged = dict(self._custom_source)
        for key, value in overrides.items():
            if not key:
                continue
            if value is None:
                merged.pop(key, None)
            else:
                merged[key] = value
        return G2PConverter(self._dialect, custom_lexicon=merged)

    def convert(
        self,
        text: str,
        *,
        scheme: str = DEFAULT_SCHEME,
        sandhi: bool = False,
        sandhi_style: str = "standard",
        fallback: str = "none",
    ) -> G2PResult:
        """Run the four-stage cascade over ``text``."""
        if fallback not in ("none", "mc"):
            raise ValueError(f"fallback must be 'none' or 'mc', got {fallback!r}")
        canonical_scheme = normalize_scheme(scheme)
        lexicon = _dialect_lexicon(self._dinfo.id)

        tokens: list[G2PToken] = []
        for is_han, run in _split_han_runs(text):
            if is_han:
                tokens.extend(
                    _segment_han_run(run, self._dinfo, lexicon, self._custom, canonical_scheme)
                )
            else:
                tokens.append(_non_han_token(run))

        tokens = _apply_mc_fallback(tokens, self._dinfo, canonical_scheme, fallback)
        if sandhi:
            tokens = _apply_sandhi_stage(tokens, self._dinfo, sandhi_style, canonical_scheme)

        return G2PResult(
            text=text,
            dialect=self._dialect,
            scheme=canonical_scheme,
            tokens=tuple(tokens),
            sandhi=sandhi,
        )


def g2p(
    text: str,
    dialect: str = DEFAULT_DIALECT,
    *,
    scheme: str = DEFAULT_SCHEME,
    sandhi: bool = False,
    sandhi_style: str = "standard",
    fallback: str = "none",
    custom_lexicon: Mapping[str, str] | None = None,
) -> G2PResult:
    """Convert ``text`` to a :class:`G2PResult` for ``dialect``."""
    converter = G2PConverter(dialect, custom_lexicon=custom_lexicon)
    return converter.convert(
        text,
        scheme=scheme,
        sandhi=sandhi,
        sandhi_style=sandhi_style,
        fallback=fallback,
    )


def g2p_text(
    text: str,
    dialect: str = DEFAULT_DIALECT,
    *,
    scheme: str = DEFAULT_SCHEME,
    sandhi: bool = False,
    sandhi_style: str = "standard",
    fallback: str = "none",
    custom_lexicon: Mapping[str, str] | None = None,
) -> str:
    """Return the space-separated pronunciation string for ``text``.

    When ``sandhi=True`` the surface (sandhi-applied) pronunciation is
    returned; citation readings remain available on :class:`G2PResult`.
    """
    return g2p(
        text,
        dialect,
        scheme=scheme,
        sandhi=sandhi,
        sandhi_style=sandhi_style,
        fallback=fallback,
        custom_lexicon=custom_lexicon,
    ).surface_pron
