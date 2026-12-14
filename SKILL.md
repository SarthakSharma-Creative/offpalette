---
name: offpalette
description: 'Creates original color palettes, font pairs and a preview page for any subject, and never repeats an earlier result. Use when the user asks for a palette, colors, fonts, typography, a brand look, "a different one" or a re-roll. Asks for the subject first if none is given. Not for colors or fonts the user already chose.'
---
# offpalette

The first palette and fonts that come to mind (purple-blue gradient, Inter, teal on white) are the average of everything already made. Replace them with a concept taken from the subject, and never reuse an earlier result.

## Flow
1. **Ask two things, in one message.** (a) What is this for? (b) Should it feel **vibrant**, **balanced** or **minimal**? Skip whichever the user already answered. If they answer only (a), ask (b) once; if they have no preference, use balanced. Then continue.
2. **Seed.** Run `python3 scripts/offpalette.py seed --vibe <answer>`. It returns a free hue slot, an accent relation that fits the vibe, a ground (light or dark), and lists of recent concepts, recent fonts and banned fonts.
3. **Default.** Say in one line: "the default here is X" (the obvious look for this subject). Do not use X.
4. **Taste.** Read `taste.md` (concept craft, palette rules, type rules, vibe, AI-slop tells). It is the standard the result is judged against.
5. **Concept.** Invent one specific real-world visual source for the subject: an object, place, era, material or printed artifact, not an adjective. Its true colors must fall in the seed's hue slot. If nothing real fits, choose a different source; do not invent a color to fit.
6. **Fonts.** Prefer families listed in `fonts.json`. Any Google Fonts family works if you pass `--display-meta` and `--text-meta`. Choose one display face with character from the concept's era or material and one quiet text face. Not on the banned list, not in the recent list.
7. **Critique.** Answer the five questions in `taste.md` section 6, one line each. If any answer is weak, change the concept, not the wording.
8. **Build.** `python3 scripts/offpalette.py build --subject "..." --concept "Source - era" --h1 N --h2 N --display "..." --text "..." --ground light|dark --vibe vibrant|balanced|minimal --light warm|cool|neutral --out preview.html`
   `--h1` is the dominant hue and `--h2` the accent hue, in OKLCH degrees. Add `--verify-fonts` when online. Pass `--justify "why"` only if the real object is violet or glows cyan. Exit code 2 means the result repeats history or breaks a taste rule: read the reason, change the concept, hues or fonts, and run again. Do not argue with the check.
9. **Report.** Give the preview path, the roles with hex and OKLCH, the font pair, the CSS variables, any warnings, and one line on why the concept fits the subject. Pass on the result's `use` and `avoid` lines to whoever builds the page, and never break them yourself.

## Re-roll
Go back to step 2. History in `~/.local/state/offpalette/history.jsonl` makes the seed avoid used hues and makes `build` reject repeats, so an old result cannot return. `offpalette.py history` lists past results.

## Rules
- Roles: dominant, accent, tinted neutral, dark, plus mid and tint. No pure black or white. No gradient unless the concept truly has one.
- `--light` is the concept's light temperature: warm light gives warm highlights and cool shadows.
- The script guarantees 7:1 body text on the ground and 3:1 for display text on the dominant. Report its warnings; never hand-edit hex values afterwards.
- Use `--dry-run` to test a candidate without recording it.
