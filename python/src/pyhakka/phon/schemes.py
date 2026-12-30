"""Supported Hakka romanization / transcription schemes and dialect phonetic profiles."""

from __future__ import annotations

from dataclasses import dataclass

CANONICAL_SCHEMES: tuple[str, ...] = (
    "hpp",
    "hpp_diacritic",
    "ipa",
    "ipa_value",
    "ipa_chao",
    "gd",
    "hkilang",
    "hkilang_numeric",
)

SCHEME_ALIASES: dict[str, str] = {
    "hpp": "hpp",
    "hakka_pinyin": "hpp",
    "pinyin": "hpp",
    "hpp_diacritic": "hpp_diacritic",
    "diacritic": "hpp_diacritic",
    "ipa": "ipa",
    "ipa_value": "ipa_value",
    "ipa-value": "ipa_value",
    "ipa_numeric": "ipa_value",
    "ipa_chao": "ipa_chao",
    "ipa-chao": "ipa_chao",
    "chao": "ipa_chao",
    "gd": "gd",
    "guangdong": "gd",
    "gd_pinyin": "gd",
    "gd-pinyin": "gd",
    "meixian_pinyin": "gd",
    "hkilang": "hkilang",
    "hkilang_diacritic": "hkilang",
    "hkilang-diacritic": "hkilang",
    "hk": "hkilang",
    "hk_assoc": "hkilang",
    "hkilang_numeric": "hkilang_numeric",
    "hkilang-numeric": "hkilang_numeric",
    "hk_numeric": "hkilang_numeric",
    "hkilang_num": "hkilang_numeric",
}

# Tone 1-6 (Guangdong / HKILANG) <-> canonical 1-8 tone classes
TONE_6_TO_8: dict[str, str] = {
    "1": "1",
    "2": "2",
    "3": "3",
    "4": "5",
    "5": "7",
    "6": "8",
    "0": "0",
    "01": "1",
    "": "",
}

TONE_8_TO_6: dict[str, str] = {
    "1": "1",
    "2": "2",
    "3": "3",
    "4": "3",
    "5": "4",
    "6": "4",
    "7": "5",
    "8": "6",
    "0": "0",
    "01": "1",
    "": "",
}

SUPERSCRIPT_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
FROM_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
CHAO_TO_DIGITS = str.maketrans("˩˨˧˦˥", "12345")
DIGITS_TO_CHAO = str.maketrans("12345", "˩˨˧˦˥")


@dataclass(frozen=True)
class DialectPhonProfile:
    """Dialect-specific IPA realization details for lossless H++ <-> IPA conversion."""

    slug: str
    # Realization of zh/ch/sh/rh: "postalveolar" (tʃ/tʃʰ/ʃ/ʒ) or "retroflex" (tʂ/tʂʰ/ʂ/ʐ)
    sibilant_series: str = "postalveolar"
    # IPA for H++ `o` when not contrasting with `oo`
    o_ipa: str = "ɔ"
    # IPA for H++ `e`
    e_ipa: str = "e"
    # IPA for H++ `ee`
    ee_ipa: str = "ɛ"
    # Whether `o` and `oo` contrast phonemically (e.g. Changting, Zhao'an)
    o_oo_contrast: bool = False
    # Whether `ii` before m/n/b/d represents [ə] (Meixian / Sixian)
    ii_closed_as_schwa: bool = False
    # IPA for `ii` after zh/ch/sh/rh
    ii_post_sibilant: str = "ʅ"
    # IPA for `x` onset (ɕ vs ç)
    x_ipa: str = "ɕ"
    # Whether `ung/ug` is realized as `oŋ/ok` (Dabu Baihou)
    ung_as_ong: bool = False
    # Whether `a` is written as `ɑ` in IPA (Changting)
    a_ipa: str = "a"
    # Whether `eu` is realized as `əɯ` (Changting)
    eu_ipa: str = "eu"
    # H++ tone diacritic map: tone_class -> diacritic suffix
    hpp_diacritics: dict[str, str] | None = None


DEFAULT_HPP_DIACRITICS: dict[str, str] = {
    "1": "",
    "2": "ˇ",
    "3": "ˋ",
    "4": "ˋ",
    "5": "^",
    "6": "+",
    "7": "ˋ",
    "8": "",
    "0": "",
}

SIXIAN_DIACRITICS: dict[str, str] = {
    "1": "ˊ",
    "2": "ˇ",
    "3": "ˋ",
    "5": "",
    "6": "",
    "7": "ˋ",
    "8": "",
}

HAILU_DIACRITICS: dict[str, str] = {
    "1": "ˋ",
    "2": "",
    "3": "ˊ",
    "5": "ˇ",
    "6": "+",
    "7": "",
    "8": "ˋ",
}

DABU_TW_DIACRITICS: dict[str, str] = {
    "1": "+",
    "01": "ˊ",
    "2": "ˇ",
    "3": "^",
    "5": "ˋ",
    "7": "^",
    "8": "ˋ",
}

RAOPING_DIACRITICS: dict[str, str] = {
    "1": "ˇ",
    "2": "",
    "3": "ˋ",
    "5": "ˊ",
    "7": "ˋ",
    "8": "",
}

ZHAOAN_DIACRITICS: dict[str, str] = {
    "1": "ˇ",
    "2": "ˋ",
    "3": "^",
    "5": "",
    "7": "ˊ",
    "8": "ˋ",
}

CHANGTING_DIACRITICS: dict[str, str] = {
    "1": "+",
    "2": "ˊ",
    "3": "ˋ",
    "5": "^",
    "6": "ˇ",
}

DIALECT_PHON_PROFILES: dict[str, DialectPhonProfile] = {
    "huiyang": DialectPhonProfile(
        slug="huiyang",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "meixian": DialectPhonProfile(
        slug="meixian",
        o_ipa="ɔ",
        e_ipa="e",
        ii_closed_as_schwa=True,
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "changting": DialectPhonProfile(
        slug="changting",
        sibilant_series="postalveolar",
        o_ipa="o",
        e_ipa="e",
        o_oo_contrast=True,
        ii_post_sibilant="ɨ",
        a_ipa="ɑ",
        eu_ipa="əɯ",
        hpp_diacritics=CHANGTING_DIACRITICS,
    ),
    "xingning": DialectPhonProfile(
        slug="xingning",
        sibilant_series="retroflex",
        o_ipa="ɔ",
        e_ipa="e",
        ii_post_sibilant="ʅ",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "wuhua": DialectPhonProfile(
        slug="wuhua",
        sibilant_series="postalveolar",
        o_ipa="o",
        e_ipa="e",
        ii_post_sibilant="ʅ",
        hpp_diacritics={
            "1": "",
            "2": "ˊ",
            "3": "ˋ",
            "5": "^",
            "7": "ˋ",
            "8": "",
        },
    ),
    "dabu-baihou": DialectPhonProfile(
        slug="dabu-baihou",
        sibilant_series="postalveolar",
        o_ipa="ɔ",
        e_ipa="e",
        ee_ipa="æ",
        x_ipa="ç",
        ung_as_ong=True,
        ii_post_sibilant="ʅ",
        hpp_diacritics={
            "1": "ˊ",
            "2": "ˇ",
            "3": "ˋ",
            "5": "^",
            "7": "ˋ",
            "8": "",
        },
    ),
    "huiyang-danshui": DialectPhonProfile(
        slug="huiyang-danshui",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "huiyang-1987": DialectPhonProfile(
        slug="huiyang-1987",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "huidong-daling": DialectPhonProfile(
        slug="huidong-daling",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "shenzhen-baoan": DialectPhonProfile(
        slug="shenzhen-baoan",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "hongkong-newterritories": DialectPhonProfile(
        slug="hongkong-newterritories",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DEFAULT_HPP_DIACRITICS,
    ),
    "tw-sixian": DialectPhonProfile(
        slug="tw-sixian",
        o_ipa="o",
        e_ipa="e",
        ii_closed_as_schwa=True,
        hpp_diacritics=SIXIAN_DIACRITICS,
    ),
    "tw-nansixian": DialectPhonProfile(
        slug="tw-nansixian",
        o_ipa="o",
        e_ipa="e",
        ii_closed_as_schwa=True,
        hpp_diacritics=SIXIAN_DIACRITICS,
    ),
    "tw-hailu": DialectPhonProfile(
        slug="tw-hailu",
        sibilant_series="postalveolar",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=HAILU_DIACRITICS,
    ),
    "tw-dabu": DialectPhonProfile(
        slug="tw-dabu",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DABU_TW_DIACRITICS,
    ),
    "tw-raoping": DialectPhonProfile(
        slug="tw-raoping",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=RAOPING_DIACRITICS,
    ),
    "tw-zhaoan": DialectPhonProfile(
        slug="tw-zhaoan",
        o_ipa="o",
        e_ipa="e",
        ee_ipa="ɛ",
        o_oo_contrast=True,
        hpp_diacritics=ZHAOAN_DIACRITICS,
    ),
    "mcp:臺灣四縣腔": DialectPhonProfile(
        slug="tw-sixian",
        o_ipa="o",
        e_ipa="e",
        ii_closed_as_schwa=True,
        hpp_diacritics=SIXIAN_DIACRITICS,
    ),
    "mcp:臺灣南四縣腔": DialectPhonProfile(
        slug="tw-nansixian",
        o_ipa="o",
        e_ipa="e",
        ii_closed_as_schwa=True,
        hpp_diacritics=SIXIAN_DIACRITICS,
    ),
    "mcp:臺灣海陸腔": DialectPhonProfile(
        slug="tw-hailu",
        sibilant_series="postalveolar",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=HAILU_DIACRITICS,
    ),
    "mcp:臺中東勢": DialectPhonProfile(
        slug="tw-dabu",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=DABU_TW_DIACRITICS,
    ),
    "mcp:臺灣饒平腔": DialectPhonProfile(
        slug="tw-raoping",
        o_ipa="o",
        e_ipa="e",
        hpp_diacritics=RAOPING_DIACRITICS,
    ),
    "mcp:臺灣詔安腔": DialectPhonProfile(
        slug="tw-zhaoan",
        o_ipa="o",
        e_ipa="e",
        ee_ipa="ɛ",
        o_oo_contrast=True,
        hpp_diacritics=ZHAOAN_DIACRITICS,
    ),
}

DEFAULT_PHON_PROFILE = DialectPhonProfile(slug="default")


def normalize_scheme(scheme: str) -> str:
    """Normalize a scheme alias to one of `CANONICAL_SCHEMES`."""
    key = scheme.strip().lower()
    if key not in SCHEME_ALIASES:
        valid = ", ".join(CANONICAL_SCHEMES)
        raise ValueError(f"Unknown phonetic scheme {scheme!r}. Supported: {valid}")
    return SCHEME_ALIASES[key]


def get_phon_profile(dialect_slug: str) -> DialectPhonProfile:
    return DIALECT_PHON_PROFILES.get(dialect_slug, DEFAULT_PHON_PROFILE)
