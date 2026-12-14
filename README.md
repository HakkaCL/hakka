# Hakka

[![PyPI](https://img.shields.io/pypi/v/PyHakka)](https://pypi.org/project/PyHakka/)
[![npm](https://img.shields.io/npm/v/@hakkacl/hakka)](https://www.npmjs.com/package/@hakkacl/hakka)
[![crates.io](https://img.shields.io/crates/v/hakka)](https://crates.io/crates/hakka)
[![CI](https://github.com/HakkaCL/hakka/actions/workflows/ci.yml/badge.svg)](https://github.com/HakkaCL/hakka/actions/workflows/ci.yml)

**客家話計算語言學工具程式庫｜Hakka Computational Linguistics Library**

本倉庫為單一 Monorepo，面向三個語言生態提供一致的 API 與跨語言一致性測試向量（`spec/`）：

| 生態 | 套件名 | 定位與內容 | 目錄 |
|---|---|---|---|
| **Python (PyPI)** | [`PyHakka`](https://pypi.org/project/PyHakka/) | 音韻轉換、連讀變調、多腔句子級 G2P、中古音反射查詢、CLTS 音韻／分支計量距離、229 點音系元數據＋內置完整字詞典與中古音 SQLite 資料庫與 CLI | [`python/`](python/) |
| **JavaScript / TypeScript (npm)** | [`@hakkacl/hakka`](https://www.npmjs.com/package/@hakkacl/hakka) | 零依賴輕量核心：音韻解析與多方案互轉、連讀變調、229 點音系元數據（瀏覽器／Node 通用） | [`js/`](js/) |
| **Rust (crates.io)** | [`hakka`](https://crates.io/crates/hakka) | 零依賴純標準庫 Crate：音韻解析與多方案互轉、連讀變調、229 點音系元數據 | [`rust/`](rust/) |

> `PyHakka v0.3+` 已內置覆蓋 16 詞庫腔調（及全 229 點字音／中古音回退）的多腔句子級 `g2p`；若僅需超輕量（< 1 MB）標準惠陽腔轉拼音依賴，亦可使用姊妹套件 [`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka)。

---

## 快速安裝

```bash
# Python（含 229 點詞典 SQLite 與 pyhakka CLI）
pip install PyHakka

# JavaScript / TypeScript
npm install @hakkacl/hakka

# Rust
cargo add hakka
```

---

## 核心能力

- **多方案記音解析與無損互轉（`phon`）**：以 **Hakka Pinyin Plus (H++)**（擴展客拼，scheme：`hpp`）為標準中間層，支援與國際音標（`ipa` / `ipa_value` / `ipa_chao`）、聲調符號版（`hpp_diacritic`）、廣東客家話拼音（`gd`）、香港本土語言保育協會羅馬字（`hkilang`）之間雙向互轉與聲韻調切分。規範詳見 [docs/hpp-spec.md](docs/hpp-spec.md)。
- **229 個客家方言點覆蓋（`dialects` / `lexicon`）**：按來源劃分為 4 個 `tier`，合計 **16 點具整詞詞庫**、**706,724 字條**、**242,254 詞條**與 **871 個別名**：
  - **標準點（`tier="standard"`，1 點）**：`huiyang`（標準惠陽腔，六調 `44/11/31/53/1/5`，12,528 字／26,634 詞，預設腔調）；
  - **核心精校點（`tier="core"`，10 點）**：梅縣、長汀、興寧、五華、大埔百侯、惠陽淡水、惠陽 1987、惠東大嶺、深圳寶安、香港新界（源自 [`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables) 66,595 字 ＋ [`Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables) 9 點共 126,131 詞）；
  - **臺灣六腔（`tier="taiwan"`，6 點）**：四縣、南四縣、海陸、大埔、饒平、詔安，源自臺灣教育部《臺灣客語辭典》（22,504 字／89,489 詞，CC BY-ND 3.0 TW）；
  - **擴展方言點（`tier="mcpdict"`，212 點）**：源自 [MCPDict](https://github.com/osfans/MCPDict) 客家話板塊（605,097 字，MIT），含閩西、贛南、粵北、方言島、16 點畬話及 4 個歷史音系斷面；
  - 內置確定性簡繁橋接（3,316 組對映），繁體與簡體皆可直接查字、查詞、同音反查與跨點對比。
- **連讀變調與音段同化引擎（`sandhi`）**：內置梅縣（`standard` / `traditional`）、五華（「哩」字六類韻尾順同化與變調）、長汀（`standard` / `rao`）、臺灣四縣／南四縣、臺灣海陸與大埔百侯規則。詳見 [docs/sandhi-rules.md](docs/sandhi-rules.md)。
- **多腔句子級字音轉換（`g2p`）**：以最大正向詞彙切分、構詞質量確認的單字消歧、簡繁自動橋接與可選中古音貝葉斯回退（`fallback="mc"`）組成四階段引擎；每個詞元皆嚴格標記來源（`attested_word` / `attested_char` / `mc_predicted` / `oov` / `custom` / `non_han`），絕不混淆實證讀音與推斷讀音，並可一鍵連動 `sandhi=True` 輸出表層變調音。
- **中古音地位、演變特徵與條件反射（`mc`）**：內置與 [`Hakka-CLDF`](https://github.com/HakkaCL/Hakka-CLDF) 同步的 **3,467 個《切韻》音韻地位**、**17,156 組漢字—地位對映**、**105 項客家音韻特徵**（96 項系統發生特徵＋9 項區域同言線指標）跨 229 點編碼，以及 **240,315 筆條件反射先驗**，支援按字查中古音、按音韻條件（聲母／清濁／攝／等／開合／聲調）檢索方言今讀與預測缺字讀音。
- **純標準庫方言計量學（`dialectometry`）**：內置 211 個規範 CLTS 4.0.2 音段特徵向量，零第三方依賴計算四槽位 Needleman–Wunsch 音韻距離（`phonetic_distance`）、96 特徵分支學 Gower 距離（`cladistic_distance`）、全矩陣（`distance_matrix`）、近鄰檢索（`nearest_dialects`），以及「中古音驚奇度 × 鄰點共識」二維異常分類（`surprisal_score`：`NORMAL` / `Q1_BUG` / `Q2_SUBSTRATUM` / `Q3_CONVERGENT`）。

---

## 臺灣六腔別名速查（注意區分 `dabu` 與 `tw-dabu`）

| 腔調 | 資料庫 `slug` | 常用別名 | 字條／詞條 | 調類重點／注意事項 |
|---|---|---|---:|---|
| 臺灣四縣腔 | `tw-sixian` | `sixian`、`四縣`、`mcp:臺灣四縣腔` | 3,856 / 14,859 | 陰平 `24`、支持四縣連讀變調 |
| 臺灣南四縣腔 | `tw-nansixian` | `nansixian`、`南四縣`、`mcp:臺灣南四縣腔` | 3,807 / 15,386 | 陰平為 `24`、支持四縣連讀變調 |
| 臺灣海陸腔 | `tw-hailu` | `hailu`、`海陸`、`mcp:臺灣海陸腔` | 3,859 / 15,052 | 7 調含陽去 `6` (`33`)、支持海陸連讀變調 |
| 臺灣大埔腔 | `tw-dabu` | `dongshi`、`東勢`、`臺灣大埔`、`mcp:臺中東勢` | 3,832 / 14,701 | 含超陰平 **`01`（35，調符 `ˊ`）**；**切勿誤用 `dabu`（廣東大埔百侯）** |
| 臺灣饒平腔 | `tw-raoping` | `raoping`、`饒平`、`mcp:臺灣饒平腔` | 3,746 / 15,135 | 舌葉音 `zh/ch/sh/rh`、6 調 |
| 臺灣詔安腔 | `tw-zhaoan` | `zhaoan`、`詔安`、`mcp:臺灣詔安腔` | 3,404 / 14,356 | 分 `o`/`oo`，含 `-bnn/-dnn` 鼻化入聲與開放尾入聲調 |

> 提醒：`dabu` 與 `大埔` 對應廣東梅州大埔百侯（`dabu-baihou`）；查詢臺灣大埔腔（臺中東勢）請使用 `tw-dabu`、`dongshi` 或 `臺灣大埔`。

---

## 快速示例

### Python (`PyHakka`)

```python
import pyhakka

# 預設腔調：標準惠陽腔（huiyang），預設方案：hpp
pyhakka.convert("tien1 ngin2 eu1", src="hpp", dst="ipa_value")  # 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
pyhakka.convert("ziim1 ngin2", src="hpp", dst="ipa", dialect="meixian")  # 'tsəm1 ŋin2'
pyhakka.convert("liu01 shu5", src="hpp", dst="hpp_diacritic", dialect="tw-dabu")  # 'liuˊ shuˋ'

# 查字、查詞與跨點對比（簡繁皆可，16 點支持整詞查詢）
pyhakka.lookup_char("食")                                 # 惠陽標準：sid8 [sit5]
pyhakka.lookup_word("日头")                                # 惠陽標準：日頭 ngid7 teu2
pyhakka.lookup_word("火车", dialect="sixian")              # 臺灣四縣：火車 fo3 ca1
pyhakka.lookup_word("柳樹", dialect="tw-dabu")             # 臺灣大埔：柳樹 liu01 shu5
pyhakka.compare_dialects("魚", dialects=["huiyang", "meixian", "changting", "sixian"])

# 連讀變調
res = pyhakka.apply_sandhi("pag8 sied7 sied7 li3", dialect="wuhua", chars="白雪雪哩")
# res.hpp -> 'pag8 sied7 sied7 di1'

# 多腔句子級 G2P（附嚴格來源 provenance 與可選連讀變調 / 中古音回退）
g = pyhakka.g2p("你聽我講", dialect="changting", sandhi=True)
# g.pron -> 'ni1 teng1 ngo3 goong3', g.surface_pron -> 'ni1 teng1 ngo2 goong3'
g_mc = pyhakka.g2p("㔶", dialect="meixian", fallback="mc")
# g_mc.tokens[0].provenance -> 'mc_predicted'

# 中古音查詢、特徵對比與反射預測
pyhakka.lookup_mc("魚")
pyhakka.compare_mc_feature("TONE_01", dialects=["meixian", "changting", "tw-hailu"])
pyhakka.predict_mc_reflex("㔶", dialect="meixian")

# 方言計量距離與二維異常檢測（零第三方依賴）
pyhakka.cladistic_distance("meixian", "changting")
pyhakka.phonetic_distance("meixian", "changting")
pyhakka.nearest_dialects("meixian", k=5, metric="cladistic")
pyhakka.surprisal_score("拖", "wuhua")[0].quadrant  # 'Q2_SUBSTRATUM'
```

### JavaScript / TypeScript (`@hakkacl/hakka`)

```js
import { convert, parseSyllable, applySandhi, getDialect } from "@hakkacl/hakka";

convert("tien1 ngin2 eu1", { src: "hpp", dst: "ipa_value" }); // 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
parseSyllable("liu01", { dialect: "tw-dabu" });
applySandhi("hau3 shii3", { dialect: "changting" }).hpp;       // 'hau2 shii3'
getDialect("tw-dabu").slug;                                    // 'tw-dabu'
```

### Rust (`hakka`)

```rust
use hakka::{apply_sandhi, convert, get_dialect};

let ipa = convert("tien1 ngin2 eu1", "hpp", "ipa_value", "huiyang").unwrap();
let res = apply_sandhi("hau3 shii3", "changting", None, "standard", "hpp").unwrap();
let d = get_dialect("tw-dabu").unwrap();
assert_eq!(d.slug, "tw-dabu");
```

### CLI（`pyhakka`）

```bash
pyhakka info
pyhakka dialects --tier taiwan
pyhakka dialects --with-words
pyhakka convert "liu01 shu5" -d tw-dabu --to hpp_diacritic
pyhakka lookup 日頭
pyhakka lookup 火車 -d sixian
pyhakka search "liu01 shu5" -d tw-dabu --scope word
pyhakka compare 魚 --dialects huiyang,meixian,changting,sixian
pyhakka sandhi "hau3 shii3" -d changting
pyhakka g2p "你聽我講" -d changting --sandhi
pyhakka g2p "㔶" -d meixian --fallback mc --json
pyhakka mc 魚
pyhakka mc --feature TONE_01 --dialects meixian,changting,tw-hailu
pyhakka distance meixian changting --metric phonetic
pyhakka distance meixian --nearest 5 --metric cladistic
```

---

## 資料庫與跨語言測試向量重建

```bash
# 從《臺灣客語辭典》重新匯入臺灣六腔字詞 TSV 至 data/taiwan_chars/ 與 data/taiwan_words/
python3 scripts/import_moe_taiwan.py --ods-dir /path/to/moe_ods

# 從 Hakka-CLDF 同步中古音與 105 項特徵表至 data/mc/
python3 scripts/sync_mc_from_cldf.py --cldf-dir ../hakka-cldf

# 重建 SQLite 資料庫（含中古音五表）、manifest.json，並同步 spec/dialects.json、js/ 與 rust/ 元數據
python3 scripts/build_db.py --require-mc

# 重新產生跨語言一致性測試向量（spec/phon_vectors.json、spec/sandhi_vectors.json）
python3 scripts/export_spec_vectors.py
```

---

## 授權

- **程式碼**：[MIT License](LICENSE)
- **內置語言學資料**：詳見 [NOTICE.md](NOTICE.md)。
