"""Formatters and bidirectional converters between Hakka phonetic schemes."""

from __future__ import annotations

import unicodedata

from pyhakka.dialects import DEFAULT_DIALECT, DialectInfo, get_dialect
from pyhakka.phon.parser import parse_syllables
from pyhakka.phon.schemes import (
    DEFAULT_HPP_DIACRITICS,
    DIGITS_TO_CHAO,
    SUPERSCRIPT_DIGITS,
    TONE_8_TO_6,
    get_phon_profile,
    normalize_scheme,
)
from pyhakka.phon.syllable import Syllable

_ONSET_TO_IPA_BASE: dict[str, str] = {
    "": "",
    "b": "p",
    "p": "pʰ",
    "bb": "b",
    "m": "m",
    "f": "f",
    "v": "v",
    "d": "t",
    "t": "tʰ",
    "dd": "d",
    "n": "n",
    "l": "l",
    "r": "ʝ",
    "g": "k",
    "k": "kʰ",
    "gg": "ɡ",
    "gh": "ɣ",
    "ng": "ŋ",
    "nj": "ȵ",
    "h": "h",
    "hh": "ɦ",
    "z": "ts",
    "c": "tsʰ",
    "s": "s",
    "zz": "z",
    "j": "tɕ",
    "q": "tɕʰ",
    "jj": "ʑ",
    "sl": "ɬ",
    "th": "θ",
    "'": "ʔ",
}

_CODA_TO_IPA: dict[str, str] = {
    "": "",
    "i": "i",
    "u": "u",
    "m": "m",
    "n": "n",
    "ng": "ŋ",
    "b": "p",
    "d": "t",
    "g": "k",
    "h": "ʔ",
}


def _onset_to_ipa(onset: str, dialect_slug: str) -> str:
    profile = get_phon_profile(dialect_slug)
    if onset in ("zh", "ch", "sh", "rh"):
        if profile.sibilant_series == "retroflex":
            return {"zh": "tʂ", "ch": "tʂʰ", "sh": "ʂ", "rh": "ʐ"}[onset]
        return {"zh": "tʃ", "ch": "tʃʰ", "sh": "ʃ", "rh": "ʒ"}[onset]
    if onset == "x":
        return profile.x_ipa
    return _ONSET_TO_IPA_BASE.get(onset, onset)


def _format_ipa_segments(syl: Syllable, dialect_slug: str) -> str:
    """Format segmental IPA (without tone) for `syl` using the dialect's profile."""
    profile = get_phon_profile(dialect_slug)

    if syl.is_syllabic_consonant:
        base_sc = {"m": "m̩", "n": "n̩", "ng": "ŋ̍", "v": "v̩"}[syl.nucleus]
        return base_sc

    onset_ipa = _onset_to_ipa(syl.onset, dialect_slug)

    # Special syllabic consonant with onset (e.g. l + v)
    if syl.nucleus in ("m", "n", "ng", "v") and not syl.medial and not syl.coda:
        nuc_ipa = {"m": "m̩", "n": "n̩", "ng": "ŋ̍", "v": "v̩"}[syl.nucleus]
        return onset_ipa + nuc_ipa

    # Medial
    med_ipa = {"": "", "i": "i", "u": "u", "y": "y"}.get(syl.medial, syl.medial)

    # Changting `eu` -> `əɯ` and `iu` -> `iəɯ`
    if profile.eu_ipa == "əɯ":
        if syl.medial == "" and syl.nucleus == "e" and syl.coda == "u":
            return onset_ipa + "əɯ"
        if syl.medial == "i" and syl.nucleus == "u" and syl.coda == "":
            return onset_ipa + "iəɯ"

    # Dabu Baihou `ung/ug` -> `oŋ/ok`
    if profile.ung_as_ong and syl.nucleus == "u" and syl.coda in ("ng", "g"):
        nuc_ipa = "o"
    elif syl.nucleus == "ii":
        if profile.ii_closed_as_schwa and syl.coda in ("m", "n", "b", "d"):
            nuc_ipa = "ə"
        elif syl.onset in ("zh", "ch", "sh", "rh"):
            nuc_ipa = profile.ii_post_sibilant
        else:
            nuc_ipa = "ɿ"
    elif syl.nucleus == "a":
        nuc_ipa = profile.a_ipa
    elif syl.nucleus == "e":
        nuc_ipa = profile.e_ipa
    elif syl.nucleus == "ee":
        nuc_ipa = profile.ee_ipa
    elif syl.nucleus == "ae":
        nuc_ipa = "æ"
    elif syl.nucleus == "o":
        nuc_ipa = profile.o_ipa
    elif syl.nucleus == "oo":
        nuc_ipa = "ɔ"
    elif syl.nucleus == "er":
        nuc_ipa = "ə"
    elif syl.nucleus == "y":
        nuc_ipa = "y"
    elif syl.nucleus == "oe":
        nuc_ipa = "œ"
    else:
        nuc_ipa = syl.nucleus

    if syl.nasalized:
        nuc_ipa = nuc_ipa + "\u0303"

    coda_ipa = _CODA_TO_IPA.get(syl.coda, syl.coda)
    return f"{onset_ipa}{med_ipa}{nuc_ipa}{coda_ipa}"


def _map_tone_8_to_6(tone: str) -> str:
    if "*" in tone:
        base_t, target_t = tone.split("*", 1)
        mapped_base = TONE_8_TO_6.get(base_t, base_t)
        mapped_target = TONE_8_TO_6.get(target_t, target_t) if target_t else ""
        return f"{mapped_base}*{mapped_target}"
    return TONE_8_TO_6.get(tone, tone)


def _format_gd(syl: Syllable) -> str:
    """Format canonical `Syllable` to Guangdong Hakka Pinyin (廣東客拼, 1-6 tones)."""
    tone6 = _map_tone_8_to_6(syl.tone)
    if syl.is_syllabic_consonant:
        return f"{syl.nucleus}{tone6}"

    onset = syl.onset
    medial = syl.medial
    nucleus = syl.nucleus
    coda = syl.coda

    # 1. Zero onset with `i` medial/nucleus -> `y` onset
    if onset == "" and (medial == "i" or nucleus == "i"):
        onset = "y"
        if medial == "i":
            medial = ""
    # 2. `z/c/s` + `i` (palatalized) -> `j/q/x`
    elif onset in ("z", "c", "s") and (medial == "i" or nucleus == "i"):
        onset = {"z": "j", "c": "q", "s": "x"}[onset]
    # 3. `z/c/s` + `ii`: open `ii` -> `i`, closed `iim/iin/iib/iid` -> `em/en/eb/ed`
    elif onset in ("z", "c", "s") and nucleus == "ii":
        if coda in ("m", "n", "b", "d"):
            nucleus = "e"
        else:
            nucleus = "i"
    # 4. `[ɛ]` (`e` in Meixian) -> `ê`
    elif nucleus == "e":
        nucleus = "ê"

    # Normalize H++ vowels outside GD core gracefully
    if nucleus == "ee":
        nucleus = "ê"
    elif nucleus == "oo":
        nucleus = "o"
    elif nucleus == "er":
        nucleus = "e"

    nasal = "nn" if syl.nasalized else ""
    return f"{onset}{medial}{nucleus}{coda}{nasal}{tone6}"


_HKILANG_TONE_MARKS: dict[str, str] = {
    "1": "\u0301",
    "01": "\u0301",
    "2": "\u0304",
    "3": "\u0306",
    "4": "\u0306",
    "5": "\u0300",
    "6": "\u0300",
    "7": "\u0306",
    "8": "\u0300",
}


def _format_hkilang_numeric(syl: Syllable) -> str:
    """Format canonical `Syllable` to ASCII numeric HKILANG (1-6 tones, -p/-t/-k, `y-` for i-)."""
    tone6 = _map_tone_8_to_6(syl.tone)
    if syl.is_syllabic_consonant:
        return f"{syl.nucleus}{tone6}"
    coda = {"b": "p", "d": "t", "g": "k"}.get(syl.coda, syl.coda)
    nasal = "nn" if syl.nasalized else ""

    onset = syl.onset
    medial = syl.medial
    nucleus = syl.nucleus

    if onset == "'":
        # Glottal zero-onset (`'iu1` 歐) -> bare `iu1` in HKILANG
        onset = ""
    elif onset == "" and (medial == "i" or nucleus == "i"):
        # Palatal zero-onset (`id7 / iu1 / ia2 / iung5`) -> HKILANG `yit5 / yiu1 / ya2 / yung4`
        onset = "y"
        if medial == "i" and not (nucleus == "u" and coda == ""):
            medial = ""

    return f"{onset}{medial}{nucleus}{coda}{nasal}{tone6}"


def _format_hkilang(syl: Syllable) -> str:
    """Format canonical `Syllable` to canonical HKILANG with tone diacritics (NFC)."""
    if "*" in syl.tone:
        base_t, target_t = syl.tone.split("*", 1)
        lookup_t = target_t or base_t
    else:
        lookup_t = syl.tone
    mark = _HKILANG_TONE_MARKS.get(lookup_t, "")

    if syl.is_syllabic_consonant:
        nuc = syl.nucleus
        if not mark or not nuc:
            return nuc
        return unicodedata.normalize("NFC", f"{nuc[0]}{mark}{nuc[1:]}")

    coda = {"b": "p", "d": "t", "g": "k"}.get(syl.coda, syl.coda)
    nasal = "nn" if syl.nasalized else ""

    onset = syl.onset
    medial = syl.medial
    nucleus = syl.nucleus

    if onset == "'":
        onset = ""
    elif onset == "" and (medial == "i" or nucleus == "i"):
        onset = "y"
        if medial == "i" and not (nucleus == "u" and coda == ""):
            medial = ""

    if not mark:
        return f"{onset}{medial}{nucleus}{coda}{nasal}"

    if coda == "" and ((medial == "i" and nucleus == "u") or (medial == "u" and nucleus == "i")):
        return unicodedata.normalize("NFC", f"{onset}{medial}{mark}{nucleus}{coda}{nasal}")
    if nucleus:
        return unicodedata.normalize(
            "NFC", f"{onset}{medial}{nucleus[0]}{mark}{nucleus[1:]}{coda}{nasal}"
        )
    return f"{onset}{medial}{coda}{nasal}"


def _format_hpp_diacritic(syl: Syllable, dialect_slug: str) -> str:
    profile = get_phon_profile(dialect_slug)
    dmap = profile.hpp_diacritics or DEFAULT_HPP_DIACRITICS
    if "*" in syl.tone:
        base_t, target_t = syl.tone.split("*", 1)
        lookup_t = target_t or base_t
    else:
        lookup_t = syl.tone
    diac = dmap.get(lookup_t, "")
    return f"{syl.base}{diac}"


def format_syllable(
    syl: Syllable,
    scheme: str = "hpp",
    dialect: str = DEFAULT_DIALECT,
) -> str:
    """Format a `Syllable` into the requested transcription `scheme`."""
    canon = normalize_scheme(scheme)
    dinfo: DialectInfo | None = get_dialect(dialect) if dialect else None
    slug = dinfo.slug if dinfo is not None else "meixian"

    if canon == "hpp":
        return syl.hpp
    if canon == "hpp_diacritic":
        return _format_hpp_diacritic(syl, slug)
    if canon == "gd":
        return _format_gd(syl)
    if canon == "hkilang":
        return _format_hkilang(syl)
    if canon == "hkilang_numeric":
        return _format_hkilang_numeric(syl)

    seg_ipa = _format_ipa_segments(syl, slug)
    if canon == "ipa":
        tone_part = syl.tone or syl.tone_value
        return f"{seg_ipa}{tone_part}{syl.reading_mark}"

    # Tone value lookup (explicit tone_value takes precedence — e.g. after sandhi!)
    if syl.tone_value:
        tv = syl.tone_value
    elif dinfo and syl.tone:
        if "*" in syl.tone:
            base_t, target_t = syl.tone.split("*", 1)
            tv = dinfo.tone_value_for(target_t or base_t)
        else:
            tv = dinfo.tone_value_for(syl.tone)
    else:
        tv = ""
    if canon == "ipa_value":
        sup = tv.translate(SUPERSCRIPT_DIGITS) if tv else syl.tone.translate(SUPERSCRIPT_DIGITS)
        return f"{seg_ipa}{sup}{syl.reading_mark}"
    if canon == "ipa_chao":
        chao = tv.translate(DIGITS_TO_CHAO) if tv else syl.tone
        return f"{seg_ipa}{chao}{syl.reading_mark}"

    raise ValueError(f"Unsupported output scheme: {scheme!r}")


def convert(
    text: str,
    src: str = "hpp",
    dst: str = "ipa",
    dialect: str = DEFAULT_DIALECT,
    sep: str = " ",
) -> str:
    """Convert a whitespace-separated Hakka transcription from `src` scheme to `dst` scheme."""
    syllables = parse_syllables(text, scheme=src, dialect=dialect)
    return sep.join(format_syllable(s, scheme=dst, dialect=dialect) for s in syllables)
