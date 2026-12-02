# PyHakka

客家話計算語言學與方言學 Python 工具庫（[`HakkaCL/hakka`](https://github.com/HakkaCL/hakka) Monorepo 之 Python 套件）。

- **預設腔調**：標準惠陽腔（`huiyang`，六調 `44/11/31/53/1/5`）
- **預設記音**：客家語拼音擴展方案（`hps_ext`，HPS-Ext）
- **核心模組**：`pyhakka.phon`（音節解析、校驗、多方案無損互轉）、`pyhakka.dialects`（229 點音系元數據）、`pyhakka.lexicon`（查字、查詞、同音反查、跨點比較）、`pyhakka.sandhi`（連讀變調與音段同化）。
- 若需標準惠陽腔句子級漢字轉拼音，請使用姊妹庫 [`to-hakka`](https://github.com/HakkaCL/to-hakka)。
