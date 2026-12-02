"""Phonology module: canonical Syllable IR, multi-scheme parsing, conversion, and validation."""

from pyhakka.phon.converter import convert, format_syllable
from pyhakka.phon.parser import parse_syllable, parse_syllables
from pyhakka.phon.schemes import (
    CANONICAL_SCHEMES,
    DialectPhonProfile,
    get_phon_profile,
    normalize_scheme,
)
from pyhakka.phon.syllable import Syllable
from pyhakka.phon.validate import ValidationResult, validate_syllable

__all__ = [
    "CANONICAL_SCHEMES",
    "DialectPhonProfile",
    "Syllable",
    "ValidationResult",
    "convert",
    "format_syllable",
    "get_phon_profile",
    "normalize_scheme",
    "parse_syllable",
    "parse_syllables",
    "validate_syllable",
]
