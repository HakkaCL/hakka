# @hakkacl/hakka

Hakka phonology for JavaScript and TypeScript: canonical syllable parsing,
bidirectional romanization conversion, dialect metadata, validation, and tone
sandhi.

- Pure ESM, zero runtime dependencies.
- Node.js >= 18 and modern browsers/bundlers.
- 229 bundled Hakka varieties: 1 standard default (`huiyang`), 10 curated core
  dialects, 6 MOE Taiwanese varieties (`tier: "taiwan"`), and 212 MCPDict
  varieties (871 total aliases).
- Hand-written TypeScript declarations.
- Data is bundled with the package; no network or database access is required.

## Install

```bash
npm install @hakkacl/hakka
```

## Quick start

```js
import {
  parseSyllable,
  parseSyllables,
  formatSyllable,
  convert,
  getDialect,
  listDialects,
  validateSyllable,
  applySandhi,
} from "@hakkacl/hakka";

const syllable = parseSyllable("ziim1", "hpp", "meixian");
syllable.onset;      // "z"
syllable.nucleus;    // "ii"
syllable.coda;       // "m"
syllable.tone;       // "1"
syllable.tone_value; // "44"
syllable.hpp;    // "ziim1"

convert("ziim1 ngin2", "hpp", "ipa", "meixian");
// "tsəm1 ŋin2"

convert("ziim1 ngin2", "hpp", "ipa_value", "meixian");
// "tsəm⁴⁴ ŋin¹¹"

formatSyllable(parseSyllable("tien1", "hpp", "huiyang"), "ipa", "huiyang");
// "tʰien1"
```

Every parsing/formatting function also accepts an options object:

```js
parseSyllable("ngin2", { scheme: "hpp", dialect: "huiyang" });
convert("ngin2", { src: "hpp", dst: "ipa", dialect: "huiyang" });
validateSyllable("ngin2", { dialect: "meixian" });
```

## Dialects

The default dialect is standard Huiyang (`"huiyang"`). Lookup accepts a slug,
an alias, or a traditional/simplified Chinese name.

```js
getDialect().slug;              // "huiyang"
getDialect("梅縣").slug;        // "meixian"
getDialect("梅县").slug;        // "meixian"
getDialect("hk").slug;          // "hongkong-newterritories"
getDialect("sixian").slug;      // "tw-sixian"
getDialect("tw-dabu").slug;     // "tw-dabu" (distinct from "dabu" -> Guangdong dabu-baihou)
getDialect("1860新安").slug;    // "mcp:1860新安"

listDialects().length;                          // 229
listDialects({ tier: "standard" }).length;      // 1
listDialects({ tier: "core" }).length;          // 10
listDialects({ tier: "taiwan" }).length;        // 6
listDialects({ tier: "mcpdict" }).length;       // 212
listDialects({ hasWords: true }).length;        // 16 (standard + 9 core + 6 Taiwan)
listDialects({ historicalOnly: true }).length;  // 4
listDialects({ islandsOnly: true }).length;     // 96
```

Each `DialectInfo` record exposes `slug`, `name_trad`, `name_simp`, `tier`,
`subgroup`, `location`, `lat`, `lon`, `tones`, `aliases`, and related metadata.
Tone values are available through `toneValueFor(toneClass)` and
`toneClassForValue(toneValue)`.

## Schemes

| Canonical name | Aliases | Description |
| --- | --- | --- |
| `hpp` | `hakka_pinyin`, `pinyin` | Canonical Hakka Pinyin Plus (H++) with pure-numeric tone classes `1–8`, `0`, `01`, and `*` sandhi |
| `hpp_diacritic` | `diacritic` | H++ with tone diacritics |
| `ipa` | — | IPA segments with tone class |
| `ipa_value` | `ipa-value`, `ipa_numeric` | IPA with superscript Chao tone values |
| `ipa_chao` | `ipa-chao`, `chao` | IPA with Chao tone letters |
| `gd` | `guangdong`, `gd_pinyin`, `meixian_pinyin` | Guangdong Hakka Pinyin (1–6 tones) |
| `hkilang` | `hk`, `hk_assoc` | Hong Kong Indigenous Language Association romanization (tone diacritics; parser also accepts numeric `1–6`) |
| `hkilang_numeric` | `hkilang-numeric`, `hk_numeric`, `hkilang_num` | HKILANG ASCII numeric variant (`1–6` tones, `-p/-t/-k`, `y-`) |

```js
convert("ngĭt tēu ngièt góng sià", "hkilang", "hpp", "hk");
// "ngid7 teu2 ngied8 gong1 sia5"

convert("ngit5 teu2 ngiet6 gong1 sia4", "hkilang", "hpp", "hk");
// "ngid7 teu2 ngied8 gong1 sia5"

convert("id7 iu1 ia2 ien1 iung5 'iu1", "hpp", "hkilang", "hk");
// "yĭt yíu yā yén yùng íu"

convert("id7 iu1 ia2 ien1 iung5 'iu1", "hpp", "hkilang_numeric", "hk");
// "yit5 yiu1 ya2 yen1 yung4 iu1"

convert("liu01 shu5", "hpp", "hpp_diacritic", "tw-dabu");
// "liuˊ shuˋ"

convert("tʃæn1 kœŋ3", "ipa", "hpp", "huiyang");
// "zhaen1 goeng3"
```

## Parsing and formatting

`parseSyllable(text, scheme?, dialect?)` returns a canonical `Syllable` with
`onset`, `medial`, `nucleus`, `coda`, `nasalized`, `tone`, `tone_value`,
`reading_mark`, and `raw`, plus computed accessors:

```js
const s = parseSyllable("hiunnh7", "hpp", "huiyang");
s.final;                // "iunnh"
s.base;                 // "hiunnh"
s.hpp;              // "hiunnh7"
s.is_checked;           // true
s.is_syllabic_consonant; // false

s.withTone("8", "5").hpp; // "hiunnh8"
```

`parseSyllables("id7 ha5 siid8 fan5")` parses a whitespace- or hyphen-separated
sequence.

## Validation

```js
const result = validateSyllable("ngin2", "hpp", "meixian");
result.valid;    // true
result.errors;   // []
result.warnings; // []

validateSyllable("ged3", "hpp", "hk").warnings;
// ["Checked coda -d paired with non-checked tone class 3"]

validateSyllable("ngin6", "hpp", "meixian").warnings;
// ["Tone class '6' is not in meixian's tone inventory (['1', '2', '3', '5', '7', '8'])"]

validateSyllable("", "hpp", "meixian").valid;
// false
```

Hard constraint violations produce `errors` and make `valid` false; dialect
inventory mismatches and checked/open tone inconsistencies produce warnings.

## Tone sandhi

```js
applySandhi("tian1 tan2", { dialect: "meixian", chars: "天壇" });
// syllables[0].tone_value === "45"

applySandhi("pag8 sied7 sied7 li3", { dialect: "wuhua", chars: "白雪雪哩" }).hpp;
// "pag8 sied7 sied7 di1"

applySandhi("hau3 shii3", "changting").hpp;
// "hau2 shii3"

applySandhi("san1 go1", "tw-sixian").hpp;
// "san2 go1"

applySandhi("hau3 siid8 fan5", "tw-hailu").hpp;
// "hau6 siid7 fan5"
```

Supported profiles:

| Dialect | Profiles | Rule summary |
| --- | --- | --- |
| `meixian` | `standard`, `traditional` | 陰平 44 → 45 before 陽平/上聲/陰入; traditional 去聲 52 → 55 |
| `wuhua` | `standard` | Suffix 哩 progressive assimilation and 3 → 1 (55) |
| `changting` | `standard`, `rao` | 上聲 3 + 3 → 2; optional 饒長溶 profiles |
| `tw-sixian` | `standard` | 陰平 1 → 2 before 1/2/7 |
| `tw-nansixian` | `standard` | 陰平 1 → 2 before 1/2/7 |
| `tw-hailu` | `standard` | 上聲 3 → 6 and 陽入 8 → 7 non-finally |
| `dabu-baihou` | `standard` | Explicit no-sandhi pass-through |

All other dialects, including the default `huiyang`, pass through unchanged.
`listSandhiDialects()` returns the dialect → profiles mapping.

A `SandhiResult` contains `syllables`, `changes` (each with `index`, `char`,
`before`, `after`, and `rule`), `dialect`, `profile`, and the space-joined
`hpp` transcription.

## API

| Export | Description |
| --- | --- |
| `DEFAULT_DIALECT` | `"huiyang"` |
| `DEFAULT_SCHEME` | `"hpp"` |
| `CANONICAL_SCHEMES` | Canonical scheme names |
| `getDialect(name?)` | Resolve a dialect record |
| `listDialects(options?)` | List/filter dialect records |
| `parseSyllable(text, scheme?, dialect?)` | Parse one syllable |
| `parseSyllables(text, scheme?, dialect?)` | Parse a syllable sequence |
| `formatSyllable(syllable, scheme?, dialect?)` | Format a syllable |
| `convert(text, src?, dst?, dialect?, sep?)` | Convert a sequence |
| `validateSyllable(text, scheme?, dialect?)` | Validate one syllable |
| `applySandhi(syllables, dialect?, options?)` | Apply sandhi / assimilation |
| `listSandhiDialects()` | List supported sandhi profiles |

## License

MIT for code. Bundled dialect metadata derives from HakkaCL curated tables
(`standard`/`core`, CC BY 4.0), MOE Taiwan Hakka Dictionary metadata
(`taiwan`, CC BY-ND 3.0 TW), and MCPDict (`mcpdict`, MIT); see each record's
`license` and `reference` fields as well as [`NOTICE.md`](https://github.com/HakkaCL/hakka/blob/main/NOTICE.md).
