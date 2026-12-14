"""Middle Chinese (MC) extension: positions, 105 features, reflex priors, prediction.

The public surface mirrors Section 2 of the PyHakka v0.3.0 WP2 contract::

    from pyhakka.mc import lookup_mc, predict_mc_reflex

    positions = lookup_mc("見")
    prediction = predict_mc_reflex("見", dialect="meixian")

All runtime code here is pure Python standard library.
"""

from __future__ import annotations

from pyhakka.mc.query import (
    MC_DOMAINS,
    MC_SLOTS,
    MC_TABLES,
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

__all__ = [
    "MC_DOMAINS",
    "MC_SLOTS",
    "MC_TABLES",
    "MCFeatureInfo",
    "MCFeatureValue",
    "MCPosition",
    "MCPrediction",
    "MCReflexSummary",
    "compare_mc_feature",
    "get_dialect_features",
    "list_mc_features",
    "lookup_mc",
    "predict_mc_reflex",
    "query_mc_chars",
    "query_mc_reflexes",
]
