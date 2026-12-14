"""End-to-end tests for the `pyhakka` CLI."""

from __future__ import annotations

import json

import pytest
from pyhakka.cli import main


def test_cli_info_and_dialects(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "PyHakka" in out
    assert "Default dialect: huiyang" in out
    assert "229 total" in out

    assert main(["info", "huiyang", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["slug"] == "huiyang"
    assert data["tier"] == "standard"

    assert main(["dialects", "--tier", "core", "--json"]) == 0
    ds = json.loads(capsys.readouterr().out)
    assert len(ds) == 10

    assert main(["dialects", "--tier", "taiwan", "--json"]) == 0
    tw_ds = json.loads(capsys.readouterr().out)
    assert len(tw_ds) == 6
    assert {d["slug"] for d in tw_ds} == {
        "tw-sixian",
        "tw-nansixian",
        "tw-hailu",
        "tw-dabu",
        "tw-raoping",
        "tw-zhaoan",
    }


def test_cli_convert_lookup_compare_sandhi_search(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["convert", "tien1 ngin2", "--from", "hpp", "--to", "ipa"]) == 0
    assert capsys.readouterr().out.strip() == "tʰien1 ŋin2"

    assert main(["convert", "ziim1 ngin2", "-d", "meixian", "--from", "hpp", "--to", "ipa"]) == 0
    assert capsys.readouterr().out.strip() == "tsəm1 ŋin2"

    assert main(["lookup", "人", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert any(r["hpp"] == "ngin2" for r in rows)

    assert main(["compare", "魚", "--dialects", "huiyang,meixian,changting", "--json"]) == 0
    cmp_data = json.loads(capsys.readouterr().out)
    assert "huiyang" in cmp_data and "meixian" in cmp_data and "changting" in cmp_data

    assert main(["sandhi", "pag8 sied7 sied7 li3", "-d", "wuhua", "--chars", "白雪雪哩", "-s", "hpp"]) == 0
    assert capsys.readouterr().out.strip() == "pag8 sied7 sied7 di1"

    assert main(["search", "ngin2", "-d", "huiyang", "--json"]) == 0
    srows = json.loads(capsys.readouterr().out)
    assert any(r["char"] == "人" for r in srows)


def test_cli_g2p(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["g2p", "日頭"]) == 0
    assert capsys.readouterr().out.strip() == "ngid7 teu2"

    assert main(["g2p", "你聽我講", "-d", "changting", "--sandhi"]) == 0
    assert capsys.readouterr().out.strip() == "ni1 teng1 ngo2 goong3"

    assert main(["g2p", "你聽我講", "-d", "changting"]) == 0
    assert capsys.readouterr().out.strip() == "ni1 teng1 ngo3 goong3"

    assert main(["g2p", "你聽我講", "-d", "changting", "--sandhi", "--inline"]) == 0
    out_inline = capsys.readouterr().out.strip()
    assert "我(ngo2)" in out_inline and "講(goong3)" in out_inline

    assert main(["g2p", "㔶", "-d", "meixian", "--fallback", "mc", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["dialect"] == "meixian"
    assert len(payload["tokens"]) == 1
    assert payload["tokens"][0]["provenance"] == "mc_predicted"
    assert payload["tokens"][0]["pron"] != ""


def test_cli_mc(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["mc", "魚", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert any(r["initial"] == "疑" and r["she"] == "遇" for r in rows)

    assert main(["mc", "--feature", "TONE_01", "--dialects", "meixian,changting", "--json"]) == 0
    feat = json.loads(capsys.readouterr().out)
    assert feat["feature"]["feature_id"] == "TONE_01"
    assert set(feat["values"].keys()) == {"meixian", "changting"}

    assert (
        main(
            [
                "mc",
                "--initial",
                "見",
                "--division",
                "三",
                "--dialects",
                "meixian,changting",
                "--json",
            ]
        )
        == 0
    )
    summaries = json.loads(capsys.readouterr().out)
    assert set(summaries.keys()) == {"meixian", "changting"}
    assert summaries["meixian"]["total_readings"] > 0

    assert main(["mc", "--json"]) == 0
    all_feats = json.loads(capsys.readouterr().out)
    assert len(all_feats) == 105


def test_cli_distance(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["distance", "meixian", "changting", "--metric", "cladistic", "--json"]) == 0
    dist_c = json.loads(capsys.readouterr().out)
    assert dist_c["metric"] == "cladistic"
    assert 0.0 <= dist_c["distance"] <= 1.0
    assert dist_c["shared_items"] > 0

    assert main(["distance", "meixian", "changting", "--metric", "phonetic", "--json"]) == 0
    dist_p = json.loads(capsys.readouterr().out)
    assert dist_p["metric"] == "phonetic"
    assert 0.0 <= dist_p["distance"] <= 1.0
    assert dist_p["shared_items"] > 0

    assert main(["distance", "meixian", "--nearest", "5", "--metric", "cladistic", "--json"]) == 0
    nearest = json.loads(capsys.readouterr().out)
    assert len(nearest) == 5
    distances = [item["distance"] for item in nearest]
    assert distances == sorted(distances)


def test_cli_error_handling(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["info", "unknown-dialect-xyz"])
    assert rc == 2
    assert "Error:" in capsys.readouterr().err

    rc_mc = main(["mc", "--feature", "NO_SUCH_FEATURE"])
    assert rc_mc == 2
    assert "Error:" in capsys.readouterr().err
