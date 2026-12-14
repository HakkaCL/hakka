"""Pure-stdlib CLTS 4.0.2 distinctive features for Hakka IPA.

This module is deliberately self-contained: it embeds the feature table that was
exported once from CLTS 4.0.2 (BIPA catalogue) and never imports ``pyclts``,
``numpy`` or any other third-party package at runtime.

Field order of :data:`SEGMENTS` tuples
--------------------------------------
``(type, place, manner, voicing, aspiration, height, backness, rounding, nasalization)``

* ``type`` is ``"consonant"`` or ``"vowel"``;
* ``place``/``manner`` are CLTS strings (``None`` for vowels).  Manner carries
  the CLTS airstream distinction (``sibilant-*``, ``lateral-*``); labialised
  consonants fold ``ʷ`` into the place label (``velar+labialized``) so the
  secondary articulation is not lost;
* ``voicing``, ``aspiration``, ``rounding`` and ``nasalization`` are floats in
  ``{0.0, 1.0}``;
* ``height``/``backness`` are the continuous Gower codes used by the WP4 E1
  pipeline (``None`` for consonants).

The broad transcription rules follow ``clts_mapping_spec.yaml`` and the
anti-artefact normalisation used in ``run_e1_phylo_she.py``.  The static table
contains every BIPA/broad segment type attested in Hakka-CLDF plus a set of
common IPA segments, so the parser never needs an external phonetic database.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import NamedTuple


class SegmentFeatures(NamedTuple):
    """Distinctive features of one broad phonetic segment."""

    type: str
    place: str | None
    manner: str | None
    voicing: float
    aspiration: float
    height: float | None
    backness: float | None
    rounding: float
    nasalization: float

# BEGIN GENERATED SEGMENTS
# Source: CLTS 4.0.2 BIPA catalogue; 249 feature entries.
SEGMENTS: dict[str, SegmentFeatures] = {
    'a': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    'aˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    'aː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    'ã': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    'b': SegmentFeatures('consonant', 'bilabial', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'c': SegmentFeatures('consonant', 'palatal', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'cʰ': SegmentFeatures('consonant', 'palatal', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'ç': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'd': SegmentFeatures('consonant', 'alveolar', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'dz': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-affricate',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'dʑ': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-affricate',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'dʒ': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-affricate',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'e': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'eˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'eː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'ẽ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 1.0),
    'e̞': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'ẽ̞': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 1.0),
    'e̯': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'f': SegmentFeatures(
        'consonant',
        'labio-dental',
        'fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'fʷ': SegmentFeatures(
        'consonant',
        'labio-dental+labialized',
        'fricative',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'g': SegmentFeatures('consonant', 'velar', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'h': SegmentFeatures('consonant', 'glottal', 'fricative', 0.0, 0.0, None, None, 0.0, 0.0),
    'hʷ': SegmentFeatures(
        'consonant',
        'glottal+labialized',
        'fricative',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'i': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    'iˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    'iː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    'ĩ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0),
    'j': SegmentFeatures(
        'consonant',
        'palatal',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'k': SegmentFeatures('consonant', 'velar', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'kh': SegmentFeatures('consonant', 'velar', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'kʰ': SegmentFeatures('consonant', 'velar', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'kʰʷ': SegmentFeatures(
        'consonant',
        'velar+labialized',
        'stop',
        0.0,
        1.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'kʷ': SegmentFeatures(
        'consonant',
        'velar+labialized',
        'stop',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'k̚': SegmentFeatures('consonant', 'velar', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'l': SegmentFeatures(
        'consonant',
        'alveolar',
        'lateral-approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'lʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'lateral-approximant',
        1.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'l̩': SegmentFeatures(
        'consonant',
        'alveolar',
        'lateral-approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'm': SegmentFeatures('consonant', 'bilabial', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'mʷ': SegmentFeatures(
        'consonant',
        'bilabial+labialized',
        'nasal',
        1.0,
        0.0,
        None,
        None,
        1.0,
        1.0,
    ),
    'm̍': SegmentFeatures('consonant', 'bilabial', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'm̥': SegmentFeatures('consonant', 'bilabial', 'nasal', 0.0, 0.0, None, None, 0.0, 1.0),
    'm̩': SegmentFeatures('consonant', 'bilabial', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'n': SegmentFeatures('consonant', 'alveolar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ng': SegmentFeatures('consonant', 'velar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'nʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'nasal',
        1.0,
        0.0,
        None,
        None,
        1.0,
        1.0,
    ),
    'n̍': SegmentFeatures('consonant', 'alveolar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'n̥': SegmentFeatures('consonant', 'alveolar', 'nasal', 0.0, 0.0, None, None, 0.0, 1.0),
    'n̩': SegmentFeatures('consonant', 'alveolar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'o': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 1.0, 0.0),
    'oˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 1.0, 0.0),
    'oː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 1.0, 0.0),
    'õ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 1.0, 1.0),
    'p': SegmentFeatures('consonant', 'bilabial', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'pf': SegmentFeatures(
        'consonant',
        'labio-dental',
        'affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'pfʰ': SegmentFeatures(
        'consonant',
        'labio-dental',
        'affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ph': SegmentFeatures('consonant', 'bilabial', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'pʰ': SegmentFeatures('consonant', 'bilabial', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'pʰʷ': SegmentFeatures(
        'consonant',
        'bilabial+labialized',
        'stop',
        0.0,
        1.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'pʷ': SegmentFeatures(
        'consonant',
        'bilabial+labialized',
        'stop',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'p̚': SegmentFeatures('consonant', 'bilabial', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'q': SegmentFeatures('consonant', 'uvular', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'qʰ': SegmentFeatures('consonant', 'uvular', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'r': SegmentFeatures('consonant', 'alveolar', 'trill', 1.0, 0.0, None, None, 0.0, 0.0),
    'r̩': SegmentFeatures('consonant', 'alveolar', 'trill', 1.0, 0.0, None, None, 0.0, 0.0),
    's': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'sʰ': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-fricative',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'sʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    't': SegmentFeatures('consonant', 'alveolar', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'th': SegmentFeatures('consonant', 'alveolar', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'ts': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tsh': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tsʰ': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tsʰʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'tsʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'tç': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tçh': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tɕ': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tɕʰ': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʂ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʂʰ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʃ': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʃh': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʃʰ': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'tʰ': SegmentFeatures('consonant', 'alveolar', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'tʰʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'stop',
        0.0,
        1.0,
        None,
        None,
        1.0,
        0.0,
    ),
    'tʷ': SegmentFeatures(
        'consonant',
        'alveolar+labialized',
        'stop',
        0.0,
        0.0,
        None,
        None,
        1.0,
        0.0,
    ),
    't̚': SegmentFeatures('consonant', 'alveolar', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'u': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0),
    'uˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0),
    'uː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0),
    'ũ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
    'v': SegmentFeatures(
        'consonant',
        'labio-dental',
        'fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'vʰ': SegmentFeatures(
        'consonant',
        'labio-dental',
        'fricative',
        1.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'v̩': SegmentFeatures(
        'consonant',
        'labio-dental',
        'fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'w': SegmentFeatures(
        'consonant',
        'labio-velar',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'x': SegmentFeatures('consonant', 'glottal', 'fricative', 0.0, 0.0, None, None, 0.0, 0.0),
    'y': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0),
    'yˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0),
    'yː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0),
    'ỹ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 1.0),
    'y̜': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0),
    'z': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'z̩': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ã': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
    'æ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.0, 0.0, 0.0),
    'æˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.0, 0.0, 0.0),
    'æː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.0, 0.0, 0.0),
    'æ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.0, 0.0, 1.0),
    'ç': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ð': SegmentFeatures('consonant', 'dental', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'õ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 1.0, 1.0),
    'ø': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 1.0, 0.0),
    'øˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 1.0, 0.0),
    'øː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 1.0, 0.0),
    'ø̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 1.0, 1.0),
    'ħ': SegmentFeatures(
        'consonant',
        'pharyngeal',
        'fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ĩ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0),
    'ŋ': SegmentFeatures('consonant', 'velar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ŋʷ': SegmentFeatures(
        'consonant',
        'velar+labialized',
        'nasal',
        1.0,
        0.0,
        None,
        None,
        1.0,
        1.0,
    ),
    'ŋ̍': SegmentFeatures('consonant', 'velar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ŋ̥': SegmentFeatures('consonant', 'velar', 'nasal', 0.0, 0.0, None, None, 0.0, 1.0),
    'ŋ̩': SegmentFeatures('consonant', 'velar', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'œ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 1.0, 0.0),
    'œˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 1.0, 0.0),
    'œː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 1.0, 0.0),
    'œ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 1.0, 1.0),
    'ũ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
    'ȵ': SegmentFeatures('consonant', 'palatal', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ȵ̍': SegmentFeatures('consonant', 'palatal', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ȶ': SegmentFeatures('consonant', 'palatal', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'ȶʰ': SegmentFeatures('consonant', 'palatal', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'ɐ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.5, 0.0, 0.0),
    'ɐˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.5, 0.0, 0.0),
    'ɐː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.5, 0.0, 0.0),
    'ɐ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.25, 0.5, 0.0, 1.0),
    'ɑ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    'ɑˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    'ɑː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    'ɑ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0),
    'ɑ̟': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    'ɒ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0),
    'ɒˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0),
    'ɒː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0),
    'ɒ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0),
    'ɓ': SegmentFeatures('consonant', 'bilabial', 'implosive', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɔ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0),
    'ɔˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0),
    'ɔː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 1.0, 1.0, 0.0),
    'ɔ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 1.0, 1.0, 1.0),
    'ɕ': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɖʐ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-affricate',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɗ': SegmentFeatures('consonant', 'dental', 'implosive', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɘ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 0.0, 0.0),
    'ə': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'əˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'əː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ə˞': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ə̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 1.0),
    'ɚ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ɛ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0),
    'ɛˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0),
    'ɛː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0),
    'ɛ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.0, 0.0, 1.0),
    'ɜ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ɜˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ɜ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 1.0),
    'ɝ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 0.0, 0.0),
    'ɞ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 0.5, 1.0, 0.0),
    'ɟ': SegmentFeatures('consonant', 'palatal', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɠ': SegmentFeatures('consonant', 'velar', 'implosive', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɡ': SegmentFeatures('consonant', 'velar', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɢ': SegmentFeatures('consonant', 'uvular', 'stop', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɣ': SegmentFeatures('consonant', 'velar', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɤ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 0.0, 0.0),
    'ɤˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 0.0, 0.0),
    'ɤː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 0.0, 0.0),
    'ɤ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 1.0, 0.0, 1.0),
    'ɥ': SegmentFeatures(
        'consonant',
        'labio-palatal',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɦ': SegmentFeatures('consonant', 'glottal', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɨ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 0.0, 0.0),
    'ɨˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 0.0, 0.0),
    'ɨː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 0.0, 0.0),
    'ɨ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 0.0, 1.0),
    'ɪ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.1, 0.0, 0.0),
    'ɪˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.1, 0.0, 0.0),
    'ɪː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.1, 0.0, 0.0),
    'ɪ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.1, 0.0, 1.0),
    'ɬ': SegmentFeatures(
        'consonant',
        'alveolar',
        'lateral-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɭ': SegmentFeatures(
        'consonant',
        'retroflex',
        'lateral-approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɮ': SegmentFeatures(
        'consonant',
        'alveolar',
        'lateral-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɯ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0),
    'ɯˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0),
    'ɯː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0),
    'ɯ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 0.0, 1.0),
    'ɰ': SegmentFeatures('consonant', 'velar', 'approximant', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɱ': SegmentFeatures('consonant', 'labio-dental', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ɲ': SegmentFeatures('consonant', 'palatal', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ɲ̍': SegmentFeatures('consonant', 'palatal', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ɳ': SegmentFeatures('consonant', 'retroflex', 'nasal', 1.0, 0.0, None, None, 0.0, 1.0),
    'ɵ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 1.0, 0.0),
    'ɵˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 1.0, 0.0),
    'ɵː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 1.0, 0.0),
    'ɵˑ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 1.0, 0.0),
    'ɵ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.5, 1.0, 1.0),
    'ɶ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    'ɸ': SegmentFeatures('consonant', 'bilabial', 'fricative', 0.0, 0.0, None, None, 0.0, 0.0),
    'ɹ': SegmentFeatures(
        'consonant',
        'alveolar',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɹʰ': SegmentFeatures(
        'consonant',
        'alveolar',
        'approximant',
        1.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɻ': SegmentFeatures(
        'consonant',
        'retroflex',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ɾ': SegmentFeatures('consonant', 'alveolar', 'tap', 1.0, 0.0, None, None, 0.0, 0.0),
    'ɿ': SegmentFeatures(
        'consonant',
        'alveolar',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʁ': SegmentFeatures('consonant', 'uvular', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'ʂ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʃ': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-fricative',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʅ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʈ': SegmentFeatures('consonant', 'retroflex', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'ʈʂ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-affricate',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʈʂʰ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-affricate',
        0.0,
        1.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʉ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 1.0, 0.0),
    'ʉˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 1.0, 0.0),
    'ʉː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 1.0, 0.0),
    'ʉ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 1.0, 1.0),
    'ʊ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.9, 1.0, 0.0),
    'ʊˀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.9, 1.0, 0.0),
    'ʊː': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.9, 1.0, 0.0),
    'ʊ̃': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.9, 1.0, 1.0),
    'ʋ': SegmentFeatures(
        'consonant',
        'labio-dental',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʋ̩': SegmentFeatures(
        'consonant',
        'labio-dental',
        'approximant',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʌ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0),
    'ʍ': SegmentFeatures(
        'consonant',
        'labio-velar',
        'approximant',
        0.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʏ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.9, 0.1, 1.0, 0.0),
    'ʐ': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʐ̩': SegmentFeatures(
        'consonant',
        'retroflex',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʑ': SegmentFeatures(
        'consonant',
        'alveolo-palatal',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʒ': SegmentFeatures(
        'consonant',
        'post-alveolar',
        'sibilant-fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʔ': SegmentFeatures('consonant', 'glottal', 'stop', 0.0, 0.0, None, None, 0.0, 0.0),
    'ʕ': SegmentFeatures(
        'consonant',
        'pharyngeal',
        'fricative',
        1.0,
        0.0,
        None,
        None,
        0.0,
        0.0,
    ),
    'ʝ': SegmentFeatures('consonant', 'palatal', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'ʮ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0),
    'ʯ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.5, 1.0, 0.0),
    'ʰʔ': SegmentFeatures('consonant', 'glottal', 'stop', 0.0, 1.0, None, None, 0.0, 0.0),
    'β': SegmentFeatures('consonant', 'bilabial', 'fricative', 1.0, 0.0, None, None, 0.0, 0.0),
    'θ': SegmentFeatures('consonant', 'dental', 'fricative', 0.0, 0.0, None, None, 0.0, 0.0),
    'χ': SegmentFeatures('consonant', 'uvular', 'fricative', 0.0, 0.0, None, None, 0.0, 0.0),
    'ᴀ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    'ᴇ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 0.0),
    'ẽ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 0.75, 0.0, 0.0, 1.0),
    'ỹ': SegmentFeatures('vowel', None, None, 0.0, 0.0, 1.0, 0.0, 1.0, 1.0),
}
# END GENERATED SEGMENTS

# Gower weights.  The consonant weights follow WP4 E1 (place/manner/voicing/
# aspiration/nasal) with a small rounding component so that labialised
# segments such as kʷ are not identical to their plain counterparts.
W_CONSONANT: dict[int, float] = {
    1: 0.30,  # place
    2: 0.30,  # manner
    3: 0.15,  # voicing
    4: 0.15,  # aspiration
    8: 0.10,  # nasalisation
}
W_VOWEL: dict[int, float] = {
    5: 0.40,  # height
    6: 0.30,  # backness
    7: 0.15,  # rounding
    8: 0.15,  # nasalisation
}
SLOT_WEIGHTS: tuple[float, float, float, float] = (1.0, 0.6, 1.0, 0.8)
DEFAULT_GAP_PENALTY = 0.55

# Height/backness codes from run_e1_phylo_she.py (WP4), used only when the
# static table is regenerated from CLTS.
_HEIGHT_CODE: dict[str, float] = {
    "open": 0.0,
    "near-open": 0.25,
    "open-mid": 0.5,
    "mid": 0.5,
    "close-mid": 0.75,
    "near-close": 0.9,
    "close": 1.0,
}
_BACK_CODE: dict[str, float] = {
    "front": 0.0,
    "near-front": 0.1,
    "central": 0.5,
    "near-back": 0.9,
    "back": 1.0,
}

# Ordered longest-first replacements.  Applied after NFD decomposition so that
# precomposed and decomposed inputs behave identically.
_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("c\u0327", "ɕ"),
    ("t͡s", "ts"),
    ("t͡ɕ", "tɕ"),
    ("t͡ʃ", "tʃ"),
    ("t͡ʂ", "ʈʂ"),
    ("d͡z", "dz"),
    ("d͡ʑ", "dʑ"),
    ("d͡ʒ", "dʒ"),
    ("d͡ʐ", "ɖʐ"),
    ("pᶠʰ", "pfʰ"),
    ("pᶠ", "pf"),
    ("tçh", "tɕʰ"),
    ("tç", "tɕ"),
    ("tɕh", "tɕʰ"),
    ("tʃh", "tʃʰ"),
    ("tʂh", "ʈʂʰ"),
    ("tʂʰ", "ʈʂʰ"),
    ("tʂ", "ʈʂ"),
    ("tsh", "tsʰ"),
    ("ph", "pʰ"),
    ("th", "tʰ"),
    ("kh", "kʰ"),
    ("ȵ̍", "ɲ̍"),
    ("ȵ", "ɲ"),
    ("ȶʰ", "cʰ"),
    ("ȶ", "c"),
    ("ɿ", "z̩"),
    ("ʅ", "ʐ̩"),
    ("m̍", "m̩"),
    ("n̍", "n̩"),
    ("ŋ̩", "ŋ̍"),
    ("ɑ̟", "a"),
    ("e̞", "e"),
    ("p̚", "p"),
    ("t̚", "t"),
    ("k̚", "k"),
    ("ᴀ", "a"),
    ("ᴇ", "e"),
    ("ng", "ŋ"),
    ("g", "ɡ"),
    ("x", "h"),
    ("ᵘ", "ʷ"),
    (":", "ː"),
    ("\u02d1", "ː"),
    ("\u0304", "\u0303"),
    ("\u2006", ""),
    ("?", ""),
    ("(", ""),
    (")", ""),
)

_TONE_RE = re.compile(r"(?P<tone>[0-9]+[a-z]?|[˥˦˧˨˩]+)$")
_SYLLABIC_MARKS = ("\u0329", "\u030d")
_MEDIAL_SEGMENTS = frozenset({"i", "u", "y"})
_VOWEL_CHARS = frozenset("aeiouyæøœɐɑɒɛɔəɘɜɞɤɨɪɯʊʉʌʏɵɶʮʯ")


def _build_key_index() -> dict[str, tuple[str, ...]]:
    index: dict[str, list[str]] = {}
    for key in sorted(SEGMENTS, key=lambda item: (-len(item), item)):
        index.setdefault(key[0], []).append(key)
    return {initial: tuple(keys) for initial, keys in index.items()}


_KEYS_BY_INITIAL: dict[str, tuple[str, ...]] = _build_key_index()


def _normalize_text(text: str) -> str:
    """Apply deterministic broad-transcription replacements to one syllable."""
    normalized = unicodedata.normalize("NFD", text)
    for old, new in _REPLACEMENTS:
        if old in normalized:
            normalized = normalized.replace(old, new)
    return unicodedata.normalize("NFC", normalized)


def _primary_syllable(ipa: str) -> str:
    """Return the first syllable of a (possibly multi-syllable) reading.

    Both contiguous IPA (``tʰien1``) and CLDF-style space-separated segments
    (``tʰ i e n 1``) are accepted.  For genuinely multi-syllable readings such
    as ``pun1 ki2`` only the first syllable is used by the 4-slot metrics.
    """
    text = ipa.strip()
    if not text:
        return ""
    for separator in ("~", ",", ";", "/", "-"):
        text = text.replace(separator, " ")
    parts = text.split()
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    for index, part in enumerate(parts):
        if _TONE_RE.search(part):
            return "".join(parts[: index + 1])
    return "".join(parts)


def _split_tone(text: str) -> tuple[str, str]:
    match = _TONE_RE.search(text)
    if match is None:
        return "", text
    return match.group("tone"), text[: match.start()]


def _segment(text: str) -> list[str]:
    """Greedy longest-match segmentation against the embedded CLTS table."""
    segments: list[str] = []
    position = 0
    length = len(text)
    while position < length:
        match: str | None = None
        for candidate in _KEYS_BY_INITIAL.get(text[position], ()):
            if text.startswith(candidate, position):
                match = candidate
                break
        if match is not None:
            segments.append(match)
            position += len(match)
            continue
        character = text[position]
        position += 1
        if unicodedata.combining(character):
            continue
        segments.append(character)
    return segments


def _features_for(segment: str) -> SegmentFeatures | None:
    features = SEGMENTS.get(segment)
    if features is not None:
        return features
    canonical = _normalize_text(segment)
    return SEGMENTS.get(canonical)


def _type_of(segment: str) -> str:
    features = _features_for(segment)
    if features is not None:
        return features[0]
    return "vowel" if segment[:1] in _VOWEL_CHARS else "consonant"


def _height_of(segment: str) -> float | None:
    features = _features_for(segment)
    return None if features is None else features[5]


def _is_syllabic(segment: str) -> bool:
    return any(mark in segment for mark in _SYLLABIC_MARKS)


def _assign_slots(segments: list[str]) -> tuple[str, str, str, str]:
    if not segments:
        return "", "", "", ""

    nucleus_positions = [
        index
        for index, item in enumerate(segments)
        if _type_of(item) == "vowel" or _is_syllabic(item)
    ]
    if nucleus_positions:
        first = nucleus_positions[0]
        onset = "".join(segments[:first])
        if (
            segments[first] in _MEDIAL_SEGMENTS
            and len(nucleus_positions) >= 2
            and nucleus_positions[1] == first + 1
            and _type_of(segments[nucleus_positions[1]]) == "vowel"
        ):
            nucleus_index = nucleus_positions[1]
            return (
                onset,
                segments[first],
                segments[nucleus_index],
                "".join(segments[nucleus_index + 1 :]),
            )
        return onset, "", segments[first], "".join(segments[first + 1 :])

    # A handful of CLDF readings write a syllabic obstruent or a bare coda
    # without the explicit syllabicity diacritic.  Treat the final segment as
    # the nucleus so that these rows still decompose deterministically.
    return "".join(segments[:-1]), "", segments[-1], ""


@lru_cache(maxsize=65536)
def normalize_ipa_to_broad(ipa: str) -> tuple[str, str, str, str, str]:
    """Decompose one IPA syllable into ``(onset, medial, nucleus, coda, tone)``.

    The result is deterministic, tone is returned separately and never enters
    the segmental slots.  Character-style artefacts covered by
    ``clts_mapping_spec.yaml`` (``tsh``, ``x``, ``ȵ``, ``ɿ``, ``ʅ``, ``ᴀ``,
    ``ᴇ``, unreleased stops, syllabic nasals, tie bars, ...) are neutralised
    before segmentation.
    """
    text = _normalize_text(_primary_syllable(ipa))
    tone, body = _split_tone(text)
    onset, medial, nucleus, coda = _assign_slots(_segment(body))
    return onset, medial, nucleus, coda, tone


@lru_cache(maxsize=65536)
def segment_distance(seg_a: str, seg_b: str) -> float:
    """Gower-normalised CLTS distinctive-feature distance in ``[0.0, 1.0]``.

    Exact matches and canonical equivalents (e.g. ``tsh``/``tsʰ``) are ``0.0``;
    a consonant-vowel natural-class mismatch is exactly ``1.0``.
    """
    if seg_a == seg_b:
        return 0.0
    features_a = _features_for(seg_a)
    features_b = _features_for(seg_b)
    if features_a is None or features_b is None:
        return 1.0
    if features_a[0] != features_b[0]:
        return 1.0

    weights = W_VOWEL if features_a[0] == "vowel" else W_CONSONANT
    numerator = 0.0
    denominator = 0.0
    for index, weight in weights.items():
        value_a = features_a[index]
        value_b = features_b[index]
        if value_a is None or value_b is None:
            continue
        if isinstance(value_a, str):
            numerator += weight * (value_a != value_b)
        else:
            numerator += weight * abs(value_a - value_b)
        denominator += weight
    if denominator == 0.0:
        return 0.0
    return min(1.0, max(0.0, numerator / denominator))


@lru_cache(maxsize=65536)
def syllable_distance(ipa_a: str, ipa_b: str, *, gap_penalty: float = DEFAULT_GAP_PENALTY) -> float:
    """Labelled 4-slot Needleman-Wunsch distance in ``[0.0, 1.0]``.

    The four slots are phonologically labelled.  As in WP4 E1, a substitution
    between non-homologous slots costs more than two gaps, so the general NW
    recursion reduces exactly to the homologous-slot sum implemented here.
    Tone is deliberately ignored.
    """
    if not 0.0 <= gap_penalty <= 1.0:
        raise ValueError(f"gap_penalty must be in [0.0, 1.0], got {gap_penalty!r}")

    slots_a = normalize_ipa_to_broad(ipa_a)
    slots_b = normalize_ipa_to_broad(ipa_b)
    numerator = 0.0
    denominator = 0.0
    for index, weight in enumerate(SLOT_WEIGHTS):
        slot_a = slots_a[index]
        slot_b = slots_b[index]
        if not slot_a and not slot_b:
            continue
        denominator += weight
        if not slot_a or not slot_b:
            numerator += gap_penalty * weight
        else:
            numerator += segment_distance(slot_a, slot_b) * weight
    if denominator == 0.0:
        return 0.0
    return min(1.0, max(0.0, numerator / denominator))
