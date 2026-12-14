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

Type, checked by `build` against `fonts.json` (class, width, x-height, mood, role):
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

## Install

Copy this folder into your agent's skills folder:

```
git clone https://github.com/<your-username>/offpalette <skills folder>/offpalette
```

Requires Python 3.8 or newer. No packages. The preview loads fonts from Google Fonts, so it needs a network connection to show the real typefaces.

## Use

Ask your agent for a palette, fonts or a brand look, or say "another one" to re-roll. Manual use:

```
python3 scripts/offpalette.py seed
python3 scripts/offpalette.py build --subject "jazz festival" \
  --concept "Reel-to-reel tape box spines - 1960s" --h1 195 --h2 50 \
  --display "Rozha One" --text "Karla" --ground dark --vibe balanced --light warm --out preview.html
python3 scripts/offpalette.py history          # past results
python3 scripts/offpalette.py history --clear  # start fresh
```

`--dry-run` checks a candidate without recording it. `--verify-fonts` confirms each family exists on Google Fonts (needs network).

History is stored in `~/.local/state/offpalette/history.jsonl` (or `$XDG_STATE_HOME`, or `$OFFPALETTE_STATE`).

## Examples

Generated with the commands above. Open the files in `examples/` in a browser:

- `night-shift-bakery.html`: Soviet bread-wrapper labels
- `jazz-festival.html`: reel-to-reel tape box spines
- `dental-clinic.html`: enamel pharmacy signs
- `stoneware-studio.html`: salt-glaze stoneware stamps (minimal vibe)

## Limits

- Hue and font choices come from the agent, so quality depends on the concept it picks. The script blocks repeats and defaults; it cannot judge taste.
- History is local to one machine.
- Font names are only format-checked unless `--verify-fonts` is used. `fonts.json` metadata is approximate; fonts not in it need `--display-meta` / `--text-meta`.

## Tests

```
python3 -m unittest discover -s tests -v
```

## License

MIT
