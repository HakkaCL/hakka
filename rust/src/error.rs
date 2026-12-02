//! Error types shared by the dialect registry, phonology, and sandhi modules.

use std::fmt;

/// Result type used throughout the crate.
pub type HakkaResult<T> = Result<T, HakkaError>;

/// Errors raised by the `hakka` crate.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum HakkaError {
    /// A phonetic scheme name or alias was not recognised.
    UnknownScheme {
        scheme: String,
        supported: Vec<String>,
    },
    /// A dialect slug, name, or alias was not recognised.
    UnknownDialect {
        name: String,
        suggestions: Vec<String>,
    },
    /// A syllable could not be parsed or decomposed.
    InvalidSyllable(String),
    /// A sandhi profile is not defined for the requested dialect.
    UnknownProfile {
        dialect: String,
        profile: String,
        supported: Vec<String>,
    },
}

impl fmt::Display for HakkaError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            HakkaError::UnknownScheme { scheme, supported } => write!(
                f,
                "Unknown phonetic scheme '{}'. Supported: {}",
                scheme,
                supported.join(", ")
            ),
            HakkaError::UnknownDialect { name, suggestions } => {
                write!(f, "Unknown Hakka dialect: '{}'.", name)?;
                if !suggestions.is_empty() {
                    write!(f, " Did you mean: {}?", suggestions.join(", "))?;
                }
                Ok(())
            }
            HakkaError::InvalidSyllable(message) => f.write_str(message),
            HakkaError::UnknownProfile {
                dialect,
                profile,
                supported,
            } => write!(
                f,
                "Unknown sandhi profile '{}' for '{}'. Supported: {}",
                profile,
                dialect,
                supported.join(", ")
            ),
        }
    }
}

impl std::error::Error for HakkaError {}
