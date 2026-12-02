/**
 * Canonical intermediate representation (IR) for a Hakka syllable.
 *
 * A syllable is represented as a frozen plain object so that it is directly
 * JSON-serializable and comparable with ordinary object literals. Helper
 * accessors and immutable update methods are installed as non-enumerable
 * properties.
 */

/** Codas that make a syllable "checked" (入聲). */
export const CHECKED_CODAS = new Set(["b", "d", "g", "h"]);

/** Nasal codas (陽聲韻). */
export const NASAL_CODAS = new Set(["m", "n", "ng"]);

/** Syllabic consonants that may form a rime on their own. */
export const SYLLABIC_CONSONANTS = new Set(["m", "n", "ng", "v"]);

/** Canonical ordered onsets (longest first for greedy matching). */
export const HPS_EXT_ONSETS = Object.freeze([
  "zh",
  "ch",
  "sh",
  "rh",
  "ng",
  "nj",
  "bb",
  "dd",
  "gg",
  "gh",
  "zz",
  "jj",
  "hh",
  "sl",
  "th",
  "b",
  "p",
  "m",
  "f",
  "v",
  "d",
  "t",
  "n",
  "l",
  "r",
  "g",
  "k",
  "h",
  "z",
  "c",
  "s",
  "j",
  "q",
  "x",
  "'",
]);

/** Set form of {@link HPS_EXT_ONSETS}. */
export const HPS_EXT_ONSET_SET = new Set(HPS_EXT_ONSETS);

/** Canonical ordered nuclei (longest first). */
export const HPS_EXT_NUCLEI = Object.freeze([
  "ii",
  "ee",
  "ae",
  "oo",
  "oe",
  "er",
  "a",
  "e",
  "i",
  "o",
  "u",
  "y",
]);

/** Canonical codas, ordered longest first. */
export const HPS_EXT_CODAS = Object.freeze([
  "ng",
  "m",
  "n",
  "b",
  "d",
  "g",
  "h",
  "i",
  "u",
]);

const SYLLABLE_FIELDS = Object.freeze([
  "onset",
  "medial",
  "nucleus",
  "coda",
  "nasalized",
  "tone",
  "tone_value",
  "reading_mark",
  "raw",
]);

const SYLLABLE_DEFAULTS = Object.freeze({
  onset: "",
  medial: "",
  nucleus: "",
  coda: "",
  nasalized: false,
  tone: "",
  tone_value: "",
  reading_mark: "",
  raw: "",
});

/** Return the full rime (medial + nucleus + coda + optional nasalization). */
export function finalOf(syllable) {
  const medial = syllable.medial ?? "";
  const nucleus = syllable.nucleus ?? "";
  const coda = syllable.coda ?? "";
  if (syllable.nasalized) {
    if (coda === "h") {
      return `${medial}${nucleus}nnh`;
    }
    return `${medial}${nucleus}${coda}nn`;
  }
  return `${medial}${nucleus}${coda}`;
}

/** Return the segmental spelling without tone. */
export function baseOf(syllable) {
  return `${syllable.onset ?? ""}${finalOf(syllable)}`;
}

/** Return the canonical H++ spelling (base + tone class). */
export function hppOf(syllable) {
  return `${baseOf(syllable)}${syllable.tone ?? ""}`;
}

/** Backward-compatible alias for {@link hppOf}. */
export function hpsExtOf(syllable) {
  return hppOf(syllable);
}

/** True if the syllable ends in a stop coda (-b/-d/-g/-h). */
export function isChecked(syllable) {
  return CHECKED_CODAS.has(syllable.coda ?? "");
}

/** True if the syllable ends in a nasal coda (-m/-n/-ng). */
export function isNasalCoda(syllable) {
  return NASAL_CODAS.has(syllable.coda ?? "");
}

/** True if the rime is a standalone syllabic consonant. */
export function isSyllabicConsonant(syllable) {
  return (
    (syllable.onset ?? "") === "" &&
    (syllable.medial ?? "") === "" &&
    (syllable.coda ?? "") === "" &&
    SYLLABIC_CONSONANTS.has(syllable.nucleus ?? "")
  );
}

/**
 * Copy the nine canonical fields from any syllable-like object.
 * @param {object} syllable
 * @returns {object}
 */
export function syllableFields(syllable) {
  const fields = {};
  for (const key of SYLLABLE_FIELDS) {
    let value = syllable[key];
    if (value === undefined || value === null) {
      if (key === "tone_value") value = syllable.toneValue;
      else if (key === "reading_mark") value = syllable.readingMark;
    }
    fields[key] = value === undefined || value === null ? SYLLABLE_DEFAULTS[key] : value;
  }
  fields.nasalized = Boolean(fields.nasalized);
  return fields;
}

/**
 * Create a frozen canonical syllable.
 *
 * @param {object} [fields]
 * @param {string} [fields.onset]
 * @param {string} [fields.medial]
 * @param {string} [fields.nucleus]
 * @param {string} [fields.coda]
 * @param {boolean} [fields.nasalized]
 * @param {string} [fields.tone]
 * @param {string} [fields.tone_value]
 * @param {string} [fields.reading_mark]
 * @param {string} [fields.raw]
 * @returns {object}
 */
export function createSyllable(fields = {}) {
  const syllable = syllableFields(fields);

  const define = (name, descriptor) => {
    Object.defineProperty(syllable, name, {
      enumerable: false,
      configurable: false,
      ...descriptor,
    });
  };

  for (const [alias, field] of [
    ["toneValue", "tone_value"],
    ["readingMark", "reading_mark"],
  ]) {
    define(alias, { get: () => syllable[field] });
  }

  define("final", { get: () => finalOf(syllable) });
  define("base", { get: () => baseOf(syllable) });
  define("hpp", { get: () => hppOf(syllable) });
  define("hps_ext", { get: () => hppOf(syllable) });
  define("hpsExt", { get: () => hppOf(syllable) });
  define("is_checked", { get: () => isChecked(syllable) });
  define("isChecked", { get: () => isChecked(syllable) });
  define("is_nasal_coda", { get: () => isNasalCoda(syllable) });
  define("isNasalCoda", { get: () => isNasalCoda(syllable) });
  define("is_syllabic_consonant", { get: () => isSyllabicConsonant(syllable) });
  define("isSyllabicConsonant", { get: () => isSyllabicConsonant(syllable) });

  define("withTone", {
    value(tone, toneValue) {
      return createSyllable({
        ...syllableFields(syllable),
        tone,
        tone_value: toneValue === undefined || toneValue === null ? syllable.tone_value : toneValue,
      });
    },
  });
  define("with_tone", { value: (tone, toneValue) => syllable.withTone(tone, toneValue) });

  define("withToneValue", {
    value(toneValue, tone) {
      return createSyllable({
        ...syllableFields(syllable),
        tone: tone === undefined || tone === null ? syllable.tone : tone,
        tone_value: toneValue,
      });
    },
  });
  define("with_tone_value", {
    value: (toneValue, tone) => syllable.withToneValue(toneValue, tone),
  });

  define("withOnset", {
    value(onset) {
      return createSyllable({ ...syllableFields(syllable), onset });
    },
  });
  define("with_onset", { value: (onset) => syllable.withOnset(onset) });

  define("toString", { value: () => hppOf(syllable) });
  define("toJSON", {
    value: () => ({ ...syllableFields(syllable), hpp: hppOf(syllable), hps_ext: hppOf(syllable) }),
  });

  return Object.freeze(syllable);
}
