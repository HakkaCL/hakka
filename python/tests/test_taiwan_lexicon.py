"""Tests for the six Taiwanese Hakka varieties (`tier="taiwan"`)."""

from __future__ import annotations

import pyhakka
import pytest


@pytest.mark.parametrize(
    ("alias", "slug", "expected_hpp", "expected_ipa"),
    [
        ("sixian", "tw-sixian", "fo3 ca1", "fo3 tsʰa1"),
        ("nansixian", "tw-nansixian", "fo3 ca1", "fo3 tsʰa1"),
        ("hailu", "tw-hailu", "fo3 cha1", "fo3 tʃʰa1"),
        ("tw-dabu", "tw-dabu", "fo3 cha1", "fo3 tʃʰa1"),
        ("raoping", "tw-raoping", "fo3 cha1", "fo3 tʃʰa1"),
        ("zhaoan", "tw-zhaoan", "foo3 cha1", "fɔ3 tʃʰa1"),
    ],
)
def test_taiwan_six_varieties_word_and_char_lookup(
    alias: str,
    slug: str,
    expected_hpp: str,
    expected_ipa: str,
) -> None:
    dinfo = pyhakka.get_dialect(alias)
    assert dinfo.slug == slug
    assert dinfo.tier == "taiwan"
    assert dinfo.has_words is True
    assert dinfo.char_count > 3300
    assert dinfo.word_count > 14000
    assert dinfo.source_license == "CC BY-ND 3.0 TW"

    # Single-char lookup now carries native canonical H++ from MOE
    c_hits = pyhakka.lookup_char("車", dialect=alias)
    assert any(r.hpp.endswith("1") and r.source == "臺灣客語辭典" for r in c_hits)

    # Word lookup (traditional & simplified)
    trad = pyhakka.lookup_word("火車", dialect=alias)
    assert any(r.hpp == expected_hpp and r.ipa == expected_ipa for r in trad)
    assert all(r.source == "臺灣客語辭典" for r in trad)

    simp = pyhakka.lookup_word("火车", dialect=alias)
    assert [r.hpp for r in simp] == [r.hpp for r in trad]


def test_taiwan_tier_registry_nansixian_tone_and_legacy_aliases() -> None:
    tw = pyhakka.list_dialects(tier="taiwan")
    assert len(tw) == 6
    assert [d.slug for d in tw] == [
        "tw-sixian",
        "tw-nansixian",
        "tw-hailu",
        "tw-dabu",
        "tw-raoping",
        "tw-zhaoan",
    ]
    assert len(pyhakka.list_dialects(has_words=True)) == 16
    assert len(pyhakka.list_dialects(has_words=False)) == 213

    # South Sixian has Yin-ping = 24 in MOE Taiwan Hakka Dictionary
    assert pyhakka.get_dialect("nansixian").tone_value_for("1") == "24"

    # Legacy `mcp:` aliases still resolve transparently
    assert pyhakka.get_dialect("mcp:臺灣四縣腔").slug == "tw-sixian"
    assert pyhakka.get_dialect("mcp:臺中東勢").slug == "tw-dabu"

    dabu_hits = pyhakka.search_by_pron("liu1c shu5", dialect="tw-dabu", scope="word")
    assert any(r.word == "柳樹" and r.hpp == "liu1c shu5" for r in dabu_hits)

    # Fast H++ char reverse search works directly for Taiwan tier too
    char_hits = pyhakka.search_by_pron("ngin2", dialect="sixian", scope="char")
    assert any(r.char == "人" for r in char_hits)

    # Checked nasalization `-nn` in Zhao'an (`斡頭`) parses & converts cleanly
    zhaoan_hits = pyhakka.lookup_word("斡頭", dialect="zhaoan")
    assert any(r.hpp == "uadnn8 teu2" for r in zhaoan_hits)
