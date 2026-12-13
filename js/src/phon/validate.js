/**
 * Syllable validation and phonological constraint checking.
 */

import { DEFAULT_DIALECT, UnknownDialectError, getDialect } from "../dialects.js";
import { parseSyllable } from "./parser.js";
import { HPP_ONSET_SET, SYLLABIC_CONSONANTS } from "./syllable.js";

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
      scheme: options.scheme ?? "hpp",
      dialect: Object.hasOwn(options, "dialect") ? options.dialect : DEFAULT_DIALECT,
    };
  }
  return {
    scheme: schemeOrOptions ?? "hpp",
    dialect: dialect === undefined ? DEFAULT_DIALECT : dialect,
  };
}

/**
 * Validate whether `text` is a well-formed Hakka syllable.
 *
 * @param {string} text
 * @param {string} [scheme="hpp"]
 * @param {string | null} [dialect="huiyang"]
 * @returns {{valid: boolean, syllable: object | null, errors: string[], warnings: string[]}}
 */
export function validateSyllable(text, scheme = "hpp", dialect = DEFAULT_DIALECT) {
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

  if (syllable.onset && !HPP_ONSET_SET.has(syllable.onset)) {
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
  const starIdx = syllable.tone.indexOf("*");
  const baseTone = starIdx === -1 ? syllable.tone : syllable.tone.slice(0, starIdx);
  const sandhiTarget = starIdx === -1 ? "" : syllable.tone.slice(starIdx + 1);

  if (baseTone) {
    if (syllable.is_checked && !["7", "8", "0"].includes(baseTone)) {
      warnings.push(
        `Checked coda -${syllable.coda} paired with non-checked tone class ${baseTone}`,
      );
    } else if (!syllable.is_checked && (baseTone === "7" || baseTone === "8")) {
      warnings.push(
        `Open/nasal rime '${syllable.final}' paired with checked tone class ${baseTone}`,
      );
    }
  }

  if (effectiveDialect) {
    const dialectInfo = getDialect(effectiveDialect);
    if (Object.keys(dialectInfo.tones).length > 0) {
      const inventory = Object.keys(dialectInfo.tones)
        .sort()
        .map((toneClass) => `'${toneClass}'`)
        .join(", ");
      for (const tonePart of [baseTone, sandhiTarget]) {
        if (tonePart && tonePart !== "0" && !Object.hasOwn(dialectInfo.tones, tonePart)) {
          warnings.push(
            `Tone class '${tonePart}' is not in ${dialectInfo.slug}'s tone inventory ([${inventory}])`,
          );
        }
      }
    }
  }

  return Object.freeze({
    valid: errors.length === 0,
    syllable,
    errors,
    warnings,
  });
}
