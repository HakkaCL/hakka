"""Tests for the four-stage multi-dialect ``pyhakka.g2p`` cascade."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pyhakka._db as _db
import pytest
from pyhakka import (
    DEFAULT_DIALECT,
    DEFAULT_SCHEME,
    apply_sandhi,
    get_dialect,
    list_dialects,
    list_sandhi_dialects,
    lookup_char,
)
from pyhakka._db import get_connection, to_simplified_char
from pyhakka.g2p import (
    PROVENANCE_VALUES,
    G2PConverter,
    G2PResult,
    G2PToken,
    g2p,
    g2p_text,
)
from pyhakka.g2p import engine as g2p_engine

# ---------------------------------------------------------------------------
# Hand-verified Huiyang gold probes (rime-hakka/eval/huiyang_gold_probes.json)
# ---------------------------------------------------------------------------

HUIYANG_GOLD_PROBES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("𠊎係客家人", ("ngai2", "he5", "hag7", "ga1", "ngin2")),
    ("日頭月光", ("ngid7", "teu2", "ngied8", "gong1")),
    ("日頭，食飯！", ("ngid7", "teu2", "sid8", "fan5")),
    ("發夢", ("bod7", "mung5")),
    ("發燒", ("fad7", "sau1")),
    ("發", ("fad7",)),
    ("分數", ("fun5", "su5")),
    ("分辨", ("fun1", "pien5")),
    ("分", ("fun1",)),
    ("歐洲", ("eu1", "ziu1")),
    ("唔好食", ("m1", "hau3", "sid8")),
    ("你聽我講", ("ni3", "tang5", "ngo1", "gong3")),
    (
        "腦袋老人藍天南面",
        ("nau3", "toi5", "lau3", "ngin2", "lam2", "tien1", "nam2", "mien5"),
    ),
    ("豬書頭狗病", ("zu1", "su1", "teu2", "geu3", "piang5")),
    ("Hello 客家話 123！", ("hag7", "ga1", "va5")),
)

EXTERNAL_GOLD_PATH = (
    Path(__file__).resolve().parents[3]
    / "rime-hakka"
    / "eval"
    / "huiyang_gold_probes.json"
)

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

_HAN_RANGES: tuple[tuple[int, int], ...] = (
    (0x3007, 0x3007),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x20000, 0x2FA1F),
    (0x30000, 0x323AF),
)


def _is_han(ch: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _HAN_RANGES)


def _han_syllables(result: G2PResult) -> list[str]:
    """Flatten Han pronunciation syllables (one per Han character)."""
    flattened: list[str] = []
    for token in result.tokens:
        if not token.is_han or not token.hpp:
            continue
        syllables = token.hpp.split()
        assert len(syllables) == len(token.text), (
            f"token {token.text!r} has {len(syllables)} syllables, expected {len(token.text)}"
        )
        flattened.extend(syllables)
    return flattened


def _han_alignment(result: G2PResult) -> list[tuple[str, str]]:
    aligned: list[tuple[str, str]] = []
    for token in result.tokens:
        if not token.is_han or not token.hpp:
            continue
        syllables = token.hpp.split()
        assert len(syllables) == len(token.text)
        aligned.extend(zip(token.text, syllables, strict=True))
    return aligned


def _first_word(dialect_id: int) -> tuple[str, str]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT word, hpp, char_len
        FROM word_readings
        WHERE dialect_id = ?
        ORDER BY seq, word
        """,
        (dialect_id,),
    ).fetchall()
    for row in rows:
        word = str(row["word"])
        hpp = " ".join(str(row["hpp"] or "").split())
        if not word or not hpp:
            continue
        if len(word) < 2 or len(hpp.split()) != len(word):
            continue
        if not all(_is_han(ch) for ch in word):
            continue
        return word, hpp
    raise AssertionError(f"No usable multi-character word for dialect id {dialect_id}")


def _first_char(dialect_id: int) -> str:
    conn = get_connection()
    rows = conn.execute(
        "SELECT char, hpp, ipa FROM char_readings WHERE dialect_id = ? ORDER BY seq",
        (dialect_id,),
    ).fetchall()
    for row in rows:
        char = str(row["char"])
        if len(char) == 1 and _is_han(char) and (row["hpp"] or row["ipa"]):
            return char
    raise AssertionError(f"No usable Han character for dialect id {dialect_id}")


def _first_chars(dialect_id: int, count: int) -> tuple[str, ...]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT char, hpp, ipa FROM char_readings WHERE dialect_id = ? ORDER BY seq",
        (dialect_id,),
    ).fetchall()
    chars: list[str] = []
    for row in rows:
        char = str(row["char"])
        if len(char) == 1 and _is_han(char) and (row["hpp"] or row["ipa"]):
            chars.append(char)
            if len(chars) == count:
                return tuple(chars)
    raise AssertionError(f"Not enough Han characters for dialect id {dialect_id}")


def _token_payload(token: G2PToken) -> dict[str, object]:
    return {
        "text": token.text,
        "pron": token.pron,
        "hpp": token.hpp,
        "ipa": token.ipa,
        "surface_pron": token.surface_pron,
        "surface_hpp": token.surface_hpp,
        "surface_ipa": token.surface_ipa,
        "provenance": token.provenance,
        "is_han": token.is_han,
        "sandhi_applied": token.sandhi_applied,
        "word": token.word,
        "candidates": list(token.candidates),
    }


def _result_payload(result: G2PResult) -> dict[str, object]:
    return {
        "dialect": result.dialect,
        "scheme": result.scheme,
        "pron": result.pron,
        "surface_pron": result.surface_pron,
        "hpp": result.hpp,
        "surface_hpp": result.surface_hpp,
        "ipa": result.ipa,
        "surface_ipa": result.surface_ipa,
        "coverage": result.coverage,
        "oov_chars": list(result.oov_chars),
        "sandhi": result.sandhi,
        "tokens": [_token_payload(token) for token in result.tokens],
    }


def _find_vectors() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "spec" / "g2p_vectors.json"
        if candidate.is_file():
            return candidate
    pytest.fail("spec/g2p_vectors.json not found above the test file")


# ---------------------------------------------------------------------------
# Contract surface
# ---------------------------------------------------------------------------


def test_contract_surface() -> None:
    assert PROVENANCE_VALUES == (
        "attested_word",
        "attested_char",
        "custom",
        "mc_predicted",
        "oov",
        "non_han",
    )
    token = G2PToken(
        text="人",
        pron="ngin2",
        hpp="ngin2",
        ipa="ŋin2",
        surface_pron="ngin2",
        surface_hpp="ngin2",
        surface_ipa="ŋin2",
        provenance="attested_char",
        is_han=True,
    )
    assert token.sandhi_applied is False
    assert token.word is None
    assert token.candidates == ()
    with pytest.raises(ValueError):
        G2PToken(
            text="人",
            pron="",
            hpp="",
            ipa="",
            surface_pron="",
            surface_hpp="",
            surface_ipa="",
            provenance="guessed",
            is_han=True,
        )


def test_default_converter_and_functions() -> None:
    result = g2p("日頭月光")
    assert isinstance(result, G2PResult)
    assert isinstance(result.tokens, tuple)
    assert result.dialect == DEFAULT_DIALECT
    assert result.scheme == DEFAULT_SCHEME
    assert result.hpp == "ngid7 teu2 ngied8 gong1"
    assert g2p_text("日頭月光") == result.pron == result.surface_pron
    assert g2p_text("先生", "tw-sixian", sandhi=True) == "xin2 sang1"
    assert G2PConverter().convert("日頭月光").hpp == result.hpp
    assert G2PConverter("dabu").dialect == "dabu-baihou"
    assert get_dialect("dabu").slug == "dabu-baihou"


# ---------------------------------------------------------------------------
# All 16 word-bearing dialects + two MCPDict-only dialects
# ---------------------------------------------------------------------------


def test_all_word_bearing_dialects() -> None:
    dialects = list_dialects(has_words=True)
    assert len(dialects) == 16
    for dinfo in dialects:
        word, expected_hpp = _first_word(dinfo.id)
        result = g2p(word, dinfo.slug)
        assert result.dialect == dinfo.slug
        assert result.hpp == expected_hpp, f"{dinfo.slug} {word!r}"
        assert len(result.tokens) >= 1
        assert result.tokens[0].text == word
        assert result.tokens[0].provenance == "attested_word"
        assert result.tokens[0].word == word
        assert result.coverage == 1.0

        char = _first_char(dinfo.id)
        single = g2p(char, dinfo.slug)
        assert single.hpp, f"{dinfo.slug} {char!r}"
        assert single.tokens[0].provenance == "attested_char"
        assert single.tokens[0].word is None
        assert single.tokens[0].candidates
        assert single.tokens[0].candidates[0] == single.tokens[0].pron


def test_two_char_only_mcpdict_dialects() -> None:
    dialects = list_dialects(tier="mcpdict")[:2]
    assert len(dialects) == 2
    for dinfo in dialects:
        chars = _first_chars(dinfo.id, 2)
        result = g2p("".join(chars), dinfo.slug)
        assert result.hpp
        assert result.dialect == dinfo.slug
        assert all(tok.provenance == "attested_char" for tok in result.tokens)
        assert "".join(tok.text for tok in result.tokens) == "".join(chars)
        assert result.coverage == 1.0
        assert result.oov_chars == ()
        for token in result.tokens:
            assert token.word is None
            assert token.candidates
            assert token.candidates[0] == token.pron
            simplified = to_simplified_char(token.text)
            if simplified != token.text:
                assert g2p(simplified, dinfo.slug).hpp == token.hpp


# ---------------------------------------------------------------------------
# Huiyang 15 hand-verified gold probes
# ---------------------------------------------------------------------------


def test_huiyang_gold_probes_15_cases_48_chars() -> None:
    correct = 0
    total = 0
    diffs: list[str] = []
    for text, gold in HUIYANG_GOLD_PROBES:
        result = g2p(text, "huiyang")
        predicted = _han_syllables(result)
        assert len(predicted) == len(gold), (
            f"{text!r}: predicted {len(predicted)} syllables, gold has {len(gold)}"
            f"\n  predicted={predicted}\n  gold={gold}"
        )
        for (char, gold_syllable), predicted_syllable in zip(
            _han_alignment(result), predicted, strict=True
        ):
            total += 1
            if gold_syllable == predicted_syllable:
                correct += 1
            else:
                diffs.append(f"{text!r}/{char}: gold={gold_syllable} predicted={predicted_syllable}")
    assert total == 48
    assert correct == 48, "Huiyang gold mismatch(es):\n" + "\n".join(diffs)


def test_huiyang_gold_readings_exist_in_sqlite() -> None:
    missing: list[str] = []
    for text, _ in HUIYANG_GOLD_PROBES:
        result = g2p(text, "huiyang")
        for char, syllable in _han_alignment(result):
            readings = {reading.hpp for reading in lookup_char(char, "huiyang")}
            if syllable not in readings:
                missing.append(f"{char}: {syllable} not in {sorted(readings)}")
    assert missing == [], "Gold readings absent from hakka.sqlite3:\n" + "\n".join(missing)


def test_huiyang_gold_probe_file_matches_embedded_copy() -> None:
    if not EXTERNAL_GOLD_PATH.is_file():
        pytest.skip(f"external gold probe file not present: {EXTERNAL_GOLD_PATH}")
    data = json.loads(EXTERNAL_GOLD_PATH.read_text(encoding="utf-8"))
    external: list[tuple[str, tuple[str, ...]]] = []
    for case in data["cases"]:
        flattened: list[str] = []
        for clause in case["clauses"]:
            flattened.extend(clause["toned_syllables"])
        external.append((case["input"], tuple(flattened)))
    assert tuple(external) == HUIYANG_GOLD_PROBES
    assert len(data["cases"]) == 15
    assert sum(len(c["clauses"]) for c in data["cases"]) == 16
    assert sum(len(clause["toned_syllables"]) for c in data["cases"] for clause in c["clauses"]) == 48


def test_char_readings_derived_from_attested_words() -> None:
    # Wuhua lists 𠊎/哩 inside word_readings but has no standalone char rows.
    nga = g2p("𠊎", "wuhua")
    assert nga.tokens[0].provenance == "attested_char"
    assert nga.hpp == "ngai2"
    assert nga.tokens[0].word is None

    li = g2p("哩", "wuhua")
    assert li.tokens[0].provenance == "attested_char"
    assert li.hpp == "li3"
    assert li.tokens[0].candidates[0] == "li3"


# ---------------------------------------------------------------------------
# Polyphone disambiguation and word segmentation
# ---------------------------------------------------------------------------


def test_polyphone_word_vs_standalone() -> None:
    assert g2p("發夢").hpp == "bod7 mung5"
    assert g2p("發燒").hpp == "fad7 sau1"
    assert g2p("發").hpp == "fad7"
    assert g2p("分數").hpp == "fun5 su5"
    assert g2p("分辨").hpp == "fun1 pien5"
    assert g2p("分").hpp == "fun1"
    assert g2p("銀行").hpp == "ngiun2 hong2"
    assert g2p("行為").hpp == "hang2 vui2"
    assert g2p("自行").hpp == "cu5 hang2"
    assert g2p("旅行").hpp == "li3 hang2"
    assert g2p("行動").hpp == "hang2 tung1"
    assert g2p("行動").tokens[0].provenance == "attested_char"


def test_candidates_are_deduplicated_and_ordered() -> None:
    fa = g2p("發").tokens[0]
    assert fa.pron == "fad7"
    assert fa.candidates[0] == "fad7"
    assert fa.candidates == ("fad7", "bod7")
    assert len(set(fa.candidates)) == len(fa.candidates)

    fen = g2p("分").tokens[0]
    assert fen.pron == "fun1"
    assert fen.candidates[:4] == ("fun1", "fun5", "bin1", "bun1")
    assert len(set(fen.candidates)) == len(fen.candidates)


def test_multi_character_words_beat_split_characters() -> None:
    assert g2p("日頭").hpp == "ngid7 teu2"
    assert g2p("日頭").tokens[0].provenance == "attested_word"
    assert g2p("食飯").hpp == "sid8 fan5"
    assert g2p("唔好食").hpp == "m1 hau3 sid8"
    assert g2p("唔好食").tokens[0].text == "唔好食"
    assert g2p("你好").hpp == "ni3 hau3"


# ---------------------------------------------------------------------------
# Simplified / Traditional parity
# ---------------------------------------------------------------------------


def test_simplified_traditional_parity() -> None:
    for simplified, traditional in (("发", "發"), ("话", "話"), ("银", "銀")):
        simp_result = g2p(simplified)
        trad_result = g2p(traditional)
        assert simp_result.hpp == trad_result.hpp, (simplified, traditional)
        assert simp_result.ipa == trad_result.ipa, (simplified, traditional)
        assert simp_result.tokens[0].candidates == trad_result.tokens[0].candidates

    pairs = (
        ("發夢", "发梦"),
        ("客家話", "客家话"),
        ("日頭月光", "日头月光"),
        ("食飯", "食饭"),
        ("銀行", "银行"),
    )
    for traditional, simplified in pairs:
        trad_result = g2p(traditional)
        simp_result = g2p(simplified)
        assert simp_result.hpp == trad_result.hpp, (traditional, simplified)
        assert simp_result.ipa == trad_result.ipa, (traditional, simplified)
        assert "".join(tok.text for tok in simp_result.tokens) == simplified
        assert simp_result.inline() != simplified
        assert all(
            tok.provenance in ("attested_word", "attested_char") for tok in simp_result.tokens
        )


# ---------------------------------------------------------------------------
# Custom lexicon and customize()
# ---------------------------------------------------------------------------


def test_custom_lexicon_word_and_character() -> None:
    converter = G2PConverter("huiyang", custom_lexicon={"𠊎係": "ngai2 he5"})
    result = converter.convert("𠊎係客家人")
    assert result.tokens[0].text == "𠊎係"
    assert result.tokens[0].provenance == "custom"
    assert result.tokens[0].word == "𠊎係"
    assert result.tokens[0].hpp == "ngai2 he5"
    assert result.hpp == "ngai2 he5 hag7 ga1 ngin2"

    single = G2PConverter("huiyang", custom_lexicon={"𠊎": "ngai2"}).convert("𠊎")
    assert single.tokens[0].provenance == "custom"
    assert single.tokens[0].candidates == ("ngai2",)


def test_custom_lexicon_simplified_lookup() -> None:
    converter = G2PConverter("huiyang", custom_lexicon={"發夢": "fad7 mung5"})
    trad = converter.convert("發夢")
    simp = converter.convert("发梦")
    assert trad.tokens[0].provenance == "custom"
    assert simp.tokens[0].provenance == "custom"
    assert trad.hpp == simp.hpp == "fad7 mung5"


def test_customize_returns_new_converter_and_removes_entries() -> None:
    base = G2PConverter("huiyang", custom_lexicon={"𠊎係": "ngai2 he5"})
    extended = base.customize({"客家人": "hag7 ga1 ngin2"})
    assert isinstance(extended, G2PConverter)
    assert extended.convert("客家人").tokens[0].provenance == "custom"
    assert base.convert("客家人").tokens[0].provenance != "custom"
    assert extended.convert("𠊎係").tokens[0].provenance == "custom"

    removed = extended.customize({"客家人": None})  # type: ignore[dict-item]
    assert removed.convert("客家人").tokens[0].provenance != "custom"


def test_invalid_custom_entries_are_ignored() -> None:
    converter = G2PConverter(
        "huiyang",
        custom_lexicon={"發": "fad7 sau1", "水": "not-a-syllable", "": "ngin2"},
    )
    assert converter.convert("發").tokens[0].provenance == "attested_char"
    assert converter.convert("水").tokens[0].provenance == "attested_char"


# ---------------------------------------------------------------------------
# Non-Han handling, inline rendering, coverage, OOV
# ---------------------------------------------------------------------------


def test_mixed_ascii_and_punctuation() -> None:
    text = "Hello 客家話 123！"
    result = g2p(text)
    assert [tok.provenance for tok in result.tokens] == [
        "non_han",
        "attested_word",
        "non_han",
    ]
    assert result.tokens[0].text == "Hello "
    assert result.tokens[2].text == " 123！"
    assert all(not tok.is_han for tok in (result.tokens[0], result.tokens[2]))
    assert all(tok.pron == "" for tok in (result.tokens[0], result.tokens[2]))
    assert result.coverage == 1.0
    assert result.inline() == "Hello 客家話(hag7 ga1 va5) 123！"
    assert "".join(tok.text for tok in result.tokens) == text


def test_non_han_only_text() -> None:
    text = " 123，ABC！"
    result = g2p(text)
    assert all(tok.provenance == "non_han" for tok in result.tokens)
    assert result.pron == ""
    assert result.hpp == ""
    assert result.ipa == ""
    assert result.oov_chars == ()
    assert result.coverage == 1.0
    assert result.inline() == text


def test_oov_provenance_and_coverage() -> None:
    result = g2p("龘")
    assert result.hpp == ""
    assert result.tokens[0].provenance == "oov"
    assert result.tokens[0].is_han is True
    assert result.tokens[0].word is None
    assert result.oov_chars == ("龘",)
    assert result.coverage == 0.0
    assert result.inline() == "龘"

    mixed = g2p("ABC龘 123")
    assert mixed.hpp == ""
    assert mixed.coverage == 0.0
    assert mixed.oov_chars == ("龘",)
    assert g2p("龘龘").oov_chars == ("龘",)
    assert [tok.provenance for tok in mixed.tokens] == ["non_han", "oov", "non_han"]


# ---------------------------------------------------------------------------
# Result surface
# ---------------------------------------------------------------------------


def test_result_properties_and_schemes() -> None:
    result = g2p("日頭月光")
    assert result.pron == "ngid7 teu2 ngied8 gong1"
    assert result.hpp == result.pron
    assert result.ipa == "ŋit7 tʰeu2 ŋiet8 koŋ1"
    assert result.surface_hpp == result.hpp
    assert result.surface_ipa == result.ipa
    assert result.surface_pron == result.pron
    assert result.sandhi is False
    assert result.inline() == "日頭(ngid7 teu2)月光(ngied8 gong1)"

    ipa = g2p("日頭月光", scheme="ipa")
    assert ipa.scheme == "ipa"
    assert ipa.pron == ipa.ipa
    assert ipa.surface_pron == ipa.ipa

    value = g2p("日頭月光", scheme="ipa_value")
    assert value.scheme == "ipa_value"
    assert value.pron != value.hpp
    assert "⁴⁴" in value.pron

    alias = g2p("日頭月光", scheme="pinyin")
    assert alias.scheme == "hpp"


def test_invalid_fallback_and_scheme_raise() -> None:
    with pytest.raises(ValueError):
        g2p("人", fallback="guess")
    with pytest.raises(ValueError):
        g2p("人", scheme="mandarin")


# ---------------------------------------------------------------------------
# Tone sandhi
# ---------------------------------------------------------------------------


def test_sandhi_wuhua_punctuation_and_custom_lexicon() -> None:
    custom = {"白雪雪哩": "pag8 sied7 sied7 li3", "𠊎": "ngai2"}
    text = "白雪雪哩，𠊎去食飯"
    citation = g2p(text, "wuhua", custom_lexicon=custom)
    surface = g2p(text, "wuhua", sandhi=True, custom_lexicon=custom)

    assert citation.surface_hpp == citation.hpp
    assert citation.hpp == "pag8 sied7 sied7 li3 ngai2 ki5 shid8 fan3"
    assert surface.hpp == citation.hpp
    assert surface.surface_hpp == "pag8 sied7 sied7 di1 ngai2 ki5 shid8 fan3"
    assert surface.tokens[0].text == "白雪雪哩"
    assert surface.tokens[0].sandhi_applied is True
    assert surface.tokens[1].text == "，"
    assert surface.tokens[1].provenance == "non_han"
    assert all(token.sandhi_applied is False for token in surface.tokens[1:])
    assert surface.inline(surface=True) == "白雪雪哩(pag8 sied7 sied7 di1)，𠊎(ngai2)去(ki5)食飯(shid8 fan3)"


def test_sandhi_wuhua_attested_word_is_not_double_applied() -> None:
    citation = g2p("白雪雪哩", "wuhua")
    surface = g2p("白雪雪哩", "wuhua", sandhi=True)
    assert citation.hpp == "pag8 sied7 sied7 di1"
    assert surface.hpp == citation.hpp
    assert surface.surface_hpp == citation.hpp
    assert surface.tokens[0].sandhi_applied is False


def test_sandhi_changting() -> None:
    citation = g2p("你聽我講", "changting")
    surface = g2p("你聽我講", "changting", sandhi=True)
    assert citation.hpp == "ni1 teng1 ngo3 goong3"
    assert surface.hpp == citation.hpp
    assert surface.surface_hpp == "ni1 teng1 ngo2 goong3"
    assert surface.tokens[2].text == "我"
    assert surface.tokens[2].hpp == "ngo3"
    assert surface.tokens[2].surface_hpp == "ngo2"
    assert surface.tokens[2].sandhi_applied is True
    assert all(not token.sandhi_applied for token in (surface.tokens[0], surface.tokens[3]))


def test_sandhi_tw_sixian() -> None:
    citation = g2p("先生", "tw-sixian")
    surface = g2p("先生", "tw-sixian", sandhi=True)
    assert citation.hpp == "xin1 sang1"
    assert surface.hpp == citation.hpp
    assert surface.surface_hpp == "xin2 sang1"
    assert surface.tokens[0].sandhi_applied is True


def test_sandhi_tw_hailu() -> None:
    citation = g2p("食飯", "tw-hailu")
    surface = g2p("食飯", "tw-hailu", sandhi=True)
    assert citation.hpp == "shid8 pon6"
    assert surface.hpp == citation.hpp
    assert surface.surface_hpp == "shid7 pon6"
    assert surface.tokens[0].sandhi_applied is True

    moon = g2p("月光", "tw-hailu", sandhi=True)
    assert moon.hpp == "ngied8 gong1"
    assert moon.surface_hpp == "ngied7 gong1"


def test_sandhi_meixian_is_tone_value_only() -> None:
    citation = g2p("新人", "meixian", scheme="ipa_value")
    surface = g2p("新人", "meixian", scheme="ipa_value", sandhi=True)
    assert citation.pron == "sin⁴⁴ ŋin¹¹"
    assert surface.pron == citation.pron
    assert surface.surface_pron == "sin⁴⁵ ŋin¹¹"
    assert surface.hpp == citation.hpp == "sin1 ngin2"
    assert surface.surface_hpp == citation.hpp
    assert all(not token.sandhi_applied for token in surface.tokens)

    audit = apply_sandhi("sin1 ngin2", "meixian", chars="新人")
    assert audit.changes
    assert audit.syllables[0].tone_value == "45"


def test_sandhi_unsupported_dialect_is_identity() -> None:
    result = g2p("日頭月光", "huiyang", sandhi=True)
    assert result.surface_hpp == result.hpp
    assert all(not token.sandhi_applied for token in result.tokens)
    assert "huiyang" not in list_sandhi_dialects()
    assert "wuhua" in list_sandhi_dialects()


def test_sandhi_invalid_profile_raises() -> None:
    with pytest.raises(ValueError):
        g2p("先生", "tw-sixian", sandhi=True, sandhi_style="bogus")


# ---------------------------------------------------------------------------
# Middle Chinese fallback (temporary SQLite copy with the frozen MC schema)
# ---------------------------------------------------------------------------

_BASE_SCHEMA = """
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
CREATE TABLE word_readings (
    dialect_id INTEGER NOT NULL,
    word TEXT NOT NULL,
    seq INTEGER NOT NULL,
    word_simp TEXT,
    hpp TEXT NOT NULL,
    ipa TEXT NOT NULL,
    char_len INTEGER NOT NULL,
    entry_type TEXT NOT NULL,
    source TEXT,
    note TEXT,
    PRIMARY KEY (dialect_id, word, seq)
) WITHOUT ROWID;
CREATE TABLE simp_trad (
    simp TEXT NOT NULL,
    trad TEXT NOT NULL,
    PRIMARY KEY (simp, trad)
) WITHOUT ROWID;
"""

_MC_SCHEMA = """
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


def _create_minimal_db(path: Path) -> None:
    """Create a tiny DB with exactly the tables the G2P cascade touches."""
    tones = (
        '{"1":{"name":"陰平","value":"44"},'
        '"2":{"name":"陽平","value":"11"},'
        '"3":{"name":"上聲","value":"31"},'
        '"5":{"name":"去聲","value":"53"},'
        '"7":{"name":"陰入","value":"1"},'
        '"8":{"name":"陽入","value":"5"}}'
    )
    with sqlite3.connect(path) as conn:
        conn.executescript(_BASE_SCHEMA)
        conn.execute(
            "INSERT INTO dialects (id, slug, name_trad, name_simp, tier, tones_json,"
            " use_tone_value, has_words, char_count, word_count, source_license)"
            " VALUES (1, 'huiyang', '惠陽', '惠阳', 'standard', ?, 0, 1, 1, 0, 'MIT')",
            (tones,),
        )
        conn.execute("INSERT INTO dialect_aliases VALUES ('huiyang', 1)")
        conn.execute(
            "INSERT INTO char_readings (char, dialect_id, seq, hpp, ipa)"
            " VALUES ('人', 1, 0, 'ngin2', 'ŋin2')"
        )


def _reset_db_caches() -> None:
    g2p_engine._clear_caches()
    _db.expand_char_variants.cache_clear()
    _db.to_simplified_char.cache_clear()


def _point_db_at(monkeypatch: pytest.MonkeyPatch, path: Path) -> None:
    old = getattr(_db, "_CONNECTION", None)
    if old is not None:
        old.close()
    _db._CONNECTION = None
    monkeypatch.setattr(_db, "get_db_path", lambda: path)
    get_dialect.cache_clear()
    _reset_db_caches()


def test_mc_fallback_strict_provenance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    database = tmp_path / "hakka_mc.sqlite3"
    _create_minimal_db(database)

    _point_db_at(monkeypatch, database)
    try:
        # 1. No MC tables at all: fallback must degrade to plain OOV.
        assert g2p("龘", "huiyang", fallback="mc").tokens[0].provenance == "oov"

        # 2. A partial schema is still not enough.
        with sqlite3.connect(database) as writer:
            writer.execute(
                "CREATE TABLE mc_reflex_priors (dialect_id INTEGER, slot TEXT, mc_key TEXT,"
                " reflex TEXT, count INTEGER, total INTEGER)"
            )
        _point_db_at(monkeypatch, database)
        assert g2p("龘", "huiyang", fallback="mc").tokens[0].provenance == "oov"

        # 3. Add the frozen schema and exact + coarse reflex rows.
        with sqlite3.connect(database) as writer:
            writer.execute("DROP TABLE mc_reflex_priors")
            writer.executescript(_MC_SCHEMA)
            writer.execute(
                "INSERT INTO mc_positions VALUES"
                " (1, '假開二平', 'h', '全清', '假', '二', '開', '平')"
            )
            writer.execute(
                "INSERT INTO mc_positions VALUES"
                " (2, '假開四平', 'h', '全清', '假', '四', '開', '平')"
            )
            writer.execute("INSERT INTO mc_char_positions VALUES ('龘', 1)")
            writer.execute("INSERT INTO mc_char_positions VALUES ('龗', 2)")
            writer.executemany(
                "INSERT INTO mc_reflex_priors VALUES (?, ?, ?, ?, ?, ?)",
                (
                    (1, "onset", "h|二|開", "h", 8, 10),
                    (1, "onset_coarse", "h", "h", 9, 10),
                    (1, "rhyme", "假|二|開|舒", "a", 9, 10),
                    (1, "rhyme_coarse", "假|舒", "a", 9, 10),
                    (1, "tone", "平|全清", "2", 10, 10),
                ),
            )
        _point_db_at(monkeypatch, database)

        assert lookup_char("龘", "huiyang") == []
        predicted = g2p("龘", "huiyang", fallback="mc")
        token = predicted.tokens[0]
        assert token.provenance == "mc_predicted"
        assert token.provenance not in ("attested_word", "attested_char", "custom")
        assert token.hpp == "ha2"
        assert token.ipa == "ha2"
        assert token.pron == "ha2"
        assert token.word is None
        assert token.candidates == ("ha2",)
        assert predicted.hpp == "ha2"
        assert predicted.coverage == 1.0
        assert predicted.oov_chars == ()

        coarse = g2p("龗", "huiyang", fallback="mc")
        assert coarse.tokens[0].provenance == "mc_predicted"
        assert coarse.hpp == "ha2"

        # No MC position for this character.
        assert g2p("𪚥", "huiyang", fallback="mc").tokens[0].provenance == "oov"

        # Attested characters stay attested even when MC fallback is enabled.
        attested = g2p("人", "huiyang", fallback="mc")
        assert attested.tokens[0].provenance == "attested_char"
        assert attested.hpp == "ngin2"

        # fallback="none" remains strict OOV for the same character.
        none = g2p("龘", "huiyang")
        assert none.tokens[0].provenance == "oov"
        assert none.hpp == ""
    finally:
        old = getattr(_db, "_CONNECTION", None)
        if old is not None:
            old.close()
        _db._CONNECTION = None
        get_dialect.cache_clear()
        _reset_db_caches()


def test_mc_fallback_against_integrated_database_if_available() -> None:
    """Exercise the real MC tables when the WP1 database has been merged."""
    conn = get_connection()
    tables = {
        str(row["name"])
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
            " AND name IN ('mc_positions', 'mc_char_positions', 'mc_reflex_priors')"
        )
    }
    if len(tables) != 3:
        pytest.skip("integrated MC tables are not present in this database")
    dialect = get_dialect("huiyang")
    rows = conn.execute(
        """
        SELECT DISTINCT cp.char
        FROM mc_char_positions cp
        WHERE cp.char NOT IN (SELECT char FROM char_readings WHERE dialect_id = ?)
        LIMIT 200
        """,
        (dialect.id,),
    ).fetchall()
    if not rows:
        pytest.skip("no OOV character with an MC position in this database")
    for row in rows:
        char = str(row["char"])
        result = g2p(char, "huiyang", fallback="mc")
        if result.tokens[0].provenance == "mc_predicted":
            assert result.hpp
            assert result.ipa
            assert result.tokens[0].word is None
            assert result.hpp == result.tokens[0].hpp
            return
    pytest.fail("no OOV character with an MC position could be predicted")


# ---------------------------------------------------------------------------
# spec/g2p_vectors.json exact replay
# ---------------------------------------------------------------------------


def test_spec_vectors_exact_replay() -> None:
    path = _find_vectors()
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = data["cases"]
    assert len(cases) >= 20
    covered_dialects = {case["dialect"] for case in cases}
    for required in (
        "huiyang",
        "meixian",
        "changting",
        "xingning",
        "wuhua",
        "dabu-baihou",
        "hongkong-newterritories",
        "tw-sixian",
        "tw-hailu",
        "tw-dabu",
        "tw-zhaoan",
    ):
        assert required in covered_dialects, required

    for case in cases:
        converter = G2PConverter(
            case["dialect"],
            custom_lexicon=case.get("custom_lexicon") or None,
        )
        result = converter.convert(
            case["text"],
            scheme=case.get("scheme", DEFAULT_SCHEME),
            sandhi=bool(case.get("sandhi", False)),
            sandhi_style=case.get("sandhi_style", "standard"),
            fallback=case.get("fallback", "none"),
        )
        assert result.text == case["text"]
        payload = _result_payload(result)
        expected = case["expect"]
        assert payload == expected, f"vector mismatch: {case['id']}"
        for token in expected["tokens"]:
            assert token["provenance"] in PROVENANCE_VALUES
