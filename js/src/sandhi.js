/**
 * Tone sandhi and progressive segmental assimilation rules for Hakka varieties.
 *
 * Rule sets follow published dialectological descriptions:
 *   - Meixian: 張維耿 (2020) and 黃雪貞 (1995), standard and traditional profiles.
 *   - Wuhua: 朱炳玉 (2010), suffix 哩 progressive assimilation and tone sandhi.
 *   - Changting: 上聲連讀 and the 饒長溶 two-syllable system.
 *   - Taiwan Sixian / South Sixian: 陰平 sandhi.
 *   - Taiwan Hailu: 上聲 and 陽入 non-final sandhi.
 *   - Dabu Baihou: explicitly no sandhi.
 */

import { DEFAULT_DIALECT, getDialect } from "./dialects.js";
import { parseSyllables } from "./phon/parser.js";
import {
  baseOf,
  createSyllable,
  finalOf,
  hpsExtOf,
  isSyllabicConsonant,
  syllableFields,
} from "./phon/syllable.js";

/** Supported sandhi profiles by canonical dialect slug. */
export const SUPPORTED_SANDHI = Object.freeze({
  meixian: Object.freeze(["standard", "traditional"]),
  wuhua: Object.freeze(["standard"]),
  changting: Object.freeze(["standard", "rao"]),
  "mcp:臺灣四縣腔": Object.freeze(["standard"]),
  "mcp:臺灣南四縣腔": Object.freeze(["standard"]),
  "mcp:臺灣海陸腔": Object.freeze(["standard"]),
  "dabu-baihou": Object.freeze(["standard"]),
});

/** Progressive coda-to-onset assimilation map for Wuhua suffix 哩. */
const WUHUA_LI_ASSIM = Object.freeze({
  m: "m",
  n: "n",
  ng: "ng",
  b: "b",
  d: "d",
  g: "g",
});

const WUHUA_PRONOUN_PREFIXES = new Set(["樣", "样", "咹", "咁", "般"]);

/**
 * Return the mapping of dialect slug -> supported sandhi profile names.
 * @returns {Record<string, string[]>}
 */
export function listSandhiDialects() {
  const result = {};
  for (const [slug, profiles] of Object.entries(SUPPORTED_SANDHI)) {
    result[slug] = [...profiles];
  }
  return result;
}

function cloneWith(syllable, fields) {
  return createSyllable({ ...syllableFields(syllable), ...fields });
}

function withTone(syllable, tone, toneValue) {
  return cloneWith(syllable, { tone, tone_value: toneValue });
}

function withToneValue(syllable, toneValue, tone) {
  return cloneWith(syllable, { tone, tone_value: toneValue });
}

function withOnset(syllable, onset) {
  return cloneWith(syllable, { onset });
}

function createChange(index, char, before, after, rule) {
  return Object.freeze({ index, char, before, after, rule });
}

function createResult(syllables, changes, dialect, profileName) {
  const result = {
    syllables,
    changes,
    dialect,
    profile: profileName,
  };
  Object.defineProperties(result, {
    hpp: {
      enumerable: false,
      get: () => result.syllables.map((syllable) => hpsExtOf(syllable)).join(" "),
    },
    hps_ext: {
      enumerable: false,
      get: () => result.syllables.map((syllable) => hpsExtOf(syllable)).join(" "),
    },
    hpsExt: {
      enumerable: false,
      get: () => result.syllables.map((syllable) => hpsExtOf(syllable)).join(" "),
    },
  });
  return Object.freeze(result);
}

function applyMeixian(syllables, chars, profileName) {
  const out = [...syllables];
  const changes = [];
  const n = out.length;

  for (let i = 0; i < n - 1; i += 1) {
    const cur = out[i];
    const next = out[i + 1];

    // 張維耿 (2020): 陰平(44) + 陽平(11)/上聲(31)/陰入(1) -> 陰平尾音微升 45.
    if (cur.tone === "1" && ["2", "3", "7"].includes(next.tone)) {
      const updated = withTone(cur, "1", "45");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          `${hpsExtOf(cur)}[${cur.tone_value || "44"}]`,
          `${hpsExtOf(updated)}[45]`,
          "meixian:yinping_44_to_45_before_low_onset",
        ),
      );
    } else if (
      profileName === "traditional" &&
      cur.tone === "5" &&
      ["1", "5", "8"].includes(next.tone)
    ) {
      // 傳統梅縣變調 (黃雪貞 1995): 去聲(52) + 陰平/去聲/陽入 -> 55.
      const updated = withTone(cur, "5", "55");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          `${hpsExtOf(cur)}[${cur.tone_value || "52"}]`,
          `${hpsExtOf(updated)}[55]`,
          "meixian:qusheng_52_to_55_before_high_onset",
        ),
      );
    }
  }
  return [out, changes];
}

function applyWuhua(syllables, chars, _profileName) {
  const out = [...syllables];
  const changes = [];
  const n = out.length;
  const hasChars = chars.length > 0;

  for (let i = 1; i < n; i += 1) {
    const cur = out[i];
    const char = i < chars.length ? chars[i] : "";
    const prev = out[i - 1];
    const prevChar = i - 1 < chars.length ? chars[i - 1] : "";

    // Match suffix 哩 by character, or by li3 phonology when chars are omitted.
    const isLiSuffix =
      char === "哩" || (!hasChars && cur.onset === "l" && finalOf(cur) === "i" && cur.tone === "3");
    if (!isLiSuffix) continue;

    let updated = cur;
    const applied = [];

    // 1. Progressive coda-to-onset assimilation: -m/-n/-ng/-b/-d/-g.
    const newOnset = WUHUA_LI_ASSIM[prev.coda];
    if (newOnset && updated.onset === "l") {
      updated = withOnset(updated, newOnset);
      applied.push(`wuhua:li_assim_${prev.coda}_to_${newOnset}`);
    } else if (isSyllabicConsonant(prev) && WUHUA_LI_ASSIM[prev.nucleus] && updated.onset === "l") {
      // e.g. 魚哩 [ŋ³⁵ ŋi⁵⁵].
      const assimilated = WUHUA_LI_ASSIM[prev.nucleus];
      updated = withOnset(updated, assimilated);
      applied.push(`wuhua:li_assim_syllabic_${prev.nucleus}_to_${assimilated}`);
    }

    // 2. Tone sandhi 3 -> 1 (55):
    //    (a) after Yangping (tone 2);
    //    (b) after reduplication XX哩;
    //    (c) after V啊V哩;
    //    (d) after a demonstrative/interrogative pronoun prefix.
    const isRedup =
      i >= 2 &&
      ((hasChars && prevChar && prevChar === chars[i - 2]) ||
        (!hasChars &&
          baseOf(prev) === baseOf(out[i - 2]) &&
          prev.tone === out[i - 2].tone));
    const isVaav =
      i >= 3 &&
      hasChars &&
      (chars[i - 2] === "啊" || chars[i - 2] === "阿") &&
      prevChar === chars[i - 3];
    const isPronoun = Boolean(prevChar) && WUHUA_PRONOUN_PREFIXES.has(prevChar);

    if (
      updated.tone === "3" &&
      (prev.tone === "2" || isRedup || isVaav || isPronoun)
    ) {
      updated = withTone(updated, "1", "55");
      const reason = isRedup || isVaav ? "redup" : isPronoun ? "pronoun" : "after_yangping";
      applied.push(`wuhua:li_tone_3_to_1_${reason}`);
    }

    if (applied.length > 0) {
      out[i] = updated;
      changes.push(createChange(i, char, hpsExtOf(cur), hpsExtOf(updated), applied.join("+")));
    }
  }
  return [out, changes];
}

function applyChangting(syllables, chars, profileName) {
  const out = [...syllables];
  const changes = [];
  const n = out.length;

  for (let i = 0; i < n - 1; i += 1) {
    const cur = out[i];
    const next = out[i + 1];

    if (cur.tone === "3" && next.tone === "3") {
      const updated = withTone(cur, "2", "24");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          hpsExtOf(cur),
          hpsExtOf(updated),
          "changting:shang_3_to_2_before_shang",
        ),
      );
    } else if (profileName === "rao") {
      if ((cur.tone === "1" || cur.tone === "2") && next.tone === "3") {
        const updated = withToneValue(cur, "11", cur.tone);
        out[i] = updated;
        changes.push(
          createChange(
            i,
            i < chars.length ? chars[i] : "",
            `${hpsExtOf(cur)}[${cur.tone_value}]`,
            `${hpsExtOf(updated)}[11]`,
            "changting:ping_to_11_before_shang",
          ),
        );
      } else if (cur.tone === "6" && next.tone === "5") {
        const updated = withTone(cur, "2", "24");
        out[i] = updated;
        changes.push(
          createChange(
            i,
            i < chars.length ? chars[i] : "",
            hpsExtOf(cur),
            hpsExtOf(updated),
            "changting:yangqu_6_to_2_before_yinqu",
          ),
        );
      } else if (cur.tone === "5" && ["1", "2", "5"].includes(next.tone)) {
        const updated = withToneValue(cur, "55", "5");
        out[i] = updated;
        changes.push(
          createChange(
            i,
            i < chars.length ? chars[i] : "",
            `${hpsExtOf(cur)}[${cur.tone_value || "54"}]`,
            `${hpsExtOf(updated)}[55]`,
            "changting:yinqu_54_to_55",
          ),
        );
      }
    }
  }
  return [out, changes];
}

function applySixian(syllables, chars, _profileName) {
  const out = [...syllables];
  const changes = [];

  for (let i = 0; i < out.length - 1; i += 1) {
    const cur = out[i];
    const next = out[i + 1];
    if (cur.tone === "1" && ["1", "2", "7"].includes(next.tone)) {
      const updated = withTone(cur, "2", "11");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          hpsExtOf(cur),
          hpsExtOf(updated),
          "sixian:yinping_1_to_2_before_1_2_7",
        ),
      );
    }
  }
  return [out, changes];
}

function applyHailu(syllables, chars, _profileName) {
  const out = [...syllables];
  const changes = [];

  for (let i = 0; i < out.length - 1; i += 1) {
    const cur = out[i];
    if (cur.tone === "3") {
      const updated = withTone(cur, "6", "33");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          hpsExtOf(cur),
          hpsExtOf(updated),
          "hailu:shang_3_to_6_nonfinal",
        ),
      );
    } else if (cur.tone === "8") {
      const updated = withTone(cur, "7", "5");
      out[i] = updated;
      changes.push(
        createChange(
          i,
          i < chars.length ? chars[i] : "",
          hpsExtOf(cur),
          hpsExtOf(updated),
          "hailu:yangru_8_to_7_nonfinal",
        ),
      );
    }
  }
  return [out, changes];
}

function resolveSandhiArguments(dialectOrOptions, extraOptions) {
  if (dialectOrOptions !== null && typeof dialectOrOptions === "object") {
    return { ...dialectOrOptions };
  }
  const options = extraOptions !== null && typeof extraOptions === "object" ? extraOptions : {};
  return {
    ...options,
    dialect:
      options.dialect ?? (dialectOrOptions === undefined ? DEFAULT_DIALECT : dialectOrOptions),
  };
}

/**
 * Apply tone sandhi and segmental assimilation rules.
 *
 * @param {string | object[]} syllables Space-separated transcription or IR array.
 * @param {string | object} [dialectOrOptions="huiyang"] Dialect name or options.
 * @param {object} [options]
 * @param {string | string[]} [options.chars] Aligned Chinese characters.
 * @param {string} [options.profile="standard"] Rule profile.
 * @param {string} [options.scheme="hpp"] Input scheme for a string.
 * @returns {object}
 */
export function applySandhi(syllables, dialectOrOptions = DEFAULT_DIALECT, options = {}) {
  const resolved = resolveSandhiArguments(dialectOrOptions, options);
  const dialectName = resolved.dialect ?? DEFAULT_DIALECT;
  const profileName = resolved.profile ?? "standard";
  const scheme = resolved.scheme ?? "hpp";

  const dialectInfo = getDialect(dialectName);
  const slug = dialectInfo.slug;

  const syllableList =
    typeof syllables === "string"
      ? parseSyllables(syllables, scheme, slug)
      : Array.from(syllables ?? []);

  let chars = [];
  const rawChars = resolved.chars;
  if (typeof rawChars === "string") {
    chars = [...rawChars];
  } else if (rawChars !== null && rawChars !== undefined) {
    chars = Array.from(rawChars);
  }

  if (Object.hasOwn(SUPPORTED_SANDHI, slug) && !SUPPORTED_SANDHI[slug].includes(profileName)) {
    const valid = SUPPORTED_SANDHI[slug].join(", ");
    throw new Error(`Unknown sandhi profile '${profileName}' for '${slug}'. Supported: ${valid}`);
  }

  let out;
  let changes;
  if (slug === "meixian") {
    [out, changes] = applyMeixian(syllableList, chars, profileName);
  } else if (slug === "wuhua") {
    [out, changes] = applyWuhua(syllableList, chars, profileName);
  } else if (slug === "changting") {
    [out, changes] = applyChangting(syllableList, chars, profileName);
  } else if (slug === "mcp:臺灣四縣腔" || slug === "mcp:臺灣南四縣腔") {
    [out, changes] = applySixian(syllableList, chars, profileName);
  } else if (slug === "mcp:臺灣海陸腔") {
    [out, changes] = applyHailu(syllableList, chars, profileName);
  } else {
    // Dabu Baihou and dialects without encoded rules pass through unchanged.
    out = syllableList;
    changes = [];
  }

  return createResult(out, changes, slug, profileName);
}
