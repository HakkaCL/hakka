"""Tests for PyHakka phonological syllable parser and validator."""

from __future__ import annotations

import pytest
from pyhakka.lexicon.db import get_connection
from pyhakka.phon import parse_syllable, parse_syllables, validate_syllable


def test_parse_hpp_basic_components() -> None:
    s = parse_syllable("ziim1", dialect="meixian")
    assert s.onset == "z"
    assert s.medial == ""
    assert s.nucleus == "ii"
    assert s.coda == "m"
    assert s.tone == "1"
    assert s.tone_value == "44"
    assert s.is_nasal_coda
    assert not s.is_checked
    assert s.hpp == "ziim1"

    s2 = parse_syllable("ngied8", dialect="hk")
    assert (s2.onset, s2.medial, s2.nucleus, s2.coda, s2.tone) == ("ng", "i", "e", "d", "8")
    assert s2.is_checked

    s3 = parse_syllable("ioong2", dialect="changting")
    assert (s3.onset, s3.medial, s3.nucleus, s3.coda, s3.tone) == ("", "i", "oo", "ng", "2")
    assert s3.tone_value == "24"


def test_parse_syllabic_consonants_and_extensions() -> None:
    for raw, nuc, tone in [("m2", "m", "2"), ("n2", "n", "2"), ("ng3", "ng", "3"), ("v3", "v", "3")]:
        s = parse_syllable(raw, dialect="dabu-baihou")
        assert s.is_syllabic_consonant
        assert s.onset == ""
        assert s.nucleus == nuc
        assert s.tone == tone
        assert s.hpp == raw

    # Extended H++ segments: nasalization -nn / -nnh, glottal -h, sl, r=[ʝ], y=[y], glottal onset ', ae/oe
    sn = parse_syllable("tiann1")
    assert sn.nasalized is True
    assert sn.hpp == "tiann1"

    snh = parse_syllable("hiunnh7")
    assert (snh.onset, snh.medial, snh.nucleus, snh.coda, snh.nasalized, snh.tone) == (
        "h",
        "i",
        "u",
        "h",
        True,
        "7",
    )
    assert snh.is_checked
    assert snh.hpp == "hiunnh7"

    sh = parse_syllable("jih7")
    assert (sh.onset, sh.nucleus, sh.coda, sh.tone) == ("j", "i", "h", "7")
    assert sh.is_checked

    sh2 = parse_syllable("hah7")
    assert (sh2.onset, sh2.nucleus, sh2.coda, sh2.tone) == ("h", "a", "h", "7")

    ssl = parse_syllable("slam1")
    assert (ssl.onset, ssl.nucleus, ssl.coda, ssl.tone) == ("sl", "a", "m", "1")

    sgl = parse_syllable("'iu1")
    assert (sgl.onset, sgl.medial, sgl.nucleus, sgl.tone) == ("'", "i", "u", "1")
    assert sgl.hpp == "'iu1"

    sr = parse_syllable("ʝa2", scheme="ipa")
    assert sr.onset == "r" and sr.hpp == "ra2"

    # IPA palatal glide j -> zero-onset i- (y is now strictly vowel /y/)
    sj = parse_syllable("ja2", scheme="ipa")
    assert sj.onset == "" and sj.medial == "i" and sj.nucleus == "a" and sj.hpp == "ia2"

    # Front rounded vowel /y/ as both nucleus and medial
    sy_nuc = parse_syllable("jy1")
    assert (sy_nuc.onset, sy_nuc.medial, sy_nuc.nucleus, sy_nuc.tone) == ("j", "", "y", "1")
    sy_med = parse_syllable("zhye3")
    assert (sy_med.onset, sy_med.medial, sy_med.nucleus, sy_med.tone) == ("zh", "y", "e", "3")
    sy_zero = parse_syllable("yn2")
    assert (sy_zero.onset, sy_zero.medial, sy_zero.nucleus, sy_zero.coda, sy_zero.tone) == (
        "",
        "",
        "y",
        "n",
        "2",
    )

    # Extended vowels & onsets: ae [æ], oe [œ], gh [ɣ]
    sae = parse_syllable("zaen1")
    assert (sae.onset, sae.nucleus, sae.coda, sae.tone) == ("z", "ae", "n", "1")

    soe = parse_syllable("goeng3")
    assert (soe.onset, soe.nucleus, soe.coda, soe.tone) == ("g", "oe", "ng", "3")

    sgh = parse_syllable("gha2")
    assert (sgh.onset, sgh.nucleus, sgh.tone) == ("gh", "a", "2")


def test_parse_tone_values_and_chao_letters() -> None:
    s_val = parse_syllable("ŋin¹¹", scheme="ipa", dialect="meixian")
    assert s_val.tone == "2"
    assert s_val.tone_value == "11"

    s_chao = parse_syllable("tsəm˦˦", scheme="ipa_chao", dialect="meixian")
    assert s_chao.hpp == "ziim1"
    assert s_chao.tone_value == "44"

    # Checked tone disambiguation (Meixian tone 7 = '1', tone 8 = '5')
    s_chk = parse_syllable("it¹", scheme="ipa", dialect="meixian")
    assert s_chk.is_checked
    assert s_chk.tone == "7"


def test_parse_syllables_sequence() -> None:
    syls = parse_syllables("id7 ha5 siid8 fan5", dialect="meixian")
    assert [s.hpp for s in syls] == ["id7", "ha5", "siid8", "fan5"]


def test_validate_syllable() -> None:
    ok = validate_syllable("ngin2", dialect="meixian")
    assert ok.valid and not ok.errors and not ok.warnings

    # Checked coda with non-checked tone emits warning
    warn = validate_syllable("ged3", dialect="hk")
    assert warn.valid
    assert any("Checked coda" in w for w in warn.warnings)

    # Tone 6 not in Meixian inventory
    warn2 = validate_syllable("ngin6", dialect="meixian")
    assert warn2.valid
    assert any("inventory" in w for w in warn2.warnings)

    bad = validate_syllable("", dialect="meixian")
    assert not bad.valid


def test_full_core_char_table_hpp_and_ipa_roundtrip() -> None:
    """Every char row across standard, core, and taiwan (~99.9k rows) must parse losslessly."""
    conn = get_connection()
    id2slug = {
        r["id"]: r["slug"]
        for r in conn.execute(
            "SELECT id, slug FROM dialects WHERE tier IN ('standard', 'core', 'taiwan')"
        )
    }
    assert len(id2slug) == 17
    rows = conn.execute(
        "SELECT dialect_id, hpp, ipa FROM char_readings WHERE hpp IS NOT NULL"
    ).fetchall()
    assert len(rows) >= 99000
    for r in rows:
        slug = id2slug[r["dialect_id"]]
        s = parse_syllable(r["hpp"], scheme="hpp", dialect=slug)
        assert s.hpp == r["hpp"]
        si = parse_syllable(r["ipa"], scheme="ipa", dialect=slug)
        assert si.nucleus != ""


def test_core_word_tables_all_tokens_parse() -> None:
    """Every word token across all 16 word-bearing varieties must parse losslessly."""
    conn = get_connection()
    id2slug = {
        r["id"]: r["slug"]
        for r in conn.execute("SELECT id, slug FROM dialects WHERE has_words = 1")
    }
    assert len(id2slug) == 16
    rows = conn.execute("SELECT dialect_id, hpp FROM word_readings").fetchall()
    assert len(rows) >= 236000
    for r in rows:
        slug = id2slug[r["dialect_id"]]
        for tok in r["hpp"].split():
            s = parse_syllable(tok, scheme="hpp", dialect=slug)
            assert s.hpp == tok


def test_taiwan_dabu_01_sandhi_and_chao_fallback_parse() -> None:
    """Taiwan Dabu 超陰平 (`01`), sandhi (`X*`/`X*Y`), and Chao fallback tones round-trip."""
    s01 = parse_syllable("liu01", scheme="hpp", dialect="tw-dabu")
    assert (s01.onset, s01.medial, s01.nucleus, s01.tone, s01.tone_value, s01.hpp) == (
        "l",
        "i",
        "u",
        "01",
        "35",
        "liu01",
    )
    assert validate_syllable("liu01", scheme="hpp", dialect="tw-dabu").warnings == ()

    s_diac = parse_syllable("liuˊ", scheme="hpp_diacritic", dialect="tw-dabu")
    assert s_diac.tone == "01" and s_diac.tone_value == "35" and s_diac.hpp == "liu01"

    # H++ tone sandhi: X* (unmapped contour, e.g. Meixian 1*/5*) and X*Y (mapped tone class)
    s_mx1 = parse_syllable("sa1*", scheme="hpp", dialect="meixian")
    assert (s_mx1.onset, s_mx1.nucleus, s_mx1.tone, s_mx1.tone_value, s_mx1.reading_mark, s_mx1.hpp) == (
        "s",
        "a",
        "1*",
        "44",
        "",
        "sa1*",
    )
    assert validate_syllable("sa1*", scheme="hpp", dialect="meixian").warnings == ()
    assert validate_syllable("ha5*", scheme="hpp", dialect="meixian").warnings == ()

    s_sx = parse_syllable("san1*2", scheme="hpp", dialect="tw-sixian")
    assert (s_sx.tone, s_sx.tone_value, s_sx.hpp) == ("1*2", "11", "san1*2")
    assert validate_syllable("san1*2", scheme="hpp", dialect="tw-sixian").warnings == ()

    # Lettered tones are no longer valid in H++
    assert not validate_syllable("liu1c", scheme="hpp", dialect="tw-dabu").valid

    s_chao = parse_syllable("bi53", scheme="hpp", dialect="sixian")
    assert s_chao.tone == "" and s_chao.tone_value == "53" and s_chao.hpp == "bi53"



def test_invalid_scheme_raises() -> None:
    with pytest.raises(ValueError, match="Unknown phonetic scheme"):
        parse_syllable("ngin2", scheme="nonexistent")
