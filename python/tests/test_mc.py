"""WP2 acceptance tests for the Middle Chinese extension (``pyhakka.mc``).

The suite runs against the database selected by ``PYHAKKA_DB_PATH`` (normally a
freshly built ``build_out/hakka.sqlite3``).  Synthetic mini-databases exercise
hierarchical backoff and missing-extension handling without touching the real
compiled database.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sqlite3
import sys
from dataclasses import fields, is_dataclass
from pathlib import Path
from typing import Any

import pyhakka
import pytest
from pyhakka import _db
from pyhakka.dialects import get_dialect
from pyhakka.lexicon import lookup_char
from pyhakka.mc import (
    MCFeatureInfo,
    MCFeatureValue,
    MCPosition,
    MCPrediction,
    MCReflexSummary,
    compare_mc_feature,
    get_dialect_features,
    list_mc_features,
    lookup_mc,
    predict_mc_reflex,
    query_mc_chars,
    query_mc_reflexes,
)

EXPECTED_MC_COUNTS = {
    "mc_positions": 3467,
    "mc_char_positions": 17156,
    "mc_features": 105,
    "mc_dialect_features": 24045,
    "mc_reflex_priors": 240315,
}
EXPECTED_PRIOR_SLOT_COUNTS = {
    "onset": 89430,
    "onset_coarse": 31192,
    "rhyme": 78954,
    "rhyme_coarse": 25658,
    "tone": 15081,
}
BASE_DIALECT_COUNT = 229
MC_TABLE_COLUMNS = {
    "mc_positions": [
        "id",
        "mc_pos",
        "mc_initial",
        "mc_voicing",
        "mc_she",
        "mc_division",
        "mc_kaihe",
        "mc_tone",
    ],
    "mc_char_positions": ["char", "mc_pos_id"],
    "mc_features": [
        "feature_id",
        "name",
        "domain",
        "description",
        "mc_condition",
        "target_slot",
        "codes_json",
    ],
    "mc_dialect_features": [
        "dialect_id",
        "feature_id",
        "state_code",
        "dominant_reflex",
        "support_count",
        "total_count",
        "dominant_ratio",
        "secondary_reflex",
        "secondary_ratio",
        "entropy_bits",
    ],
    "mc_reflex_priors": [
        "dialect_id",
        "slot",
        "mc_key",
        "reflex",
        "count",
        "total",
    ],
}


# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------


def active_db_path() -> Path:
    override = os.environ.get("PYHAKKA_DB_PATH", "").strip()
    return Path(override) if override else _db.DEFAULT_DB_PATH


def connect(path: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path or active_db_path()))
    conn.row_factory = sqlite3.Row
    return conn


@pytest.fixture(scope="session", autouse=True)
def require_mc_extension() -> None:
    path = active_db_path()
    if not path.exists():
        pytest.skip(f"PyHakka database not found at {path}")
    conn = connect(path)
    try:
        tables = {
            str(row[0])
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    finally:
        conn.close()
    if "mc_positions" not in tables:
        pytest.skip("database was built without the MC extension")


@pytest.fixture()
def synthetic_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "synthetic.sqlite3"
    _build_synthetic_db(path)
    previous = os.environ.get("PYHAKKA_DB_PATH")
    monkeypatch.setenv("PYHAKKA_DB_PATH", str(path))
    _db.reset_connection()
    get_dialect.cache_clear()
    try:
        yield path
    finally:
        _db.reset_connection()
        get_dialect.cache_clear()
        if previous is None:
            monkeypatch.delenv("PYHAKKA_DB_PATH", raising=False)
        else:
            monkeypatch.setenv("PYHAKKA_DB_PATH", previous)
        _db.reset_connection()


def _dialect_row(dialect_id: int, slug: str) -> tuple[Any, ...]:
    tones = {str(i): {"name": f"調{i}", "value": value} for i, value in enumerate(
        ["44", "11", "31", "53", "33", "22", "1", "5"], start=1
    )}
    return (
        dialect_id,
        slug,
        slug,
        slug,
        "core",
        None,
        None,
        None,
        None,
        0,
        0,
        json.dumps(tones, ensure_ascii=False, separators=(",", ":")),
        0,
        0,
        0,
        0,
        "CC BY 4.0",
        None,
    )


def _build_synthetic_db(path: Path) -> None:
    """Create a minimal but contract-shaped database for backoff tests."""
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE dialects (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE NOT NULL,
            name_trad TEXT NOT NULL,
            name_simp TEXT NOT NULL,
            tier TEXT NOT NULL,
            subgroup TEXT,
            location TEXT,
            lat REAL,
            lon REAL,
            is_island INTEGER NOT NULL DEFAULT 0,
            is_historical INTEGER NOT NULL DEFAULT 0,
            tones_json TEXT NOT NULL,
            use_tone_value INTEGER NOT NULL DEFAULT 0,
            has_words INTEGER NOT NULL DEFAULT 0,
            char_count INTEGER NOT NULL DEFAULT 0,
            word_count INTEGER NOT NULL DEFAULT 0,
            source_license TEXT NOT NULL,
            reference TEXT
        );
        CREATE TABLE dialect_aliases (
            alias TEXT PRIMARY KEY,
            dialect_id INTEGER NOT NULL REFERENCES dialects(id)
        );
        CREATE TABLE simp_trad (
            simp TEXT NOT NULL,
            trad TEXT NOT NULL,
            PRIMARY KEY (simp, trad)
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
            mc_pos_id INTEGER NOT NULL REFERENCES mc_positions(id),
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
            dialect_id INTEGER NOT NULL REFERENCES dialects(id),
            feature_id TEXT NOT NULL REFERENCES mc_features(feature_id),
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
            dialect_id INTEGER NOT NULL REFERENCES dialects(id),
            slot TEXT NOT NULL,
            mc_key TEXT NOT NULL,
            reflex TEXT NOT NULL,
            count INTEGER NOT NULL,
            total INTEGER NOT NULL,
            PRIMARY KEY (dialect_id, slot, mc_key, reflex)
        ) WITHOUT ROWID;
        """
    )
    dialects = [
        (1, "testbackoff"),
        (2, "testfine"),
        (3, "testrhymebackoff"),
        (4, "testfallback"),
    ]
    for dialect_id, slug in dialects:
        conn.execute(
            "INSERT INTO dialects VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            _dialect_row(dialect_id, slug),
        )
        conn.execute(
            "INSERT INTO dialect_aliases VALUES (?, ?)",
            (slug, dialect_id),
        )
    conn.execute(
        "INSERT INTO mc_positions "
        "VALUES (1, '見開一東平', '見', '全清', '通', '一', '開', '平')"
    )
    conn.execute("INSERT INTO mc_char_positions VALUES ('工', 1)")
    priors = [
        # dialect 1: onset fine slot absent -> coarse backoff.
        (1, "onset_coarse", "見", "k", 8, 10),
        (1, "rhyme", "通|一|開|舒", "u ŋ", 9, 10),
        (1, "tone", "平|全清", "1", 10, 10),
        # dialect 2: fine onset wins over a much more frequent coarse row.
        (2, "onset", "見|一|開", "f", 9, 10),
        (2, "onset_coarse", "見", "k", 90, 100),
        (2, "rhyme", "通|一|開|舒", "u ŋ", 9, 10),
        (2, "tone", "平|全清", "1", 10, 10),
        # dialect 3: rhyme fine slot absent -> coarse backoff.
        (3, "onset", "見|一|開", "k", 9, 10),
        (3, "rhyme_coarse", "通|舒", "o ŋ", 9, 10),
        (3, "tone", "平|全清", "1", 10, 10),
        # dialect 4: unparseable broad IPA -> H++ falls back to IPA.
        (4, "onset", "見|一|開", "k", 9, 10),
        (4, "rhyme", "通|一|開|舒", "!", 9, 10),
        (4, "tone", "平|全清", "1", 10, 10),
    ]
    conn.executemany("INSERT INTO mc_reflex_priors VALUES (?, ?, ?, ?, ?, ?)", priors)
    conn.commit()
    conn.close()


def _single_position_chars() -> list[str]:
    return list(
        "東天飛人三見水山心田馬魚風雨火土金米手口耳鼻年月日大中小來去上下左右"
    )


def _strip_tone(ipa: str) -> str:
    return re.sub(r"[0-9]+$", "", ipa.strip())


# ---------------------------------------------------------------------------
# Contract shape
# ---------------------------------------------------------------------------


def test_dataclass_field_contract() -> None:
    expected = {
        MCPosition: [
            "id",
            "mc_pos",
            "initial",
            "voicing",
            "she",
            "division",
            "kaihe",
            "tone",
        ],
        MCFeatureInfo: [
            "feature_id",
            "name",
            "domain",
            "description",
            "mc_condition",
            "target_slot",
            "codes",
        ],
        MCFeatureValue: [
            "dialect",
            "feature_id",
            "state_code",
            "dominant_reflex",
            "support_count",
            "total_count",
            "dominant_ratio",
            "secondary_reflex",
            "secondary_ratio",
            "entropy_bits",
        ],
        MCReflexSummary: [
            "dialect",
            "modal_reflex",
            "total_readings",
            "reflex_counts",
            "sample_chars",
        ],
        MCPrediction: ["onset", "rhyme", "tone", "ipa", "hpp", "confidence", "mc_pos"],
    }
    for cls, names in expected.items():
        assert is_dataclass(cls)
        assert [item.name for item in fields(cls)] == names


def test_module_exports_all_contract_symbols() -> None:
    from pyhakka import mc

    for name in (
        "MCPosition",
        "MCFeatureInfo",
        "MCFeatureValue",
        "MCReflexSummary",
        "MCPrediction",
        "lookup_mc",
        "query_mc_chars",
        "query_mc_reflexes",
        "list_mc_features",
        "get_dialect_features",
        "compare_mc_feature",
        "predict_mc_reflex",
    ):
        assert hasattr(mc, name)


def test_source_uses_future_annotations() -> None:
    package = Path(pyhakka.__file__).resolve().parent
    for relative in ("_db.py", "mc/__init__.py", "mc/query.py"):
        text = (package / relative).read_text(encoding="utf-8")
        assert "from __future__ import annotations" in text


# ---------------------------------------------------------------------------
# Database structure, counts, and budget
# ---------------------------------------------------------------------------


def test_database_size_budget() -> None:
    path = active_db_path()
    size = path.stat().st_size
    assert size <= 56 * 1024 * 1024, f"database is {size / 1024 / 1024:.2f} MiB (> 56 MiB)"


def test_five_mc_tables_and_columns() -> None:
    conn = connect()
    try:
        for table, expected_columns in MC_TABLE_COLUMNS.items():
            columns = [str(row["name"]) for row in conn.execute(f"PRAGMA table_info({table})")]
            assert columns == expected_columns, table
    finally:
        conn.close()


def test_exact_row_counts() -> None:
    conn = connect()
    try:
        for table, expected in EXPECTED_MC_COUNTS.items():
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count == expected, table
        assert conn.execute("SELECT COUNT(*) FROM dialects").fetchone()[0] == BASE_DIALECT_COUNT
        assert conn.execute("SELECT COUNT(*) FROM char_readings").fetchone()[0] == 706724
        assert conn.execute("SELECT COUNT(*) FROM word_readings").fetchone()[0] == 242254
    finally:
        conn.close()


def test_required_mc_indexes_exist() -> None:
    conn = connect()
    try:
        names = {
            str(row[0])
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")
        }
    finally:
        conn.close()
    assert {"idx_mc_char_pos_id", "idx_mc_df_feature"} <= names


def test_prior_rows_by_slot() -> None:
    conn = connect()
    try:
        rows = {
            str(row["slot"]): int(row["n"])
            for row in conn.execute(
                "SELECT slot, COUNT(*) AS n FROM mc_reflex_priors GROUP BY slot"
            )
        }
    finally:
        conn.close()
    assert rows == EXPECTED_PRIOR_SLOT_COUNTS


def test_prior_rows_are_top5_with_consistent_totals() -> None:
    conn = connect()
    try:
        oversized = conn.execute(
            "SELECT COUNT(*) FROM (SELECT 1 FROM mc_reflex_priors "
            "GROUP BY dialect_id, slot, mc_key HAVING COUNT(*) > 5)"
        ).fetchone()[0]
        assert oversized == 0
        bad_totals = conn.execute(
            "SELECT COUNT(*) FROM (SELECT 1 FROM mc_reflex_priors "
            "GROUP BY dialect_id, slot, mc_key "
            "HAVING SUM(count) > MAX(total) OR MAX(total) != MIN(total))"
        ).fetchone()[0]
        assert bad_totals == 0
        bad_counts = conn.execute(
            "SELECT COUNT(*) FROM mc_reflex_priors WHERE count <= 0 OR count > total"
        ).fetchone()[0]
        assert bad_counts == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM mc_reflex_priors WHERE total <= 0"
        ).fetchone()[0] == 0
    finally:
        conn.close()


def test_referential_integrity() -> None:
    conn = connect()
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM mc_char_positions "
            "WHERE mc_pos_id NOT IN (SELECT id FROM mc_positions)"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM mc_dialect_features "
            "WHERE feature_id NOT IN (SELECT feature_id FROM mc_features) "
            "OR dialect_id NOT IN (SELECT id FROM dialects)"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM mc_reflex_priors "
            "WHERE dialect_id NOT IN (SELECT id FROM dialects)"
        ).fetchone()[0] == 0
    finally:
        conn.close()


def test_manifest_records_mc_counts() -> None:
    manifest_path = _db.get_manifest_path()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["mc"]["enabled"] is True
    for table, expected in EXPECTED_MC_COUNTS.items():
        assert manifest["counts"][table] == expected
        assert manifest["mc"]["counts"][table] == expected
    assert manifest["counts"]["total_dialects"] == BASE_DIALECT_COUNT
    assert manifest["mc"]["dialects"] == BASE_DIALECT_COUNT


# ---------------------------------------------------------------------------
# MC positions and characters
# ---------------------------------------------------------------------------


def test_lookup_mc_single_position() -> None:
    positions = lookup_mc("東")
    assert len(positions) == 1
    position = positions[0]
    assert isinstance(position, MCPosition)
    assert position.mc_pos == "端一東平"
    assert position.initial == "端"
    assert position.voicing == "全清"
    assert position.she == "通"
    assert position.division == "一"
    assert position.kaihe == ""
    assert position.tone == "平"
    assert position.id > 0


def test_lookup_mc_simplified_and_traditional() -> None:
    pairs = [
        ("見", "见"),
        ("東", "东"),
        ("飛", "飞"),
        ("龍", "龙"),
        ("學", "学"),
        ("國", "国"),
        ("語", "语"),
        ("風", "风"),
        ("門", "门"),
        ("車", "车"),
    ]
    for traditional, simplified in pairs:
        trad_positions = lookup_mc(traditional)
        simp_positions = lookup_mc(simplified)
        assert trad_positions
        assert sorted(p.mc_pos for p in trad_positions) == sorted(
            p.mc_pos for p in simp_positions
        )
        assert all(isinstance(p, MCPosition) for p in simp_positions)


def test_lookup_mc_simplified_covers_all_variants() -> None:
    from pyhakka._db import expand_char_variants

    for simplified in ("发", "干", "只", "系", "表", "里"):
        variants = expand_char_variants(simplified)
        assert variants[0] == simplified
        simplified_positions = {position.mc_pos for position in lookup_mc(simplified)}
        for variant in variants[1:]:
            variant_positions = {position.mc_pos for position in lookup_mc(variant)}
            assert variant_positions <= simplified_positions, (simplified, variant)


def test_lookup_mc_invalid_inputs() -> None:
    assert lookup_mc("") == []
    assert lookup_mc("未知字") == []


def test_query_mc_chars_by_initial_and_division() -> None:
    rows = query_mc_chars(initial="見", division="三", limit=50)
    assert rows
    assert len(rows) <= 50
    for char, position in rows:
        assert isinstance(char, str) and len(char) == 1
        assert position.initial == "見"
        assert position.division == "三"
    ordered = query_mc_chars(initial="見", division="三", limit=50)
    assert [(char, pos.id) for char, pos in rows] == [
        (char, pos.id) for char, pos in ordered
    ]


def test_query_mc_chars_mc_pos_and_limited() -> None:
    rows = query_mc_chars(mc_pos="端一東平")
    assert rows
    assert all(position.mc_pos == "端一東平" for _, position in rows)
    assert len(rows) == len({char for char, _ in rows})
    assert query_mc_chars(mc_pos="端一東平", limit=0) == []
    assert query_mc_chars(initial="不存在的聲母") == []


def test_query_mc_chars_default_limit() -> None:
    rows = query_mc_chars(tone="平")
    assert len(rows) == 500


# ---------------------------------------------------------------------------
# Feature catalogue
# ---------------------------------------------------------------------------


def test_list_mc_features_complete() -> None:
    features = list_mc_features()
    assert len(features) == 105
    assert len({feature.feature_id for feature in features}) == 105
    assert all(isinstance(feature, MCFeatureInfo) for feature in features)
    assert {feature.domain for feature in features} == {
        "tone",
        "initial",
        "final",
        "coda",
        "isogloss",
    }
    domain_counts: dict[str, int] = {}
    for feature in features:
        domain_counts[feature.domain] = domain_counts.get(feature.domain, 0) + 1
        assert feature.name
        assert feature.description
        assert feature.mc_condition
        assert feature.target_slot
        assert feature.codes
        for code in feature.codes:
            assert code["code_id"]
            assert "label" in code
    assert domain_counts == {"tone": 20, "initial": 36, "final": 24, "coda": 16, "isogloss": 9}


def test_list_mc_features_domain_filter_and_errors() -> None:
    assert len(list_mc_features("initial")) == 36
    assert len(list_mc_features("isogloss")) == 9
    assert all(f.domain == "tone" for f in list_mc_features("tone"))
    with pytest.raises(ValueError, match="Unknown MC feature domain"):
        list_mc_features("bogus")


def test_feature_ids_are_frozen() -> None:
    features = list_mc_features()
    assert features[0].feature_id == "CODA_01"
    assert features[-1].feature_id == "TONE_20"
    assert {"TONE_01", "INIT_01", "FIN_01", "CODA_01", "ISO_01"} <= {
        feature.feature_id for feature in features
    }


# ---------------------------------------------------------------------------
# 229 x 105 dialect-feature completeness
# ---------------------------------------------------------------------------


def test_dialect_feature_matrix_is_complete() -> None:
    conn = connect()
    try:
        assert conn.execute(
            "SELECT COUNT(DISTINCT dialect_id) FROM mc_dialect_features"
        ).fetchone()[0] == 229
        assert conn.execute(
            "SELECT COUNT(DISTINCT feature_id) FROM mc_dialect_features"
        ).fetchone()[0] == 105
        assert conn.execute(
            "SELECT COUNT(*) FROM (SELECT dialect_id FROM mc_dialect_features "
            "GROUP BY dialect_id HAVING COUNT(*) != 105)"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM (SELECT feature_id FROM mc_dialect_features "
            "GROUP BY feature_id HAVING COUNT(*) != 229)"
        ).fetchone()[0] == 0
        assert 105 * 229 == 24045
    finally:
        conn.close()


def test_all_229_dialects_expose_105_features() -> None:
    conn = connect()
    try:
        slugs = [str(row[0]) for row in conn.execute("SELECT slug FROM dialects ORDER BY id")]
    finally:
        conn.close()
    assert len(slugs) == 229
    feature_ids = {feature.feature_id for feature in list_mc_features()}
    for slug in slugs:
        values = get_dialect_features(slug)
        assert len(values) == 105, slug
        assert set(values) == feature_ids, slug
        assert all(isinstance(value, MCFeatureValue) for value in values.values())
        assert all(value.dialect == slug for value in values.values())


def test_all_105_features_expose_229_dialects() -> None:
    for feature in list_mc_features():
        values = compare_mc_feature(feature.feature_id)
        assert len(values) == 229, feature.feature_id
        assert all(value.feature_id == feature.feature_id for value in values.values())


def test_dialect_feature_domains_and_errors() -> None:
    tone_values = get_dialect_features("meixian", domain="tone")
    assert len(tone_values) == 20
    assert len(get_dialect_features("meixian", domain="initial")) == 36
    with pytest.raises(KeyError, match="Unknown Hakka dialect"):
        get_dialect_features("definitely-not-a-dialect")
    with pytest.raises(ValueError, match="Unknown MC feature domain"):
        get_dialect_features("meixian", domain="bogus")


def test_dialect_feature_value_integrity() -> None:
    conn = connect()
    try:
        bad_ratio = conn.execute(
            "SELECT COUNT(*) FROM mc_dialect_features WHERE dominant_ratio < 0 "
            "OR dominant_ratio > 1 OR secondary_ratio < 0 OR secondary_ratio > 1"
        ).fetchone()[0]
        assert bad_ratio == 0
        bad_counts = conn.execute(
            "SELECT COUNT(*) FROM mc_dialect_features "
            "WHERE support_count < 0 OR support_count > total_count"
        ).fetchone()[0]
        assert bad_counts == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM mc_dialect_features WHERE entropy_bits < 0"
        ).fetchone()[0] == 0
        rows = conn.execute(
            "SELECT feature_id, state_code FROM mc_dialect_features"
        ).fetchall()
    finally:
        conn.close()
    allowed: dict[str, set[str]] = {
        feature.feature_id: {code["code_id"] for code in feature.codes}
        for feature in list_mc_features()
    }
    for row in rows:
        assert row["state_code"] == "?" or row["state_code"] in allowed[row["feature_id"]]


def test_compare_mc_feature_filters() -> None:
    all_values = compare_mc_feature("TONE_01")
    assert len(all_values) == 229
    core_values = compare_mc_feature("TONE_01", tier="core")
    assert len(core_values) == 10
    assert set(core_values) == {
        "meixian",
        "changting",
        "xingning",
        "wuhua",
        "dabu-baihou",
        "huiyang-danshui",
        "huiyang-1987",
        "huidong-daling",
        "shenzhen-baoan",
        "hongkong-newterritories",
    }
    selected = compare_mc_feature("TONE_01", ["meixian", "huiyang"])
    assert list(selected) == ["huiyang", "meixian"]
    with pytest.raises(ValueError, match="Unknown MC feature"):
        compare_mc_feature("NOT_A_FEATURE")
    with pytest.raises(KeyError, match="Unknown Hakka dialect"):
        compare_mc_feature("TONE_01", ["definitely-not-a-dialect"])
    with pytest.raises(ValueError, match="Unknown MC tier"):
        compare_mc_feature("TONE_01", tier="bogus")


# ---------------------------------------------------------------------------
# Reflex queries
# ---------------------------------------------------------------------------


def test_voiced_obstruents_aspirate() -> None:
    for initial in ("並", "定", "澄", "羣", "從"):
        summaries = query_mc_reflexes(
            initial=initial,
            voicing="全濁",
            dialects=["meixian", "huiyang", "changting"],
        )
        assert set(summaries) == {"meixian", "huiyang", "changting"}
        for summary in summaries.values():
            assert "ʰ" in summary.modal_reflex, (initial, summary)


def test_xiao_xia_hekou_reflexes() -> None:
    for initial in ("曉", "匣"):
        summaries = query_mc_reflexes(
            initial=initial,
            kaihe="合",
            dialects=["meixian", "huiyang", "changting"],
        )
        assert summaries
        for summary in summaries.values():
            assert summary.modal_reflex in {"f", "v", "h", "hu", ""}, summary


def test_jian_series_third_division() -> None:
    summaries = query_mc_reflexes(
        initial="見",
        division="三",
        dialects=["meixian", "huiyang", "xingning", "changting"],
    )
    assert summaries
    assert summaries["meixian"].modal_reflex == "k"
    assert summaries["huiyang"].modal_reflex == "k"
    assert summaries["xingning"].modal_reflex == "k"
    assert summaries["changting"].modal_reflex in {"tɕ", "tʃ"}


def test_tone_slot_voiced_departing() -> None:
    summaries = query_mc_reflexes(
        tone="去",
        voicing="全濁",
        dialects=["meixian", "huiyang"],
    )
    assert summaries
    for summary in summaries.values():
        assert set(summary.reflex_counts) <= {str(i) for i in range(1, 11)}
        assert "5" in summary.reflex_counts


def test_query_mc_reflexes_shape() -> None:
    summaries = query_mc_reflexes()
    assert len(summaries) == 229
    for slug, summary in summaries.items():
        assert slug == summary.dialect
        assert isinstance(summary, MCReflexSummary)
        assert summary.total_readings > 0
        assert summary.reflex_counts
        assert summary.modal_reflex in summary.reflex_counts
        assert sum(summary.reflex_counts.values()) <= summary.total_readings
        assert summary.modal_reflex == max(
            summary.reflex_counts, key=lambda reflex: summary.reflex_counts[reflex]
        )
        assert summary.sample_chars
        assert len(summary.sample_chars) <= 12
        assert list(summary.sample_chars) == sorted(summary.sample_chars)


def test_query_mc_reflexes_tier_and_dialects() -> None:
    core = query_mc_reflexes(initial="見", tier="core")
    assert len(core) == 10
    explicit = query_mc_reflexes(initial="見", dialects=["meixian", "huiyang"])
    assert list(explicit) == ["huiyang", "meixian"]
    assert query_mc_reflexes(initial="不存在的聲母") == {}
    with pytest.raises(ValueError, match="Unknown MC tier"):
        query_mc_reflexes(initial="見", tier="bogus")
    with pytest.raises(KeyError, match="Unknown Hakka dialect"):
        query_mc_reflexes(initial="見", dialects=["definitely-not-a-dialect"])


def test_query_mc_reflexes_scheme_ipa() -> None:
    summaries = query_mc_reflexes(initial="見", division="三", dialects=["meixian"], scheme="ipa")
    assert summaries["meixian"].modal_reflex == "k"
    with pytest.raises(ValueError, match="Unsupported|scheme"):
        query_mc_reflexes(initial="見", dialects=["meixian"], scheme="not-a-scheme")


def test_query_mc_reflexes_samples_are_mc_chars() -> None:
    summaries = query_mc_reflexes(initial="端", division="一", dialects=["meixian"])
    sample = summaries["meixian"].sample_chars
    assert sample
    queried = {char for char, position in query_mc_chars(initial="端", division="一", limit=5000)}
    assert set(sample) <= queried


# ---------------------------------------------------------------------------
# Prediction
# ---------------------------------------------------------------------------


def test_predict_known_monosyllable() -> None:
    prediction = predict_mc_reflex("東", "meixian")
    assert prediction is not None
    assert isinstance(prediction, MCPrediction)
    assert prediction.mc_pos == "端一東平"
    assert prediction.onset == "t"
    assert prediction.rhyme == "u ŋ"
    assert prediction.tone == "1"
    assert prediction.ipa == "tuŋ1"
    assert prediction.hpp == "dung1"
    assert 0.0 < prediction.confidence <= 1.0


def test_predict_across_dialects() -> None:
    for dialect in (
        "meixian",
        "huiyang",
        "changting",
        "tw-sixian",
        "1860新安",
        "mcp:陸河",
    ):
        prediction = predict_mc_reflex("東", dialect)
        assert prediction is not None
        assert prediction.ipa
        assert prediction.hpp
        assert 0.0 < prediction.confidence <= 1.0
        assert prediction.mc_pos == "端一東平"


def test_predict_explicit_position_and_type_errors() -> None:
    positions = lookup_mc("見")
    jian = next(position for position in positions if position.initial == "見")
    prediction = predict_mc_reflex(jian, "meixian")
    assert prediction is not None
    assert prediction.mc_pos == jian.mc_pos
    assert prediction.onset == "k"
    with pytest.raises(TypeError):
        predict_mc_reflex(42)  # type: ignore[arg-type]


def test_predict_unknown_char_returns_none() -> None:
    assert predict_mc_reflex("Ω") is None
    assert predict_mc_reflex("多字字串") is None
    assert predict_mc_reflex("") is None


def test_predict_accuracy_on_standard_characters() -> None:
    for dialect in ("meixian", "huiyang"):
        total = 0
        segment_matches = 0
        for char in _single_position_chars():
            if len(lookup_mc(char)) != 1:
                continue
            attested = [reading.ipa for reading in lookup_char(char, dialect=dialect)]
            if not attested:
                continue
            prediction = predict_mc_reflex(char, dialect)
            total += 1
            if prediction is not None and any(
                _strip_tone(prediction.ipa) == _strip_tone(ipa) for ipa in attested
            ):
                segment_matches += 1
        assert total >= 20
        assert segment_matches / total >= 0.72, (dialect, segment_matches, total)

    expected_forms = (
        ("東", "tuŋ1"),
        ("天", "tʰiɛn1"),
        ("水", "sui3"),
        ("人", "ŋin2"),
    )
    for char, expected in expected_forms:
        prediction = predict_mc_reflex(char, "meixian")
        assert prediction is not None
        assert prediction.ipa == expected


def test_predict_confidence_in_range_for_all_dialects() -> None:
    conn = connect()
    try:
        slugs = [str(row[0]) for row in conn.execute("SELECT slug FROM dialects ORDER BY id")]
    finally:
        conn.close()
    for slug in slugs:
        prediction = predict_mc_reflex("東", slug)
        assert prediction is not None, slug
        assert 0.0 < prediction.confidence <= 1.0, slug


def test_predict_hierarchical_backoff(synthetic_db: Path) -> None:
    backoff = predict_mc_reflex("工", "testbackoff")
    fine = predict_mc_reflex("工", "testfine")
    rhyme_backoff = predict_mc_reflex("工", "testrhymebackoff")
    assert backoff is not None
    assert fine is not None
    assert rhyme_backoff is not None

    # onset fine slot is absent for `testbackoff`, so the coarse key supplies "k"
    assert backoff.onset == "k"
    assert backoff.ipa == "kuŋ1"
    assert backoff.hpp == "gung1"
    # ... while `testfine` uses the more specific fine key, even against a larger coarse row
    assert fine.onset == "f"
    assert fine.ipa == "fuŋ1"
    assert fine.hpp == "fung1"
    assert fine.confidence > backoff.confidence
    # rhyme fine slot absent for `testrhymebackoff` -> coarse "o ŋ"
    assert rhyme_backoff.rhyme == "o ŋ"
    assert rhyme_backoff.ipa == "koŋ1"
    assert rhyme_backoff.confidence < fine.confidence
    for prediction in (backoff, fine, rhyme_backoff):
        assert 0.0 < prediction.confidence <= 1.0


def test_predict_hpp_falls_back_to_ipa(synthetic_db: Path) -> None:
    prediction = predict_mc_reflex("工", "testfallback")
    assert prediction is not None
    assert prediction.ipa == "k!1"
    assert prediction.hpp == prediction.ipa
    assert 0.0 < prediction.confidence <= 1.0


# ---------------------------------------------------------------------------
# Connection override and graceful absence
# ---------------------------------------------------------------------------


def test_db_path_env_override_and_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real_db = active_db_path()
    real_manifest = _db.get_manifest_path()
    monkeypatch.setenv("PYHAKKA_DB_PATH", str(real_db))
    monkeypatch.setenv("PYHAKKA_MANIFEST_PATH", str(real_manifest))
    _db.reset_connection()
    try:
        assert _db.get_db_path() == real_db
        conn = _db.get_connection()
        assert conn.execute("SELECT COUNT(*) FROM dialects").fetchone()[0] == 229
        manifest = _db.get_manifest()
        assert manifest["db_file"] == "hakka.sqlite3"
        assert manifest["counts"]["mc_features"] == 105
    finally:
        _db.reset_connection()


def test_reset_connection_reconnects(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real_db = active_db_path()
    empty_db = tmp_path / "empty.sqlite3"
    sqlite3.connect(str(empty_db)).close()
    monkeypatch.setenv("PYHAKKA_DB_PATH", str(empty_db))
    _db.reset_connection()
    assert _db.get_db_path() == empty_db
    monkeypatch.setenv("PYHAKKA_DB_PATH", str(real_db))
    _db.reset_connection()
    conn = _db.get_connection()
    try:
        assert conn.execute("SELECT COUNT(*) FROM mc_positions").fetchone()[0] == 3467
    finally:
        _db.reset_connection()


def test_missing_mc_extension_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty_db = tmp_path / "no_mc.sqlite3"
    conn = sqlite3.connect(str(empty_db))
    conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.commit()
    conn.close()
    monkeypatch.setenv("PYHAKKA_DB_PATH", str(empty_db))
    _db.reset_connection()
    try:
        with pytest.raises(RuntimeError, match="Middle Chinese extension"):
            lookup_mc("東")
        with pytest.raises(RuntimeError, match="Middle Chinese extension"):
            list_mc_features()
        with pytest.raises(RuntimeError, match="Middle Chinese extension"):
            query_mc_chars(initial="見")
        with pytest.raises(RuntimeError, match="Middle Chinese extension"):
            predict_mc_reflex("東")
    finally:
        _db.reset_connection()


# ---------------------------------------------------------------------------
# Zero external runtime dependencies
# ---------------------------------------------------------------------------


def test_zero_external_runtime_imports() -> None:
    package = Path(pyhakka.__file__).resolve().parent
    allowed = set(sys.stdlib_module_names) | {"pyhakka", "__future__"}
    offenders: list[tuple[str, int, str]] = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root not in allowed:
                        offenders.append((str(path), node.lineno, alias.name))
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                module = node.module or ""
                root = module.split(".")[0]
                if root and root not in allowed:
                    offenders.append((str(path), node.lineno, module))
    assert not offenders, offenders


def test_pyproject_declares_no_runtime_dependencies() -> None:
    package = Path(pyhakka.__file__).resolve().parent
    pyproject = None
    for parent in package.parents[1:6]:
        for candidate in (parent / "pyproject.toml", parent / "python" / "pyproject.toml"):
            if candidate.exists():
                pyproject = candidate
                break
        if pyproject is not None:
            break
    if pyproject is None:
        pytest.skip("pyproject.toml not available in this layout")
    text = pyproject.read_text(encoding="utf-8")
    assert re.search(r"^dependencies\s*=\s*\[\s*\]", text, flags=re.MULTILINE)
