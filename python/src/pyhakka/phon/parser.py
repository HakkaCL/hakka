"""Parsers converting Hakka transcriptions in multiple schemes into canonical `Syllable` IR."""

from __future__ import annotations

import re
import unicodedata

from pyhakka.dialects import DEFAULT_DIALECT, DialectInfo, get_dialect
from pyhakka.phon.schemes import (
    CHAO_TO_DIGITS,
    DEFAULT_HPP_DIACRITICS,
    FROM_SUPERSCRIPT_DIGITS,
    TONE_6_TO_8,
    get_phon_profile,
    normalize_scheme,
)
from pyhakka.phon.syllable import (
    CHECKED_CODAS,
    HPP_ONSETS,
    SYLLABIC_CONSONANTS,
    Syllable,
)

READING_MARKS = frozenset("-=+*@?")

# Trailing tone extractor (pure-numeric digits with optional *sandhi, or Chao tone letters)
_TRAILING_TONE_RE = re.compile(r"([0-9]+(?:\*[0-9]*)?|[˩˨˧˦˥]+)$")
# IPA parser additionally accepts legacy MCPDict lettered tones (e.g. `6a`, `7b`)
_IPA_TRAILING_TONE_RE = re.compile(r"([0-9]+(?:\*[0-9]*)?|[0-9]+[a-c]?|[˩˨˧˦˥]+)$")
_HPP_DIACRITIC_RE = re.compile(r"([ˊˇˋ+^])$")


def _strip_reading_marks(text: str) -> tuple[str, str]:
    """Strip trailing reading marks (`-=+@?`), keeping `*` attached after a tone digit for sandhi."""
    work = text
    mark = ""
    while work and work[-1] in READING_MARKS:
        if work[-1] == "*" and len(work) >= 2 and work[-2].isdigit():
            break
        mark = work[-1] + mark
        work = work[:-1]
    return work, mark

# Ordered IPA onset table: (ipa_prefix, hpp_onset)
_IPA_ONSETS: tuple[tuple[str, str], ...] = (
    ("tʃʰ", "ch"),
    ("tʂʰ", "ch"),
    ("ʧʰ", "ch"),
    ("tɕʰ", "q"),
    ("tsʰ", "c"),
    ("dʑ", "jj"),
    ("dz", "zz"),
    ("tʃ", "zh"),
    ("tʂ", "zh"),
    ("ʧ", "zh"),
    ("tɕ", "j"),
    ("ts", "z"),
    ("pʰ", "p"),
    ("tʰ", "t"),
    ("kʰ", "k"),
    ("ȶʰ", "q"),
    ("cʰ", "q"),
    ("p'", "p"),
    ("t'", "t"),
    ("k'", "k"),
    ("ts'", "c"),
    ("tʃ'", "ch"),
    ("tʂ'", "ch"),
    ("tɕ'", "q"),
    ("b", "bb"),
    ("p", "b"),
    ("d", "dd"),
    ("t", "d"),
    ("ɡ", "gg"),
    ("g", "gg"),
    ("k", "g"),
    ("m", "m"),
    ("n", "n"),
    ("ŋ", "ng"),
    ("ȵ", "nj"),
    ("ɲ", "nj"),
    ("ɳ", "nj"),
    ("f", "f"),
    ("ɸ", "f"),
    ("v", "v"),
    ("ʋ", "v"),
    ("w", "v"),
    ("l", "l"),
    ("ɬ", "sl"),
    ("θ", "th"),
    ("s", "s"),
    ("z", "zz"),
    ("ʃ", "sh"),
    ("ʂ", "sh"),
    ("ʒ", "rh"),
    ("ʐ", "rh"),
    ("ɕ", "x"),
    ("ç", "x"),
    ("ʑ", "jj"),
    ("ȶ", "j"),
    ("c", "j"),
    ("ɟ", "jj"),
    ("ʝ", "r"),
    ("ɣ", "gh"),
    ("h", "h"),
    ("x", "h"),
    ("ɦ", "hh"),
    ("r", "r"),
    ("ɹ", "r"),
)

_IPA_CODA_MAP: tuple[tuple[str, str], ...] = (
    ("ŋ", "ng"),
    ("m", "m"),
    ("n", "n"),
    ("p", "b"),
    ("t", "d"),
    ("k", "g"),
    ("ʔ", "h"),
    ("ˀ", "h"),
)

_IPA_VOWEL_ATOMS = frozenset("aeioɔɛæəɤʌɜɘɚɑɐᴀᴇɪɒʊɯuyʉøœɵɿʅɨʮʯ")

# Valid standalone nuclei in H++
_VALID_NUCLEI = frozenset({"a", "e", "ee", "ae", "i", "ii", "o", "oo", "u", "y", "oe", "er"})
# Valid medials
_VALID_MEDIALS = ("i", "u", "y")


def _split_vowel_cluster(vpart: str, has_consonant_coda: bool) -> tuple[str, str, str]:
    """Split a H++ vowel cluster into `(medial, nucleus, vowel_coda)`.

    Raises `ValueError` if `vpart` cannot be decomposed cleanly.
    """
    if not vpart:
        raise ValueError("Empty vowel cluster in syllable")

    if vpart in _VALID_NUCLEI:
        return "", vpart, ""

    # 1. If there is no consonant coda, check pure diphthong (no medial):
    #    e.g., ai, au, ei, eu, oi, ou, eeu, aeu, iiu, ooi, eri, oei
    if not has_consonant_coda:
        for nuc in ("ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o"):
            if vpart.startswith(nuc):
                rem = vpart[len(nuc) :]
                if rem in ("i", "u"):
                    return "", nuc, rem

    # 2. Check medial + (nucleus + optional vowel coda)
    for med in _VALID_MEDIALS:
        if vpart.startswith(med) and len(vpart) > len(med):
            rest = vpart[len(med) :]
            if rest in _VALID_NUCLEI:
                return med, rest, ""
            if not has_consonant_coda:
                for nuc in ("ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o", "i", "u", "y"):
                    if rest.startswith(nuc):
                        rem = rest[len(nuc) :]
                        if rem in ("i", "u"):
                            return med, nuc, rem

    # 3. Fallback for rare MCPDict triphthongs / vowel glides (e.g. `iui`, `uee`, `uoe`, `uoo`)
    if not has_consonant_coda and len(vpart) >= 2 and vpart[-1] in ("i", "u"):
        return "", vpart[:-1], vpart[-1]
    return "", vpart, ""


def _parse_hpp_base(base: str) -> tuple[str, str, str, str, bool]:
    """Parse tone-stripped H++ syllable string into `(onset, medial, nucleus, coda, nasalized)`."""
    if not base:
        raise ValueError("Empty syllable base")

    # Handle standalone syllabic consonants (m, n, ng, v) with optional glottal coda `-h`
    if base in SYLLABIC_CONSONANTS:
        return "", "", base, "", False
    if base.endswith("h") and base[:-1] in SYLLABIC_CONSONANTS:
        return "", "", base[:-1], "h", False

    work = base
    onset = ""
    # Strip onset greedily (including optional glottal onset `'`), ensuring rime remains valid
    for cand in HPP_ONSETS:
        if work.startswith(cand) and len(work) > len(cand):
            rem = work[len(cand) :]
            if rem == "h":
                continue
            onset = cand
            work = rem
            break

    # Strip glottal stop coda `-h` before `-nn` so nasalized glottal syllables (`-nnh`) parse cleanly
    coda = ""
    if len(work) > 1 and work.endswith("h"):
        coda = "h"
        work = work[:-1]

    # Check nasalization suffix `-nn`
    nasalized = False
    if len(work) > 2 and work.endswith("nn"):
        nasalized = True
        work = work[:-2]

    # Check if rime is a syllabic consonant after an onset (e.g. `hng`, `hvh`, `hmh`)
    if work in SYLLABIC_CONSONANTS:
        return onset, "", work, coda, nasalized

    # Strip remaining consonant codas if vowels remain before it
    if not coda:
        for cand_coda in ("ng", "m", "n", "b", "d", "g"):
            if work.endswith(cand_coda) and len(work) > len(cand_coda):
                coda = cand_coda
                work = work[: -len(cand_coda)]
                break

    medial, nucleus, vowel_coda = _split_vowel_cluster(work, has_consonant_coda=bool(coda))
    final_coda = coda or vowel_coda
    return onset, medial, nucleus, final_coda, nasalized


def _resolve_tone_pair(
    raw_tone: str,
    is_checked: bool,
    dialect_info: DialectInfo | None,
    force_tone_value: bool = False,
    allow_dialect_tone_value: bool = False,
) -> tuple[str, str]:
    """Resolve `(tone_class, tone_value)` from a numeric tone string."""
    if not raw_tone:
        return "", ""

    # Tone sandhi notation: `X*` (unmapped sandhi from tone X) or `X*Y` (tone X -> tone Y)
    if "*" in raw_tone:
        base_t, target_t = raw_tone.split("*", 1)
        lookup_t = target_t or base_t
        _, tone_val = _resolve_tone_pair(
            lookup_t,
            is_checked,
            dialect_info,
            force_tone_value=False,
            allow_dialect_tone_value=False,
        )
        return raw_tone, tone_val

    # `0`-prefixed multi-digit codes (e.g. `01` 超陰平) are always tone classes (Chao values use 1-5).
    is_zero_prefixed_class = len(raw_tone) >= 2 and raw_tone[0] == "0" and raw_tone.isdigit()
    is_known_class = (
        not force_tone_value and dialect_info is not None and raw_tone in dialect_info.tones
    )
    is_val = force_tone_value or (
        raw_tone.isdigit()
        and len(raw_tone) >= 2
        and not is_zero_prefixed_class
        and not is_known_class
    )
    if not is_val and allow_dialect_tone_value and dialect_info is not None and dialect_info.use_tone_value:
        is_val = True

    if is_val:
        tone_val = raw_tone
        tone_cls = ""
        if dialect_info is not None:
            # Disambiguate single-digit checked tone values (e.g. '1' or '5') vs open tones
            matches = [
                cls for cls, spec in dialect_info.tones.items() if spec.value == tone_val
            ]
            if len(matches) == 1:
                tone_cls = matches[0]
            elif len(matches) > 1:
                checked_matches = [c for c in matches if c in ("7", "8")]
                open_matches = [c for c in matches if c not in ("7", "8")]
                if is_checked and checked_matches:
                    tone_cls = checked_matches[0]
                elif not is_checked and open_matches:
                    tone_cls = open_matches[0]
                else:
                    tone_cls = matches[0]
        return tone_cls, tone_val

    # Tone class 0-8
    tone_cls = raw_tone
    tone_val = dialect_info.tone_value_for(tone_cls) if dialect_info is not None else ""
    return tone_cls, tone_val


def _parse_hpp(
    token: str,
    dialect_info: DialectInfo | None,
) -> Syllable:
    raw = token.strip()
    if not raw:
        raise ValueError("Empty syllable token")

    work, mark = _strip_reading_marks(raw)

    work = work.translate(FROM_SUPERSCRIPT_DIGITS)
    tone_str = ""
    force_val = False
    m = _TRAILING_TONE_RE.search(work)
    if m:
        tone_str = m.group(1)
        if any(c in "˩˨˧˦˥" for c in tone_str):
            tone_str = tone_str.translate(CHAO_TO_DIGITS)
            force_val = True
        work = work[: m.start()]

    base = work.lower()
    onset, medial, nucleus, coda, nasalized = _parse_hpp_base(base)
    tone, tone_val = _resolve_tone_pair(
        tone_str,
        coda in CHECKED_CODAS,
        dialect_info,
        force_tone_value=force_val,
        allow_dialect_tone_value=False,
    )
    return Syllable(
        onset=onset,
        medial=medial,
        nucleus=nucleus,
        coda=coda,
        nasalized=nasalized,
        tone=tone,
        tone_value=tone_val,
        reading_mark=mark,
        raw=raw,
    )


def _parse_hpp_diacritic(token: str, dialect_info: DialectInfo | None) -> Syllable:
    raw = token.strip()
    if not raw:
        raise ValueError("Empty syllable token")
    work = raw
    diac = ""
    m = _HPP_DIACRITIC_RE.search(work)
    if m:
        diac = m.group(1)
        work = work[: m.start()]

    base = work.lower()
    onset, medial, nucleus, coda, nasalized = _parse_hpp_base(base)
    is_checked = coda in CHECKED_CODAS

    slug = dialect_info.slug if dialect_info is not None else "meixian"
    profile = get_phon_profile(slug)
    dmap = profile.hpp_diacritics or DEFAULT_HPP_DIACRITICS

    # Match diacritic back to tone class, respecting checked vs open syllable
    candidates = [cls for cls, mark in dmap.items() if mark == diac]
    tone = ""
    if candidates:
        checked_c = [c for c in candidates if c in ("7", "8")]
        open_c = [c for c in candidates if c not in ("7", "8")]
        if is_checked and checked_c:
            tone = checked_c[0]
        elif not is_checked and open_c:
            tone = open_c[0]
        else:
            tone = candidates[0]

    tone_val = dialect_info.tone_value_for(tone) if (dialect_info and tone) else ""
    return Syllable(
        onset=onset,
        medial=medial,
        nucleus=nucleus,
        coda=coda,
        nasalized=nasalized,
        tone=tone,
        tone_value=tone_val,
        raw=raw,
    )


def _parse_gd(token: str, dialect_info: DialectInfo | None) -> Syllable:
    """Parse Guangdong Hakka Pinyin (廣東省《客家話拼音方案》, 1-6 tones)."""
    raw = token.strip()
    if not raw:
        raise ValueError("Empty syllable token")

    work = raw.translate(FROM_SUPERSCRIPT_DIGITS)
    tone6 = ""
    m = _TRAILING_TONE_RE.search(work)
    if m:
        tone6 = m.group(1)
        work = work[: m.start()]

    base = work.lower()
    if base in ("m", "n", "ng"):
        tone = TONE_6_TO_8.get(tone6, tone6)
        tv = dialect_info.tone_value_for(tone) if dialect_info else ""
        return Syllable("", "", base, "", False, tone, tv, raw=raw)

    # Normalize Guangdong `ê` -> `e` while distinguishing `e` after z/c/s before m/n/b/d ([ə] -> ii)
    has_circumflex = "ê" in base
    clean = base.replace("ê", "e")

    # Strip Guangdong onset
    gd_onsets = ("ng", "b", "p", "m", "f", "v", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x", "z", "c", "s", "y")
    onset = ""
    rest = clean
    for cand in gd_onsets:
        if clean.startswith(cand) and len(clean) > len(cand):
            onset = cand
            rest = clean[len(cand) :]
            break

    # Map Guangdong onsets/finals to H++ (Meixian standard):
    # 1. `y-` -> zero onset + `i-` (yi -> i, yiu -> iu, yan -> ian, yung -> iung)
    if onset == "y":
        onset = ""
        if not rest.startswith("i"):
            rest = "i" + rest
    # 2. `j/q/x` (palatalized before i) -> `z/c/s`
    elif onset in ("j", "q", "x"):
        onset = {"j": "z", "q": "c", "x": "s"}[onset]
    # 3. `z/c/s` + `i` (apical vowel [ɿ]) -> `ii`
    elif onset in ("z", "c", "s"):
        if rest == "i":
            rest = "ii"
        elif not has_circumflex and rest in ("em", "en", "eb", "ed"):
            rest = "ii" + rest[1:]

    # Map Guangdong -p/-t/-k if user supplies them alongside standard -b/-d/-g
    if rest.endswith(("p", "t", "k")) and len(rest) > 1:
        rest = rest[:-1] + {"p": "b", "t": "d", "k": "g"}[rest[-1]]

    full_onset, medial, nucleus, coda, nasalized = _parse_hpp_base(onset + rest)
    tone = TONE_6_TO_8.get(tone6, tone6)
    tv = dialect_info.tone_value_for(tone) if dialect_info else ""
    return Syllable(
        onset=full_onset,
        medial=medial,
        nucleus=nucleus,
        coda=coda,
        nasalized=nasalized,
        tone=tone,
        tone_value=tv,
        raw=raw,
    )


def _parse_hkilang(token: str, dialect_info: DialectInfo | None) -> Syllable:
    """Parse HKILANG romanization (diacritic marks or 1-6 digits, -p/-t/-k codas, `y-` for i-)."""
    raw = token.strip().rstrip(".")
    if not raw:
        raise ValueError("Empty syllable token")

    work = raw.translate(FROM_SUPERSCRIPT_DIGITS)
    tone6 = ""
    m = _TRAILING_TONE_RE.search(work)
    if m:
        tone6 = m.group(1)
        work = work[: m.start()]

    decomposed = unicodedata.normalize("NFD", work.lower())
    diac_mark = ""
    chars: list[str] = []
    for ch in decomposed:
        if ch in ("\u0300", "\u0301", "\u0304", "\u0306", "\u030c"):
            if not diac_mark:
                diac_mark = ch
            continue
        chars.append(ch)
    base = "".join(chars)

    if not tone6 and diac_mark:
        is_entering = len(base) > 1 and base[-1] in ("p", "t", "k")
        if diac_mark == "\u0301":
            tone6 = "1"
        elif diac_mark == "\u0304":
            tone6 = "2"
        elif diac_mark in ("\u0306", "\u030c"):
            tone6 = "5" if is_entering else "3"
        elif diac_mark == "\u0300":
            tone6 = "6" if is_entering else "4"

    if base.endswith(("p", "t", "k")) and len(base) > 1:
        base = base[:-1] + {"p": "b", "t": "d", "k": "g"}[base[-1]]

    # HKILANG marks all palatal zero-onsets with `y-` (`yit/yiu/ya/yung`) and uses bare `iu` for 歐
    if base == "iu":
        base = "'iu"
    elif base.startswith("y") and len(base) > 1:
        rem = base[1:]
        base = rem if rem.startswith("i") else ("i" + rem)

    onset, medial, nucleus, coda, nasalized = _parse_hpp_base(base)
    tone = TONE_6_TO_8.get(tone6, tone6)
    tv = dialect_info.tone_value_for(tone) if dialect_info else ""
    return Syllable(
        onset=onset,
        medial=medial,
        nucleus=nucleus,
        coda=coda,
        nasalized=nasalized,
        tone=tone,
        tone_value=tv,
        raw=raw,
    )


def _map_ipa_vowels(vseq: str, onset: str, coda: str, dialect_slug: str) -> str:
    """Convert a cleaned IPA vowel sequence into a H++ vowel cluster."""
    profile = get_phon_profile(dialect_slug)

    # Changting diphthong `əɯ` -> `eu` (`iəɯ` -> `iu` or `ieu`)
    if "əɯ" in vseq:
        vseq = vseq.replace("iəɯ", "iu").replace("əɯ", "eu")
    if "ɐɯ" in vseq:
        vseq = vseq.replace("ɐɯ", "eu")
    if "ɑɔ" in vseq:
        vseq = vseq.replace("ɑɔ", "au")

    # Dabu Baihou `oŋ/ok` -> `ung/ug` vs `ɔŋ/ɔk` -> `ong/og`
    if profile.ung_as_ong and coda in ("ng", "g"):
        if vseq == "o":
            return "u"
        if vseq == "io":
            return "iu"
        if vseq == "ɔ":
            return "o"
        if vseq == "iɔ":
            return "io"
        if vseq == "uɔ":
            return "uo"

    # Meixian / Sixian `[ə]` after z/c/s before m/n/b/d -> `ii`
    if profile.ii_closed_as_schwa and vseq == "ə" and onset in ("z", "c", "s") and coda in ("m", "n", "b", "d"):
        return "ii"

    out: list[str] = []
    for ch in vseq:
        if ch in ("ɿ", "ʅ", "ɨ", "ʮ", "ʯ"):
            out.append("ii")
        elif ch == "æ":
            out.append("ee" if profile.ee_ipa == "æ" else "ae")
        elif ch == "ɛ":
            out.append("ee" if profile.ee_ipa == "ɛ" else "e")
        elif ch == "ɔ":
            out.append("oo" if profile.o_oo_contrast else "o")
        elif ch in ("ə", "ɤ", "ʌ", "ɜ", "ɘ", "ɚ"):
            out.append("er")
        elif ch in ("ɑ", "ɐ", "ᴀ", "a"):
            out.append("a")
        elif ch in ("ɪ", "i"):
            out.append("i")
        elif ch in ("ᴇ", "e"):
            out.append("e")
        elif ch in ("ɒ", "o"):
            out.append("o")
        elif ch in ("ʊ", "ɯ", "u"):
            out.append("u")
        elif ch in ("y", "ʉ"):
            out.append("y")
        elif ch in ("ø", "œ", "ɵ"):
            out.append("oe")
    return "".join(out)


def _parse_ipa(
    token: str,
    dialect_info: DialectInfo | None,
    *,
    force_tone_value: bool = False,
) -> Syllable:
    """Parse IPA (including MCPDict narrow IPA & diacritics) into canonical `Syllable`."""
    raw = token.strip()
    if not raw:
        raise ValueError("Empty IPA token")

    # Strip surrounding brackets if provided (e.g. `[ŋin¹¹]`)
    work = raw.strip("[]/ ")
    work = work.replace("`", "")

    # Strip trailing reading marks (- = + * @ ?), keeping `*` when it marks tone sandhi
    work, mark = _strip_reading_marks(work)

    # Superscript digits in IPA convention (e.g. ŋin¹¹, it¹) signify 5-level tone values
    had_superscript = any(c in "⁰¹²³⁴⁵⁶⁷⁸⁹" for c in work)
    work = work.translate(FROM_SUPERSCRIPT_DIGITS)
    tone_str = ""
    force_val = force_tone_value or had_superscript
    m = _IPA_TRAILING_TONE_RE.search(work)
    if m:
        tone_str = m.group(1)
        if any(c in "˩˨˧˦˥" for c in tone_str):
            tone_str = tone_str.translate(CHAO_TO_DIGITS)
            force_val = True
        work = work[: m.start()]

    # Decompose precomposed nasalized vowels (e.g. ã -> a + \u0303), keeping `ç` intact
    work = unicodedata.normalize("NFD", work).replace("c\u0327", "ç")

    # Detect vowel nasalization (\u0303 or superscript ⁿ)
    nasalized = "\u0303" in work or "ⁿ" in work
    work = work.replace("\u0303", "").replace("ⁿ", "")

    # Normalize aspiration apostrophe variants & remove non-phonemic modifiers
    work = work.replace("‘", "'").replace("ʻ", "'").replace("’", "'")
    work = work.replace("\u0361", "")  # tie bar
    work = work.replace("\u032F", "")  # non-syllabic arch
    work = work.replace("\u031C", "")  # less rounded
    work = work.replace("\u030A", "")  # voiceless ring
    work = work.replace("\u0307", "")  # overdot
    work = work.replace("\u0304", "")  # macron
    work = work.replace("ː", "").replace("ˑ", "").replace("̚", "")
    # Superscript micro-glides like ᵘ, ᶠ, ᵗ
    work = work.replace("ᵘ", "u").replace("ᶠ", "").replace("ᵗ", "")

    # Detect syllabic marker (\u0329 / \u030D)
    has_syllabic_mark = "\u0329" in work or "\u030D" in work
    work = work.replace("\u0329", "").replace("\u030D", "")

    if not work:
        raise ValueError(f"IPA token {raw!r} has no segmental content")

    # Initial glottal stop `ʔ`: strip non-phonemic glottal attack on syllabic nasals (`ʔŋ̍3` -> `ng3`),
    # preserve explicit glottal onset `'` before vowels (`ʔiu1` -> `'iu1`) for lossless roundtrip.
    explicit_glottal = False
    if work.startswith("ʔ") and len(work) > 1:
        after_glottal = work[1:]
        if after_glottal in ("m", "n", "ŋ", "ȵ", "ɲ", "v", "ʋ"):
            work = after_glottal
        else:
            explicit_glottal = True
            work = after_glottal

    # Standalone syllabic consonant (optionally with glottal/stop coda, e.g. `m̩`, `ŋ̍ʔ7`, `ȵ̍3`, `l̩2`)
    _SC_MAP = {"m": "m", "n": "n", "ŋ": "ng", "ȵ": "nj", "ɲ": "nj", "v": "v", "ʋ": "v", "l": "l"}
    if work in _SC_MAP and (work != "l" or has_syllabic_mark):
        nuc = _SC_MAP[work]
        tone, tone_val = _resolve_tone_pair(
            tone_str, False, dialect_info, force_tone_value=force_val, allow_dialect_tone_value=True
        )
        return Syllable(
            onset="",
            medial="",
            nucleus=nuc,
            coda="",
            nasalized=nasalized,
            tone=tone,
            tone_value=tone_val,
            reading_mark=mark,
            raw=raw,
        )

    slug = dialect_info.slug if dialect_info is not None else "meixian"

    # IPA palatal glide `j` before vowels/syllabic nasals -> standard zero-onset `i-`
    core = work
    if not explicit_glottal and core.startswith("j") and len(core) > 1:
        after_j = core[1:]
        if any(ch in _IPA_VOWEL_ATOMS for ch in after_j) or after_j in ("m", "n", "ŋ"):
            core = after_j if after_j.startswith("i") else ("i" + after_j)

    # Strip IPA consonant coda BEFORE onset check when remaining could be syllabic consonant
    coda = ""
    if core.endswith("ɡʔ") and len(core) > 2:
        coda = "h"
        core = core[:-2]
    else:
        for ipa_c, hpp_c in _IPA_CODA_MAP:
            if core.endswith(ipa_c) and len(core) > len(ipa_c):
                rem_c = core[: -len(ipa_c)]
                if any(ch in _IPA_VOWEL_ATOMS for ch in rem_c) or rem_c in _SC_MAP or (
                    len(rem_c) >= 2 and rem_c[-1] in ("m", "n", "ŋ", "v", "ʋ")
                ):
                    coda = hpp_c
                    core = rem_c
                    break

    # Standalone syllabic consonant with coda (e.g. `ŋʔ7`, `nʔ8`, `ʋʔ8`)
    if core in _SC_MAP and (core != "l" or has_syllabic_mark):
        nuc = _SC_MAP[core]
        tone, tone_val = _resolve_tone_pair(
            tone_str,
            coda in CHECKED_CODAS,
            dialect_info,
            force_tone_value=force_val,
            allow_dialect_tone_value=True,
        )
        return Syllable(
            onset="",
            medial="",
            nucleus=nuc,
            coda=coda,
            nasalized=nasalized,
            tone=tone,
            tone_value=tone_val,
            reading_mark=mark,
            raw=raw,
        )

    # Parse IPA onset ONLY if remaining string contains a vowel or syllabic consonant (`m/n/ŋ/v/ʋ`)
    onset = "'" if explicit_glottal else ""
    rest = core
    if not explicit_glottal:
        for ipa_pre, hpp_on in _IPA_ONSETS:
            if core.startswith(ipa_pre) and len(core) > len(ipa_pre):
                rem = core[len(ipa_pre) :]
                if any(ch in _IPA_VOWEL_ATOMS for ch in rem) or rem in ("m", "n", "ŋ", "v", "ʋ"):
                    onset = hpp_on
                    rest = rem
                    break

    # If dialect folds palatal nasal `ȵ/ɲ` into `ng` (all 10 core dialects do)
    if onset == "nj" and slug in (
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
    ):
        onset = "ng"

    # Syllabic consonant after an onset (e.g. `lʋ̩2`, `hʋʔ8`, `hmʔ7`)
    if rest in ("m", "n", "ŋ", "v", "ʋ"):
        nuc = _SC_MAP[rest]
        tone, tone_val = _resolve_tone_pair(
            tone_str,
            coda in CHECKED_CODAS,
            dialect_info,
            force_tone_value=force_val,
            allow_dialect_tone_value=True,
        )
        return Syllable(
            onset=onset,
            medial="",
            nucleus=nuc,
            coda=coda,
            nasalized=nasalized,
            tone=tone,
            tone_value=tone_val,
            reading_mark=mark,
            raw=raw,
        )

    vcluster = _map_ipa_vowels(rest, onset=onset, coda=coda, dialect_slug=slug)
    if not vcluster:
        raise ValueError(f"Could not parse vowel nucleus from IPA {raw!r}")

    medial, nucleus, vowel_coda = _split_vowel_cluster(vcluster, has_consonant_coda=bool(coda))
    final_coda = coda or vowel_coda
    tone, tone_val = _resolve_tone_pair(
        tone_str,
        final_coda in CHECKED_CODAS,
        dialect_info,
        force_tone_value=force_val,
        allow_dialect_tone_value=True,
    )
    return Syllable(
        onset=onset,
        medial=medial,
        nucleus=nucleus,
        coda=final_coda,
        nasalized=nasalized,
        tone=tone,
        tone_value=tone_val,
        reading_mark=mark,
        raw=raw,
    )


def parse_syllable(
    text: str,
    scheme: str = "hpp",
    dialect: str = DEFAULT_DIALECT,
) -> Syllable:
    """Parse a single Hakka syllable from `scheme` into a canonical `Syllable`."""
    canon_scheme = normalize_scheme(scheme)
    dialect_info = get_dialect(dialect) if dialect else None

    if canon_scheme == "hpp":
        return _parse_hpp(text, dialect_info)
    if canon_scheme == "hpp_diacritic":
        return _parse_hpp_diacritic(text, dialect_info)
    if canon_scheme in ("ipa", "ipa_value", "ipa_chao"):
        return _parse_ipa(text, dialect_info, force_tone_value=(canon_scheme != "ipa"))
    if canon_scheme == "gd":
        return _parse_gd(text, dialect_info)
    if canon_scheme in ("hkilang", "hkilang_numeric"):
        return _parse_hkilang(text, dialect_info)
    raise ValueError(f"Unsupported scheme for parsing: {scheme!r}")


def parse_syllables(
    text: str,
    scheme: str = "hpp",
    dialect: str = DEFAULT_DIALECT,
) -> list[Syllable]:
    """Parse a whitespace-separated sequence of syllables into `list[Syllable]`."""
    tokens = [tok for tok in re.split(r"[\s\-]+", text.strip()) if tok]
    return [parse_syllable(tok, scheme=scheme, dialect=dialect) for tok in tokens]
