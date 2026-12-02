# hakka

`hakka` is a computational linguistics and phonology library for Hakka Chinese.
It provides a canonical syllable representation, bidirectional conversion between
Hakka Pinyin System Extended (H++) and six other transcription schemes, a registry of 229 Hakka varieties,
and multi-dialect tone sandhi.

The crate is pure Rust 2021 with **zero runtime dependencies**.

## Installation

```bash
cargo add hakka
```

Or add it directly to `Cargo.toml`:

```toml
[dependencies]
hakka = "0.1"
```

## Quick start

```rust
use hakka::{convert, parse_syllable, validate_syllable};

fn main() -> Result<(), hakka::HakkaError> {
    let syllable = parse_syllable("ngin2", "hps_ext", "huiyang")?;
    assert_eq!(syllable.onset, "ng");
    assert_eq!(syllable.nucleus, "i");
    assert_eq!(syllable.coda, "n");
    assert_eq!(syllable.tone, "2");
    assert_eq!(syllable.tone_value, "11");
    assert_eq!(syllable.hps_ext(), "ngin2");

    let ipa = convert("tien1 ngin2 eu1", "hps_ext", "ipa", "huiyang")?;
    assert_eq!(ipa, "tʰien1 ŋin2 eu1");

    let checked = validate_syllable("ngin2", "hps_ext", Some("meixian"));
    assert!(checked.valid);

    Ok(())
}
```

`DEFAULT_DIALECT` is `"huiyang"` and `DEFAULT_SCHEME` is `"hps_ext"`.

## Supported schemes

`parse_syllable` and `format_syllable` accept canonical names or aliases;
`normalize_scheme` resolves aliases and rejects unknown names with
`HakkaError::UnknownScheme`.

| Canonical | Common aliases | Example |
|---|---|---|
| `hps_ext` | `hps`, `hps-ext`, `hakka_pinyin`, `pinyin` | `ngin2` |
| `hps_diacritic` | `hps-diacritic`, `hps_mark`, `diacritic` | `nginˇ` |
| `ipa` | `ipa` | `ŋin2` |
| `ipa_value` | `ipa-value`, `ipa_numeric` | `ŋin¹¹` |
| `ipa_chao` | `ipa-chao`, `chao` | `ŋin˩˩` |
| `gd` | `guangdong`, `gd_pinyin`, `gd-pinyin`, `meixian_pinyin` | `ngin2` |
| `hkilang` | `hk`, `hk_assoc` | `ngit5` |

Conversion is dialect-aware. IPA output reflects each variety's sibilant
series, vowel qualities, and tone values:

```rust
use hakka::convert;

fn main() -> Result<(), hakka::HakkaError> {
    assert_eq!(convert("ziim1 ngin2", "hps_ext", "ipa", "meixian")?, "tsəm1 ŋin2");
    assert_eq!(convert("ziim1 ngin2", "hps_ext", "gd", "meixian")?, "zem1 ngin2");
    assert_eq!(convert("zhii1", "hps_ext", "ipa", "xingning")?, "tʂʅ1");
    assert_eq!(convert("gung1 xe1 v3", "hps_ext", "ipa", "dabu-baihou")?, "koŋ1 çe1 v̩3");
    Ok(())
}
```

Use `convert_with_sep` for a custom output separator, `parse_syllables` to
parse a whitespace- or hyphen-separated string, and `format_syllable` to render
an already-parsed `Syllable`.

## Syllable model

`Syllable` stores canonical H++ segments:

| Field | Values |
|---|---|
| `onset` | `""`, `'`, `b/p/m/f/v`, `d/t/n/l`, `g/k/ng/h`, `z/c/s`, `zh/ch/sh/rh`, `j/q/x`, `r`, `sl`, `th`, `gh`, `nj`, `bb/dd/gg/zz/jj/hh` |
| `medial` | `""`, `i`, `u`, `y` |
| `nucleus` | `a/e/ee/ae/i/ii/o/oo/u/y/oe/er` or `m/n/ng/v` |
| `coda` | `""`, `i`, `u`, `m`, `n`, `ng`, `b`, `d`, `g`, `h` |
| `nasalized` | `true` for `-nn` |
| `tone` | `1`–`8`, `0`, or `""` |
| `tone_value` | five-level contour such as `44`, `11`, `31`, `1` |
| `reading_mark` | `-`, `=`, `+`, `*`, `@`, `?` |
| `raw` | original input token |

Methods include `final_form()`, `base()`, `hps_ext()`, `is_checked()`,
`is_nasal_coda()`, `is_syllabic_consonant()`, `with_tone()`,
`with_tone_value()`, and `with_onset()`. `Display` renders the canonical
H++ spelling.

## Dialect registry

The registry contains 229 varieties (1 standard, 10 core, 218 MCPDict) and 851
aliases covering slugs, abbreviations, and traditional/simplified Chinese names.

```rust
use hakka::{get_dialect, list_dialects, list_dialects_filtered};

fn main() -> Result<(), hakka::HakkaError> {
    assert_eq!(list_dialects().len(), 229);

    let sixian = get_dialect("sixian")?;
    assert_eq!(sixian.slug, "mcp:臺灣四縣腔");
    assert_eq!(sixian.tone_value_for("1"), "24");
    assert_eq!(sixian.tone_class_for_value("11"), "2");

    let core = list_dialects_filtered(Some("core"), None, false, false);
    assert_eq!(core.len(), 10);
    Ok(())
}
```

Lookups are case-insensitive and accept surrounding whitespace. An empty name
resolves to `huiyang`. Unknown names return `HakkaError::UnknownDialect` with
up to five suggestions.

## Validation

`validate_syllable` returns a `ValidationResult` instead of raising on malformed
input:

```rust
use hakka::validate_syllable;

fn main() {
    let ok = validate_syllable("ngin2", "hps_ext", Some("meixian"));
    assert!(ok.valid);
    assert!(ok.errors.is_empty());
    assert!(ok.warnings.is_empty());

    let warning = validate_syllable("ged3", "hps_ext", Some("hk"));
    assert!(warning.valid);
    assert!(warning.warnings.iter().any(|w| w.contains("Checked coda")));

    let bad = validate_syllable("", "hps_ext", Some("meixian"));
    assert!(!bad.valid);
    assert!(bad.syllable.is_none());
}
```

Hard errors cover unparseable input, unknown onsets, and missing or
non-canonical nuclei. Warnings report checked-coda/tone mismatches and tone
classes absent from the selected dialect's inventory.

## Tone sandhi

`apply_sandhi` applies published tone-sandhi and progressive-assimilation rules.
The `chars` argument supplies aligned Chinese characters for morpheme-specific
rules such as the Wuhua suffix `哩`.

```rust
use hakka::apply_sandhi;

fn main() -> Result<(), hakka::HakkaError> {
    let result = apply_sandhi(
        "tian1 tan2",
        "meixian",
        Some("天壇"),
        "standard",
        "hps_ext",
    )?;

    assert_eq!(result.hps_ext(), "tian1 tan2");
    assert_eq!(result.syllables[0].tone_value, "45");
    assert_eq!(result.syllables[1].tone_value, "11");
    assert_eq!(result.changes[0].rule, "meixian:yinping_44_to_45_before_low_onset");

    let wuhua = apply_sandhi(
        "pag8 sied7 sied7 li3",
        "wuhua",
        Some("白雪雪哩"),
        "standard",
        "hps_ext",
    )?;
    assert_eq!(wuhua.hps_ext(), "pag8 sied7 sied7 di1");
    Ok(())
}
```

Supported dialect/profile pairs:

| Dialect | Profiles | Rules |
|---|---|---|
| `meixian` | `standard`, `traditional` | 陰平 44 → 45 before low onsets; traditional adds 去聲 52 → 55 |
| `wuhua` | `standard` | `哩` coda assimilation and 上聲 31 → 55 |
| `changting` | `standard`, `rao` | 上聲 + 上聲 → 24 + 上聲; `rao` adds the two-syllable system |
| `mcp:臺灣四縣腔` | `standard` | 陰平 24 → 11 before 1/2/7 |
| `mcp:臺灣南四縣腔` | `standard` | 陰平 24 → 11 before 1/2/7 |
| `mcp:臺灣海陸腔` | `standard` | 上聲 24 → 33 and 陽入 2 → 5 non-finally |
| `dabu-baihou` | `standard` | identity (no systematic sandhi) |
| `huiyang` | `standard` | identity |

Additional entry points:

- `apply_sandhi_default(text, dialect)` uses the `standard` profile, no
  characters, and H++ input.
- `apply_sandhi_syllables(&[Syllable], dialect, &[String], profile)` applies
  rules to a pre-parsed sequence.
- `list_sandhi_dialects()` returns a `BTreeMap` from dialect slug to supported
  profile names.

Each `SandhiChange` records the syllable index, aligned character, before/after
forms, and the rule identifier(s) that fired. `SandhiResult` exposes the output
syllables, changes, canonical dialect slug, profile, and `hps_ext()` rendering.

## Errors

All fallible APIs return `Result<T, HakkaError>`. The error enum distinguishes
unknown schemes, unknown dialects (with suggestions), invalid syllables, and
unsupported sandhi profiles. `HakkaError` implements `Display` and
`std::error::Error`.

## Data and dependencies

Dialect metadata is embedded at compile time from `data/dialects.tsv` and parsed
lazily with `std::sync::OnceLock`. There are no runtime dependencies and no
external data files required at run time.

## License

MIT.
