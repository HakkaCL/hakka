# 資料來源與授權聲明（NOTICE）

`Hakka`（`PyHakka` / `@hakkacl/hakka` / `hakka`）的程式碼均以 [MIT License](LICENSE) 開源發佈。內置於 [`python/src/pyhakka/data/hakka.sqlite3`](python/src/pyhakka/data/hakka.sqlite3) 的語言學資料僅收錄客觀「字／詞—讀音」對應事實（**不含原書或辭典之釋義、普通話對譯、例句、同反義詞、解說文案或版面編排**），並依四個資料層級與各自上游授權獨立整理編譯。

## 資料來源與授權總覽

| 層級（`tier`） | 資料範圍 | 數量統計 | 上游來源 | 資料授權 |
|---|---|---|---|---|
| `tier="standard"` | 標準惠陽腔（預設） | 1 腔：12,528 字／26,634 詞 | [`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka) | CC BY 4.0（香港詞表上游 MIT） |
| `tier="core"` | 十大精校主力腔調 | 10 腔：64,859 字；9 腔：120,202 詞 | [`Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)、[`Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables) | CC BY 4.0（香港新界上游 MIT） |
| `tier="taiwan"` | 臺灣六腔標準音 | 6 腔：22,504 字／89,489 詞 | [臺灣教育部《臺灣客語辭典》資源下載](https://hakkadict.moe.edu.tw/resource_download/)（直接解析 `.ods` 原檔） | CC BY-ND 3.0 TW（僅抽字詞音事實） |
| `tier="mcpdict"` | 212 個擴展與歷史方言點 | 212 腔：605,097 字 | [MCPDict（漢字音典）](https://github.com/osfans/MCPDict) | MIT License |

> 合計收錄 **229 個方言點**（其中 **16 個方言點具整詞詞庫**：1 標準＋9 核心＋6 臺灣腔）、**704,988** 筆字音讀音、**236,325** 筆整詞讀音及 **3,316** 組簡繁字元對映。

---

## 1. 標準惠陽腔（`tier="standard"`）

- **涵蓋點**：`huiyang`（標準惠陽腔，六調 `44/11/31/53/1/5`，12,528 字條／26,634 詞條）。
- **來源**：[`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka)（綜合 `Hakka-Char-Tables` 與 `Hakka-Word-Tables` 整理之標準惠陽音系資料）。
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（其融合之香港本土語言保育協會原始詞音表為 MIT License）。

## 2. 十大精校主力腔調（`tier="core"`）

- **字音表**：[`HakkaCL/Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)（10 個方言點：梅縣、長汀、興寧、五華、大埔百侯、惠陽淡水、惠陽 1987、惠東大嶺、深圳寶安、香港新界，共 64,859 字條）。
- **詞音表**：[`HakkaCL/Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables)（除惠陽 1987 外共 9 個方言點，合計 120,202 詞條）。
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（其中香港新界上游字／詞資料源自香港本土語言保育協會 [hkilang/TTS](https://github.com/hkilang/TTS)，原始授權為 MIT License）。

## 3. 臺灣六腔（`tier="taiwan"`，直接取自《臺灣客語辭典》）

- **來源**：[臺灣教育部《臺灣客語辭典》資源下載](https://hakkadict.moe.edu.tw/resource_download/)（六腔詞條詞目文字 OpenDocument `.ods` 開放資料）。自 `0.1.2` 起，臺灣六腔不再經由 MCPDict 轉引，而是將**單字表（22,504 字條）與整詞表（89,489 詞條）皆直接提取自辭典 `.ods` 原檔**並獨立置於 `tier="taiwan"`，以保留純正單一授權邊界與《臺灣客語辭典》原載聲調／拼音（例如修正南四縣陰平為 `24`，並為全部臺灣單字補齊規範化 H++ 拼寫）。
- **涵蓋方言點與數量**：
  - 臺灣四縣腔（`tw-sixian`，相容別名 `sixian`／`mcp:臺灣四縣腔`）：3,856 字／14,859 詞
  - 臺灣南四縣腔（`tw-nansixian`，相容別名 `nansixian`／`mcp:臺灣南四縣腔`）：3,807 字／15,386 詞
  - 臺灣海陸腔（`tw-hailu`，相容別名 `hailu`／`mcp:臺灣海陸腔`）：3,859 字／15,052 詞
  - 臺灣大埔腔／臺中東勢（`tw-dabu`，相容別名 `dongshi`／`臺灣大埔`／`mcp:臺中東勢`）：3,832 字／14,701 詞
  - 臺灣饒平腔（`tw-raoping`，相容別名 `raoping`／`mcp:臺灣饒平腔`）：3,746 字／15,135 詞
  - 臺灣詔安腔（`tw-zhaoan`，相容別名 `zhaoan`／`mcp:臺灣詔安腔`）：3,404 字／14,356 詞
- **授權邊界（`CC BY-ND 3.0 TW`）**：
  - 六腔在資料庫與元數據均標記為純單一授權 `CC BY-ND 3.0 TW`，`char_readings.source` 與 `word_readings.source` 均標示為 `臺灣客語辭典`。
  - 原辭典整站開放資料採用「創用 CC 姓名標示—禁止改作 3.0 臺灣授權條款（CC BY-ND 3.0 TW）」。本庫透過 [`scripts/import_moe_taiwan.py`](scripts/import_moe_taiwan.py) **僅抽取客觀字／詞形與讀音事實對照**（`字／詞目`、`H++` 拼音、`IPA` 及極簡語音標籤如 `又讀`、`俗音`、`合音`、`小稱變調讀`、`文讀`、`白讀` 等），依公開音韻規範轉換為 H++ 與國際音標；**絕不包含原辭典任何釋義、例句、同反義詞、普通話對譯或解說文案**。使用者取用此層資料時，須遵守姓名標示及不得以該辭典文本進行改作散布之規範。

## 4. 擴展方言點與歷史斷面（`tier="mcpdict"`）

- **來源**：[MCPDict（漢字音典）](https://github.com/osfans/MCPDict) 客家話板塊（**212** 個方言點，**605,097** 字條；已剔除改由《臺灣客語辭典》直接收錄之臺灣六腔），涵蓋閩西、贛南、粵北、海外與各地客家方言島、16 點畬話及 4 個歷史音系斷面（1860 新安、1900 梅惠、1919 汀州、1926 綜合）。
- **授權**：[MIT License](https://github.com/osfans/MCPDict/blob/master/LICENSE)。

## 5. 學術引用與致謝

- 229 個方言點的逐點參考文獻均完整保留於 SQLite `dialects.reference` 欄位及 [`spec/dialects.json`](spec/dialects.json)（可經由 `get_dialect(name)` 查詢）。
- 連讀變調與音段同化規則的文獻出處逐條列於 [`docs/sandhi-rules.md`](docs/sandhi-rules.md)。
