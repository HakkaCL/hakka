"""Dialectometry for PyHakka: CLTS phonetics, MC cladistics and surprisal.

The package is 100% pure Python standard library.  It never imports
``pyclts``, ``numpy``, ``pandas``, ``scipy`` or ``yaml`` at runtime; the CLTS
feature table is embedded in :mod:`pyhakka.dialectometry.clts_features`.
"""

from __future__ import annotations

from pyhakka.dialectometry.clts_features import (
    SEGMENTS,
    normalize_ipa_to_broad,
    segment_distance,
    syllable_distance,
)
from pyhakka.dialectometry.metrics import (
    DialectDistance,
    SurprisalScore,
    cladistic_distance,
    distance_matrix,
    nearest_dialects,
    phonetic_distance,
    surprisal_score,
)

__all__ = [
    "SEGMENTS",
    "DialectDistance",
    "SurprisalScore",
    "cladistic_distance",
    "distance_matrix",
    "nearest_dialects",
    "normalize_ipa_to_broad",
    "phonetic_distance",
    "segment_distance",
    "surprisal_score",
    "syllable_distance",
]
