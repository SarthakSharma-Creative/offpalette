# Reference

All machine-readable output is JSON with `"schema": 1` as the first key. Text output of `lint` is for people.

## Commands

| Command | Purpose | Saves history |
|---|---|---|
| `seed [--vibe V]` | free hue slot, accent relation, ground, recent and banned lists | no |
| `rank FILE [--vibe V]` | score candidate concepts from a JSON list | no |
| `build ...` | validate, build, preview and record a result | yes (not with `--dry-run`) |
| `handoff --page KIND` | feed the last result to Taste Skill's `brand` command | no |
| `export --format css\|tailwind\|tokens` | scales, semantic colors and an opposite-ground twin for the last result | no |
| `lint PATH...` | check finished pages for AI-slop tells | no |
| `from-image FILE` | sample hue evidence from a photo (Pillow) | no |
| `history [--clear]` | list or clear past results | clears only with `--clear` |
| `inspire [--vibe V] [--ground G] [--hue N] [--limit N]` | real production systems with the same vibe, plus corpus benchmarks | no |
| `doctor [--online]` | check the setup | no |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | `lint` found at least one FAIL, or `doctor` found a required problem |
| 2 | a rule rejected the input, bad arguments or an unreadable file (the JSON `reason` says why) |

## build fields

`ok`, `saved`, `concept`, `ground`, `palette` (six roles, each `hex` and `oklch`), `fonts`, `contrast`, `color_vision` (`ok`, `min_distance`, `notes`), `corpus` (notes comparing the result with the reference corpus), `vibe`, `avoid`, `use`, `taste`, `warnings`, `css`, `preview`.

## Lint rule ids

`violet`, `gradient-text`, `italic-hero`, `italic-accent-word`, `banned-font`, `overused-font`, `generic-copy`, `pill-badge`, `left-stripe`, `glass`, `three-cards`, `emoji-icon`, `tracked-caps`, `tiny-text`, `pure-bw`, `cream-ground`, `undefined-var` (a `var(--x)` nothing defines), `broken-css` (markup leaked into a selector, which makes the browser drop the whole rule). FAIL rules are unambiguous tells; WARN rules need a human look. Allow a rule with `--allow id` only for a documented exception.

## Config file

`offpalette.config.json` in the working folder, `$OFFPALETTE_CONFIG`, or `~/.config/offpalette/config.json`:

```json
{
  "banned_fonts": ["Comic Neue"],
  "overused_fonts": ["Fraunces"],
  "extra_fonts": { "Acme Sans": ["sans", "normal", "mid", "neutral", "text"] },
  "generic_phrases": ["synergy"],
  "lint_allow": ["pure-bw"]
}
```

## State

Results are stored in `history.jsonl` under `$OFFPALETTE_STATE`, else `%LOCALAPPDATA%\offpalette` on Windows, else `$XDG_STATE_HOME/offpalette` or `~/.local/state/offpalette`. Damaged lines are skipped.
