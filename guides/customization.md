# Customization

## Windows Terminal palette

Use named ANSI colors where supported. If a Codex UI component requires hex values, use the corresponding entry from the `_POA v3` scheme below. The ANSI entries run from slot 0 (`black`) to slot 15 (`brightWhite`).

```json
{
  "name": "_POA v3",
  "black": "#0F0F0C",
  "red": "#E66077",
  "green": "#67C754",
  "yellow": "#E5B510",
  "blue": "#5769CE",
  "purple": "#C05BC6",
  "cyan": "#60D0E6",
  "white": "#C6C7BE",
  "brightBlack": "#777777",
  "brightRed": "#FF9999",
  "brightGreen": "#99FFAA",
  "brightYellow": "#FFF618",
  "brightBlue": "#99AAFF",
  "brightPurple": "#EE99FF",
  "brightCyan": "#99FFEE",
  "brightWhite": "#FFFFE7",
  "background": "#2E2B22",
  "foreground": "#CCC9BC",
  "cursorColor": "#F24A4A",
  "selectionBackground": "#FFFFFF"
}
```

```json
{
  "name": "_POA v4 fix contrast",
  "black": "#0F0F0C",
  "red": "#E66077",
  "green": "#32941A",
  "yellow": "#F0C028",
  "blue": "#5769CE",
  "purple": "#D16BD7",
  "cyan": "#60D0E6",
  "white": "#C6C7BE",
  "brightBlack": "#777777",
  "brightRed": "#FF9999",
  "brightGreen": "#99FFAA",
  "brightYellow": "#FFF618",
  "brightBlue": "#99AAFF",
  "brightPurple": "#F2B2FE",
  "brightCyan": "#99FFEE",
  "brightWhite": "#FFFFE7",
  "background": "#2E2B22",
  "foreground": "#CCC9BC",
  "cursorColor": "#F24A4A",
  "selectionBackground": "#4A4636"
}
```

`_POA v5` changes one color: a lighter `green` (`#5CD64A`), so `blue` on `green` (the `ls` color for world-writable directories, `34;42`) reaches 2.6:1 instead of 1.25:1. `green` text on the background rises from 3.6:1 to 7.5:1. `green` is now closer to `brightGreen` (1.5:1 between them).

```json
{
  "name": "_POA v5 light green",
  "black": "#0F0F0C",
  "red": "#E66077",
  "green": "#5CD64A",
  "yellow": "#F0C028",
  "blue": "#5769CE",
  "purple": "#D16BD7",
  "cyan": "#60D0E6",
  "white": "#C6C7BE",
  "brightBlack": "#777777",
  "brightRed": "#FF9999",
  "brightGreen": "#99FFAA",
  "brightYellow": "#FFF618",
  "brightBlue": "#99AAFF",
  "brightPurple": "#F2B2FE",
  "brightCyan": "#99FFEE",
  "brightWhite": "#FFFFE7",
  "background": "#2E2B22",
  "foreground": "#CCC9BC",
  "cursorColor": "#F24A4A",
  "selectionBackground": "#4A4636"
}
```

`_POA v6` also lifts `red` (`#EE647B`, 4.5:1 on the background) and `blue` (`#6376E0`, 3.5:1 instead of 2.9:1). `blue` on `green` falls to 2.2:1: a lighter `blue` reads better on the background but worse on `green`. No palette gets both above 4.5:1. Black text on every background color stays at 4.7:1 or more (`blue` 4.75:1, the others above 6:1), so `ls` entries such as `ow=30;42` stay readable.

```json
{
  "name": "_POA v6 contrast",
  "black": "#0F0F0C",
  "red": "#EE647B",
  "green": "#5CD64A",
  "yellow": "#F0C028",
  "blue": "#6376E0",
  "purple": "#D16BD7",
  "cyan": "#60D0E6",
  "white": "#C6C7BE",
  "brightBlack": "#777777",
  "brightRed": "#FF9999",
  "brightGreen": "#99FFAA",
  "brightYellow": "#FFF618",
  "brightBlue": "#99AAFF",
  "brightPurple": "#F2B2FE",
  "brightCyan": "#99FFEE",
  "brightWhite": "#FFFFE7",
  "background": "#2E2B22",
  "foreground": "#CCC9BC",
  "cursorColor": "#F24A4A",
  "selectionBackground": "#4A4636"
}
```

## Footer info

Source: screenshot of the shell prompt line, background `#2E2B22` (palette `background`).

**First row: Project details**

```plain
user@host:~/path/to/the/project ⎇ <branch>                                <Project name>
```

Path should be compacted if not enough room for full path. Sample: `~/p/t/t/project` or `~/../project`

| Element | Text | Color | Palette name |
| --- | --- | --- | --- |
| User and host | `user@host` | `#99FFAA` | brightGreen |
| Separator | `:` | `#949494` | none (xterm-256 color 246) |
| Path | `/h/u/g/project` | `#99AAFF` | brightBlue |
| Repo icon | Nerd Font glyph | `#99FFAA` | brightGreen |
| Branch icon | Nerd Font branch glyph | `#99FFAA` | brightGreen |
| Branch name | `master` | `#99FFAA` | brightGreen |
| Branch status marker (if possible) | ✓/✗ | `#99FFAA`/`#FF9999` | brightGreen/brightRed |

**Second row: metrics and model info**

```plain
↑11.4M ↓136k R31.2M CH73.2% 30t/s $0.03 26.6%:70k/262k • 10% 5h 19% 7d <model> • <effort>
```

| Metric | Display | Description | Color rule |
| --- | --- | --- | --- |
| Cumulative input tokens | `↑11.4M` | Input tokens not read from the cache (uncached + written to the cache) across all messages in the session, via `usage.input + usage.cacheWrite` | `text` (always) |
| Cumulative output tokens | `↓136k` | Total output tokens across all messages, via `usage.output` | `text` (always) |
| Cache read tokens | `R31.2M` | Cumulative cache-read tokens, via `usage.cacheRead` | `text` (always) |
| Cache hit rate | `CH73.2%` | `cacheRead / (input + cacheRead + cacheWrite) × 100`, that is `R / (↑ + R)`. Cache writes count as misses, so a cache rebuild shows a low rate | ≥ 80% `success`; 50–79% `warning`; < 50% `error` |
| Tokens per second | `30t/s` | Smoothed rate (exponential smoothing 0.5) from `message_end` timestamps of the last assistant message | `text` while active; `dim` when idling (> 10s since last message) |
| Session cost | `$0.03` | Sum of `usage.cost.total` across messages | `warning`; hidden when zero or rounds to `$0.00` |
| Context usage | `26.6%:70k/262k` | Current context percentage and used tokens, followed by the window size | < 50% `success`, 50% to below 80% `warning`, 80% or above `error`. In Codex, the thresholds color `26.6%:70k` and `/262k` uses `brightBlack` (`#777777`). |
| Context unknown | `?/262k` | Shows the window size when current context usage is unavailable | `dim` in Pi, `brightBlack` in Codex |
| Usage window 5h | `10% 5h` | Share of the subscription quota used in the rolling 5-hour window, when available | The percentage uses the context usage thresholds. The `5h` label uses `brightBlack`. |
| Usage window 7d | `19% 7d` | Share of the subscription quota used in the rolling 7-day window, when available | The percentage uses the context usage thresholds. The `7d` label uses `brightBlack`. |
| Model | `<model>` | Model ID, e.g. `DeepSeek-V4-Flash` | `text` |
| Thinking level | `• high` | Shown only when the model supports reasoning and thinking is not `off` | `dim` |

Token counting (`formatTokens`): `< 1k` raw number; `< 10k` one decimal + `k`; `< 1M` rounded + `k`; from `1M` one decimal + `M`. Percentages (`CH`, context) have one decimal.

**Legend for color tokens used above**

`success`, `warning`, and `error` are pi semantic theme tokens. Pi's dark theme resolves them to ANSI colors as follows:

| Token | Resolved to | ANSI Color No | Palette name |
| --- | --- | --- | --- |
| `success` | `green` | 2 | `green` (`#32941A` in _POA v4) |
| `warning` | `yellow` | 3 | `yellow` (`#F0C028` in _POA v4) |
| `error` | `red` | 1 | `red` (`#E66077` in _POA v4) |

If another code agent (OpenCode, Codex, etc.) does not define `success`/`warning`/`error` tokens, use the corresponding ANSI color numbers or hex values above directly.
