"""Tests for the pure-stdlib dialectometry module and CLI extensions."""

from __future__ import annotations

import ast
import json
import sqlite3
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pyhakka._db as db
import pyhakka.dialectometry as dialectometry
import pytest
from pyhakka import cli
from pyhakka.dialectometry import (
    SEGMENTS,
    DialectDistance,
    SurprisalScore,
    cladistic_distance,
    distance_matrix,
    nearest_dialects,
    normalize_ipa_to_broad,
    phonetic_distance,
    segment_distance,
    surprisal_score,
    syllable_distance,
)

DIALECTOMETRY_DIR = Path(dialectometry.__file__).resolve().parent
FORBIDDEN_MODULES = {"numpy", "scipy", "pandas", "pyclts", "yaml"}
REAL_DB_PATH = Path(db.DEFAULT_DB_PATH)
requires_real_db = pytest.mark.skipif(
    not REAL_DB_PATH.exists(),
    reason=f"packaged hakka.sqlite3 not found at {REAL_DB_PATH}",
)


# ---------------------------------------------------------------------------
# Static CLTS table / normalisation / segment distances
# ---------------------------------------------------------------------------
def _imported_roots(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.append(node.module.split(".")[0])
    return roots


def test_dialectometry_has_no_third_party_imports() -> None:
    files = sorted(DIALECTOMETRY_DIR.glob("*.py"))
    assert files, "dialectometry package should contain Python modules"
    standard_library = set(sys.stdlib_module_names)
    for path in files:
        for module in _imported_roots(path):
            assert module not in FORBIDDEN_MODULES, f"{path.name} imports {module}"
            assert module in standard_library or module in {"pyhakka", "__future__"}, (
                f"{path.name} imports non-stdlib module {module}"
            )


def test_embedded_segment_inventory_is_comprehensive() -> None:
    assert len(SEGMENTS) >= 146
    for segment in ("p", "pʰ", "tɕʰ", "kʷ", "a", "ã", "m̩", "ŋ̍", "z̩", "ʐ̩"):
        assert segment in SEGMENTS


def test_normalize_ipa_to_broad_core_rules() -> None:
    assert normalize_ipa_to_broad("tʰien1") == ("tʰ", "i", "e", "n", "1")
    assert normalize_ipa_to_broad("tshəm1") == ("tsʰ", "", "ə", "m", "1")
    assert normalize_ipa_to_broad("xak8") == ("h", "", "a", "k", "8")
    assert normalize_ipa_to_broad("ȵia3") == ("ɲ", "i", "a", "", "3")
    assert normalize_ipa_to_broad("ɿ2") == ("", "", "z̩", "", "2")
    assert normalize_ipa_to_broad("ʅ2") == ("", "", "ʐ̩", "", "2")
    assert normalize_ipa_to_broad("ᴀ1") == ("", "", "a", "", "1")
    assert normalize_ipa_to_broad("ᴇ1") == ("", "", "e", "", "1")
    assert normalize_ipa_to_broad("ap̚8") == ("", "", "a", "p", "8")
    assert normalize_ipa_to_broad("tʂa1") == ("ʈʂ", "", "a", "", "1")
    assert normalize_ipa_to_broad("tʂʰa1") == ("ʈʂʰ", "", "a", "", "1")
    assert normalize_ipa_to_broad("ŋ̍6") == ("", "", "ŋ̍", "", "6")
    assert normalize_ipa_to_broad("m̩2") == ("", "", "m̩", "", "2")
    assert normalize_ipa_to_broad("n̩2") == ("", "", "n̩", "", "2")
    assert normalize_ipa_to_broad("kʷa1") == ("kʷ", "", "a", "", "1")
    assert normalize_ipa_to_broad("aʔ7") == ("", "", "a", "ʔ", "7")
    assert normalize_ipa_to_broad("") == ("", "", "", "", "")


def test_normalize_ipa_to_broad_tone_and_multisyllable() -> None:
    assert normalize_ipa_to_broad("tʰien1")[:4] == normalize_ipa_to_broad("tʰien5")[:4]
    assert normalize_ipa_to_broad("tʰien1")[4] == "1"
    assert normalize_ipa_to_broad("tʰien 1")[4] == "1"
    assert normalize_ipa_to_broad("pun1 ki2")[:4] == ("p", "", "u", "n")
    assert normalize_ipa_to_broad("tʰ i e n 1") == ("tʰ", "i", "e", "n", "1")
    assert normalize_ipa_to_broad("a\u0303") == normalize_ipa_to_broad("ã")


def test_segment_distance_identity_symmetry_bounds() -> None:
    for segment in ("p", "pʰ", "tɕʰ", "a", "ã", "m̩", "kʷ"):
        assert segment_distance(segment, segment) == 0.0
    pairs = [
        ("p", "pʰ"),
        ("p", "k"),
        ("p", "a"),
        ("a", "i"),
        ("ts", "tɕ"),
        ("m", "n"),
    ]
    for left, right in pairs:
        forward = segment_distance(left, right)
        backward = segment_distance(right, left)
        assert forward == pytest.approx(backward)
        assert 0.0 <= forward <= 1.0


def test_segment_distance_natural_class_and_ordering() -> None:
    assert segment_distance("p", "a") == 1.0
    assert segment_distance("p", "i") == 1.0
    aspiration = segment_distance("p", "pʰ")
    place = segment_distance("p", "k")
    natural_class = segment_distance("p", "a")
    assert aspiration < place < natural_class
    assert segment_distance("p", "b") < place
    assert segment_distance("a", "e") < segment_distance("a", "i")
    assert segment_distance("a", "ã") > 0.0
    assert segment_distance("a", "ã") < segment_distance("a", "e")
    assert segment_distance("kʷ", "k") > 0.0


def test_segment_distance_canonical_equivalents_and_unknowns() -> None:
    assert segment_distance("tsh", "tsʰ") == 0.0
    assert segment_distance("ȵ", "ɲ") == 0.0
    assert segment_distance("ɿ", "z̩") == 0.0
    assert segment_distance("ʅ", "ʐ̩") == 0.0
    assert segment_distance("p̚", "p") == 0.0
    assert segment_distance("☃", "☃") == 0.0
    assert segment_distance("☃", "p") == 1.0


def test_syllable_distance_properties() -> None:
    assert syllable_distance("tʰien1", "tʰien1") == 0.0
    assert syllable_distance("tʰien1", "tʰien5") == 0.0
    assert syllable_distance("tʰien1", "tʰian1") > 0.0
    assert syllable_distance("tʰien1", "tʰian1") == pytest.approx(
        syllable_distance("tʰian1", "tʰien1")
    )
    assert 0.0 <= syllable_distance("tʰien1", "kʰiau5") <= 1.0
    assert syllable_distance("tʰien1", "") < 1.0
    assert syllable_distance("", "") == 0.0


def test_syllable_distance_gap_penalty() -> None:
    low_gap = syllable_distance("tʰien1", "tʰie1", gap_penalty=0.2)
    high_gap = syllable_distance("tʰien1", "tʰie1", gap_penalty=0.8)
    assert low_gap < high_gap
    with pytest.raises(ValueError, match="gap_penalty"):
        syllable_distance("tʰien1", "tʰie1", gap_penalty=1.5)


# ---------------------------------------------------------------------------
# Real-database phonetic distances
# ---------------------------------------------------------------------------
@requires_real_db
def test_phonetic_distance_real_dialect_sanity() -> None:
    meixian_dabu = phonetic_distance("meixian", "dabu")
    meixian_changting = phonetic_distance("meixian", "changting")
    tw_meixian = phonetic_distance("tw-sixian", "meixian")
    tw_changting = phonetic_distance("tw-sixian", "changting")

    assert meixian_dabu.metric == "phonetic"
    assert meixian_dabu.dialect_b == "dabu-baihou"
    assert meixian_dabu.shared_items >= 1000
    assert meixian_dabu.distance < meixian_changting.distance
    assert tw_meixian.distance < tw_changting.distance


@requires_real_db
def test_phonetic_distance_chars_and_errors() -> None:
    limited = phonetic_distance(
        "meixian",
        "huiyang",
        chars=("人", "魚", "天", "地", "水", "火", "山", "田", "日", "月"),
        min_overlap=0,
        max_chars=10,
    )
    assert 0 <= limited.shared_items <= 10
    assert 0.0 <= limited.distance <= 1.0

    with pytest.raises(ValueError, match="Insufficient character overlap"):
        phonetic_distance("meixian", "dabu", min_overlap=10**6)
    with pytest.raises(ValueError, match="max_chars"):
        phonetic_distance("meixian", "dabu", max_chars=0)


@requires_real_db
def test_phonetic_distance_performance() -> None:
    # Warm the parse/cache path, then time the 2,000-character requirement.
    phonetic_distance("huiyang", "xingning", max_chars=200)
    started = time.perf_counter()
    result = phonetic_distance("huiyang", "xingning", max_chars=2000)
    elapsed = time.perf_counter() - started
    assert result.shared_items == 2000
    assert elapsed < 0.15, f"phonetic_distance took {elapsed * 1000:.1f} ms"


# ---------------------------------------------------------------------------
# Temporary SQLite fixtures built from real WP4 sample rows
# ---------------------------------------------------------------------------
DIALECTS: tuple[tuple[str, str, str], ...] = (
    ("changting", "core", "tingzhou"),
    ("dabu-baihou", "core", "meihui"),
    ("huiyang", "standard", "meihui"),
    ("mcp:上杭", "mcpdict", "tingzhou"),
    ("meixian", "core", "meihui"),
    ("tw-dabu", "taiwan", "meihui"),
    ("tw-hailu", "taiwan", "hailu"),
    ("tw-raoping", "taiwan", "tingzhou"),
    ("tw-sixian", "taiwan", "meihui"),
    ("wuhua", "core", "meihui"),
    ("xingning", "core", "meihui"),
)

# Representative state codes matching data/mc/mc_dialect_features.tsv.
MC_STATES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("TONE_01", ("CANON",) * 11, "tone"),
    ("INIT_01", ("ASP",) * 11, "initial"),
    (
        "FIN_01",
        ("U", "U", "U", "Y", "U", "U", "U", "U", "U", "U", "U"),
        "final",
    ),
    (
        "CODA_01",
        ("NG", "M", "M", "NASAL_V", "M", "M", "M", "M", "M", "M", "NG"),
        "coda",
    ),
    (
        "ISO_01",
        (
            "STRONG",
            "FULL",
            "STRONG",
            "PARTIAL",
            "FULL",
            "STRONG",
            "STRONG",
            "FULL",
            "FULL",
            "FULL",
            "STRONG",
        ),
        "isogloss",
    ),
)

FEATURE_METADATA: dict[str, tuple[str, str, str, str]] = {
    "TONE_01": ("平聲全清調類演變", "tone", "調∈{平} & 清濁∈{全清}", "tone"),
    "INIT_01": ("並母平聲清化送氣", "initial", "聲母∈{並} & 調∈{平}", "onset"),
    "FIN_01": ("遇攝一等 u/ou/o/y", "final", "攝∈{遇} & 等∈{一}", "rhyme"),
    "CODA_01": ("深/咸攝 -m 保留", "coda", "攝∈{深,咸}", "coda"),
    "ISO_01": ("客家核心特徵束", "isogloss", "全部對齊字音", "bundle"),
}

# Real MC positions from mc_aligned_231.tsv.gz.
MC_POSITIONS: tuple[tuple[int, str, str, str, str, str, str, str], ...] = (
    (1, "透開一歌去", "透", "全清", "果", "一", "開", "去"),
    (2, "透一模去", "透", "次清", "遇", "一", "", "去"),
)

MC_PRIORS: tuple[tuple[str, str, str, int, int], ...] = (
    ("onset", "透|一|開", "tʰ", 100, 105),
    ("onset", "透|一|", "tʰ", 100, 105),
    ("onset_coarse", "透", "tʰ", 100, 105),
    ("rhyme", "果|一|開|舒", "o", 100, 105),
    ("rhyme", "遇|一||舒", "u", 100, 105),
    ("rhyme_coarse", "果|舒", "o", 100, 105),
    ("rhyme_coarse", "遇|舒", "u", 100, 105),
    ("tone", "去|全清", "5", 100, 105),
    ("tone", "去|全清", "1", 3, 105),
    ("tone", "去|次清", "5", 100, 105),
    ("tone", "去|次清", "1", 1, 105),
)

SCHEMA = """
CREATE TABLE dialects (
    id INTEGER PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    name_trad TEXT NOT NULL,
    name_simp TEXT NOT NULL,
    tier TEXT NOT NULL,
    subgroup TEXT,
    char_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE char_readings (
    char TEXT NOT NULL,
    dialect_id INTEGER NOT NULL,
    seq INTEGER NOT NULL,
    hpp TEXT,
    ipa TEXT NOT NULL,
    form TEXT,
    mark TEXT,
    source TEXT,
    note TEXT,
    PRIMARY KEY (char, dialect_id, seq)
) WITHOUT ROWID;
CREATE TABLE mc_positions (
    id INTEGER PRIMARY KEY,
    mc_pos TEXT UNIQUE NOT NULL,
    mc_initial TEXT NOT NULL,
    mc_voicing TEXT NOT NULL,
    mc_she TEXT NOT NULL,
    mc_division TEXT NOT NULL,
    mc_kaihe TEXT NOT NULL,
    mc_tone TEXT NOT NULL
);
CREATE TABLE mc_char_positions (
    char TEXT NOT NULL,
    mc_pos_id INTEGER NOT NULL,
    PRIMARY KEY (char, mc_pos_id)
) WITHOUT ROWID;
CREATE TABLE mc_features (
    feature_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT NOT NULL,
    description TEXT NOT NULL,
    mc_condition TEXT NOT NULL,
    target_slot TEXT NOT NULL,
    codes_json TEXT NOT NULL
);
CREATE TABLE mc_dialect_features (
    dialect_id INTEGER NOT NULL,
    feature_id TEXT NOT NULL,
    state_code TEXT NOT NULL,
    dominant_reflex TEXT,
    support_count INTEGER NOT NULL,
    total_count INTEGER NOT NULL,
    dominant_ratio REAL NOT NULL,
    secondary_reflex TEXT,
    secondary_ratio REAL NOT NULL,
    entropy_bits REAL NOT NULL,
    PRIMARY KEY (dialect_id, feature_id)
) WITHOUT ROWID;
CREATE TABLE mc_reflex_priors (
    dialect_id INTEGER NOT NULL,
    slot TEXT NOT NULL,
    mc_key TEXT NOT NULL,
    reflex TEXT NOT NULL,
    count INTEGER NOT NULL,
    total INTEGER NOT NULL,
    PRIMARY KEY (dialect_id, slot, mc_key, reflex)
) WITHOUT ROWID;
"""


def _tuo_readings(mode: str) -> dict[str, str]:
    readings = {slug: "tʰo5" for slug, _, _ in DIALECTS}
    if mode in {"q1", "multi"}:
        readings["wuhua"] = "tʰo1"
    elif mode == "q2":
        readings = {slug: "tʰo1" for slug, _, _ in DIALECTS}
    elif mode == "q3":
        readings["wuhua"] = "tʰo1"
        readings["meixian"] = "tʰo1"
        readings["huiyang"] = "tʰo1"
    return readings


def _build_database(path: Path, mode: str = "q1") -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    for index, (slug, tier, subgroup) in enumerate(DIALECTS, start=1):
        connection.execute(
            "INSERT INTO dialects (id, slug, name_trad, name_simp, tier, subgroup, char_count) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (index, slug, slug, slug, tier, subgroup, 100),
        )
    for position in MC_POSITIONS:
        connection.execute(
            "INSERT INTO mc_positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            position,
        )
    connection.execute("INSERT INTO mc_char_positions VALUES ('拖', 1)")
    connection.execute("INSERT INTO mc_char_positions VALUES ('兔', 2)")
    for feature_id, states, _domain in MC_STATES:
        name, feature_domain, condition, target_slot = FEATURE_METADATA[feature_id]
        connection.execute(
            "INSERT INTO mc_features VALUES (?, ?, ?, ?, ?, ?, ?)",
            (feature_id, name, feature_domain, "", condition, target_slot, "[]"),
        )
        for index, state in enumerate(states, start=1):
            connection.execute(
                "INSERT INTO mc_dialect_features VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (index, feature_id, state, None, 1, 1, 1.0, None, 0.0, 0.0),
            )
    for index, _ in enumerate(DIALECTS, start=1):
        for slot, key, reflex, count, total in MC_PRIORS:
            connection.execute(
                "INSERT INTO mc_reflex_priors VALUES (?, ?, ?, ?, ?, ?)",
                (index, slot, key, reflex, count, total),
            )
    for index, (slug, _, _) in enumerate(DIALECTS, start=1):
        drag = _tuo_readings(mode)[slug]
        connection.execute(
            "INSERT INTO char_readings VALUES ('拖', ?, 0, NULL, ?, NULL, NULL, NULL, NULL)",
            (index, drag),
        )
        connection.execute(
            "INSERT INTO char_readings VALUES ('兔', ?, 0, NULL, 'tʰu5', NULL, NULL, NULL, NULL)",
            (index,),
        )
    if mode == "multi":
        connection.execute(
            "INSERT INTO char_readings VALUES ('拖', 10, 1, NULL, 'tʰo5', NULL, NULL, NULL, NULL)"
        )
    connection.commit()
    return connection


@pytest.fixture()
def database_factory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Callable[[str], sqlite3.Connection]]:
    connections: list[sqlite3.Connection] = []

    def make(mode: str = "q1") -> sqlite3.Connection:
        path = tmp_path / f"{mode}_{len(connections)}.sqlite3"
        connection = _build_database(path, mode)
        connections.append(connection)
        monkeypatch.setattr(db, "get_db_path", lambda: path)
        monkeypatch.setattr(db, "_CONNECTION", connection)
        return connection

    yield make
    for connection in connections:
        connection.close()


def _bare_database(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.executescript(
        "CREATE TABLE dialects (id INTEGER PRIMARY KEY, slug TEXT, tier TEXT, subgroup TEXT);"
        "CREATE TABLE char_readings (char TEXT, dialect_id INTEGER, seq INTEGER, ipa TEXT, "
        "form TEXT, PRIMARY KEY (char, dialect_id, seq));"
    )
    for index, (slug, tier, subgroup) in enumerate(DIALECTS, start=1):
        connection.execute(
            "INSERT INTO dialects VALUES (?, ?, ?, ?)", (index, slug, tier, subgroup)
        )
    readings = _tuo_readings("q1")
    for index, (slug, _, _) in enumerate(DIALECTS, start=1):
        connection.execute(
            "INSERT INTO char_readings VALUES ('拖', ?, 0, ?, NULL)",
            (index, readings[slug]),
        )
    connection.commit()
    return connection


def test_cladistic_distance_and_isogloss_filter(
    database_factory: Callable[[str], sqlite3.Connection],
) -> None:
    database_factory("q1")
    base = cladistic_distance("wuhua", "changting")
    assert isinstance(base, DialectDistance)
    assert base.metric == "cladistic"
    assert base.shared_items == 4
    assert base.distance == pytest.approx(0.25)
    assert cladistic_distance("changting", "wuhua").distance == pytest.approx(base.distance)

    with_isogloss = cladistic_distance("wuhua", "changting", exclude_isogloss=False)
    assert with_isogloss.shared_items == 5
    assert with_isogloss.distance == pytest.approx(0.4)


def test_cladistic_distance_missing_table(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "bare.sqlite3"
    connection = _bare_database(path)
    monkeypatch.setattr(db, "get_db_path", lambda: path)
    monkeypatch.setattr(db, "_CONNECTION", connection)
    try:
        with pytest.raises(RuntimeError, match="mc_dialect_features"):
            cladistic_distance("wuhua", "changting")
    finally:
        connection.close()


def test_distance_matrix_and_nearest(database_factory: Callable[[str], sqlite3.Connection]) -> None:
    database_factory("q1")
    slugs, matrix = distance_matrix(("wuhua", "changting", "meixian"))
    assert slugs == ["wuhua", "changting", "meixian"]
    assert matrix[0][0] == matrix[1][1] == matrix[2][2] == 0.0
    assert matrix[0][1] == matrix[1][0]
    assert matrix[0][2] == matrix[2][0]
    assert matrix[0][1] == pytest.approx(0.25)

    neighbours = nearest_dialects("wuhua", k=3)
    assert len(neighbours) == 3
    assert [item.distance for item in neighbours] == sorted(
        item.distance for item in neighbours
    )
    assert all(item.dialect_b != "wuhua" for item in neighbours)

    core_only = nearest_dialects("wuhua", k=3, tier="core")
    assert core_only
    expected_core = {"changting", "dabu-baihou", "meixian", "xingning"}
    assert all(item.dialect_b in expected_core for item in core_only)
    assert nearest_dialects("wuhua", k=0) == []
    with pytest.raises(ValueError, match="Unsupported metric"):
        nearest_dialects("wuhua", metric="bogus")
    with pytest.raises(ValueError, match="Unsupported metric"):
        distance_matrix(("wuhua", "meixian"), metric="bogus")


def test_surprisal_q1_bug(database_factory: Callable[[str], sqlite3.Connection]) -> None:
    database_factory("q1")
    scores = surprisal_score("拖", "wuhua")
    assert len(scores) == 1
    score = scores[0]
    assert isinstance(score, SurprisalScore)
    assert score.quadrant == "Q1_BUG"
    assert score.mc_surprisal is not None and score.mc_surprisal > 3.76
    assert score.peer_surprisal is not None and score.peer_surprisal > 3.18
    assert score.sister_agreement == pytest.approx(1.0)
    assert score.modal_sister_reflex == "tʰ|∅|o|∅|5"
    assert score.combined_surprisal == pytest.approx(
        0.20 * score.mc_surprisal + 0.80 * score.peer_surprisal
    )


def test_surprisal_q2_substratum(database_factory: Callable[[str], sqlite3.Connection]) -> None:
    database_factory("q2")
    score = surprisal_score("拖", "wuhua")[0]
    assert score.quadrant == "Q2_SUBSTRATUM"
    assert score.mc_surprisal is not None and score.mc_surprisal > 3.76
    assert score.peer_surprisal is not None and score.peer_surprisal <= 1.90
    assert score.modal_sister_reflex == "tʰ|∅|o|∅|1"


def test_surprisal_q3_local(database_factory: Callable[[str], sqlite3.Connection]) -> None:
    database_factory("q3")
    score = surprisal_score("拖", "wuhua")[0]
    assert score.quadrant == "Q3_LOCAL"
    assert score.mc_surprisal is not None and score.mc_surprisal > 3.76
    assert score.peer_surprisal is not None
    assert 1.90 < score.peer_surprisal <= 3.18
    assert score.sister_agreement == pytest.approx(0.8)


def test_surprisal_normal_and_multi_reading(
    database_factory: Callable[[str], sqlite3.Connection],
) -> None:
    database_factory("normal")
    assert surprisal_score("拖", "wuhua")[0].quadrant == "NORMAL"
    assert surprisal_score("兔", "wuhua")[0].quadrant == "NORMAL"

    database_factory("multi")
    scores = surprisal_score("拖", "wuhua")
    assert len(scores) == 2
    assert {score.quadrant for score in scores} == {"Q1_BUG", "NORMAL"}
    assert [score.ipa for score in scores] == ["tʰo1", "tʰo5"]


def test_surprisal_missing_mc_tables_falls_back_to_peers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "bare.sqlite3"
    connection = _bare_database(path)
    monkeypatch.setattr(db, "get_db_path", lambda: path)
    monkeypatch.setattr(db, "_CONNECTION", connection)
    try:
        scores = surprisal_score("拖", "wuhua", k_peers=6)
    finally:
        connection.close()
    assert len(scores) == 1
    score = scores[0]
    assert score.mc_surprisal is None
    assert score.peer_surprisal is not None and score.peer_surprisal > 3.18
    assert score.quadrant == "Q3_LOCAL"


def test_surprisal_edges(database_factory: Callable[[str], sqlite3.Connection]) -> None:
    database_factory("q1")
    assert surprisal_score("不存在的字", "wuhua") == []
    assert surprisal_score("拖", "wuhua", k_peers=0)[0].peer_surprisal is None
    with pytest.raises(ValueError, match="Unknown dialect"):
        surprisal_score("拖", "no-such-dialect")
    with pytest.raises(ValueError, match="k_peers"):
        surprisal_score("拖", "wuhua", k_peers=-1)


# ---------------------------------------------------------------------------
# CLI wiring
# ---------------------------------------------------------------------------
def test_cli_new_subcommand_wiring() -> None:
    parser = cli.build_parser()
    g2p_args = parser.parse_args(
        ["g2p", "你好", "-d", "huiyang", "--sandhi", "--fallback", "mc", "--inline"]
    )
    assert g2p_args.func is cli._cmd_g2p
    assert g2p_args.text == "你好"
    assert g2p_args.sandhi is True

    mc_args = parser.parse_args(["mc", "魚", "--json"])
    assert mc_args.func is cli._cmd_mc
    assert mc_args.char == "魚"

    feature_args = parser.parse_args(["mc", "--feature", "TONE_01", "--dialects", "meixian"])
    assert feature_args.feature == "TONE_01"

    distance_args = parser.parse_args(["distance", "meixian", "dabu", "--metric", "phonetic"])
    assert distance_args.func is cli._cmd_distance
    assert distance_args.metric == "phonetic"


@requires_real_db
def test_cli_distance_subcommand(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["distance", "meixian", "dabu", "--metric", "phonetic", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dialect_a"] == "meixian"
    assert payload["dialect_b"] == "dabu-baihou"
    assert payload["metric"] == "phonetic"
    assert 0.0 <= payload["distance"] <= 1.0

    nearest_args = [
        "distance",
        "meixian",
        "--metric",
        "phonetic",
        "--nearest",
        "2",
        "--tier",
        "core",
        "--json",
    ]
    assert cli.main(nearest_args) == 0
    neighbours = json.loads(capsys.readouterr().out)
    assert len(neighbours) == 2
    assert all(item["dialect_b"] != "meixian" for item in neighbours)
