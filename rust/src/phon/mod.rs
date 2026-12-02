//! Phonology: canonical syllable IR, multi-scheme parsing, conversion, validation.

pub mod converter;
pub mod parser;
pub mod schemes;
pub mod syllable;
mod unicode;
pub mod validate;

pub use converter::{convert, convert_with_sep, format_syllable};
pub use parser::{parse_syllable, parse_syllables, READING_MARKS};
pub use schemes::{
    get_phon_profile, normalize_scheme, DialectPhonProfile, CANONICAL_SCHEMES,
    DEFAULT_HPS_DIACRITICS,
};
pub use syllable::{
    is_checked_coda, is_hps_ext_onset, is_nasal_coda, is_syllabic_consonant_nucleus, Syllable,
    CHECKED_CODAS, HPS_EXT_CODAS, HPS_EXT_NUCLEI, HPS_EXT_ONSETS, NASAL_CODAS, SYLLABIC_CONSONANTS,
};
pub use validate::{validate_syllable, ValidationResult};
