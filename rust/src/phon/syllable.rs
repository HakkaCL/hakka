//! Canonical intermediate representation (IR) for a Hakka syllable.

use std::fmt;

/// Stop codas that make a syllable checked (入聲韻).
pub const CHECKED_CODAS: &[&str] = &["b", "d", "g", "h"];

/// Nasal codas (陽聲韻).
pub const NASAL_CODAS: &[&str] = &["m", "n", "ng"];

/// Syllabic consonants that may stand alone as a nucleus.
pub const SYLLABIC_CONSONANTS: &[&str] = &["m", "n", "ng", "v"];

/// Canonical H++ onsets, ordered longest-first for greedy matching.
pub const HPP_ONSETS: &[&str] = &[
    "zh", "ch", "sh", "rh", "ng", "nj", "bb", "dd", "gg", "gh", "zz", "jj", "hh", "sl", "th", "b",
    "p", "m", "f", "v", "d", "t", "n", "l", "r", "g", "k", "h", "z", "c", "s", "j", "q", "x", "'",
];

/// Canonical H++ nuclei, ordered longest-first.
pub const HPP_NUCLEI: &[&str] = &[
    "ii", "ee", "ae", "oo", "oe", "er", "a", "e", "i", "o", "u", "y",
];

/// Canonical H++ codas.
pub const HPP_CODAS: &[&str] = &["ng", "m", "n", "b", "d", "g", "h", "i", "u"];

/// Whether `coda` is a checked/stop coda.
pub fn is_checked_coda(coda: &str) -> bool {
    CHECKED_CODAS.contains(&coda)
}

/// Whether `coda` is a nasal coda.
pub fn is_nasal_coda(coda: &str) -> bool {
    NASAL_CODAS.contains(&coda)
}

/// Whether `nucleus` is a syllabic consonant.
pub fn is_syllabic_consonant_nucleus(nucleus: &str) -> bool {
    SYLLABIC_CONSONANTS.contains(&nucleus)
}

/// Whether `onset` is a canonical H++ onset.
pub fn is_hpp_onset(onset: &str) -> bool {
    HPP_ONSETS.contains(&onset)
}

/// Structured phonological representation of a Hakka syllable.
///
/// All fields use canonical H++ ASCII segments:
/// - `onset`: initial consonant (`""` for zero onset, `"'"` for explicit `[ʔ-]`)
/// - `medial`: glide (`""`, `"i"`, `"u"`, `"y"`)
/// - `nucleus`: main vowel or syllabic consonant
/// - `coda`: ending (`""`, `"i"`, `"u"`, `"m"`, `"n"`, `"ng"`, `"b"`, `"d"`, `"g"`, `"h"`)
/// - `nasalized`: whether the rime carries `-nn`
/// - `tone`: canonical tone class (`"1"`..`"8"`, `"0"`, `0`-prefixed classes like `"01"`, sandhi `"1*"`/`"1*2"`, or `""`)
/// - `tone_value`: optional five-level Chao contour
/// - `reading_mark`: optional literary/colloquial mark
/// - `raw`: original input token
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Syllable {
    pub onset: String,
    pub medial: String,
    pub nucleus: String,
    pub coda: String,
    pub nasalized: bool,
    pub tone: String,
    pub tone_value: String,
    pub reading_mark: String,
    pub raw: String,
}

impl Syllable {
    /// Build a syllable from its three core segments, with empty tone fields.
    pub fn new(
        onset: impl Into<String>,
        medial: impl Into<String>,
        nucleus: impl Into<String>,
    ) -> Self {
        Self {
            onset: onset.into(),
            medial: medial.into(),
            nucleus: nucleus.into(),
            ..Self::default()
        }
    }

    /// Full rime: medial + nucleus + coda, with `-nn` nasalization.
    ///
    /// Nasalized glottal rimes use the `-nnh` ordering.
    pub fn final_form(&self) -> String {
        if self.nasalized {
            if self.coda == "h" {
                return format!("{}{}nnh", self.medial, self.nucleus);
            }
            return format!("{}{}{}nn", self.medial, self.nucleus, self.coda);
        }
        format!("{}{}{}", self.medial, self.nucleus, self.coda)
    }

    /// Segmental syllable without tone (`onset + final`).
    pub fn base(&self) -> String {
        format!("{}{}", self.onset, self.final_form())
    }

    /// Canonical H++ spelling with tone class number (or Chao value fallback).
    pub fn hpp(&self) -> String {
        let tone = if self.tone.is_empty() {
            self.tone_value.as_str()
        } else {
            self.tone.as_str()
        };
        format!("{}{}", self.base(), tone)
    }

    /// Whether this syllable ends in a stop coda (`-b/-d/-g/-h`).
    pub fn is_checked(&self) -> bool {
        is_checked_coda(&self.coda)
    }

    /// Whether this syllable ends in a nasal coda (`-m/-n/-ng`).
    pub fn is_nasal_coda(&self) -> bool {
        is_nasal_coda(&self.coda)
    }

    /// Whether the rime is a standalone syllabic consonant (`m`, `n`, `ng`, `v`).
    pub fn is_syllabic_consonant(&self) -> bool {
        self.onset.is_empty()
            && self.medial.is_empty()
            && self.coda.is_empty()
            && is_syllabic_consonant_nucleus(&self.nucleus)
    }

    /// Return a copy with a new tone class, preserving the tone value when
    /// `tone_value` is `None`.
    pub fn with_tone(&self, tone: &str, tone_value: Option<&str>) -> Self {
        let mut next = self.clone();
        next.tone = tone.to_string();
        if let Some(value) = tone_value {
            next.tone_value = value.to_string();
        }
        next
    }

    /// Return a copy with a new tone value, preserving the tone class when
    /// `tone` is `None`.
    pub fn with_tone_value(&self, tone_value: &str, tone: Option<&str>) -> Self {
        let mut next = self.clone();
        next.tone_value = tone_value.to_string();
        if let Some(tone) = tone {
            next.tone = tone.to_string();
        }
        next
    }

    /// Return a copy with a new onset.
    pub fn with_onset(&self, onset: &str) -> Self {
        let mut next = self.clone();
        next.onset = onset.to_string();
        next
    }
}

impl fmt::Display for Syllable {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.hpp())
    }
}
