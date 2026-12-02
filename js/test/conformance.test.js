/**
 * Conformance tests against the shared Hakka specification vectors plus
 * dialect-registry, validation, and error-handling checks.
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  CANONICAL_SCHEMES,
  DEFAULT_DIALECT,
  DEFAULT_SCHEME,
  applySandhi,
  convert,
  formatSyllable,
  getDialect,
  listDialects,
  listSandhiDialects,
  parseSyllable,
  parseSyllables,
  validateSyllable,
} from "../src/index.js";

const phonVectors = JSON.parse(
  readFileSync(new URL("../../spec/phon_vectors.json", import.meta.url), "utf8"),
);
const sandhiVectors = JSON.parse(
  readFileSync(new URL("../../spec/sandhi_vectors.json", import.meta.url), "utf8"),
);

test("parse conformance: every phon_vectors.json parse vector", async (t) => {
  assert.equal(phonVectors.parse.length, 20);
  for (const vector of phonVectors.parse) {
    await t.test(`${vector.scheme} ${vector.input} (${vector.dialect})`, () => {
      const syllable = parseSyllable(vector.input, vector.scheme, vector.dialect);
      for (const [field, expected] of Object.entries(vector.expected)) {
        assert.equal(
          syllable[field],
          expected,
          `${vector.input}.${field}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(syllable[field])}`,
        );
      }
      assert.equal(syllable.raw, vector.input);
      assert.equal(syllable.toneValue, syllable.tone_value);
      assert.equal(syllable.hpp, syllable.hps_ext);
      assert.equal(syllable.hpsExt, syllable.hps_ext);
    });
  }
});

test("convert conformance: every phon_vectors.json convert vector", async (t) => {
  assert.equal(phonVectors.convert.length, 21);
  for (const vector of phonVectors.convert) {
    await t.test(`${vector.src} -> ${vector.dst} (${vector.dialect})`, () => {
      const actual = convert(vector.input, vector.src, vector.dst, vector.dialect);
      assert.equal(actual, vector.expected);
    });
  }
});

test("sandhi conformance: every sandhi_vectors.json case", async (t) => {
  assert.equal(sandhiVectors.cases.length, 13);
  for (const vector of sandhiVectors.cases) {
    await t.test(`${vector.input} (${vector.dialect}/${vector.profile})`, () => {
      const result = applySandhi(vector.input, {
        dialect: vector.dialect,
        chars: vector.chars,
        profile: vector.profile,
      });
      assert.equal(result.hps_ext, vector.expected_hpp);
      assert.deepEqual(
        result.syllables.map((syllable) => syllable.tone_value),
        vector.expected_tone_values,
      );
      assert.deepEqual(
        result.changes.map((change) => change.rule),
        vector.rules_applied,
      );
      assert.equal(result.dialect, getDialect(vector.dialect).slug);
      assert.equal(result.hpp, vector.expected_hpp);
      assert.equal(result.hpsExt, vector.expected_hpp);
    });
  }
});

test("dialect registry: defaults, counts, tiers, and filters", () => {
  assert.equal(DEFAULT_DIALECT, "huiyang");
  assert.equal(DEFAULT_SCHEME, "hpp");
  assert.deepEqual(CANONICAL_SCHEMES, [
    "hpp",
    "hpp_diacritic",
    "ipa",
    "ipa_value",
    "ipa_chao",
    "gd",
    "hkilang",
  ]);

  const all = listDialects();
  assert.equal(all.length, 229);
  assert.equal(all[0].slug, "huiyang");
  assert.equal(getDialect().slug, "huiyang");
  assert.equal(getDialect("huiyang").tier, "standard");
  assert.equal(listDialects({ tier: "standard" }).length, 1);
  assert.equal(listDialects({ tier: "core" }).length, 10);
  assert.equal(listDialects({ tier: "mcpdict" }).length, 218);
  assert.ok(listDialects({ historicalOnly: true }).length >= 4);
  assert.ok(listDialects({ islandsOnly: true }).length >= 40);
  assert.ok(listDialects({ subgroup: "粵臺片" }).length > 0);
  assert.equal(listDialects({ hasWords: false }).length, 219);
  assert.equal(listDialects({ hasWords: true }).length, 10);
  assert.equal(listDialects({ has_words: true }).length, 10);
});

test("dialect registry: aliases in traditional, simplified, and abbreviations", () => {
  const aliases = [
    ["惠陽", "huiyang"],
    ["惠阳", "huiyang"],
    ["standard", "huiyang"],
    ["惠陽淡水", "huiyang-danshui"],
    ["梅县", "meixian"],
    ["梅縣", "meixian"],
    ["长汀", "changting"],
    ["兴宁", "xingning"],
    ["五華", "wuhua"],
    ["大埔", "dabu-baihou"],
    ["hk", "hongkong-newterritories"],
    ["sixian", "mcp:臺灣四縣腔"],
    ["台湾海陆", "mcp:臺灣海陸腔"],
    ["1860新安", "mcp:1860新安"],
  ];
  for (const [alias, slug] of aliases) {
    assert.equal(getDialect(alias).slug, slug, `alias ${alias}`);
  }
  assert.equal(getDialect("HUIYANG").slug, "huiyang");
  assert.equal(getDialect(" 梅縣 ").slug, "meixian");

  for (const dialect of listDialects()) {
    assert.ok(dialect.aliases.length > 0, `${dialect.slug} has aliases`);
    assert.ok(dialect.aliases.includes(dialect.slug), `${dialect.slug} aliases itself`);
    assert.equal(typeof dialect.toneValueFor("1"), "string");
    for (const alias of dialect.aliases) {
      assert.equal(getDialect(alias).slug, dialect.slug, `alias ${alias}`);
    }
  }
  assert.equal(getDialect("sixian").toneValueFor("1"), "24");
  assert.equal(getDialect("sixian").toneClassForValue("24"), "1");
});

test("dialect data is bundled byte-for-byte from the specification", () => {
  const specification = readFileSync(
    new URL("../../spec/dialects.json", import.meta.url),
  );
  const bundled = readFileSync(new URL("../data/dialects.json", import.meta.url));
  assert.ok(specification.equals(bundled));
});

test("validateSyllable: valid syllable, warnings, and invalid input", () => {
  const good = validateSyllable("ngin2", "hpp", "meixian");
  assert.equal(good.valid, true);
  assert.equal(good.syllable.hps_ext, "ngin2");
  assert.deepEqual(good.errors, []);
  assert.deepEqual(good.warnings, []);

  const checked = validateSyllable("ged3", "hpp", "hk");
  assert.equal(checked.valid, true);
  assert.ok(checked.warnings.some((warning) => warning.includes("Checked coda")));

  const inventory = validateSyllable("ngin6", "hpp", "meixian");
  assert.equal(inventory.valid, true);
  assert.ok(inventory.warnings.some((warning) => warning.includes("tone inventory")));

  const invalid = validateSyllable("", "hpp", "meixian");
  assert.equal(invalid.valid, false);
  assert.equal(invalid.syllable, null);
  assert.ok(invalid.errors.length > 0);

  const ipa = validateSyllable("ŋin¹¹", "ipa", "meixian");
  assert.equal(ipa.valid, true);
  assert.equal(ipa.syllable.hps_ext, "ngin2");
});

test("options-object API, formatting, round-trips, and immutability", () => {
  const syllable = parseSyllable("ziim1", { scheme: "hpp", dialect: "meixian" });
  assert.equal(syllable.hps_ext, "ziim1");
  assert.equal(syllable.base, "ziim");
  assert.equal(syllable.final, "iim");
  assert.equal(syllable.is_nasal_coda, true);
  assert.equal(syllable.is_checked, false);

  const toneChanged = syllable.withTone("2", "11");
  assert.equal(toneChanged.hps_ext, "ziim2");
  assert.equal(toneChanged.tone_value, "11");
  assert.equal(syllable.tone, "1");
  assert.equal(syllable.toString(), "ziim1");
  assert.equal(formatSyllable(syllable, { scheme: "ipa", dialect: "meixian" }), "tsəm1");

  assert.equal(
    convert("ziim1 ngin2", { src: "hpp", dst: "ipa", dialect: "meixian" }),
    "tsəm1 ŋin2",
  );
  assert.equal(
    convert("ziim1 ngin2", { from: "hpp", to: "ipa", dialect: "meixian", sep: "-" }),
    "tsəm1-ŋin2",
  );

  const validated = validateSyllable("ngin2", { scheme: "hpp", dialect: "meixian" });
  assert.equal(validated.valid, true);

  const sandhi = applySandhi("tian1 tan2", {
    dialect: "meixian",
    chars: "天壇",
    profile: "standard",
  });
  assert.equal(sandhi.hps_ext, "tian1 tan2");
  assert.equal(sandhi.syllables[0].tone_value, "45");

  const sandhiPositional = applySandhi("tian1 tan2", "meixian", { chars: "天壇" });
  assert.equal(sandhiPositional.hps_ext, sandhi.hps_ext);

  assert.equal(parseSyllables("id7 ha5 siid8 fan5", "hpp", "meixian").length, 4);
  assert.equal(parseSyllables("id7-ha5", { dialect: "meixian" }).length, 2);
});

test("sandhi registry and profiles", () => {
  const supported = listSandhiDialects();
  assert.ok("meixian" in supported);
  assert.deepEqual(supported.meixian, ["standard", "traditional"]);
  assert.deepEqual(supported.changting, ["standard", "rao"]);
  assert.ok("mcp:臺灣四縣腔" in supported);
  assert.ok("mcp:臺灣南四縣腔" in supported);
  assert.ok("mcp:臺灣海陸腔" in supported);
  assert.ok("dabu-baihou" in supported);
  assert.ok(!("huiyang" in supported));

  const huiyang = applySandhi("gim1 ngid7", "huiyang");
  assert.equal(huiyang.hps_ext, "gim1 ngid7");
  assert.deepEqual(huiyang.changes, []);

  const dabu = applySandhi("rhid7 ha5", "dabu-baihou");
  assert.equal(dabu.hps_ext, "rhid7 ha5");
  assert.deepEqual(dabu.changes, []);
});

test("legacy scheme aliases remain accepted", () => {
  for (const scheme of ["hps_ext", "hps-ext", "hps"]) {
    assert.equal(parseSyllable("ngin2", scheme).hpp, "ngin2");
  }
  assert.equal(
    convert("ngaiˇ he hagˋ gaˊ nginˇ", "hps_diacritic", "hpp", "sixian"),
    "ngai2 he5 hag7 ga1 ngin2",
  );
});

test("error handling: unknown schemes, dialects, profiles, and empty tokens", () => {
  assert.throws(
    () => parseSyllable("ngin2", "nonexistent"),
    /Unknown phonetic scheme/,
  );
  assert.throws(
    () => parseSyllable("ngin2", "hpp", "definitely-not-a-dialect"),
    /Unknown Hakka dialect/,
  );
  assert.throws(() => parseSyllable(""), /Empty syllable token/);
  assert.throws(
    () => convert("ngin2", "hpp", "nonexistent"),
    /Unknown phonetic scheme/,
  );
  assert.throws(
    () => applySandhi("tian1 tan2", { dialect: "meixian", profile: "bogus" }),
    /Unknown sandhi profile/,
  );
  assert.throws(() => getDialect("unknown-dialect-xyz"), /Unknown Hakka dialect/);
  assert.throws(
    () => validateSyllable("ngin2", "hpp", "unknown-dialect-xyz"),
    /Unknown Hakka dialect/,
  );
});
