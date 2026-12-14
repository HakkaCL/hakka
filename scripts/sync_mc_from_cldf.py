#!/usr/bin/env python3
"""Compile compact, deterministic Middle Chinese (MC) source tables for PyHakka.

Reads the aligned MC corpus and the 105-feature innovation catalogue from the
``hakka-cldf`` sibling repository and emits five copyright-clean data files:

* ``mc_positions.tsv``        -- unique MC phonological positions
* ``mc_char_positions.tsv``   -- unique ``(character, MC position)`` pairs
* ``mc_features.json``        -- the 105 MC innovation features + code inventory
* ``mc_dialect_features.tsv`` -- 229 base dialects x 105 features
* ``mc_reflex_priors.tsv``    -- top-5 reflex priors per ``(dialect, slot, key)``

Only factual phonological alignments and the project's own analytic feature
metadata are copied; no dictionary definitions, glosses, or example sentences
are read or written.

Usage::

    python3 scripts/sync_mc_from_cldf.py --src-dir ../hakka-cldf/data/mc --out-dir data/mc
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
# Two non-base Meixian diachronic slices are excluded from dialect-level tables.
EXCLUDED_DIALECTS = frozenset({"meixian-1995", "meixian-2020"})

SLOTS: tuple[str, ...] = ("onset", "onset_coarse", "rhyme", "rhyme_coarse", "tone")
SLOT_ORDER: dict[str, int] = {slot: idx for idx, slot in enumerate(SLOTS)}

POSITION_COLUMNS: tuple[str, ...] = (
    "mc_pos",
    "mc_initial",
    "mc_voicing",
    "mc_she",
    "mc_division",
    "mc_kaihe",
    "mc_tone",
)
DIALECT_FEATURE_COLUMNS: tuple[str, ...] = (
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
)
PRIOR_COLUMNS: tuple[str, ...] = (
    "dialect_slug",
    "slot",
    "mc_key",
    "reflex",
    "count",
    "total",
)
FEATURE_FIELDS: tuple[str, ...] = (
    "feature_id",
    "name",
    "domain",
    "description",
    "mc_condition",
    "target_slot",
)

TOP_N_REFLEXES = 5


def sha256_file(path: Path) -> str:
    """Return the SHA-256 hex digest of *path* (streamed, memory-friendly)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clean(value: str | None) -> str:
    """Strip whitespace and reject TSV-breaking control characters."""
    text = (value or "").strip()
    if "\t" in text or "\n" in text or "\r" in text:
        raise ValueError(f"TSV field contains a tab/newline: {text!r}")
    return text


def _write_tsv(path: Path, header: Iterable[str], rows: Iterable[Iterable[Any]]) -> int:
    """Write *rows* as UTF-8 TSV with a fixed header; return the row count."""
    count = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(list(header))
        for row in rows:
            writer.writerow(list(row))
            count += 1
    return count


def _read_catalog(path: Path) -> list[dict[str, Any]]:
    """Load the 105-feature catalogue, retaining only contract-required fields."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    features = raw.get("features") if isinstance(raw, dict) else raw
    if not isinstance(features, list):
        raise ValueError(f"{path}: expected a 'features' list")
    if len(features) != 105:
        raise ValueError(f"{path}: expected 105 features, got {len(features)}")

    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in features:
        feature_id = str(item.get("id", item.get("feature_id", ""))).strip()
        if not feature_id:
            raise ValueError(f"{path}: feature without id")
        if feature_id in seen:
            raise ValueError(f"{path}: duplicate feature id {feature_id!r}")
        seen.add(feature_id)
        codes: list[dict[str, str]] = []
        for code in item.get("codes") or []:
            if not isinstance(code, dict):
                continue
            code_id = str(code.get("code_id", "")).strip()
            if not code_id:
                continue
            entry = {
                "code_id": code_id,
                "label": str(code.get("label", "")).strip(),
            }
            description = str(code.get("description", "")).strip()
            if description:
                entry["description"] = description
            codes.append(entry)
        record = {
            "feature_id": feature_id,
            "name": _clean(item.get("name")),
            "domain": _clean(item.get("domain")),
            "description": _clean(item.get("description")),
            "mc_condition": _clean(item.get("mc_condition")),
            "target_slot": _clean(item.get("target_slot")),
            "codes": codes,
        }
        out.append(record)
    out.sort(key=lambda item: item["feature_id"])
    return out


def _read_innovations(
    path: Path, base_dialects: set[str], feature_ids: set[str]
) -> tuple[list[tuple[str, ...]], int, int]:
    """Load per-dialect feature states, excluding the two Meixian slices."""
    rows: list[tuple[str, ...]] = []
    seen: set[tuple[str, str]] = set()
    excluded_rows = 0
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        missing = set(DIALECT_FEATURE_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        for record in reader:
            slug = _clean(record["dialect_slug"])
            if slug in EXCLUDED_DIALECTS:
                excluded_rows += 1
                continue
            if slug not in base_dialects:
                raise ValueError(f"{path}: unknown base dialect {slug!r}")
            feature_id = _clean(record["feature_id"])
            if feature_id not in feature_ids:
                raise ValueError(f"{path}: unknown feature id {feature_id!r}")
            key = (slug, feature_id)
            if key in seen:
                raise ValueError(f"{path}: duplicate row for {key}")
            seen.add(key)
            rows.append(
                (
                    slug,
                    feature_id,
                    _clean(record["state_code"]),
                    _clean(record["dominant_reflex"]),
                    str(int(record["support_count"])),
                    str(int(record["total_count"])),
                    _clean(record["dominant_ratio"]),
                    _clean(record["secondary_reflex"]),
                    _clean(record["secondary_ratio"]),
                    _clean(record["entropy_bits"]),
                )
            )
    expected = len(base_dialects) * len(feature_ids)
    if len(rows) != expected:
        raise ValueError(f"{path}: expected {expected} base-dialect feature rows, got {len(rows)}")
    rows.sort(key=lambda row: (row[0], row[1]))
    return rows, len(rows), excluded_rows


def _read_aligned(path: Path) -> tuple[
    dict[str, tuple[str, ...]],
    set[tuple[str, str]],
    dict[str, Counter[tuple[str, str]]],
    set[str],
    int,
]:
    """Stream the aligned corpus once, collecting positions, chars, and priors."""
    positions: dict[str, tuple[str, ...]] = {}
    char_positions: set[tuple[str, str]] = set()
    counters: dict[str, defaultdict[tuple[str, str], Counter[str]]] = {
        slot: defaultdict(Counter) for slot in SLOTS
    }
    base_dialects: set[str] = set()
    rows = 0

    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        required = {
            "dialect_slug",
            "char",
            "clts_broad",
            "onset",
            "tone_class",
            "mc_pos",
            "mc_initial",
            "mc_voicing",
            "mc_she",
            "mc_division",
            "mc_kaihe",
            "mc_tone",
        }
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        for record in reader:
            rows += 1
            slug = _clean(record["dialect_slug"])
            is_base = slug not in EXCLUDED_DIALECTS
            if is_base:
                base_dialects.add(slug)

            mc_pos = _clean(record["mc_pos"])
            attrs = (
                _clean(record["mc_initial"]),
                _clean(record["mc_voicing"]),
                _clean(record["mc_she"]),
                _clean(record["mc_division"]),
                _clean(record["mc_kaihe"]),
                _clean(record["mc_tone"]),
            )
            existing = positions.get(mc_pos)
            if existing is None:
                positions[mc_pos] = attrs
            elif existing != attrs:
                raise ValueError(
                    f"{path}: inconsistent attributes for mc_pos {mc_pos!r}: "
                    f"{existing} != {attrs}"
                )

            char = _clean(record["char"])
            if len(char) != 1:
                raise ValueError(f"{path}: non-single-character entry {char!r}")
            char_positions.add((char, mc_pos))

            if not is_base:
                continue

            broad = _clean(record["clts_broad"]).split()
            onset_segments = _clean(record["onset"]).split()
            if len(onset_segments) > len(broad):
                raise ValueError(f"{path}: onset longer than broad form for {char!r}")
            onset = " ".join(broad[: len(onset_segments)])
            rhyme = " ".join(broad[len(onset_segments) :])
            tone = _clean(record["tone_class"])

            initial, voicing, she, division, kaihe, mc_tone = attrs
            ru = "入" if mc_tone == "入" else "舒"
            counters["onset"][(slug, f"{initial}|{division}|{kaihe}")][onset] += 1
            counters["onset_coarse"][(slug, initial)][onset] += 1
            counters["rhyme"][(slug, f"{she}|{division}|{kaihe}|{ru}")][rhyme] += 1
            counters["rhyme_coarse"][(slug, f"{she}|{ru}")][rhyme] += 1
            counters["tone"][(slug, f"{mc_tone}|{voicing}")][tone] += 1

    if len(base_dialects) != 229:
        raise ValueError(f"{path}: expected 229 base dialects, got {len(base_dialects)}")
    return positions, char_positions, counters, base_dialects, rows


def _prior_rows(
    counters: dict[str, defaultdict[tuple[str, str], Counter[str]]],
) -> tuple[list[tuple[str, str, str, str, int, int]], dict[str, int]]:
    """Flatten counters into deterministic top-N rows with full denominators."""
    rows: list[tuple[str, str, str, str, int, int]] = []
    stats: dict[str, int] = {}
    for slot in SLOTS:
        slot_rows = 0
        for (slug, mc_key), reflex_counts in counters[slot].items():
            total = sum(reflex_counts.values())
            ranked = sorted(reflex_counts.items(), key=lambda item: (-item[1], item[0]))
            for reflex, count in ranked[:TOP_N_REFLEXES]:
                rows.append((slug, slot, mc_key, reflex, count, total))
                slot_rows += 1
        stats[slot] = slot_rows
    rows.sort(
        key=lambda row: (
            row[0],
            SLOT_ORDER[row[1]],
            row[2],
            -row[4],
            row[3],
        )
    )
    return rows, stats


def sync(
    src_dir: Path | None,
    out_dir: Path,
    aligned: Path | None = None,
    innovations: Path | None = None,
    catalog: Path | None = None,
) -> dict[str, Any]:
    """Compile the five MC source files into *out_dir* and return a summary."""
    if src_dir is not None:
        aligned = aligned or src_dir / "mc_aligned_231.tsv.gz"
        innovations = innovations or src_dir / "mc_innovations_231.tsv"
        catalog = catalog or src_dir / "mc_feature_catalog.json"
    if aligned is None or innovations is None or catalog is None:
        raise ValueError("Provide --src-dir or all of --aligned/--innovations/--catalog")
    for path in (aligned, innovations, catalog):
        if not path.exists():
            raise FileNotFoundError(f"MC source file not found: {path}")

    features = _read_catalog(catalog)
    feature_ids = {feature["feature_id"] for feature in features}
    positions, char_positions, counters, base_dialects, aligned_rows = _read_aligned(aligned)
    dialect_rows, kept_rows, excluded_rows = _read_innovations(
        innovations, base_dialects, feature_ids
    )
    priors, prior_stats = _prior_rows(counters)

    out_dir.mkdir(parents=True, exist_ok=True)

    sorted_positions = sorted(positions.items(), key=lambda item: item[0])
    position_rows = [(mc_pos, *attrs) for mc_pos, attrs in sorted_positions]
    _write_tsv(out_dir / "mc_positions.tsv", POSITION_COLUMNS, position_rows)

    _write_tsv(
        out_dir / "mc_char_positions.tsv",
        ("char", "mc_pos"),
        (pair for pair in sorted(char_positions)),
    )

    payload = {
        "schema_version": SCHEMA_VERSION,
        "feature_count": len(features),
        "features": features,
    }
    (out_dir / "mc_features.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )

    _write_tsv(
        out_dir / "mc_dialect_features.tsv",
        DIALECT_FEATURE_COLUMNS,
        dialect_rows,
    )
    _write_tsv(out_dir / "mc_reflex_priors.tsv", PRIOR_COLUMNS, priors)

    files = [
        "mc_positions.tsv",
        "mc_char_positions.tsv",
        "mc_features.json",
        "mc_dialect_features.tsv",
        "mc_reflex_priors.tsv",
    ]
    sizes = {name: (out_dir / name).stat().st_size for name in files}
    summary: dict[str, Any] = {
        "aligned_rows": aligned_rows,
        "positions": len(position_rows),
        "char_positions": len(char_positions),
        "features": len(features),
        "domains": dict(sorted(Counter(f["domain"] for f in features).items())),
        "dialects": len(base_dialects),
        "dialect_feature_rows": kept_rows,
        "excluded_slice_rows": excluded_rows,
        "prior_rows": len(priors),
        "prior_rows_by_slot": prior_stats,
        "files": files,
        "sizes": sizes,
        "sha256": {name: sha256_file(out_dir / name) for name in files},
        "sources": {
            "aligned": {"name": aligned.name, "sha256": sha256_file(aligned)},
            "innovations": {"name": innovations.name, "sha256": sha256_file(innovations)},
            "catalog": {"name": catalog.name, "sha256": sha256_file(catalog)},
        },
    }
    (out_dir / "mc_sync_manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return summary


def _default_source_dir(root: Path) -> Path:
    candidates = [
        root.parent / "hakka-cldf" / "data" / "mc",
        root.parents[2] / "hakka-cldf" / "data" / "mc",
    ]
    for candidate in candidates:
        if (candidate / "mc_aligned_231.tsv.gz").exists():
            return candidate
    return candidates[0]


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Compile compact Middle Chinese source tables for PyHakka."
    )
    parser.add_argument("--src-dir", type=Path, default=None, help="hakka-cldf/data/mc")
    parser.add_argument("--aligned", type=Path, default=None, help="mc_aligned_231.tsv.gz")
    parser.add_argument("--innovations", type=Path, default=None, help="mc_innovations_231.tsv")
    parser.add_argument("--catalog", type=Path, default=None, help="mc_feature_catalog.json")
    parser.add_argument("--out-dir", type=Path, default=root / "data" / "mc")
    args = parser.parse_args(argv)

    src_dir = args.src_dir if args.src_dir is not None else _default_source_dir(root)
    try:
        summary = sync(src_dir, args.out_dir, args.aligned, args.innovations, args.catalog)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps({k: v for k, v in summary.items() if k != "sha256"}, ensure_ascii=False,
                     indent=2))
    total = sum(summary["sizes"].values())
    print(f"Total MC source size: {total / (1024 * 1024):.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
