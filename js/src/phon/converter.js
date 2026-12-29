/**
 * Formatters and bidirectional converters between Hakka phonetic schemes.
 */

import { DEFAULT_DIALECT, getDialect } from "../dialects.js";
import { parseSyllables } from "./parser.js";
import {
  DEFAULT_HPP_DIACRITICS,
  DIGITS_TO_CHAO,
  SUPERSCRIPT_DIGITS,
  TONE_8_TO_6,
  getPhonProfile,
  normalizeScheme,
} from "./schemes.js";
import {
  baseOf,
  createSyllable,
  hppOf,
  isSyllabicConsonant,
  syllableFields,
} from "./syllable.js";

const ONSET_TO_IPA_BASE = Object.freeze({
  "": "",
  b: "p",
  p: "pʰ",
  bb: "b",
  m: "m",
  f: "f",
  v: "v",
  d: "t",
  t: "tʰ",
  dd: "d",
  n: "n",
  l: "l",
  r: "ʝ",
  g: "k",
  k: "kʰ",
  gg: "ɡ",
  gh: "ɣ",
  ng: "ŋ",
  nj: "ȵ",
  h: "h",
  hh: "ɦ",
  z: "ts",
  c: "tsʰ",
  s: "s",
  zz: "z",
  j: "tɕ",
  q: "tɕʰ",
  jj: "ʑ",
  sl: "ɬ",
  th: "θ",
  "'": "ʔ",
});

const CODA_TO_IPA = Object.freeze({
  "": "",
  i: "i",
  u: "u",
  m: "m",
  n: "n",
  ng: "ŋ",
  b: "p",
  d: "t",
  g: "k",
  h: "ʔ",
});

const SYLLABIC_CONSONANT_IPA = Object.freeze({
  m: "m̩",
  n: "n̩",
  ng: "ŋ̍",
  v: "v̩",
});

function hasOwn(object, key) {
  return Object.hasOwn(object, key);
}

function translateCharacters(text, table) {
  let output = "";
  for (const char of text) {
    output += hasOwn(table, char) ? table[char] : char;
  }
  return output;
}

function onsetToIpa(onset, dialectSlug) {
  const phonProfile = getPhonProfile(dialectSlug);
  if (onset === "zh" || onset === "ch" || onset === "sh" || onset === "rh") {
    if (phonProfile.sibilant_series === "retroflex") {
      return { zh: "tʂ", ch: "tʂʰ", sh: "ʂ", rh: "ʐ" }[onset];
    }
    return { zh: "tʃ", ch: "tʃʰ", sh: "ʃ", rh: "ʒ" }[onset];
  }
  if (onset === "x") {
    return phonProfile.x_ipa;
  }
  return hasOwn(ONSET_TO_IPA_BASE, onset) ? ONSET_TO_IPA_BASE[onset] : onset;
}

function formatIpaSegments(syllable, dialectSlug) {
  const phonProfile = getPhonProfile(dialectSlug);

  if (isSyllabicConsonant(syllable)) {
    return SYLLABIC_CONSONANT_IPA[syllable.nucleus];
  }

  const onsetIpa = onsetToIpa(syllable.onset, dialectSlug);

  // Special syllabic consonant with an onset (e.g. l + v).
  if (
    (syllable.nucleus === "m" ||
      syllable.nucleus === "n" ||
      syllable.nucleus === "ng" ||
      syllable.nucleus === "v") &&
    !syllable.medial &&
    !syllable.coda
  ) {
    return onsetIpa + SYLLABIC_CONSONANT_IPA[syllable.nucleus];
  }

  const medialIpa = { "": "", i: "i", u: "u", y: "y" }[syllable.medial] ?? syllable.medial;

  // Changting `eu` -> `əɯ` and `iu` -> `iəɯ`.
  if (phonProfile.eu_ipa === "əɯ") {
    if (syllable.medial === "" && syllable.nucleus === "e" && syllable.coda === "u") {
      return `${onsetIpa}əɯ`;
    }
    if (syllable.medial === "i" && syllable.nucleus === "u" && syllable.coda === "") {
      return `${onsetIpa}iəɯ`;
    }
  }

  let nucleusIpa;
  if (
    phonProfile.ung_as_ong &&
    syllable.nucleus === "u" &&
    (syllable.coda === "ng" || syllable.coda === "g")
  ) {
    nucleusIpa = "o";
  } else if (syllable.nucleus === "ii") {
    if (
      phonProfile.ii_closed_as_schwa &&
      (syllable.coda === "m" ||
        syllable.coda === "n" ||
        syllable.coda === "b" ||
        syllable.coda === "d")
    ) {
      nucleusIpa = "ə";
    } else if (
      syllable.onset === "zh" ||
      syllable.onset === "ch" ||
      syllable.onset === "sh" ||
      syllable.onset === "rh"
    ) {
      nucleusIpa = phonProfile.ii_post_sibilant;
    } else {
      nucleusIpa = "ɿ";
    }
  } else if (syllable.nucleus === "a") {
    nucleusIpa = phonProfile.a_ipa;
  } else if (syllable.nucleus === "e") {
    nucleusIpa = phonProfile.e_ipa;
  } else if (syllable.nucleus === "ee") {
    nucleusIpa = phonProfile.ee_ipa;
  } else if (syllable.nucleus === "ae") {
    nucleusIpa = "æ";
  } else if (syllable.nucleus === "o") {
    nucleusIpa = phonProfile.o_ipa;
  } else if (syllable.nucleus === "oo") {
    nucleusIpa = "ɔ";
  } else if (syllable.nucleus === "er") {
    nucleusIpa = "ə";
  } else if (syllable.nucleus === "y") {
    nucleusIpa = "y";
  } else if (syllable.nucleus === "oe") {
    nucleusIpa = "œ";
  } else {
    nucleusIpa = syllable.nucleus;
  }

  if (syllable.nasalized) {
    nucleusIpa += "\u0303";
  }

  const codaIpa = hasOwn(CODA_TO_IPA, syllable.coda) ? CODA_TO_IPA[syllable.coda] : syllable.coda;
  return `${onsetIpa}${medialIpa}${nucleusIpa}${codaIpa}`;
}

function mapTone8To6(tone) {
  if (tone.includes("*")) {
    const starIdx = tone.indexOf("*");
    const baseTone = tone.slice(0, starIdx);
    const targetTone = tone.slice(starIdx + 1);
    const mappedBase = hasOwn(TONE_8_TO_6, baseTone) ? TONE_8_TO_6[baseTone] : baseTone;
    const mappedTarget = targetTone
      ? hasOwn(TONE_8_TO_6, targetTone)
        ? TONE_8_TO_6[targetTone]
        : targetTone
      : "";
    return `${mappedBase}*${mappedTarget}`;
  }
  return hasOwn(TONE_8_TO_6, tone) ? TONE_8_TO_6[tone] : tone;
}

function formatGd(syllable) {
  const tone6 = mapTone8To6(syllable.tone);
  if (isSyllabicConsonant(syllable)) {
    return `${syllable.nucleus}${tone6}`;
  }

  let { onset, medial, nucleus } = syllable;
  const { coda } = syllable;

  // 1. Zero onset with i medial/nucleus -> y onset.
  if (onset === "" && (medial === "i" || nucleus === "i")) {
    onset = "y";
    if (medial === "i") medial = "";
  } else if ((onset === "z" || onset === "c" || onset === "s") && (medial === "i" || nucleus === "i")) {
    // 2. z/c/s + i (palatalized) -> j/q/x.
    onset = { z: "j", c: "q", s: "x" }[onset];
  } else if ((onset === "z" || onset === "c" || onset === "s") && nucleus === "ii") {
    // 3. Open ii -> i; closed iim/iin/iib/iid -> em/en/eb/ed.
    nucleus = coda === "m" || coda === "n" || coda === "b" || coda === "d" ? "e" : "i";
  } else if (nucleus === "e") {
    // 4. [ɛ] (`e` in Meixian) -> ê.
    nucleus = "ê";
  }

  // Normalize H++ vowels outside the GD core gracefully.
  if (nucleus === "ee") {
    nucleus = "ê";
  } else if (nucleus === "oo") {
    nucleus = "o";
  } else if (nucleus === "er") {
    nucleus = "e";
  }

  const nasal = syllable.nasalized ? "nn" : "";
  return `${onset}${medial}${nucleus}${coda}${nasal}${tone6}`;
}

const HKILANG_TONE_MARKS = Object.freeze({
  1: "\u0301",
  "01": "\u0301",
  2: "\u0304",
  3: "\u0306",
  4: "\u0306",
  5: "\u0300",
  6: "\u0300",
  7: "\u0306",
  8: "\u0300",
});

function formatHkilangNumeric(syllable) {
  const tone6 = mapTone8To6(syllable.tone);
  if (isSyllabicConsonant(syllable)) {
    return `${syllable.nucleus}${tone6}`;
  }

  const coda = { b: "p", d: "t", g: "k" }[syllable.coda] ?? syllable.coda;
  const nasal = syllable.nasalized ? "nn" : "";

  let { onset, medial, nucleus } = syllable;

  if (onset === "'") {
    // Glottal zero-onset ('iu1 歐) -> bare iu1 in HKILANG.
    onset = "";
  } else if (onset === "" && (medial === "i" || nucleus === "i")) {
    // Palatal zero-onset (id7 / iu1 / ia2 / iung5) -> yit5 / yiu1 / ya2 / yung4.
    onset = "y";
    if (medial === "i" && !(nucleus === "u" && coda === "")) {
      medial = "";
    }
  }

  return `${onset}${medial}${nucleus}${coda}${nasal}${tone6}`;
}

function formatHkilang(syllable) {
  let lookupTone = syllable.tone;
  if (lookupTone.includes("*")) {
    const starIdx = lookupTone.indexOf("*");
    const baseTone = lookupTone.slice(0, starIdx);
    const targetTone = lookupTone.slice(starIdx + 1);
    lookupTone = targetTone || baseTone;
  }
  const mark = hasOwn(HKILANG_TONE_MARKS, lookupTone) ? HKILANG_TONE_MARKS[lookupTone] : "";

  if (isSyllabicConsonant(syllable)) {
    const nuc = syllable.nucleus;
    if (!mark || !nuc) return nuc;
    return `${nuc[0]}${mark}${nuc.slice(1)}`.normalize("NFC");
  }

  const coda = { b: "p", d: "t", g: "k" }[syllable.coda] ?? syllable.coda;
  const nasal = syllable.nasalized ? "nn" : "";

  let { onset, medial } = syllable;
  const { nucleus } = syllable;

  if (onset === "'") {
    onset = "";
  } else if (onset === "" && (medial === "i" || nucleus === "i")) {
    onset = "y";
    if (medial === "i" && !(nucleus === "u" && coda === "")) {
      medial = "";
    }
  }

  if (!mark) {
    return `${onset}${medial}${nucleus}${coda}${nasal}`;
  }

  if (coda === "" && ((medial === "i" && nucleus === "u") || (medial === "u" && nucleus === "i"))) {
    return `${onset}${medial}${mark}${nucleus}${coda}${nasal}`.normalize("NFC");
  }
  if (nucleus) {
    return `${onset}${medial}${nucleus[0]}${mark}${nucleus.slice(1)}${coda}${nasal}`.normalize("NFC");
  }
  return `${onset}${medial}${coda}${nasal}`;
}

function formatHpsDiacritic(syllable, dialectSlug) {
  const phonProfile = getPhonProfile(dialectSlug);
  const diacriticMap = phonProfile.hpp_diacritics ?? DEFAULT_HPP_DIACRITICS;
  let lookupTone = syllable.tone;
  if (lookupTone.includes("*")) {
    const starIdx = lookupTone.indexOf("*");
    const baseTone = lookupTone.slice(0, starIdx);
    const targetTone = lookupTone.slice(starIdx + 1);
    lookupTone = targetTone || baseTone;
  }
  const diacritic = hasOwn(diacriticMap, lookupTone) ? diacriticMap[lookupTone] : "";
  return `${baseOf(syllable)}${diacritic}`;
}

function resolveFormatArguments(schemeOrOptions, dialect) {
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
 * Format a syllable into the requested transcription scheme.
 *
 * @param {object} syllable
 * @param {string} [scheme="hpp"]
 * @param {string | null} [dialect="huiyang"]
 * @returns {string}
 */
export function formatSyllable(syllable, scheme = "hpp", dialect = DEFAULT_DIALECT) {
  const resolved = resolveFormatArguments(scheme, dialect);
  const canonicalScheme = normalizeScheme(resolved.scheme);
  const dialectInfo = resolved.dialect ? getDialect(resolved.dialect) : null;
  const slug = dialectInfo ? dialectInfo.slug : "meixian";

  const normalized = createSyllable(syllableFields(syllable));

  if (canonicalScheme === "hpp") {
    return hppOf(normalized);
  }
  if (canonicalScheme === "hpp_diacritic") {
    return formatHpsDiacritic(normalized, slug);
  }
  if (canonicalScheme === "gd") {
    return formatGd(normalized);
  }
  if (canonicalScheme === "hkilang") {
    return formatHkilang(normalized);
  }
  if (canonicalScheme === "hkilang_numeric") {
    return formatHkilangNumeric(normalized);
  }

  const segmentalIpa = formatIpaSegments(normalized, slug);
  if (canonicalScheme === "ipa") {
    const tonePart = normalized.tone || normalized.tone_value;
    return `${segmentalIpa}${tonePart}${normalized.reading_mark}`;
  }

  // Tone-value lookup: an explicit tone_value takes precedence (e.g. sandhi).
  let toneValue = normalized.tone_value;
  if (!toneValue && dialectInfo && normalized.tone) {
    if (normalized.tone.includes("*")) {
      const starIdx = normalized.tone.indexOf("*");
      const baseTone = normalized.tone.slice(0, starIdx);
      const targetTone = normalized.tone.slice(starIdx + 1);
      toneValue = dialectInfo.toneValueFor(targetTone || baseTone);
    } else {
      toneValue = dialectInfo.toneValueFor(normalized.tone);
    }
  }

  if (canonicalScheme === "ipa_value") {
    const superscript = toneValue
      ? translateCharacters(toneValue, SUPERSCRIPT_DIGITS)
      : translateCharacters(normalized.tone, SUPERSCRIPT_DIGITS);
    return `${segmentalIpa}${superscript}${normalized.reading_mark}`;
  }
  if (canonicalScheme === "ipa_chao") {
    const chao = toneValue
      ? translateCharacters(toneValue, DIGITS_TO_CHAO)
      : normalized.tone;
    return `${segmentalIpa}${chao}${normalized.reading_mark}`;
  }

  throw new Error(`Unsupported output scheme: '${resolved.scheme}'`);
}

function resolveConvertArguments(srcOrOptions, dst, dialect, sep) {
  if (srcOrOptions !== null && typeof srcOrOptions === "object") {
    const options = srcOrOptions;
    return {
      src: options.src ?? options.from ?? "hpp",
      dst: options.dst ?? options.to ?? "ipa",
      dialect: Object.hasOwn(options, "dialect") ? options.dialect : DEFAULT_DIALECT,
      sep: options.sep ?? " ",
    };
  }
  return {
    src: srcOrOptions ?? "hpp",
    dst: dst ?? "ipa",
    dialect: dialect === undefined ? DEFAULT_DIALECT : dialect,
    sep: sep ?? " ",
  };
}

/**
 * Convert a whitespace-separated Hakka transcription between schemes.
 *
 * @param {string} text
 * @param {string} [src="hpp"]
 * @param {string} [dst="ipa"]
 * @param {string | null} [dialect="huiyang"]
 * @param {string} [sep=" "]
 * @returns {string}
 */
export function convert(text, src = "hpp", dst = "ipa", dialect = DEFAULT_DIALECT, sep = " ") {
  const resolved = resolveConvertArguments(src, dst, dialect, sep);
  const syllables = parseSyllables(text, resolved.src, resolved.dialect);
  return syllables
    .map((syllable) => formatSyllable(syllable, resolved.dst, resolved.dialect))
    .join(resolved.sep);
}
