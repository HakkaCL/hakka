/**
 * Type definitions for `@hakkacl/hakka`.
 *
 * The package provides canonical Hakka syllable parsing, multi-scheme
 * romanization conversion, dialect metadata, validation, and tone sandhi.
 */

/** Canonical transcription scheme names. */
export type CanonicalScheme =
  | "hpp"
  | "hpp_diacritic"
  | "ipa"
  | "ipa_value"
  | "ipa_chao"
  | "gd"
  | "hkilang";

/**
 * A scheme name or one of the accepted aliases (`hps`, `pinyin`, `sixian`-style
 * dialect names are not schemes; see {@link SchemeAlias}).
 */
export type SchemeAlias =
  | "hps_ext"
  | "hps-ext"
  | "hps"
  | "hakka_pinyin"
  | "pinyin"
  | "hps_diacritic"
  | "hps-diacritic"
  | "hps_mark"
  | "diacritic"
  | "ipa-value"
  | "ipa_numeric"
  | "ipa-chao"
  | "chao"
  | "guangdong"
  | "gd_pinyin"
  | "gd-pinyin"
  | "meixian_pinyin"
  | "hk"
  | "hk_assoc";

/** Any accepted scheme spelling. Unknown strings are rejected at runtime. */
export type SchemeName = CanonicalScheme | SchemeAlias | (string & {});

/** Canonical eight-tone classes plus neutral tone and unspecified. */
export type CanonicalToneClass =
  | "0"
  | "1"
  | "2"
  | "3"
  | "4"
  | "5"
  | "6"
  | "7"
  | "8"
  | "";

/**
 * A tone class. The curated registry uses 1–8 (plus 0), while some MCPDict
 * varieties use extended labels such as `"6a"`, `"7b"`, `"1c"`, or `"10"`.
 */
export type ToneClass = CanonicalToneClass | (string & {});

/** One tone class in a dialect's tone inventory. */
export interface ToneSpec {
  /** Canonical tone class key (`"1"`–`"8"`, or `"0"`). */
  readonly tone_class: string;
  /** Camel-case alias of {@link ToneSpec.tone_class}. */
  readonly toneClass: string;
  /** Tone name, e.g. `"陰平"`. */
  readonly name: string;
  /** Five-level Chao tone value, e.g. `"44"`; empty when unknown. */
  readonly value: string;
}

/** Metadata record for a curated core dialect or an MCPDict variety. */
export interface DialectInfo {
  /** Stable numeric registry id (1-based). */
  readonly id: number;
  /** Canonical dialect slug. */
  readonly slug: string;
  /** Traditional-Chinese name. */
  readonly name_trad: string;
  /** Simplified-Chinese name. */
  readonly name_simp: string;
  readonly nameTrad: string;
  readonly nameSimp: string;
  /** Registry tier: `"standard"`, `"core"`, or `"mcpdict"`. */
  readonly tier: string;
  /** Dialect-group path, or `null`. */
  readonly subgroup: string | null;
  /** Geographic location description, or `null`. */
  readonly location: string | null;
  readonly lat: number | null;
  readonly lon: number | null;
  readonly is_island: boolean;
  readonly isIsland: boolean;
  readonly is_historical: boolean;
  readonly isHistorical: boolean;
  /** Tone inventory keyed by canonical tone class. */
  readonly tones: Readonly<Record<string, ToneSpec>>;
  /** Whether tone values are requested by default when bare digits are parsed. */
  readonly use_tone_value: boolean;
  readonly useToneValue: boolean;
  readonly has_words: boolean;
  readonly hasWords: boolean;
  readonly char_count: number;
  readonly charCount: number;
  readonly word_count: number;
  readonly wordCount: number;
  /** Source data license. */
  readonly source_license: string;
  readonly sourceLicense: string;
  /** Alias of {@link DialectInfo.source_license}. */
  readonly license: string;
  readonly reference: string | null;
  /** Accepted registry aliases (slugs, abbreviations, Chinese names). */
  readonly aliases: readonly string[];

  /** Look up the five-level tone value for a tone class. */
  toneValueFor(toneClass: ToneClass | string): string;
  /** Snake-case alias of {@link DialectInfo.toneValueFor}. */
  tone_value_for(toneClass: ToneClass | string): string;
  /** Reverse lookup from a tone value to its first matching tone class. */
  toneClassForValue(toneValue: string): string;
  /** Snake-case alias of {@link DialectInfo.toneClassForValue}. */
  tone_class_for_value(toneValue: string): string;
}

/**
 * Canonical phonological representation of one Hakka syllable.
 *
 * Fields use H++ ASCII segments. Computed accessors (`final`, `base`,
 * `hpp`, …) and immutable update methods are non-enumerable.
 */
export interface Syllable {
  /** Initial consonant; empty for zero onset, `"'"` for explicit glottal onset. */
  readonly onset: string;
  /** Glide: `""`, `"i"`, `"u"`, or `"y"`. */
  readonly medial: string;
  /** Main vowel or syllabic consonant (`m`, `n`, `ng`, `v`). */
  readonly nucleus: string;
  /** Coda: empty, `i`, `u`, `m`, `n`, `ng`, `b`, `d`, `g`, or `h`. */
  readonly coda: string;
  /** Whether the rime carries `-nn` nasalization. */
  readonly nasalized: boolean;
  /** Canonical tone class. */
  readonly tone: ToneClass;
  /** Five-level Chao tone value, e.g. `"44"`; empty when unknown. */
  readonly tone_value: string;
  readonly toneValue: string;
  /** Optional reading mark (`-`, `=`, `+`, `*`, `@`, `?`). */
  readonly reading_mark: string;
  readonly readingMark: string;
  /** Original input token. */
  readonly raw: string;

  /** Full rime (medial + nucleus + coda + nasalization). */
  readonly final: string;
  /** Segmental spelling without tone. */
  readonly base: string;
  /** Canonical H++ spelling including tone class. */
  readonly hpp: string;
  /** Backward-compatible alias of {@link Syllable.hpp}. */
  readonly hps_ext: string;
  /** Backward-compatible camel-case alias of {@link Syllable.hpp}. */
  readonly hpsExt: string;
  /** True for stop-coda syllables (`-b/-d/-g/-h`). */
  readonly is_checked: boolean;
  readonly isChecked: boolean;
  /** True for nasal-coda syllables (`-m/-n/-ng`). */
  readonly is_nasal_coda: boolean;
  readonly isNasalCoda: boolean;
  /** True for standalone syllabic consonants. */
  readonly is_syllabic_consonant: boolean;
  readonly isSyllabicConsonant: boolean;

  /** Return a copy with a new tone class and optional tone value. */
  withTone(tone: ToneClass | string, toneValue?: string): Syllable;
  /** Snake-case alias of {@link Syllable.withTone}. */
  with_tone(tone: ToneClass | string, toneValue?: string): Syllable;
  /** Return a copy with a new tone value and optional tone class. */
  withToneValue(toneValue: string, tone?: ToneClass | string): Syllable;
  /** Snake-case alias of {@link Syllable.withToneValue}. */
  with_tone_value(toneValue: string, tone?: ToneClass | string): Syllable;
  /** Return a copy with a new onset. */
  withOnset(onset: string): Syllable;
  /** Snake-case alias of {@link Syllable.withOnset}. */
  with_onset(onset: string): Syllable;
  toString(): string;
  toJSON(): SyllableJSON;
}

/** JSON shape returned by {@link Syllable.toJSON}. */
export interface SyllableJSON {
  onset: string;
  medial: string;
  nucleus: string;
  coda: string;
  nasalized: boolean;
  tone: ToneClass;
  tone_value: string;
  reading_mark: string;
  raw: string;
  hpp: string;
  hps_ext: string;
}

/** Options for parsing a syllable or syllable sequence. */
export interface ParseOptions {
  scheme?: SchemeName;
  dialect?: string | null;
}

/** Options for formatting a syllable. */
export interface FormatOptions {
  scheme?: SchemeName;
  dialect?: string | null;
}

/** Options for validating a syllable. */
export interface ValidateOptions {
  scheme?: SchemeName;
  dialect?: string | null;
}

/** Options for converting a sequence. */
export interface ConvertOptions {
  src?: SchemeName;
  dst?: SchemeName;
  /** Alias of {@link ConvertOptions.src}. */
  from?: SchemeName;
  /** Alias of {@link ConvertOptions.dst}. */
  to?: SchemeName;
  dialect?: string | null;
  /** Output separator; defaults to a single space. */
  sep?: string;
}

/** Filters accepted by {@link listDialects}. */
export interface ListDialectsOptions {
  /** Exact tier: `"standard"`, `"core"`, or `"mcpdict"`. */
  tier?: string;
  /** Case-insensitive substring match against the dialect subgroup. */
  subgroup?: string;
  /** Require (true) or exclude (false) dialects with word data. */
  hasWords?: boolean;
  /** Snake-case alias of {@link ListDialectsOptions.hasWords}. */
  has_words?: boolean;
  /** Only historical attestations. */
  historicalOnly?: boolean;
  /** Only island / diaspora varieties. */
  islandsOnly?: boolean;
  /** Snake-case alias of {@link ListDialectsOptions.historicalOnly}. */
  historical_only?: boolean;
  /** Snake-case alias of {@link ListDialectsOptions.islandsOnly}. */
  islands_only?: boolean;
}

/** Result of {@link validateSyllable}. */
export interface ValidationResult {
  readonly valid: boolean;
  readonly syllable: Syllable | null;
  readonly errors: readonly string[];
  readonly warnings: readonly string[];
}

/** Audit record of one sandhi or assimilation mutation. */
export interface SandhiChange {
  /** Syllable index in the sequence. */
  readonly index: number;
  /** Aligned Chinese character, or empty when unavailable. */
  readonly char: string;
  /** H++ spelling before the change. */
  readonly before: string;
  /** H++ spelling after the change. */
  readonly after: string;
  /** Rule identifier (multiple joined with `+`). */
  readonly rule: string;
}

/** Result of {@link applySandhi}. */
export interface SandhiResult {
  readonly syllables: Syllable[];
  readonly changes: SandhiChange[];
  /** Canonical dialect slug actually used. */
  readonly dialect: string;
  /** Sandhi profile name actually used. */
  readonly profile: string;
  /** Space-joined H++ transcription of the result. */
  readonly hpp: string;
  /** Backward-compatible alias of {@link SandhiResult.hpp}. */
  readonly hps_ext: string;
  /** Backward-compatible camel-case alias of {@link SandhiResult.hpp}. */
  readonly hpsExt: string;
}

/** Options for {@link applySandhi}. */
export interface SandhiOptions {
  dialect?: string | null;
  /** Aligned Chinese characters for morpheme-specific rules. */
  chars?: string | readonly string[] | null;
  /** Rule profile (e.g. `"standard"`, `"traditional"`, `"rao"`). */
  profile?: string;
  /** Input scheme when the syllable argument is a string. */
  scheme?: SchemeName;
}

/** Input accepted by {@link applySandhi}. */
export type SandhiInput = string | readonly Syllable[];

/** Default dialect slug (`"huiyang"`). */
export const DEFAULT_DIALECT: "huiyang";

/** Default scheme name (`"hpp"`). */
export const DEFAULT_SCHEME: "hpp";

/** Canonical scheme names in registry order. */
export const CANONICAL_SCHEMES: readonly CanonicalScheme[];

/**
 * Resolve a dialect slug, Chinese name (traditional or simplified), or alias.
 * Throws if the dialect is unknown.
 */
export function getDialect(name?: string | null): DialectInfo;

/** List available Hakka varieties with optional filtering. */
export function listDialects(options?: ListDialectsOptions): DialectInfo[];

/** Parse one syllable into canonical IR. */
export function parseSyllable(
  text: string,
  scheme?: SchemeName,
  dialect?: string | null,
): Syllable;
export function parseSyllable(text: string, options?: ParseOptions): Syllable;

/** Parse a whitespace- or hyphen-separated syllable sequence. */
export function parseSyllables(
  text: string,
  scheme?: SchemeName,
  dialect?: string | null,
): Syllable[];
export function parseSyllables(text: string, options?: ParseOptions): Syllable[];

/** Format a syllable into the requested scheme. */
export function formatSyllable(
  syllable: Syllable,
  scheme?: SchemeName,
  dialect?: string | null,
): string;
export function formatSyllable(
  syllable: Syllable,
  options?: FormatOptions,
): string;

/** Convert a whitespace-separated transcription between schemes. */
export function convert(
  text: string,
  src?: SchemeName,
  dst?: SchemeName,
  dialect?: string | null,
  sep?: string,
): string;
export function convert(text: string, options?: ConvertOptions): string;

/** Validate a syllable and report errors and warnings. */
export function validateSyllable(
  text: string,
  scheme?: SchemeName,
  dialect?: string | null,
): ValidationResult;
export function validateSyllable(text: string, options?: ValidateOptions): ValidationResult;

/** Apply dialect-specific tone sandhi and progressive assimilation. */
export function applySandhi(
  syllables: SandhiInput,
  dialect?: string,
  options?: SandhiOptions,
): SandhiResult;
export function applySandhi(syllables: SandhiInput, options?: SandhiOptions): SandhiResult;

/** Return the mapping of dialect slug -> supported sandhi profile names. */
export function listSandhiDialects(): Record<string, string[]>;
