//! Formatters and bidirectional converters between Hakka phonetic schemes.

use crate::dialects::get_dialect;
use crate::error::HakkaError;
use crate::phon::parser::parse_syllables;
use crate::phon::schemes::{
    digits_to_chao, get_phon_profile, normalize_scheme, to_superscript_digits, tone_8_to_6,
    DEFAULT_HPP_DIACRITICS,
};
use crate::phon::syllable::Syllable;

fn onset_to_ipa_base(onset: &str) -> &str {
    match onset {
        "" => "",
        "b" => "p",
        "p" => "pʰ",
        "bb" => "b",
        "m" => "m",
        "f" => "f",
        "v" => "v",
        "d" => "t",
        "t" => "tʰ",
        "dd" => "d",
        "n" => "n",
        "l" => "l",
        "r" => "ʝ",
        "g" => "k",
        "k" => "kʰ",
        "gg" => "ɡ",
        "gh" => "ɣ",
        "ng" => "ŋ",
        "nj" => "ȵ",
        "h" => "h",
        "hh" => "ɦ",
        "z" => "ts",
        "c" => "tsʰ",
        "s" => "s",
        "zz" => "z",
        "j" => "tɕ",
        "q" => "tɕʰ",
        "jj" => "ʑ",
        "sl" => "ɬ",
        "th" => "θ",
        "'" => "ʔ",
        other => other,
    }
}

fn coda_to_ipa(coda: &str) -> &str {
    match coda {
        "" => "",
        "i" => "i",
        "u" => "u",
        "m" => "m",
        "n" => "n",
        "ng" => "ŋ",
        "b" => "p",
        "d" => "t",
        "g" => "k",
        "h" => "ʔ",
        other => other,
    }
}

fn syllabic_consonant_ipa(nucleus: &str) -> &'static str {
    match nucleus {
        "m" => "m̩",
        "n" => "n̩",
        "ng" => "ŋ̍",
        "v" => "v̩",
        _ => "",
    }
}

fn onset_to_ipa<'a>(onset: &'a str, dialect_slug: &str) -> &'a str {
    let profile = get_phon_profile(dialect_slug);
    if matches!(onset, "zh" | "ch" | "sh" | "rh") {
        if profile.sibilant_series == "retroflex" {
            return match onset {
                "zh" => "tʂ",
                "ch" => "tʂʰ",
                "sh" => "ʂ",
                _ => "ʐ",
            };
        }
        return match onset {
            "zh" => "tʃ",
            "ch" => "tʃʰ",
            "sh" => "ʃ",
            _ => "ʒ",
        };
    }
    if onset == "x" {
        return profile.x_ipa;
    }
    onset_to_ipa_base(onset)
}

fn format_ipa_segments(syl: &Syllable, dialect_slug: &str) -> String {
    let profile = get_phon_profile(dialect_slug);

    if syl.is_syllabic_consonant() {
        return syllabic_consonant_ipa(&syl.nucleus).to_string();
    }

    let onset_ipa = onset_to_ipa(&syl.onset, dialect_slug);

    if matches!(syl.nucleus.as_str(), "m" | "n" | "ng" | "v")
        && syl.medial.is_empty()
        && syl.coda.is_empty()
    {
        let nucleus_ipa = syllabic_consonant_ipa(&syl.nucleus);
        return format!("{}{}", onset_ipa, nucleus_ipa);
    }

    let medial_ipa = syl.medial.as_str();

    if profile.eu_ipa == "əɯ" {
        if syl.medial.is_empty() && syl.nucleus == "e" && syl.coda == "u" {
            return format!("{}əɯ", onset_ipa);
        }
        if syl.medial == "i" && syl.nucleus == "u" && syl.coda.is_empty() {
            return format!("{}iəɯ", onset_ipa);
        }
    }

    let mut nucleus_ipa =
        if profile.ung_as_ong && syl.nucleus == "u" && (syl.coda == "ng" || syl.coda == "g") {
            "o".to_string()
        } else if syl.nucleus == "ii" {
            if profile.ii_closed_as_schwa && matches!(syl.coda.as_str(), "m" | "n" | "b" | "d") {
                "ə".to_string()
            } else if matches!(syl.onset.as_str(), "zh" | "ch" | "sh" | "rh") {
                profile.ii_post_sibilant.to_string()
            } else {
                "ɿ".to_string()
            }
        } else {
            match syl.nucleus.as_str() {
                "a" => profile.a_ipa.to_string(),
                "e" => profile.e_ipa.to_string(),
                "ee" => profile.ee_ipa.to_string(),
                "ae" => "æ".to_string(),
                "o" => profile.o_ipa.to_string(),
                "oo" => "ɔ".to_string(),
                "er" => "ə".to_string(),
                "y" => "y".to_string(),
                "oe" => "œ".to_string(),
                other => other.to_string(),
            }
        };

    if syl.nasalized {
        nucleus_ipa.push('\u{303}');
    }

    let coda_ipa = coda_to_ipa(&syl.coda);
    format!("{}{}{}{}", onset_ipa, medial_ipa, nucleus_ipa, coda_ipa)
}

fn map_tone_8_to_6(tone: &str) -> String {
    if let Some((base_t, target_t)) = tone.split_once('*') {
        let mapped_base = tone_8_to_6(base_t);
        let mapped_target = if target_t.is_empty() {
            ""
        } else {
            tone_8_to_6(target_t)
        };
        return format!("{}*{}", mapped_base, mapped_target);
    }
    tone_8_to_6(tone).to_string()
}

fn format_gd(syl: &Syllable) -> String {
    let tone6 = map_tone_8_to_6(&syl.tone);
    if syl.is_syllabic_consonant() {
        return format!("{}{}", syl.nucleus, tone6);
    }

    let mut onset = syl.onset.as_str();
    let mut medial = syl.medial.as_str();
    let mut nucleus = syl.nucleus.as_str();
    let coda = syl.coda.as_str();

    if onset.is_empty() && (medial == "i" || nucleus == "i") {
        onset = "y";
        if medial == "i" {
            medial = "";
        }
    } else if matches!(onset, "z" | "c" | "s") && (medial == "i" || nucleus == "i") {
        onset = match onset {
            "z" => "j",
            "c" => "q",
            _ => "x",
        };
    } else if matches!(onset, "z" | "c" | "s") && nucleus == "ii" {
        if matches!(coda, "m" | "n" | "b" | "d") {
            nucleus = "e";
        } else {
            nucleus = "i";
        }
    } else if nucleus == "e" {
        nucleus = "ê";
    }

    if nucleus == "ee" {
        nucleus = "ê";
    } else if nucleus == "oo" {
        nucleus = "o";
    } else if nucleus == "er" {
        nucleus = "e";
    }

    let nasal = if syl.nasalized { "nn" } else { "" };
    format!("{}{}{}{}{}{}", onset, medial, nucleus, coda, nasal, tone6)
}

fn hkilang_tone_mark(tone: &str) -> Option<char> {
    match tone {
        "1" | "01" => Some('\u{0301}'),
        "2" => Some('\u{0304}'),
        "3" | "4" | "7" => Some('\u{0306}'),
        "5" | "6" | "8" => Some('\u{0300}'),
        _ => None,
    }
}

fn push_with_diacritic(out: &mut String, base: char, mark: char) {
    let composed = match (base, mark) {
        ('a', '\u{0300}') => Some('\u{00E0}'),
        ('a', '\u{0301}') => Some('\u{00E1}'),
        ('a', '\u{0304}') => Some('\u{0101}'),
        ('a', '\u{0306}') => Some('\u{0103}'),
        ('e', '\u{0300}') => Some('\u{00E8}'),
        ('e', '\u{0301}') => Some('\u{00E9}'),
        ('e', '\u{0304}') => Some('\u{0113}'),
        ('e', '\u{0306}') => Some('\u{0115}'),
        ('i', '\u{0300}') => Some('\u{00EC}'),
        ('i', '\u{0301}') => Some('\u{00ED}'),
        ('i', '\u{0304}') => Some('\u{012B}'),
        ('i', '\u{0306}') => Some('\u{012D}'),
        ('o', '\u{0300}') => Some('\u{00F2}'),
        ('o', '\u{0301}') => Some('\u{00F3}'),
        ('o', '\u{0304}') => Some('\u{014D}'),
        ('o', '\u{0306}') => Some('\u{014F}'),
        ('u', '\u{0300}') => Some('\u{00F9}'),
        ('u', '\u{0301}') => Some('\u{00FA}'),
        ('u', '\u{0304}') => Some('\u{016B}'),
        ('u', '\u{0306}') => Some('\u{016D}'),
        ('m', '\u{0301}') => Some('\u{1E3F}'),
        ('n', '\u{0300}') => Some('\u{01F9}'),
        ('n', '\u{0301}') => Some('\u{0144}'),
        ('y', '\u{0300}') => Some('\u{1EF3}'),
        ('y', '\u{0301}') => Some('\u{00FD}'),
        ('y', '\u{0304}') => Some('\u{0233}'),
        _ => None,
    };
    if let Some(ch) = composed {
        out.push(ch);
    } else {
        out.push(base);
        out.push(mark);
    }
}

fn push_marked_str(out: &mut String, s: &str, mark: char) {
    let mut chars = s.chars();
    if let Some(first) = chars.next() {
        push_with_diacritic(out, first, mark);
        out.extend(chars);
    }
}

fn format_hkilang_numeric(syl: &Syllable) -> String {
    let tone6 = map_tone_8_to_6(&syl.tone);
    if syl.is_syllabic_consonant() {
        return format!("{}{}", syl.nucleus, tone6);
    }

    let coda = match syl.coda.as_str() {
        "b" => "p",
        "d" => "t",
        "g" => "k",
        other => other,
    };
    let nasal = if syl.nasalized { "nn" } else { "" };

    let mut onset = syl.onset.as_str();
    let mut medial = syl.medial.as_str();
    let nucleus = syl.nucleus.as_str();

    if onset == "'" {
        onset = "";
    } else if onset.is_empty() && (medial == "i" || nucleus == "i") {
        onset = "y";
        if medial == "i" && !(nucleus == "u" && coda.is_empty()) {
            medial = "";
        }
    }

    format!("{}{}{}{}{}{}", onset, medial, nucleus, coda, nasal, tone6)
}

fn format_hkilang(syl: &Syllable) -> String {
    let lookup_tone = match syl.tone.split_once('*') {
        Some((_, target_t)) if !target_t.is_empty() => target_t,
        Some((base_t, _)) => base_t,
        None => syl.tone.as_str(),
    };
    let mark = hkilang_tone_mark(lookup_tone);

    if syl.is_syllabic_consonant() {
        let mut out = String::new();
        if let Some(m) = mark {
            push_marked_str(&mut out, &syl.nucleus, m);
        } else {
            out.push_str(&syl.nucleus);
        }
        return out;
    }

    let coda = match syl.coda.as_str() {
        "b" => "p",
        "d" => "t",
        "g" => "k",
        other => other,
    };
    let nasal = if syl.nasalized { "nn" } else { "" };

    let mut onset = syl.onset.as_str();
    let mut medial = syl.medial.as_str();
    let nucleus = syl.nucleus.as_str();

    if onset == "'" {
        onset = "";
    } else if onset.is_empty() && (medial == "i" || nucleus == "i") {
        onset = "y";
        if medial == "i" && !(nucleus == "u" && coda.is_empty()) {
            medial = "";
        }
    }

    let Some(m) = mark else {
        return format!("{}{}{}{}{}", onset, medial, nucleus, coda, nasal);
    };

    let mut out = String::new();
    out.push_str(onset);
    let mark_on_medial =
        coda.is_empty() && ((medial == "i" && nucleus == "u") || (medial == "u" && nucleus == "i"));
    if mark_on_medial {
        push_marked_str(&mut out, medial, m);
        out.push_str(nucleus);
    } else if !nucleus.is_empty() {
        out.push_str(medial);
        push_marked_str(&mut out, nucleus, m);
    } else {
        out.push_str(medial);
    }
    out.push_str(coda);
    out.push_str(nasal);
    out
}

fn format_hpp_diacritic(syl: &Syllable, dialect_slug: &str) -> String {
    let profile = get_phon_profile(dialect_slug);
    let diacritics = profile.hpp_diacritics.unwrap_or(DEFAULT_HPP_DIACRITICS);
    let lookup_tone = match syl.tone.split_once('*') {
        Some((_, target_t)) if !target_t.is_empty() => target_t,
        Some((base_t, _)) => base_t,
        None => syl.tone.as_str(),
    };
    let diacritic = diacritics
        .iter()
        .find(|entry| entry.0 == lookup_tone)
        .map(|entry| entry.1)
        .unwrap_or("");
    format!("{}{}", syl.base(), diacritic)
}

/// Format a [`Syllable`] into the requested transcription `scheme`.
pub fn format_syllable(syl: &Syllable, scheme: &str, dialect: &str) -> Result<String, HakkaError> {
    let canonical = normalize_scheme(scheme)?;
    let dialect_info = if dialect.is_empty() {
        None
    } else {
        Some(get_dialect(dialect)?)
    };
    let slug = dialect_info
        .map(|info| info.slug.as_str())
        .unwrap_or("meixian");

    match canonical {
        "hpp" => Ok(syl.hpp()),
        "hpp_diacritic" => Ok(format_hpp_diacritic(syl, slug)),
        "gd" => Ok(format_gd(syl)),
        "hkilang" => Ok(format_hkilang(syl)),
        "hkilang_numeric" => Ok(format_hkilang_numeric(syl)),
        "ipa" => {
            let segments = format_ipa_segments(syl, slug);
            let tone_part = if !syl.tone.is_empty() {
                syl.tone.as_str()
            } else {
                syl.tone_value.as_str()
            };
            Ok(format!("{}{}{}", segments, tone_part, syl.reading_mark))
        }
        "ipa_value" | "ipa_chao" => {
            let segments = format_ipa_segments(syl, slug);
            let tone_value = if !syl.tone_value.is_empty() {
                syl.tone_value.clone()
            } else if !syl.tone.is_empty() {
                let lookup_tone = match syl.tone.split_once('*') {
                    Some((_, target_t)) if !target_t.is_empty() => target_t,
                    Some((base_t, _)) => base_t,
                    None => syl.tone.as_str(),
                };
                dialect_info
                    .map(|info| info.tone_value_for(lookup_tone).to_string())
                    .unwrap_or_default()
            } else {
                String::new()
            };

            let rendered = if canonical == "ipa_value" {
                if tone_value.is_empty() {
                    to_superscript_digits(&syl.tone)
                } else {
                    to_superscript_digits(&tone_value)
                }
            } else if tone_value.is_empty() {
                syl.tone.clone()
            } else {
                digits_to_chao(&tone_value)
            };

            Ok(format!("{}{}{}", segments, rendered, syl.reading_mark))
        }
        _ => Err(HakkaError::InvalidSyllable(format!(
            "Unsupported output scheme: '{}'",
            scheme
        ))),
    }
}

/// Convert a whitespace-separated transcription from `src` to `dst`, joining
/// output syllables with a single space.
pub fn convert(text: &str, src: &str, dst: &str, dialect: &str) -> Result<String, HakkaError> {
    convert_with_sep(text, src, dst, dialect, " ")
}

/// Convert a transcription and join output syllables with `sep`.
pub fn convert_with_sep(
    text: &str,
    src: &str,
    dst: &str,
    dialect: &str,
    sep: &str,
) -> Result<String, HakkaError> {
    let syllables = parse_syllables(text, src, dialect)?;
    let mut formatted = Vec::with_capacity(syllables.len());
    for syllable in &syllables {
        formatted.push(format_syllable(syllable, dst, dialect)?);
    }
    Ok(formatted.join(sep))
}
