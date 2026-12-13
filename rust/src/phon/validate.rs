//! Syllable validation and phonological constraint checking.

use crate::dialects::{get_dialect, DEFAULT_DIALECT};
use crate::phon::parser::parse_syllable;
use crate::phon::syllable::{is_hpp_onset, is_syllabic_consonant_nucleus, Syllable};

/// Result of validating a single syllable.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ValidationResult {
    /// Whether no hard constraint was violated.
    pub valid: bool,
    /// Parsed syllable, when parsing succeeded.
    pub syllable: Option<Syllable>,
    /// Hard constraint violations.
    pub errors: Vec<String>,
    /// Non-fatal phonological warnings.
    pub warnings: Vec<String>,
}

impl ValidationResult {
    fn invalid(message: String) -> Self {
        Self {
            valid: false,
            syllable: None,
            errors: vec![message],
            warnings: Vec::new(),
        }
    }
}

fn is_canonical_nucleus(nucleus: &str) -> bool {
    is_syllabic_consonant_nucleus(nucleus)
        || matches!(
            nucleus,
            "a" | "e" | "ee" | "ae" | "i" | "ii" | "o" | "oo" | "u" | "y" | "oe" | "er"
        )
}

/// Validate whether `text` is a well-formed Hakka syllable in `scheme`/`dialect`.
///
/// Parsing failures are returned as `valid == false` rather than raised.
pub fn validate_syllable(text: &str, scheme: &str, dialect: Option<&str>) -> ValidationResult {
    let parse_dialect = match dialect {
        Some(name) if !name.is_empty() => name,
        _ => DEFAULT_DIALECT,
    };

    let syllable = match parse_syllable(text, scheme, parse_dialect) {
        Ok(syllable) => syllable,
        Err(error) => return ValidationResult::invalid(error.to_string()),
    };

    let mut errors: Vec<String> = Vec::new();
    let mut warnings: Vec<String> = Vec::new();

    if !syllable.onset.is_empty() && !is_hpp_onset(&syllable.onset) {
        errors.push(format!("Unknown onset '{}'", syllable.onset));
    }

    if syllable.nucleus.is_empty() {
        errors.push("Missing vowel nucleus".to_string());
    } else if !is_canonical_nucleus(&syllable.nucleus) {
        errors.push(format!("Non-canonical nucleus '{}'", syllable.nucleus));
    }

    let (base_tone, sandhi_target) = match syllable.tone.split_once('*') {
        Some((base_t, target_t)) => (base_t, target_t),
        None => (syllable.tone.as_str(), ""),
    };

    if !base_tone.is_empty() {
        if syllable.is_checked() && !matches!(base_tone, "7" | "8" | "0") {
            warnings.push(format!(
                "Checked coda -{} paired with non-checked tone class {}",
                syllable.coda, base_tone
            ));
        } else if !syllable.is_checked() && matches!(base_tone, "7" | "8") {
            warnings.push(format!(
                "Open/nasal rime '{}' paired with checked tone class {}",
                syllable.final_form(),
                base_tone
            ));
        }
    }

    if let Some(name) = dialect {
        if !name.is_empty() {
            if let Ok(info) = get_dialect(name) {
                if !info.tones.is_empty() {
                    let mut keys: Vec<&str> = info
                        .tones
                        .iter()
                        .map(|spec| spec.tone_class.as_str())
                        .collect();
                    keys.sort_unstable();
                    let inventory = keys
                        .iter()
                        .map(|key| format!("'{}'", key))
                        .collect::<Vec<String>>()
                        .join(", ");
                    for tone_part in [base_tone, sandhi_target] {
                        if tone_part.is_empty() || tone_part == "0" {
                            continue;
                        }
                        if info.tone(tone_part).is_none() {
                            warnings.push(format!(
                                "Tone class '{}' is not in {}'s tone inventory ([{}])",
                                tone_part, info.slug, inventory
                            ));
                        }
                    }
                }
            }
        }
    }

    ValidationResult {
        valid: errors.is_empty(),
        syllable: Some(syllable),
        errors,
        warnings,
    }
}
