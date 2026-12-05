# 資料來源與授權聲明（NOTICE）

`Hakka`（`PyHakka` / `@hakkacl/hakka` / `hakka`）的程式碼以 [MIT License](LICENSE) 開源發佈。內置於 `python/src/pyhakka/data/hakka.sqlite3` 的語言學資料均屬客觀「字／詞—讀音」對應事實（不含原書釋義、普通話譯文、例句或版面編排），並依各自上游開源授權整理編譯：

## 1. 標準惠陽腔（`tier="standard"`）

- **來源**：[`HakkaCL/to-hakka`](https://github.com/HakkaCL/to-hakka)（標準惠陽腔，基於 `Hakka-Char-Tables` 與 `Hakka-Word-Tables` 資料整理）
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（香港本土語言保育協會原始資料為 MIT）

## 2. 十大精校主力腔調（`tier="core"`）

- **字音表**：[`HakkaCL/Hakka-Char-Tables`](https://github.com/HakkaCL/Hakka-Char-Tables)（10 個方言點，64,859 字條）
- **詞音表**：[`HakkaCL/Hakka-Word-Tables`](https://github.com/HakkaCL/Hakka-Word-Tables)（9 個方言點，120,202 詞條）
- **授權**：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 臺灣教育部《臺灣客語辭典》（臺灣六腔詞表，CC BY-ND 3.0 TW）

- **來源**：[中華民國教育部《臺灣客語辭典》資源下載](https://hakkadict.moe.edu.tw/resource_download/)
- **涵蓋方言點（6 腔，共 89,489 詞條讀音）**：臺灣四縣腔（`mcp:臺灣四縣腔`）、臺灣南四縣腔（`mcp:臺灣南四縣腔`）、臺灣海陸腔（`mcp:臺灣海陸腔`）、臺灣大埔腔／臺中東勢（`mcp:臺中東勢`，別名 `tw-dabu`）、臺灣饒平腔（`mcp:臺灣饒平腔`）、臺灣詔安腔（`mcp:臺灣詔安腔`）
- **處理與授權邊界（CC BY-ND 3.0 TW）**：原辭典整站資料採用「創用 CC 姓名標示—禁止改作 3.0 臺灣授權條款（CC BY-ND 3.0 TW）」。本庫僅從官方開放資料提取**客觀詞條與讀音事實對照**（`詞目`、`H++ 拼音`、`IPA` 與語音標籤），將原文拼音系統正規化對應為 H++ 與國際音標；**不包含任何釋義、例句、同反義詞、普通話翻譯或原書解說文案**。各該臺灣腔調詞條記錄於 `dialects.source_license` 與 `word_readings.source` 均明確標示來源與授權條款。（其中香港新界上游資料源自香港本土語言保育協會 [hkilang/TTS](https://github.com/hkilang/TTS)，原始授權為 MIT）

## 3. 擴展方言點與歷史斷面（`tier="mcpdict"`）

- **來源**：[MCPDict（漢字音典）](https://github.com/osfans/MCPDict) 客家話板塊（218 個方言點，628,461 字條）
- **授權**：[MIT License](https://github.com/osfans/MCPDict/blob/master/LICENSE)

## 4. 學術引用與致謝

- 各點具體參考文獻保留於資料庫 `dialects` 元數據表及 `spec/dialects.json`（可透過 `get_dialect(name)` 查詢）。
- 連讀變調與音段同化規則的文獻出處逐條列於 [docs/sandhi-rules.md](docs/sandhi-rules.md)。
