/**
 * Parsers converting Hakka transcriptions in multiple schemes into the
 * canonical syllable IR.
 */

import { DEFAULT_DIALECT, getDialect } from "../dialects.js";
import {
  CHAO_TO_DIGITS,
  DEFAULT_HPP_DIACRITICS,
  FROM_SUPERSCRIPT_DIGITS,
  TONE_6_TO_8,
  getPhonProfile,
  normalizeScheme,
} from "./schemes.js";
import {
  CHECKED_CODAS,
  HPP_ONSETS,
  SYLLABIC_CONSONANTS,
  createSyllable,
} from "./syllable.js";

export const READING_MARKS = new Set(["-", "=", "+", "*", "@", "?"]);

const TRAILING_TONE_RE = /([0-9]+(?:\*[0-9]*)?|[˩˨˧˦˥]+)$/u;
const IPA_TRAILING_TONE_RE = /([0-9]+(?:\*[0-9]*)?|[0-9]+[a-c]?|[˩˨˧˦˥]+)$/u;
const HPP_DIACRITIC_RE = /([ˊˇˋ+^])$/u;

/** Ordered IPA onset table: [ipa_prefix, hpp_onset]. */
const IPA_ONSETS = Object.freeze([
  ["tʃʰ", "ch"],
  ["tʂʰ", "ch"],
  ["ʧʰ", "ch"],
  ["tɕʰ", "q"],
  ["tsʰ", "c"],
  ["dʑ", "jj"],
  ["dz", "zz"],
  ["tʃ", "zh"],
  ["tʂ", "zh"],
  ["ʧ", "zh"],
  ["tɕ", "j"],
  ["ts", "z"],
  ["pʰ", "p"],
  ["tʰ", "t"],
  ["kʰ", "k"],
  ["ȶʰ", "q"],
  ["cʰ", "q"],
  ["p'", "p"],
  ["t'", "t"],
  ["k'", "k"],
  ["ts'", "c"],
  ["tʃ'", "ch"],
  ["tʂ'", "ch"],
  ["tɕ'", "q"],
  ["b", "bb"],
  ["p", "b"],
  ["d", "dd"],
  ["t", "d"],
  ["ɡ", "gg"],
  ["g", "gg"],
  ["k", "g"],
  ["m", "m"],
  ["n", "n"],
  ["ŋ", "ng"],
  ["ȵ", "nj"],
  ["ɲ", "nj"],
  ["ɳ", "nj"],
  ["f", "f"],
  ["ɸ", "f"],
  ["v", "v"],
  ["ʋ", "v"],
  ["w", "v"],
  ["l", "l"],
  ["ɬ", "sl"],
  ["θ", "th"],
  ["s", "s"],
  ["z", "zz"],
  ["ʃ", "sh"],
  ["ʂ", "sh"],
  ["ʒ", "rh"],
  ["ʐ", "rh"],
  ["ɕ", "x"],
  ["ç", "x"],
  ["ʑ", "jj"],
  ["ȶ", "j"],
  ["c", "j"],
  ["ɟ", "jj"],
  ["ʝ", "r"],
  ["ɣ", "gh"],
  ["h", "h"],
  ["x", "h"],
  ["ɦ", "hh"],
  ["r", "r"],
  ["ɹ", "r"],
]);

const IPA_CODA_MAP = Object.freeze([
  ["ŋ", "ng"],
  ["m", "m"],
  ["n", "n"],
  ["p", "b"],
  ["t", "d"],
  ["k", "g"],
  ["ʔ", "h"],
  ["ˀ", "h"],
]);

const IPA_VOWEL_ATOMS = new Set([
  ..."aeioɔɛæəɤʌɜɘɚɑɐᴀᴇɪɒʊɯuyʉøœɵɿʅɨʮʯ",
]);

const VALID_NUCLEI = new Set([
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

const VALID_MEDIALS = Object.freeze(["i", "u", "y"]);

const IPA_SYLLABIC_CONSONANTS = Object.freeze({
  m: "m",
  n: "n",
  ŋ: "ng",
  ȵ: "nj",
  ɲ: "nj",
  v: "v",
  ʋ: "v",
  l: "l",
});

const IPA_SYLLABIC_CODA_CHARS = new Set(["m", "n", "ŋ", "v", "ʋ"]);

const NJ_FOLDING_DIALECTS = new Set([
  "meixian",
  "changting",
  "xingning",
  "wuhua",
  "dabu-baihou",
  "huiyang-danshui",
  "huiyang-1987",
  "huidong-daling",
  "shenzhen-baoan",
  "hongkong-newterritories",
]);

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

function containsChaoLetter(text) {
  return /[˩˨˧˦˥]/u.test(text);
}

function containsSuperscriptDigit(text) {
  return /[⁰¹²³⁴⁵⁶⁷⁸⁹]/u.test(text);
}

function stripCharacters(text, characters) {
  let start = 0;
  let end = text.length;
  while (start < end && characters.includes(text[start])) start += 1;
  while (end > start && characters.includes(text[end - 1])) end -= 1;
  return text.slice(start, end);
}

function stripTrailingReadingMarks(text) {
  let work = text;
  let mark = "";
  while (work && READING_MARKS.has(work.at(-1))) {
    if (work.at(-1) === "*" && work.length >= 2 && /[0-9]/.test(work.at(-2))) {
      break;
    }
    mark = work.at(-1) + mark;
    work = work.slice(0, -1);
  }
  return { work, mark };
}

/**
 * Split an H++ vowel cluster into `[medial, nucleus, vowelCoda]`.
 * @param {string} vpart
 * @param {boolean} hasConsonantCoda
 * @returns {[string, string, string]}
 */
export function splitVowelCluster(vpart, hasConsonantCoda) {
  if (!vpart) {
    throw new Error("Empty vowel cluster in syllable");
  }

  if (VALID_NUCLEI.has(vpart)) {
    return ["", vpart, ""];
  }

  // 1. No consonant coda: check pure diphthong without a medial.
  if (!hasConsonantCoda) {
    for (const nucleus of ["ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o"]) {
      if (vpart.startsWith(nucleus)) {
        const remainder = vpart.slice(nucleus.length);
        if (remainder === "i" || remainder === "u") {
          return ["", nucleus, remainder];
        }
      }
    }
  }

  // 2. Medial + (nucleus + optional vowel coda).
  for (const medial of VALID_MEDIALS) {
    if (vpart.startsWith(medial) && vpart.length > medial.length) {
      const rest = vpart.slice(medial.length);
      if (VALID_NUCLEI.has(rest)) {
        return [medial, rest, ""];
      }
      if (!hasConsonantCoda) {
        for (const nucleus of ["ee", "ae", "oo", "ii", "er", "oe", "a", "e", "o", "i", "u", "y"]) {
          if (rest.startsWith(nucleus)) {
            const remainder = rest.slice(nucleus.length);
            if (remainder === "i" || remainder === "u") {
              return [medial, nucleus, remainder];
            }
          }
        }
      }
    }
  }

  // 3. Fallback for rare triphthongs / vowel glides (iui, uee, uoe, uoo, ...).
  if (!hasConsonantCoda && vpart.length >= 2 && (vpart.at(-1) === "i" || vpart.at(-1) === "u")) {
    return ["", vpart.slice(0, -1), vpart.at(-1)];
  }
  return ["", vpart, ""];
}

/**
 * Parse a tone-stripped H++ syllable.
 * @param {string} base
 * @returns {{onset: string, medial: string, nucleus: string, coda: string, nasalized: boolean}}
 */
export function parseHpsExtBase(base) {
  if (!base) {
    throw new Error("Empty syllable base");
  }

  // Standalone syllabic consonants (m, n, ng, v) with optional glottal coda.
  if (SYLLABIC_CONSONANTS.has(base)) {
    return { onset: "", medial: "", nucleus: base, coda: "", nasalized: false };
  }
  if (base.endsWith("h") && SYLLABIC_CONSONANTS.has(base.slice(0, -1))) {
    return { onset: "", medial: "", nucleus: base.slice(0, -1), coda: "h", nasalized: false };
  }

  let work = base;
  let onset = "";

  // Strip onset greedily while leaving a non-empty rime.
  for (const candidate of HPP_ONSETS) {
    if (work.startsWith(candidate) && work.length > candidate.length) {
      const remainder = work.slice(candidate.length);
      if (remainder === "h") continue;
      onset = candidate;
      work = remainder;
      break;
    }
  }

  // Strip glottal stop coda before -nn, so -nnh parses cleanly.
  let coda = "";
  if (work.length > 1 && work.endsWith("h")) {
    coda = "h";
    work = work.slice(0, -1);
  }

  // Nasalization suffix -nn.
  let nasalized = false;
  if (work.length > 2 && work.endsWith("nn")) {
    nasalized = true;
    work = work.slice(0, -2);
  }

  // Rime is a syllabic consonant after an onset (hng, hvh, hmh, ...).
  if (SYLLABIC_CONSONANTS.has(work)) {
    return { onset, medial: "", nucleus: work, coda, nasalized };
  }

  // Strip remaining consonant codas when vowels remain before them.
  if (!coda) {
    for (const candidateCoda of ["ng", "m", "n", "b", "d", "g"]) {
      if (work.endsWith(candidateCoda) && work.length > candidateCoda.length) {
        coda = candidateCoda;
        work = work.slice(0, -candidateCoda.length);
        break;
      }
    }
  }

  const [medial, nucleus, vowelCoda] = splitVowelCluster(work, Boolean(coda));
  const finalCoda = coda || vowelCoda;
  return { onset, medial, nucleus, coda: finalCoda, nasalized };
}

/**
 * Resolve `[toneClass, toneValue]` from a numeric tone string.
 * @param {string} rawTone
 * @param {boolean} isChecked
 * @param {object | null} dialectInfo
 * @param {boolean} [forceToneValue]
 * @param {boolean} [allowDialectToneValue]
 * @returns {[string, string]}
 */
export function resolveTonePair(
  rawTone,
  isChecked,
  dialectInfo,
  forceToneValue = false,
  allowDialectToneValue = false,
) {
  if (!rawTone) {
    return ["", ""];
  }

  // Tone sandhi notation: `X*` (unmapped sandhi from tone X) or `X*Y` (tone X -> tone Y).
  if (rawTone.includes("*")) {
    const starIdx = rawTone.indexOf("*");
    const baseTone = rawTone.slice(0, starIdx);
    const targetTone = rawTone.slice(starIdx + 1);
    const lookupTone = targetTone || baseTone;
    const [, toneValue] = resolveTonePair(lookupTone, isChecked, dialectInfo, false, false);
    return [rawTone, toneValue];
  }

  // `0`-prefixed multi-digit codes (e.g. `01` 超陰平) are always tone classes (Chao values use 1-5).
  const isZeroPrefixedClass =
    rawTone.length >= 2 && rawTone[0] === "0" && /^[0-9]+$/.test(rawTone);
  const isKnownClass =
    !forceToneValue &&
    dialectInfo !== null &&
    dialectInfo !== undefined &&
    hasOwn(dialectInfo.tones, rawTone);
  let isValue =
    forceToneValue ||
    (/^[0-9]+$/.test(rawTone) &&
      rawTone.length >= 2 &&
      !isZeroPrefixedClass &&
      !isKnownClass);
  if (
    !isValue &&
    allowDialectToneValue &&
    dialectInfo !== null &&
    dialectInfo !== undefined &&
    dialectInfo.use_tone_value
  ) {
    isValue = true;
  }

  if (isValue) {
    const toneValue = rawTone;
    let toneClass = "";
    if (dialectInfo) {
      const matches = Object.keys(dialectInfo.tones).filter(
        (candidate) => dialectInfo.tones[candidate].value === toneValue,
      );
      if (matches.length === 1) {
        toneClass = matches[0];
      } else if (matches.length > 1) {
        const checkedMatches = matches.filter((candidate) => candidate === "7" || candidate === "8");
        const openMatches = matches.filter((candidate) => candidate !== "7" && candidate !== "8");
        if (isChecked && checkedMatches.length > 0) {
          toneClass = checkedMatches[0];
        } else if (!isChecked && openMatches.length > 0) {
          toneClass = openMatches[0];
        } else {
          toneClass = matches[0];
        }
      }
    }
    return [toneClass, toneValue];
  }

  const toneClass = rawTone;
  const toneValue = dialectInfo ? dialectInfo.toneValueFor(toneClass) : "";
  return [toneClass, toneValue];
}

function parseHpsExt(token, dialectInfo) {
  const raw = String(token).trim();
  if (!raw) {
    throw new Error("Empty syllable token");
  }

  let { work, mark } = stripTrailingReadingMarks(raw);
  work = translateCharacters(work, FROM_SUPERSCRIPT_DIGITS);

  let toneString = "";
  let forceValue = false;
  const toneMatch = TRAILING_TONE_RE.exec(work);
  if (toneMatch) {
    toneString = toneMatch[1];
    if (containsChaoLetter(toneString)) {
      toneString = translateCharacters(toneString, CHAO_TO_DIGITS);
      forceValue = true;
    }
    work = work.slice(0, toneMatch.index);
  }

  const base = work.toLowerCase();
  const parsed = parseHpsExtBase(base);
  const [tone, toneValue] = resolveTonePair(
    toneString,
    CHECKED_CODAS.has(parsed.coda),
    dialectInfo,
    forceValue,
    false,
  );

  return createSyllable({
    ...parsed,
    tone,
    tone_value: toneValue,
    reading_mark: mark,
    raw,
  });
}

/**
 * Return tone-class keys in canonical numeric order, with 0 last.
 * JavaScript reorders integer-like object keys numerically; this restores the
 * source registry's intended order.
 * @param {object} tones
 * @returns {string[]}
 */
function orderedToneClasses(tones) {
  return Object.keys(tones).sort((a, b) => {
    if (a === "0") return 1;
    if (b === "0") return -1;
    const pa = Number.parseInt(a, 10);
    const pb = Number.parseInt(b, 10);
    if (pa !== pb) return pa - pb;
    return a.localeCompare(b);
  });
}

function parseHpsDiacritic(token, dialectInfo) {
  const raw = String(token).trim();
  if (!raw) {
    throw new Error("Empty syllable token");
  }

  let work = raw;
  let diacritic = "";
  const diacriticMatch = HPP_DIACRITIC_RE.exec(work);
  if (diacriticMatch) {
    diacritic = diacriticMatch[1];
    work = work.slice(0, diacriticMatch.index);
  }

  const base = work.toLowerCase();
  const parsed = parseHpsExtBase(base);
  const checked = CHECKED_CODAS.has(parsed.coda);

  const slug = dialectInfo ? dialectInfo.slug : "meixian";
  const phonProfile = getPhonProfile(slug);
  const diacriticMap = phonProfile.hpp_diacritics ?? DEFAULT_HPP_DIACRITICS;

  const candidates = orderedToneClasses(diacriticMap).filter(
    (toneClass) => diacriticMap[toneClass] === diacritic,
  );

  let tone = "";
  if (candidates.length > 0) {
    const checkedCandidates = candidates.filter(
      (candidate) => candidate === "7" || candidate === "8",
    );
    const openCandidates = candidates.filter(
      (candidate) => candidate !== "7" && candidate !== "8",
    );
    if (checked && checkedCandidates.length > 0) {
      tone = checkedCandidates[0];
    } else if (!checked && openCandidates.length > 0) {
      tone = openCandidates[0];
    } else {
      tone = candidates[0];
    }
  }

  const toneValue = dialectInfo && tone ? dialectInfo.toneValueFor(tone) : "";

  return createSyllable({
    ...parsed,
    tone,
    tone_value: toneValue,
    reading_mark: "",
    raw,
  });
}

function parseGd(token, dialectInfo) {
  const raw = String(token).trim();
  if (!raw) {
    throw new Error("Empty syllable token");
  }

  let work = translateCharacters(raw, FROM_SUPERSCRIPT_DIGITS);
  let tone6 = "";
  const toneMatch = TRAILING_TONE_RE.exec(work);
  if (toneMatch) {
    tone6 = toneMatch[1];
    work = work.slice(0, toneMatch.index);
  }

  const base = work.toLowerCase();
  if (base === "m" || base === "n" || base === "ng") {
    const tone = hasOwn(TONE_6_TO_8, tone6) ? TONE_6_TO_8[tone6] : tone6;
    const toneValue = dialectInfo ? dialectInfo.toneValueFor(tone) : "";
    return createSyllable({
      onset: "",
      medial: "",
      nucleus: base,
      coda: "",
      nasalized: false,
      tone,
      tone_value: toneValue,
      reading_mark: "",
      raw,
    });
  }

  // Guangdong `ê` -> `e`, while preserving `e` after z/c/s before m/n/b/d.
  const hasCircumflex = base.includes("ê");
  const clean = base.split("ê").join("e");

  const gdOnsets = [
    "ng",
    "b",
    "p",
    "m",
    "f",
    "v",
    "d",
    "t",
    "n",
    "l",
    "g",
    "k",
    "h",
    "j",
    "q",
    "x",
    "z",
    "c",
    "s",
    "y",
  ];
  let onset = "";
  let rest = clean;
  for (const candidate of gdOnsets) {
    if (clean.startsWith(candidate) && clean.length > candidate.length) {
      onset = candidate;
      rest = clean.slice(candidate.length);
      break;
    }
  }

  if (onset === "y") {
    // y- -> zero onset + i- (yi -> i, yiu -> iu, yan -> ian, yung -> iung).
    onset = "";
    if (!rest.startsWith("i")) {
      rest = `i${rest}`;
    }
  } else if (onset === "j" || onset === "q" || onset === "x") {
    // j/q/x (palatalized before i) -> z/c/s.
    onset = { j: "z", q: "c", x: "s" }[onset];
  } else if (onset === "z" || onset === "c" || onset === "s") {
    // z/c/s + i (apical vowel [ɿ]) -> ii.
    if (rest === "i") {
      rest = "ii";
    } else if (!hasCircumflex && (rest === "em" || rest === "en" || rest === "eb" || rest === "ed")) {
      rest = `ii${rest.slice(1)}`;
    }
  }

  // Accept -p/-t/-k alongside the standard -b/-d/-g spellings.
  if (rest.length > 1 && (rest.endsWith("p") || rest.endsWith("t") || rest.endsWith("k"))) {
    rest = rest.slice(0, -1) + { p: "b", t: "d", k: "g" }[rest.at(-1)];
  }

  const parsed = parseHpsExtBase(onset + rest);
  const tone = hasOwn(TONE_6_TO_8, tone6) ? TONE_6_TO_8[tone6] : tone6;
  const toneValue = dialectInfo ? dialectInfo.toneValueFor(tone) : "";

  return createSyllable({
    ...parsed,
    tone,
    tone_value: toneValue,
    reading_mark: "",
    raw,
  });
}

function parseHkilang(token, dialectInfo) {
  const raw = String(token).trim().replace(/\.+$/u, "");
  if (!raw) {
    throw new Error("Empty syllable token");
  }

  let work = translateCharacters(raw, FROM_SUPERSCRIPT_DIGITS);
  let tone6 = "";
  const toneMatch = TRAILING_TONE_RE.exec(work);
  if (toneMatch) {
    tone6 = toneMatch[1];
    work = work.slice(0, toneMatch.index);
  }

  const decomposed = work.toLowerCase().normalize("NFD");
  let diacMark = "";
  let base = "";
  for (const ch of decomposed) {
    if (
      ch === "\u0300" ||
      ch === "\u0301" ||
      ch === "\u0304" ||
      ch === "\u0306" ||
      ch === "\u030c"
    ) {
      if (!diacMark) diacMark = ch;
      continue;
    }
    base += ch;
  }

  if (!tone6 && diacMark) {
    const isEntering =
      base.length > 1 && (base.endsWith("p") || base.endsWith("t") || base.endsWith("k"));
    if (diacMark === "\u0301") {
      tone6 = "1";
    } else if (diacMark === "\u0304") {
      tone6 = "2";
    } else if (diacMark === "\u0306" || diacMark === "\u030c") {
      tone6 = isEntering ? "5" : "3";
    } else if (diacMark === "\u0300") {
      tone6 = isEntering ? "6" : "4";
    }
  }

  if (base.length > 1 && (base.endsWith("p") || base.endsWith("t") || base.endsWith("k"))) {
    base = base.slice(0, -1) + { p: "b", t: "d", k: "g" }[base.at(-1)];
  }

  // HKILANG marks palatal zero-onsets with `y-` and uses bare `iu` for 歐.
  if (base === "iu") {
    base = "'iu";
  } else if (base.startsWith("y") && base.length > 1) {
    const remainder = base.slice(1);
    base = remainder.startsWith("i") ? remainder : `i${remainder}`;
  }

  const parsed = parseHpsExtBase(base);
  const tone = hasOwn(TONE_6_TO_8, tone6) ? TONE_6_TO_8[tone6] : tone6;
  const toneValue = dialectInfo ? dialectInfo.toneValueFor(tone) : "";

  return createSyllable({
    ...parsed,
    tone,
    tone_value: toneValue,
    reading_mark: "",
    raw,
  });
}

/**
 * Convert a cleaned IPA vowel sequence into an H++ vowel cluster.
 * @param {string} vseq
 * @param {string} onset
 * @param {string} coda
 * @param {string} dialectSlug
 * @returns {string}
 */
export function mapIpaVowels(vseq, onset, coda, dialectSlug) {
  const phonProfile = getPhonProfile(dialectSlug);
  let sequence = vseq;

  // Changting diphthong `əɯ` -> `eu` (`iəɯ` -> `iu`).
  if (sequence.includes("əɯ")) {
    sequence = sequence.split("iəɯ").join("iu").split("əɯ").join("eu");
  }
  if (sequence.includes("ɐɯ")) {
    sequence = sequence.split("ɐɯ").join("eu");
  }
  if (sequence.includes("ɑɔ")) {
    sequence = sequence.split("ɑɔ").join("au");
  }

  // Dabu Baihou `oŋ/ok` -> `ung/ug` vs `ɔŋ/ɔk` -> `ong/og`.
  if (phonProfile.ung_as_ong && (coda === "ng" || coda === "g")) {
    if (sequence === "o") return "u";
    if (sequence === "io") return "iu";
    if (sequence === "ɔ") return "o";
    if (sequence === "iɔ") return "io";
    if (sequence === "uɔ") return "uo";
  }

  // Meixian / Sixian `[ə]` after z/c/s before m/n/b/d -> `ii`.
  if (
    phonProfile.ii_closed_as_schwa &&
    sequence === "ə" &&
    (onset === "z" || onset === "c" || onset === "s") &&
    (coda === "m" || coda === "n" || coda === "b" || coda === "d")
  ) {
    return "ii";
  }

  let output = "";
  for (const char of sequence) {
    if (char === "ɿ" || char === "ʅ" || char === "ɨ" || char === "ʮ" || char === "ʯ") {
      output += "ii";
    } else if (char === "æ") {
      output += phonProfile.ee_ipa === "æ" ? "ee" : "ae";
    } else if (char === "ɛ") {
      output += phonProfile.ee_ipa === "ɛ" ? "ee" : "e";
    } else if (char === "ɔ") {
      output += phonProfile.o_oo_contrast ? "oo" : "o";
    } else if (
      char === "ə" ||
      char === "ɤ" ||
      char === "ʌ" ||
      char === "ɜ" ||
      char === "ɘ" ||
      char === "ɚ"
    ) {
      output += "er";
    } else if (char === "ɑ" || char === "ɐ" || char === "ᴀ" || char === "a") {
      output += "a";
    } else if (char === "ɪ" || char === "i") {
      output += "i";
    } else if (char === "ᴇ" || char === "e") {
      output += "e";
    } else if (char === "ɒ" || char === "o") {
      output += "o";
    } else if (char === "ʊ" || char === "ɯ" || char === "u") {
      output += "u";
    } else if (char === "y" || char === "ʉ") {
      output += "y";
    } else if (char === "ø" || char === "œ" || char === "ɵ") {
      output += "oe";
    }
  }
  return output;
}

function parseIpa(token, dialectInfo, forceToneValue = false) {
  const raw = String(token).trim();
  if (!raw) {
    throw new Error("Empty IPA token");
  }

  let work = stripCharacters(raw, "[]/ ");
  work = work.split("`").join("");

  let mark = "";
  ({ work, mark } = stripTrailingReadingMarks(work));

  const hadSuperscript = containsSuperscriptDigit(work);
  work = translateCharacters(work, FROM_SUPERSCRIPT_DIGITS);

  let toneString = "";
  let forceValue = forceToneValue || hadSuperscript;
  const toneMatch = IPA_TRAILING_TONE_RE.exec(work);
  if (toneMatch) {
    toneString = toneMatch[1];
    if (containsChaoLetter(toneString)) {
      toneString = translateCharacters(toneString, CHAO_TO_DIGITS);
      forceValue = true;
    }
    work = work.slice(0, toneMatch.index);
  }

  // Decompose precomposed nasalized vowels (ã -> a + combining tilde),
  // restoring `ç` because NFD would otherwise split it.
  work = work.normalize("NFD").split("c\u0327").join("ç");

  // Vowel nasalization: combining tilde or superscript n.
  const nasalized = work.includes("\u0303") || work.includes("ⁿ");
  work = work.split("\u0303").join("").split("ⁿ").join("");

  // Normalize aspiration apostrophes and remove non-phonemic modifiers.
  work = work
    .split("‘")
    .join("'")
    .split("ʻ")
    .join("'")
    .split("’")
    .join("'");
  work = work.split("\u0361").join(""); // tie bar
  work = work.split("\u032F").join(""); // non-syllabic arch
  work = work.split("\u031C").join(""); // less rounded
  work = work.split("\u030A").join(""); // voiceless ring
  work = work.split("\u0307").join(""); // overdot
  work = work.split("\u0304").join(""); // macron
  work = work.split("ː").join("").split("ˑ").join("").split("̚").join("");
  // Superscript micro-glides.
  work = work.split("ᵘ").join("u").split("ᶠ").join("").split("ᵗ").join("");

  const hasSyllabicMark = work.includes("\u0329") || work.includes("\u030D");
  work = work.split("\u0329").join("").split("\u030D").join("");

  if (!work) {
    throw new Error(`IPA token '${raw}' has no segmental content`);
  }

  // Initial glottal stop: non-phonemic before syllabic nasals, but an
  // explicit H++ glottal onset before vowels.
  let explicitGlottal = false;
  if (work.startsWith("ʔ") && work.length > 1) {
    const afterGlottal = work.slice(1);
    if (["m", "n", "ŋ", "ȵ", "ɲ", "v", "ʋ"].includes(afterGlottal)) {
      work = afterGlottal;
    } else {
      explicitGlottal = true;
      work = afterGlottal;
    }
  }

  // Standalone syllabic consonant, optionally with a glottal/stop coda.
  if (hasOwn(IPA_SYLLABIC_CONSONANTS, work) && (work !== "l" || hasSyllabicMark)) {
    const nucleus = IPA_SYLLABIC_CONSONANTS[work];
    const [tone, toneValue] = resolveTonePair(toneString, false, dialectInfo, forceValue, true);
    return createSyllable({
      onset: "",
      medial: "",
      nucleus,
      coda: "",
      nasalized,
      tone,
      tone_value: toneValue,
      reading_mark: mark,
      raw,
    });
  }

  const slug = dialectInfo ? dialectInfo.slug : "meixian";

  // IPA palatal glide `j` before vowels / syllabic nasals -> zero-onset i-.
  let core = work;
  if (!explicitGlottal && core.startsWith("j") && core.length > 1) {
    const afterJ = core.slice(1);
    const hasVowel = [...afterJ].some((char) => IPA_VOWEL_ATOMS.has(char));
    if (hasVowel || afterJ === "m" || afterJ === "n" || afterJ === "ŋ") {
      core = afterJ.startsWith("i") ? afterJ : `i${afterJ}`;
    }
  }

  // Strip IPA consonant coda before onset check.
  let coda = "";
  if (core.endsWith("ɡʔ") && core.length > 2) {
    coda = "h";
    core = core.slice(0, -2);
  } else {
    for (const [ipaCoda, hppCoda] of IPA_CODA_MAP) {
      if (core.endsWith(ipaCoda) && core.length > ipaCoda.length) {
        const remainder = core.slice(0, -ipaCoda.length);
        const remainderHasVowel = [...remainder].some((char) => IPA_VOWEL_ATOMS.has(char));
        const remainderIsSyllabic = hasOwn(IPA_SYLLABIC_CONSONANTS, remainder);
        const remainderEndsNasal =
          remainder.length >= 2 && IPA_SYLLABIC_CODA_CHARS.has(remainder.at(-1));
        if (remainderHasVowel || remainderIsSyllabic || remainderEndsNasal) {
          coda = hppCoda;
          core = remainder;
          break;
        }
      }
    }
  }

  // Standalone syllabic consonant with coda (ŋʔ7, nʔ8, ʋʔ8, ...).
  if (hasOwn(IPA_SYLLABIC_CONSONANTS, core) && (core !== "l" || hasSyllabicMark)) {
    const nucleus = IPA_SYLLABIC_CONSONANTS[core];
    const [tone, toneValue] = resolveTonePair(
      toneString,
      CHECKED_CODAS.has(coda),
      dialectInfo,
      forceValue,
      true,
    );
    return createSyllable({
      onset: "",
      medial: "",
      nucleus,
      coda,
      nasalized,
      tone,
      tone_value: toneValue,
      reading_mark: mark,
      raw,
    });
  }

  // Parse IPA onset only when the remainder contains a vowel or syllabic C.
  let onset = explicitGlottal ? "'" : "";
  let rest = core;
  if (!explicitGlottal) {
    for (const [ipaPrefix, hppOnset] of IPA_ONSETS) {
      if (core.startsWith(ipaPrefix) && core.length > ipaPrefix.length) {
        const remainder = core.slice(ipaPrefix.length);
        const remainderHasVowel = [...remainder].some((char) => IPA_VOWEL_ATOMS.has(char));
        if (
          remainderHasVowel ||
          remainder === "m" ||
          remainder === "n" ||
          remainder === "ŋ" ||
          remainder === "v" ||
          remainder === "ʋ"
        ) {
          onset = hppOnset;
          rest = remainder;
          break;
        }
      }
    }
  }

  // All ten curated core dialects fold palatal nasal ȵ/ɲ into ng.
  if (onset === "nj" && NJ_FOLDING_DIALECTS.has(slug)) {
    onset = "ng";
  }

  // Syllabic consonant after an onset (lʋ̩2, hʋʔ8, hmʔ7, ...).
  if (rest === "m" || rest === "n" || rest === "ŋ" || rest === "v" || rest === "ʋ") {
    const nucleus = IPA_SYLLABIC_CONSONANTS[rest];
    const [tone, toneValue] = resolveTonePair(
      toneString,
      CHECKED_CODAS.has(coda),
      dialectInfo,
      forceValue,
      true,
    );
    return createSyllable({
      onset,
      medial: "",
      nucleus,
      coda,
      nasalized,
      tone,
      tone_value: toneValue,
      reading_mark: mark,
      raw,
    });
  }

  const vowelCluster = mapIpaVowels(rest, onset, coda, slug);
  if (!vowelCluster) {
    throw new Error(`Could not parse vowel nucleus from IPA '${raw}'`);
  }

  const [medial, nucleus, vowelCoda] = splitVowelCluster(vowelCluster, Boolean(coda));
  const finalCoda = coda || vowelCoda;
  const [tone, toneValue] = resolveTonePair(
    toneString,
    CHECKED_CODAS.has(finalCoda),
    dialectInfo,
    forceValue,
    true,
  );

  return createSyllable({
    onset,
    medial,
    nucleus,
    coda: finalCoda,
    nasalized,
    tone,
    tone_value: toneValue,
    reading_mark: mark,
    raw,
  });
}

function resolveParseArguments(schemeOrOptions, dialect) {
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
 * Parse a single Hakka syllable from `scheme` into canonical IR.
 *
 * @param {string} text
 * @param {string} [scheme="hpp"]
 * @param {string | null} [dialect="huiyang"]
 * @returns {object}
 */
export function parseSyllable(text, scheme = "hpp", dialect = DEFAULT_DIALECT) {
  const resolved = resolveParseArguments(scheme, dialect);
  const canonicalScheme = normalizeScheme(resolved.scheme);
  const dialectInfo = resolved.dialect ? getDialect(resolved.dialect) : null;

  if (canonicalScheme === "hpp") {
    return parseHpsExt(text, dialectInfo);
  }
  if (canonicalScheme === "hpp_diacritic") {
    return parseHpsDiacritic(text, dialectInfo);
  }
  if (canonicalScheme === "ipa" || canonicalScheme === "ipa_value" || canonicalScheme === "ipa_chao") {
    return parseIpa(text, dialectInfo, canonicalScheme !== "ipa");
  }
  if (canonicalScheme === "gd") {
    return parseGd(text, dialectInfo);
  }
  if (canonicalScheme === "hkilang" || canonicalScheme === "hkilang_numeric") {
    return parseHkilang(text, dialectInfo);
  }
  throw new Error(`Unsupported scheme for parsing: '${resolved.scheme}'`);
}

/**
 * Parse a whitespace- or hyphen-separated sequence of syllables.
 *
 * @param {string} text
 * @param {string} [scheme="hpp"]
 * @param {string | null} [dialect="huiyang"]
 * @returns {object[]}
 */
export function parseSyllables(text, scheme = "hpp", dialect = DEFAULT_DIALECT) {
  const resolved = resolveParseArguments(scheme, dialect);
  const tokens = String(text)
    .trim()
    .split(/[\s\-]+/u)
    .filter(Boolean);
  return tokens.map((token) => parseSyllable(token, resolved.scheme, resolved.dialect));
}
