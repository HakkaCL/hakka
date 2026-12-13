"""Syllable validation and phonological constraint checking."""

from __future__ import annotations

from dataclasses import dataclass

from pyhakka.dialects import DEFAULT_DIALECT, get_dialect
from pyhakka.phon.parser import parse_syllable
from pyhakka.phon.syllable import HPP_ONSET_SET, SYLLABIC_CONSONANTS, Syllable


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    syllable: Syllable | None
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def validate_syllable(
    text: str,
    scheme: str = "hpp",
    dialect: str | None = DEFAULT_DIALECT,
) -> ValidationResult:
    """Validate whether `text` is a well-formed Hakka syllable in `scheme` / `dialect`."""
    errors: list[str] = []
    warnings: list[str] = []
    try:
        syl = parse_syllable(text, scheme=scheme, dialect=dialect or DEFAULT_DIALECT)
    except ValueError as exc:
        return ValidationResult(valid=False, syllable=None, errors=(str(exc),))

    if syl.onset and syl.onset not in HPP_ONSET_SET:
        errors.append(f"Unknown onset {syl.onset!r}")

    if not syl.nucleus:
        errors.append("Missing vowel nucleus")
    elif syl.nucleus not in SYLLABIC_CONSONANTS and syl.nucleus not in {
        "a",
        "e",
        "ee",
        "ae",
        "i",
        "ii",
        "o",
        "oo",
        "u",
        "y",
        "oe",
        "er",
    }:
        errors.append(f"Non-canonical nucleus {syl.nucleus!r}")

    # Checked tone / coda consistency check (入聲韻尾與入聲調一致性)
    base_tone, _, sandhi_target = syl.tone.partition("*")
    if base_tone:
        if syl.is_checked and base_tone not in ("7", "8", "0"):
            warnings.append(
                f"Checked coda -{syl.coda} paired with non-checked tone class {base_tone}"
            )
        elif not syl.is_checked and base_tone in ("7", "8"):
            # Note: Changting/some varieties have lost stop codas, so warn rather than error
            warnings.append(
                f"Open/nasal rime {syl.final!r} paired with checked tone class {base_tone}"
            )

    if dialect:
        dinfo = get_dialect(dialect)
        if dinfo.tones:
            for t_part in (base_tone, sandhi_target):
                if t_part and t_part != "0" and t_part not in dinfo.tones:
                    warnings.append(
                        f"Tone class {t_part!r} is not in {dinfo.slug}'s tone inventory "
                        f"({sorted(dinfo.tones.keys())})"
                    )

    return ValidationResult(
        valid=len(errors) == 0,
        syllable=syl,
        errors=tuple(errors),
        warnings=tuple(warnings),
    )
