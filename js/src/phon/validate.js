/**
 * Syllable validation and phonological constraint checking.
 */

import { DEFAULT_DIALECT, UnknownDialectError, getDialect } from "../dialects.js";
import { parseSyllable } from "./parser.js";
import { HPS_EXT_ONSET_SET, SYLLABIC_CONSONANTS } from "./syllable.js";

const CANONICAL_NUCLEI = new Set([
  "a",
  "e",
  "ee",
  "ae",
  "i",
  "ii",
  "o",
  "oo",
  "u",
  "y",
  "oe",
  "er",
]);

function resolveArguments(schemeOrOptions, dialect) {
  if (schemeOrOptions !== null && typeof schemeOrOptions === "object") {
    const options = schemeOrOptions;
    return {
      scheme: options.scheme ?? "hps_ext",
      dialect: Object.hasOwn(options, "dialect") ? options.dialect : DEFAULT_DIALECT,
    };
  }
  return {
    scheme: schemeOrOptions ?? "hps_ext",
    dialect: dialect === undefined ? DEFAULT_DIALECT : dialect,
  };
}

/**
 * Validate whether `text` is a well-formed Hakka syllable.
 *
 * @param {string} text
 * @param {string} [scheme="hps_ext"]
 * @param {string | null} [dialect="huiyang"]
 * @returns {{valid: boolean, syllable: object | null, errors: string[], warnings: string[]}}
 */
export function validateSyllable(text, scheme = "hps_ext", dialect = DEFAULT_DIALECT) {
  const resolved = resolveArguments(scheme, dialect);
  const effectiveDialect = resolved.dialect || DEFAULT_DIALECT;

  let syllable;
  try {
    syllable = parseSyllable(text, resolved.scheme, effectiveDialect);
  } catch (error) {
    // Python parity: dialect resolution raises, while scheme/token parse
    // errors are reported as a validation failure.
    if (error instanceof UnknownDialectError) throw error;
    return Object.freeze({
      valid: false,
      syllable: null,
      errors: [error instanceof Error ? error.message : String(error)],
      warnings: [],
    });
  }

  const errors = [];
  const warnings = [];

  if (syllable.onset && !HPS_EXT_ONSET_SET.has(syllable.onset)) {
    errors.push(`Unknown onset '${syllable.onset}'`);
  }

  if (!syllable.nucleus) {
    errors.push("Missing vowel nucleus");
  } else if (
    !SYLLABIC_CONSONANTS.has(syllable.nucleus) &&
    !CANONICAL_NUCLEI.has(syllable.nucleus)
  ) {
    errors.push(`Non-canonical nucleus '${syllable.nucleus}'`);
  }

  // Checked tone / coda consistency (入聲韻尾與入聲調一致性).
  if (syllable.tone) {
    if (syllable.is_checked && !["7", "8", "0"].includes(syllable.tone)) {
      warnings.push(
        `Checked coda -${syllable.coda} paired with non-checked tone class ${syllable.tone}`,
      );
    } else if (!syllable.is_checked && (syllable.tone === "7" || syllable.tone === "8")) {
      warnings.push(
        `Open/nasal rime '${syllable.final}' paired with checked tone class ${syllable.tone}`,
      );
    }
  }

  if (effectiveDialect) {
    const dialectInfo = getDialect(effectiveDialect);
    if (
      syllable.tone &&
      syllable.tone !== "0" &&
      Object.keys(dialectInfo.tones).length > 0 &&
      !Object.hasOwn(dialectInfo.tones, syllable.tone)
    ) {
      const inventory = Object.keys(dialectInfo.tones)
        .sort()
        .map((toneClass) => `'${toneClass}'`)
        .join(", ");
      warnings.push(
        `Tone class '${syllable.tone}' is not in ${dialectInfo.slug}'s tone inventory ([${inventory}])`,
      );
    }
  }

  return Object.freeze({
    valid: errors.length === 0,
    syllable,
    errors,
    warnings,
  });
}
