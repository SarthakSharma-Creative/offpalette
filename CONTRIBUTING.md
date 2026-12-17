# Contributing

```
python3 -m unittest discover -s tests -v
```

**Add or correct a font** in `src/offpalette/data/fonts.json`: `[class, width, x-height, mood, role]`. Check a specimen first and say what you checked in the pull request. Classes: sans, serif, slab, mono, script, blackletter, pixel. Widths: condensed, normal, wide. X-height: low, mid, high. Moods: formal, casual, playful, bold, technical, warm, neutral, historical. Roles: display, text, both.

**Add a lint rule** in `scripts/lint.py`: give it an id and a severity (FAIL only when it is unambiguous), cite where the tell is documented in `taste.md`, and add one passing and one failing test. Shipped examples must stay clean (`tests/test_offpalette.py` checks this).

**Change a threshold** (hue gaps, cream zone, contrast): include before and after results on at least five subjects.

**End-to-end gate** (optional): `TASTE_SKILL_DIR=<folder with scripts/consistency.mjs> CHROME_PATH=<chrome> python3 -m unittest tests.test_taste_gate`. It hands three palettes to Taste Skill and runs its browser checks. Needs Node 22+.

No dependencies in the scripts except optional Pillow for `from-image`. Keep it that way.
