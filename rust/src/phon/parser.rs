//! Parsers converting Hakka transcriptions in multiple schemes into [`Syllable`].

use super::unicode::decompose;
use crate::dialects::{get_dialect, DialectInfo};
use crate::error::HakkaError;
use crate::phon::schemes::{
    chao_to_digits, from_superscript_digits, get_phon_profile, normalize_scheme, tone_6_to_8,
    DEFAULT_HPP_DIACRITICS,
};
use crate::phon::syllable::{is_checked_coda, Syllable, HPP_ONSETS, SYLLABIC_CONSONANTS};

/// Marks that may trail a syllable to indicate literary/colloquial reading.
pub const READING_MARKS: &str = "-=+*@?";

const VALID_NUCLEI: &[&str] = &[
    "a", "e", "ee", "ae", "i", "ii", "o", "oo", "u", "y", "oe", "er",
];

const DIPHTHONG_NUCLEI: &[&str] = &["ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o"];

const MEDIAL_NUCLEI: &[&str] = &[
    "ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o", "i", "u", "y",
];

const VALID_MEDIALS: &[&str] = &["i", "u", "y"];

const IPA_VOWEL_ATOMS: &str = "aeioɔɛæəɤʌɜɘɚɑɐᴀᴇɪɒʊɯuyʉøœɵɿʅɨʮʯ";

const IPA_ONSETS: &[(&str, &str)] = &[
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
];

const IPA_CODAS: &[(&str, &str)] = &[
    ("ŋ", "ng"),
    ("m", "m"),
    ("n", "n"),
    ("p", "b"),
    ("t", "d"),
    ("k", "g"),
    ("ʔ", "h"),
    ("ˀ", "h"),
];

fn is_chao_tone_letter(ch: char) -> bool {
    matches!(ch, '˩' | '˨' | '˧' | '˦' | '˥')
}

fn is_ipa_vowel_atom(ch: char) -> bool {
    IPA_VOWEL_ATOMS.contains(ch)
}

fn sc_nucleus(segment: &str) -> Option<&'static str> {
    match segment {
        "m" => Some("m"),
        "n" => Some("n"),
        "ŋ" => Some("ng"),
        "ȵ" | "ɲ" => Some("nj"),
        "v" | "ʋ" => Some("v"),
        "l" => Some("l"),
        _ => None,
    }
}

fn split_trailing_tone(text: &str, allow_letter_suffix: bool) -> (&str, &str) {
    let after_digits = text.trim_end_matches(|ch: char| ch.is_ascii_digit());
    if let Some(before_star) = after_digits.strip_suffix('*') {
        let body = before_star.trim_end_matches(|ch: char| ch.is_ascii_digit());
        if body.len() < before_star.len() {
            return (&text[..body.len()], &text[body.len()..]);
        }
    }
    if after_digits.len() < text.len() {
        return (&text[..after_digits.len()], &text[after_digits.len()..]);
    }
    if allow_letter_suffix {
        if let Some(prefix) = text.strip_suffix(['a', 'b', 'c']) {
            let body = prefix.trim_end_matches(|ch: char| ch.is_ascii_digit());
            if body.len() < prefix.len() {
                return (&text[..body.len()], &text[body.len()..]);
            }
        }
    }
    let body = text.trim_end_matches(|ch: char| is_chao_tone_letter(ch));
    if body.len() < text.len() {
        return (&text[..body.len()], &text[body.len()..]);
    }
    (text, "")
}

fn split_reading_marks(text: &str) -> (&str, &str) {
    let mut end = text.len();
    while end > 0 {
        let slice = &text[..end];
        let Some(last) = slice.chars().next_back() else {
            break;
        };
        if !READING_MARKS.contains(last) {
            break;
        }
        let prev_end = end - last.len_utf8();
        let prev = text[..prev_end].chars().next_back();
        if last == '*' && prev.is_some_and(|ch| ch.is_ascii_digit()) {
            break;
        }
        end = prev_end;
    }
    (&text[..end], &text[end..])
}

fn split_last_diacritic(text: &str) -> (&str, &str) {
    if let Some(last) = text.chars().last() {
        if matches!(last, 'ˊ' | 'ˇ' | 'ˋ' | '+' | '^') {
            let end = text.len() - last.len_utf8();
            return (&text[..end], &text[end..]);
        }
    }
    (text, "")
}

fn split_vowel_cluster(
    vpart: &str,
    has_consonant_coda: bool,
) -> Result<(String, String, String), HakkaError> {
    if vpart.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty vowel cluster in syllable".to_string(),
        ));
    }

    if VALID_NUCLEI.contains(&vpart) {
        return Ok((String::new(), vpart.to_string(), String::new()));
    }

    if !has_consonant_coda {
        for &nucleus in DIPHTHONG_NUCLEI {
            if let Some(remaining) = vpart.strip_prefix(nucleus) {
                if remaining == "i" || remaining == "u" {
                    return Ok((String::new(), (*nucleus).to_string(), remaining.to_string()));
                }
            }
        }
    }

    for &medial in VALID_MEDIALS {
        if let Some(rest) = vpart.strip_prefix(medial) {
            if rest.is_empty() {
                continue;
            }
            if VALID_NUCLEI.contains(&rest) {
                return Ok(((*medial).to_string(), rest.to_string(), String::new()));
            }
            if !has_consonant_coda {
                for &nucleus in MEDIAL_NUCLEI {
                    if let Some(remaining) = rest.strip_prefix(nucleus) {
                        if remaining == "i" || remaining == "u" {
                            return Ok((
                                (*medial).to_string(),
                                (*nucleus).to_string(),
                                remaining.to_string(),
                            ));
                        }
                    }
                }
            }
        }
    }

    if !has_consonant_coda && vpart.chars().count() >= 2 {
        if let Some(last) = vpart.chars().last() {
            if last == 'i' || last == 'u' {
                let split = vpart.len() - last.len_utf8();
                return Ok((
                    String::new(),
                    vpart[..split].to_string(),
                    vpart[split..].to_string(),
                ));
            }
        }
    }

    Ok((String::new(), vpart.to_string(), String::new()))
}

/// Parse a tone-stripped H++ base into `(onset, medial, nucleus, coda, nasalized)`.
fn parse_hpp_base(base: &str) -> Result<(String, String, String, String, bool), HakkaError> {
    if base.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty syllable base".to_string(),
        ));
    }

    if SYLLABIC_CONSONANTS.contains(&base) {
        return Ok((
            String::new(),
            String::new(),
            base.to_string(),
            String::new(),
            false,
        ));
    }
    if let Some(stem) = base.strip_suffix('h') {
        if SYLLABIC_CONSONANTS.contains(&stem) {
            return Ok((
                String::new(),
                String::new(),
                stem.to_string(),
                "h".to_string(),
                false,
            ));
        }
    }

    let mut work = base;
    let mut onset = "";

    for &candidate in HPP_ONSETS {
        if let Some(remaining) = work.strip_prefix(candidate) {
            if !remaining.is_empty() && remaining != "h" {
                onset = candidate;
                work = remaining;
                break;
            }
        }
    }

    let mut coda = "";
    if work.chars().count() > 1 {
        if let Some(stem) = work.strip_suffix('h') {
            coda = "h";
            work = stem;
        }
    }

    let mut nasalized = false;
    if work.chars().count() > 2 {
        if let Some(stem) = work.strip_suffix("nn") {
            nasalized = true;
            work = stem;
        }
    }

    if SYLLABIC_CONSONANTS.contains(&work) {
        return Ok((
            onset.to_string(),
            String::new(),
            work.to_string(),
            coda.to_string(),
            nasalized,
        ));
    }

    if coda.is_empty() {
        for candidate in ["ng", "m", "n", "b", "d", "g"] {
            if let Some(stem) = work.strip_suffix(candidate) {
                if !stem.is_empty() {
                    coda = candidate;
                    work = stem;
                    break;
                }
            }
        }
    }

    let (medial, nucleus, vowel_coda) = split_vowel_cluster(work, !coda.is_empty())?;
    let final_coda = if coda.is_empty() {
        vowel_coda
    } else {
        coda.to_string()
    };

    Ok((onset.to_string(), medial, nucleus, final_coda, nasalized))
}

fn resolve_tone_pair(
    raw_tone: &str,
    is_checked: bool,
    dialect: Option<&DialectInfo>,
    force_tone_value: bool,
) -> (String, String) {
    if raw_tone.is_empty() {
        return (String::new(), String::new());
    }

    if let Some((base_tone, target_tone)) = raw_tone.split_once('*') {
        let lookup_tone = if target_tone.is_empty() {
            base_tone
        } else {
            target_tone
        };
        let (_, tone_value) = resolve_tone_pair(lookup_tone, is_checked, dialect, false);
        return (raw_tone.to_string(), tone_value);
    }

    let is_digits = raw_tone.bytes().all(|b| b.is_ascii_digit());
    let is_zero_prefixed_class = raw_tone.len() >= 2 && raw_tone.starts_with('0') && is_digits;
    let has_tone = dialect.is_some_and(|info| info.tone(raw_tone).is_some());
    let is_known_class = !force_tone_value && has_tone;
    let is_plain_multi = is_digits && raw_tone.len() >= 2 && !is_zero_prefixed_class;
    let is_value = force_tone_value || (is_plain_multi && !is_known_class);

    if is_value {
        let tone_value = raw_tone.to_string();
        let mut tone_class = String::new();
        if let Some(info) = dialect {
            let matches: Vec<&str> = info
                .tones
                .iter()
                .filter(|spec| spec.value == raw_tone)
                .map(|spec| spec.tone_class.as_str())
                .collect();
            if matches.len() == 1 {
                tone_class = matches[0].to_string();
            } else if matches.len() > 1 {
                let checked: Vec<&str> = matches
                    .iter()
                    .copied()
                    .filter(|class| *class == "7" || *class == "8")
                    .collect();
                let open: Vec<&str> = matches
                    .iter()
                    .copied()
                    .filter(|class| *class != "7" && *class != "8")
                    .collect();
                let chosen = if is_checked && !checked.is_empty() {
                    checked[0]
                } else if !is_checked && !open.is_empty() {
                    open[0]
                } else {
                    matches[0]
                };
                tone_class = chosen.to_string();
            }
        }
        return (tone_class, tone_value);
    }

    let tone_class = raw_tone.to_string();
    let tone_value = dialect
        .map(|info| info.tone_value_for(raw_tone).to_string())
        .unwrap_or_default();
    (tone_class, tone_value)
}

fn parse_hpp(token: &str, dialect: Option<&DialectInfo>) -> Result<Syllable, HakkaError> {
    let raw = token.trim();
    if raw.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty syllable token".to_string(),
        ));
    }

    let (unmarked, mark) = split_reading_marks(raw);
    let work = from_superscript_digits(unmarked);
    let (body, raw_tone) = split_trailing_tone(&work, false);

    let mut tone_str = raw_tone.to_string();
    let mut force_value = false;
    if tone_str.chars().any(is_chao_tone_letter) {
        tone_str = chao_to_digits(&tone_str);
        force_value = true;
    }

    let base = body.to_lowercase();
    let (onset, medial, nucleus, coda, nasalized) = parse_hpp_base(&base)?;
    let (tone, tone_value) =
        resolve_tone_pair(&tone_str, is_checked_coda(&coda), dialect, force_value);

    Ok(Syllable {
        onset,
        medial,
        nucleus,
        coda,
        nasalized,
        tone,
        tone_value,
        reading_mark: mark.to_string(),
        raw: raw.to_string(),
    })
}

fn parse_hpp_diacritic(token: &str, dialect: Option<&DialectInfo>) -> Result<Syllable, HakkaError> {
    let raw = token.trim();
    if raw.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty syllable token".to_string(),
        ));
    }

    let (body, diacritic) = split_last_diacritic(raw);
    let base = body.to_lowercase();
    let (onset, medial, nucleus, coda, nasalized) = parse_hpp_base(&base)?;
    let checked = is_checked_coda(&coda);

    let slug = dialect.map(|info| info.slug.as_str()).unwrap_or("meixian");
    let profile = get_phon_profile(slug);
    let diacritics = profile.hpp_diacritics.unwrap_or(DEFAULT_HPP_DIACRITICS);

    let candidates: Vec<&str> = diacritics
        .iter()
        .filter(|entry| entry.1 == diacritic)
        .map(|entry| entry.0)
        .collect();

    let mut tone = String::new();
    if !candidates.is_empty() {
        let checked_candidates: Vec<&str> = candidates
            .iter()
            .copied()
            .filter(|class| *class == "7" || *class == "8")
            .collect();
        let open_candidates: Vec<&str> = candidates
            .iter()
            .copied()
            .filter(|class| *class != "7" && *class != "8")
            .collect();
        let chosen = if checked && !checked_candidates.is_empty() {
            checked_candidates[0]
        } else if !checked && !open_candidates.is_empty() {
            open_candidates[0]
        } else {
            candidates[0]
        };
        tone = chosen.to_string();
    }

    let tone_value = if tone.is_empty() {
        String::new()
    } else {
        dialect
            .map(|info| info.tone_value_for(&tone).to_string())
            .unwrap_or_default()
    };

    Ok(Syllable {
        onset,
        medial,
        nucleus,
        coda,
        nasalized,
        tone,
        tone_value,
        reading_mark: String::new(),
        raw: raw.to_string(),
    })
}

fn parse_gd(token: &str, dialect: Option<&DialectInfo>) -> Result<Syllable, HakkaError> {
    let raw = token.trim();
    if raw.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty syllable token".to_string(),
        ));
    }

    let work = from_superscript_digits(raw);
    let (body, raw_tone) = split_trailing_tone(&work, false);
    let tone6 = raw_tone.to_string();
    let base = body.to_lowercase();

    if base == "m" || base == "n" || base == "ng" {
        let tone = tone_6_to_8(&tone6).to_string();
        let tone_value = dialect
            .map(|info| info.tone_value_for(&tone).to_string())
            .unwrap_or_default();
        return Ok(Syllable {
            onset: String::new(),
            medial: String::new(),
            nucleus: base,
            coda: String::new(),
            nasalized: false,
            tone,
            tone_value,
            reading_mark: String::new(),
            raw: raw.to_string(),
        });
    }

    let has_circumflex = base.contains('ê');
    let clean = base.replace('ê', "e");
    let gd_onsets: &[&str] = &[
        "ng", "b", "p", "m", "f", "v", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x", "z", "c",
        "s", "y",
    ];

    let mut onset = "";
    for &candidate in gd_onsets {
        if let Some(rest) = clean.strip_prefix(candidate) {
            if !rest.is_empty() {
                onset = candidate;
                break;
            }
        }
    }

    let mut rest = if onset.is_empty() {
        clean.clone()
    } else {
        clean[onset.len()..].to_string()
    };

    if onset == "y" {
        onset = "";
        if !rest.starts_with('i') {
            rest.insert(0, 'i');
        }
    } else if matches!(onset, "j" | "q" | "x") {
        onset = match onset {
            "j" => "z",
            "q" => "c",
            _ => "s",
        };
    } else if matches!(onset, "z" | "c" | "s") {
        if rest == "i" {
            rest = "ii".to_string();
        } else if !has_circumflex && matches!(rest.as_str(), "em" | "en" | "eb" | "ed") {
            let tail: String = rest.chars().skip(1).collect();
            rest = format!("ii{}", tail);
        }
    }

    if rest.chars().count() > 1 {
        if let Some(last) = rest.chars().last() {
            if matches!(last, 'p' | 't' | 'k') {
                let mapped = match last {
                    'p' => 'b',
                    't' => 'd',
                    _ => 'g',
                };
                let mut chars: Vec<char> = rest.chars().collect();
                chars.pop();
                chars.push(mapped);
                rest = chars.into_iter().collect();
            }
        }
    }

    let combined = format!("{}{}", onset, rest);
    let (full_onset, medial, nucleus, coda, nasalized) = parse_hpp_base(&combined)?;
    let tone = tone_6_to_8(&tone6).to_string();
    let tone_value = dialect
        .map(|info| info.tone_value_for(&tone).to_string())
        .unwrap_or_default();

    Ok(Syllable {
        onset: full_onset,
        medial,
        nucleus,
        coda,
        nasalized,
        tone,
        tone_value,
        reading_mark: String::new(),
        raw: raw.to_string(),
    })
}

fn decompose_hkilang_char(ch: char) -> Option<(char, char)> {
    let pair = match ch {
        '\u{00E0}' => ('a', '\u{0300}'),
        '\u{00E1}' => ('a', '\u{0301}'),
        '\u{0101}' => ('a', '\u{0304}'),
        '\u{0103}' => ('a', '\u{0306}'),
        '\u{01CE}' => ('a', '\u{030C}'),
        '\u{00E8}' => ('e', '\u{0300}'),
        '\u{00E9}' => ('e', '\u{0301}'),
        '\u{0113}' => ('e', '\u{0304}'),
        '\u{0115}' => ('e', '\u{0306}'),
        '\u{011B}' => ('e', '\u{030C}'),
        '\u{00EC}' => ('i', '\u{0300}'),
        '\u{00ED}' => ('i', '\u{0301}'),
        '\u{012B}' => ('i', '\u{0304}'),
        '\u{012D}' => ('i', '\u{0306}'),
        '\u{01D0}' => ('i', '\u{030C}'),
        '\u{00F2}' => ('o', '\u{0300}'),
        '\u{00F3}' => ('o', '\u{0301}'),
        '\u{014D}' => ('o', '\u{0304}'),
        '\u{014F}' => ('o', '\u{0306}'),
        '\u{01D2}' => ('o', '\u{030C}'),
        '\u{00F9}' => ('u', '\u{0300}'),
        '\u{00FA}' => ('u', '\u{0301}'),
        '\u{016B}' => ('u', '\u{0304}'),
        '\u{016D}' => ('u', '\u{0306}'),
        '\u{01D4}' => ('u', '\u{030C}'),
        '\u{1E3F}' => ('m', '\u{0301}'),
        '\u{0144}' => ('n', '\u{0301}'),
        '\u{01F9}' => ('n', '\u{0300}'),
        '\u{0148}' => ('n', '\u{030C}'),
        '\u{00FD}' => ('y', '\u{0301}'),
        '\u{0233}' => ('y', '\u{0304}'),
        '\u{1EF3}' => ('y', '\u{0300}'),
        _ => return None,
    };
    Some(pair)
}

fn parse_hkilang(token: &str, dialect: Option<&DialectInfo>) -> Result<Syllable, HakkaError> {
    let raw = token.trim().trim_end_matches('.');
    if raw.is_empty() {
        return Err(HakkaError::InvalidSyllable(
            "Empty syllable token".to_string(),
        ));
    }

    let work = from_superscript_digits(raw);
    let (body, raw_tone) = split_trailing_tone(&work, false);
    let mut tone6 = raw_tone.to_string();

    let mut base = String::new();
    let mut diac_mark: Option<char> = None;
    for ch in body.to_lowercase().chars() {
        if matches!(
            ch,
            '\u{0300}' | '\u{0301}' | '\u{0304}' | '\u{0306}' | '\u{030C}'
        ) {
            if diac_mark.is_none() {
                diac_mark = Some(ch);
            }
            continue;
        }
        if let Some((b, m)) = decompose_hkilang_char(ch) {
            base.push(b);
            if diac_mark.is_none() {
                diac_mark = Some(m);
            }
        } else {
            base.push(ch);
        }
    }

    if tone6.is_empty() {
        if let Some(mark) = diac_mark {
            let is_entering =
                base.chars().count() > 1 && matches!(base.chars().last(), Some('p' | 't' | 'k'));
            tone6 = match mark {
                '\u{0301}' => "1",
                '\u{0304}' => "2",
                '\u{0306}' | '\u{030C}' => {
                    if is_entering {
                        "5"
                    } else {
                        "3"
                    }
                }
                '\u{0300}' => {
                    if is_entering {
                        "6"
                    } else {
                        "4"
                    }
                }
                _ => "",
            }
            .to_string();
        }
    }

    if base.chars().count() > 1 {
        if let Some(last) = base.chars().last() {
            if matches!(last, 'p' | 't' | 'k') {
                let mapped = match last {
                    'p' => 'b',
                    't' => 'd',
                    _ => 'g',
                };
                let mut chars: Vec<char> = base.chars().collect();
                chars.pop();
                chars.push(mapped);
                base = chars.into_iter().collect();
            }
        }
    }

    if base == "iu" {
        base = "'iu".to_string();
    } else if base.starts_with('y') && base.chars().count() > 1 {
        let rest = &base[1..];
        base = if rest.starts_with('i') {
            rest.to_string()
        } else {
            format!("i{}", rest)
        };
    }

    let (onset, medial, nucleus, coda, nasalized) = parse_hpp_base(&base)?;
    let tone = tone_6_to_8(&tone6).to_string();
    let tone_value = dialect
        .map(|info| info.tone_value_for(&tone).to_string())
        .unwrap_or_default();

    Ok(Syllable {
        onset,
        medial,
        nucleus,
        coda,
        nasalized,
        tone,
        tone_value,
        reading_mark: String::new(),
        raw: raw.to_string(),
    })
}

fn map_ipa_vowels(vseq: &str, onset: &str, coda: &str, dialect_slug: &str) -> String {
    let profile = get_phon_profile(dialect_slug);

    let mut vseq = vseq.to_string();
    if vseq.contains("əɯ") {
        vseq = vseq.replace("iəɯ", "iu").replace("əɯ", "eu");
    }
    if vseq.contains("ɐɯ") {
        vseq = vseq.replace("ɐɯ", "eu");
    }
    if vseq.contains("ɑɔ") {
        vseq = vseq.replace("ɑɔ", "au");
    }

    if profile.ung_as_ong && (coda == "ng" || coda == "g") {
        match vseq.as_str() {
            "o" => return "u".to_string(),
            "io" => return "iu".to_string(),
            "ɔ" => return "o".to_string(),
            "iɔ" => return "io".to_string(),
            "uɔ" => return "uo".to_string(),
            _ => {}
        }
    }

    if profile.ii_closed_as_schwa
        && vseq == "ə"
        && matches!(onset, "z" | "c" | "s")
        && matches!(coda, "m" | "n" | "b" | "d")
    {
        return "ii".to_string();
    }

    let mut out = String::new();
    for ch in vseq.chars() {
        match ch {
            'ɿ' | 'ʅ' | 'ɨ' | 'ʮ' | 'ʯ' => out.push_str("ii"),
            'æ' => out.push_str(if profile.ee_ipa == "æ" { "ee" } else { "ae" }),
            'ɛ' => out.push_str(if profile.ee_ipa == "ɛ" { "ee" } else { "e" }),
            'ɔ' => out.push_str(if profile.o_oo_contrast { "oo" } else { "o" }),
            'ə' | 'ɤ' | 'ʌ' | 'ɜ' | 'ɘ' | 'ɚ' => out.push_str("er"),
            'ɑ' | 'ɐ' | 'ᴀ' | 'a' => out.push('a'),
            'ɪ' | 'i' => out.push('i'),
            'ᴇ' | 'e' => out.push('e'),
            'ɒ' | 'o' => out.push('o'),
            'ʊ' | 'ɯ' | 'u' => out.push('u'),
            'y' | 'ʉ' => out.push('y'),
            'ø' | 'œ' | 'ɵ' => out.push_str("oe"),
            _ => {}
        }
    }
    out
}

fn parse_ipa(
    token: &str,
    dialect: Option<&DialectInfo>,
    force_tone_value: bool,
) -> Result<Syllable, HakkaError> {
    let raw = token.trim();
    if raw.is_empty() {
        return Err(HakkaError::InvalidSyllable("Empty IPA token".to_string()));
    }

    let mut work = raw
        .trim_matches(|ch: char| matches!(ch, '[' | ']' | '/' | ' '))
        .to_string();
    work = work.replace('`', "");

    let (unmarked, mark) = split_reading_marks(&work);
    let unmarked = unmarked.to_string();
    let mark = mark.to_string();

    let had_superscript = unmarked.chars().any(|ch| {
        matches!(
            ch,
            '⁰' | '¹' | '²' | '³' | '⁴' | '⁵' | '⁶' | '⁷' | '⁸' | '⁹'
        )
    });
    work = from_superscript_digits(&unmarked);

    let (body, raw_tone) = split_trailing_tone(&work, true);
    let mut tone_str = raw_tone.to_string();
    let mut force_value = force_tone_value || had_superscript;
    if tone_str.chars().any(is_chao_tone_letter) {
        tone_str = chao_to_digits(&tone_str);
        force_value = true;
    }

    work = decompose(body).replace("c\u{327}", "ç");

    let nasalized = work.contains('\u{303}') || work.contains('ⁿ');
    work = work.replace(['\u{303}', 'ⁿ'], "");

    work = work.replace(['‘', 'ʻ', '’'], "'");
    work = work.replace('\u{361}', "");
    work = work.replace('\u{32f}', "");
    work = work.replace('\u{31c}', "");
    work = work.replace('\u{30a}', "");
    work = work.replace('\u{307}', "");
    work = work.replace('\u{304}', "");
    work = work.replace(['ː', 'ˑ', '\u{31a}'], "");
    work = work.replace('ᵘ', "u").replace(['ᶠ', 'ᵗ'], "");

    let has_syllabic_mark = work.contains('\u{329}') || work.contains('\u{30d}');
    work = work.replace(['\u{329}', '\u{30d}'], "");

    if work.is_empty() {
        return Err(HakkaError::InvalidSyllable(format!(
            "IPA token '{}' has no segmental content",
            raw
        )));
    }

    let mut explicit_glottal = false;
    if let Some(after) = work.strip_prefix('ʔ') {
        if !after.is_empty() {
            if matches!(after, "m" | "n" | "ŋ" | "ȵ" | "ɲ" | "v" | "ʋ") {
                work = after.to_string();
            } else {
                explicit_glottal = true;
                work = after.to_string();
            }
        }
    }

    if let Some(nucleus) = sc_nucleus(&work) {
        if work != "l" || has_syllabic_mark {
            let (tone, tone_value) = resolve_tone_pair(&tone_str, false, dialect, force_value);
            return Ok(Syllable {
                onset: String::new(),
                medial: String::new(),
                nucleus: nucleus.to_string(),
                coda: String::new(),
                nasalized,
                tone,
                tone_value,
                reading_mark: mark.to_string(),
                raw: raw.to_string(),
            });
        }
    }

    let slug = dialect.map(|info| info.slug.as_str()).unwrap_or("meixian");

    let mut core = work.clone();
    if !explicit_glottal && core.starts_with('j') && core.chars().count() > 1 {
        let after = &core[1..];
        if after.chars().any(is_ipa_vowel_atom) || matches!(after, "m" | "n" | "ŋ") {
            core = if after.starts_with('i') {
                after.to_string()
            } else {
                format!("i{}", after)
            };
        }
    }

    let mut coda = String::new();
    if core.ends_with("ɡʔ") && core.chars().count() > 2 {
        coda = "h".to_string();
        let cut = core.len() - "ɡʔ".len();
        core.truncate(cut);
    } else {
        for &(ipa_coda, hpp_coda) in IPA_CODAS {
            let matched = if let Some(remaining) = core.strip_suffix(ipa_coda) {
                let has_vowel = remaining.chars().any(is_ipa_vowel_atom);
                let is_sc = sc_nucleus(remaining).is_some();
                let nasal_after_coda = remaining.chars().count() >= 2
                    && matches!(
                        remaining.chars().last(),
                        Some('m') | Some('n') | Some('ŋ') | Some('v') | Some('ʋ')
                    );
                if !remaining.is_empty() && (has_vowel || is_sc || nasal_after_coda) {
                    Some(remaining.to_string())
                } else {
                    None
                }
            } else {
                None
            };
            if let Some(remaining) = matched {
                coda = hpp_coda.to_string();
                core = remaining;
                break;
            }
        }
    }

    if let Some(nucleus) = sc_nucleus(&core) {
        if core != "l" || has_syllabic_mark {
            let (tone, tone_value) =
                resolve_tone_pair(&tone_str, is_checked_coda(&coda), dialect, force_value);
            return Ok(Syllable {
                onset: String::new(),
                medial: String::new(),
                nucleus: nucleus.to_string(),
                coda,
                nasalized,
                tone,
                tone_value,
                reading_mark: mark.to_string(),
                raw: raw.to_string(),
            });
        }
    }

    let mut onset = if explicit_glottal {
        "'".to_string()
    } else {
        String::new()
    };
    let mut rest = core.clone();
    if !explicit_glottal {
        for &(ipa_prefix, hpp_onset) in IPA_ONSETS {
            let matched = if let Some(remaining) = core.strip_prefix(ipa_prefix) {
                let has_vowel = remaining.chars().any(is_ipa_vowel_atom);
                let is_sc = matches!(remaining, "m" | "n" | "ŋ" | "v" | "ʋ");
                if !remaining.is_empty() && (has_vowel || is_sc) {
                    Some(remaining.to_string())
                } else {
                    None
                }
            } else {
                None
            };
            if let Some(remaining) = matched {
                onset = hpp_onset.to_string();
                rest = remaining;
                break;
            }
        }
    }

    if onset == "nj"
        && matches!(
            slug,
            "meixian"
                | "changting"
                | "xingning"
                | "wuhua"
                | "dabu-baihou"
                | "huiyang-danshui"
                | "huiyang-1987"
                | "huidong-daling"
                | "shenzhen-baoan"
                | "hongkong-newterritories"
        )
    {
        onset = "ng".to_string();
    }

    if matches!(rest.as_str(), "m" | "n" | "ŋ" | "v" | "ʋ") {
        let nucleus = sc_nucleus(&rest).unwrap_or("m");
        let (tone, tone_value) =
            resolve_tone_pair(&tone_str, is_checked_coda(&coda), dialect, force_value);
        return Ok(Syllable {
            onset,
            medial: String::new(),
            nucleus: nucleus.to_string(),
            coda,
            nasalized,
            tone,
            tone_value,
            reading_mark: mark.to_string(),
            raw: raw.to_string(),
        });
    }

    let vcluster = map_ipa_vowels(&rest, &onset, &coda, slug);
    if vcluster.is_empty() {
        return Err(HakkaError::InvalidSyllable(format!(
            "Could not parse vowel nucleus from IPA '{}'",
            raw
        )));
    }

    let (medial, nucleus, vowel_coda) = split_vowel_cluster(&vcluster, !coda.is_empty())?;
    let final_coda = if coda.is_empty() { vowel_coda } else { coda };
    let (tone, tone_value) = resolve_tone_pair(
        &tone_str,
        is_checked_coda(&final_coda),
        dialect,
        force_value,
    );

    Ok(Syllable {
        onset,
        medial,
        nucleus,
        coda: final_coda,
        nasalized,
        tone,
        tone_value,
        reading_mark: mark.to_string(),
        raw: raw.to_string(),
    })
}

/// Parse a single Hakka syllable from `scheme` into a canonical [`Syllable`].
///
/// `dialect` accepts a slug, Chinese name, or alias. Pass `""` to parse without
/// dialect-specific tone values.
pub fn parse_syllable(text: &str, scheme: &str, dialect: &str) -> Result<Syllable, HakkaError> {
    let canonical = normalize_scheme(scheme)?;
    let dialect_info = if dialect.is_empty() {
        None
    } else {
        Some(get_dialect(dialect)?)
    };

    match canonical {
        "hpp" => parse_hpp(text, dialect_info),
        "hpp_diacritic" => parse_hpp_diacritic(text, dialect_info),
        "ipa" => parse_ipa(text, dialect_info, false),
        "ipa_value" | "ipa_chao" => parse_ipa(text, dialect_info, true),
        "gd" => parse_gd(text, dialect_info),
        "hkilang" | "hkilang_numeric" => parse_hkilang(text, dialect_info),
        _ => Err(HakkaError::InvalidSyllable(format!(
            "Unsupported scheme for parsing: '{}'",
            scheme
        ))),
    }
}

/// Parse a whitespace- or hyphen-separated sequence of syllables.
pub fn parse_syllables(
    text: &str,
    scheme: &str,
    dialect: &str,
) -> Result<Vec<Syllable>, HakkaError> {
    let mut out = Vec::new();
    for token in text
        .split(|ch: char| ch.is_whitespace() || ch == '-')
        .filter(|token| !token.is_empty())
    {
        out.push(parse_syllable(token, scheme, dialect)?);
    }
    Ok(out)
}
