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

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
