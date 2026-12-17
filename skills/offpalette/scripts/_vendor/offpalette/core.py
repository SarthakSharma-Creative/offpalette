#!/usr/bin/env python3
"""offpalette: original palettes and font pairs that never repeat. Standard library only."""
import argparse
import html
import json
import math
import os
import random
import re
import signal
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.0.0"
ST = os.environ.get("OFFPALETTE_STATE") or os.path.join(
    os.environ.get("LOCALAPPDATA") if os.name == "nt" and os.environ.get("LOCALAPPDATA") else os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")), "offpalette")
HF = os.path.join(ST, "history.jsonl")
BAN = {"inter", "roboto", "arial", "poppins", "space grotesk", "open sans", "lato", "montserrat",
       "helvetica", "helvetica neue", "system-ui", "sf pro", "segoe ui", "dm sans",
       "plus jakarta sans", "manrope", "nunito", "raleway", "playfair display", "source sans pro"}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fonts.json"), encoding="utf-8") as _f:
        FONTS = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}
except (OSError, ValueError):
    FONTS = {}
def load_config():
    """Optional team config: ./offpalette.config.json, $OFFPALETTE_CONFIG or ~/.config/offpalette/config.json.
    Keys: banned_fonts, overused_fonts, extra_fonts {name: [class, width, xheight, mood, role]}, generic_phrases, lint_allow."""
    paths = [os.environ.get("OFFPALETTE_CONFIG"), os.path.join(os.getcwd(), "offpalette.config.json"),
             os.path.join(os.path.expanduser("~"), ".config", "offpalette", "config.json")]
    for pth in paths:
        if pth and os.path.isfile(pth):
            try:
                with open(pth, encoding="utf-8") as f:
                    cfg = json.load(f)
                return pth, cfg if isinstance(cfg, dict) else {}
            except (OSError, ValueError):
                return pth, {"_error": "unreadable or invalid JSON"}
    return None, {}


CONFIG_PATH, CONFIG = load_config()
BAN |= {str(x).lower() for x in CONFIG.get("banned_fonts", [])}
for _k, _v in (CONFIG.get("extra_fonts") or {}).items():
    if isinstance(_v, list) and len(_v) == 5:
        FONTS[_k] = _v
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "references.json"), encoding="utf-8") as _r:
        REFS = json.load(_r)
except (OSError, ValueError):
    REFS = {"stats": {}, "systems": []}
XH = {"low": 0, "mid": 1, "high": 2}
BODY_CLASSES = {"sans", "serif", "slab", "mono"}
OVERUSED = {"instrument serif", "fraunces", "dm serif display", "syne", "space mono", "bricolage grotesque", "jetbrains mono"}
OVERUSED |= {str(x).lower() for x in CONFIG.get("overused_fonts", [])}
VIBES = ("vibrant", "balanced", "minimal")
REL = {"vibrant": ["complement", "split-complement", "triad", "tetrad (90 deg)"],
       "balanced": ["complement", "split-complement", "near-clash (30-50 deg)", "triad", "same family, far lightness"],
       "minimal": ["same family, far lightness", "analogous (20-40 deg)"]}
DO_NOT = [
    "no gradient text on headlines; use one solid color",
    "no purple/indigo/violet gradient hero and no cyan glow on dark",
    "no single italic serif word inside a sans headline, no marker underline, and no italic serif as the whole hero; set it roman",
    "no eyebrow or badge pills, no emoji as icons, no fake status dots",
    "no row of three identical rounded icon cards; no default hero > 3 features > testimonials > CTA rhythm",
    "no left-border accent stripes on cards, no glass on glass, no bento grid by default, no soft shadow plus big radius on everything",
    "no generic SaaS copy (streamline, empower, supercharge, seamless, world-class); say what the thing literally does",
    "display faces only at display size (24px or larger); one expressive face only",
    "sentence-case labels, no tracked capitals or small caps; italic only for quotes and attributions",
    "reading text 16px or larger, nothing under 13px"]
USE = {"vibrant": "Color-block large areas. Let the accent appear in several places, but never as text on the dominant below 3:1.",
       "balanced": "Ground carries the page, dominant owns one big moment, accent marks the one action per screen.",
       "minimal": "One idea per screen. Ground and dark do the work; dominant appears as a rule, a block or one word of color; accent at most once per screen."}
STOP = {"the", "of", "a", "an", "and", "s", "in", "for", "from"}


SCHEMA = 1


def jprint(d, indent=1):
    """All machine-readable output carries a schema number so scripts can rely on the shape."""
    print(json.dumps({"schema": SCHEMA, **d} if isinstance(d, dict) else d, indent=indent, ensure_ascii=False))


def history(n=None):
    try:
        with open(HF, encoding="utf-8") as f:
            rows = []
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue  # a half-written or damaged line never breaks the tool
                if isinstance(r, dict) and all(k in r for k in ("concept", "h1", "display", "text")):
                    rows.append(r)
    except OSError:
        rows = []
    return rows[-n:] if n else rows


def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def oklch_to_lin(L, c, h):
    h = math.radians(h)
    a, b = c * math.cos(h), c * math.sin(h)
    l = (L + .3963377774 * a + .2158037573 * b) ** 3
    m = (L - .1055613458 * a - .0638541728 * b) ** 3
    s = (L - .0894841775 * a - 1.291485548 * b) ** 3
    return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
            -.0041960863 * l - .7034186147 * m + 1.707614701 * s]


def color(L, c, h):
    """OKLCH -> in-gamut sRGB. Chroma is reduced until the color fits."""
    h %= 360
    v, k = oklch_to_lin(L, c, h), 0
    while not all(-.001 <= x <= 1.001 for x in v) and k < 120:
        c *= .96
        v, k = oklch_to_lin(L, c, h), k + 1
    enc = lambda x: 12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055
    hx = "#" + "".join("%02x" % round(enc(min(1, max(0, x))) * 255) for x in v)
    return {"hex": hx, "oklch": "oklch(%.2f %.3f %d)" % (L, c, round(h) % 360)}


def lum(hx):
    v = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def toks(s):
    return set(re.findall(r"[a-z0-9]+", s.lower())) - STOP


def similar(a, b):
    x, y = toks(a), toks(b)
    return a.strip().lower() == b.strip().lower() or (bool(x | y) and len(x & y) / len(x | y) >= .5)


def font_meta(name, override):
    """Return dict(class,width,xh,mood,role) from fonts.json or a 'k=v,k=v' override."""
    if override:
        m = dict(kv.split("=", 1) for kv in override.split(",") if "=" in kv)
        base = FONTS.get(name, ["", "normal", "", "neutral", "both"])
        return {"class": m.get("class", base[0]), "width": m.get("width", base[1]), "xh": m.get("xh", base[2]),
                "mood": m.get("mood", base[3]), "role": m.get("role", base[4])}
    v = FONTS.get(name)
    return None if not v else dict(zip(("class", "width", "xh", "mood", "role"), v))


def taste_fonts(d, t, dm, tm):
    """Pairing rules from type-pairing practice. Returns (failures, warnings)."""
    bad, warn = [], []
    if not dm or not dm.get("class") or not dm.get("xh"):
        return ["unknown display font %s: pass --display-meta class=..,width=..,xh=..,mood=.." % d], []
    if not tm or not tm.get("class") or not tm.get("xh"):
        return ["unknown text font %s: pass --text-meta class=..,width=..,xh=..,mood=.." % t], []
    if tm["role"] == "display":
        bad.append("%s is a display face and cannot set body text" % t)
    if dm["role"] == "text":
        bad.append("%s is a text face; the display slot needs a face with character" % d)
    if tm["class"] not in BODY_CLASSES:
        bad.append("text face class '%s' is not readable at small sizes" % tm["class"])
    if XH.get(tm["xh"], 1) == 0:
        bad.append("text face has a low x-height; body text needs mid or high")
    same_class = dm["class"] == tm["class"]
    if same_class and dm["width"] == tm["width"] and dm["mood"] != "bold":
        bad.append("same classification and width with no weight contrast: typographic mud")
    clash = {dm["mood"], tm["mood"]}
    if "formal" in clash and clash & {"casual", "playful"}:
        bad.append("formal and casual/playful moods clash")
    gap = abs(XH.get(dm["xh"], 1) - XH.get(tm["xh"], 1))
    if gap == 2:
        if tm["mood"] != "neutral" and dm["mood"] != tm["mood"] and not same_class:
            bad.append("no shared trait: x-heights far apart and moods differ")
        else:
            warn.append("x-heights are far apart; set the text face about 5-10% larger or the display smaller")
    if dm["mood"] == tm["mood"] and not same_class:
        warn.append("strong pair: classification contrast with a shared mood")
    return bad, warn


def slop_checks(a, d, vibe):
    """Palette-level AI tells. Returns (failures, notes). --justify allows a deliberate exception."""
    bad, notes = [], []
    zone = lambda h: 262 <= h % 360 <= 330
    if (zone(a.h1) or zone(a.h2)) and not a.justify:
        bad.append("slop: hues 262-330 are the violet/indigo/lavender AI default; choose a real-object color or pass --justify 'why'")
    if a.ground == "dark" and vibe == "vibrant" and any(180 <= h % 360 <= 215 for h in (a.h1, a.h2)) and not a.justify:
        bad.append("slop: cyan on dark with vibrant color reads as the glowing-accent AI default; pass --justify 'why' if the object truly glows")
    if a.justify:
        notes.append("justified exception: " + a.justify)
    return bad, notes


def taste_vibe(a, vibe, dm):
    bad, warn = [], []
    gap = hue_dist(a.h1, a.h2)
    if vibe == "vibrant":
        if gap < 45:
            bad.append("vibrant needs real color contrast: dominant and accent hues at least 45 degrees apart")
        if dm["mood"] == "neutral":
            bad.append("vibrant needs a display face with character, not a neutral one")
    if vibe == "minimal":
        if gap > 60:
            bad.append("minimal keeps color in one family: dominant and accent hues at most 60 degrees apart")
        if dm["class"] in ("script", "blackletter", "pixel") or dm["mood"] == "playful":
            bad.append("minimal cannot use a decorative or playful display face")
        if dm["mood"] == "bold":
            warn.append("heavy display face in a minimal piece: give it a lot of empty space")
    return bad, warn


def toward(h, t, deg):
    d = ((t - h + 540) % 360) - 180
    return h + max(-deg, min(deg, d))


def corpus_fit(P, display):
    """Compare a palette and display face with the measured reference corpus. Returns (score delta, notes)."""
    st = REFS.get("stats") or {}
    if not st:
        return 0, []
    notes, delta = [], 0
    ac = float(P["accent"]["oklch"].split()[1])
    hi = (st.get("primary_C") or {}).get("p95")
    if hi is not None and ac > hi:
        notes.append("accent chroma %.2f is louder than 95%% of the %d reference systems (p95 %.2f)" % (ac, st["n"], hi))
    n = (st.get("font_count") or {}).get(display, 0)
    if n >= 3:
        notes.append("%s is used by %d of %d production systems; it is a common choice" % (display, n, st["n"]))
        delta -= 3
    elif n == 0:
        delta += 3
        notes.append("%s does not appear in the %d reference systems: a rarer choice" % (display, st["n"]))
    return delta, notes


def cmd_inspire(a):
    """Show real production systems that share the vibe, so the agent studies structure, not copies."""
    sys_ = REFS.get("systems") or []
    if not sys_:
        fail("reference data is missing; run tools/build_references.py")
    pick = [r for r in sys_ if (not a.vibe or r["vibe"] == a.vibe) and (not a.ground or r["ground"] == a.ground)]
    key = (lambda r: hue_dist(r["primary_h"], a.hue)) if a.hue is not None else (lambda r: r["slug"])
    pick = sorted(pick, key=key)[:a.limit]
    st = REFS["stats"]
    jprint({"ok": True, "source": REFS.get("source"), "matches": pick,
            "benchmarks": {"systems": st["n"], "body_text_contrast_median": st["ink_contrast"]["p50"],
                           "body_text_contrast_p5": st["ink_contrast"]["p5"], "dark_ground_share": st["dark_share"],
                           "single_family_share": st["same_family_share"], "vibe_share": st["vibe_share"],
                           "most_common_fonts": dict(list(st["font_count"].items())[:5])},
            "how_to_use": "Study how these systems hold one dominant action color, near-neutral canvases and high text contrast. Take a structural lesson, never their colors or fonts."})


def cmd_seed(a):
    vibe = a.vibe or random.choice(VIBES)
    rows = history(10)
    used = [r["h1"] for r in rows]
    pick = next((h for h in (random.uniform(0, 360) for _ in range(500))
                 if all(hue_dist(h, u) >= 35 for u in used)), random.uniform(0, 360))
    jprint({
        "nonce": "%06x" % random.getrandbits(24),
        "hue_slot": [round((pick - 18) % 360), round((pick + 18) % 360)],
        "vibe": vibe,
        "accent_relation": random.choice(REL[vibe]),
        "ground": random.choices(["light", "dark"], [65, 35] if vibe == "minimal" else [50, 50])[0],
        "mood": "loud" if vibe == "vibrant" else "muted",
        "recent_concepts": [r["concept"] for r in rows],
        "recent_fonts": sorted({f for r in rows[-6:] for f in (r["display"], r["text"])}),
        "banned_fonts": sorted(BAN)})


def font_exists(name):
    """True/False if reachable, None if offline."""
    url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(name)
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=6)
        return True
    except urllib.error.HTTPError:
        return False
    except Exception:
        return None


def fail(msg):
    jprint({"ok": False, "reason": msg})
    sys.exit(2)


def make_palette(a, rng):
    j = lambda x: rng.uniform(-x, x)
    dark = a.ground == "dark"
    vibe = getattr(a, "vibe", None) or ("vibrant" if getattr(a, "mood", "muted") == "loud" else "balanced")
    light = getattr(a, "light", "warm")
    hi_t, lo_t = {"warm": (70, 255), "cool": (255, 70)}.get(light, (None, None))
    sh = lambda h, t, deg: h if t is None else toward(h, t, deg)
    chroma = lambda c: float(c["oklch"].split()[1])
    dl = (.5 if dark else .6) + j(.04)
    if 230 <= a.h1 <= 320:
        dl += .04  # blues and purples read darker at equal lightness
    dc0, ac0 = {"vibrant": (.17, .22), "balanced": (.11, .16), "minimal": (.06, .11)}[vibe]
    dc, ac = dc0 + j(.012), ac0 + j(.012)
    deep = getattr(a, "accent_tone", "light") == "deep"  # ink, enamel and stamps are dark accents
    al = (.48 if deep else .8) + j(.04)
    if abs(al - dl) < .12:
        al = dl - .14 if deep else (dl + .14 if dl < .7 else dl - .14)
    acc = color(al, ac, a.h2)
    dom, k = color(dl, dc, a.h1), 0
    while chroma(dom) > chroma(acc) - .015 and dc > .05 and k < 25:  # saturation belongs to the accent
        dc, k = dc * .93, k + 1
        dom = color(dl, dc, a.h1)
    nh = sh(a.h1 + j(10), hi_t, 18) % 360
    if 52 <= nh <= 108 and not getattr(a, "justify", None):  # cream/beige is the AI-default ground: tint the paper from another family (margin covers rounding)
        nh = (a.h2 if not 52 <= a.h2 % 360 <= 108 else a.h1 - 60) % 360
        if 52 <= nh <= 108:
            nh = (nh + 140) % 360
    neu = color(.95 + j(.01), .022 + j(.005), nh)
    L = .22 + j(.03)
    drk = color(L, .045, sh(a.h1 + j(6), lo_t, 20))
    while contrast(drk["hex"], neu["hex"]) < 12 and L > .04:
        L -= .02
        drk = color(L, .045, sh(a.h1, lo_t, 20))
    best = lambda d: max(contrast(neu["hex"], d["hex"]), contrast(drk["hex"], d["hex"]))
    step = 0
    while best(dom) < 3 and step < 20:
        dl += .02 if lum(dom["hex"]) < .2 else -.02
        dom, step = color(dl, dc, a.h1), step + 1
    mid = color(.38 if dark else .72, .07, a.h1 + 30)
    tint = color(.3 if dark else .88, .04, a.h2)
    return {"dominant": dom, "accent": acc, "neutral": neu, "dark": drk, "mid": mid, "tint": tint}


def evaluate(a, rows, verify=False):
    """Run every rule on a candidate without side effects. Returns errors, warnings and the palette."""
    errs, tw, warn = [], [], []
    d, t = a.display.strip(), a.text.strip()
    a.vibe = a.vibe or ("vibrant" if a.mood == "loud" else "balanced")
    a.mood = "loud" if a.vibe == "vibrant" else "muted"
    if not (0 <= a.h1 < 360 and 0 <= a.h2 < 360):
        return {"errors": ["hues must be in 0..359"], "taste": [], "warnings": [], "palette": None}
    for f in (d, t):
        if f.lower() in BAN:
            errs.append("banned font: " + f)
        if not re.fullmatch(r"[A-Za-z0-9 ]{2,40}", f):
            errs.append("font names must be plain Google Fonts family names: " + f)
    dm, tm = font_meta(d, a.display_meta), font_meta(t, a.text_meta)
    if d.lower() == t.lower():
        # 61% of production systems use one family; allowed when the family is built for both roles
        if not dm or dm.get("role") != "both":
            errs.append("display and text font must differ, unless the family's role is 'both' (see fonts.json)")
        bad = [] if dm and dm.get("class") in BODY_CLASSES and XH.get(dm.get("xh"), 1) > 0 else ["single-family system needs a readable family (sans, serif, slab or mono; x-height mid or high)"]
        tw = ["single-family system: build contrast with weight, size and spacing, not a second face"]
    else:
        bad, tw = taste_fonts(d, t, dm, tm)
    vb, vw = taste_vibe(a, a.vibe, dm) if dm else ([], [])
    sb, sn = slop_checks(a, d, a.vibe)
    errs += ["taste: " + m for m in bad + vb + sb]
    tw += vw + sn
    for f in (d, t):
        if f.lower() in OVERUSED:
            tw.append("%s is a favorite of AI landing pages; keep it roman, never as an italic accent word" % f)
    for r in rows:
        if similar(r["concept"], a.concept):
            errs.append("concept too close to earlier: " + r["concept"])
    for r in rows[-8:]:
        if hue_dist(a.h1, r["h1"]) < 20:
            errs.append("dominant hue within 20 deg of a recent result (%d)" % r["h1"])
    recent = {f.lower() for r in rows[-6:] for f in (r["display"], r["text"])}
    errs += ["font used in a recent result: " + f for f in (d, t) if f.lower() in recent]
    if verify:
        errs += ["not a Google Fonts family: " + f for f in (d, t) if font_exists(f) is False]
    rng = random.Random(a.seed) if getattr(a, "seed", None) is not None else random.Random()
    P = make_palette(a, rng)
    dark = a.ground == "dark"
    bg, fg = (P["dark"], P["neutral"]) if dark else (P["neutral"], P["dark"])
    n, k, dh, ac = (P[x]["hex"] for x in ("neutral", "dark", "dominant", "accent"))
    ratios = {"text_on_ground": round(contrast(fg["hex"], bg["hex"]), 1),
              "neutral_on_dominant": round(contrast(n, dh), 1),
              "dark_on_dominant": round(contrast(k, dh), 1),
              "dark_on_accent": round(contrast(k, ac), 1)}
    if max(ratios["neutral_on_dominant"], ratios["dark_on_dominant"]) < 4.5:
        warn.append("text on the dominant color passes only for large text (3:1); do not use it for body copy")
    if ratios["dark_on_accent"] < 4.5:
        warn.append("accent buttons need neutral label text instead of dark")
    return {"errors": errs, "taste": tw, "warnings": warn, "palette": P, "ratios": ratios, "bg": bg, "fg": fg,
            "dm": dm, "tm": tm, "d": d, "t": t}


def cmd_build(a):
    ev = evaluate(a, history(), a.verify_fonts)
    if ev["errors"]:
        fail("; ".join(ev["errors"]))
    P, bg, fg, d, t, ratios, dm = ev["palette"], ev["bg"], ev["fg"], ev["d"], ev["t"], ev["ratios"], ev["dm"]
    css = ":root{\n" + "".join("  --%s: %s; /* %s */\n" % (x, v["hex"], v["oklch"]) for x, v in P.items()) + \
          "  --font-display: '%s', %s;\n  --font-text: '%s', %s;\n}" % (d, font_stack((dm or {}).get("class")), t, font_stack((ev["tm"] or {}).get("class", "sans")))
    if not a.dry_run:
        os.makedirs(ST, exist_ok=True)
        with open(HF, "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": int(time.time()), "subject": a.subject, "concept": a.concept,
                                "h1": a.h1, "h2": a.h2, "display": d, "text": t,
                                "ground": a.ground, "vibe": a.vibe, "dclass": (dm or {}).get("class", ""), "tclass": (ev["tm"] or {}).get("class", "sans"),
                                "palette": {k: v["hex"] for k, v in P.items()}}) + "\n")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(preview(a, P, bg, fg, d, t, ratios))
    from .tokens import cvd_report
    _d, corpus_notes = corpus_fit(P, d)
    jprint({"ok": True, "saved": not a.dry_run, "concept": a.concept, "ground": a.ground,
                      "palette": P, "fonts": {"display": d, "text": t}, "contrast": ratios,
                      "color_vision": cvd_report(P), "corpus": corpus_notes,
                      "vibe": a.vibe, "avoid": DO_NOT, "use": USE[a.vibe],
                      "taste": {"fonts": ev["taste"], "light": a.light, "proportion": "ground 60 / dominant 30 / accent 10"},
                      "warnings": ev["warnings"], "css": css, "preview": a.out})


def preview(a, P, bg, fg, d, t, rt):
    e, q = html.escape, urllib.parse.quote_plus
    H = {x: v["hex"] for x, v in P.items()}
    on_dom = H["neutral"] if rt["neutral_on_dominant"] >= rt["dark_on_dominant"] else H["dark"]
    on_acc = H["dark"] if rt["dark_on_accent"] >= 4.5 else H["neutral"]
    title = e(a.concept.split(" - ")[0])
    dcls, tcls = (font_meta(d, a.display_meta) or {}).get("class"), (font_meta(t, a.text_meta) or {}).get("class", "sans")
    mini = a.vibe == "minimal"
    big = next((H[x] for x in ("dominant", "accent") if contrast(H[x], bg["hex"]) >= 3), fg["hex"])
    sw = "".join('<div style="background:%s;color:%s"><i>%s</i><b>%s</b><span>%s</span></div>' % (
        v["hex"], H["dark"] if lum(v["hex"]) > .3 else H["neutral"], x, v["hex"], v["oklch"]) for x, v in P.items())
    grain = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'>"
             "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2'/>"
             "<feColorMatrix values='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 .5 0'/></filter>"
             "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")")
    min_css = (".hero{background:%s;color:%s;min-height:62vh}.hero:after{display:none}.band{display:none}h1{margin:4vw 0 2vw}.hero .rule{height:6px;width:96px;background:%s;margin-bottom:6vw}" % (bg["hex"], fg["hex"], H["dominant"])) if mini else ""
    rule = '<div class="rule"></div>' if mini else ""
    return f'''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(a.concept)}</title>
<link href="https://fonts.googleapis.com/css2?family={q(d)}&family={q(t)}:wght@400;600&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0}}body{{background:{bg["hex"]};color:{fg["hex"]};font:17px/1.6 '{e(t)}',{font_stack(tcls)}}}}}
.hero{{background:{H["dominant"]};color:{on_dom};min-height:84vh;padding:5vw 6vw 0;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;position:relative}}
.hero:after{{content:"";position:absolute;inset:0;background:{grain};opacity:.09;mix-blend-mode:multiply;pointer-events:none}}
.top{{display:flex;justify-content:space-between;font-size:14px}}
h1{{font:400 clamp(56px,14vw,190px)/.86 '{e(d)}',{font_stack(dcls)};word-break:break-word;margin:6vw 0}}
.band{{height:clamp(30px,5vw,64px);background:{H["accent"]};color:{on_acc};margin:0 -10vw 5vw;transform:rotate(-3deg);display:flex;align-items:center;padding:0 12vw;font-size:14px;white-space:nowrap;overflow:hidden}}
.sw{{display:grid;grid-template-columns:repeat(6,1fr);min-height:240px}}.sw div{{padding:14px;display:flex;flex-direction:column;justify-content:flex-end;font:13px/1.45 ui-monospace,monospace;overflow:hidden}}.sw i{{font-style:normal;opacity:.8}}.sw b{{font-size:13px}}
.prop{{display:flex;height:38px;font:13px/38px ui-monospace,monospace;white-space:nowrap;overflow:hidden}}.prop span{{padding:0 12px}}
.spec{{display:grid;grid-template-columns:1.1fr .9fr;gap:6vw;padding:7vw 6vw;align-items:end}}
.spec h2{{font:400 clamp(32px,4.6vw,60px)/1.02 '{e(d)}',{font_stack(dcls)};margin-bottom:20px}}.spec p{{max-width:46ch}}
.btn{{display:inline-block;margin-top:22px;padding:13px 24px;background:{H["accent"]};color:{on_acc};font-weight:600}}
.ghost{{display:inline-block;margin:22px 0 0 10px;padding:11px 22px;border:2px solid {fg["hex"]};color:{fg["hex"]};font-weight:600}}
.big{{font:400 clamp(90px,15vw,210px)/.85 '{e(d)}',{font_stack(dcls)};color:{big}}}
.tag{{margin-top:18px;padding:14px 16px;background:{H["tint"]};color:{H["dark"] if lum(H["tint"]) > .3 else H["neutral"]};font-size:14px}}
@media(max-width:760px){{.sw{{grid-template-columns:repeat(2,1fr)}}.spec{{grid-template-columns:1fr}}}}{min_css}</style>
<div class="hero"><div class="top"><span>{e(a.subject)}</span><span>{e(d)} / {e(t)}</span></div><h1>{title}</h1>{rule}
<div class="band">{(e(d) + " &nbsp;+&nbsp; " + e(t) + " &nbsp;&nbsp;&nbsp; ") * 4}</div></div>
<div class="sw">{sw}</div>
<div class="prop"><span style="flex:60;color:{fg["hex"]}">ground 60</span><span style="flex:30;background:{H["dominant"]};color:{on_dom}">dominant 30</span><span style="flex:10;background:{H["accent"]};color:{on_acc}">accent 10</span></div>
<div class="spec"><div><h2>{e(a.subject)}, set in {e(d)}</h2><p>The display face carries the concept. The text face stays quiet so long lines read easily at small sizes, on this ground at {rt["text_on_ground"]}:1 contrast.</p>
<span class="btn">Primary action</span><span class="ghost">Secondary</span></div>
<div><div class="big">Aa 09</div><div class="tag">Tint role: notes, tags, quiet panels.</div></div></div></html>'''


TASTE_SUBPATHS = [".claude/skills/design-taste-frontend", ".agents/skills/design-taste-frontend"]
FALLBACK_TYPE = {"serif": "lora", "slab": "zilla", "mono": "plex"}  # any id works: fonts are replaced afterwards


STACKS = {"serif": 'Georgia, "Times New Roman", serif', "slab": 'Rockwell, Georgia, serif', "mono": '"Courier New", ui-monospace, monospace',
          "pixel": '"Courier New", ui-monospace, monospace', "script": "cursive", "blackletter": 'Georgia, "Times New Roman", serif'}


def font_stack(cls):
    """Fallback that degrades like the chosen face: a typewriter face falls back to a monospace, a serif to a serif."""
    return STACKS.get(cls or "", "system-ui, sans-serif")


def find_taste(arg):
    roots = [arg, os.environ.get("TASTE_SKILL_DIR")]
    roots += [os.path.join(b, sp) for b in (os.getcwd(), os.path.expanduser("~")) for sp in TASTE_SUBPATHS]
    for r in roots:
        if r and os.path.isfile(os.path.join(r, "scripts", "start.mjs")):
            return r
    return None


def hex_to_oklch(hx):
    v = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    L = .2104542553 * l + .793617785 * m - .0040720468 * s
    a = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s
    bb = .0259040371 * l + .7827717662 * m - .808675766 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def label_contrast(accent, bg, ink):
    """Best label color Taste Skill can put on a button of this accent: ground, white, near-black or ink."""
    return max(contrast(accent, x) for x in (bg, "#ffffff", "#111111", ink))


def fit_button(accent, bg, ink, need=4.6):
    """Nudge lightness the least amount so button labels reach 4.5:1 while the accent still holds 3:1 on the ground."""
    if label_contrast(accent, bg, ink) >= need and contrast(accent, bg) >= 3:
        return accent
    L, c, h = hex_to_oklch(accent)
    for i in range(1, 60):
        for sign in (-1, 1):
            hx = color(min(.98, max(.05, L + sign * i * .01)), c, h)["hex"]
            if label_contrast(hx, bg, ink) >= need and contrast(hx, bg) >= 3:
                return hx
    return accent


def brand_colors(row):
    """Map offpalette roles to Taste Skill's brand tokens. Its accent is the action color: it must hold 3:1 on the ground."""
    P, dark = row["palette"], row["ground"] == "dark"
    bg, ink = (P["dark"], P["neutral"]) if dark else (P["neutral"], P["dark"])
    order = ["accent", "dominant"]  # the accent is the one-action color; a light accent that cannot hold 3:1 falls back to the dominant
    accent = next((P[r] for r in order if contrast(P[r], bg) >= 3), max((P[r] for r in order), key=lambda c: contrast(c, bg)))
    out = {"bg": bg, "ink": ink, "accent": fit_button(accent, bg, ink), "muted": P["mid"]}
    if contrast(ink, P["tint"]) >= 7:
        out["surface"] = P["tint"]
    return out


def swap_fonts(block, d, t, dclass, tclass="sans"):
    """Replace the fonts in Taste Skill's printed block. Deliberate override of its type library."""
    fam = lambda f: f.replace(" ", "+")
    link = "https://fonts.googleapis.com/css2?family=%s&family=%s:wght@400;700&display=swap" % (fam(d), fam(t))
    block = re.sub(r'<link href="https://fonts\.googleapis\.com/css2\?[^"]*" rel="stylesheet">', '<link href="%s" rel="stylesheet">' % link, block)
    block = re.sub(r"--font-display:[^;]*;", '--font-display: "%s", %s;' % (d, font_stack(dclass)), block)
    block = re.sub(r"--font-text:[^;]*;", '--font-text: "%s", %s;' % (t, font_stack(tclass)), block)
    block = re.sub(r"--display-weight:[^;]*;", "--display-weight: 400;", block)
    return re.sub(r"\n\s*--(?:display-stretch|display-axes|ly-scale|font-mono):[^;]*;", "", block)


def cmd_handoff(a):
    rows = history()
    if not rows or "palette" not in rows[-1]:
        fail("no saved result with a palette; run build first (not --dry-run)")
    row = rows[-1]
    c = brand_colors(row)
    radius = a.radius or ("sharp" if row.get("vibe") == "minimal" else "soft")
    tid = FALLBACK_TYPE.get(row.get("dclass"), "work-sans")
    args = ["--page", a.page, "--bg", c["bg"], "--ink", c["ink"], "--accent", c["accent"]]
    for k in ("surface", "muted"):
        if k in c:
            args += ["--" + k, c[k]]
    args += ["--type", tid, "--radius", radius, "--force"]
    root = find_taste(a.taste_dir)
    res = {"ok": True, "concept": row["concept"], "brand": c, "fonts": {"display": row["display"], "text": row["text"]},
           "radius": radius, "taste_skill": root}
    if not root:
        res.update(installed=False, command="node <taste-skill>/scripts/start.mjs brand " + " ".join(args),
                   note="Taste Skill not found. Install it with: npx skills add Leonxlnx/taste-skill (needs Node 22+), then run handoff again.")
        jprint(res); return
    import subprocess
    r = subprocess.run(["node", os.path.join(root, "scripts", "start.mjs"), "brand"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        fail("taste skill brand failed: " + (r.stderr.strip() or r.stdout.strip())[:300])
    res.update(installed=True, block=swap_fonts(r.stdout, row["display"], row["text"], row.get("dclass", ""), row.get("tclass", "sans")),
               note="Colors come from offpalette; fonts are replaced by offpalette's pair (deliberate override of Taste Skill's type library). "
                    "Build the page with Taste Skill's flow and gate, skipping its palette and type deal.")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(res["block"])
    jprint(res)


def cmd_rank(a):
    """Score several candidates without saving anything; the agent builds the winner."""
    with open(a.file, encoding="utf-8") as f:
        cands = json.load(f)
    rows = history()
    ranked = []
    for i, c in enumerate(cands):
        ns = argparse.Namespace(display=c["display"], text=c["text"], h1=float(c["h1"]), h2=float(c["h2"]), concept=c["concept"],
                                ground=c.get("ground", "light"), vibe=c.get("vibe", a.vibe), mood="muted", light=c.get("light", "warm"),
                                display_meta=c.get("display_meta"), text_meta=c.get("text_meta"), justify=c.get("justify"),
                                accent_tone=c.get("accent_tone", "light"), seed=1)
        ev = evaluate(ns, rows)
        item = {"index": i, "concept": c["concept"], "errors": ev["errors"], "score": 0, "why": []}
        if not ev["errors"]:
            from .tokens import cvd_report
            sc, why = 40, []
            gap_hist = min([hue_dist(ns.h1, r["h1"]) for r in rows[-10:]] or [180])
            sc += min(20, gap_hist / 6)
            if rows:
                why.append("hue %d deg from nearest recent result" % gap_hist)
            if any("strong pair" in w for w in ev["taste"]): sc += 12; why.append("strong font pair")
            sc -= 5 * sum(1 for w in ev["taste"] if "strong pair" not in w and "justified" not in w)
            sc -= 8 * sum(1 for f in (ns.display, ns.text) if f.lower() in OVERUSED)
            tg = ev["ratios"]["text_on_ground"]; sc += 8 if tg >= 10 else 4 if tg >= 7 else 0
            gap = hue_dist(ns.h1, ns.h2)
            if ns.vibe == "vibrant": sc += max(0, min(12, (gap - 45) / 4)); why.append("hue gap %d" % gap)
            if ns.vibe == "minimal": sc += max(0, min(12, (60 - gap) / 3)); why.append("hue gap %d" % gap)
            cv = cvd_report(ev["palette"]); sc += 8 if cv["ok"] else -6
            if not cv["ok"]: why.append("color-vision issue")
            dlt, cn = corpus_fit(ev["palette"], ns.display)
            sc += dlt; why += cn
            if ev["warnings"]: sc -= 3 * len(ev["warnings"])
            item.update(score=round(sc, 1), why=why, warnings=ev["taste"] + ev["warnings"])
        ranked.append(item)
    ranked.sort(key=lambda x: (-x["score"], x["index"]))
    best = next((r for r in ranked if not r["errors"]), None)
    jprint({"ok": best is not None, "best": best["index"] if best else None, "ranked": ranked})
    if not best:
        sys.exit(2)


def cmd_export(a):
    from .tokens import bundle, to_css, to_tailwind, to_tokens
    rows = history()
    if not rows or "palette" not in rows[-1]:
        fail("no saved result with a palette; run build first (not --dry-run)")
    row = rows[-1]
    b = bundle(row)
    out = {"css": to_css, "tailwind": to_tailwind, "tokens": to_tokens}[a.format](b, row)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(out)
        jprint({"ok": True, "format": a.format, "out": a.out, "concept": row["concept"]})
    else:
        print(out)


def cmd_doctor(a):
    import shutil
    import subprocess
    checks = []

    def add(name, ok, detail, required=False):
        checks.append({"check": name, "ok": ok, "detail": detail, "required": required})
    add("python", sys.version_info >= (3, 9), "%d.%d.%d (3.9 or newer needed)" % sys.version_info[:3], True)
    add("fonts table", len(FONTS) > 0, "%d fonts loaded" % len(FONTS), True)
    try:
        os.makedirs(ST, exist_ok=True)
        probe = os.path.join(ST, ".write-test")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("x")
        os.remove(probe)
        add("state folder", True, "%s (%d saved results)" % (ST, len(history())), True)
    except OSError as e:
        add("state folder", False, "%s is not writable: %s" % (ST, e.strerror), True)
    add("config", "_error" not in CONFIG, CONFIG_PATH or "none (optional)")
    try:
        import PIL
        add("pillow", True, "version %s (for from-image)" % PIL.__version__)
    except ImportError:
        add("pillow", False, "not installed; only from-image needs it (pip install pillow)")
    node = shutil.which("node")
    nv = ""
    if node:
        try:
            nv = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            nv = ""
    major = int(re.match(r"v(\d+)", nv).group(1)) if re.match(r"v(\d+)", nv) else 0
    add("node", major >= 22, nv or "not found; only Taste Skill needs Node 22+")
    chrome = os.environ.get("CHROME_PATH") or next((shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome") if shutil.which(c)), None)
    add("chrome", bool(chrome), chrome or "not found; only Taste Skill's browser gate needs it (set CHROME_PATH)")
    root = find_taste(None)
    add("taste skill", bool(root), root or "not found; install with: npx skills add Leonxlnx/taste-skill")
    if a.online:
        add("google fonts", font_exists("Karla") is True, "reachable" if font_exists("Karla") else "not reachable (offline is fine; --verify-fonts needs it)")
    bad = [c for c in checks if c["required"] and not c["ok"]]
    jprint({"ok": not bad, "version": VERSION, "checks": checks})
    sys.exit(1 if bad else 0)


def cmd_history(a):
    rows = history()
    if a.clear:
        try:
            os.remove(HF)
        except OSError:
            pass
        print("history cleared")
        return
    for r in rows:
        print("%s | h1=%d | %s + %s | %s" % (time.strftime("%Y-%m-%d", time.localtime(r["t"])),
                                            r["h1"], r["display"], r["text"], r["concept"]))
    if not rows:
        print("no history yet")


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    p = argparse.ArgumentParser(prog="offpalette")
    s = p.add_subparsers(dest="c", required=True)
    sp = s.add_parser("seed", help="random starting slot plus recent history")
    sp.add_argument("--vibe", choices=list(VIBES), help="narrow the seed to the user's vibe")
    b = s.add_parser("build", help="validate, build, record and preview")
    b.add_argument("--subject", required=True)
    b.add_argument("--concept", required=True)
    b.add_argument("--h1", type=float, required=True, help="dominant hue, OKLCH degrees")
    b.add_argument("--h2", type=float, required=True, help="accent hue, OKLCH degrees")
    b.add_argument("--display", required=True)
    b.add_argument("--text", required=True)
    b.add_argument("--ground", choices=["light", "dark"], default="light")
    b.add_argument("--vibe", choices=list(VIBES), help="vibrant | balanced | minimal (the user's answer)")
    b.add_argument("--mood", choices=["muted", "loud"], default="muted", help="legacy; --vibe wins")
    b.add_argument("--justify", help="reason for a deliberate exception, recorded in the result: violet or cyan hues, or a cream ground, e.g. the object really is manila stock")
    b.add_argument("--accent-tone", choices=["light", "deep"], default="light", help="deep for dark accents such as ink, enamel or stamps")
    b.add_argument("--display-meta", help="for fonts not in fonts.json: class=serif,width=normal,xh=low,mood=formal")
    b.add_argument("--text-meta")
    b.add_argument("--light", choices=["warm", "cool", "neutral"], default="warm",
                   help="light temperature of the concept: warm light gives warm highlights and cool shadows")
    b.add_argument("--out")
    b.add_argument("--verify-fonts", action="store_true")
    b.add_argument("--dry-run", action="store_true", help="check without recording")
    b.add_argument("--seed", type=int, help="fix jitter (tests)")
    h = s.add_parser("history", help="list or clear past results")
    h.add_argument("--clear", action="store_true")
    hf = s.add_parser("handoff", help="feed the last result to Taste Skill's brand command")
    hf.add_argument("--page", required=True, choices=["software", "gaming", "product", "service", "place"], help="Taste Skill page kind")
    hf.add_argument("--taste-dir", help="folder holding Taste Skill's scripts/start.mjs (or $TASTE_SKILL_DIR)")
    hf.add_argument("--radius", choices=["sharp", "soft", "round"])
    hf.add_argument("--out", help="write the :root block here")
    rk = s.add_parser("rank", help="score candidate concepts (JSON list) without saving")
    rk.add_argument("file")
    rk.add_argument("--vibe", choices=list(VIBES), default="balanced")
    ex = s.add_parser("export", help="export the last result as css, tailwind or design tokens, with 50-900 scales")
    ex.add_argument("--format", choices=["css", "tailwind", "tokens"], default="css")
    ex.add_argument("--out")
    ln = s.add_parser("lint", help="check a finished HTML/CSS page for AI-slop tells")
    ln.add_argument("files", nargs="+", help="files or folders (html, css, vue, svelte, astro, jsx, tsx)")
    ln.add_argument("--allow", help="comma list of rule ids to allow, e.g. violet,pure-bw")
    ln.add_argument("--format", choices=["text", "json", "github"], default="text", help="github prints workflow annotations")
    ln.add_argument("--json", action="store_true", help="same as --format json")
    fi = s.add_parser("from-image", help="sample hue evidence from a reference image (needs Pillow)")
    fi.add_argument("image")
    fi.add_argument("--clusters", type=int, default=8)
    dr = s.add_parser("doctor", help="check Python, state folder, config, Pillow, Node, Chrome and Taste Skill")
    dr.add_argument("--online", action="store_true", help="also test the Google Fonts connection")
    ins = s.add_parser("inspire", help="show real production design systems that share your vibe (structure to study, not to copy)")
    ins.add_argument("--vibe", choices=list(VIBES))
    ins.add_argument("--ground", choices=["light", "dark"])
    ins.add_argument("--hue", type=float, help="prefer systems whose primary color is near this hue")
    ins.add_argument("--limit", type=int, default=5)
    p.add_argument("--version", action="version", version="offpalette " + VERSION)
    a = p.parse_args()
    if a.c == "lint":
        from .lint import cmd_lint; return cmd_lint(a)
    if a.c == "from-image":
        from .fromimage import cmd_fromimage; return cmd_fromimage(a)
    {"seed": cmd_seed, "build": cmd_build, "history": cmd_history, "handoff": cmd_handoff, "rank": cmd_rank, "export": cmd_export, "doctor": cmd_doctor, "inspire": cmd_inspire}[a.c](a)


if __name__ == "__main__":
    main()
