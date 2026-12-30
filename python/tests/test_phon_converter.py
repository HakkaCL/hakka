"""Tests for multi-scheme bidirectional conversion in PyHakka."""

from __future__ import annotations

import pytest
from pyhakka.phon import convert


@pytest.mark.parametrize(
    ("hpp", "dialect", "expected_ipa"),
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
def test_hpp_to_ipa_dialect_aware(hpp: str, dialect: str, expected_ipa: str) -> None:
    assert convert(hpp, src="hpp", dst="ipa", dialect=dialect) == expected_ipa
    # Reverse back to hpp must round-trip cleanly
    assert convert(expected_ipa, src="ipa", dst="hpp", dialect=dialect) == hpp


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
    for hpp, gd in pairs:
        assert convert(hpp, src="hpp", dst="gd", dialect="meixian") == gd
        assert convert(gd, src="gd", dst="hpp", dialect="meixian") == hpp


def test_hkilang_bidirectional_roundtrip() -> None:
    # Backwards-compatible numeric 1-6 input under src="hkilang"
    assert (
        convert("ngit5 teu2 ngiet6 gong1 sia4", src="hkilang", dst="hpp", dialect="hk")
        == "ngid7 teu2 ngied8 gong1 sia5"
    )
    # Canonical HKILANG tone diacritics (Tone 1 acute, 2 macron, 3/5 breve U+0306, 4/6 grave)
    assert (
        convert("ngid7 teu2 ngied8 gong1 sia5", src="hpp", dst="hkilang", dialect="hk")
        == "ng\u012dt t\u0113u ngi\u00e8t g\u00f3ng si\u00e0"
    )
    assert (
        convert("ng\u012dt t\u0113u ngi\u00e8t g\u00f3ng si\u00e0", src="hkilang", dst="hpp", dialect="hk")
        == "ngid7 teu2 ngied8 gong1 sia5"
    )
    # ASCII numeric variant
    assert (
        convert("ngid7 teu2 ngied8 gong1 sia5", src="hpp", dst="hkilang_numeric", dialect="hk")
        == "ngit5 teu2 ngiet6 gong1 sia4"
    )
    assert (
        convert("ngit5 teu2 ngiet6 gong1 sia4", src="hkilang_numeric", dst="hpp", dialect="hk")
        == "ngid7 teu2 ngied8 gong1 sia5"
    )
    # HKILANG palatal y- / bare iu <-> H++ zero-onset i- / glottal 'iu bijection
    hk_pal = "y\u012dt y\u00edu y\u0101 y\u00e9n y\u00f9ng \u00edu"
    hk_pal_num = "yit5 yiu1 ya2 yen1 yung4 iu1"
    hpp_pal = "id7 iu1 ia2 ien1 iung5 'iu1"
    assert convert(hk_pal, src="hkilang", dst="hpp", dialect="hk") == hpp_pal
    assert convert(hk_pal_num, src="hkilang", dst="hpp", dialect="hk") == hpp_pal
    assert convert(hpp_pal, src="hpp", dst="hkilang", dialect="hk") == hk_pal
    assert convert(hpp_pal, src="hpp", dst="hkilang_numeric", dialect="hk") == hk_pal_num
    # Open iu/ui (mark on first vowel), closed iun/iung/iut/iuk (mark on u), and syllabic nasals
    hpp_ext = "siu3 sui3 ngiun2 giung1 kiud7 ngiug8 m1 m2 ng2 ng3"
    hk_ext = "s\u012du s\u016di ngi\u016bn gi\u00fang ki\u016dt ngi\u00f9k \u1e3f m\u0304 n\u0304g n\u0306g"
    assert convert(hpp_ext, src="hpp", dst="hkilang", dialect="hk") == hk_ext
    assert convert(hk_ext, src="hkilang", dst="hpp", dialect="hk") == hpp_ext
    # Breve must be U+0306 (never caron U+030C), while parser accepts caron forgivingly
    import unicodedata
    assert "\u0306" in unicodedata.normalize("NFD", convert("id7", src="hpp", dst="hkilang", dialect="hk"))
    assert "\u030c" not in unicodedata.normalize("NFD", convert("id7", src="hpp", dst="hkilang", dialect="hk"))
    assert convert("y\u01d0t", src="hkilang", dst="hpp", dialect="hk") == "id7"
    assert convert("s\u01ce", src="hkilang", dst="hpp", dialect="hk") == "sa3"
    # Sandhi target & capitalized hyphenated text
    assert convert("sa1*2", src="hpp", dst="hkilang", dialect="hk") == "s\u0101"
    assert convert("Hi\u00f3ng-g\u014fng H\u0103k-g\u00e1-v\u00e0", src="hkilang", dst="hpp", dialect="hk") == "hiong1 gong3 hag7 ga1 va5"
    # Symmetric hkilang_diacritic alias
    from pyhakka.phon.schemes import normalize_scheme
    assert normalize_scheme("hkilang_diacritic") == "hkilang"
    assert normalize_scheme("hkilang-diacritic") == "hkilang"
    assert convert("ngid7 teu2", src="hpp", dst="hkilang_diacritic", dialect="hk") == convert("ngid7 teu2", src="hpp", dst="hkilang", dialect="hk")


def test_extended_vowels_ae_oe() -> None:
    assert convert("tʃæn1", src="ipa", dst="hpp") == "zhaen1"
    assert convert("zhaen1", src="hpp", dst="ipa") == "tʃæn1"
    assert convert("kœŋ3", src="ipa", dst="hpp") == "goeng3"
    assert convert("goeng3", src="hpp", dst="ipa") == "kœŋ3"


def test_hpp_diacritic_roundtrip() -> None:
    # Sixian official diacritics
    sixian_seq = "tien1 ngin2 hau3 fan5 id7 siid8"
    diac = convert(sixian_seq, src="hpp", dst="hpp_diacritic", dialect="sixian")
    assert diac == "tienˊ nginˇ hauˋ fan idˋ siid"
    assert convert(diac, src="hpp_diacritic", dst="hpp", dialect="sixian") == sixian_seq

    # Hailu official diacritics (7 tones including 陽去 `+`)
    hailu_seq = "tien1 ngin2 hau3 fan5 gu6 id7 siid8"
    h_diac = convert(hailu_seq, src="hpp", dst="hpp_diacritic", dialect="hailu")
    assert h_diac == "tienˋ ngin hauˊ fanˇ gu+ id siidˋ"
    assert convert(h_diac, src="hpp_diacritic", dst="hpp", dialect="hailu") == hailu_seq


def test_ipa_tone_value_and_chao() -> None:
    assert convert("ngin2", src="hpp", dst="ipa_value", dialect="meixian") == "ŋin¹¹"
    assert convert("ngin2", src="hpp", dst="ipa_chao", dialect="meixian") == "ŋin˩˩"
    assert convert("ngin2", src="hpp", dst="ipa_value", dialect="wuhua") == "ŋin³⁵"
    assert convert("ngin2", src="hpp", dst="ipa_chao", dialect="wuhua") == "ŋin˧˥"


def test_extended_mcpdict_ipa_to_hpp() -> None:
    assert convert("tɕiʔ7", src="ipa", dst="hpp") == "jih7"
    assert convert("jih7", src="hpp", dst="ipa") == "tɕiʔ7"
    assert convert("ɬam1", src="ipa", dst="hpp") == "slam1"
    assert convert("slam1", src="hpp", dst="ipa") == "ɬam1"
    assert convert("ʝa2", src="ipa", dst="hpp") == "ra2"
    assert convert("ra2", src="hpp", dst="ipa") == "ʝa2"
    assert convert("ja2", src="ipa", dst="hpp") == "ia2"
    assert convert("jiu1", src="ipa", dst="hpp") == "iu1"
    assert convert("'iu1", src="hpp", dst="ipa") == "ʔiu1"
    assert convert("ʔiu1", src="ipa", dst="hpp") == "'iu1"
    assert convert("hiũʔ7", src="ipa", dst="hpp") == "hiunnh7"
    assert convert("tʃye3", src="ipa", dst="hpp") == "zhye3"
    assert convert("zhye3", src="hpp", dst="ipa") == "tʃye3"
    assert convert("tɕyn1", src="ipa", dst="hpp") == "jyn1"
    assert convert("jyn1", src="hpp", dst="ipa") == "tɕyn1"
    assert convert("ɣa2", src="ipa", dst="hpp") == "gha2"
    assert convert("gha2", src="hpp", dst="ipa") == "ɣa2"
    assert convert("ʔŋ̍3", src="ipa", dst="hpp") == "ng3"
    assert convert("hʋʔ8", src="ipa", dst="hpp") == "hvh8"
    assert convert("lĩ5", src="ipa", dst="hpp") == "linn5"


def test_taiwan_dabu_01_sandhi_and_zhaoan_conversions() -> None:
    assert convert("liu01 shu5", src="hpp", dst="hpp_diacritic", dialect="tw-dabu") == "liuˊ shuˋ"
    assert convert("liuˊ shuˋ", src="hpp_diacritic", dst="hpp", dialect="tw-dabu") == "liu01 shu5"
    assert convert("liu01 shu5", src="hpp", dst="ipa_value", dialect="tw-dabu") == "liu³⁵ ʃu⁵³"
    assert convert("liu01 shu5", src="hpp", dst="ipa_chao", dialect="tw-dabu") == "liu˧˥ ʃu˥˧"
    assert convert("liu01 shu5", src="hpp", dst="ipa", dialect="tw-dabu") == "liu01 ʃu5"
    assert convert("liu01 ʃu5", src="ipa", dst="hpp", dialect="tw-dabu") == "liu01 shu5"
    assert convert("sa1* zii3", src="hpp", dst="ipa", dialect="meixian") == "sa1* tsɿ3"
    assert convert("sa1* tsɿ3", src="ipa", dst="hpp", dialect="meixian") == "sa1* zii3"
    assert convert("san1*2 go1", src="hpp", dst="ipa_value", dialect="tw-sixian") == "san¹¹ ko²⁴"
    assert convert("san1*2 go1", src="hpp", dst="hpp_diacritic", dialect="tw-sixian") == "sanˇ goˊ"
    assert convert("foo3 cha1", src="hpp", dst="ipa", dialect="zhaoan") == "fɔ3 tʃʰa1"
