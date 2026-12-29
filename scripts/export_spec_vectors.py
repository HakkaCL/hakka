#!/usr/bin/env python3
"""Export cross-language conformance test vectors for `hakka` (Python/JS/Rust)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    sys.path.insert(0, str(ROOT / "python/src"))
    import pyhakka
    parse_cases = [
        ("ziim1", "hpp", "meixian"),
        ("tien1", "hpp", "huiyang"),
        ("ngin2", "hpp", "huiyang"),
        ("eu1", "hpp", "huiyang"),
        ("m2", "hpp", "meixian"),
        ("ng3", "hpp", "huiyang"),
        ("v3", "hpp", "dabu-baihou"),
        ("tiann1", "hpp", "huiyang"),
        ("hiunnh7", "hpp", "huiyang"),
        ("jih7", "hpp", "huiyang"),
        ("slam1", "hpp", "huiyang"),
        ("ra2", "hpp", "huiyang"),
        ("'iu1", "hpp", "hongkong-newterritories"),
        ("id7", "hpp", "huiyang"),
        ("zhye3", "hpp", "huiyang"),
        ("jyn1", "hpp", "huiyang"),
        ("zhaen1", "hpp", "huiyang"),
        ("goeng3", "hpp", "huiyang"),
        ("gha2", "hpp", "huiyang"),
        ("njin2", "hpp", "mcp:1860新安"),
    ]
    parsed = []
    for text, scheme, dialect in parse_cases:
        s = pyhakka.parse_syllable(text, scheme=scheme, dialect=dialect)
        parsed.append(
            {
                "input": text,
                "scheme": scheme,
                "dialect": dialect,
                "expected": {
                    "onset": s.onset,
                    "medial": s.medial,
                    "nucleus": s.nucleus,
                    "coda": s.coda,
                    "nasalized": s.nasalized,
                    "tone": s.tone,
                    "tone_value": s.tone_value,
                    "hpp": s.hpp,
                },
            }
        )

    convert_cases = [
        ("tien1 ngin2 eu1", "hpp", "ipa", "huiyang"),
        ("tien1 ngin2 eu1", "hpp", "ipa_value", "huiyang"),
        ("tien1 ngin2 eu1", "hpp", "ipa_chao", "huiyang"),
        ("ziim1 ngin2", "hpp", "ipa", "meixian"),
        ("ziim1 ngin2", "hpp", "ipa_value", "meixian"),
        ("ziim1 ngin2", "hpp", "ipa_chao", "meixian"),
        ("ziim1 ngin2", "hpp", "gd", "meixian"),
        ("zem1 ngin2", "gd", "hpp", "meixian"),
        ("ngit5 teu2 ngiet6 gong1 sia4", "hkilang", "hpp", "hongkong-newterritories"),
        ("ngĭt tēu ngièt góng sià", "hkilang", "hpp", "hongkong-newterritories"),
        ("ngid7 teu2 ngied8 gong1 sia5", "hpp", "hkilang", "hongkong-newterritories"),
        ("ngid7 teu2 ngied8 gong1 sia5", "hpp", "hkilang_numeric", "hongkong-newterritories"),
        ("yid5 yiu1 ya2 yen1 yung4 iu1", "hkilang", "hpp", "hongkong-newterritories"),
        ("yĭt yíu yā yén yùng íu", "hkilang", "hpp", "hongkong-newterritories"),
        ("id7 iu1 ia2 ien1 iung5 'iu1", "hpp", "hkilang", "hongkong-newterritories"),
        ("id7 iu1 ia2 ien1 iung5 'iu1", "hpp", "hkilang_numeric", "hongkong-newterritories"),
        ("siu3 sui3 ngiun2 giung1 kiud7 ngiug8 m1 m2 ng2 ng3", "hpp", "hkilang", "hongkong-newterritories"),
        ("sĭu sŭi ngiūn giúng kiŭt ngiùk ḿ m̄ n̄g n̆g", "hkilang", "hpp", "hongkong-newterritories"),
        ("o1 oo1 chii2 leu2", "hpp", "ipa", "changting"),
        ("zhii1", "hpp", "ipa", "xingning"),
        ("gung1 xe1 v3", "hpp", "ipa", "dabu-baihou"),
        ("zhu1", "hpp", "ipa", "wuhua"),
        ("tɕiʔ7 ɬam1 tʃye3 ʝa2 ʔiu1 hiũʔ7 ɣa2 tɕyn1", "ipa", "hpp", "huiyang"),
        ("jih7 slam1 zhye3 ra2 'iu1 hiunnh7 gha2 jyn1", "hpp", "ipa", "huiyang"),
        ("ngai2 he5 hag7 ga1 ngin2", "hpp", "hpp_diacritic", "tw-sixian"),
        ("ngaiˇ he hagˋ gaˊ nginˇ", "hpp_diacritic", "hpp", "tw-sixian"),
        ("ngai2 he5 hag7 ga1 ngin2", "hpp", "hpp_diacritic", "tw-hailu"),
    ]
    converted = [
        {
            "input": text,
            "src": src,
            "dst": dst,
            "dialect": dialect,
            "expected": pyhakka.convert(text, src=src, dst=dst, dialect=dialect),
        }
        for text, src, dst, dialect in convert_cases
    ]

    (ROOT / "spec/phon_vectors.json").write_text(
        json.dumps({"parse": parsed, "convert": converted}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    sandhi_cases = [
        ("tian1 tan2", "meixian", "天壇", "standard"),
        ("tian1 ziang3", "meixian", "天井", "standard"),
        ("guan5 cun1", "meixian", "貫穿", "traditional"),
        ("pag8 sied7 sied7 li3", "wuhua", "白雪雪哩", "standard"),
        ("xiong1 xiong1 li3", "wuhua", "香香哩", "standard"),
        ("tiem2 tiem2 li3", "wuhua", "甜甜哩", "standard"),
        ("hau3 shii3", "changting", "好使", "standard"),
        ("da3 gi5", "changting", "打記", "rao"),
        ("san1 go1", "tw-sixian", "山歌", "standard"),
        ("san1 hau3", "tw-sixian", "山好", "standard"),
        ("hau3 siid8 fan5", "tw-hailu", "好食飯", "standard"),
        ("rhid7 ha5", "dabu-baihou", "一下", "standard"),
        ("gim1 ngid7", "huiyang", "今日", "standard"),
    ]
    sandhi_out = []
    for text, dialect, chars, profile in sandhi_cases:
        res = pyhakka.apply_sandhi(text, dialect=dialect, chars=chars, profile=profile)
        sandhi_out.append(
            {
                "input": text,
                "dialect": dialect,
                "chars": chars,
                "profile": profile,
                "expected_hpp": res.hpp,
                "expected_tone_values": [s.tone_value for s in res.syllables],
                "rules_applied": [c.rule for c in res.changes],
            }
        )

    (ROOT / "spec/sandhi_vectors.json").write_text(
        json.dumps({"cases": sandhi_out}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(parsed)} parse, {len(converted)} convert, {len(sandhi_out)} sandhi vectors.")


if __name__ == "__main__":
    main()
