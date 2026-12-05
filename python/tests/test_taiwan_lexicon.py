"""Tests for the six Taiwanese Hakka word lexicons integrated from MOE data."""

from __future__ import annotations

import pytest

import pyhakka


@pytest.mark.parametrize(
    ("alias", "slug", "expected_hpp", "expected_ipa"),
    [
        ("sixian", "mcp:臺灣四縣腔", "fo3 ca1", "fo3 tsʰa1"),
        ("nansixian", "mcp:臺灣南四縣腔", "fo3 ca1", "fo3 tsʰa1"),
        ("hailu", "mcp:臺灣海陸腔", "fo3 cha1", "fo3 tʃʰa1"),
        ("tw-dabu", "mcp:臺中東勢", "fo3 cha1", "fo3 tʃʰa1"),
        ("raoping", "mcp:臺灣饒平腔", "fo3 cha1", "fo3 tʃʰa1"),
        ("zhaoan", "mcp:臺灣詔安腔", "foo3 cha1", "fɔ3 tʃʰa1"),
    ],
)
def test_taiwan_six_varieties_word_lookup_and_license(
    alias: str,
    slug: str,
    expected_hpp: str,
    expected_ipa: str,
) -> None:
    dinfo = pyhakka.get_dialect(alias)
    assert dinfo.slug == slug
    assert dinfo.has_words is True
    assert dinfo.word_count > 14000
    assert "CC BY-ND 3.0 TW" in dinfo.source_license

    trad = pyhakka.lookup_word("火車", dialect=alias)
    assert any(r.hpp == expected_hpp and r.ipa == expected_ipa for r in trad)
    assert all(r.source == "臺灣客語辭典" for r in trad)

    simp = pyhakka.lookup_word("火车", dialect=alias)
    assert [r.hpp for r in simp] == [r.hpp for r in trad]


def test_taiwan_word_reverse_search_and_registry_counts() -> None:
    assert len(pyhakka.list_dialects(has_words=True)) == 16
    assert len(pyhakka.list_dialects(has_words=False)) == 213

    dabu_hits = pyhakka.search_by_pron("liu1c shu5", dialect="tw-dabu", scope="word")
    assert any(r.word == "柳樹" and r.hpp == "liu1c shu5" for r in dabu_hits)

    # Checked nasalization `-nn` in Zhao'an (`斡頭`) parses & converts cleanly
    zhaoan_hits = pyhakka.lookup_word("斡頭", dialect="zhaoan")
    assert any(r.hpp == "uadnn8 teu2" for r in zhaoan_hits)
