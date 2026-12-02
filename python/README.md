# PyHakka

客家話計算語言學 Python 工具庫（[`HakkaCL/hakka`](https://github.com/HakkaCL/hakka) Monorepo 之 Python 套件）。

- **預設腔調**：標準惠陽腔（`huiyang`，六調 `44/11/31/53/1/5`）
- **預設記音**：擴展客家語拼音方案（簡稱擴展客拼，H++；scheme：`hps_ext`）
- **核心模組**：`pyhakka.phon`（音節解析、校驗、多方案無損互轉）、`pyhakka.dialects`（229 點音系元數據）、`pyhakka.lexicon`（查字、查詞、同音反查、跨點比較）、`pyhakka.sandhi`（連讀變調與音段同化）。
- 若需標準惠陽腔句子級漢字轉拼音，請使用姊妹庫 [`to-hakka`](https://github.com/HakkaCL/to-hakka)。

## 安裝

```bash
pip install PyHakka
```

## 快速上手

```python
import pyhakka

pyhakka.convert("tien1 ngin2 eu1", src="hps_ext", dst="ipa_value")  # 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
pyhakka.lookup_char("食")                                           # 惠陽標準：sid8 [sit5]
pyhakka.lookup_word("日头")                                         # 惠陽標準：日頭 ngid7 teu2
pyhakka.compare_dialects("魚", dialects=["huiyang", "meixian", "changting", "sixian"])
pyhakka.apply_sandhi("pag8 sied7 sied7 li3", dialect="wuhua", chars="白雪雪哩").hps_ext
```

## CLI

```bash
pyhakka convert "tien1 ngin2 eu1" --to ipa_value
pyhakka lookup 日頭
pyhakka compare 魚 --dialects huiyang,meixian,changting,sixian
pyhakka sandhi "hau3 shii3" -d changting
```
