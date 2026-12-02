"""Tests for multi-scheme bidirectional conversion in PyHakka."""

from __future__ import annotations

import pytest
from pyhakka.phon import convert


@pytest.mark.parametrize(
    ("hps", "dialect", "expected_ipa"),
    [
        ("ziim1", "meixian", "tsəm1"),
        ("o1", "meixian", "ɔ1"),
        ("ngin2", "meixian", "ŋin2"),
        ("m2", "meixian", "m̩2"),
        ("o1", "changting", "o1"),
        ("oo1", "changting", "ɔ1"),
        ("chii2", "changting", "tʃʰɨ2"),
        ("leu2", "changting", "ləɯ2"),
        ("zhii1", "xingning", "tʂʅ1"),
        ("chii2", "dabu-baihou", "tʃʰʅ2"),
        ("gung1", "dabu-baihou", "koŋ1"),
        ("xe1", "dabu-baihou", "çe1"),
        ("v3", "dabu-baihou", "v̩3"),
        ("zhu1", "wuhua", "tʃu1"),
    ],
)
def test_hps_ext_to_ipa_dialect_aware(hps: str, dialect: str, expected_ipa: str) -> None:
    assert convert(hps, src="hps_ext", dst="ipa", dialect=dialect) == expected_ipa
    # Reverse back to hps_ext must round-trip cleanly
    assert convert(expected_ipa, src="ipa", dst="hps_ext", dialect=dialect) == hps


def test_meixian_gd_bidirectional_roundtrip() -> None:
    pairs = [
        ("ziim1", "zem1"),   # 針 [tsəm1]
        ("zem1", "zêm1"),    # 砧 [tsem1]
        ("zi1", "ji1"),      # 精母齊齒
        ("zii1", "zi1"),     # 資 [tsɿ1]
        ("ci2", "qi2"),
        ("si5", "xi4"),
        ("i1", "yi1"),
        ("iu1", "yu1"),
        ("iung2", "yung2"),
        ("ian1", "yan1"),
        ("id7", "yid5"),
        ("siid8", "sed6"),
        ("fan5", "fan4"),
        ("ngin2", "ngin2"),
        ("m2", "m2"),
    ]
    for hps, gd in pairs:
        assert convert(hps, src="hps_ext", dst="gd", dialect="meixian") == gd
        assert convert(gd, src="gd", dst="hps_ext", dialect="meixian") == hps


def test_hkilang_bidirectional_roundtrip() -> None:
    assert (
        convert("ngit5 teu2 ngiet6 gong1 sia4", src="hkilang", dst="hps_ext", dialect="hk")
        == "ngid7 teu2 ngied8 gong1 sia5"
    )
    assert (
        convert("ngid7 teu2 ngied8 gong1 sia5", src="hps_ext", dst="hkilang", dialect="hk")
        == "ngit5 teu2 ngiet6 gong1 sia4"
    )
    # HKILANG palatal y- / bare iu <-> HPS-Ext zero-onset i- / glottal 'iu bijection
    hk_pal = "yit5 yiu1 ya2 yen1 yung4 iu1"
    hps_pal = "id7 iu1 ia2 ien1 iung5 'iu1"
    assert convert(hk_pal, src="hkilang", dst="hps_ext", dialect="hk") == hps_pal
    assert convert(hps_pal, src="hps_ext", dst="hkilang", dialect="hk") == hk_pal


def test_extended_vowels_ae_oe() -> None:
    assert convert("tʃæn1", src="ipa", dst="hps_ext") == "zhaen1"
    assert convert("zhaen1", src="hps_ext", dst="ipa") == "tʃæn1"
    assert convert("kœŋ3", src="ipa", dst="hps_ext") == "goeng3"
    assert convert("goeng3", src="hps_ext", dst="ipa") == "kœŋ3"


def test_hps_diacritic_roundtrip() -> None:
    # Sixian official diacritics
    sixian_seq = "tien1 ngin2 hau3 fan5 id7 siid8"
    diac = convert(sixian_seq, src="hps_ext", dst="hps_diacritic", dialect="sixian")
    assert diac == "tienˊ nginˇ hauˋ fan idˋ siid"
    assert convert(diac, src="hps_diacritic", dst="hps_ext", dialect="sixian") == sixian_seq

    # Hailu official diacritics (7 tones including 陽去 `+`)
    hailu_seq = "tien1 ngin2 hau3 fan5 gu6 id7 siid8"
    h_diac = convert(hailu_seq, src="hps_ext", dst="hps_diacritic", dialect="hailu")
    assert h_diac == "tienˋ ngin hauˊ fanˇ gu+ id siidˋ"
    assert convert(h_diac, src="hps_diacritic", dst="hps_ext", dialect="hailu") == hailu_seq


def test_ipa_tone_value_and_chao() -> None:
    assert convert("ngin2", src="hps_ext", dst="ipa_value", dialect="meixian") == "ŋin¹¹"
    assert convert("ngin2", src="hps_ext", dst="ipa_chao", dialect="meixian") == "ŋin˩˩"
    assert convert("ngin2", src="hps_ext", dst="ipa_value", dialect="wuhua") == "ŋin³⁵"
    assert convert("ngin2", src="hps_ext", dst="ipa_chao", dialect="wuhua") == "ŋin˧˥"


def test_extended_mcpdict_ipa_to_hps_ext() -> None:
    assert convert("tɕiʔ7", src="ipa", dst="hps_ext") == "jih7"
    assert convert("jih7", src="hps_ext", dst="ipa") == "tɕiʔ7"
    assert convert("ɬam1", src="ipa", dst="hps_ext") == "slam1"
    assert convert("slam1", src="hps_ext", dst="ipa") == "ɬam1"
    assert convert("ʝa2", src="ipa", dst="hps_ext") == "ra2"
    assert convert("ra2", src="hps_ext", dst="ipa") == "ʝa2"
    assert convert("ja2", src="ipa", dst="hps_ext") == "ia2"
    assert convert("jiu1", src="ipa", dst="hps_ext") == "iu1"
    assert convert("'iu1", src="hps_ext", dst="ipa") == "ʔiu1"
    assert convert("ʔiu1", src="ipa", dst="hps_ext") == "'iu1"
    assert convert("hiũʔ7", src="ipa", dst="hps_ext") == "hiunnh7"
    assert convert("tʃye3", src="ipa", dst="hps_ext") == "zhye3"
    assert convert("zhye3", src="hps_ext", dst="ipa") == "tʃye3"
    assert convert("tɕyn1", src="ipa", dst="hps_ext") == "jyn1"
    assert convert("jyn1", src="hps_ext", dst="ipa") == "tɕyn1"
    assert convert("ɣa2", src="ipa", dst="hps_ext") == "gha2"
    assert convert("gha2", src="hps_ext", dst="ipa") == "ɣa2"
    assert convert("ʔŋ̍3", src="ipa", dst="hps_ext") == "ng3"
    assert convert("hʋʔ8", src="ipa", dst="hps_ext") == "hvh8"
    assert convert("lĩ5", src="ipa", dst="hps_ext") == "linn5"
