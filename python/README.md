# PyHakka

客家話計算語言學 Python 工具庫，內置離線 SQLite 資料庫與 `pyhakka` 命令列工具，零執行期外部依賴。

- **預設腔調**：標準惠陽腔（`huiyang`，六調 `44/11/31/53/1/5`，12,528 字／26,634 詞）
- **預設記音**：**Hakka Pinyin Plus (H++)**（scheme：`hpp`）
- **核心模組**：
  - `pyhakka.phon`：音節解析、校驗與在 `hpp`、`hpp_diacritic`、`ipa`、`ipa_value`、`ipa_chao`、`gd`、`hkilang`（調符版）、`hkilang_numeric`（數字版）間雙向轉換；
  - `pyhakka.dialects`：**229 個客家方言點**音系元數據與 871 個別名（`1 standard + 10 core + 6 taiwan + 212 mcpdict`）；
  - `pyhakka.lexicon`：**706,724 字音**與 **242,254 詞音**（16 點具整詞詞庫），內置 3,316 組簡繁自動橋接，支援查字、查詞、同音反查與跨點對比；
  - `pyhakka.sandhi`：梅縣（`standard`／`traditional`）、五華（「哩」字順同化與變調）、長汀（`standard`／`rao`）、臺灣四縣／南四縣、臺灣海陸與大埔百侯連讀變調規則；
  - `pyhakka.g2p`：多腔句子級字音轉換（16 詞庫腔調＋全 229 點字音／中古音回退），逐詞元標記 `provenance` 並可選輸出表層連讀變調音；
  - `pyhakka.mc`：3,467 個《切韻》中古音地位、17,156 組字—地位對映、105 項音韻特徵（24,045 筆方言編碼）與 240,314 筆條件反射先驗，支援按條件檢索今讀與預測缺字讀音；
  - `pyhakka.dialectometry`：純標準庫 CLTS 4.0.2 音韻距離（`phonetic_distance`）、96 特徵分支學距離（`cladistic_distance`）、近鄰／全矩陣與二維驚奇度異常分類（`surprisal_score`）。
- 若僅需超輕量（< 1 MB）標準惠陽腔句子級轉拼音，亦可使用姊妹庫 [`to-hakka`](https://github.com/HakkaCL/to-hakka)。

## 安裝

```bash
pip install PyHakka
```

## 快速上手

```python
import pyhakka

# 1. 多方案音韻轉換
pyhakka.convert("tien1 ngin2 eu1", src="hpp", dst="ipa_value")  # 'tʰien⁴⁴ ŋin¹¹ eu⁴⁴'
pyhakka.convert("liu01 shu5", src="hpp", dst="hpp_diacritic", dialect="tw-dabu")  # 'liuˊ shuˋ'

# 2. 查字、查詞與同音反查（簡繁皆可）
pyhakka.lookup_char("食")                                 # 惠陽標準：sid8 [sit5]
pyhakka.lookup_word("日头")                                # 惠陽標準：日頭 ngid7 teu2
pyhakka.lookup_word("火车", dialect="sixian")              # 臺灣四縣：火車 fo3 ca1
pyhakka.search_by_pron("liu01 shu5", dialect="tw-dabu", scope="word")  # 柳樹

# 3. 跨方言對比與連讀變調
pyhakka.compare_dialects("魚", dialects=["huiyang", "meixian", "changting", "sixian"])
pyhakka.apply_sandhi("pag8 sied7 sied7 li3", dialect="wuhua", chars="白雪雪哩").hpp  # 'pag8 sied7 sied7 di1'

# 4. 多腔句子級 G2P（支援連讀變調與中古音回退）
pyhakka.g2p("你聽我講", dialect="changting", sandhi=True).surface_pron  # 'ni1 teng1 ngo2 goong3'
pyhakka.g2p("㔶", dialect="meixian", fallback="mc").tokens[0].provenance  # 'mc_predicted'

# 5. 中古音查詢與方言計量距離
pyhakka.lookup_mc("魚")
pyhakka.compare_mc_feature("TONE_01", dialects=["meixian", "changting", "tw-hailu"])
pyhakka.cladistic_distance("meixian", "changting")
pyhakka.phonetic_distance("meixian", "changting")
pyhakka.surprisal_score("拖", "wuhua")
```

## 臺灣六腔字詞查詢（`tier="taiwan"`）

`tier="taiwan"` 收錄源自臺灣教育部《臺灣客語辭典》的臺灣六腔字詞讀音對照，共 **22,504 字／89,489 詞**（支援 `sixian`、`tw-*` 及舊 `mcp:臺灣*` 別名）：

- **四縣腔**：`tw-sixian` / `sixian` / `四縣`（3,856 字／14,859 詞）
- **南四縣腔**：`tw-nansixian` / `nansixian` / `南四縣`（3,807 字／15,386 詞，陰平 `24`）
- **海陸腔**：`tw-hailu` / `hailu` / `海陸`（3,859 字／15,052 詞）
- **大埔腔（臺中東勢）**：`tw-dabu` / `dongshi` / `臺灣大埔`（3,832 字／14,701 詞，支援超陰平 `01` / `ˊ`）
- **饒平腔**：`tw-raoping` / `raoping` / `饒平`（3,746 字／15,135 詞）
- **詔安腔**：`tw-zhaoan` / `zhaoan` / `詔安`（3,404 字／14,356 詞）

> 注意：`dabu`／`大埔` 對應廣東梅州「大埔百侯」（`dabu-baihou`），查詢臺灣大埔腔請使用 `tw-dabu`、`dongshi` 或 `臺灣大埔`。

## CLI

```bash
pyhakka info
pyhakka dialects --tier taiwan
pyhakka dialects --with-words
pyhakka convert "tien1 ngin2 eu1" --to ipa_value
pyhakka lookup 日頭
pyhakka lookup 火車 -d sixian
pyhakka search "liu01 shu5" -d tw-dabu --scope word
pyhakka compare 魚 --dialects huiyang,meixian,changting,sixian
pyhakka sandhi "hau3 shii3" -d changting
pyhakka g2p "你聽我講" -d changting --sandhi
pyhakka mc 魚
pyhakka mc --feature TONE_01 --dialects meixian,changting,tw-hailu
pyhakka distance meixian changting --metric phonetic
pyhakka distance meixian --nearest 5 --metric cladistic
```

## 資料來源與授權

- **程式碼**：MIT License
- **內置語言學資料**：僅含字詞讀音對照，依層級分別適用 `CC BY 4.0`、`CC BY-ND 3.0 TW` 與 `MIT`。完整聲明見 [`NOTICE.md`](https://github.com/HakkaCL/hakka/blob/main/NOTICE.md)。
