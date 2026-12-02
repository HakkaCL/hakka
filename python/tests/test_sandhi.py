"""Tests for dialect tone sandhi and progressive segmental assimilation."""

from __future__ import annotations

import pytest
from pyhakka.sandhi import apply_sandhi, list_sandhi_dialects


def test_meixian_sandhi_standard_and_traditional() -> None:
    # 張維耿 (2020): 陰平(44) + 陽平(11)/上聲(31)/陰入(1) -> 45
    res = apply_sandhi("tian1 tan2", dialect="meixian", chars="天壇")
    assert res.syllables[0].tone_value == "45"
    assert res.syllables[1].tone_value == "11"
    assert len(res.changes) == 1

    # 陰平 + 陰平 stays 44
    res_no = apply_sandhi("tian1 gung1", dialect="meixian")
    assert res_no.syllables[0].tone_value == "44"
    assert not res_no.changes

    # Traditional profile adds 去聲(52) + 高起調 -> 55
    res_trad = apply_sandhi("si5 gie5", dialect="meixian", profile="traditional")
    assert res_trad.syllables[0].tone_value == "55"
    assert any("qusheng_52_to_55" in c.rule for c in res_trad.changes)


def test_wuhua_li_progressive_assimilation_and_tone_sandhi() -> None:
    # All 6 codas + syllabic ng (朱炳玉 2010:35-36)
    cases = [
        ("tau2 li3", "桃哩", "tau2 li1"),
        ("ng2 li3", "魚哩", "ng2 ngi1"),
        ("cong2 nam2 nam2 li3", "長萳萳哩", "cong2 nam2 nam2 mi1"),
        ("ngan3 cien2 li3", "眼錢哩", "ngan3 cien2 ni1"),
        ("xiong1 xiong1 li3", "香香哩", "xiong1 xiong1 ngi1"),
        ("sib7 dab8 dab8 li3", "濕溚溚哩", "sib7 dab8 dab8 bi1"),
        ("pag8 sied7 sied7 li3", "白雪雪哩", "pag8 sied7 sied7 di1"),
        ("vu1 dag7 dag7 li3", "烏黟黟哩", "vu1 dag7 dag7 gi1"),
        ("zo5 a3 zo5 li3", "做啊做哩", "zo5 a3 zo5 li1"),
        ("iong3 li3", "樣哩", "iong3 ngi1"),
        ("iong3 ban1 li3", "樣般哩", "iong3 ban1 ni1"),
    ]
    for inp, chars, expected in cases:
        res = apply_sandhi(inp, dialect="wuhua", chars=chars)
        assert res.hps_ext == expected, f"{chars}: got {res.hps_ext}, expected {expected}"
        assert res.syllables[-1].tone_value == "55"
        # Idempotency: applying sandhi a second time produces zero changes
        res2 = apply_sandhi(res.syllables, dialect="wuhua", chars=chars)
        assert res2.hps_ext == expected
        assert not res2.changes


def test_changting_sandhi() -> None:
    res = apply_sandhi("hau3 shii3", dialect="changting")
    assert res.hps_ext == "hau2 shii3"
    assert res.syllables[0].tone_value == "24"

    # Rao profile: 陽去(6) + 陰去(5) -> 24
    res_rao = apply_sandhi("da6 gi5", dialect="changting", profile="rao")
    assert res_rao.hps_ext == "da2 gi5"


def test_sixian_and_hailu_sandhi() -> None:
    # Sixian: 1 + {1,2,7} -> 2
    sx = apply_sandhi("san1 go1", dialect="sixian")
    assert sx.hps_ext == "san2 go1"
    sx_no = apply_sandhi("san1 hau3", dialect="sixian")
    assert sx_no.hps_ext == "san1 hau3"

    # Hailu: 3 -> 6, 8 -> 7 (non-final)
    hl = apply_sandhi("hau3 siid8 fan5", dialect="hailu")
    assert hl.hps_ext == "hau6 siid7 fan5"


def test_dabu_no_sandhi_and_invalid_profile() -> None:
    db = apply_sandhi("rhid7 ha5", dialect="dabu-baihou")
    assert db.hps_ext == "rhid7 ha5"
    assert not db.changes

    assert "meixian" in list_sandhi_dialects()
    with pytest.raises(ValueError, match="Unknown sandhi profile"):
        apply_sandhi("tian1 tan2", dialect="meixian", profile="bogus")
