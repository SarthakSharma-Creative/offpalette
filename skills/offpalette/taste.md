# offpalette: taste

Randomness only decides where to start. Taste decides what survives. Everything here is either enforced by `scripts/offpalette.py` (marked **enforced**) or is a judgment the agent must make and state (marked **judge**).

## 1. Concept craft (judge)
A concept is a physical thing with real colors and real lettering, not a mood.
- Find the object a person touches or sees in this subject's world: a label, ticket, sign, spine, wrapper, gauge, stamp, tile.
- Fix its era and its making method (letterpress, offset, silkscreen, enamel, neon, CRT, typewriter). The method limits the palette honestly: few inks, ink on paper tone, glow on dark.
- Take colors from the object, not from the subject's cliché. Dentist is not teal; bakery is not wheat beige.
- State the default in one line first, then leave it.
- **Swap test:** if the palette and fonts would fit a different subject unchanged, the concept is decoration. Redo it.
- **Evidence test:** name where each of dominant, accent and dark appears on the real object. A color with no place on the object is invented.

## 2. Palette rules
Sources: color-proportion practice (60-30-10, 3-5 core colors, saturation reserved for accents), perceptual color work in OKLCH, and hue-shifting practice from painting and pixel art.
- **Few colors (enforced).** Four core roles (dominant, accent, tinted neutral, dark) plus two supporting tones. No gradient unless the object has one.
- **Proportion (enforced in preview, judge in use).** Ground about 60%, dominant about 30%, accent about 10%. The accent is rare; that is why it works.
- **Saturation belongs to the accent (enforced).** The accent is always the most chromatic role by at least 0.015 chroma; dominant chroma is reduced until it holds.
- **Value gap (enforced).** Dominant and accent differ in lightness by at least 0.12 OKLCH L, so they do not vibrate against each other.
- **Light has a temperature (enforced, judge the choice).** Real surfaces shift hue as they get lighter or darker. `--light warm` (default): highlights drift warm, shadows drift cool. `--light cool` reverses it (fluorescent, sea, night). `--light neutral` disables it. Pick from the concept: tungsten shop sign, warm; hospital corridor, cool.
- **Blues and purples read darker (enforced).** Dominants in the 230-320 degree range are lifted slightly in lightness.
- **Color vision (enforced as a warning).** Dominant, accent and ground are checked under protanopia, deuteranopia and tritanopia; a lightness gap is the fix, never hue alone.
- **Contrast (enforced).** At least 12:1 body text on the ground (production median is above 17:1), 3:1 display text on the dominant. No pure black or white.
- **Real pigments are not neon (judge).** Print and paint colors are slightly dirty. Prefer `muted` unless the object is emissive (neon, LED, CRT) or a loud ink.

## 3. Type rules
Sources: pairing guidance from Google Fonts Knowledge, Adobe, Smashing Magazine, Toptal and SitePoint.
- **Contrast plus one shared trait.** A pair needs a visible difference (classification, width, weight) and a tie (x-height, curves, mood).
- **Same classification needs a reason (enforced).** Two serifs or two sans of the same width, without weight contrast, make typographic mud. A heavy display over a light text face counts as weight contrast.
- **Mood must not clash (enforced).** A formal face with a casual or playful one fails.
- **Body faces are readable (enforced).** Text face class is sans, serif, slab or mono; scripts, blackletter, pixel and display faces are display-only. Body x-height is mid or high.
- **Far x-heights warn (enforced).** If display and text x-heights are two steps apart, a different class and shared mood is required, or the neutral text face gets a size adjustment.
- **One expressive face (judge).** Exactly one face carries the concept. The other stays quiet. A third family only if it has a single job.
- **Era and method pick the class (judge):**

| Object or method | Good display directions |
|---|---|
| Letterpress, circus, wanted posters | slab, fat serif, wood-type feel |
| 1950s-60s enamel signs, packaging | fat-face serif, heavy sans |
| Transit, airport, timetable signage | condensed or wide grotesque, heavy weights |
| Typewriter documents, logs, ledgers | mono, typewriter |
| Screens, arcades, instruments | pixel, mono, wide techno sans |
| Old books, botanical plates, apothecary | old-style or high-contrast serif |

## 4. Vibe (the user's second answer)
The agent asks whether the result should feel **vibrant**, **balanced** or **minimal**. The answer narrows the random start and sets enforced rules.

| | Vibrant | Balanced | Minimal |
|---|---|---|---|
| Chroma | high; accent strongest | moderate dominant, clear accent | low; near-neutral |
| Hue gap, dominant to accent | at least 45 degrees (enforced) | any | at most 60 degrees, one color family (enforced) |
| Accent relations in the seed | complement, split, triad, tetrad | any | same family or analogous |
| Display face | must have character, not neutral (enforced) | any | no script, blackletter, pixel or playful (enforced); heavy faces warn |
| Use | color-block large areas | ground carries it, one big color moment, one accent action | one idea per screen, accent at most once |

## 5. AI-slop tells
Sources: Slopstrap teardown on DEV, Impeccable's catalog of AI-slop patterns, Paralect, bdthemes, Towards AI and Search Engine Journal. Models reproduce the average of what they saw, so each of these reads as unchosen. Specificity beats genericity: real names, real numbers, real objects.

**Enforced by the script**
- Violet/indigo hues (262-312 degrees) as dominant or accent are rejected, since the indigo-to-purple gradient is the best-known tell. Pass `--justify "why"` only when the real object is that color; keep it and give it a job.
- Vibrant color on a dark ground with cyan (180-215 degrees) is rejected as the glowing-accent default, unless justified.
- Cream and beige grounds are avoided: a neutral that would land in the cream zone (55-105 degrees) is tinted from another family.
- Inter, Roboto, Arial, Poppins, Space Grotesk, DM Sans, Playfair Display and similar defaults are banned. Favorites of AI landing pages (Instrument Serif, Fraunces, DM Serif Display, Syne, Space Mono, Bricolage Grotesque, JetBrains Mono) warn.
- The build result carries an `avoid` list for whatever gets built with the palette.

**The `avoid` list (judge, applies to anything built from the result)**
- No gradient text. Emphasis comes from weight, size or spacing, not a color wash.
- No single italic serif word inside a sans headline, repeated in each heading, and no marker underline. No italic serif as the whole hero either: set it roman, or use a non-serif display face.
- No eyebrow or badge pills, emoji as icons, fake status dots, shimmer buttons, glass on glass.
- No row of three identical rounded icon cards, and no default hero, three features, testimonials, CTA, footer rhythm. Let the subject's one question shape the page.
- No left-border accent stripes on cards, no extreme radius with soft shadow on everything, no bento grid by default, no striped gradient decoration.
- No generic SaaS copy (streamline, empower, supercharge, seamless, world-class, enterprise-grade) and no "Welcome to our bakery." Say what the thing literally does, with real specifics.
- Display faces only at display size. Bold serif for every headline and slab serif as a "tech" signal are both conventions, not choices.
- Do not trade slop for another default: a cream background and an italic serif do not fix a page that has nothing specific to say.

## 6. Critique before building (judge)
Answer in one line each, then build:
1. What is the default, and how does this differ?
2. Where does each core color appear on the real object?
3. What does the display face carry (era, material, voice)?
4. Swap test: would this fit another subject unchanged?
5. Slop scan: does anything on the `avoid` list appear? If yes, remove it before showing.

## 8. What the reference corpus shows
`offpalette inspire` and `rank` use measurements of 115 real design systems (voltagent/awesome-design-md, MIT; see `THIRD_PARTY_NOTICES.md`). These are production sites, not award winners: Awwwards has no open dataset and does not permit scraping, so it is not part of the data. Rebuild the numbers with `tools/build_references.py`. What the data says, and what the skill does about it:
- **Inter is everywhere.** 24 of 115 systems (21%) use it, which is why it is banned and why a face missing from the corpus earns a small bonus in `rank`.
- **Body text is high contrast.** Median 17.9:1, fifth percentile 13.6:1. The palette generator now guarantees at least 12:1 (it used to be 7:1).
- **Canvases are almost neutral.** Median ground chroma 0.0, 95th percentile 0.008. A tinted ground (manila, parchment) is a deliberate choice, not the default; the cream-ground rule and `--justify` already treat it that way.
- **One family is normal.** 61% use a single typeface for display and body, so a single-family build is allowed when the family's role is `both`; contrast then comes from weight, size and spacing.
- **Dark grounds are the minority** (17%), so dark is an expressive choice that should be earned by the concept.
- **Accent volume.** Median brand-color chroma 0.154, 95th percentile 0.241. An accent louder than that is flagged as a note.
- **Vibe mix.** 50% vibrant, 6% balanced, 43% minimal by primary-color chroma.

Use the corpus to learn structure (how one action color is held against a near-neutral ground), never to copy a brand's colors or fonts.

## 7. Taste Skill alignment
[Taste Skill](https://www.tasteskill.dev) (MIT, Leon Lin) is the companion that builds the page. The two share these rules, so a handed-off palette passes its checks:
- Violet and lavender are never used (Taste Skill turns hues of about 270-330 degrees to blue or rose; offpalette rejects 262-330).
- Reading text is 16px or larger with strong contrast, nothing is under 13px, labels are sentence case, and italic is for quotes and attributions only.
- Cyan glows and shader effects belong to tech pages, not to a bakery or a clinic.
Where they differ, offpalette owns palette and fonts; Taste Skill owns layout, copy, photographs and the browser gate. `handoff` passes the colors through Taste Skill's `brand` command and replaces its font library pick with the offpalette pair.

## 9. Extending the font table
`src/offpalette/data/fonts.json` holds `[class, width, x-height, mood, role]` per family. Values are approximate; check a specimen. For a font not listed, pass `--display-meta` and `--text-meta` (for example `class=serif,width=normal,xh=low,mood=formal`). Add verified entries by pull request.

## Sources
- Google Fonts Knowledge, typeface pairing and x-height: fonts.google.com/knowledge
- Adobe Design, "Three secrets to font pairing": adobe.design/ideas/three-secrets-to-font-pairing
- Smashing Magazine, "Best Practices Of Combining Typefaces": smashingmagazine.com/2010/11/best-practices-of-combining-typefaces
- Toptal, font combinations: toptal.com/designers/typography/font-combinations
- Adobe Express, common color theory mistakes: adobe.com/express/learn/blog/common-color-theory-mistakes
- Nielsen Norman Group, color to enhance design: nngroup.com/articles/color-enhance-design
- Design Axioms, hue shifting: design-axioms.github.io/color/concepts/hue-shifting.html
- Taste Skill, design skill for AI coding agents: tasteskill.dev (github.com/Leonxlnx/taste-skill)
- DEV Community, "How to Make Your Website Not Look AI-Generated" (Slopstrap tells): dev.to/alanwest
- Impeccable, catalog of AI-slop patterns: impeccable.style/slop
- Paralect, "Signs of AI slop in design": paralect.com/blog/signs-of-ai-slop-in-design
- NASA Earth Observatory, Elegant Figures (lightness as the strongest channel): earthobservatory.nasa.gov/blogs/elegantfigures
