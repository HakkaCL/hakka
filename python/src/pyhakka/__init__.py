"""PyHakka — Computational linguistics and dialectology toolkit for Hakka Chinese.

Default variety: Standard Huiyang Hakka (``huiyang``).
Default romanization: Hakka Pinyin Plus (H++, ``hpp``).
"""

from __future__ import annotations

from pyhakka.dialectometry import (
    DialectDistance,
    SurprisalScore,
    cladistic_distance,
    distance_matrix,
    nearest_dialects,
    normalize_ipa_to_broad,
    phonetic_distance,
    segment_distance,
    surprisal_score,
    syllable_distance,
)
from pyhakka.dialects import (
    DEFAULT_DIALECT,
    DEFAULT_SCHEME,
    DialectInfo,
    ToneSpec,
    get_dialect,
    list_dialects,
)
from pyhakka.g2p import (
    PROVENANCE_VALUES,
    G2PConverter,
    G2PResult,
    G2PToken,
    g2p,
    g2p_text,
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
from pyhakka.mc import (
    MCFeatureInfo,
    MCFeatureValue,
    MCPosition,
    MCPrediction,
    MCReflexSummary,
    compare_mc_feature,
    get_dialect_features,
    list_mc_features,
    lookup_mc,
    predict_mc_reflex,
    query_mc_chars,
    query_mc_reflexes,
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

__version__ = "0.3.1"

__all__ = [
    "CANONICAL_SCHEMES",
    "DEFAULT_DIALECT",
    "DEFAULT_SCHEME",
    "PROVENANCE_VALUES",
    "CharReading",
    "DialectDistance",
    "DialectInfo",
    "G2PConverter",
    "G2PResult",
    "G2PToken",
    "MCFeatureInfo",
    "MCFeatureValue",
    "MCPosition",
    "MCPrediction",
    "MCReflexSummary",
    "SandhiChange",
    "SandhiResult",
    "SurprisalScore",
    "Syllable",
    "ToneSpec",
    "ValidationResult",
    "WordReading",
    "__version__",
    "apply_sandhi",
    "cladistic_distance",
    "compare_dialects",
    "compare_mc_feature",
    "convert",
    "distance_matrix",
    "format_syllable",
    "g2p",
    "g2p_text",
    "get_dialect",
    "get_dialect_features",
    "get_manifest",
    "list_dialects",
    "list_mc_features",
    "list_sandhi_dialects",
    "lookup_char",
    "lookup_mc",
    "lookup_word",
    "nearest_dialects",
    "normalize_ipa_to_broad",
    "parse_syllable",
    "parse_syllables",
    "phonetic_distance",
    "predict_mc_reflex",
    "query_mc_chars",
    "query_mc_reflexes",
    "search_by_pron",
    "segment_distance",
    "surprisal_score",
    "syllable_distance",
    "validate_syllable",
]
