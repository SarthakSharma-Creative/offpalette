---
name: offpalette
description: 'Creates original color palettes, font pairs and a preview for any subject, never repeats an earlier result, and checks finished pages for AI-slop tells. Use when the user asks for a palette, colors, fonts, typography, a brand look, design tokens, "a different one" or a re-roll, or wants a page checked for looking AI-made. Asks what it is for and whether it should be vibrant, balanced or minimal. Not for colors or fonts the user already chose.'
---
# offpalette

The first palette and fonts that come to mind (purple-blue gradient, Inter, teal on white, cream background) are the average of everything already made. Replace them with a concept taken from the subject, prove it, and never reuse an earlier result. Run commands from this folder; paths are relative to it.

## Flow
1. **Ask two things, in one message.** (a) What is this for? (b) Should it feel **vibrant**, **balanced** or **minimal**? Skip whichever is already answered. If they have no preference on (b), use balanced.
2. **Seed.** `python3 scripts/offpalette.py seed --vibe <answer>` returns a free hue slot, an accent relation, a ground, and lists of recent concepts, recent fonts and banned fonts.
3. **Read `taste.md`, then study real systems.** Run `python3 scripts/offpalette.py inspire --vibe <answer> --hue <seed hue>`: it lists production design systems that share the vibe, with benchmarks (body contrast, ground, single-family share). Take one structural lesson from them, never their colors or fonts.
4. **Default.** Say in one line what the obvious look for this subject is. Do not use it.
5. **Three candidates.** Invent three different concepts: each a specific real-world source (an object, place, era, material or printed artifact; not an adjective), with colors that fall in the seed's hue slot and real evidence on the object. If a reference photo of the object exists, run `python3 scripts/offpalette.py from-image <file>` and take `h1`/`h2` from the measured colors; the optional Pillow install is the only dependency.
6. **Fonts per candidate.** Prefer families in `src/offpalette/data/fonts.json`; any Google Fonts family works with `--display-meta` and `--text-meta`. One expressive display face with the concept's voice, one quiet text face. Not on the banned list, not in the recent list.
7. **Rank.** Write the candidates as a JSON list (`concept`, `h1`, `h2`, `display`, `text`, optional `ground`, `vibe`, `light`, `display_meta`, `text_meta`) and run `python3 scripts/offpalette.py rank candidates.json --vibe <answer>`. It scores every rule without saving anything. Take the best; if none is valid, change the concepts, not the wording.
8. **Critique.** Answer the five questions in `taste.md` section 6, one line each. If an answer is weak, change the concept.
9. **Build.** `python3 scripts/offpalette.py build --subject "..." --concept "Source - era" --h1 N --h2 N --display "..." --text "..." --ground light|dark --vibe vibrant|balanced|minimal --light warm|cool|neutral --out preview.html`. Exit code 2 means a rule failed: read the reason, change the candidate, run again. Add `--verify-fonts` when online. Add `--accent-tone deep` when the real accent is dark (ink, enamel, stamps); the default accent is light. Pass `--justify "why"` only for a real exception: the object is violet, glows cyan, or its true ground is cream (manila, parchment); the reason is recorded in the result.
10. **Report.** Give the preview path, the roles with hex and OKLCH, the font pair, the CSS variables, any warnings (including color-vision notes), and one line on why the concept fits. Pass the result's `use` and `avoid` lines to whoever builds the page, and never break them yourself.
11. **Export (if asked).** `python3 scripts/offpalette.py export --format css|tailwind|tokens --out <file>` gives 50-900 scales, semantic colors (danger, warning, success, info) and an opposite-ground twin.

## After the page exists
Run `python3 scripts/offpalette.py lint page.html`. It checks gradient text, violet and cream, one italic word in a headline, banned fonts, generic copy, undefined or broken CSS variables, badge pills, left stripes, three identical icon cards, tracked capitals and text under 13px. Fix every FAIL; explain any WARN you keep. `--allow id,id` is only for a documented exception.

## Re-roll
Go back to step 2. History in `~/.local/state/offpalette/history.jsonl` makes the seed avoid used hues and makes `build` reject repeats, so an old result cannot return. `offpalette.py history` lists past results.

## Building a website: hand off to Taste Skill
offpalette decides the look; [Taste Skill](https://www.tasteskill.dev) (`design-taste-frontend`, MIT, by Leon Lin) builds the page: layout, photographs, copy rules and a browser gate at 1440, 768 and 390.
1. Run the flow above to a saved `build` (not `--dry-run`).
2. If Taste Skill is missing, tell the user to run `npx skills add Leonxlnx/taste-skill` (Node 22+ and Chrome, Edge or Chromium).
3. Pick Taste Skill's page kind from the subject: `software`, `gaming`, `product`, `service` or `place`.
4. `python3 scripts/offpalette.py handoff --page <kind> --out brand-block.html`. It calls Taste Skill's `brand` command with the palette (the accent is nudged so button labels reach 4.5:1), then replaces its fonts with the offpalette pair. Minimal vibe sets radius `sharp`, others `soft`.
5. Follow Taste Skill's `SKILL.md` for everything else, using the printed block as the look and skipping its palette and type deal. Its house rules, copy rules, photographs and gate stay authoritative.
6. When the page exists, run `lint` as above.

## Rules
- Roles: dominant, accent, tinted neutral, dark, plus mid and tint. No pure black or white. No gradient unless the concept truly has one.
- The script guarantees 12:1 body text on the ground and 3:1 for display text on the dominant. Never hand-edit hex values afterwards.
- `--light` is the concept's light temperature: warm light gives warm highlights and cool shadows.
- `--dry-run` tests a candidate without recording it.
