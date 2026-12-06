# PyHakka

客家話計算語言學 Python 工具庫（[`HakkaCL/hakka`](https://github.com/HakkaCL/hakka) Monorepo 之 Python 套件），內置離線 SQLite 資料庫與 `pyhakka` 命令列工具，零執行期外部依賴。

- **預設腔調**：標準惠陽腔（`huiyang`，六調 `44/11/31/53/1/5`，12,528 字／26,634 詞）
- **預設記音**：**Hakka Pinyin Plus (H++)**（擴展客家語拼音方案，簡稱擴展客拼；scheme：`hpp`）
- **核心模組**：
  - `pyhakka.phon`：音節解析、合法性校驗，以及在 `hpp`、`hpp_diacritic`、`ipa`、`ipa_value`、`ipa_chao`、`gd`、`hkilang` 七種方案間雙向轉換；
  - `pyhakka.dialects`：**229 個客家方言點**音系元數據與 859 個中英文別名（`1 standard + 10 core + 218 mcpdict`）；
  - `pyhakka.lexicon`：**705,848 字音條目**（全 229 點）＋ **236,325 整詞條目**（**16 個具整詞詞庫方言點**，含標準惠陽、核心 9 腔與臺灣 6 腔），內置 3,316 組簡繁自動橋接，支持查字、查詞、同音反查與跨點對比；
  - `pyhakka.sandhi`：梅縣（`standard`／`traditional`）、五華（「哩」字順同化與變調）、長汀（`standard`／`rao`）、臺灣四縣／南四縣、臺灣海陸與大埔百侯連讀變調規則。
- 若需標準惠陽腔句子級漢字轉拼音，請使用姊妹庫 [`to-hakka`](https://github.com/HakkaCL/to-hakka)。

## 安裝

```bash
pip install PyHakka
```

## 快速上手

```python
import pyhakka

# 1. 多方案音韻轉換
pyhakka.convert("tien1 ngin2 eu1", src="hpp", dst="ipa_value")  # 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
pyhakka.convert("liu1c shu5", src="hpp", dst="hpp_diacritic", dialect="tw-dabu")  # 'liuˊ shuˋ'

# 2. 查字、查詞與同音反查（簡繁皆可）
pyhakka.lookup_char("食")                                 # 惠陽標準：sid8 [sit5]
pyhakka.lookup_word("日头")                                # 惠陽標準：日頭 ngid7 teu2
pyhakka.lookup_word("火车", dialect="sixian")              # 臺灣四縣：火車 fo3 ca1
pyhakka.search_by_pron("liu1c shu5", dialect="tw-dabu", scope="word")  # 柳樹

# 3. 跨方言對比與連讀變調
pyhakka.compare_dialects("魚", dialects=["huiyang", "meixian", "changting", "sixian"])
pyhakka.apply_sandhi("pag8 sied7 sied7 li3", dialect="wuhua", chars="白雪雪哩").hpp  # 'pag8 sied7 sied7 di1'
```

## 臺灣六腔整詞查詢與別名提示

`PyHakka` 自 `0.1.2` 起收錄臺灣六腔 **89,489** 筆客觀整詞讀音（取自中華民國教育部《臺灣客語辭典》官方詞目與音讀對照，不含釋義與例句）：

- **四縣腔**：`sixian` / `tw-sixian` / `四縣`（14,859 詞條）
- **南四縣腔**：`nansixian` / `tw-nansixian` / `南四縣`（15,386 詞條）
- **海陸腔**：`hailu` / `tw-hailu` / `海陸`（15,052 詞條）
- **大埔腔（臺中東勢）**：`tw-dabu` / `dongshi` / `臺灣大埔`（14,701 詞條，支援超陰平 `1c` / `ˊ`）
- **饒平腔**：`raoping` / `tw-raoping` / `饒平`（15,135 詞條）
- **詔安腔**：`zhaoan` / `tw-zhaoan` / `詔安`（14,356 詞條）

> 注意：`dabu`／`大埔` 對應廣東梅州「大埔百侯」（`dabu-baihou`），查詢臺灣大埔腔請使用 `tw-dabu`、`dongshi` 或 `臺灣大埔`。

## CLI

```bash
pyhakka info
pyhakka dialects --with-words
pyhakka convert "tien1 ngin2 eu1" --to ipa_value
pyhakka lookup 日頭
pyhakka lookup 火車 -d sixian
pyhakka search "liu1c shu5" -d tw-dabu --scope word
pyhakka compare 魚 --dialects huiyang,meixian,changting,sixian
pyhakka sandhi "hau3 shii3" -d changting
```

## 資料來源與授權

- **程式碼**：MIT License
- **內置語言學資料**：僅含客觀「字／詞—讀音」對照（不含釋義或例句），分別依循 HakkaCL 字／詞表（CC BY 4.0）、HKILANG 與 MCPDict（MIT）、以及教育部《臺灣客語辭典》開放詞表（CC BY-ND 3.0 TW）。完整聲明見倉庫 [`NOTICE.md`](https://github.com/HakkaCL/hakka/blob/main/NOTICE.md)。
