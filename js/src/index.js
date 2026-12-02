/**
 * @hakkacl/hakka — Hakka phonology, romanization conversion, and tone sandhi.
 *
 * Pure ESM, zero runtime dependencies.
 */

export { DEFAULT_DIALECT, DEFAULT_SCHEME, getDialect, listDialects } from "./dialects.js";
export { CANONICAL_SCHEMES } from "./phon/schemes.js";
export { parseSyllable, parseSyllables } from "./phon/parser.js";
export { formatSyllable, convert } from "./phon/converter.js";
export { validateSyllable } from "./phon/validate.js";
export { applySandhi, listSandhiDialects } from "./sandhi.js";
