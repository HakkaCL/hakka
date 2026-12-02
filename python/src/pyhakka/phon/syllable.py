"""Canonical intermediate representation (IR) for a Hakka syllable."""

from __future__ import annotations

from dataclasses import dataclass, replace

CHECKED_CODAS = frozenset({"b", "d", "g", "h"})
NASAL_CODAS = frozenset({"m", "n", "ng"})
SYLLABIC_CONSONANTS = frozenset({"m", "n", "ng", "v"})

# Canonical ordered onsets (longest first for greedy matching)
HPS_EXT_ONSETS: tuple[str, ...] = (
    "zh",
    "ch",
    "sh",
    "rh",
    "ng",
    "nj",
    "bb",
    "dd",
    "gg",
    "gh",
    "zz",
    "jj",
    "hh",
    "sl",
    "th",
    "b",
    "p",
    "m",
    "f",
    "v",
    "d",
    "t",
    "n",
    "l",
    "r",
    "g",
    "k",
    "h",
    "z",
    "c",
    "s",
    "j",
    "q",
    "x",
    "'",
)

HPS_EXT_ONSET_SET = frozenset(HPS_EXT_ONSETS)

# Canonical ordered nuclei (longest first)
HPS_EXT_NUCLEI: tuple[str, ...] = (
    "ii",
    "ee",
    "ae",
    "oo",
    "oe",
    "er",
    "a",
    "e",
    "i",
    "o",
    "u",
    "y",
)

HPS_EXT_CODAS: tuple[str, ...] = (
    "ng",
    "m",
    "n",
    "b",
    "d",
    "g",
    "h",
    "i",
    "u",
)


@dataclass(frozen=True)
class Syllable:
    """Structured phonological representation of a Hakka syllable.

    Fields use canonical H++ ASCII segments:
      - `onset`: initial consonant (`""` for zero onset, `"'"` for explicit glottal onset `[ʔ-]`)
      - `medial`: glide (`""`, `"i"`, `"u"`, `"y"`)
      - `nucleus`: main vowel (`a/e/ee/ae/i/ii/o/oo/u/y/oe/er`) or syllabic consonant (`m/n/ng/v`)
      - `coda`: ending (`""`, `"i"`, `"u"`, `"m"`, `"n"`, `"ng"`, `"b"`, `"d"`, `"g"`, `"h"`)
      - `nasalized`: True if the vowel is nasalized (`-nn` in H++, `̃` in IPA)
      - `tone`: canonical 4-tone × yin/yang class (`"1"`..`"8"`, `"0"` neutral, or `""`)
      - `tone_value`: optional 5-level Chao tone contour (e.g. `"44"`, `"45"`, `"31"`, `"1"`)
      - `reading_mark`: optional literary/colloquial mark (`-`, `=`, `+`, `*`, `@`, `?`)
      - `raw`: original input token before parsing
    """

    onset: str
    medial: str
    nucleus: str
    coda: str = ""
    nasalized: bool = False
    tone: str = ""
    tone_value: str = ""
    reading_mark: str = ""
    raw: str = ""

    @property
    def final(self) -> str:
        """Full rime (medial + nucleus + coda + optional `-nn`, with `-nnh` order for glottal coda)."""
        if self.nasalized:
            if self.coda == "h":
                return f"{self.medial}{self.nucleus}nnh"
            return f"{self.medial}{self.nucleus}{self.coda}nn"
        return f"{self.medial}{self.nucleus}{self.coda}"

    @property
    def base(self) -> str:
        """Segmental syllable without tone (`onset + final`)."""
        return f"{self.onset}{self.final}"

    @property
    def hpp(self) -> str:
        """Canonical H++ spelling with tone class number."""
        return f"{self.base}{self.tone}"

    @property
    def hps_ext(self) -> str:
        """Backward-compatible alias for `hpp`."""
        return self.hpp

    @property
    def is_checked(self) -> bool:
        """True if this syllable ends in a stop coda (`-b/-d/-g/-h`, 入聲韻)."""
        return self.coda in CHECKED_CODAS

    @property
    def is_nasal_coda(self) -> bool:
        """True if this syllable ends in a nasal coda (`-m/-n/-ng`, 陽聲韻)."""
        return self.coda in NASAL_CODAS

    @property
    def is_syllabic_consonant(self) -> bool:
        """True if the rime is a standalone syllabic consonant (`m`, `n`, `ng`, `v`)."""
        return (
            self.onset == ""
            and self.medial == ""
            and self.coda == ""
            and self.nucleus in SYLLABIC_CONSONANTS
        )

    def with_tone(self, tone: str, tone_value: str | None = None) -> Syllable:
        return replace(
            self,
            tone=tone,
            tone_value=self.tone_value if tone_value is None else tone_value,
        )

    def with_tone_value(self, tone_value: str, tone: str | None = None) -> Syllable:
        return replace(
            self,
            tone=self.tone if tone is None else tone,
            tone_value=tone_value,
        )

    def with_onset(self, onset: str) -> Syllable:
        return replace(self, onset=onset)

    def __str__(self) -> str:
        return self.hpp
