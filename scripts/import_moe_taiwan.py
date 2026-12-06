#!/usr/bin/env python3
"""Extract factual char & word tables from MOE 《臺灣客語辭典》 ODS files.

Strict copyright / CC BY-ND 3.0 TW hygiene:
  - Reads ONLY the factual lexical fields (`詞目`, `詞性`, `音讀`).
  - NEVER reads or outputs definitions (`釋義`), example sentences (`例句`),
    synonyms/antonyms, or editorial commentary.
  - Converts official MOE Taiwan Hakka Pinyin + Chao tone values into canonical
    H++ (`hpp`) and IPA (`ipa`) for all six Taiwanese Hakka varieties (`tier="taiwan"`):
      四縣腔 (`tw-sixian`)
      南四縣腔 (`tw-nansixian`)
      海陸腔 (`tw-hailu`)
      大埔腔 (`tw-dabu`)
      饒平腔 (`tw-raoping`)
      詔安腔 (`tw-zhaoan`)
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python/src"))

from pyhakka.phon.converter import convert  # noqa: E402
from pyhakka.phon.validate import validate_syllable  # noqa: E402

NS = {
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}

DEFAULT_ODS_DIR = Path(
    "/Users/trenton/.gemini/antigravity/brain/e3366e56-b386-4cef-a59d-a364855611a8/scratch/moe_ods"
)


@dataclass(frozen=True)
class VarietySpec:
    kind: str
    slug: str
    ods_name: str
    tsv_name: str
    tone_map: dict[str, str]


VARIETIES: tuple[VarietySpec, ...] = (
    VarietySpec(
        kind="四縣腔",
        slug="tw-sixian",
        ods_name="四縣腔詞條詞目文字.ods",
        tsv_name="sixian.tsv",
        tone_map={"24": "1", "11": "2", "31": "3", "55": "5", "2": "7", "5": "8"},
    ),
    VarietySpec(
        kind="南四縣腔",
        slug="tw-nansixian",
        ods_name="南四縣腔詞條詞目文字.ods",
        tsv_name="nansixian.tsv",
        tone_map={"24": "1", "11": "2", "31": "3", "55": "5", "2": "7", "5": "8"},
    ),
    VarietySpec(
        kind="海陸腔",
        slug="tw-hailu",
        ods_name="海陸腔詞條詞目文字.ods",
        tsv_name="hailu.tsv",
        tone_map={"53": "1", "55": "2", "24": "3", "11": "5", "33": "6", "5": "7", "2": "8"},
    ),
    VarietySpec(
        kind="大埔腔",
        slug="tw-dabu",
        ods_name="大埔腔詞條詞目文字.ods",
        tsv_name="dabu.tsv",
        tone_map={
            "33": "1",
            "35": "1c",
            "113": "2",
            "31": "3",
            "53": "5",
            "21": "7",
            "54": "8",
        },
    ),
    VarietySpec(
        kind="饒平腔",
        slug="tw-raoping",
        ods_name="饒平腔詞條詞目文字.ods",
        tsv_name="raoping.tsv",
        tone_map={"11": "1", "55": "2", "53": "3", "24": "5", "2": "7", "5": "8"},
    ),
    VarietySpec(
        kind="詔安腔",
        slug="tw-zhaoan",
        ods_name="詔安腔詞條詞目文字.ods",
        tsv_name="zhaoan.tsv",
        tone_map={"11": "1", "53": "2", "31": "3", "55": "5", "24": "7", "43": "8"},
    ),
)

# Verified mechanical typos in upstream MOE ODS pronunciation cells.
KNOWN_MOE_FIXES: dict[tuple[str, str], dict[str, str]] = {
    ("四縣腔", "秤梗"): {"ciin guang31": "ciin55 guang31"},
    ("四縣腔", "後生條仔"): {"heu sang24 tiau11 e31": "heu55 sang24 tiau11 e31"},
    ("南四縣腔", "腳浮浮"): {"giog2 feu11 feu1": "giog2 feu11 feu11"},
    ("海陸腔", "還會"): {"han1155 voi5533": "han55 voi33"},
    ("大埔腔", "客家音"): {"kag21 g33 rhim33": "kag21 ga33 rhim33"},
    ("大埔腔", "人豚"): {"nngin113 tun113": "ngin113 tun113"},
    ("大埔腔", "所得稅"): {"so31 ded2 shoi53": "so31 ded21 shoi53"},
    ("大埔腔", "大細"): {"tai553 se553": "tai53 se53"},
    ("詔安腔", "癲癲𤞚𤞚"): {"deen1 deen11 siau31 siau31": "deen11 deen11 siau31 siau31"},
}

LABEL_NORMALIZATION = {
    "特": "特音",
    "特殊音": "特殊音",
    "又俗音": "又俗音",
    "俗音": "俗音",
    "又讀": "又讀",
    "合音讀": "合音",
    "合音": "合音",
    "小稱變調讀本調為": "小稱變調讀",
    "小稱變調讀": "小稱變調讀",
    "後字變調讀": "後字變調",
    "後字變調為": "後字變調",
    "後字變調": "後字變調",
    "文": "文",
    "白": "白",
}

PREFIX_RE = re.compile(
    r"^(?:\d+\.\s*|(?:小稱變調讀本調為|小稱變調讀|後字變調讀|後字變調為|後字變調|特殊音|又俗音|俗音|合音讀|又讀|合音|特|文|白)[：:\s\d.]*)"
)


def is_lex_char(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0xF900 <= cp <= 0xFAFF
        or 0x20000 <= cp <= 0x2FFFF
        or 0x30000 <= cp <= 0x3FFFF
        or 0x3100 <= cp <= 0x312F  # Bopomofo e.g. ㄤ
    )


def count_char_len(word: str) -> int:
    n = sum(1 for ch in word if is_lex_char(ch))
    return n if n >= 2 else len(word)


def clean_word(raw_word: str) -> str:
    # Normalize MOE PUA glyphs (`\ue76f` & `\U000ff545`) for U+2688A `𦢊`
    word = raw_word.replace("\ue76f", "𦢊").replace("\U000ff545", "𦢊")
    word = word.replace("\xa0", "").replace("\u3000", "").strip()
    return word


def classify_entry_type(word: str, pos: str) -> str:
    if "－－" in word or "——" in word:
        return "歇後語"
    if "諺" in pos or "，" in word or "；" in word:
        return "諺語"
    return "詞"


def read_ods_rows(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    sheet = root.find(".//table:table", NS)
    if sheet is None:
        raise ValueError(f"No worksheet found in {path}")
    rows: list[list[str]] = []
    for tr in sheet.findall("table:table-row", NS):
        rep_r = int(tr.attrib.get(f"{{{NS['table']}}}number-rows-repeated", "1"))
        row: list[str] = []
        for tc in tr.findall("table:table-cell", NS):
            rep_c = int(tc.attrib.get(f"{{{NS['table']}}}number-columns-repeated", "1"))
            text_val = "\n".join("".join(p.itertext()) for p in tc.findall("text:p", NS))
            row.extend([text_val] * min(rep_c, 20))
        while row and row[-1] == "":
            row.pop()
        if row:
            rows.extend([row] * min(rep_r, 5))
    return rows


def normalize_moe_token(base: str, digits: str, spec: VarietySpec) -> str:
    b = base.lower()
    # MOE puts `-nn` before stop coda (`uannd` -> H++ `uadnn`).
    m_vnn = re.match(r"^(.*)nn([bdg])$", b)
    if m_vnn:
        b = f"{m_vnn.group(1)}{m_vnn.group(2)}nn"
    tone = spec.tone_map.get(digits, digits)
    cand = f"{b}{tone}"
    res = validate_syllable(cand, scheme="hpp", dialect=spec.slug)
    if not res.valid:
        raise ValueError(
            f"Validation failed in {spec.kind} ({spec.slug}) for {cand!r} from {base}{digits}: {res.errors}"
        )
    return cand


def parse_pron_variants(
    word: str,
    raw_pron: str,
    spec: VarietySpec,
) -> list[tuple[str, str]]:
    """Extract factual `(hpp, short_tag)` reading pairs from an MOE pronunciation cell."""
    text = raw_pron.replace("\xa0", " ").strip()
    if not text:
        return []

    for old, new in KNOWN_MOE_FIXES.get((spec.kind, word), {}).items():
        text = text.replace(old, new)

    word_has_clause_punct = any(p in word for p in ("，", "；", "、"))
    results: list[tuple[str, str]] = []

    for raw_seg in re.split(r"[\n\u3000/／]+", text):
        seg = raw_seg.strip()
        if not seg:
            continue

        tags: list[str] = []
        while True:
            m = PREFIX_RE.match(seg)
            if not m:
                break
            matched = m.group(0)
            for raw_lbl, norm_lbl in LABEL_NORMALIZATION.items():
                if raw_lbl in matched:
                    if norm_lbl not in tags:
                        tags.append(norm_lbl)
                    break
            seg = seg[m.end() :].strip()

        if re.search(r"[（(][^）)]*後字變調[^）)]*[）)]", seg):
            if "後字變調" not in tags:
                tags.append("後字變調")

        # Strip factual MOE phonetic remarks (`為「...」之合音...`, `(後字變調)`, stray `】`)
        seg = re.sub(r"[（(][^）)]*[）)]\s*$", "", seg)
        seg = re.sub(r"為「[^」]*」之合音.*$", "", seg)
        seg = re.sub(r"「[^」]*」合音", "", seg)
        seg = re.sub(r"句末表疑問時，變讀為", "", seg)
        seg = seg.rstrip("】」》。 ").strip()
        if not seg:
            continue

        sub_variants = (
            [seg] if word_has_clause_punct else [p.strip() for p in re.split(r"[，、]+", seg) if p.strip()]
        )
        tag = "；".join(tags)

        for var in sub_variants:
            fixed = re.sub(r"([a-zA-Z])\s+(\d)", r"\1\2", var)
            fixed = re.sub(r"(\d)([a-zA-Z])", r"\1 \2", fixed)
            syls: list[str] = []
            for tok in re.split(r"[\s，,；;。、？！!?\(\)（）「」─…—－】]+", fixed):
                if not tok:
                    continue
                m_syl = re.match(r"^([a-zA-Z]+)(\d+)$", tok)
                if not m_syl:
                    raise ValueError(
                        f"Unexpected syllable token {tok!r} in {spec.kind} word={word!r} raw={raw_pron!r}"
                    )
                syls.append(normalize_moe_token(m_syl.group(1), m_syl.group(2), spec))
            if syls:
                results.append((" ".join(syls), tag))

    return results


def export_variety(
    ods_dir: Path,
    chars_out_dir: Path,
    words_out_dir: Path,
    spec: VarietySpec,
) -> dict[str, int]:
    rows = read_ods_rows(ods_dir / spec.ods_name)
    if not rows:
        raise ValueError(f"Empty ODS sheet: {spec.ods_name}")
    data_rows = rows[1:]

    seen_chars: set[tuple[str, str]] = set()
    char_lines = [
        f"# dialect_slug\t{spec.slug}",
        "# license\tCC BY-ND 3.0 TW",
        "# source\t中華民國教育部《臺灣客語辭典》（僅提取客觀單字與讀音對照，不含釋義與例句）",
        "char\thpp\tipa\tform\tsource\tnote",
    ]
    unique_char_set: set[str] = set()
    emitted_chars = 0

    seen_words: set[tuple[str, str]] = set()
    word_lines = [
        f"# dialect_slug\t{spec.slug}",
        "# license\tCC BY-ND 3.0 TW",
        "# source\t中華民國教育部《臺灣客語辭典》（僅提取客觀詞條與讀音對照，不含釋義與例句）",
        "word\thpp\tipa\tchar_len\tentry_type\tsource\tnote",
    ]
    unique_word_set: set[str] = set()
    emitted_words = 0
    skipped_square = 0

    for row in data_rows:
        raw_word = row[1] if len(row) > 1 else ""
        pos = row[2] if len(row) > 2 else ""
        raw_pron = row[4] if len(row) > 4 else ""

        entry = clean_word(raw_word)
        if not entry:
            continue
        if "□" in entry:
            skipped_square += 1
            continue

        variants = parse_pron_variants(entry, raw_pron, spec)
        if len(entry) == 1:
            for hpp, note in variants:
                key = (entry, hpp)
                if key in seen_chars:
                    continue
                seen_chars.add(key)
                ipa = convert(hpp, src="hpp", dst="ipa", dialect=spec.slug)
                char_lines.append(f"{entry}\t{hpp}\t{ipa}\t通\t臺灣客語辭典\t{note}")
                unique_char_set.add(entry)
                emitted_chars += 1
        else:
            char_len = count_char_len(entry)
            entry_type = classify_entry_type(entry, pos)
            for hpp, note in variants:
                key = (entry, hpp)
                if key in seen_words:
                    continue
                seen_words.add(key)
                ipa = convert(hpp, src="hpp", dst="ipa", dialect=spec.slug)
                word_lines.append(
                    f"{entry}\t{hpp}\t{ipa}\t{char_len}\t{entry_type}\t臺灣客語辭典\t{note}"
                )
                unique_word_set.add(entry)
                emitted_words += 1

    (chars_out_dir / spec.tsv_name).write_text("\n".join(char_lines) + "\n", encoding="utf-8")
    (words_out_dir / spec.tsv_name).write_text("\n".join(word_lines) + "\n", encoding="utf-8")
    return {
        "raw_rows": len(data_rows),
        "emitted_chars": emitted_chars,
        "unique_chars": len(unique_char_set),
        "emitted_words": emitted_words,
        "unique_words": len(unique_word_set),
        "skipped_square": skipped_square,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract factual char & word TSVs from official MOE Taiwanese Hakka ODS files."
    )
    parser.add_argument("--ods-dir", type=Path, default=DEFAULT_ODS_DIR)
    parser.add_argument("--chars-out-dir", type=Path, default=ROOT / "data/taiwan_chars")
    parser.add_argument("--words-out-dir", type=Path, default=ROOT / "data/taiwan_words")
    args = parser.parse_args()

    args.chars_out_dir.mkdir(parents=True, exist_ok=True)
    args.words_out_dir.mkdir(parents=True, exist_ok=True)
    total_chars = 0
    total_words = 0
    for spec in VARIETIES:
        stats = export_variety(args.ods_dir, args.chars_out_dir, args.words_out_dir, spec)
        total_chars += stats["emitted_chars"]
        total_words += stats["emitted_words"]
        print(
            f"{spec.kind} ({spec.slug} -> {spec.tsv_name}): "
            f"chars={stats['emitted_chars']} ({stats['unique_chars']} uniq), "
            f"words={stats['emitted_words']} ({stats['unique_words']} uniq), "
            f"skipped_square={stats['skipped_square']}"
        )
    print(f"Total MOE Taiwan readings extracted: {total_chars} chars, {total_words} words")


if __name__ == "__main__":
    main()
