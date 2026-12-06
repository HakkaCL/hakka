//! Dialect registry with metadata for 229 Hakka varieties and 871 aliases.
//!
//! The registry is embedded at compile time from `data/dialects.tsv` and parsed
//! lazily on first use with [`std::sync::OnceLock`].

use std::collections::HashMap;
use std::sync::OnceLock;

use crate::error::HakkaError;

/// Default dialect slug used by convenience APIs.
pub const DEFAULT_DIALECT: &str = "huiyang";

/// Description of one tone class in a Hakka variety.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ToneSpec {
    /// Canonical tone class, e.g. `"1"` or `"6a"`.
    pub tone_class: String,
    /// Tone name, e.g. `"陰平"`.
    pub name: String,
    /// Five-level tone value such as `"44"`, or `""` when unknown.
    pub value: String,
}

impl ToneSpec {
    fn new(
        tone_class: impl Into<String>,
        name: impl Into<String>,
        value: impl Into<String>,
    ) -> Self {
        Self {
            tone_class: tone_class.into(),
            name: name.into(),
            value: value.into(),
        }
    }
}

/// Metadata record for a Hakka variety.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DialectInfo {
    /// Stable identifier, e.g. `"huiyang"` or `"mcp:臺灣四縣腔"`.
    pub slug: String,
    /// Traditional-Chinese name.
    pub name_trad: String,
    /// Simplified-Chinese name.
    pub name_simp: String,
    /// `"standard"`, `"core"`, `"taiwan"`, or `"mcpdict"`.
    pub tier: String,
    /// Dialect-group classification.
    pub subgroup: String,
    /// Geographic location description.
    pub location: String,
    /// Whether the variety is a diaspora/island variety.
    pub is_island: bool,
    /// Whether the variety is a historical reconstruction.
    pub is_historical: bool,
    /// Tone inventory in source order.
    pub tones: Vec<ToneSpec>,
    /// Accepted slugs, abbreviations, and Chinese names (lower-case keys).
    pub aliases: Vec<String>,
}

impl DialectInfo {
    /// Return the five-level tone value for a tone class, or `""` if absent.
    pub fn tone_value_for(&self, tone_class: &str) -> &str {
        self.tones
            .iter()
            .find(|spec| spec.tone_class == tone_class)
            .map(|spec| spec.value.as_str())
            .unwrap_or("")
    }

    /// Return the first tone class whose value equals `tone_value`.
    pub fn tone_class_for_value(&self, tone_value: &str) -> &str {
        if tone_value.is_empty() {
            return "";
        }
        self.tones
            .iter()
            .find(|spec| spec.value == tone_value)
            .map(|spec| spec.tone_class.as_str())
            .unwrap_or("")
    }

    /// Return the full tone specification for a class.
    pub fn tone(&self, tone_class: &str) -> Option<&ToneSpec> {
        self.tones.iter().find(|spec| spec.tone_class == tone_class)
    }
}

struct Registry {
    dialects: Vec<DialectInfo>,
    aliases: HashMap<String, usize>,
}

static REGISTRY: OnceLock<Registry> = OnceLock::new();

fn parse_registry() -> Registry {
    let source = include_str!("../data/dialects.tsv");
    let mut dialects: Vec<DialectInfo> = Vec::with_capacity(229);
    let mut aliases: HashMap<String, usize> = HashMap::with_capacity(871);

    for line in source.lines() {
        if line.trim().is_empty() {
            continue;
        }
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 10, "malformed dialects.tsv row: {line:?}");

        let tones = fields[8]
            .split(';')
            .filter(|entry| !entry.is_empty())
            .filter_map(|entry| {
                let mut parts = entry.splitn(3, ':');
                let tone_class = parts.next()?;
                let name = parts.next()?;
                let value = parts.next().unwrap_or("");
                Some(ToneSpec::new(tone_class, name, value))
            })
            .collect();

        let aliases_for_dialect: Vec<String> = fields[9]
            .split('|')
            .filter(|alias| !alias.is_empty())
            .map(str::to_string)
            .collect();

        let info = DialectInfo {
            slug: fields[0].to_string(),
            name_trad: fields[1].to_string(),
            name_simp: fields[2].to_string(),
            tier: fields[3].to_string(),
            subgroup: fields[4].to_string(),
            location: fields[5].to_string(),
            is_island: fields[6] == "1",
            is_historical: fields[7] == "1",
            tones,
            aliases: aliases_for_dialect,
        };

        let index = dialects.len();
        for alias in &info.aliases {
            aliases.insert(alias.to_lowercase(), index);
        }
        dialects.push(info);
    }

    Registry { dialects, aliases }
}

fn registry() -> &'static Registry {
    REGISTRY.get_or_init(parse_registry)
}

/// Resolve a dialect slug, Chinese name (traditional or simplified), or alias.
///
/// An empty name resolves to [`DEFAULT_DIALECT`].
pub fn get_dialect(name: &str) -> Result<&'static DialectInfo, HakkaError> {
    let registry = registry();
    let key = if name.trim().is_empty() {
        DEFAULT_DIALECT.to_string()
    } else {
        name.trim().to_lowercase()
    };

    if let Some(&index) = registry.aliases.get(key.as_str()) {
        return Ok(&registry.dialects[index]);
    }

    if let Some(info) = registry
        .dialects
        .iter()
        .find(|info| info.slug.to_lowercase() == key)
    {
        return Ok(info);
    }

    let mut suggestions: Vec<String> = Vec::new();
    for info in &registry.dialects {
        let matches = info.slug.to_lowercase().contains(key.as_str())
            || info.name_trad.to_lowercase().contains(key.as_str())
            || info.name_simp.to_lowercase().contains(key.as_str());
        if matches && !suggestions.iter().any(|s| s == &info.slug) {
            suggestions.push(info.slug.clone());
            if suggestions.len() == 5 {
                break;
            }
        }
    }

    Err(HakkaError::UnknownDialect {
        name: name.to_string(),
        suggestions,
    })
}

/// Return every registered dialect in source order (standard, core, then MCPDict).
pub fn list_dialects() -> &'static [DialectInfo] {
    &registry().dialects
}

/// Return dialects matching optional tier/subgroup/history/island filters.
///
/// `subgroup` performs a case-insensitive substring match; `tier` is an exact
/// match. This mirrors the filtering options of the reference implementation.
pub fn list_dialects_filtered(
    tier: Option<&str>,
    subgroup: Option<&str>,
    historical_only: bool,
    islands_only: bool,
) -> Vec<&'static DialectInfo> {
    let subgroup_needle = subgroup.map(str::to_lowercase);
    registry()
        .dialects
        .iter()
        .filter(|info| {
            if let Some(tier) = tier {
                if info.tier != tier {
                    return false;
                }
            }
            if let Some(needle) = &subgroup_needle {
                if !info.subgroup.to_lowercase().contains(needle.as_str()) {
                    return false;
                }
            }
            if historical_only && !info.is_historical {
                return false;
            }
            if islands_only && !info.is_island {
                return false;
            }
            true
        })
        .collect()
}

/// Number of unique aliases registered across all dialects.
pub fn alias_count() -> usize {
    registry().aliases.len()
}
