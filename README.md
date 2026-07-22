# hermes-non-latin-guard

**Hermes Agent plugin that strips non-Latin scripts from LLM output.**

Prevents open-source models (Qwen, Yi, DeepSeek, etc.) from drifting into Chinese, Japanese, Korean, Arabic, Thai, Devanagari, or Cyrillic mid-response.

## Why

Open-source LLMs — especially CJK-trained ones — frequently switch to Chinese/Japanese/Korean characters mid-output, even when the conversation is in English or Indonesian. This produces unreadable mixed-script responses like:

```
Phase 6 — 持久化
  ├─ SQLite（主数据库） + Postgres
  ├─ 资产评分模型（CVSS + 互联网暴露面）
```

This plugin intercepts the final response via the `transform_llm_output` hook and strips all non-Latin Unicode characters before delivery.

## What It Strips

| Script | Unicode Range | Example |
|--------|--------------|---------|
| CJK Unified Ideographs | U+4E00–U+9FFF | 持久化 |
| CJK Extension A | U+3400–U+4DBF | 㐀 |
| CJK Radicals | U+2E80–U+2FDF | ⺁ |
| CJK Symbols/Punctuation | U+3000–U+303F | 【】〕 |
| Hiragana | U+3040–U+309F | こんにちは |
| Katakana | U+30A0–U+30FF | カタカナ |
| Hangul Syllables | U+AC00–U+D7AF | 안녕하세요 |
| Hangul Compatibility Jamo | U+3130–U+318F | ㄱㄴㄷ |
| Devanagari | U+0900–U+097F | नमस्ते |
| Bengali | U+0980–U+09FF | হ্যালো |
| Tamil | U+0B80–U+0BFF | வணக்கம் |
| Telugu | U+0C00–U+0C7F | నమస్కారం |
| Thai | U+0E00–U+0E7F | สวัสดี |
| Lao | U+0E80–U+0EFF | ສະບາຍດີ |
| Tibetan | U+0F00–U+0FFF | བཀྲ་ཤིས |
| Myanmar | U+1000–U+109F | မင်္ဂလာ |
| Khmer | U+1780–U+17FF | សួស្តី |
| Arabic | U+0600–U+06FF | مرحبا |
| Arabic Supplement | U+0750–U+077F | ݐ |
| Arabic Presentation A | U+FB50–U+FDFF | ﷲ |
| Arabic Presentation B | U+FE70–U+FEFF | ﷴ |
| Cyrillic | U+0400–U+04FF | привет |
| Cyrillic Supplement | U+0500–U+052F | Ԁ |
| Fullwidth Forms | U+FF00–U+FFEF | ＜＞［］（） |
| CJK Compatibility | U+F900–U+FAFF | 欄 |
| Enclosed CJK | U+3200–U+32FF | ㈀ |
| Yi | U+A000–U+A4CF | ꀀ |
| Bopomofo | U+3100–U+312F | ㄅㄆㄇ |
| CJK Extension B–D | U+20000–U+2B81F | 𠀀 |

## What It Preserves

- **Code blocks** — content inside ` ``` ... ``` ` is untouched
- **Inline code** — content inside `` ` ... ` `` is untouched
- **Latin scripts** — ASCII, Latin-1 Supplement, Latin Extended (Indonesian, English, Spanish, French, German, etc.)
- **Box-drawing characters** — `├─ └── │` (used in tree diagrams)
- **Math symbols** — `≤ ≥ ≈ ± × ÷`
- **Arrows** — `→ ← ↑ ↓`

## Installation

### Prerequisites

- [Hermes Agent](https://hermes-agent.nousresearch.com) installed and running
- Plugin directory at `~/.hermes/plugins/`

### Install

```bash
# Clone into Hermes plugins directory
git clone https://github.com/prajadiputra/hermes-non-latin-guard.git ~/.hermes/plugins/non-latin-guard

# Enable the plugin
hermes plugins enable non-latin-guard
```

Restart your Hermes session (or run `/new`) for the plugin to take effect.

### Verify

```bash
hermes plugins list | grep non-latin
# Should show: non-latin-guard  enabled  1.0.0
```

Or from inside Hermes:

```
/nonlatin status
```

## Usage

The plugin works automatically — no manual intervention needed. Every LLM response passes through the `transform_llm_output` hook, which strips non-Latin characters before delivery.

### Commands

| Command | Action |
|---------|--------|
| `/nonlatin` | Show current status |
| `/nonlatin on` | Enable stripping |
| `/nonlatin off` | Disable stripping |
| `/nonlatin toggle` | Toggle on/off |
| `/nonlatin status` | Show detailed status |

### Toggle via command

```
/nonlatin off    # disable temporarily
/nonlatin on     # re-enable
```

## How It Works

1. Hooks into Hermes `transform_llm_output` — called after LLM generates response, before delivery to user
2. Splits response into segments: code blocks/inline code (protected) vs. prose (processed)
3. Regex-matches non-Latin Unicode ranges and removes matching characters
4. Collapses excess whitespace left by removed characters
5. Restores protected code segments
6. Returns cleaned text as the final user-visible response

```
LLM Output → [transform_llm_output hook] → Strip non-Latin → Preserve code → Deliver
```

## Limitations

- **False positives**: Legitimate non-Latin content (e.g., a Chinese vulnerability name, Japanese error message in a log) will be stripped. This is an acceptable tradeoff for preventing model drift.
- **Format disruption**: Stripping CJK from mixed-language lines can leave fragmented English. The technical meaning survives, but visual formatting may degrade.
- **Not a language enforcer**: This is a safety net, not a prompt-level instruction. For best results, combine with strong system prompt language rules and model selection (Llama-3 family has better language adherence than Qwen/Yi).
- **Streaming**: The hook fires once on the finalized response, not per-stream-chunk. Streaming responses are processed in full before display.

## Compatibility

- **Hermes Agent**: v1.0+ (requires `transform_llm_output` hook support)
- **Python**: 3.10+ (ships with Hermes)
- **No external dependencies**: Pure Python stdlib (`re`, `logging`)

## Configuration

No configuration file needed. Toggle via `/nonlatin` command.

To permanently disable, either:
- Run `/nonlatin off`
- Or `hermes plugins disable non-latin-guard`

## Uninstall

```bash
hermes plugins disable non-latin-guard
rm -rf ~/.hermes/plugins/non-latin-guard
```

## Contributing

1. Fork the repo
2. Create your branch: `git checkout -b feature/amazing-feature`
3. Test with real CJK-heavy model output
4. Commit: `git commit -m 'Add amazing feature'`
5. Push: `git push origin feature/amazing-feature`
6. Open a PR

### Adding New Script Ranges

Edit `NON_LATIN_RE` in `__init__.py` — add the Unicode range as a new line in the character class:

```python
NON_LATIN_RE = re.compile(
    "["
    # ... existing ranges ...
    "\uXXXX-\uYYYY"  # New script name
    "]",
)
```

Test with:

```python
from __init__ import _strip_non_latin
cleaned, removed = _strip_non_latin("your test text with 新字体")
assert removed > 0
```

## License

MIT — see [LICENSE](LICENSE)

## Author

**prajadiputra** — [GitHub](https://github.com/prajadiputra)

## Acknowledgments

- Built for [Hermes Agent](https://hermes-agent.nousresearch.com) by Nous Research
- Inspired by the recurring problem of open-source LLMs drifting to CJK mid-response
