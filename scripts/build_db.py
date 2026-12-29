#!/usr/bin/env python3
"""Deterministic compiler for PyHakka's bundled SQLite database.

Compiles curated char/word tables from Hakka-Char-Tables and
Hakka-Word-Tables (CC BY 4.0), direct single-char and multi-char entries for the
six Taiwanese Hakka varieties from MOE Taiwan Hakka Dictionary (CC BY-ND 3.0 TW),
and the remaining 212 Hakka varieties from MCPDict (MIT), into a compact,
indexed, read-only SQLite database at `src/pyhakka/data/hakka.sqlite3` plus
`src/pyhakka/data/manifest.json`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

# Allow importing `pyhakka.phon` from the monorepo `python/src` during DB build
_PY_SRC = Path(__file__).resolve().parents[1] / "python" / "src"
if str(_PY_SRC) not in sys.path:
    sys.path.insert(0, str(_PY_SRC))

try:
    from opencc import OpenCC
except ImportError:  # pragma: no cover - optional build dependency
    OpenCC = None  # type: ignore[assignment]


READING_MARKS = frozenset("-=+*@?")
TONE_TAIL_RE = re.compile(r"([0-9]+)$")

# Standard Huiyang — default HakkaCL standard variety shared with `to-hakka`.
STANDARD_HUIYANG: dict[str, Any] = {
    "slug": "huiyang",
    "name_trad": "惠陽（標準）",
    "name_simp": "惠阳（标准）",
    "subgroup": "客家話－粵臺片－梅惠小片",
    "location": "廣東/惠州/惠陽（廣義惠陽／新惠通用標準）",
    "lat": 22.790000,
    "lon": 114.467000,
    "tones": {
        "1": {"name": "陰平", "value": "44"},
        "2": {"name": "陽平", "value": "11"},
        "3": {"name": "上聲", "value": "31"},
        "5": {"name": "去聲", "value": "53"},
        "7": {"name": "陰入", "value": "1"},
        "8": {"name": "陽入", "value": "5"},
    },
    "aliases": [
        "惠陽",
        "惠阳",
        "惠陽話",
        "惠阳话",
        "標準惠陽",
        "标准惠陽",
        "标准惠阳",
        "惠陽標準",
        "惠阳标准",
        "huiyang",
        "hy",
        "standard",
    ],
    "reference": "HakkaCL 標準惠陽腔（六調 44/11/31/53/1/5、泥來分立 n/l、保留 ien/ied、遇三 u、流攝 eu、濁去歸去聲 5）",
    "license": "CC BY 4.0",
}

# Canonical metadata for the 10 curated HakkaCL core varieties.
CORE_DIALECTS: list[dict[str, Any]] = [
    {
        "slug": "meixian",
        "name_trad": "梅縣",
        "name_simp": "梅县",
        "char_file": "meixian/梅縣.tsv",
        "word_file": "meixian/梅縣.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/梅州/梅江（梅城上水）",
        "lat": 24.299112,
        "lon": 116.117582,
        "tones": {
            "1": {"name": "陰平", "value": "44"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "52"},
            "7": {"name": "陰入", "value": "1"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["梅縣", "梅县", "梅縣話", "梅县话", "meixian", "mx"],
        "reference": "張維耿《客家方言標準音詞典》（2020）；黃雪貞《梅縣方言詞典》（1995）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "changting",
        "name_trad": "長汀",
        "name_simp": "长汀",
        "char_file": "changting/長汀.tsv",
        "word_file": "changting/長汀.tsv",
        "subgroup": "客家話－汀州片",
        "location": "福建/龍巖/長汀",
        "lat": 25.836529,
        "lon": 116.352851,
        "tones": {
            "1": {"name": "陰平", "value": "33"},
            "2": {"name": "陽平", "value": "24"},
            "3": {"name": "上聲", "value": "42"},
            "5": {"name": "陰去", "value": "54"},
            "6": {"name": "陽去", "value": "21"},
        },
        "aliases": ["長汀", "长汀", "長汀話", "长汀话", "changting", "ct"],
        "reference": "周存《長汀話詞典》（世界圖書出版廣東有限公司，2023）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "xingning",
        "name_trad": "興寧",
        "name_simp": "兴宁",
        "char_file": "xingning/興寧.tsv",
        "word_file": "xingning/興寧.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/梅州/興寧",
        "lat": 24.136753,
        "lon": 115.735283,
        "tones": {
            "1": {"name": "陰平", "value": "44"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "21"},
            "5": {"name": "去聲", "value": "52"},
            "7": {"name": "陰入", "value": "2"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["興寧", "兴宁", "興寧話", "兴宁话", "xingning", "xn"],
        "reference": "饒秉才《興寧客家話詞典》（廣東人民出版社，2017）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "wuhua",
        "name_trad": "五華",
        "name_simp": "五华",
        "char_file": "wuhua/五華.tsv",
        "word_file": "wuhua/五華.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/梅州/五華/華城",
        "lat": 24.068558,
        "lon": 115.632366,
        "tones": {
            "1": {"name": "陰平", "value": "55"},
            "2": {"name": "陽平", "value": "35"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "51"},
            "7": {"name": "陰入", "value": "1"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["五華", "五华", "五華華城", "五华华城", "wuhua", "wh"],
        "reference": "朱炳玉《五華客家話研究》（華南理工大學出版社，2010）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "dabu-baihou",
        "name_trad": "大埔百侯",
        "name_simp": "大埔百侯",
        "char_file": "dabu-baihou/大埔百侯.tsv",
        "word_file": "dabu-baihou/大埔百侯.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/梅州/大埔/百侯",
        "lat": 24.303727,
        "lon": 116.779967,
        "tones": {
            "1": {"name": "陰平", "value": "45"},
            "2": {"name": "陽平", "value": "224"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "51"},
            "7": {"name": "陰入", "value": "21"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["大埔百侯", "大埔", "百侯", "dabu", "baihou", "dabu-baihou", "db"],
        "reference": "何耿鏞《客家方言詞典》（新加坡文藝協會，2012）；臺灣教育部推薦用字；母語者田調",
        "license": "CC BY 4.0",
    },
    {
        "slug": "huiyang-danshui",
        "name_trad": "惠陽淡水",
        "name_simp": "惠阳淡水",
        "char_file": "huiyang-danshui/惠陽淡水.tsv",
        "word_file": "huiyang-danshui/惠陽淡水.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/惠州/惠陽/淡水",
        "lat": 22.790000,
        "lon": 114.467000,
        "tones": {
            "1": {"name": "陰平", "value": "44"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "53"},
            "7": {"name": "陰入", "value": "1"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["惠陽淡水", "惠阳淡水", "淡水", "danshui", "huiyang-danshui"],
        "reference": "《惠陽縣志》第三十七篇〈方言〉（廣東人民出版社，2003）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "huiyang-1987",
        "name_trad": "惠陽1987",
        "name_simp": "惠阳1987",
        "char_file": "huiyang-1987/惠陽1987.tsv",
        "word_file": None,
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/惠州/惠陽",
        "lat": 22.790000,
        "lon": 114.467000,
        "tones": {
            "1": {"name": "陰平", "value": "44"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "53"},
            "7": {"name": "陰入", "value": "1"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["惠陽1987", "惠阳1987", "huiyang-1987"],
        "reference": "周日健〈廣東省惠陽客家話音系〉，《方言》1987年第3期",
        "license": "CC BY 4.0",
    },
    {
        "slug": "huidong-daling",
        "name_trad": "惠東大嶺",
        "name_simp": "惠东大岭",
        "char_file": "huidong-daling/惠東大嶺.tsv",
        "word_file": "huidong-daling/惠東大嶺.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/惠州/惠東/大嶺",
        "lat": 22.984000,
        "lon": 114.720000,
        "tones": {
            "1": {"name": "陰平", "value": "44"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "53"},
            "7": {"name": "陰入", "value": "1"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": ["惠東大嶺", "惠东大岭", "惠東", "惠东", "huidong", "daling", "huidong-daling", "hd"],
        "reference": "《客家話通用詞典》「惠」欄（2004）；周日健〈廣東省惠東客家方言的語綴〉（1994）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "shenzhen-baoan",
        "name_trad": "深圳寶安",
        "name_simp": "深圳宝安",
        "char_file": "shenzhen-baoan/深圳寶安.tsv",
        "word_file": "shenzhen-baoan/深圳寶安.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "廣東/深圳/寶安",
        "lat": 22.555000,
        "lon": 113.883000,
        "tones": {
            "1": {"name": "陰平", "value": ""},
            "2": {"name": "陽平", "value": ""},
            "3": {"name": "上聲", "value": ""},
            "5": {"name": "去聲", "value": ""},
            "7": {"name": "陰入", "value": ""},
            "8": {"name": "陽入", "value": ""},
        },
        "aliases": ["深圳寶安", "深圳宝安", "寶安", "宝安", "baoan", "shenzhen-baoan", "sz"],
        "reference": "《客家話大辭典》（寶安腔）網絡版（hakkadictionary.com）",
        "license": "CC BY 4.0",
    },
    {
        "slug": "hongkong-newterritories",
        "name_trad": "香港新界",
        "name_simp": "香港新界",
        "char_file": "hongkong-newterritories/香港新界.tsv",
        "word_file": "hongkong-newterritories/香港新界.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "香港/新界",
        "lat": 22.444500,
        "lon": 114.022200,
        "tones": {
            "1": {"name": "陰平", "value": ""},
            "2": {"name": "陽平", "value": ""},
            "3": {"name": "上聲", "value": ""},
            "5": {"name": "去聲", "value": ""},
            "7": {"name": "陰入", "value": ""},
            "8": {"name": "陽入", "value": ""},
        },
        "aliases": [
            "香港新界",
            "香港",
            "新界",
            "hongkong",
            "hk",
            "hkilang",
            "hongkong-newterritories",
        ],
        "reference": "香港本土語言保育協會《發音字典》與詞表（github.com/hkilang/TTS，MIT）",
        "license": "MIT / CC BY 4.0",
    },
]

# Canonical metadata for the 6 Taiwanese Hakka varieties (`tier="taiwan"`).
# Both characters and words derive directly from MOE 《臺灣客語辭典》
# factual word/character–pronunciation data (CC BY-ND 3.0 TW).
TAIWAN_DIALECTS: list[dict[str, Any]] = [
    {
        "slug": "tw-sixian",
        "name_trad": "臺灣四縣腔",
        "name_simp": "台湾四县腔",
        "char_file": "sixian.tsv",
        "word_file": "sixian.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "臺灣/苗栗",
        "lat": 24.566879,
        "lon": 120.830761,
        "is_island": 1,
        "tones": {
            "1": {"name": "陰平", "value": "24"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "55"},
            "7": {"name": "陰入", "value": "2"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": [
            "tw-sixian",
            "sixian",
            "四縣",
            "四县",
            "臺灣四縣",
            "台灣四縣",
            "臺灣四縣腔",
            "台灣四縣腔",
            "台湾四县",
            "台湾四县腔",
            "mcp:臺灣四縣腔",
            "mcp:台湾四县腔",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
    {
        "slug": "tw-nansixian",
        "name_trad": "臺灣南四縣腔",
        "name_simp": "台湾南四县腔",
        "char_file": "nansixian.tsv",
        "word_file": "nansixian.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "臺灣/屏東/新埤、佳冬、長治、麒洛、內埔、竹田、鹽埔、萬巒、高樹",
        "lat": 22.473447,
        "lon": 120.560255,
        "is_island": 1,
        "tones": {
            "1": {"name": "陰平", "value": "24"},
            "2": {"name": "陽平", "value": "11"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "55"},
            "7": {"name": "陰入", "value": "2"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": [
            "tw-nansixian",
            "nansixian",
            "南四縣",
            "南四县",
            "臺灣南四縣",
            "台灣南四縣",
            "臺灣南四縣腔",
            "台灣南四縣腔",
            "台湾南四县",
            "台湾南四县腔",
            "mcp:臺灣南四縣腔",
            "mcp:台湾南四县腔",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
    {
        "slug": "tw-hailu",
        "name_trad": "臺灣海陸腔",
        "name_simp": "台湾海陆腔",
        "char_file": "hailu.tsv",
        "word_file": "hailu.tsv",
        "subgroup": "客家話－海陸片",
        "location": "臺灣/桃園、新竹",
        "lat": 24.902334,
        "lon": 120.986627,
        "is_island": 1,
        "tones": {
            "1": {"name": "陰平", "value": "53"},
            "2": {"name": "陽平", "value": "55"},
            "3": {"name": "上聲", "value": "24"},
            "5": {"name": "陰去", "value": "11"},
            "6": {"name": "陽去", "value": "33"},
            "7": {"name": "陰入", "value": "5"},
            "8": {"name": "陽入", "value": "2"},
        },
        "aliases": [
            "tw-hailu",
            "hailu",
            "海陸",
            "海陆",
            "臺灣海陸",
            "台灣海陸",
            "臺灣海陸腔",
            "台灣海陸腔",
            "台湾海陆",
            "台湾海陆腔",
            "mcp:臺灣海陸腔",
            "mcp:台湾海陆腔",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
    {
        "slug": "tw-dabu",
        "name_trad": "臺灣大埔腔",
        "name_simp": "台湾大埔腔",
        "char_file": "dabu.tsv",
        "word_file": "dabu.tsv",
        "subgroup": "客家話－粵臺片－梅惠小片",
        "location": "臺灣/臺中/東勢",
        "lat": 24.258694,
        "lon": 120.828167,
        "is_island": 1,
        "tones": {
            "1": {"name": "陰平", "value": "33"},
            "01": {"name": "超陰平", "value": "35"},
            "2": {"name": "陽平", "value": "113"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "53"},
            "7": {"name": "陰入", "value": "21"},
            "8": {"name": "陽入", "value": "54"},
        },
        "aliases": [
            "tw-dabu",
            "dongshi",
            "東勢",
            "东势",
            "臺中東勢",
            "台中东势",
            "臺灣大埔",
            "台灣大埔",
            "臺灣大埔腔",
            "台灣大埔腔",
            "台湾大埔",
            "台湾大埔腔",
            "mcp:臺中東勢",
            "mcp:台中东势",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
    {
        "slug": "tw-raoping",
        "name_trad": "臺灣饒平腔",
        "name_simp": "台湾饶平腔",
        "char_file": "raoping.tsv",
        "word_file": "raoping.tsv",
        "subgroup": "客家話－汀州片",
        "location": "臺灣/新竹、桃園、苗栗",
        "lat": 24.317287,
        "lon": 120.836268,
        "is_island": 0,
        "tones": {
            "1": {"name": "陰平", "value": "11"},
            "2": {"name": "陽平", "value": "55"},
            "3": {"name": "上聲", "value": "53"},
            "5": {"name": "去聲", "value": "24"},
            "7": {"name": "陰入", "value": "2"},
            "8": {"name": "陽入", "value": "5"},
        },
        "aliases": [
            "tw-raoping",
            "raoping",
            "饒平",
            "饶平",
            "臺灣饒平",
            "台灣饒平",
            "臺灣饒平腔",
            "台灣饒平腔",
            "台湾饶平",
            "台湾饶平腔",
            "mcp:臺灣饒平腔",
            "mcp:台湾饶平腔",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
    {
        "slug": "tw-zhaoan",
        "name_trad": "臺灣詔安腔",
        "name_simp": "台湾诏安腔",
        "char_file": "zhaoan.tsv",
        "word_file": "zhaoan.tsv",
        "subgroup": "客家話－汀州片",
        "location": "臺灣/雲林/二崙、崙背/來惠（二崙）、崙前（崙背）",
        "lat": 23.765374,
        "lon": 120.369813,
        "is_island": 0,
        "tones": {
            "1": {"name": "陰平", "value": "11"},
            "2": {"name": "陽平", "value": "53"},
            "3": {"name": "上聲", "value": "31"},
            "5": {"name": "去聲", "value": "55"},
            "7": {"name": "陰入", "value": "24"},
            "8": {"name": "陽入", "value": "43"},
        },
        "aliases": [
            "tw-zhaoan",
            "zhaoan",
            "詔安",
            "诏安",
            "臺灣詔安",
            "台灣詔安",
            "臺灣詔安腔",
            "台灣詔安腔",
            "台湾诏安",
            "台湾诏安腔",
            "mcp:臺灣詔安腔",
            "mcp:台湾诏安腔",
        ],
        "reference": "臺灣教育部《臺灣客語辭典》（CC BY-ND 3.0 TW，僅提取客觀字詞與讀音對照）",
        "license": "CC BY-ND 3.0 TW",
    },
]

# Taiwan varieties are sourced directly from MOE 《臺灣客語辭典》 data (tier="taiwan"),
# so skip their duplicate entries in MCPDict.
TAIWAN_MCP_EXCLUDED: frozenset[str] = frozenset(
    {
        "臺灣四縣腔",
        "臺灣南四縣腔",
        "臺灣海陸腔",
        "臺中東勢",
        "臺灣饒平腔",
        "臺灣詔安腔",
    }
)

# Extra human-friendly aliases pointing to notable MCPDict Hakka varieties.
MCP_EXTRA_ALIASES: dict[str, list[str]] = {
    "陸河": ["luhe", "陆河"],
    "惠州": ["huizhou", "惠州"],
    "1860新安": ["1860-xinan", "1860新安"],
    "1900梅惠": ["1900-meihui", "1900梅惠"],
    "1919汀州": ["1919-tingzhou", "1919汀州"],
    "1926綜合": ["1926-zonghe", "1926綜合", "1926综合"],
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_latlon(geo: str | None) -> tuple[float | None, float | None]:
    if not geo or "," not in geo:
        return None, None
    parts = [p.strip() for p in geo.split(",", 1)]
    try:
        lon = float(parts[0])
        lat = float(parts[1])
        return lat, lon
    except ValueError:
        return None, None


def normalize_subgroup(value: str | None) -> str | None:
    """Normalize the simplified 粤 variant found in some MCPDict metadata rows."""
    if not value:
        return value
    return value.replace("粤", "粵")


def normalize_mcp_tones(raw: Any) -> dict[str, dict[str, str]]:
    if isinstance(raw, str):
        raw = raw.strip()
        if not raw:
            return {}
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return {}
    if not isinstance(raw, dict):
        return {}
    out: dict[str, dict[str, str]] = {}
    for k, v in raw.items():
        if isinstance(v, list) and len(v) >= 4:
            out[str(k)] = {"name": str(v[3]), "value": str(v[0])}
    return out


def split_mcp_ipa_entry(raw_ipa: str) -> list[tuple[str, str, str]]:
    """Split an MCPDict IPA cell into [(clean_ipa, tone, mark), ...]."""
    results: list[tuple[str, str, str]] = []
    for piece in raw_ipa.split("/"):
        tok = piece.strip().replace("`", "")
        if not tok:
            continue
        mark = ""
        while tok and tok[-1] in READING_MARKS:
            mark = tok[-1] + mark
            tok = tok[:-1]
        if not tok:
            continue
        m = TONE_TAIL_RE.search(tok)
        tone = m.group(1) if m else ""
        results.append((tok, tone, mark))
    return results


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode = OFF;
        PRAGMA synchronous = OFF;
        PRAGMA page_size = 4096;

        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE dialects (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE NOT NULL,
            name_trad TEXT NOT NULL,
            name_simp TEXT NOT NULL,
            tier TEXT NOT NULL,
            subgroup TEXT,
            location TEXT,
            lat REAL,
            lon REAL,
            is_island INTEGER NOT NULL DEFAULT 0,
            is_historical INTEGER NOT NULL DEFAULT 0,
            tones_json TEXT NOT NULL,
            use_tone_value INTEGER NOT NULL DEFAULT 0,
            has_words INTEGER NOT NULL DEFAULT 0,
            char_count INTEGER NOT NULL DEFAULT 0,
            word_count INTEGER NOT NULL DEFAULT 0,
            source_license TEXT NOT NULL,
            reference TEXT
        );

        CREATE TABLE dialect_aliases (
            alias TEXT PRIMARY KEY,
            dialect_id INTEGER NOT NULL REFERENCES dialects(id)
        );

        CREATE TABLE char_readings (
            char TEXT NOT NULL,
            dialect_id INTEGER NOT NULL,
            seq INTEGER NOT NULL,
            hpp TEXT,
            ipa TEXT NOT NULL,
            form TEXT,
            mark TEXT,
            source TEXT,
            note TEXT,
            PRIMARY KEY (char, dialect_id, seq)
        ) WITHOUT ROWID;

        CREATE TABLE word_readings (
            dialect_id INTEGER NOT NULL,
            word TEXT NOT NULL,
            seq INTEGER NOT NULL,
            word_simp TEXT,
            hpp TEXT NOT NULL,
            ipa TEXT NOT NULL,
            char_len INTEGER NOT NULL,
            entry_type TEXT NOT NULL,
            source TEXT,
            note TEXT,
            PRIMARY KEY (dialect_id, word, seq)
        ) WITHOUT ROWID;

        CREATE TABLE simp_trad (
            simp TEXT NOT NULL,
            trad TEXT NOT NULL,
            PRIMARY KEY (simp, trad)
        ) WITHOUT ROWID;
        """
    )


MC_SLOT_ORDER: dict[str, int] = {
    "onset": 0,
    "onset_coarse": 1,
    "rhyme": 2,
    "rhyme_coarse": 3,
    "tone": 4,
}

MC_TABLES: tuple[str, ...] = (
    "mc_positions",
    "mc_char_positions",
    "mc_features",
    "mc_dialect_features",
    "mc_reflex_priors",
)


def init_mc_schema(conn: sqlite3.Connection) -> None:
    """Create the five optional Middle Chinese tables (see WP2 contract, section 1)."""
    conn.executescript(
        """
        CREATE TABLE mc_positions (
            id INTEGER PRIMARY KEY,
            mc_pos TEXT UNIQUE NOT NULL,
            mc_initial TEXT NOT NULL,
            mc_voicing TEXT NOT NULL,
            mc_she TEXT NOT NULL,
            mc_division TEXT NOT NULL,
            mc_kaihe TEXT NOT NULL,
            mc_tone TEXT NOT NULL
        );

        CREATE TABLE mc_char_positions (
            char TEXT NOT NULL,
            mc_pos_id INTEGER NOT NULL REFERENCES mc_positions(id),
            PRIMARY KEY (char, mc_pos_id)
        ) WITHOUT ROWID;

        CREATE TABLE mc_features (
            feature_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            domain TEXT NOT NULL,
            description TEXT NOT NULL,
            mc_condition TEXT NOT NULL,
            target_slot TEXT NOT NULL,
            codes_json TEXT NOT NULL
        );

        CREATE TABLE mc_dialect_features (
            dialect_id INTEGER NOT NULL REFERENCES dialects(id),
            feature_id TEXT NOT NULL REFERENCES mc_features(feature_id),
            state_code TEXT NOT NULL,
            dominant_reflex TEXT,
            support_count INTEGER NOT NULL,
            total_count INTEGER NOT NULL,
            dominant_ratio REAL NOT NULL,
            secondary_reflex TEXT,
            secondary_ratio REAL NOT NULL,
            entropy_bits REAL NOT NULL,
            PRIMARY KEY (dialect_id, feature_id)
        ) WITHOUT ROWID;

        CREATE TABLE mc_reflex_priors (
            dialect_id INTEGER NOT NULL REFERENCES dialects(id),
            slot TEXT NOT NULL,
            mc_key TEXT NOT NULL,
            reflex TEXT NOT NULL,
            count INTEGER NOT NULL,
            total INTEGER NOT NULL,
            PRIMARY KEY (dialect_id, slot, mc_key, reflex)
        ) WITHOUT ROWID;
        """
    )


def _iter_tsv(path: Path, required: tuple[str, ...]) -> Any:
    """Yield rows from a UTF-8 TSV, validating the header."""
    handle = path.open("r", encoding="utf-8", newline="")
    try:
        reader = csv.DictReader(handle, delimiter="\t")
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        yield from reader
    finally:
        handle.close()


def _nullable(value: str | None) -> str | None:
    text = (value or "").strip()
    return text or None


def load_mc_tables(
    conn: sqlite3.Connection,
    mc_dir: Path,
    dialect_ids: dict[str, int],
) -> dict[str, Any]:
    """Load the five MC tables from compact TSV/JSON sources into `conn`."""
    required_files = {
        "positions": mc_dir / "mc_positions.tsv",
        "char_positions": mc_dir / "mc_char_positions.tsv",
        "features": mc_dir / "mc_features.json",
        "dialect_features": mc_dir / "mc_dialect_features.tsv",
        "reflex_priors": mc_dir / "mc_reflex_priors.tsv",
    }
    missing = [str(path) for path in required_files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(f"MC source files missing: {', '.join(missing)}")

    init_mc_schema(conn)
    cur = conn.cursor()

    # 1. mc_positions -----------------------------------------------------
    position_rows: list[tuple[str, ...]] = []
    for row in _iter_tsv(
        required_files["positions"],
        (
            "mc_pos",
            "mc_initial",
            "mc_voicing",
            "mc_she",
            "mc_division",
            "mc_kaihe",
            "mc_tone",
        ),
    ):
        position_rows.append(
            (
                row["mc_pos"],
                row["mc_initial"],
                row["mc_voicing"],
                row["mc_she"],
                row["mc_division"],
                row["mc_kaihe"],
                row["mc_tone"],
            )
        )
    position_rows.sort(key=lambda item: item[0])
    pos_ids: dict[str, int] = {}
    insert_positions: list[tuple[int, str, str, str, str, str, str, str]] = []
    for index, item in enumerate(position_rows, start=1):
        pos_ids[item[0]] = index
        insert_positions.append((index, *item))
    cur.executemany("INSERT INTO mc_positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)", insert_positions)

    # 2. mc_char_positions ------------------------------------------------
    char_position_rows: list[tuple[str, int]] = []
    for row in _iter_tsv(required_files["char_positions"], ("char", "mc_pos")):
        try:
            mc_pos_id = pos_ids[row["mc_pos"]]
        except KeyError as exc:
            raise ValueError(f"Unknown mc_pos in char positions: {row['mc_pos']!r}") from exc
        char_position_rows.append((row["char"], mc_pos_id))
    char_position_rows.sort()
    cur.executemany("INSERT INTO mc_char_positions VALUES (?, ?)", char_position_rows)

    # 3. mc_features ------------------------------------------------------
    payload = json.loads(required_files["features"].read_text(encoding="utf-8"))
    features = payload.get("features") if isinstance(payload, dict) else payload
    if not isinstance(features, list):
        raise ValueError(f"{required_files['features']}: expected a feature list")
    feature_rows: list[tuple[str, str, str, str, str, str, str]] = []
    for feature in features:
        codes_json = json.dumps(
            feature.get("codes") or [],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        feature_rows.append(
            (
                str(feature["feature_id"]),
                str(feature["name"]),
                str(feature["domain"]),
                str(feature["description"]),
                str(feature["mc_condition"]),
                str(feature["target_slot"]),
                codes_json,
            )
        )
    feature_rows.sort(key=lambda item: item[0])
    cur.executemany("INSERT INTO mc_features VALUES (?, ?, ?, ?, ?, ?, ?)", feature_rows)

    # 4. mc_dialect_features ---------------------------------------------
    dialect_feature_rows: list[tuple[Any, ...]] = []
    for row in _iter_tsv(
        required_files["dialect_features"],
        (
            "dialect_slug",
            "feature_id",
            "state_code",
            "dominant_reflex",
            "support_count",
            "total_count",
            "dominant_ratio",
            "secondary_reflex",
            "secondary_ratio",
            "entropy_bits",
        ),
    ):
        slug = row["dialect_slug"]
        try:
            dialect_id = dialect_ids[slug]
        except KeyError as exc:
            raise ValueError(f"MC dialect not present in `dialects`: {slug!r}") from exc
        dialect_feature_rows.append(
            (
                dialect_id,
                row["feature_id"],
                row["state_code"],
                _nullable(row["dominant_reflex"]),
                int(row["support_count"]),
                int(row["total_count"]),
                float(row["dominant_ratio"]),
                _nullable(row["secondary_reflex"]),
                float(row["secondary_ratio"]),
                float(row["entropy_bits"]),
            )
        )
    dialect_feature_rows.sort(key=lambda item: (item[0], item[1]))
    cur.executemany(
        "INSERT INTO mc_dialect_features VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        dialect_feature_rows,
    )

    # 5. mc_reflex_priors -------------------------------------------------
    prior_rows: list[tuple[Any, ...]] = []
    slot_counts: dict[str, int] = {}
    for row in _iter_tsv(
        required_files["reflex_priors"],
        ("dialect_slug", "slot", "mc_key", "reflex", "count", "total"),
    ):
        slug = row["dialect_slug"]
        slot = row["slot"]
        if slot not in MC_SLOT_ORDER:
            raise ValueError(f"Unknown MC reflex-prior slot: {slot!r}")
        try:
            dialect_id = dialect_ids[slug]
        except KeyError as exc:
            raise ValueError(f"MC dialect not present in `dialects`: {slug!r}") from exc
        prior_rows.append(
            (
                dialect_id,
                slot,
                row["mc_key"],
                row["reflex"],
                int(row["count"]),
                int(row["total"]),
            )
        )
        slot_counts[slot] = slot_counts.get(slot, 0) + 1
    prior_rows.sort(key=lambda item: (item[0], MC_SLOT_ORDER[item[1]], item[2], item[3]))
    cur.executemany(
        "INSERT INTO mc_reflex_priors VALUES (?, ?, ?, ?, ?, ?)",
        prior_rows,
    )

    cur.executescript(
        """
        CREATE INDEX idx_mc_char_pos_id ON mc_char_positions(mc_pos_id);
        CREATE INDEX idx_mc_df_feature ON mc_dialect_features(feature_id, state_code);
        """
    )
    conn.commit()

    return {
        "enabled": True,
        "source": mc_dir.name,
        "counts": {
            "mc_positions": len(position_rows),
            "mc_char_positions": len(char_position_rows),
            "mc_features": len(feature_rows),
            "mc_dialect_features": len(dialect_feature_rows),
            "mc_reflex_priors": len(prior_rows),
        },
        "dialects": len({row[0] for row in dialect_feature_rows}),
        "domains": sorted({row[2] for row in feature_rows}),
        "prior_rows_by_slot": dict(sorted(slot_counts.items())),
    }


def build_database(
    char_tables_root: Path,
    word_tables_root: Path,
    mcpdict_root: Path,
    huiyang_data_root: Path,
    out_db: Path,
    out_manifest: Path,
    out_spec_dialects: Path | None = None,
    taiwan_chars_root: Path | None = None,
    taiwan_words_root: Path | None = None,
    out_js_dialects: Path | None = None,
    out_rust_dialects: Path | None = None,
    mc_dir: Path | None = None,
    require_mc: bool = False,
) -> dict[str, Any]:
    if require_mc and (mc_dir is None or not mc_dir.is_dir()):
        raise FileNotFoundError(f"Required MC source directory not found: {mc_dir}")
    if out_db.exists():
        out_db.unlink()
    out_db.parent.mkdir(parents=True, exist_ok=True)

    from pyhakka.phon.converter import _format_ipa_segments
    from pyhakka.phon.parser import _parse_hpp

    cc_t2s = OpenCC("t2s") if OpenCC is not None else None
    cc_s2t = OpenCC("s2t") if OpenCC is not None else None

    def to_simp(text: str) -> str:
        return cc_t2s.convert(text) if cc_t2s is not None else text

    def hpp_to_huiyang_ipa(pron: str) -> str:
        out_parts: list[str] = []
        for tok in pron.split():
            syl = _parse_hpp(tok, None)
            out_parts.append(_format_ipa_segments(syl, "huiyang") + syl.tone)
        return " ".join(out_parts)

    conn = sqlite3.connect(str(out_db))
    init_schema(conn)
    cur = conn.cursor()

    alias_map: dict[str, int] = {}

    def register_alias(alias: str, dialect_id: int, overwrite: bool = False) -> None:
        key = alias.strip().lower()
        if not key:
            return
        if overwrite or key not in alias_map:
            alias_map[key] = dialect_id

    simp_trad_pairs: set[tuple[str, str]] = set()
    dialect_stats: list[dict[str, Any]] = []
    next_id = 1

    # 0. Load Standard Huiyang as tier="standard" (id=1, default dialect)
    std_char_rows_count = 0
    std_word_rows_count = 0
    std_char_tsv = huiyang_data_root / "huiyang_chars.tsv"
    std_word_tsv = huiyang_data_root / "huiyang_words.tsv"
    std_simp_tsv = huiyang_data_root / "simp_trad.tsv"
    if std_char_tsv.exists():
        did = next_id
        next_id += 1
        char_rows_std: list[tuple[Any, ...]] = []
        for line in std_char_tsv.read_text(encoding="utf-8").splitlines():
            if not line or "\t" not in line:
                continue
            ch, prons_str = line.split("\t", 1)
            for seq, hpp in enumerate(prons_str.split("|")):
                ipa = hpp_to_huiyang_ipa(hpp)
                char_rows_std.append((ch, did, seq, hpp, ipa, None, None, "標準惠陽", None))
                if cc_t2s is not None and len(ch) == 1:
                    s = cc_t2s.convert(ch)
                    if s != ch and len(s) == 1:
                        simp_trad_pairs.add((s, ch))

        word_rows_std: list[tuple[Any, ...]] = []
        if std_word_tsv.exists():
            for line in std_word_tsv.read_text(encoding="utf-8").splitlines():
                if not line or "\t" not in line:
                    continue
                word, prons_str = line.split("\t", 1)
                word_simp_raw = to_simp(word)
                word_simp = word_simp_raw if word_simp_raw != word else None
                for seq, hpp in enumerate(prons_str.split("|")):
                    ipa = hpp_to_huiyang_ipa(hpp)
                    word_rows_std.append(
                        (did, word, seq, word_simp, hpp, ipa, len(word), "詞", "標準惠陽", None)
                    )
        if std_simp_tsv.exists():
            for line in std_simp_tsv.read_text(encoding="utf-8").splitlines():
                if "\t" in line:
                    s, t = line.split("\t", 1)
                    if len(s) == 1 and len(t) == 1 and s != t:
                        simp_trad_pairs.add((s, t))

        cur.execute(
            """
            INSERT INTO dialects (
                id, slug, name_trad, name_simp, tier, subgroup, location, lat, lon,
                is_island, is_historical, tones_json, use_tone_value, has_words,
                char_count, word_count, source_license, reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                did,
                STANDARD_HUIYANG["slug"],
                STANDARD_HUIYANG["name_trad"],
                STANDARD_HUIYANG["name_simp"],
                "standard",
                STANDARD_HUIYANG["subgroup"],
                STANDARD_HUIYANG["location"],
                STANDARD_HUIYANG["lat"],
                STANDARD_HUIYANG["lon"],
                0,
                0,
                json.dumps(STANDARD_HUIYANG["tones"], ensure_ascii=False, separators=(",", ":")),
                0,
                1 if word_rows_std else 0,
                len(char_rows_std),
                len(word_rows_std),
                STANDARD_HUIYANG["license"],
                STANDARD_HUIYANG["reference"],
            ),
        )
        cur.executemany(
            "INSERT INTO char_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            char_rows_std,
        )
        if word_rows_std:
            cur.executemany(
                "INSERT INTO word_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                word_rows_std,
            )
        register_alias(STANDARD_HUIYANG["slug"], did, overwrite=True)
        for al in STANDARD_HUIYANG["aliases"]:
            register_alias(al, did, overwrite=True)
        std_char_rows_count = len(char_rows_std)
        std_word_rows_count = len(word_rows_std)

    # 1. Load 10 core curated dialects (char + word tables)
    for spec in CORE_DIALECTS:
        did = next_id
        next_id += 1
        char_path = char_tables_root / "data" / spec["char_file"]
        word_path = (
            word_tables_root / "data" / spec["word_file"] if spec["word_file"] else None
        )

        char_rows: list[tuple[Any, ...]] = []
        char_seq: dict[str, int] = {}
        if char_path.exists():
            with char_path.open("r", encoding="utf-8") as fh:
                header = fh.readline()
                assert header.startswith(("#字", "字")), f"Bad header: {char_path}"
                for line in fh:
                    line = line.rstrip("\r\n")
                    if not line:
                        continue
                    parts = line.split("\t")
                    if len(parts) < 8:
                        continue
                    ch = parts[0]
                    form = parts[1] or None
                    hpp = parts[3] or None
                    ipa = parts[7]
                    source = parts[8] if len(parts) > 8 and parts[8] else None
                    note = parts[9] if len(parts) > 9 and parts[9] else None
                    seq = char_seq.get(ch, 0)
                    char_seq[ch] = seq + 1
                    char_rows.append((ch, did, seq, hpp, ipa, form, None, source, note))
                    if cc_t2s is not None and len(ch) == 1:
                        s = cc_t2s.convert(ch)
                        if s != ch and len(s) == 1:
                            simp_trad_pairs.add((s, ch))

        word_rows: list[tuple[Any, ...]] = []
        word_seq: dict[str, int] = {}
        if word_path is not None and word_path.exists():
            with word_path.open("r", encoding="utf-8") as fh:
                header = fh.readline()
                assert "客拼" in header, f"Bad word header: {word_path}"
                for line in fh:
                    line = line.rstrip("\r\n")
                    if not line:
                        continue
                    parts = line.split("\t")
                    if len(parts) < 5:
                        continue
                    word = parts[0]
                    hpp = parts[1]
                    ipa = parts[2]
                    char_len = int(parts[3])
                    entry_type = parts[4]
                    source = parts[5] if len(parts) > 5 and parts[5] else None
                    note = parts[6] if len(parts) > 6 and parts[6] else None
                    word_simp_raw = to_simp(word)
                    word_simp = word_simp_raw if word_simp_raw != word else None
                    seq = word_seq.get(word, 0)
                    word_seq[word] = seq + 1
                    word_rows.append(
                        (did, word, seq, word_simp, hpp, ipa, char_len, entry_type, source, note)
                    )
                    if cc_t2s is not None:
                        for c_t, c_s in zip(word, word_simp_raw, strict=False):
                            if c_t != c_s:
                                simp_trad_pairs.add((c_s, c_t))

        cur.execute(
            """
            INSERT INTO dialects (
                id, slug, name_trad, name_simp, tier, subgroup, location, lat, lon,
                is_island, is_historical, tones_json, use_tone_value, has_words,
                char_count, word_count, source_license, reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                did,
                spec["slug"],
                spec["name_trad"],
                spec["name_simp"],
                "core",
                spec["subgroup"],
                spec["location"],
                spec["lat"],
                spec["lon"],
                0,
                0,
                json.dumps(spec["tones"], ensure_ascii=False, separators=(",", ":")),
                0,
                1 if word_rows else 0,
                len(char_rows),
                len(word_rows),
                spec["license"],
                spec["reference"],
            ),
        )
        cur.executemany(
            "INSERT INTO char_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            char_rows,
        )
        if word_rows:
            cur.executemany(
                "INSERT INTO word_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                word_rows,
            )

        register_alias(spec["slug"], did, overwrite=True)
        for al in spec["aliases"]:
            register_alias(al, did, overwrite=True)

        dialect_stats.append(
            {
                "slug": spec["slug"],
                "tier": "core",
                "char_rows": len(char_rows),
                "word_rows": len(word_rows),
            }
        )

    # 2. Load 6 Taiwanese MOE Hakka varieties (tier="taiwan", CC BY-ND 3.0 TW)
    taiwan_stats: list[dict[str, Any]] = []
    for spec in TAIWAN_DIALECTS:
        did = next_id
        next_id += 1

        tw_char_rows: list[tuple[Any, ...]] = []
        tw_char_seq: dict[str, int] = {}
        if taiwan_chars_root is not None:
            tw_char_path = taiwan_chars_root / spec["char_file"]
            if tw_char_path.exists():
                with tw_char_path.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        line = line.rstrip("\r\n")
                        if not line or line.startswith(("#", "char\t")):
                            continue
                        parts = line.split("\t")
                        if len(parts) < 3:
                            continue
                        ch = parts[0]
                        hpp = parts[1] or None
                        ipa = parts[2]
                        form = parts[3] if len(parts) > 3 and parts[3] else None
                        source = parts[4] if len(parts) > 4 and parts[4] else None
                        note = parts[5] if len(parts) > 5 and parts[5] else None
                        seq = tw_char_seq.get(ch, 0)
                        tw_char_seq[ch] = seq + 1
                        tw_char_rows.append(
                            (ch, did, seq, hpp, ipa, form, None, source, note)
                        )
                        if cc_t2s is not None and len(ch) == 1:
                            s = cc_t2s.convert(ch)
                            if s != ch and len(s) == 1:
                                simp_trad_pairs.add((s, ch))

        tw_word_rows: list[tuple[Any, ...]] = []
        tw_word_seq: dict[str, int] = {}
        if taiwan_words_root is not None:
            tw_word_path = taiwan_words_root / spec["word_file"]
            if tw_word_path.exists():
                with tw_word_path.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        line = line.rstrip("\r\n")
                        if not line or line.startswith(("#", "word\t")):
                            continue
                        parts = line.split("\t")
                        if len(parts) < 5:
                            continue
                        word = parts[0]
                        hpp = parts[1]
                        ipa = parts[2]
                        char_len = int(parts[3])
                        entry_type = parts[4]
                        source = parts[5] if len(parts) > 5 and parts[5] else None
                        note = parts[6] if len(parts) > 6 and parts[6] else None
                        word_simp_raw = to_simp(word)
                        word_simp = word_simp_raw if word_simp_raw != word else None
                        seq = tw_word_seq.get(word, 0)
                        tw_word_seq[word] = seq + 1
                        tw_word_rows.append(
                            (
                                did,
                                word,
                                seq,
                                word_simp,
                                hpp,
                                ipa,
                                char_len,
                                entry_type,
                                source,
                                note,
                            )
                        )
                        if cc_t2s is not None:
                            for c_t, c_s in zip(word, word_simp_raw, strict=False):
                                if c_t != c_s:
                                    simp_trad_pairs.add((c_s, c_t))

        cur.execute(
            """
            INSERT INTO dialects (
                id, slug, name_trad, name_simp, tier, subgroup, location, lat, lon,
                is_island, is_historical, tones_json, use_tone_value, has_words,
                char_count, word_count, source_license, reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                did,
                spec["slug"],
                spec["name_trad"],
                spec["name_simp"],
                "taiwan",
                spec["subgroup"],
                spec["location"],
                spec["lat"],
                spec["lon"],
                spec["is_island"],
                0,
                json.dumps(spec["tones"], ensure_ascii=False, separators=(",", ":")),
                0,
                1 if tw_word_rows else 0,
                len(tw_char_rows),
                len(tw_word_rows),
                spec["license"],
                spec["reference"],
            ),
        )
        if tw_char_rows:
            cur.executemany(
                "INSERT INTO char_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tw_char_rows,
            )
        if tw_word_rows:
            cur.executemany(
                "INSERT INTO word_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tw_word_rows,
            )

        register_alias(spec["slug"], did, overwrite=True)
        for al in spec["aliases"]:
            register_alias(al, did, overwrite=True)

        taiwan_stats.append(
            {
                "slug": spec["slug"],
                "tier": "taiwan",
                "char_rows": len(tw_char_rows),
                "word_rows": len(tw_word_rows),
            }
        )

    # 3. Load remaining 212 MCPDict Hakka varieties (MIT)
    mcp_meta_path = mcpdict_root / "data" / "_詳情.客家.json"
    mcp_meta = json.loads(mcp_meta_path.read_text(encoding="utf-8"))
    mcp_total_rows = 0

    for short_name in sorted(mcp_meta.keys()):
        if short_name in TAIWAN_MCP_EXCLUDED:
            continue
        info = mcp_meta[short_name]
        tsv_path = mcpdict_root / "data" / f"{short_name}.tsv"
        if not tsv_path.exists():
            continue
        did = next_id
        next_id += 1

        lat, lon = parse_latlon(info.get("經緯度"))
        tones = normalize_mcp_tones(info.get("聲調"))
        # MCPDict `output/*.tsv` tables are already normalized to 1–8 tone classes
        # (`字表使用調值` in `_詳情.json` describes MCPDict's raw upstream input only).
        use_tone_value = 0
        is_island = 1 if info.get("方言島") else 0
        is_historical = 1 if info.get("歷史音") else 0
        subgroup = normalize_subgroup(info.get("地圖集二分區"))
        name_simp = to_simp(short_name)
        slug = f"mcp:{short_name}"
        ref_parts = [p for p in [info.get("字表來源"), info.get("參考文獻")] if p]
        reference = "；".join(ref_parts) if ref_parts else None

        char_rows = []
        char_seq = {}
        with tsv_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line or line.startswith("#"):
                    continue
                parts = line.rstrip("\r\n").split("\t")
                if len(parts) < 2:
                    continue
                ch = parts[0]
                raw_ipa = parts[1].strip()
                note = parts[2].strip() if len(parts) > 2 and parts[2].strip() else None
                if not ch or not raw_ipa:
                    continue
                if cc_t2s is not None and len(ch) == 1:
                    s = cc_t2s.convert(ch)
                    if s != ch and len(s) == 1:
                        simp_trad_pairs.add((s, ch))
                for clean_ipa, _tone, mark in split_mcp_ipa_entry(raw_ipa):
                    seq = char_seq.get(ch, 0)
                    char_seq[ch] = seq + 1
                    char_rows.append(
                        (
                            ch,
                            did,
                            seq,
                            None,
                            clean_ipa,
                            None,
                            mark or None,
                            None,
                            note,
                        )
                    )

        cur.execute(
            """
            INSERT INTO dialects (
                id, slug, name_trad, name_simp, tier, subgroup, location, lat, lon,
                is_island, is_historical, tones_json, use_tone_value, has_words,
                char_count, word_count, source_license, reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                did,
                slug,
                short_name,
                name_simp,
                "mcpdict",
                subgroup,
                info.get("地點"),
                lat,
                lon,
                is_island,
                is_historical,
                json.dumps(tones, ensure_ascii=False, separators=(",", ":")),
                use_tone_value,
                0,
                len(char_rows),
                0,
                "MIT",
                reference,
            ),
        )
        cur.executemany(
            "INSERT INTO char_readings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            char_rows,
        )
        mcp_total_rows += len(char_rows)

        # Register mcp:<trad>, mcp:<simp>, plus bare names if not shadowing core dialects
        register_alias(slug, did, overwrite=True)
        register_alias(f"mcp:{name_simp}", did, overwrite=True)
        register_alias(short_name, did, overwrite=False)
        register_alias(name_simp, did, overwrite=False)
        for extra in MCP_EXTRA_ALIASES.get(short_name, []):
            register_alias(extra, did, overwrite=False)

    # Also enrich simp_trad via s2t for any simplified char seen in core tables
    if cc_s2t is not None:
        for ch, in list(cur.execute("SELECT DISTINCT char FROM char_readings WHERE form = '簡'")):
            if len(ch) == 1:
                t = cc_s2t.convert(ch)
                if t != ch and len(t) == 1:
                    simp_trad_pairs.add((ch, t))

    cur.executemany(
        "INSERT OR IGNORE INTO simp_trad (simp, trad) VALUES (?, ?)",
        sorted(simp_trad_pairs),
    )
    cur.executemany(
        "INSERT INTO dialect_aliases (alias, dialect_id) VALUES (?, ?)",
        sorted(alias_map.items()),
    )

    # 4. Optional Middle Chinese extension (5 tables; absent when data/mc is missing)
    mc_stats: dict[str, Any] = {
        "enabled": False,
        "counts": {
            "mc_positions": 0,
            "mc_char_positions": 0,
            "mc_features": 0,
            "mc_dialect_features": 0,
            "mc_reflex_priors": 0,
        },
    }
    if mc_dir is not None and mc_dir.is_dir():
        dialect_ids = {
            str(row[0]): int(row[1]) for row in cur.execute("SELECT slug, id FROM dialects")
        }
        mc_stats = load_mc_tables(conn, mc_dir, dialect_ids)
    elif require_mc:
        raise FileNotFoundError(f"Required MC source directory not found: {mc_dir}")

    # Create lean, high-performance secondary indexes (clustered PKs handle primary lookups).
    #
    # Space note: `word_readings` only exists for the 17 word-bearing varieties (<=26k
    # rows each), so `WHERE dialect_id = ?` always uses the clustered primary key and the
    # reverse `(dialect_id, hpp)` index is a convenience scan on top of that prefix.  When
    # the MC extension is enabled we omit it to stay inside the 56 MiB database budget;
    # the no-MC build remains byte-identical to the historical schema.
    index_sql = """
        CREATE INDEX idx_char_dialect_hpp ON char_readings(dialect_id, hpp)
            WHERE hpp IS NOT NULL;
        CREATE INDEX idx_word_dialect_simp ON word_readings(dialect_id, word_simp)
            WHERE word_simp IS NOT NULL;
    """
    if not mc_stats.get("enabled"):
        index_sql += "CREATE INDEX idx_word_dialect_hpp ON word_readings(dialect_id, hpp);"
    index_sql += "CREATE INDEX idx_simp_trad_trad ON simp_trad(trad);"
    cur.executescript(index_sql)

    total_core_chars = sum(d["char_rows"] for d in dialect_stats)
    total_core_words = sum(d["word_rows"] for d in dialect_stats)
    total_taiwan_chars = sum(d["char_rows"] for d in taiwan_stats)
    total_taiwan_words = sum(d["word_rows"] for d in taiwan_stats)
    standard_dialects = 1 if std_char_rows_count > 0 else 0
    taiwan_dialects = len(taiwan_stats)
    total_dialects = next_id - 1
    mcpdict_dialects = total_dialects - len(CORE_DIALECTS) - taiwan_dialects - standard_dialects

    total_char_rows_all = std_char_rows_count + total_core_chars + total_taiwan_chars + mcp_total_rows
    total_word_rows_all = std_word_rows_count + total_core_words + total_taiwan_words

    meta_kv = {
        "schema_version": "2",
        "default_dialect": "huiyang",
        "default_scheme": "hpp",
        "standard_dialects": str(standard_dialects),
        "core_dialects": str(len(CORE_DIALECTS)),
        "taiwan_dialects": str(taiwan_dialects),
        "mcpdict_dialects": str(mcpdict_dialects),
        "total_char_rows": str(total_char_rows_all),
        "total_word_rows": str(total_word_rows_all),
        "simp_trad_pairs": str(len(simp_trad_pairs)),
    }
    if mc_stats.get("enabled"):
        for table, value in mc_stats.get("counts", {}).items():
            meta_kv[table] = str(value)
    cur.executemany("INSERT INTO meta VALUES (?, ?)", meta_kv.items())
    conn.commit()

    # Export lightweight cross-language dialect registry metadata for JS/Rust
    if out_spec_dialects is not None:
        out_spec_dialects.parent.mkdir(parents=True, exist_ok=True)
        d_rows = cur.execute(
            """
            SELECT id, slug, name_trad, name_simp, tier, subgroup, location,
                   lat, lon, is_island, is_historical, tones_json,
                   has_words, char_count, word_count, source_license, reference
            FROM dialects ORDER BY id
            """
        ).fetchall()
        id_to_slug = {r[0]: r[1] for r in d_rows}
        aliases_by_slug: dict[str, list[str]] = {r[1]: [] for r in d_rows}
        for al, did in sorted(alias_map.items()):
            slug = id_to_slug[did]
            aliases_by_slug[slug].append(al)
        spec_payload = {
            "default_dialect": "huiyang",
            "default_scheme": "hpp",
            "dialects": [
                {
                    "slug": r[1],
                    "name_trad": r[2],
                    "name_simp": r[3],
                    "tier": r[4],
                    "subgroup": r[5],
                    "location": r[6],
                    "lat": r[7],
                    "lon": r[8],
                    "is_island": bool(r[9]),
                    "is_historical": bool(r[10]),
                    "tones": json.loads(r[11]),
                    "has_words": bool(r[12]),
                    "char_count": r[13],
                    "word_count": r[14],
                    "license": r[15],
                    "reference": r[16],
                    "aliases": aliases_by_slug[r[1]],
                }
                for r in d_rows
            ],
        }
        spec_text = json.dumps(spec_payload, ensure_ascii=False, separators=(",", ":")) + "\n"
        out_spec_dialects.write_text(spec_text, encoding="utf-8")
        if out_js_dialects is not None:
            out_js_dialects.parent.mkdir(parents=True, exist_ok=True)
            out_js_dialects.write_text(spec_text, encoding="utf-8")
            js_esm_path = out_js_dialects.parent.parent / "src" / "dialects_data.js"
            js_esm_path.parent.mkdir(parents=True, exist_ok=True)
            js_esm_header = (
                "// Auto-generated from js/data/dialects.json — do not edit manually.\n"
                "// Bundled as an ES module so `@hakkacl/hakka` runs in browsers and Node.js\n"
                "// without `node:fs` or JSON import attributes.\n"
            )
            js_esm_path.write_text(
                f"{js_esm_header}export default {spec_text.strip()};\n",
                encoding="utf-8",
            )
        if out_rust_dialects is not None:
            out_rust_dialects.parent.mkdir(parents=True, exist_ok=True)
            tsv_lines = []
            for d in spec_payload["dialects"]:
                tones_str = ";".join(
                    f"{cls}:{spec['name']}:{spec['value']}" for cls, spec in d["tones"].items()
                )
                aliases_str = "|".join(d["aliases"])
                tsv_lines.append(
                    "\t".join(
                        [
                            d["slug"],
                            d["name_trad"],
                            d["name_simp"],
                            d["tier"],
                            d["subgroup"] or "",
                            d["location"] or "",
                            "1" if d["is_island"] else "0",
                            "1" if d["is_historical"] else "0",
                            tones_str,
                            aliases_str,
                        ]
                    )
                )
            out_rust_dialects.write_text("\n".join(tsv_lines) + "\n", encoding="utf-8")

    conn.execute("ANALYZE;")
    conn.execute("VACUUM;")
    conn.close()

    db_bytes = out_db.stat().st_size
    db_sha256 = sha256_file(out_db)

    manifest = {
        "schema_version": 2,
        "db_file": out_db.name,
        "db_bytes": db_bytes,
        "db_sha256": db_sha256,
        "counts": {
            "standard_dialects": standard_dialects,
            "core_dialects": len(CORE_DIALECTS),
            "taiwan_dialects": taiwan_dialects,
            "mcpdict_dialects": mcpdict_dialects,
            "total_dialects": total_dialects,
            "standard_char_rows": std_char_rows_count,
            "standard_word_rows": std_word_rows_count,
            "core_char_rows": total_core_chars,
            "core_word_rows": total_core_words,
            "taiwan_char_rows": total_taiwan_chars,
            "taiwan_word_rows": total_taiwan_words,
            "mcpdict_char_rows": mcp_total_rows,
            "total_char_rows": total_char_rows_all,
            "total_word_rows": total_word_rows_all,
            "simp_trad_pairs": len(simp_trad_pairs),
            "aliases": len(alias_map),
            **mc_stats.get("counts", {}),
        },
        "mc": mc_stats,
        "sources": {
            "Standard-Huiyang": {
                "license": "CC BY 4.0",
                "dialects": standard_dialects,
                "char_rows": std_char_rows_count,
                "word_rows": std_word_rows_count,
            },
            "Hakka-Char-Tables": {
                "license": "CC BY 4.0",
                "dialects": len(CORE_DIALECTS),
                "rows": total_core_chars,
            },
            "Hakka-Word-Tables": {
                "license": "CC BY 4.0",
                "dialects": sum(1 for d in dialect_stats if d["word_rows"] > 0),
                "rows": total_core_words,
            },
            "MOE-Taiwan-Hakka-Dictionary": {
                "license": "CC BY-ND 3.0 TW",
                "url": "https://hakkadict.moe.edu.tw/resource_download/",
                "dialects": taiwan_dialects,
                "char_rows": total_taiwan_chars,
                "word_rows": total_taiwan_words,
                "note": "Factual character & word-pronunciation pairs only (no definitions or examples).",
            },
            "MCPDict": {
                "license": "MIT",
                "dialects": mcpdict_dialects,
                "rows": mcp_total_rows,
            },
        },
        "core_dialects": dialect_stats,
        "taiwan_dialects": taiwan_stats,
    }
    out_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build PyHakka bundled SQLite database.")
    parser.add_argument(
        "--char-tables",
        type=Path,
        default=root.parent / "Hakka-Char-Tables",
    )
    parser.add_argument(
        "--word-tables",
        type=Path,
        default=root.parent / "Hakka-Word-Tables",
    )
    parser.add_argument(
        "--mcpdict",
        type=Path,
        default=root.parent / "Hagngi-Data/web/mcpdict",
    )
    parser.add_argument(
        "--huiyang-data",
        type=Path,
        default=root.parent / "to-hakka/data",
    )
    parser.add_argument(
        "--out-db",
        type=Path,
        default=root / "python/src/pyhakka/data/hakka.sqlite3",
    )
    parser.add_argument(
        "--out-manifest",
        type=Path,
        default=root / "python/src/pyhakka/data/manifest.json",
    )
    parser.add_argument(
        "--out-spec-dialects",
        type=Path,
        default=root / "spec/dialects.json",
    )
    parser.add_argument(
        "--taiwan-chars",
        type=Path,
        default=root / "data/taiwan_chars",
    )
    parser.add_argument(
        "--taiwan-words",
        type=Path,
        default=root / "data/taiwan_words",
    )
    parser.add_argument(
        "--out-js-dialects",
        type=Path,
        default=root / "js/data/dialects.json",
    )
    parser.add_argument(
        "--out-rust-dialects",
        type=Path,
        default=root / "rust/data/dialects.tsv",
    )
    parser.add_argument(
        "--mc-dir",
        type=Path,
        default=root / "data/mc",
        help="Directory of compact MC source tables (default: <repo>/data/mc).",
    )
    parser.add_argument(
        "--require-mc",
        action="store_true",
        help="Fail instead of silently skipping when --mc-dir is missing.",
    )
    args = parser.parse_args()
    try:
        manifest = build_database(
            args.char_tables,
            args.word_tables,
            args.mcpdict,
            args.huiyang_data,
            args.out_db,
            args.out_manifest,
            args.out_spec_dialects,
            args.taiwan_chars,
            args.taiwan_words,
            args.out_js_dialects,
            args.out_rust_dialects,
            args.mc_dir,
            args.require_mc,
        )
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    print(json.dumps(manifest["counts"], ensure_ascii=False, indent=2))
    print(f"DB size: {manifest['db_bytes'] / (1024 * 1024):.2f} MB ({manifest['db_sha256'][:12]})")


if __name__ == "__main__":
    main()
