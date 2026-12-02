"""Tone sandhi and progressive assimilation module."""

from pyhakka.sandhi.rules import (
    SUPPORTED_SANDHI,
    SandhiChange,
    SandhiResult,
    apply_sandhi,
    list_sandhi_dialects,
)

__all__ = [
    "SUPPORTED_SANDHI",
    "SandhiChange",
    "SandhiResult",
    "apply_sandhi",
    "list_sandhi_dialects",
]
