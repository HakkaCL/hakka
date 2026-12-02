"""Tone sandhi and progressive segmental assimilation rules for Hakka varieties.

Each rule set is grounded in published dialectological descriptions (see
`docs/sandhi-rules.md` for full academic references).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from pyhakka.dialects import DEFAULT_DIALECT, get_dialect
from pyhakka.phon.parser import parse_syllables
from pyhakka.phon.syllable import Syllable


@dataclass(frozen=True)
class SandhiChange:
    """Audit record of a single sandhi/assimilation mutation."""

    index: int
    char: str
    before: str
    after: str
    rule: str


@dataclass(frozen=True)
class SandhiResult:
    """Result of applying tone sandhi / assimilation to a sequence of syllables."""

    syllables: tuple[Syllable, ...]
    changes: tuple[SandhiChange, ...]
    dialect: str
    profile: str

    @property
    def hpp(self) -> str:
        return " ".join(s.hpp for s in self.syllables)

    @property
    def hps_ext(self) -> str:
        return self.hpp


# Progressive coda-to-onset assimilation map for Wuhua suffix 哩 (朱炳玉 2010:35-36)
_WUHUA_LI_ASSIM: dict[str, str] = {
    "m": "m",
    "n": "n",
    "ng": "ng",
    "b": "b",
    "d": "d",
    "g": "g",
}

_WUHUA_PRONOUN_PREFIXES = frozenset({"樣", "样", "咹", "咁", "般"})

SUPPORTED_SANDHI: dict[str, tuple[str, ...]] = {
    "meixian": ("standard", "traditional"),
    "wuhua": ("standard",),
    "changting": ("standard", "rao"),
    "mcp:臺灣四縣腔": ("standard",),
    "mcp:臺灣南四縣腔": ("standard",),
    "mcp:臺灣海陸腔": ("standard",),
    "dabu-baihou": ("standard",),
}


def list_sandhi_dialects() -> dict[str, tuple[str, ...]]:
    """Return mapping of canonical dialect slug -> supported sandhi profile names."""
    return dict(SUPPORTED_SANDHI)


def _apply_meixian(
    syls: list[Syllable],
    chars: list[str],
    profile: str,
) -> tuple[list[Syllable], list[SandhiChange]]:
    out = list(syls)
    changes: list[SandhiChange] = []
    n = len(out)
    for i in range(n - 1):
        cur = out[i]
        nxt = out[i + 1]
        # 張維耿 (2020): 陰平(44) + 陽平(11)/上聲(31)/陰入(1) -> 陰平尾音微升 45
        if cur.tone == "1" and nxt.tone in ("2", "3", "7"):
            updated = cur.with_tone_value("45", tone="1")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=f"{cur.hps_ext}[{cur.tone_value or '44'}]",
                    after=f"{updated.hps_ext}[45]",
                    rule="meixian:yinping_44_to_45_before_low_onset",
                )
            )
        # 傳統梅縣變調 (黃雪貞 1995): 去聲(52) + 陰平(44)/去聲(52)/陽入(5) -> 55
        elif profile == "traditional" and cur.tone == "5" and nxt.tone in ("1", "5", "8"):
            updated = cur.with_tone_value("55", tone="5")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=f"{cur.hps_ext}[{cur.tone_value or '52'}]",
                    after=f"{updated.hps_ext}[55]",
                    rule="meixian:qusheng_52_to_55_before_high_onset",
                )
            )
    return out, changes


def _apply_wuhua(
    syls: list[Syllable],
    chars: list[str],
    profile: str,
) -> tuple[list[Syllable], list[SandhiChange]]:
    """朱炳玉《五華客家話研究》(2010) 頁 35–36：詞綴「哩」順同化與變調。"""
    del profile
    out = list(syls)
    changes: list[SandhiChange] = []
    n = len(out)
    for i in range(1, n):
        cur = out[i]
        ch = chars[i] if i < len(chars) else ""
        prev = out[i - 1]
        prev_ch = chars[i - 1] if (i - 1) < len(chars) else ""

        # Match suffix 哩 (either by character `哩` or by phonological form `li3` when chars omitted)
        is_li_suffix = (ch == "哩") or (not chars and cur.onset == "l" and cur.final == "i" and cur.tone == "3")
        if not is_li_suffix:
            continue

        updated = cur
        applied: list[str] = []

        # 1. Progressive coda-to-onset assimilation: -m/-n/-ng/-b/-d/-g -> m/n/ng/b/d/g
        new_onset = _WUHUA_LI_ASSIM.get(prev.coda)
        if new_onset and updated.onset == "l":
            updated = updated.with_onset(new_onset)
            applied.append(f"wuhua:li_assim_{prev.coda}_to_{new_onset}")
        elif prev.is_syllabic_consonant and prev.nucleus in _WUHUA_LI_ASSIM and updated.onset == "l":
            # e.g. 魚哩 [ŋ³⁵ ŋi⁵⁵]
            assim_sc = _WUHUA_LI_ASSIM[prev.nucleus]
            updated = updated.with_onset(assim_sc)
            applied.append(f"wuhua:li_assim_syllabic_{prev.nucleus}_to_{assim_sc}")

        # 2. Tone sandhi (3 -> 1 / 55):
        #    (a) after Yangping (tone 2)
        #    (b) after reduplication XX哩 (i >= 2 and prev == prev2)
        #    (c) after V啊V哩 (i >= 3 and chars[i-2] == '啊' and prev_ch == chars[i-3])
        #    (d) after demonstrative / interrogative pronoun prefix (樣哩/樣般哩/咹哩/咁哩)
        is_redup = (
            i >= 2
            and (
                (chars and prev_ch and prev_ch == chars[i - 2])
                or (not chars and prev.base == out[i - 2].base and prev.tone == out[i - 2].tone)
            )
        )
        is_vaav = (
            i >= 3
            and bool(chars)
            and chars[i - 2] in ("啊", "阿")
            and prev_ch == chars[i - 3]
        )
        is_pronoun = bool(prev_ch) and prev_ch in _WUHUA_PRONOUN_PREFIXES

        if updated.tone == "3" and (prev.tone == "2" or is_redup or is_vaav or is_pronoun):
            updated = updated.with_tone("1", tone_value="55")
            reason = (
                "redup"
                if (is_redup or is_vaav)
                else ("pronoun" if is_pronoun else "after_yangping")
            )
            applied.append(f"wuhua:li_tone_3_to_1_{reason}")

        if updated != cur:
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=ch,
                    before=cur.hps_ext,
                    after=updated.hps_ext,
                    rule="+".join(applied),
                )
            )
    return out, changes


def _apply_changting(
    syls: list[Syllable],
    chars: list[str],
    profile: str,
) -> tuple[list[Syllable], list[SandhiChange]]:
    """長汀話連讀變調：穩定上聲連讀 (3+3 -> 2+3) 與可選饒長溶兩字組體系。"""
    out = list(syls)
    changes: list[SandhiChange] = []
    n = len(out)
    for i in range(n - 1):
        cur = out[i]
        nxt = out[i + 1]
        if cur.tone == "3" and nxt.tone == "3":
            updated = cur.with_tone("2", tone_value="24")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=cur.hps_ext,
                    after=updated.hps_ext,
                    rule="changting:shang_3_to_2_before_shang",
                )
            )
        elif profile == "rao":
            if cur.tone in ("1", "2") and nxt.tone == "3":
                updated = cur.with_tone_value("11", tone=cur.tone)
                out[i] = updated
                changes.append(
                    SandhiChange(
                        index=i,
                        char=chars[i] if i < len(chars) else "",
                        before=f"{cur.hps_ext}[{cur.tone_value}]",
                        after=f"{updated.hps_ext}[11]",
                        rule="changting:ping_to_11_before_shang",
                    )
                )
            elif cur.tone == "6" and nxt.tone == "5":
                updated = cur.with_tone("2", tone_value="24")
                out[i] = updated
                changes.append(
                    SandhiChange(
                        index=i,
                        char=chars[i] if i < len(chars) else "",
                        before=cur.hps_ext,
                        after=updated.hps_ext,
                        rule="changting:yangqu_6_to_2_before_yinqu",
                    )
                )
            elif cur.tone == "5" and nxt.tone in ("1", "2", "5"):
                updated = cur.with_tone_value("55", tone="5")
                out[i] = updated
                changes.append(
                    SandhiChange(
                        index=i,
                        char=chars[i] if i < len(chars) else "",
                        before=f"{cur.hps_ext}[{cur.tone_value or '54'}]",
                        after=f"{updated.hps_ext}[55]",
                        rule="changting:yinqu_54_to_55",
                    )
                )
    return out, changes


def _apply_sixian(
    syls: list[Syllable],
    chars: list[str],
    profile: str,
) -> tuple[list[Syllable], list[SandhiChange]]:
    """臺灣北四縣腔：陰平(1, 24) + {陰平(1), 陽平(2), 陰入(7)} -> 陽平(2, 11)。"""
    del profile
    out = list(syls)
    changes: list[SandhiChange] = []
    for i in range(len(out) - 1):
        cur = out[i]
        nxt = out[i + 1]
        if cur.tone == "1" and nxt.tone in ("1", "2", "7"):
            updated = cur.with_tone("2", tone_value="11")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=cur.hps_ext,
                    after=updated.hps_ext,
                    rule="sixian:yinping_1_to_2_before_1_2_7",
                )
            )
    return out, changes


def _apply_hailu(
    syls: list[Syllable],
    chars: list[str],
    profile: str,
) -> tuple[list[Syllable], list[SandhiChange]]:
    """臺灣海陸腔：上聲(3, 24) 非句末 -> 中平(6, 33)；陽入(8, 2) 非句末 -> 陰入(7, 5)。"""
    del profile
    out = list(syls)
    changes: list[SandhiChange] = []
    for i in range(len(out) - 1):
        cur = out[i]
        if cur.tone == "3":
            updated = cur.with_tone("6", tone_value="33")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=cur.hps_ext,
                    after=updated.hps_ext,
                    rule="hailu:shang_3_to_6_nonfinal",
                )
            )
        elif cur.tone == "8":
            updated = cur.with_tone("7", tone_value="5")
            out[i] = updated
            changes.append(
                SandhiChange(
                    index=i,
                    char=chars[i] if i < len(chars) else "",
                    before=cur.hps_ext,
                    after=updated.hps_ext,
                    rule="hailu:yangru_8_to_7_nonfinal",
                )
            )
    return out, changes


def apply_sandhi(
    syllables: str | Sequence[Syllable],
    dialect: str = DEFAULT_DIALECT,
    *,
    chars: str | Sequence[str] | None = None,
    profile: str = "standard",
    scheme: str = "hpp",
) -> SandhiResult:
    """Apply tone sandhi and segmental assimilation rules for `dialect`.

    Args:
        syllables: Space-separated transcription string or sequence of `Syllable`.
        dialect: Dialect slug or alias (default: ``"meixian"``).
        chars: Optional aligned Chinese characters (enables morpheme-specific rules
            such as Wuhua suffix ``哩`` and reduplication detection).
        profile: Rule profile name (e.g. ``"standard"``, ``"traditional"``, ``"rao"``).
        scheme: Input scheme if `syllables` is passed as a string.
    """
    dinfo = get_dialect(dialect)
    slug = dinfo.slug
    syl_list = (
        parse_syllables(syllables, scheme=scheme, dialect=slug)
        if isinstance(syllables, str)
        else list(syllables)
    )
    char_list = list(chars) if isinstance(chars, str) else (list(chars) if chars else [])

    if slug in SUPPORTED_SANDHI and profile not in SUPPORTED_SANDHI[slug]:
        valid = ", ".join(SUPPORTED_SANDHI[slug])
        raise ValueError(f"Unknown sandhi profile {profile!r} for {slug!r}. Supported: {valid}")

    if slug == "meixian":
        out, changes = _apply_meixian(syl_list, char_list, profile)
    elif slug == "wuhua":
        out, changes = _apply_wuhua(syl_list, char_list, profile)
    elif slug == "changting":
        out, changes = _apply_changting(syl_list, char_list, profile)
    elif slug in ("mcp:臺灣四縣腔", "mcp:臺灣南四縣腔"):
        out, changes = _apply_sixian(syl_list, char_list, profile)
    elif slug == "mcp:臺灣海陸腔":
        out, changes = _apply_hailu(syl_list, char_list, profile)
    elif slug == "dabu-baihou":
        out, changes = syl_list, []
    else:
        # Dialect has no encoded sandhi rules yet: return identity cleanly
        out, changes = syl_list, []

    return SandhiResult(
        syllables=tuple(out),
        changes=tuple(changes),
        dialect=slug,
        profile=profile,
    )
