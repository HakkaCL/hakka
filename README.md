# Hakka

[![PyPI](https://img.shields.io/pypi/v/PyHakka)](https://pypi.org/project/PyHakka/)
[![npm](https://img.shields.io/npm/v/@hakkacl/hakka)](https://www.npmjs.com/package/@hakkacl/hakka)
[![crates.io](https://img.shields.io/crates/v/hakka)](https://crates.io/crates/hakka)
[![CI](https://github.com/HakkaCL/hakka/actions/workflows/ci.yml/badge.svg)](https://github.com/HakkaCL/hakka/actions/workflows/ci.yml)

**客家話計算語言學工具程式庫｜Hakka Computational Linguistics Library**

本倉庫為單一 Monorepo，面向三個語言生態提供一致的 API 與跨語言一致性測試向量（`spec/`）：

| 生態 | 套件名 | 定位與內容 | 目錄 |
|---|---|---|---|
| **Python (PyPI)** | [`PyHakka`](https://pypi.org/project/PyHakka/) | 音韻轉換、連讀變調、229 點音系元數據＋內置完整字詞典 SQLite 資料庫與 CLI | [`python/`](python/) |
| **JavaScript / TypeScript (npm)** | [`@hakkacl/hakka`](https://www.npmjs.com/package/@hakkacl/hakka) | 零依賴輕量核心：音韻解析與多方案互轉、連讀變調、229 點音系元數據（瀏覽器／Node 通用） | [`js/`](js/) |
| **Rust (crates.io)** | [`hakka`](https://crates.io/crates/hakka) | 零依賴純標準庫 Crate：音韻解析與多方案互轉、連讀變調、229 點音系元數據 | [`rust/`](rust/) |

> 若需標準惠陽腔句子級漢字轉拼音，請見姊妹倉庫 [`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka)。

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

- **多方案記音解析與無損互轉（`phon`）**：以**擴展客家語拼音方案**（簡稱**擴展客拼**，H++；scheme：`hpp`）為標準中間層，支援與國際音標（`ipa` / `ipa_value` / `ipa_chao`）、聲調符號版（`hpp_diacritic`）、廣東客家話拼音（`gd`）、香港本土語言保育協會羅馬字（`hkilang`）之間精確互轉與聲韻調切分。規範詳見 [docs/hpp-spec.md](docs/hpp-spec.md)。
- **229 個客家方言點覆蓋（`dialects` / `lexicon`）**：
  - **1 個標準腔調（預設）**：`huiyang`（標準惠陽腔，六調 `44/11/31/53/1/5`，12,528 字／26,634 詞）；
  - **10 個實地精校主力腔調（`tier="core"`）**：梅縣、長汀、興寧、五華、大埔百侯、惠陽淡水、惠陽 1987、惠東大嶺、深圳寶安、香港新界（源自 [`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables) 64,859 字條 ＋ [`Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables) 120,202 詞條）；
  - **218 個擴展方言點（`tier="mcpdict"`）**：源自 [MCPDict](https://github.com/osfans/MCPDict) 客家話板塊（628,461 字條），含臺灣六腔、閩西、贛南、粵北、方言島、16 點畬話及 4 個歷史音系斷面；
  - **臺灣六腔整詞資料**：四縣、南四縣、海陸、大埔（`tw-dabu`／臺中東勢）、饒平、詔安另收錄源自中華民國教育部《臺灣客語辭典》（CC BY-ND 3.0 TW）之 89,489 筆客觀「詞目—讀音」對照（共 16 個方言點具整詞詞庫、合計 705,848 字條／236,325 詞條）；
  - 內置確定性簡繁橋接，支援繁體與簡體直接查字、查詞、同音反查與跨點對比。
- **連讀變調與音段同化引擎（`sandhi`）**：內置梅縣（`standard` / `traditional`）、五華（「哩」字六類韻尾順同化與變調）、長汀（`standard` / `rao`）、臺灣四縣、臺灣海陸與大埔百侯規則。詳見 [docs/sandhi-rules.md](docs/sandhi-rules.md)。

---

## 快速示例

### Python (`PyHakka`)

```python
import pyhakka

# 預設腔調：標準惠陽腔（huiyang），預設方案：hpp
pyhakka.convert("tien1 ngin2 eu1", src="hpp", dst="ipa_value")  # 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
pyhakka.convert("ziim1 ngin2", src="hpp", dst="ipa", dialect="meixian")  # 'tsəm1 ŋin2'

# 查字、查詞與跨點對比（簡繁皆可）
pyhakka.lookup_char("食")                                 # 惠陽標準：sid8 [sit5]
pyhakka.lookup_word("日头")                                # 惠陽標準：日頭 ngid7 teu2
pyhakka.compare_dialects("魚", dialects=["huiyang", "meixian", "changting", "sixian"])

# 連讀變調
res = pyhakka.apply_sandhi("pag8 sied7 sied7 li3", dialect="wuhua", chars="白雪雪哩")
# res.hpp -> 'pag8 sied7 sied7 di1'
```

### JavaScript / TypeScript (`@hakkacl/hakka`)

```js
import { convert, parseSyllable, applySandhi, getDialect } from "@hakkacl/hakka";

convert("tien1 ngin2 eu1", { src: "hpp", dst: "ipa_value" }); // 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
parseSyllable("ziim1", { dialect: "meixian" });
applySandhi("hau3 shii3", { dialect: "changting" }).hpp;       // 'hau2 shii3'
getDialect("惠陽");
```

### Rust (`hakka`)

```rust
use hakka::{apply_sandhi, convert, get_dialect};

let ipa = convert("tien1 ngin2 eu1", "hpp", "ipa_value", "huiyang").unwrap();
let res = apply_sandhi("hau3 shii3", "changting", None, "standard", "hpp").unwrap();
let d = get_dialect("huiyang").unwrap();
```

### CLI（`pyhakka`）

```bash
pyhakka convert "tien1 ngin2 eu1" --to ipa_value
pyhakka lookup 日頭
pyhakka compare 魚 --dialects huiyang,meixian,changting,sixian
pyhakka sandhi "hau3 shii3" -d changting
```

---

## 資料庫與跨語言測試向量重建

```bash
python3 scripts/build_db.py
python3 scripts/export_spec_vectors.py
```

---

## 授權

- **程式碼**：[MIT License](LICENSE)
- **內置語言學資料**：詳見 [NOTICE.md](NOTICE.md)
