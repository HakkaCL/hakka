//! Supported Hakka romanization/transcription schemes and dialect phonetic profiles.

use crate::error::HakkaError;

/// Canonical scheme names accepted by the converter.
pub const CANONICAL_SCHEMES: &[&str] = &[
    "hpp",
    "hpp_diacritic",
    "ipa",
    "ipa_value",
    "ipa_chao",
    "gd",
    "hkilang",
    "hkilang_numeric",
];

/// Normalise a scheme name or alias to one of [`CANONICAL_SCHEMES`].
pub fn normalize_scheme(scheme: &str) -> Result<&'static str, HakkaError> {
    let key = scheme.trim().to_lowercase();
    let canonical = match key.as_str() {
        "hpp" | "hakka_pinyin" | "pinyin" => "hpp",
        "hpp_diacritic" | "diacritic" => "hpp_diacritic",
        "ipa" => "ipa",
        "ipa_value" | "ipa-value" | "ipa_numeric" => "ipa_value",
        "ipa_chao" | "ipa-chao" | "chao" => "ipa_chao",
        "gd" | "guangdong" | "gd_pinyin" | "gd-pinyin" | "meixian_pinyin" => "gd",
        "hkilang" | "hkilang_diacritic" | "hkilang-diacritic" | "hk" | "hk_assoc" => "hkilang",
        "hkilang_numeric" | "hkilang-numeric" | "hk_numeric" | "hkilang_num" => "hkilang_numeric",
        _ => {
            return Err(HakkaError::UnknownScheme {
                scheme: scheme.to_string(),
                supported: CANONICAL_SCHEMES.iter().map(|s| s.to_string()).collect(),
            });
        }
    };
    Ok(canonical)
}

/// Map a six-tone Guangdong/HKILANG tone number to an eight-class tone.
pub fn tone_6_to_8(tone: &str) -> &str {
    match tone {
        "1" => "1",
        "2" => "2",
        "3" => "3",
        "4" => "5",
        "5" => "7",
        "6" => "8",
        "0" => "0",
        "01" => "1",
        _ => tone,
    }
}

/// Map an eight-class tone to a six-tone Guangdong/HKILANG number.
pub fn tone_8_to_6(tone: &str) -> &str {
    match tone {
        "1" => "1",
        "2" => "2",
        "3" => "3",
        "4" => "3",
        "5" => "4",
        "6" => "4",
        "7" => "5",
        "8" => "6",
        "0" => "0",
        "01" => "1",
        _ => tone,
    }
}

/// Translate ASCII digits in `text` to Unicode superscript digits.
pub fn to_superscript_digits(text: &str) -> String {
    text.chars()
        .map(|ch| match ch {
            '0' => '⁰',
            '1' => '¹',
            '2' => '²',
            '3' => '³',
            '4' => '⁴',
            '5' => '⁵',
            '6' => '⁶',
            '7' => '⁷',
            '8' => '⁸',
            '9' => '⁹',
            other => other,
        })
        .collect()
}

/// Translate Unicode superscript digits in `text` to ASCII digits.
pub fn from_superscript_digits(text: &str) -> String {
    text.chars()
        .map(|ch| match ch {
            '⁰' => '0',
            '¹' => '1',
            '²' => '2',
            '³' => '3',
            '⁴' => '4',
            '⁵' => '5',
            '⁶' => '6',
            '⁷' => '7',
            '⁸' => '8',
            '⁹' => '9',
            other => other,
        })
        .collect()
}

/// Translate Chao tone letters to digits `1`–`5`.
pub fn chao_to_digits(text: &str) -> String {
    text.chars()
        .map(|ch| match ch {
            '˩' => '1',
            '˨' => '2',
            '˧' => '3',
            '˦' => '4',
            '˥' => '5',
            other => other,
        })
        .collect()
}

/// Translate digits `1`–`5` to Chao tone letters.
pub fn digits_to_chao(text: &str) -> String {
    text.chars()
        .map(|ch| match ch {
            '1' => '˩',
            '2' => '˨',
            '3' => '˧',
            '4' => '˦',
            '5' => '˥',
            other => other,
        })
        .collect()
}

/// Ordered H++ tone-diacritic map: `(tone_class, diacritic_suffix)`.
pub type DiacriticMap = &'static [(&'static str, &'static str)];

/// Default H++ tone diacritics.
pub const DEFAULT_HPP_DIACRITICS: DiacriticMap = &[
    ("1", ""),
    ("2", "ˇ"),
    ("3", "ˋ"),
    ("4", "ˋ"),
    ("5", "^"),
    ("6", "+"),
    ("7", "ˋ"),
    ("8", ""),
    ("0", ""),
];

/// Taiwanese Sixian tone diacritics.
pub const SIXIAN_DIACRITICS: DiacriticMap = &[
    ("1", "ˊ"),
    ("2", "ˇ"),
    ("3", "ˋ"),
    ("5", ""),
    ("6", ""),
    ("7", "ˋ"),
    ("8", ""),
];

/// Taiwanese Hailu tone diacritics.
pub const HAILU_DIACRITICS: DiacriticMap = &[
    ("1", "ˋ"),
    ("2", ""),
    ("3", "ˊ"),
    ("5", "ˇ"),
    ("6", "+"),
    ("7", ""),
    ("8", "ˋ"),
];

/// Taiwanese Dabu tone diacritics.
pub const DABU_TW_DIACRITICS: DiacriticMap = &[
    ("1", "+"),
    ("01", "ˊ"),
    ("2", "ˇ"),
    ("3", "^"),
    ("5", "ˋ"),
    ("7", "^"),
    ("8", "ˋ"),
];

/// Raoping tone diacritics.
pub const RAOPING_DIACRITICS: DiacriticMap = &[
    ("1", "ˇ"),
    ("2", ""),
    ("3", "ˋ"),
    ("5", "ˊ"),
    ("7", "ˋ"),
    ("8", ""),
];

/// Zhao'an tone diacritics.
pub const ZHAOAN_DIACRITICS: DiacriticMap = &[
    ("1", "ˇ"),
    ("2", "ˋ"),
    ("3", "^"),
    ("5", ""),
    ("7", "ˊ"),
    ("8", "ˋ"),
];

/// Changting tone diacritics.
pub const CHANGTING_DIACRITICS: DiacriticMap =
    &[("1", "+"), ("2", "ˊ"), ("3", "ˋ"), ("5", "^"), ("6", "ˇ")];

/// Wuhua tone diacritics.
pub const WUHUA_DIACRITICS: DiacriticMap = &[
    ("1", ""),
    ("2", "ˊ"),
    ("3", "ˋ"),
    ("5", "^"),
    ("7", "ˋ"),
    ("8", ""),
];

/// Dabu Baihou tone diacritics.
pub const DABU_BAIHOU_DIACRITICS: DiacriticMap = &[
    ("1", "ˊ"),
    ("2", "ˇ"),
    ("3", "ˋ"),
    ("5", "^"),
    ("7", "ˋ"),
    ("8", ""),
];

/// Dialect-specific IPA realisation details.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct DialectPhonProfile {
    pub slug: &'static str,
    /// `"postalveolar"` (`tʃ/tʃʰ/ʃ/ʒ`) or `"retroflex"` (`tʂ/tʂʰ/ʂ/ʐ`).
    pub sibilant_series: &'static str,
    /// IPA for H++ `o` when not contrasting with `oo`.
    pub o_ipa: &'static str,
    /// IPA for H++ `e`.
    pub e_ipa: &'static str,
    /// IPA for H++ `ee`.
    pub ee_ipa: &'static str,
    /// Whether `o` and `oo` contrast phonemically.
    pub o_oo_contrast: bool,
    /// Whether `ii` before `m/n/b/d` is realised as `[ə]`.
    pub ii_closed_as_schwa: bool,
    /// IPA for `ii` after `zh/ch/sh/rh`.
    pub ii_post_sibilant: &'static str,
    /// IPA for the `x` onset.
    pub x_ipa: &'static str,
    /// Whether `ung/ug` is realised as `oŋ/ok`.
    pub ung_as_ong: bool,
    /// IPA for H++ `a`.
    pub a_ipa: &'static str,
    /// IPA for H++ `eu`.
    pub eu_ipa: &'static str,
    /// Tone-class to diacritic suffix map.
    pub hpp_diacritics: Option<DiacriticMap>,
}

impl DialectPhonProfile {
    /// Look up a tone diacritic, returning `""` when the class is absent.
    pub fn diacritic(&self, tone_class: &str) -> &'static str {
        if let Some(map) = self.hpp_diacritics {
            for &(class, mark) in map {
                if class == tone_class {
                    return mark;
                }
            }
        }
        ""
    }
}

/// Fallback profile used for dialects without a dedicated IPA profile.
pub static DEFAULT_PHON_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "default",
    sibilant_series: "postalveolar",
    o_ipa: "ɔ",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: None,
};

static HUIYANG_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "huiyang",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static MEIXIAN_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "meixian",
    sibilant_series: "postalveolar",
    o_ipa: "ɔ",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: true,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static CHANGTING_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "changting",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: true,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ɨ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "ɑ",
    eu_ipa: "əɯ",
    hpp_diacritics: Some(CHANGTING_DIACRITICS),
};

static XINGNING_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "xingning",
    sibilant_series: "retroflex",
    o_ipa: "ɔ",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static WUHUA_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "wuhua",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(WUHUA_DIACRITICS),
};

static DABU_BAIHOU_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "dabu-baihou",
    sibilant_series: "postalveolar",
    o_ipa: "ɔ",
    e_ipa: "e",
    ee_ipa: "æ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ç",
    ung_as_ong: true,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DABU_BAIHOU_DIACRITICS),
};

static HUIYANG_DANSHUI_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "huiyang-danshui",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static HUIYANG_1987_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "huiyang-1987",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static HUIDONG_DALING_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "huidong-daling",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static SHENZHEN_BAOAN_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "shenzhen-baoan",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static HONGKONG_NEWTERRITORIES_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "hongkong-newterritories",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DEFAULT_HPP_DIACRITICS),
};

static SIXIAN_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-sixian",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: true,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(SIXIAN_DIACRITICS),
};

static NANSIXIAN_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-nansixian",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: true,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(SIXIAN_DIACRITICS),
};

static HAILU_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-hailu",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(HAILU_DIACRITICS),
};

static DABU_TW_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-dabu",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(DABU_TW_DIACRITICS),
};

static RAOPING_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-raoping",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: false,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(RAOPING_DIACRITICS),
};

static ZHAOAN_PROFILE: DialectPhonProfile = DialectPhonProfile {
    slug: "tw-zhaoan",
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: true,
    ii_closed_as_schwa: false,
    ii_post_sibilant: "ʅ",
    x_ipa: "ɕ",
    ung_as_ong: false,
    a_ipa: "a",
    eu_ipa: "eu",
    hpp_diacritics: Some(ZHAOAN_DIACRITICS),
};

/// Return the IPA profile for a dialect slug, falling back to
/// [`DEFAULT_PHON_PROFILE`].
pub fn get_phon_profile(slug: &str) -> &'static DialectPhonProfile {
    match slug {
        "huiyang" => &HUIYANG_PROFILE,
        "meixian" => &MEIXIAN_PROFILE,
        "changting" => &CHANGTING_PROFILE,
        "xingning" => &XINGNING_PROFILE,
        "wuhua" => &WUHUA_PROFILE,
        "dabu-baihou" => &DABU_BAIHOU_PROFILE,
        "huiyang-danshui" => &HUIYANG_DANSHUI_PROFILE,
        "huiyang-1987" => &HUIYANG_1987_PROFILE,
        "huidong-daling" => &HUIDONG_DALING_PROFILE,
        "shenzhen-baoan" => &SHENZHEN_BAOAN_PROFILE,
        "hongkong-newterritories" => &HONGKONG_NEWTERRITORIES_PROFILE,
        "tw-sixian" | "mcp:臺灣四縣腔" => &SIXIAN_PROFILE,
        "tw-nansixian" | "mcp:臺灣南四縣腔" => &NANSIXIAN_PROFILE,
        "tw-hailu" | "mcp:臺灣海陸腔" => &HAILU_PROFILE,
        "tw-dabu" | "mcp:臺中東勢" => &DABU_TW_PROFILE,
        "tw-raoping" | "mcp:臺灣饒平腔" => &RAOPING_PROFILE,
        "tw-zhaoan" | "mcp:臺灣詔安腔" => &ZHAOAN_PROFILE,
        _ => &DEFAULT_PHON_PROFILE,
    }
}
