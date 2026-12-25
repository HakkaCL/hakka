# 資料來源與授權聲明（NOTICE）

`Hakka`（`PyHakka` / `@hakkacl/hakka` / `hakka`）的程式碼均以 [MITNC-1.1](LICENSE)（MIT + No Capture）授權發佈。內置於 [`python/src/pyhakka/data/hakka.sqlite3`](python/src/pyhakka/data/hakka.sqlite3) 的語言學資料僅收錄客觀「字／詞—讀音」對照，不含原書或辭典之釋義、對譯、例句與版面編排，並依四個層級與上游授權獨立整理。

## 資料來源與授權總覽

| 層級（`tier`） | 資料範圍 | 數量統計 | 上游來源 | 資料授權 |
|---|---|---|---|---|
| `tier="standard"` | 標準惠陽腔 | 1 腔：12,528 字／26,634 詞 | [`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka) | CC BY 4.0（上游香港詞表 MIT） |
| `tier="core"` | 十大主力腔調 | 10 腔：66,595 字；9 腔：126,131 詞 | [`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)、[`Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables) | CC BY 4.0（上游香港新界 MIT） |
| `tier="taiwan"` | 臺灣六腔 | 6 腔：22,504 字／89,489 詞 | [臺灣教育部《臺灣客語辭典》](https://hakkadict.moe.edu.tw/resource_download/) | CC BY-ND 3.0 TW |
| `tier="mcpdict"` | 擴展與歷史方言點 | 212 腔：605,097 字 | [MCPDict（漢字音典）](https://github.com/osfans/MCPDict) | MIT License |
| 中古音與音韻特徵 | 《切韻》地位、105 項特徵與反射先驗 | 3,467 地位／17,156 字對映／24,045 特徵值／240,314 先驗 | [Tshet-Uinh / 切韻音系](https://github.com/nk2028/qieyun-data) 與 HakkaCL 音韻分析 | CC0 1.0 / CC BY 4.0 |

> 合計 **229 個方言點**、**706,724** 筆字音、**242,254** 筆整詞讀音（16 點具整詞詞庫）、**3,316** 組簡繁對映，以及跨 229 點之中古音與音韻特徵表。

---

## 1. 標準惠陽腔（`tier="standard"`）

- **涵蓋點**：`huiyang`（標準惠陽腔，六調 `44/11/31/53/1/5`，12,528 字／26,634 詞）。
- **來源**：[`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka)。
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，其中融合之香港詞音表上游為 MIT License。

## 2. 十大主力腔調（`tier="core"`）

- **字音表**：[`HakkaCL/Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)（梅縣、長汀、興寧、五華、大埔百侯、惠陽淡水、惠陽 1987、惠東大嶺、深圳寶安、香港新界，共 66,595 字）。
- **詞音表**：[`HakkaCL/Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables)（除惠陽 1987 外共 9 個方言點，合計 126,131 詞）。
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，其中香港新界資料源自 [hkilang/TTS](https://github.com/hkilang/TTS)（MIT License）。

## 3. 臺灣六腔（`tier="taiwan"`）

- **來源**：[臺灣教育部《臺灣客語辭典》](https://hakkadict.moe.edu.tw/resource_download/)，共 22,504 字／89,489 詞：
  - 臺灣四縣腔 `tw-sixian`：3,856 字／14,859 詞
  - 臺灣南四縣腔 `tw-nansixian`：3,807 字／15,386 詞
  - 臺灣海陸腔 `tw-hailu`：3,859 字／15,052 詞
  - 臺灣大埔腔 `tw-dabu`：3,832 字／14,701 詞
  - 臺灣饒平腔 `tw-raoping`：3,746 字／15,135 詞
  - 臺灣詔安腔 `tw-zhaoan`：3,404 字／14,356 詞
- **授權**：[CC BY-ND 3.0 TW](https://creativecommons.org/licenses/by-nd/3.0/tw/)。本層僅收錄轉寫為 H++ 與 IPA 的字詞讀音對照及基本語音標註，不含釋義、例句、同反義詞、對譯或解說文案；取用時須遵守姓名標示及不得改作原辭典文本之規範。

## 4. 擴展方言點與歷史斷面（`tier="mcpdict"`）

- **來源**：[MCPDict（漢字音典）](https://github.com/osfans/MCPDict) 客家話板塊 212 個方言點，共 605,097 字條（含閩西、贛南、粵北、方言島、16 點畬話及 4 個歷史音系斷面）。
- **授權**：[MIT License](https://github.com/osfans/MCPDict/blob/master/LICENSE)。

## 5. 中古音與音段特徵元數據

- **中古音地位、105 項音韻特徵與反射先驗**：《切韻》地位表與漢字—地位對映上游源自 [nk2028/qieyun-data](https://github.com/nk2028/qieyun-data)（CC0 1.0）；跨 229 點之 105 項音韻特徵編碼與條件反射先驗由 HakkaCL 依本庫收錄音系編譯整理（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)），收錄於 [`data/mc/`](data/mc/)。
- **CLTS 音段特徵表**：`pyhakka.dialectometry.clts_features` 內嵌之 211 個規範 BIPA 音段特徵源自 [CLDF-CLTS v4.0.2](https://github.com/cldf-clts/clts)（CC BY 4.0，List et al.）。

## 6. 學術引用

- 229 個方言點的逐點參考文獻均收錄於 SQLite `dialects.reference` 欄位及 [`spec/dialects.json`](spec/dialects.json)。
- 連讀變調與音段同化規則的文獻出處列於 [`docs/sandhi-rules.md`](docs/sandhi-rules.md)。
