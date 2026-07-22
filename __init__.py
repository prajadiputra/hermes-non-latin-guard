"""
non-latin-guard — strip non-Latin scripts from LLM output.

Hooks into `transform_llm_output` to post-process Hermes responses.
Preserves: code blocks (```...```), inline code (`...`), URLs, ASCII + Latin-1 Supplement.
Removes: CJK, Kana, Hangul, Devanagari, Thai, Arabic, Cyrillic, other non-Latin ranges.
"""

from __future__ import annotations

import re
import logging

logger = logging.getLogger(__name__)

VERSION = "1.0.0"
_ENABLED = True

# Unicode ranges to strip (broad net — strip first, refine later)
NON_LATIN_RE = re.compile(
    "["
    "\u2E80-\u2FDF"  # CJK Radicals
    "\u3000-\u303F"  # CJK Symbols/Punctuation
    "\u3040-\u309F"  # Hiragana
    "\u30A0-\u30FF"  # Katakana
    "\u3100-\u312F"  # Bopomofo
    "\u3130-\u318F"  # Hangul Compatibility Jamo
    "\u31F0-\u31FF"  # Katakana Phonetic
    "\u3200-\u32FF"  # Enclosed CJK
    "\u3400-\u4DBF"  # CJK Unified Extension A
    "\u4E00-\u9FFF"  # CJK Unified Ideographs
    "\uA000-\uA4CF"  # Yi
    "\uAC00-\uD7AF"  # Hangul Syllables
    "\uF900-\uFAFF"  # CJK Compatibility
    "\uFE30-\uFE4F"  # CJK Compatibility Forms
    "\U00020000-\U0002A6DF"  # CJK Extension B
    "\U0002A700-\U0002B73F"  # CJK Extension C
    "\U0002B740-\U0002B81F"  # CJK Extension D
    "\U0002F800-\U0002FA1F"  # CJK Compatibility Supplement

    # Other non-Latin
    "\u0600-\u06FF"  # Arabic
    "\u0750-\u077F"  # Arabic Supplement
    "\uFB50-\uFDFF"  # Arabic Presentation A
    "\uFE70-\uFEFF"  # Arabic Presentation B
    "\u0900-\u097F"  # Devanagari
    "\u0980-\u09FF"  # Bengali
    "\u0A00-\u0A7F"  # Gurmukhi
    "\u0A80-\u0AFF"  # Gujarati
    "\u0B00-\u0B7F"  # Oriya
    "\u0B80-\u0BFF"  # Tamil
    "\u0C00-\u0C7F"  # Telugu
    "\u0C80-\u0CFF"  # Kannada
    "\u0D00-\u0D7F"  # Malayalam
    "\u0D80-\u0DFF"  # Sinhala
    "\u0E00-\u0E7F"  # Thai
    "\u0E80-\u0EFF"  # Lao
    "\u0F00-\u0FFF"  # Tibetan
    "\u1000-\u109F"  # Myanmar
    "\u1780-\u17FF"  # Khmer
    "\u0400-\u04FF"  # Cyrillic
    "\u0500-\u052F"  # Cyrillic Supplement
    "\uFF00-\uFFEF"  # Fullwidth/Halfwidth Forms (fullwidth Latin/parens/CJK punc)
    "]",
)


def _strip_non_latin(text: str) -> tuple[str, int]:
    """Strip non-Latin characters while preserving code blocks and inline code.

    Returns (cleaned_text, number_of_characters_removed).
    """
    if not text:
        return text, 0

    # Split into segments: code blocks → preserve, rest → strip
    code_block_re = re.compile(r"```[\s\S]*?```", re.DOTALL)
    inline_code_re = re.compile(r"`[^`\n]+`")

    protected: dict[int, str] = {}

    def _save(m: re.Match) -> str:
        idx = len(protected)
        protected[idx] = m.group(0)
        return f"\x00CODE{idx}\x00"

    # Protect code blocks first, then inline code
    text = code_block_re.sub(_save, text)
    text = inline_code_re.sub(_save, text)

    # Count non-Latin chars before cleanup
    before = len(text)
    cleaned = NON_LATIN_RE.sub("", text)
    after = len(cleaned)
    removed = before - after

    # Cleanup: collapse whitespace, remove orphan fullwidth brackets/punctuation
    cleaned = re.sub(r"  +", " ", cleaned)  # collapse double+ spaces
    cleaned = re.sub(r"\n\s*\n\s*\n", "\n\n", cleaned)  # collapse triple+ newlines

    # Restore protected blocks
    for idx, original in protected.items():
        cleaned = cleaned.replace(f"\x00CODE{idx}\x00", original)

    return cleaned, removed


def _on_transform_llm_output(response_text: str = "", **_) -> str | None:
    if not _ENABLED or not response_text:
        return None

    try:
        cleaned, removed = _strip_non_latin(response_text)
        if removed > 0:
            logger.info(f"non-latin-guard: stripped {removed} non-Latin characters")
            # Hermes finalizer ignores empty string returns (treats as "no transform").
            # If strip produced empty string, return placeholder so the original
            # non-Latin text is actually replaced.
            if not cleaned.strip():
                return "[non-Latin content removed]"
        return cleaned
    except Exception as e:
        logger.warning(f"non-latin-guard error (passthrough): {e}")
        return None  # passthrough on error


def _cmd_status(**_) -> str:
    return (
        f"non-latin-guard v{VERSION}\n"
        f"  Status: {'ON' if _ENABLED else 'OFF'}\n"
        f"  Action: strips CJK, Kana, Hangul, Devanagari, Thai, Arabic, Cyrillic\n"
        f"  Preserves: code blocks, inline code, Latin/ASCII"
    )


def _cmd_toggle(**_) -> str:
    global _ENABLED
    _ENABLED = not _ENABLED
    return f"non-latin-guard: {'ON' if _ENABLED else 'OFF'}"


def _cmd(args: str = "", **_) -> str:
    a = args.strip().lower()
    if a in ("status", ""):
        return _cmd_status()
    if a in ("on", "off", "toggle"):
        return _cmd_toggle()
    return f"Usage: /nonlatin [on|off|status|toggle]\nCurrent: {'ON' if _ENABLED else 'OFF'}"


def register(ctx):
    ctx.register_hook("transform_llm_output", _on_transform_llm_output)
    ctx.register_command(
        name="nonlatin",
        description="Toggle non-Latin script stripping (CJK / Kana / Hangul / etc.)",
        handler=_cmd,
        args_hint="[on|off|status|toggle]",
    )
