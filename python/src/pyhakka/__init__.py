"""PyHakka — Computational linguistics and dialectology toolkit for Hakka Chinese.

Default variety: Standard Huiyang Hakka (``huiyang``).
Default romanization: Hakka Pinyin System Extended (HPS-Ext, ``hps_ext``).
"""

from __future__ import annotations

from pyhakka.dialects import (
    DEFAULT_DIALECT,
    DEFAULT_SCHEME,
    DialectInfo,
    ToneSpec,
    get_dialect,
    list_dialects,
)
from pyhakka.lexicon import (
    CharReading,
    WordReading,
    compare_dialects,
    get_manifest,
    lookup_char,
    lookup_word,
    search_by_pron,
)
from pyhakka.phon import (
    CANONICAL_SCHEMES,
    Syllable,
    ValidationResult,
    convert,
    format_syllable,
    parse_syllable,
    parse_syllables,
    validate_syllable,
)
from pyhakka.sandhi import (
    SandhiChange,
    SandhiResult,
    apply_sandhi,
    list_sandhi_dialects,
)

__version__ = "0.1.0"

__all__ = [
    "CANONICAL_SCHEMES",
    "DEFAULT_DIALECT",
    "DEFAULT_SCHEME",
    "CharReading",
    "DialectInfo",
    "SandhiChange",
    "SandhiResult",
    "Syllable",
    "ToneSpec",
    "ValidationResult",
    "WordReading",
    "__version__",
    "apply_sandhi",
    "compare_dialects",
    "convert",
    "format_syllable",
    "get_dialect",
    "get_manifest",
    "list_dialects",
    "list_sandhi_dialects",
    "lookup_char",
    "lookup_word",
    "parse_syllable",
    "parse_syllables",
    "search_by_pron",
    "validate_syllable",
]
