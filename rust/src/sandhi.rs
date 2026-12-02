//! Tone sandhi and progressive segmental assimilation for Hakka varieties.

use std::collections::BTreeMap;

use crate::dialects::get_dialect;
use crate::error::HakkaError;
use crate::phon::parser::parse_syllables;
use crate::phon::syllable::Syllable;

/// Audit record of a single sandhi/assimilation mutation.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SandhiChange {
    /// Index of the changed syllable.
    pub index: usize,
    /// Aligned Chinese character, or `""` when unavailable.
    pub char: String,
    /// H++ form before the change, including any bracketed tone value.
    pub before: String,
    /// H++ form after the change, including any bracketed tone value.
    pub after: String,
    /// Identifier(s) of the applied rule(s).
    pub rule: String,
}

/// Result of applying tone sandhi/assimilation to a sequence of syllables.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SandhiResult {
    pub syllables: Vec<Syllable>,
    pub changes: Vec<SandhiChange>,
    pub dialect: String,
    pub profile: String,
}

impl SandhiResult {
    /// Space-separated H++ rendering of the resulting syllables.
    pub fn hpp(&self) -> String {
        self.syllables
            .iter()
            .map(Syllable::hpp)
            .collect::<Vec<String>>()
            .join(" ")
    }

    /// Backward-compatible alias for [`SandhiResult::hpp`].
    pub fn hps_ext(&self) -> String {
        self.hpp()
    }
}

const MEIXIAN_PROFILES: &[&str] = &["standard", "traditional"];
const WUHUA_PROFILES: &[&str] = &["standard"];
const CHANGTING_PROFILES: &[&str] = &["standard", "rao"];
const SIXIAN_PROFILES: &[&str] = &["standard"];
const HAILU_PROFILES: &[&str] = &["standard"];
const DABU_PROFILES: &[&str] = &["standard"];
const HUIYANG_PROFILES: &[&str] = &["standard"];

/// Dialect slug to supported sandhi profile names.
pub const SUPPORTED_SANDHI: &[(&str, &[&str])] = &[
    ("meixian", MEIXIAN_PROFILES),
    ("wuhua", WUHUA_PROFILES),
    ("changting", CHANGTING_PROFILES),
    ("mcp:臺灣四縣腔", SIXIAN_PROFILES),
    ("mcp:臺灣南四縣腔", SIXIAN_PROFILES),
    ("mcp:臺灣海陸腔", HAILU_PROFILES),
    ("dabu-baihou", DABU_PROFILES),
    ("huiyang", HUIYANG_PROFILES),
];

/// Return mapping of canonical dialect slug to supported sandhi profiles.
pub fn list_sandhi_dialects() -> BTreeMap<&'static str, &'static [&'static str]> {
    SUPPORTED_SANDHI.iter().copied().collect()
}

fn supported_profiles(slug: &str) -> Option<&'static [&'static str]> {
    for &(dialect, profiles) in SUPPORTED_SANDHI {
        if dialect == slug {
            return Some(profiles);
        }
    }
    None
}

fn wuhua_li_assimilation(coda: &str) -> Option<&'static str> {
    match coda {
        "m" => Some("m"),
        "n" => Some("n"),
        "ng" => Some("ng"),
        "b" => Some("b"),
        "d" => Some("d"),
        "g" => Some("g"),
        _ => None,
    }
}

fn wuhua_pronoun_prefix(character: &str) -> bool {
    matches!(character, "樣" | "样" | "咹" | "咁" | "般")
}

fn apply_meixian(
    syllables: Vec<Syllable>,
    chars: &[String],
    profile: &str,
) -> (Vec<Syllable>, Vec<SandhiChange>) {
    let mut out = syllables;
    let mut changes = Vec::new();
    let count = out.len();

    for index in 0..count.saturating_sub(1) {
        let current = out[index].clone();
        let next = out[index + 1].clone();
        let character = chars.get(index).cloned().unwrap_or_default();

        if current.tone == "1" && matches!(next.tone.as_str(), "2" | "3" | "7") {
            let updated = current.with_tone("1", Some("45"));
            out[index] = updated.clone();
            let before_value = if current.tone_value.is_empty() {
                "44"
            } else {
                current.tone_value.as_str()
            };
            changes.push(SandhiChange {
                index,
                char: character,
                before: format!("{}[{}]", current.hps_ext(), before_value),
                after: format!("{}[45]", updated.hps_ext()),
                rule: "meixian:yinping_44_to_45_before_low_onset".to_string(),
            });
        } else if profile == "traditional"
            && current.tone == "5"
            && matches!(next.tone.as_str(), "1" | "5" | "8")
        {
            let updated = current.with_tone("5", Some("55"));
            out[index] = updated.clone();
            let before_value = if current.tone_value.is_empty() {
                "52"
            } else {
                current.tone_value.as_str()
            };
            changes.push(SandhiChange {
                index,
                char: character,
                before: format!("{}[{}]", current.hps_ext(), before_value),
                after: format!("{}[55]", updated.hps_ext()),
                rule: "meixian:qusheng_52_to_55_before_high_onset".to_string(),
            });
        }
    }

    (out, changes)
}

fn apply_wuhua(
    syllables: Vec<Syllable>,
    chars: &[String],
    profile: &str,
) -> (Vec<Syllable>, Vec<SandhiChange>) {
    let _ = profile;
    let mut out = syllables;
    let mut changes = Vec::new();
    let count = out.len();
    let chars_present = !chars.is_empty();

    for index in 1..count {
        let current = out[index].clone();
        let previous = out[index - 1].clone();
        let character = chars.get(index).cloned().unwrap_or_default();
        let previous_character = chars.get(index - 1).cloned().unwrap_or_default();

        let is_li_suffix = character == "哩"
            || (!chars_present
                && current.onset == "l"
                && current.final_form() == "i"
                && current.tone == "3");
        if !is_li_suffix {
            continue;
        }

        let mut updated = current.clone();
        let mut applied: Vec<String> = Vec::new();

        if let Some(new_onset) = wuhua_li_assimilation(&previous.coda) {
            if updated.onset == "l" {
                updated = updated.with_onset(new_onset);
                applied.push(format!("wuhua:li_assim_{}_to_{}", previous.coda, new_onset));
            }
        } else if previous.is_syllabic_consonant()
            && wuhua_li_assimilation(&previous.nucleus).is_some()
            && updated.onset == "l"
        {
            let new_onset = wuhua_li_assimilation(&previous.nucleus).unwrap_or("l");
            updated = updated.with_onset(new_onset);
            applied.push(format!(
                "wuhua:li_assim_syllabic_{}_to_{}",
                previous.nucleus, new_onset
            ));
        }

        let same_as_two_back = index >= 2
            && chars.get(index - 2).map(String::as_str) == Some(previous_character.as_str());
        let is_reduplication = index >= 2
            && ((chars_present && !previous_character.is_empty() && same_as_two_back)
                || (!chars_present
                    && previous.base() == out[index - 2].base()
                    && previous.tone == out[index - 2].tone));

        let is_vaav = index >= 3
            && chars_present
            && matches!(
                chars.get(index - 2).map(String::as_str),
                Some("啊") | Some("阿")
            )
            && chars.get(index - 3).map(String::as_str) == Some(previous_character.as_str());

        let is_pronoun =
            !previous_character.is_empty() && wuhua_pronoun_prefix(&previous_character);

        if updated.tone == "3"
            && (previous.tone == "2" || is_reduplication || is_vaav || is_pronoun)
        {
            updated = updated.with_tone("1", Some("55"));
            let reason = if is_reduplication || is_vaav {
                "redup"
            } else if is_pronoun {
                "pronoun"
            } else {
                "after_yangping"
            };
            applied.push(format!("wuhua:li_tone_3_to_1_{}", reason));
        }

        if updated != current {
            out[index] = updated.clone();
            changes.push(SandhiChange {
                index,
                char: character,
                before: current.hps_ext(),
                after: updated.hps_ext(),
                rule: applied.join("+"),
            });
        }
    }

    (out, changes)
}

fn apply_changting(
    syllables: Vec<Syllable>,
    chars: &[String],
    profile: &str,
) -> (Vec<Syllable>, Vec<SandhiChange>) {
    let mut out = syllables;
    let mut changes = Vec::new();
    let count = out.len();

    for index in 0..count.saturating_sub(1) {
        let current = out[index].clone();
        let next = out[index + 1].clone();
        let character = chars.get(index).cloned().unwrap_or_default();

        if current.tone == "3" && next.tone == "3" {
            let updated = current.with_tone("2", Some("24"));
            out[index] = updated.clone();
            changes.push(SandhiChange {
                index,
                char: character,
                before: current.hps_ext(),
                after: updated.hps_ext(),
                rule: "changting:shang_3_to_2_before_shang".to_string(),
            });
        } else if profile == "rao" {
            if matches!(current.tone.as_str(), "1" | "2") && next.tone == "3" {
                let updated = current.with_tone_value("11", Some(current.tone.as_str()));
                out[index] = updated.clone();
                changes.push(SandhiChange {
                    index,
                    char: character,
                    before: format!("{}[{}]", current.hps_ext(), current.tone_value),
                    after: format!("{}[11]", updated.hps_ext()),
                    rule: "changting:ping_to_11_before_shang".to_string(),
                });
            } else if current.tone == "6" && next.tone == "5" {
                let updated = current.with_tone("2", Some("24"));
                out[index] = updated.clone();
                changes.push(SandhiChange {
                    index,
                    char: character,
                    before: current.hps_ext(),
                    after: updated.hps_ext(),
                    rule: "changting:yangqu_6_to_2_before_yinqu".to_string(),
                });
            } else if current.tone == "5" && matches!(next.tone.as_str(), "1" | "2" | "5") {
                let updated = current.with_tone("5", Some("55"));
                out[index] = updated.clone();
                let before_value = if current.tone_value.is_empty() {
                    "54"
                } else {
                    current.tone_value.as_str()
                };
                changes.push(SandhiChange {
                    index,
                    char: character,
                    before: format!("{}[{}]", current.hps_ext(), before_value),
                    after: format!("{}[55]", updated.hps_ext()),
                    rule: "changting:yinqu_54_to_55".to_string(),
                });
            }
        }
    }

    (out, changes)
}

fn apply_sixian(
    syllables: Vec<Syllable>,
    chars: &[String],
    profile: &str,
) -> (Vec<Syllable>, Vec<SandhiChange>) {
    let _ = profile;
    let mut out = syllables;
    let mut changes = Vec::new();
    let count = out.len();

    for index in 0..count.saturating_sub(1) {
        let current = out[index].clone();
        let next = out[index + 1].clone();
        if current.tone == "1" && matches!(next.tone.as_str(), "1" | "2" | "7") {
            let updated = current.with_tone("2", Some("11"));
            out[index] = updated.clone();
            changes.push(SandhiChange {
                index,
                char: chars.get(index).cloned().unwrap_or_default(),
                before: current.hps_ext(),
                after: updated.hps_ext(),
                rule: "sixian:yinping_1_to_2_before_1_2_7".to_string(),
            });
        }
    }

    (out, changes)
}

fn apply_hailu(
    syllables: Vec<Syllable>,
    chars: &[String],
    profile: &str,
) -> (Vec<Syllable>, Vec<SandhiChange>) {
    let _ = profile;
    let mut out = syllables;
    let mut changes = Vec::new();
    let count = out.len();

    let mut index = 0;
    while index + 1 < count {
        let current = out[index].clone();
        let character = chars.get(index).cloned().unwrap_or_default();
        if current.tone == "3" {
            let updated = current.with_tone("6", Some("33"));
            out[index] = updated.clone();
            changes.push(SandhiChange {
                index,
                char: character,
                before: current.hps_ext(),
                after: updated.hps_ext(),
                rule: "hailu:shang_3_to_6_nonfinal".to_string(),
            });
        } else if current.tone == "8" {
            let updated = current.with_tone("7", Some("5"));
            out[index] = updated.clone();
            changes.push(SandhiChange {
                index,
                char: character,
                before: current.hps_ext(),
                after: updated.hps_ext(),
                rule: "hailu:yangru_8_to_7_nonfinal".to_string(),
            });
        }
        index += 1;
    }

    (out, changes)
}

fn apply_owned(
    syllables: Vec<Syllable>,
    slug: &str,
    profile: &str,
    chars: &[String],
) -> Result<SandhiResult, HakkaError> {
    if let Some(profiles) = supported_profiles(slug) {
        if !profiles.contains(&profile) {
            return Err(HakkaError::UnknownProfile {
                dialect: slug.to_string(),
                profile: profile.to_string(),
                supported: profiles.iter().map(|name| name.to_string()).collect(),
            });
        }
    }

    let (out, changes) = match slug {
        "meixian" => apply_meixian(syllables, chars, profile),
        "wuhua" => apply_wuhua(syllables, chars, profile),
        "changting" => apply_changting(syllables, chars, profile),
        "mcp:臺灣四縣腔" | "mcp:臺灣南四縣腔" => apply_sixian(syllables, chars, profile),
        "mcp:臺灣海陸腔" => apply_hailu(syllables, chars, profile),
        "dabu-baihou" => (syllables, Vec::new()),
        "huiyang" => (syllables, Vec::new()),
        _ => (syllables, Vec::new()),
    };

    Ok(SandhiResult {
        syllables: out,
        changes,
        dialect: slug.to_string(),
        profile: profile.to_string(),
    })
}

/// Apply tone sandhi and segmental assimilation rules for `dialect`.
///
/// `chars` may provide aligned Chinese characters, enabling morpheme-specific
/// rules such as the Wuhua suffix `哩`. `scheme` describes the input string.
pub fn apply_sandhi(
    text: &str,
    dialect: &str,
    chars: Option<&str>,
    profile: &str,
    scheme: &str,
) -> Result<SandhiResult, HakkaError> {
    let info = get_dialect(dialect)?;
    let slug = info.slug.as_str();
    let syllables = parse_syllables(text, scheme, slug)?;
    let char_list: Vec<String> = chars
        .map(|text| text.chars().map(String::from).collect())
        .unwrap_or_default();
    apply_owned(syllables, slug, profile, &char_list)
}

/// Apply sandhi to already-parsed syllables.
pub fn apply_sandhi_syllables(
    syllables: &[Syllable],
    dialect: &str,
    chars: &[String],
    profile: &str,
) -> Result<SandhiResult, HakkaError> {
    let info = get_dialect(dialect)?;
    apply_owned(syllables.to_vec(), info.slug.as_str(), profile, chars)
}

/// Apply sandhi with the default `"standard"` profile, no characters, and
/// H++ input.
pub fn apply_sandhi_default(text: &str, dialect: &str) -> Result<SandhiResult, HakkaError> {
    apply_sandhi(text, dialect, None, "standard", "hpp")
}
