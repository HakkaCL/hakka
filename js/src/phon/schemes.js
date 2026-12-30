/**
 * Supported Hakka romanization / transcription schemes and dialect phonetic
 * profiles.
 */

/** Canonical scheme names understood by all conversion APIs. */
export const CANONICAL_SCHEMES = Object.freeze([
  "hpp",
  "hpp_diacritic",
  "ipa",
  "ipa_value",
  "ipa_chao",
  "gd",
  "hkilang",
  "hkilang_numeric",
]);

/** Accepted aliases -> canonical scheme name. */
export const SCHEME_ALIASES = Object.freeze({
  hpp: "hpp",
  hakka_pinyin: "hpp",
  pinyin: "hpp",
  hpp_diacritic: "hpp_diacritic",
  diacritic: "hpp_diacritic",
  ipa: "ipa",
  ipa_value: "ipa_value",
  "ipa-value": "ipa_value",
  ipa_numeric: "ipa_value",
  ipa_chao: "ipa_chao",
  "ipa-chao": "ipa_chao",
  chao: "ipa_chao",
  gd: "gd",
  guangdong: "gd",
  gd_pinyin: "gd",
  "gd-pinyin": "gd",
  meixian_pinyin: "gd",
  hkilang: "hkilang",
  hkilang_diacritic: "hkilang",
  "hkilang-diacritic": "hkilang",
  hk: "hkilang",
  hk_assoc: "hkilang",
  hkilang_numeric: "hkilang_numeric",
  "hkilang-numeric": "hkilang_numeric",
  hk_numeric: "hkilang_numeric",
  hkilang_num: "hkilang_numeric",
});

/** Tone 1-6 (Guangdong / HKILANG) <-> canonical 1-8 tone classes. */
export const TONE_6_TO_8 = Object.freeze({
  1: "1",
  2: "2",
  3: "3",
  4: "5",
  5: "7",
  6: "8",
  0: "0",
  "01": "1",
  "": "",
});

/** Canonical 1-8 tone classes <-> tone 1-6 (Guangdong / HKILANG). */
export const TONE_8_TO_6 = Object.freeze({
  1: "1",
  2: "2",
  3: "3",
  4: "3",
  5: "4",
  6: "4",
  7: "5",
  8: "6",
  0: "0",
  "01": "1",
  "": "",
});

export const SUPERSCRIPT_DIGITS = Object.freeze({
  0: "⁰",
  1: "¹",
  2: "²",
  3: "³",
  4: "⁴",
  5: "⁵",
  6: "⁶",
  7: "⁷",
  8: "⁸",
  9: "⁹",
});

export const FROM_SUPERSCRIPT_DIGITS = Object.freeze({
  "⁰": "0",
  "¹": "1",
  "²": "2",
  "³": "3",
  "⁴": "4",
  "⁵": "5",
  "⁶": "6",
  "⁷": "7",
  "⁸": "8",
  "⁹": "9",
});

export const CHAO_TO_DIGITS = Object.freeze({
  "˩": "1",
  "˨": "2",
  "˧": "3",
  "˦": "4",
  "˥": "5",
});

export const DIGITS_TO_CHAO = Object.freeze({
  1: "˩",
  2: "˨",
  3: "˧",
  4: "˦",
  5: "˥",
});

export const DEFAULT_HPP_DIACRITICS = Object.freeze({
  1: "",
  2: "ˇ",
  3: "ˋ",
  4: "ˋ",
  5: "^",
  6: "+",
  7: "ˋ",
  8: "",
  0: "",
});

export const SIXIAN_DIACRITICS = Object.freeze({
  1: "ˊ",
  2: "ˇ",
  3: "ˋ",
  5: "",
  6: "",
  7: "ˋ",
  8: "",
});

export const HAILU_DIACRITICS = Object.freeze({
  1: "ˋ",
  2: "",
  3: "ˊ",
  5: "ˇ",
  6: "+",
  7: "",
  8: "ˋ",
});

export const DABU_TW_DIACRITICS = Object.freeze({
  1: "+",
  "01": "ˊ",
  2: "ˇ",
  3: "^",
  5: "ˋ",
  7: "^",
  8: "ˋ",
});

export const RAOPING_DIACRITICS = Object.freeze({
  1: "ˇ",
  2: "",
  3: "ˋ",
  5: "ˊ",
  7: "ˋ",
  8: "",
});

export const ZHAOAN_DIACRITICS = Object.freeze({
  1: "ˇ",
  2: "ˋ",
  3: "^",
  5: "",
  7: "ˊ",
  8: "ˋ",
});

export const CHANGTING_DIACRITICS = Object.freeze({
  1: "+",
  2: "ˊ",
  3: "ˋ",
  5: "^",
  6: "ˇ",
});

/**
 * @typedef {object} DialectPhonProfile
 * @property {string} slug
 * @property {string} sibilant_series
 * @property {string} o_ipa
 * @property {string} e_ipa
 * @property {string} ee_ipa
 * @property {boolean} o_oo_contrast
 * @property {boolean} ii_closed_as_schwa
 * @property {string} ii_post_sibilant
 * @property {string} x_ipa
 * @property {boolean} ung_as_ong
 * @property {string} a_ipa
 * @property {string} eu_ipa
 * @property {Readonly<Record<string, string>> | null} hpp_diacritics
 */

const PROFILE_DEFAULTS = Object.freeze({
  sibilant_series: "postalveolar",
  o_ipa: "ɔ",
  e_ipa: "e",
  ee_ipa: "ɛ",
  o_oo_contrast: false,
  ii_closed_as_schwa: false,
  ii_post_sibilant: "ʅ",
  x_ipa: "ɕ",
  ung_as_ong: false,
  a_ipa: "a",
  eu_ipa: "eu",
  hpp_diacritics: null,
});

function profile(slug, overrides = {}) {
  return Object.freeze({ slug, ...PROFILE_DEFAULTS, ...overrides });
}

/** Dialect-specific IPA realization details. */
export const DIALECT_PHON_PROFILES = Object.freeze({
  huiyang: profile("huiyang", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  meixian: profile("meixian", {
    o_ipa: "ɔ",
    e_ipa: "e",
    ii_closed_as_schwa: true,
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  changting: profile("changting", {
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    o_oo_contrast: true,
    ii_post_sibilant: "ɨ",
    a_ipa: "ɑ",
    eu_ipa: "əɯ",
    hpp_diacritics: CHANGTING_DIACRITICS,
  }),
  xingning: profile("xingning", {
    sibilant_series: "retroflex",
    o_ipa: "ɔ",
    e_ipa: "e",
    ii_post_sibilant: "ʅ",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  wuhua: profile("wuhua", {
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    ii_post_sibilant: "ʅ",
    hpp_diacritics: {
      1: "",
      2: "ˊ",
      3: "ˋ",
      5: "^",
      7: "ˋ",
      8: "",
    },
  }),
  "dabu-baihou": profile("dabu-baihou", {
    sibilant_series: "postalveolar",
    o_ipa: "ɔ",
    e_ipa: "e",
    ee_ipa: "æ",
    x_ipa: "ç",
    ung_as_ong: true,
    ii_post_sibilant: "ʅ",
    hpp_diacritics: {
      1: "ˊ",
      2: "ˇ",
      3: "ˋ",
      5: "^",
      7: "ˋ",
      8: "",
    },
  }),
  "huiyang-danshui": profile("huiyang-danshui", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  "huiyang-1987": profile("huiyang-1987", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  "huidong-daling": profile("huidong-daling", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  "shenzhen-baoan": profile("shenzhen-baoan", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  "hongkong-newterritories": profile("hongkong-newterritories", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DEFAULT_HPP_DIACRITICS,
  }),
  "tw-sixian": profile("tw-sixian", {
    o_ipa: "o",
    e_ipa: "e",
    ii_closed_as_schwa: true,
    hpp_diacritics: SIXIAN_DIACRITICS,
  }),
  "tw-nansixian": profile("tw-nansixian", {
    o_ipa: "o",
    e_ipa: "e",
    ii_closed_as_schwa: true,
    hpp_diacritics: SIXIAN_DIACRITICS,
  }),
  "tw-hailu": profile("tw-hailu", {
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: HAILU_DIACRITICS,
  }),
  "tw-dabu": profile("tw-dabu", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DABU_TW_DIACRITICS,
  }),
  "tw-raoping": profile("tw-raoping", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: RAOPING_DIACRITICS,
  }),
  "tw-zhaoan": profile("tw-zhaoan", {
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: true,
    hpp_diacritics: ZHAOAN_DIACRITICS,
  }),
  "mcp:臺灣四縣腔": profile("tw-sixian", {
    o_ipa: "o",
    e_ipa: "e",
    ii_closed_as_schwa: true,
    hpp_diacritics: SIXIAN_DIACRITICS,
  }),
  "mcp:臺灣南四縣腔": profile("tw-nansixian", {
    o_ipa: "o",
    e_ipa: "e",
    ii_closed_as_schwa: true,
    hpp_diacritics: SIXIAN_DIACRITICS,
  }),
  "mcp:臺灣海陸腔": profile("tw-hailu", {
    sibilant_series: "postalveolar",
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: HAILU_DIACRITICS,
  }),
  "mcp:臺中東勢": profile("tw-dabu", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: DABU_TW_DIACRITICS,
  }),
  "mcp:臺灣饒平腔": profile("tw-raoping", {
    o_ipa: "o",
    e_ipa: "e",
    hpp_diacritics: RAOPING_DIACRITICS,
  }),
  "mcp:臺灣詔安腔": profile("tw-zhaoan", {
    o_ipa: "o",
    e_ipa: "e",
    ee_ipa: "ɛ",
    o_oo_contrast: true,
    hpp_diacritics: ZHAOAN_DIACRITICS,
  }),
});

export const DEFAULT_PHON_PROFILE = profile("default");

/**
 * Normalize a scheme alias to one of {@link CANONICAL_SCHEMES}.
 * @param {string} scheme
 * @returns {string}
 */
export function normalizeScheme(scheme) {
  const key = String(scheme ?? "").trim().toLowerCase();
  if (!Object.hasOwn(SCHEME_ALIASES, key)) {
    throw new Error(
      `Unknown phonetic scheme '${scheme}'. Supported: ${CANONICAL_SCHEMES.join(", ")}`,
    );
  }
  return SCHEME_ALIASES[key];
}

/**
 * Look up dialect-specific IPA details.
 * @param {string} dialectSlug
 * @returns {DialectPhonProfile}
 */
export function getPhonProfile(dialectSlug) {
  return Object.hasOwn(DIALECT_PHON_PROFILES, dialectSlug)
    ? DIALECT_PHON_PROFILES[dialectSlug]
    : DEFAULT_PHON_PROFILE;
}
