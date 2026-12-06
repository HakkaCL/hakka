/**
 * Dialect registry, metadata records, and alias resolution.
 *
 * The registry is bundled as `data/dialects.json`, so the package is fully
 * self-contained and has no runtime dependencies.
 */

import { readFileSync } from "node:fs";

export const DEFAULT_DIALECT = "huiyang";
export const DEFAULT_SCHEME = "hpp";

/** Error thrown when a dialect slug, name, or alias cannot be resolved. */
export class UnknownDialectError extends Error {
  constructor(name, suggestions = []) {
    const hint = suggestions.length > 0 ? ` Did you mean: ${suggestions.join(", ")}?` : "";
    super(`Unknown Hakka dialect: '${name}'.${hint}`);
    this.name = "UnknownDialectError";
    this.dialect = name;
    this.suggestions = suggestions;
  }
}

const DATA_URL = new URL("../data/dialects.json", import.meta.url);
const DATA = JSON.parse(readFileSync(DATA_URL, "utf8"));

if (!Array.isArray(DATA.dialects)) {
  throw new Error("Invalid dialects.json: missing dialects array");
}

function createToneSpec(toneClass, raw = {}) {
  const spec = {
    tone_class: String(toneClass),
    name: String(raw.name ?? ""),
    value: String(raw.value ?? ""),
  };
  Object.defineProperties(spec, {
    toneClass: { enumerable: false, get: () => spec.tone_class },
  });
  return Object.freeze(spec);
}

function createDialect(raw, index) {
  const tones = {};
  for (const [toneClass, toneRaw] of Object.entries(raw.tones ?? {})) {
    tones[String(toneClass)] = createToneSpec(toneClass, toneRaw);
  }
  Object.freeze(tones);

  const aliases = Object.freeze((raw.aliases ?? []).map(String));

  const dialect = {
    id: index + 1,
    slug: String(raw.slug),
    name_trad: String(raw.name_trad ?? ""),
    name_simp: String(raw.name_simp ?? ""),
    tier: String(raw.tier ?? ""),
    subgroup: raw.subgroup ?? null,
    location: raw.location ?? null,
    lat: raw.lat === null || raw.lat === undefined ? null : Number(raw.lat),
    lon: raw.lon === null || raw.lon === undefined ? null : Number(raw.lon),
    is_island: Boolean(raw.is_island),
    is_historical: Boolean(raw.is_historical),
    tones,
    use_tone_value: false,
    has_words: Boolean(raw.has_words),
    char_count: Number(raw.char_count ?? 0),
    word_count: Number(raw.word_count ?? 0),
    source_license: String(raw.license ?? ""),
    license: String(raw.license ?? ""),
    reference: raw.reference ?? null,
    aliases,
  };

  const toneValueFor = (toneClass) => tones[String(toneClass)]?.value ?? "";
  const toneClassForValue = (toneValue) => {
    if (!toneValue) return "";
    for (const [toneClass, spec] of Object.entries(tones)) {
      if (spec.value === toneValue) return toneClass;
    }
    return "";
  };

  Object.defineProperties(dialect, {
    nameTrad: { enumerable: false, get: () => dialect.name_trad },
    nameSimp: { enumerable: false, get: () => dialect.name_simp },
    isIsland: { enumerable: false, get: () => dialect.is_island },
    isHistorical: { enumerable: false, get: () => dialect.is_historical },
    useToneValue: { enumerable: false, get: () => dialect.use_tone_value },
    hasWords: { enumerable: false, get: () => dialect.has_words },
    charCount: { enumerable: false, get: () => dialect.char_count },
    wordCount: { enumerable: false, get: () => dialect.word_count },
    sourceLicense: { enumerable: false, get: () => dialect.source_license },
    toneValueFor: { enumerable: false, value: toneValueFor },
    toneClassForValue: { enumerable: false, value: toneClassForValue },
    tone_value_for: { enumerable: false, value: toneValueFor },
    tone_class_for_value: { enumerable: false, value: toneClassForValue },
  });

  return Object.freeze(dialect);
}

const dialects = Object.freeze(DATA.dialects.map(createDialect));

const dialectBySlug = new Map();
const dialectByAlias = new Map();

for (const dialect of dialects) {
  dialectBySlug.set(dialect.slug.toLowerCase(), dialect);
  for (const alias of dialect.aliases) {
    const key = alias.toLowerCase();
    if (!dialectByAlias.has(key)) {
      dialectByAlias.set(key, dialect);
    }
  }
  if (!dialectByAlias.has(dialect.slug.toLowerCase())) {
    dialectByAlias.set(dialect.slug.toLowerCase(), dialect);
  }
}

/**
 * Resolve a dialect slug, Chinese name (traditional or simplified), or alias.
 *
 * @param {string} [name="huiyang"]
 * @returns {object} Frozen dialect metadata record.
 * @throws {Error} If the dialect is unknown.
 */
export function getDialect(name = DEFAULT_DIALECT) {
  const original = name;
  let key = String(name ?? "").trim();
  if (!key) key = DEFAULT_DIALECT;
  key = key.toLowerCase();

  const dialect = dialectByAlias.get(key) ?? dialectBySlug.get(key);
  if (dialect) return dialect;

  const suggestions = [];
  for (const candidate of dialects) {
    if (
      candidate.slug.toLowerCase().includes(key) ||
      candidate.name_trad.toLowerCase().includes(key) ||
      candidate.name_simp.toLowerCase().includes(key)
    ) {
      if (!suggestions.includes(candidate.slug)) suggestions.push(candidate.slug);
      if (suggestions.length === 5) break;
    }
  }
  throw new UnknownDialectError(original, suggestions);
}

/**
 * @typedef {object} ListDialectsOptions
 * @property {string} [tier] Exact tier: `standard`, `core`, `taiwan`, or `mcpdict`.
 * @property {string} [subgroup] Substring match against the dialect subgroup.
 * @property {boolean} [hasWords] Require (or exclude) dialects with word data.
 * @property {boolean} [has_words] Snake-case alias of `hasWords`.
 * @property {boolean} [historicalOnly] Only historical attestations.
 * @property {boolean} [islandsOnly] Only island / diaspora varieties.
 * @property {boolean} [historical_only] Snake-case alias of `historicalOnly`.
 * @property {boolean} [islands_only] Snake-case alias of `islandsOnly`.
 */

/**
 * List available Hakka varieties with optional filtering.
 *
 * @param {ListDialectsOptions} [options]
 * @returns {object[]}
 */
export function listDialects(options = {}) {
  const {
    tier,
    subgroup,
    hasWords,
    has_words: hasWordsSnake,
    historicalOnly = false,
    islandsOnly = false,
    historical_only: historicalOnlySnake,
    islands_only: islandsOnlySnake,
  } = options ?? {};

  let wantWords = null;
  if (hasWords !== undefined && hasWords !== null) {
    wantWords = hasWords;
  } else if (hasWordsSnake !== undefined && hasWordsSnake !== null) {
    wantWords = hasWordsSnake;
  }
  const wantHistorical = Boolean(historicalOnly || historicalOnlySnake);
  const wantIslands = Boolean(islandsOnly || islandsOnlySnake);
  const subgroupNeedle =
    subgroup === undefined || subgroup === null ? null : String(subgroup).toLowerCase();

  return dialects.filter((dialect) => {
    if (tier !== undefined && tier !== null && dialect.tier !== tier) return false;
    if (wantWords !== null && dialect.has_words !== Boolean(wantWords)) {
      return false;
    }
    if (wantHistorical && !dialect.is_historical) return false;
    if (wantIslands && !dialect.is_island) return false;
    if (
      subgroupNeedle !== null &&
      !String(dialect.subgroup ?? "").toLowerCase().includes(subgroupNeedle)
    ) {
      return false;
    }
    return true;
  });
}
