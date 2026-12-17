# Changelog

## 1.0.0
- Demos: six reproducible examples (`examples/demos.json`, `tools/build_examples.py`) and a gallery page, `examples/index.html`.
- Taste from data: a reference corpus of 115 real design systems (`inspire`, corpus notes in `build` and `rank`). Body-text contrast floor raised from 7:1 to 12:1, single-family systems allowed for families built for both roles, a rarity bonus and a commonness note for display fonts.
- Found by using the skill end to end on a real subject: `--accent-tone deep` for dark accents, `--justify` also covers a truly cream ground, the action color handed to Taste Skill is the accent whenever it holds contrast, font fallbacks follow the face (a typewriter face falls back to a monospace), and `lint` now catches undefined CSS variables and markup leaked into CSS.
- Seed, build and history: a hue slot away from recent results, repeat rejection for concepts, hues and fonts.
- Taste rules: font pairing (class, width, x-height, mood, role), palette rules (accent chroma, value gap, light temperature), three vibes.
- Anti-slop: violet, cyan-on-dark and cream grounds rejected or avoided; banned and overused fonts; an `avoid` list in every result.
- `rank`: score several candidate concepts without saving; the best one is built.
- `lint`: static check of a finished HTML/CSS page for the AI-slop tells, with line numbers and exit codes.
- `export`: CSS variables, Tailwind config and W3C design tokens, with 50-900 scales, semantic colors and an opposite-ground twin.
- Color-vision check on every build (protanopia, deuteranopia, tritanopia).
- `from-image`: hue evidence sampled from a reference photo (optional, needs Pillow).
- `handoff`: feeds the palette to Taste Skill's `brand` command and swaps in the chosen fonts. The accent is nudged so button labels reach 4.5:1. Verified against Taste Skill's browser gate on three palettes.
