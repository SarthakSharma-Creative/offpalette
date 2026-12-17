# offpalette

An agent skill that gives any subject an original color palette and font pair, with a preview page, and never repeats an earlier result.

AI palettes look alike because the model picks the most likely option at every step: Inter, a purple-blue gradient, teal on white. offpalette makes the agent name that default, reject it, and build from a concrete real-world source instead, such as 1970s Soviet bread-wrapper labels or reel-to-reel tape box spines.

## How it works

The agent invents a new concept for each subject, so there is no fixed concept list. A small script keeps it honest:

| Step | Who | What |
|---|---|---|
| Ask | agent | Asks what it is for, and whether it should feel vibrant, balanced or minimal |
| `seed` | script | Returns a free hue slot (away from recent results), an accent relation that fits the vibe, and the ground |
| Concept and fonts | agent | Names the default, rejects it, invents a specific real-world source and a Google Fonts pair |
| `build` | script | Rejects repeats and banned fonts, builds the OKLCH palette, checks contrast, writes the preview |

`build` exits with code 2 and a reason when a result repeats history:

- concept sharing half its words with an earlier one
- dominant hue within 20 degrees of the last 8 results
- a font used in the last 6 results
- a banned default font (Inter, Roboto, Arial, Poppins, Space Grotesk and others)

Roles: dominant, accent, tinted neutral, dark, plus mid and tint. Body text on the ground is guaranteed 7:1 and display text on the dominant 3:1. Out-of-gamut colors are reduced in chroma, not clipped.

## Taste

Random seeds only decide where to start. Taste is enforced. The rules come from researched pairing and color practice and are written down in `taste.md` with sources.

Type, checked by `build` against `src/offpalette/data/fonts.json` (class, width, x-height, mood, role):
- a display face and a text face need visible contrast plus one shared trait
- same classification and width without weight contrast is rejected as typographic mud
- formal faces cannot pair with casual or playful ones
- scripts, blackletter, pixel and display faces cannot set body text; body x-height must be mid or high

Color, built into the palette generator:
- saturation is reserved for the accent, which is always the most chromatic role
- dominant and accent differ in lightness by at least 0.12 so they do not vibrate
- light has a temperature (`--light warm|cool|neutral`): highlights and shadows shift hue the way real surfaces do
- blues and purples are lifted in lightness because they read darker
- the preview shows the 60 / 30 / 10 proportion of ground, dominant and accent

Vibe narrows the start and sets rules. Vibrant needs a hue gap of at least 45 degrees and a display face with character. Minimal keeps color in one family (at most 60 degrees apart), rejects decorative or playful display faces, and renders a quieter preview.

Anti-slop, from research on what makes pages read as AI-made:
- violet/indigo hues (262-312), cyan glow on dark, and cream-beige grounds are rejected or avoided; `--justify` allows a deliberate exception
- Inter, Roboto, Poppins and similar defaults are banned; AI-landing favorites such as Instrument Serif and Fraunces warn
- every result carries an `avoid` list: no gradient text, no single italic serif word in a sans headline, no badge pills or emoji icons, no row of three identical cards, no left-border stripes, no generic SaaS copy

Judgment calls (concept craft, the swap test, the evidence test) are in `taste.md` and are part of the agent's flow.

## Build a website with Taste Skill

offpalette pairs with [Taste Skill](https://www.tasteskill.dev) by Leon Lin (MIT), which builds the page: layout, photographs, copy rules and a browser check at desktop, tablet and phone widths. offpalette decides the look; Taste Skill builds it.

```
npx skills add Leonxlnx/taste-skill           # needs Node 22+ and Chrome, Edge or Chromium
offpalette build ...       # saves the palette and fonts
offpalette handoff --page place --out brand-block.html
```

`handoff` runs Taste Skill's own `brand` command with your colors (the accent is the role that holds 3:1 on the ground), then swaps in your fonts, since Taste Skill's type library is fixed. If Taste Skill is not found, it prints the command and the install line. Page kinds: `software`, `gaming`, `product`, `service`, `place`. offpalette contains no Taste Skill code.

## Taste from data

`offpalette inspire --vibe vibrant --hue 250` lists real production design systems with the same vibe, from a measured corpus of 115 systems (voltagent/awesome-design-md, MIT). `rank` and `build` compare your result with it: an accent louder than 95% of the corpus, or a display font used by many production systems, shows up as a note. The measurements also set the floor for body-text contrast (12:1) and allow single-family systems, since 61% of the corpus uses one family. The corpus is production sites, not award winners; Awwwards has no open dataset. Rebuild it with `python3 tools/build_references.py <clone of awesome-design-md>`.

## More commands

```
offpalette inspire --vibe minimal --ground light   # real systems to study
offpalette rank candidates.json --vibe balanced   # score several concepts, save nothing
offpalette from-image reference.jpg               # hue evidence from a photo (needs Pillow)
offpalette export --format tailwind --out tailwind.config.js   # or css, tokens
offpalette lint page.html                         # AI-slop tells in a finished page
```

- **rank** scores each candidate on every rule, distance from recent results, font-pair strength, vibe fit, contrast and color-vision safety, then names the best.
- **export** writes 50-900 tonal scales for every role, semantic colors (danger, warning, success, info) kept in the palette's family, an opposite-ground twin, and fonts. Formats: CSS variables, Tailwind config, W3C design tokens (readable by Tokens Studio for Figma).
- **lint** flags gradient text, violet and cream, one italic word in a headline, banned fonts, generic copy, undefined CSS variables, markup leaked into CSS, badge pills, left stripes, three identical icon cards, tracked capitals and tiny text, with line numbers. Exit code 1 on any FAIL. The shipped examples pass.
- Every build also checks that dominant, accent and ground stay distinguishable under protanopia, deuteranopia and tritanopia.

## Install

```
pipx install git+https://github.com/<your-username>/offpalette     # the `offpalette` command
npx skills add <your-username>/offpalette                          # the agent skill (self-contained)
offpalette doctor                                                  # checks your setup
```

Copy this folder into your agent's skills folder:

```
git clone https://github.com/<your-username>/offpalette <skills folder>/offpalette
```

Requires Python 3.9 or newer. No packages (Pillow is optional, for `from-image`). The preview loads fonts from Google Fonts, so it needs a network connection to show the real typefaces.

## Use

Ask your agent for a palette, fonts or a brand look, or say "another one" to re-roll. Manual use:

```
offpalette seed
offpalette build --subject "jazz festival" \
  --concept "Reel-to-reel tape box spines - 1960s" --h1 195 --h2 50 \
  --display "Rozha One" --text "Karla" --ground dark --vibe balanced --light warm --out preview.html
offpalette history          # past results
offpalette history --clear  # start fresh
offpalette handoff --page place   # feed the last result to Taste Skill
```

`--dry-run` checks a candidate without recording it. `--verify-fonts` confirms each family exists on Google Fonts (needs network).

History is stored in `~/.local/state/offpalette/history.jsonl` (or `$XDG_STATE_HOME`, or `$OFFPALETTE_STATE`).

## Examples

Open `examples/index.html` for the gallery. Each demo is a real run, reproducible with `python3 tools/build_examples.py`:

- `night-shift-bakery`: Soviet bread-wrapper labels (vibrant)
- `jazz-festival`: reel-to-reel tape box spines (balanced, dark)
- `dental-clinic`: enamel pharmacy signs (balanced, cool light)
- `stoneware-studio`: salt-glaze stoneware stamps (minimal)
- `tool-library`: typed loan cards, plus `tool-library-site/`, a real page built with the handed-off palette (it needs `--allow cream-ground` because manila really is cream)
- `record-shop`: kraft record-sleeve catalogue stamps (balanced, cool light)

## Limits

- Hue and font choices come from the agent, so quality depends on the concept it picks. The script blocks repeats and defaults; it cannot judge taste.
- History is local to one machine.
- Font names are only format-checked unless `--verify-fonts` is used. `src/offpalette/data/fonts.json` metadata is approximate; fonts not in it need `--display-meta` / `--text-meta`.

## Tests

```
python3 -m unittest discover -s tests -v
```

62 tests run in about five seconds. An optional end-to-end test hands three palettes to Taste Skill and runs its browser gate; see `CONTRIBUTING.md`.

## License

MIT
