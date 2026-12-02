"""Tests for dialect registry, lexicon queries, and cross-dialect comparison."""

from __future__ import annotations

import pyhakka
import pytest


def test_dialect_registry_and_aliases() -> None:
    all_d = pyhakka.list_dialects()
    std_d = pyhakka.list_dialects(tier="standard")
    core_d = pyhakka.list_dialects(tier="core")
    mcp_d = pyhakka.list_dialects(tier="mcpdict")
    assert len(std_d) == 1
    assert len(core_d) == 10
    assert len(mcp_d) == 218
    assert len(all_d) == 229

    # Default is Standard Huiyang
    assert pyhakka.get_dialect().slug == "huiyang"
    assert pyhakka.get_dialect("惠陽").slug == "huiyang"
    assert pyhakka.get_dialect("惠阳").slug == "huiyang"
    assert pyhakka.get_dialect("standard").slug == "huiyang"
    assert pyhakka.get_dialect("惠陽淡水").slug == "huiyang-danshui"
    assert pyhakka.get_dialect("梅县").slug == "meixian"
    assert pyhakka.get_dialect("梅縣").slug == "meixian"
    assert pyhakka.get_dialect("长汀").slug == "changting"
    assert pyhakka.get_dialect("hk").slug == "hongkong-newterritories"
    assert pyhakka.get_dialect("sixian").slug == "mcp:臺灣四縣腔"
    assert pyhakka.get_dialect("台湾海陆").slug == "mcp:臺灣海陸腔"
    assert pyhakka.get_dialect("1860新安").slug == "mcp:1860新安"

    hist = pyhakka.list_dialects(historical_only=True)
    assert len(hist) >= 4
    islands = pyhakka.list_dialects(islands_only=True)
    assert len(islands) >= 40

    with pytest.raises(KeyError, match="Unknown Hakka dialect"):
        pyhakka.get_dialect("definitely-not-a-dialect")


def test_lookup_char_traditional_and_simplified() -> None:
    # Default dialect: Standard Huiyang
    hy = pyhakka.lookup_char("人")
    assert any(r.hps_ext == "ngin2" for r in hy)
    assert hy[0].tone_value == "11"

    hy_eat = pyhakka.lookup_char("食")
    assert hy_eat[0].hps_ext == "sid8" and hy_eat[0].tone_value == "5"
    assert pyhakka.lookup_char("歐")[0].hps_ext == "eu1"
    assert pyhakka.lookup_char("天")[0].hps_ext == "tien1"
    assert pyhakka.lookup_char("腦")[0].hps_ext == "nau3"
    assert pyhakka.lookup_char("老")[0].hps_ext == "lau3"
    assert pyhakka.lookup_char("男")[0].hps_ext == "nam2"
    assert pyhakka.lookup_char("藍")[0].hps_ext == "lam2"
    assert pyhakka.lookup_char("𠊎")[0].hps_ext == "ngai2"

    # Simplified char works seamlessly on standard, core, and MCPDict tables
    fe_hy = pyhakka.lookup_char("飞")
    assert len(fe_hy) >= 1
    fe_mx = pyhakka.lookup_char("飞", dialect="meixian")
    assert len(fe_mx) >= 1
    fe_sx = pyhakka.lookup_char("飞", dialect="sixian")
    assert len(fe_sx) >= 1
    assert any(r.char == "飛" for r in fe_sx)

    # Historical 1860 variety (preserves palatal nasal ȵ -> nj in HPS-Ext) & Taiwan Sixian
    r1860 = pyhakka.lookup_char("人", dialect="1860新安")
    assert len(r1860) >= 1
    assert any(r.hps_ext == "njin2" and r.ipa == "ȵin2" for r in r1860)

    sx_info = pyhakka.get_dialect("sixian")
    assert sx_info.tone_value_for("1") == "24"
    assert sx_info.tone_value_for("2") == "11"
    sx_fish = pyhakka.lookup_char("魚", dialect="sixian")
    assert any(r.hps_ext == "ng2" and r.tone_value == "11" for r in sx_fish)

    # Bao'an and HK empirical core tables keep zero-onset i- + glottal 'iu
    assert any(r.hps_ext == "id7" for r in pyhakka.lookup_char("一", dialect="baoan"))
    assert any(r.hps_ext == "iu1" for r in pyhakka.lookup_char("有", dialect="baoan"))
    assert any(r.hps_ext == "'iu1" for r in pyhakka.lookup_char("歐", dialect="baoan"))
    assert any(r.hps_ext == "id7" for r in pyhakka.lookup_char("一", dialect="hk"))
    assert any(r.hps_ext == "'iu1" for r in pyhakka.lookup_char("歐", dialect="hk"))


def test_lookup_word_traditional_and_simplified() -> None:
    # Default Standard Huiyang word table (26,348 words)
    w_hy = pyhakka.lookup_word("日头")
    assert w_hy and w_hy[0].word == "日頭"
    assert w_hy[0].hps_ext == "ngid7 teu2"

    w_trad = pyhakka.lookup_word("一下", dialect="meixian")
    assert w_trad and w_trad[0].hps_ext == "id7 ha5"

    # Simplified query hits Traditional word table transparently
    w_simp = pyhakka.lookup_word("门楼", dialect="changting")
    assert w_simp and w_simp[0].word == "門樓"
    assert w_simp[0].hps_ext == "meng2 leu2"


def test_search_by_pron_across_schemes() -> None:
    chars_hps = pyhakka.search_by_pron("ngin2", scope="char")
    assert any(r.char == "人" for r in chars_hps)

    chars_ipa = pyhakka.search_by_pron("ŋin2", dialect="meixian", scheme="ipa", scope="char")
    assert any(r.char == "人" for r in chars_ipa)

    words = pyhakka.search_by_pron("id7 ha5", dialect="meixian", scope="word")
    assert any(r.word == "一下" for r in words)


def test_compare_dialects() -> None:
    core_cmp = pyhakka.compare_dialects("人", tier="core")
    assert len(core_cmp) == 10
    assert any(r.hps_ext == "ngin2" for r in core_cmp["meixian"])

    fish_cmp = pyhakka.compare_dialects("魚", tier="core")
    assert len(fish_cmp) >= 8
    assert any(r.hps_ext == "n2" for r in fish_cmp["meixian"])
    assert any(r.hps_ext == "ng2" for r in fish_cmp["wuhua"])
    assert any(r.hps_ext == "nge2" for r in fish_cmp["changting"])

    custom = pyhakka.compare_dialects(
        "鱼", dialects=["huiyang", "meixian", "changting", "hk", "sixian", "1860新安"]
    )
    assert list(custom.keys()) == [
        "huiyang",
        "meixian",
        "changting",
        "hongkong-newterritories",
        "mcp:臺灣四縣腔",
        "mcp:1860新安",
    ]
    assert all(len(v) >= 1 for v in custom.values())
