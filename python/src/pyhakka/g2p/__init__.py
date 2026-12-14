"""Multi-dialect, four-stage sentence-level grapheme-to-phoneme (G2P).

The public surface mirrors the frozen WP2 contract:

- :data:`PROVENANCE_VALUES`
- :class:`G2PToken`, :class:`G2PResult`, :class:`G2PConverter`
- :func:`g2p`, :func:`g2p_text`
"""

from __future__ import annotations

from pyhakka.g2p.engine import (
    PROVENANCE_VALUES,
    G2PConverter,
    G2PResult,
    G2PToken,
    g2p,
    g2p_text,
)

__all__ = [
    "PROVENANCE_VALUES",
    "G2PConverter",
    "G2PResult",
    "G2PToken",
    "g2p",
    "g2p_text",
]
