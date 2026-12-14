"""Command-line interface for PyHakka (`pyhakka`)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict

import pyhakka
from pyhakka.dialects import DEFAULT_DIALECT, DEFAULT_SCHEME, get_dialect, list_dialects
from pyhakka.lexicon import compare_dialects, get_manifest, lookup_char, lookup_word, search_by_pron
from pyhakka.phon import CANONICAL_SCHEMES, convert, format_syllable
from pyhakka.sandhi import apply_sandhi, list_sandhi_dialects


def _print_json(obj: object) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _cmd_convert(args: argparse.Namespace) -> int:
    result = convert(
        args.text,
        src=args.src,
        dst=args.dst,
        dialect=args.dialect,
    )
    if args.json:
        _print_json(
            {
                "input": args.text,
                "src": args.src,
                "dst": args.dst,
                "dialect": get_dialect(args.dialect).slug,
                "output": result,
            }
        )
    else:
        print(result)
    return 0


def _cmd_lookup(args: argparse.Namespace) -> int:
    query = args.query.strip()
    is_word = args.word or len(query) > 1
    if is_word:
        rows = lookup_word(query, dialect=args.dialect, scheme=args.scheme)
        if args.json:
            _print_json([asdict(r) for r in rows])
            return 0
        if not rows:
            print(f"(no word entries for {query!r} in {get_dialect(args.dialect).slug})")
            return 0
        for r in rows:
            note = f"\t# {r.note}" if r.note else ""
            print(f"{r.word}\t{r.pron}\t[{r.ipa}]\t({r.entry_type}, {r.source or ''}){note}")
        return 0

    rows_c = lookup_char(query, dialect=args.dialect, scheme=args.scheme)
    if args.json:
        _print_json([asdict(r) for r in rows_c])
        return 0
    if not rows_c:
        print(f"(no char entries for {query!r} in {get_dialect(args.dialect).slug})")
        return 0
    for r in rows_c:
        tv = f" ({r.tone_value})" if r.tone_value else ""
        note = f"\t# {r.note}" if r.note else ""
        print(f"{r.char}\t{r.pron}\t[{r.ipa}]{tv}{note}")
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    dialects_list = (
        [d.strip() for d in args.dialects.split(",") if d.strip()] if args.dialects else None
    )
    res = compare_dialects(
        args.char,
        dialects=dialects_list,
        tier=args.tier,
        scheme=args.scheme,
    )
    if args.json:
        _print_json({slug: [asdict(r) for r in rs] for slug, rs in res.items()})
        return 0
    for slug, rs in res.items():
        prons = " / ".join(dict.fromkeys(r.pron for r in rs)) if rs else "—"
        print(f"{slug:26s}\t{prons}")
    return 0


def _cmd_sandhi(args: argparse.Namespace) -> int:
    res = apply_sandhi(
        args.syllables,
        dialect=args.dialect,
        chars=args.chars,
        profile=args.profile,
        scheme=args.input_scheme,
    )
    formatted = " ".join(
        format_syllable(s, scheme=args.scheme, dialect=res.dialect) for s in res.syllables
    )
    if args.json:
        _print_json(
            {
                "dialect": res.dialect,
                "profile": res.profile,
                "output": formatted,
                "hpp": res.hpp,
                "changes": [asdict(c) for c in res.changes],
            }
        )
        return 0
    print(formatted)
    if args.verbose and res.changes:
        for chg in res.changes:
            tag = f" ({chg.char})" if chg.char else ""
            print(f"  [{chg.index}]{tag} {chg.before} -> {chg.after}  <{chg.rule}>")
    return 0


def _cmd_g2p(args: argparse.Namespace) -> int:
    try:
        from pyhakka.g2p import g2p
    except ImportError as exc:
        print(f"Error: g2p support is not available ({exc})", file=sys.stderr)
        return 2

    result = g2p(
        args.text,
        dialect=args.dialect,
        scheme=args.scheme,
        sandhi=args.sandhi,
        fallback=args.fallback,
    )
    if args.json:
        _print_json(
            {
                "text": result.text,
                "dialect": result.dialect,
                "scheme": result.scheme,
                "pron": result.pron,
                "surface_pron": result.surface_pron,
                "hpp": result.hpp,
                "surface_hpp": result.surface_hpp,
                "ipa": result.ipa,
                "surface_ipa": result.surface_ipa,
                "sandhi": result.sandhi,
                "coverage": result.coverage,
                "tokens": [asdict(token) for token in result.tokens],
            }
        )
        return 0
    if args.inline:
        print(result.inline(surface=args.sandhi))
    else:
        print(result.surface_pron if args.sandhi else result.pron)
    return 0


def _split_dialects(value: str | None) -> list[str] | None:
    if not value:
        return None
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items or None


def _cmd_mc(args: argparse.Namespace) -> int:
    try:
        from pyhakka.mc import (
            compare_mc_feature,
            list_mc_features,
            lookup_mc,
            query_mc_chars,
            query_mc_reflexes,
        )
    except ImportError as exc:
        print(f"Error: MC support is not available ({exc})", file=sys.stderr)
        return 2

    if args.char:
        rows = lookup_mc(args.char)
        if args.json:
            _print_json([asdict(row) for row in rows])
            return 0
        for row in rows:
            print(
                f"{args.char}\t{row.mc_pos}\t{row.initial}/{row.voicing}/"
                f"{row.she}/{row.division}/{row.kaihe}/{row.tone}"
            )
        return 0

    if args.feature:
        infos = {info.feature_id: info for info in list_mc_features()}
        info = infos.get(args.feature)
        if info is None:
            print(f"Error: unknown MC feature {args.feature!r}", file=sys.stderr)
            return 2
        values = compare_mc_feature(
            args.feature,
            _split_dialects(args.dialects),
            tier=args.tier,
        )
        if args.json:
            _print_json(
                {
                    "feature": asdict(info),
                    "values": {slug: asdict(value) for slug, value in values.items()},
                }
            )
            return 0
        print(f"{info.feature_id}\t{info.domain}\t{info.name}")
        print(f"Condition: {info.mc_condition}  |  Slot: {info.target_slot}")
        for slug, value in values.items():
            reflex = value.dominant_reflex or "—"
            print(
                f"{slug:26s}\t{value.state_code:10s}\t{reflex}\t"
                f"{value.support_count}/{value.total_count}"
            )
        return 0

    has_filter = any(
        (
            args.initial,
            args.voicing,
            args.she,
            args.division,
            args.kaihe,
            args.tone,
        )
    )
    if args.dialects:
        summaries = query_mc_reflexes(
            initial=args.initial,
            voicing=args.voicing,
            she=args.she,
            division=args.division,
            kaihe=args.kaihe,
            tone=args.tone,
            dialects=_split_dialects(args.dialects),
            tier=args.tier,
        )
        if args.json:
            _print_json({slug: asdict(summary) for slug, summary in summaries.items()})
            return 0
        for slug, summary in summaries.items():
            samples = " ".join(summary.sample_chars)
            print(
                f"{slug:26s}\t{summary.modal_reflex}\t"
                f"{summary.total_readings}\t{samples}"
            )
        return 0

    if has_filter:
        rows = query_mc_chars(
            initial=args.initial,
            voicing=args.voicing,
            she=args.she,
            division=args.division,
            kaihe=args.kaihe,
            tone=args.tone,
            limit=args.limit,
        )
        if args.json:
            _print_json(
                [
                    {"char": char, **asdict(position)}
                    for char, position in rows
                ]
            )
            return 0
        for char, position in rows:
            print(
                f"{char}\t{position.mc_pos}\t{position.initial}/{position.voicing}/"
                f"{position.she}/{position.division}/{position.kaihe}/{position.tone}"
            )
        return 0

    infos = list_mc_features()
    if args.json:
        _print_json([asdict(info) for info in infos])
        return 0
    for info in infos:
        print(f"{info.feature_id:12s}\t{info.domain:9s}\t{info.name}")
    print(f"Total: {len(infos)} MC features")
    return 0


def _cmd_distance(args: argparse.Namespace) -> int:
    try:
        from pyhakka.dialectometry import (
            cladistic_distance,
            nearest_dialects,
            phonetic_distance,
        )
    except ImportError as exc:
        print(f"Error: dialectometry support is not available ({exc})", file=sys.stderr)
        return 2

    if args.dialect_b:
        result = (
            cladistic_distance(args.dialect_a, args.dialect_b)
            if args.metric == "cladistic"
            else phonetic_distance(args.dialect_a, args.dialect_b)
        )
        if args.json:
            _print_json(asdict(result))
            return 0
        print(
            f"{result.dialect_a}\t{result.dialect_b}\t{result.distance:.6f}\t"
            f"{result.metric}\tshared={result.shared_items}"
        )
        return 0

    k = args.nearest if args.nearest is not None else 5
    results = nearest_dialects(
        args.dialect_a,
        k=k,
        metric=args.metric,
        tier=args.tier,
    )
    if args.json:
        _print_json([asdict(result) for result in results])
        return 0
    for result in results:
        print(
            f"{result.dialect_b:26s}\t{result.distance:.6f}\t"
            f"{result.metric}\tshared={result.shared_items}"
        )
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    rows = search_by_pron(
        args.pron,
        dialect=args.dialect,
        scheme=args.scheme,
        scope=args.scope,
        limit=args.limit,
    )
    if args.json:
        _print_json([asdict(r) for r in rows])
        return 0
    if not rows:
        print(f"(no {args.scope} matches for {args.pron!r} in {get_dialect(args.dialect).slug})")
        return 0
    for r in rows:
        head = r.word if hasattr(r, "word") else r.char  # type: ignore[union-attr]
        note = f"\t# {r.note}" if r.note else ""
        print(f"{head}\t{r.pron}\t[{r.ipa}]{note}")
    return 0


def _cmd_dialects(args: argparse.Namespace) -> int:
    ds = list_dialects(
        tier=args.tier,
        subgroup=args.subgroup,
        has_words=True if args.with_words else None,
        historical_only=args.historical,
        islands_only=args.islands,
    )
    if args.json:
        _print_json([asdict(d) for d in ds])
        return 0
    for d in ds:
        loc = d.location or ""
        print(
            f"{d.slug:26s}\t{d.tier:7s}\tchars={d.char_count:6d}\twords={d.word_count:6d}\t{loc}"
        )
    print(f"Total: {len(ds)} varieties")
    return 0


def _cmd_info(args: argparse.Namespace) -> int:
    if args.dialect:
        d = get_dialect(args.dialect)
        if args.json:
            _print_json(asdict(d))
            return 0
        print(f"Dialect:  {d.slug} ({d.name_trad} / {d.name_simp})")
        print(f"Tier:     {d.tier}  |  License: {d.source_license}")
        print(f"Subgroup: {d.subgroup or '—'}")
        print(f"Location: {d.location or '—'}  (lat={d.lat}, lon={d.lon})")
        print(f"Entries:  {d.char_count:,} chars, {d.word_count:,} words")
        if d.tones:
            tline = ", ".join(
                f"{k}:{t.name}({t.value or '?'})" for k, t in sorted(d.tones.items())
            )
            print(f"Tones:    {tline}")
        if d.slug in list_sandhi_dialects():
            print(f"Sandhi:   {', '.join(list_sandhi_dialects()[d.slug])}")
        if d.reference:
            print(f"Source:   {d.reference}")
        return 0

    manifest = get_manifest()
    if args.json:
        _print_json(manifest)
        return 0
    counts = manifest["counts"]
    print(f"PyHakka v{pyhakka.__version__}")
    print(f"Default dialect: {DEFAULT_DIALECT}  |  Default scheme: {DEFAULT_SCHEME}")
    print(f"Schemes: {', '.join(CANONICAL_SCHEMES)}")
    print(
        f"Database: {counts.get('standard_dialects', 0)} standard + "
        f"{counts['core_dialects']} core + "
        f"{counts.get('taiwan_dialects', 0)} taiwan + "
        f"{counts['mcpdict_dialects']} MCPDict = {counts['total_dialects']} total"
    )
    print(
        f"Records:  {counts['total_char_rows']:,} char readings, "
        f"{counts['total_word_rows']:,} word readings"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyhakka",
        description="PyHakka — Hakka Chinese computational linguistics CLI",
    )
    parser.add_argument("--version", action="version", version=f"pyhakka {pyhakka.__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # convert
    p_conv = sub.add_parser("convert", help="Convert between Hakka phonetic schemes")
    p_conv.add_argument("text", help="Space-separated syllables")
    p_conv.add_argument("--from", dest="src", default=DEFAULT_SCHEME, help="Source scheme")
    p_conv.add_argument("--to", dest="dst", default="ipa", help="Target scheme")
    p_conv.add_argument("-d", "--dialect", default=DEFAULT_DIALECT, help="Dialect profile")
    p_conv.add_argument("--json", action="store_true", help="Output JSON")
    p_conv.set_defaults(func=_cmd_convert)

    # lookup
    p_lk = sub.add_parser("lookup", help="Look up a character or word in a Hakka dialect")
    p_lk.add_argument("query", help="Single character or multi-character word")
    p_lk.add_argument("-d", "--dialect", default=DEFAULT_DIALECT, help="Dialect slug or alias")
    p_lk.add_argument("-s", "--scheme", default=DEFAULT_SCHEME, help="Output scheme")
    p_lk.add_argument("--word", action="store_true", help="Force word-table lookup")
    p_lk.add_argument("--json", action="store_true", help="Output JSON")
    p_lk.set_defaults(func=_cmd_lookup)

    # compare
    p_cmp = sub.add_parser("compare", help="Compare a character across multiple Hakka dialects")
    p_cmp.add_argument("char", help="Single character")
    p_cmp.add_argument("--dialects", default=None, help="Comma-separated dialect slugs/aliases")
    p_cmp.add_argument(
        "--tier", default="core", choices=("standard", "core", "taiwan", "mcpdict", "all")
    )
    p_cmp.add_argument("-s", "--scheme", default=DEFAULT_SCHEME, help="Output scheme")
    p_cmp.add_argument("--json", action="store_true", help="Output JSON")
    p_cmp.set_defaults(func=_cmd_compare)

    # sandhi
    p_sd = sub.add_parser("sandhi", help="Apply tone sandhi and segmental assimilation rules")
    p_sd.add_argument("syllables", help="Space-separated syllables")
    p_sd.add_argument("-d", "--dialect", default=DEFAULT_DIALECT, help="Dialect slug or alias")
    p_sd.add_argument("--chars", default=None, help="Optional aligned Chinese characters")
    p_sd.add_argument("--profile", default="standard", help="Rule profile (standard/traditional/rao)")
    p_sd.add_argument("--input-scheme", default=DEFAULT_SCHEME, help="Input scheme")
    p_sd.add_argument("-s", "--scheme", default="ipa_value", help="Output scheme")
    p_sd.add_argument("-v", "--verbose", action="store_true", help="Show applied rule trace")
    p_sd.add_argument("--json", action="store_true", help="Output JSON")
    p_sd.set_defaults(func=_cmd_sandhi)

    # search
    p_sr = sub.add_parser("search", help="Reverse-lookup characters or words by pronunciation")
    p_sr.add_argument("pron", help="Pronunciation query")
    p_sr.add_argument("-d", "--dialect", default=DEFAULT_DIALECT, help="Dialect slug or alias")
    p_sr.add_argument("-s", "--scheme", default=DEFAULT_SCHEME, help="Pronunciation scheme")
    p_sr.add_argument("--scope", default="char", choices=("char", "word"))
    p_sr.add_argument("--limit", type=int, default=30, help="Max results")
    p_sr.add_argument("--json", action="store_true", help="Output JSON")
    p_sr.set_defaults(func=_cmd_search)

    # dialects
    p_dl = sub.add_parser("dialects", help="List available Hakka varieties")
    p_dl.add_argument("--tier", default=None, choices=("standard", "core", "taiwan", "mcpdict"))
    p_dl.add_argument("--subgroup", default=None, help="Filter by subgroup substring")
    p_dl.add_argument("--with-words", action="store_true", help="Only dialects with word tables")
    p_dl.add_argument("--historical", action="store_true", help="Only historical varieties")
    p_dl.add_argument("--islands", action="store_true", help="Only dialect islands")
    p_dl.add_argument("--json", action="store_true", help="Output JSON")
    p_dl.set_defaults(func=_cmd_dialects)

    # info
    p_in = sub.add_parser("info", help="Show PyHakka or specific dialect metadata")
    p_in.add_argument("dialect", nargs="?", default=None, help="Optional dialect slug/alias")
    p_in.add_argument("--json", action="store_true", help="Output JSON")
    p_in.set_defaults(func=_cmd_info)

    # g2p
    p_g2p = sub.add_parser("g2p", help="Grapheme-to-phoneme conversion for Hakka text")
    p_g2p.add_argument("text", help="Han text to convert")
    p_g2p.add_argument("-d", "--dialect", default=DEFAULT_DIALECT, help="Dialect slug or alias")
    p_g2p.add_argument("-s", "--scheme", default=DEFAULT_SCHEME, help="Output scheme")
    p_g2p.add_argument("--sandhi", action="store_true", help="Apply tone sandhi")
    p_g2p.add_argument("--fallback", default="none", choices=("none", "mc"), help="OOV fallback")
    p_g2p.add_argument("--inline", action="store_true", help="Print inline pronunciation")
    p_g2p.add_argument("--json", action="store_true", help="Output JSON")
    p_g2p.set_defaults(func=_cmd_g2p)

    # mc
    p_mc = sub.add_parser("mc", help="Query Middle Chinese positions, features and reflexes")
    p_mc.add_argument("char", nargs="?", default=None, help="Optional character")
    p_mc.add_argument("--initial", default=None, help="MC initial filter")
    p_mc.add_argument("--voicing", default=None, help="MC voicing filter")
    p_mc.add_argument("--she", default=None, help="MC 攝 filter")
    p_mc.add_argument("--division", default=None, help="MC division filter")
    p_mc.add_argument("--kaihe", default=None, help="MC 開合 filter")
    p_mc.add_argument("--tone", default=None, help="MC tone filter")
    p_mc.add_argument("--feature", default=None, help="MC feature ID")
    p_mc.add_argument("--dialects", default=None, help="Comma-separated dialect slugs/aliases")
    p_mc.add_argument(
        "--tier", default="all", choices=("standard", "core", "taiwan", "mcpdict", "all")
    )
    p_mc.add_argument("--limit", type=int, default=500, help="Max results")
    p_mc.add_argument("--json", action="store_true", help="Output JSON")
    p_mc.set_defaults(func=_cmd_mc)

    # distance
    p_dist = sub.add_parser("distance", help="Compute dialect distances")
    p_dist.add_argument("dialect_a", help="First dialect slug or alias")
    p_dist.add_argument("dialect_b", nargs="?", default=None, help="Optional second dialect")
    p_dist.add_argument(
        "--metric", default="cladistic", choices=("cladistic", "phonetic"), help="Distance family"
    )
    p_dist.add_argument("--nearest", type=int, default=None, help="Return the K nearest dialects")
    p_dist.add_argument(
        "--tier", default="all", choices=("standard", "core", "taiwan", "mcpdict", "all")
    )
    p_dist.add_argument("--json", action="store_true", help="Output JSON")
    p_dist.set_defaults(func=_cmd_distance)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (KeyError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
