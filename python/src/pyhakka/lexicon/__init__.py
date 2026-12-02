"""Lexicon query module for Hakka characters, words, and cross-dialect comparison."""

from pyhakka._db import get_db_path, get_manifest
from pyhakka.lexicon.query import (
    CharReading,
    WordReading,
    compare_dialects,
    lookup_char,
    lookup_word,
    search_by_pron,
)

__all__ = [
    "CharReading",
    "WordReading",
    "compare_dialects",
    "get_db_path",
    "get_manifest",
    "lookup_char",
    "lookup_word",
    "search_by_pron",
]
