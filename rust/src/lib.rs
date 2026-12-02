//! `hakka` — computational linguistics and phonology for Hakka Chinese.
//!
//! The crate provides a canonical syllable representation, bidirectional
//! conversion among HPS-Ext, HPS diacritics, IPA, IPA tone values, Chao tone
//! letters, Guangdong Hakka Pinyin, and HKILANG, plus multi-dialect tone sandhi.
//!
//! ```
//! use hakka::{convert, parse_syllable};
//!
//! let syllable = parse_syllable("ngin2", "hps_ext", "huiyang").unwrap();
//! assert_eq!(syllable.onset, "ng");
//! assert_eq!(syllable.tone_value, "11");
//! assert_eq!(convert("tien1 ngin2", "hps_ext", "ipa", "huiyang").unwrap(), "tʰien1 ŋin2");
//! ```

/// Dialect registry and metadata.
pub mod dialects;
/// Error types.
pub mod error;
/// Phonology, transcription schemes, and conversion.
pub mod phon;
/// Tone sandhi and segmental assimilation.
pub mod sandhi;

/// Default dialect slug (`"huiyang"`).
pub use dialects::DEFAULT_DIALECT;
/// Default phonetic scheme (`"hps_ext"`).
pub const DEFAULT_SCHEME: &str = "hps_ext";

pub use dialects::{
    alias_count, get_dialect, list_dialects, list_dialects_filtered, DialectInfo, ToneSpec,
};
pub use error::{HakkaError, HakkaResult};
pub use phon::{
    convert, convert_with_sep, format_syllable, get_phon_profile, normalize_scheme, parse_syllable,
    parse_syllables, validate_syllable, DialectPhonProfile, Syllable, ValidationResult,
    CANONICAL_SCHEMES, HPS_EXT_ONSETS,
};
pub use sandhi::{
    apply_sandhi, apply_sandhi_default, apply_sandhi_syllables, list_sandhi_dialects, SandhiChange,
    SandhiResult, SUPPORTED_SANDHI,
};
