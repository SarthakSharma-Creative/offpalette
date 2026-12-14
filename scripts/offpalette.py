#!/usr/bin/env python3
"""offpalette: original palettes and font pairs that never repeat. Standard library only."""
import argparse, html, json, math, os, random, re, signal, sys, time, urllib.error, urllib.parse, urllib.request

ST = os.environ.get("OFFPALETTE_STATE") or os.path.join(
    os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")), "offpalette")
HF = os.path.join(ST, "history.jsonl")
BAN = {"inter", "roboto", "arial", "poppins", "space grotesk", "open sans", "lato", "montserrat",
       "helvetica", "helvetica neue", "system-ui", "sf pro", "segoe ui", "dm sans",
       "plus jakarta sans", "manrope", "nunito", "raleway", "playfair display", "source sans pro"}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts.json")) as _f:
        FONTS = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}
except (OSError, ValueError):
    FONTS = {}
XH = {"low": 0, "mid": 1, "high": 2}
BODY_CLASSES = {"sans", "serif", "slab", "mono"}
OVERUSED = {"instrument serif", "fraunces", "dm serif display", "syne", "space mono", "bricolage grotesque", "jetbrains mono"}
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
    "display faces only at display size (24px or larger); one expressive face only"]
USE = {"vibrant": "Color-block large areas. Let the accent appear in several places, but never as text on the dominant below 3:1.",
       "balanced": "Ground carries the page, dominant owns one big moment, accent marks the one action per screen.",
       "minimal": "One idea per screen. Ground and dark do the work; dominant appears as a rule, a block or one word of color; accent at most once per screen."}
STOP = {"the", "of", "a", "an", "and", "s", "in", "for", "from"}


def history(n=None):
    try:
        with open(HF) as f:
            rows = [json.loads(l) for l in f if l.strip()]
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
    zone = lambda h: 262 <= h % 360 <= 312
    if (zone(a.h1) or zone(a.h2)) and not a.justify:
        bad.append("slop: hues 262-312 are the violet/indigo AI default; choose a real-object color or pass --justify 'why'")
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


def cmd_seed(a):
    vibe = a.vibe or random.choice(VIBES)
    rows = history(10)
    used = [r["h1"] for r in rows]
    pick = next((h for h in (random.uniform(0, 360) for _ in range(500))
                 if all(hue_dist(h, u) >= 35 for u in used)), random.uniform(0, 360))
    print(json.dumps({
        "nonce": "%06x" % random.getrandbits(24),
        "hue_slot": [round((pick - 18) % 360), round((pick + 18) % 360)],
        "vibe": vibe,
        "accent_relation": random.choice(REL[vibe]),
        "ground": random.choices(["light", "dark"], [65, 35] if vibe == "minimal" else [50, 50])[0],
        "mood": "loud" if vibe == "vibrant" else "muted",
        "recent_concepts": [r["concept"] for r in rows],
        "recent_fonts": sorted({f for r in rows[-6:] for f in (r["display"], r["text"])}),
        "banned_fonts": sorted(BAN)}, indent=1))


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
    print(json.dumps({"ok": False, "reason": msg}))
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
    al = .8 + j(.04)
    if abs(al - dl) < .12:
        al = dl + .14 if dl < .7 else dl - .14
    acc = color(al, ac, a.h2)
    dom, k = color(dl, dc, a.h1), 0
    while chroma(dom) > chroma(acc) - .015 and dc > .05 and k < 25:  # saturation belongs to the accent
        dc, k = dc * .93, k + 1
        dom = color(dl, dc, a.h1)
    nh = sh(a.h1 + j(10), hi_t, 18) % 360
    if 55 <= nh <= 105:  # cream/beige is the AI-default ground: tint the paper from another family
        nh = (a.h2 if not 55 <= a.h2 % 360 <= 105 else a.h1 - 60) % 360
    neu = color(.95 + j(.01), .022 + j(.005), nh)
    L = .22 + j(.03)
    drk = color(L, .045, sh(a.h1 + j(6), lo_t, 20))
    while contrast(drk["hex"], neu["hex"]) < 7 and L > .06:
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


def cmd_build(a):
    d, t = a.display.strip(), a.text.strip()
    a.vibe = a.vibe or ("vibrant" if a.mood == "loud" else "balanced")
    a.mood = "loud" if a.vibe == "vibrant" else "muted"
    if not (0 <= a.h1 < 360 and 0 <= a.h2 < 360):
        fail("hues must be in 0..359")
    for f in (d, t):
        if f.lower() in BAN:
            fail("banned font: " + f)
        if not re.fullmatch(r"[A-Za-z0-9 ]{2,40}", f):
            fail("font names must be plain Google Fonts family names: " + f)
    if d.lower() == t.lower():
        fail("display and text font must differ")
    dm, tm = font_meta(d, a.display_meta), font_meta(t, a.text_meta)
    bad, tw = taste_fonts(d, t, dm, tm)
    vb, vw = taste_vibe(a, a.vibe, dm) if dm else ([], [])
    sb, sn = slop_checks(a, d, a.vibe)
    bad += vb + sb
    if bad:
        fail("taste: " + "; ".join(bad))
    tw += vw + sn
    for f in (d, t):
        if f.lower() in OVERUSED:
            tw.append("%s is a favorite of AI landing pages; keep it roman, never as an italic accent word" % f)
    rows = history()
    for r in rows:
        if similar(r["concept"], a.concept):
            fail("concept too close to earlier: " + r["concept"])
    for r in rows[-8:]:
        if hue_dist(a.h1, r["h1"]) < 20:
            fail("dominant hue within 20 deg of a recent result (%d)" % r["h1"])
    recent = {f.lower() for r in rows[-6:] for f in (r["display"], r["text"])}
    for f in (d, t):
        if f.lower() in recent:
            fail("font used in a recent result: " + f)
    if a.verify_fonts:
        for f in (d, t):
            if font_exists(f) is False:
                fail("not a Google Fonts family: " + f)
    rng = random.Random(a.seed) if a.seed is not None else random.Random()
    P = make_palette(a, rng)
    dark = a.ground == "dark"
    bg, fg = (P["dark"], P["neutral"]) if dark else (P["neutral"], P["dark"])
    n, k, dm, ac = (P[x]["hex"] for x in ("neutral", "dark", "dominant", "accent"))
    ratios = {"text_on_ground": round(contrast(fg["hex"], bg["hex"]), 1),
              "neutral_on_dominant": round(contrast(n, dm), 1),
              "dark_on_dominant": round(contrast(k, dm), 1),
              "dark_on_accent": round(contrast(k, ac), 1)}
    warn = []
    if max(ratios["neutral_on_dominant"], ratios["dark_on_dominant"]) < 4.5:
        warn.append("text on the dominant color passes only for large text (3:1); do not use it for body copy")
    if ratios["dark_on_accent"] < 4.5:
        warn.append("accent buttons need neutral label text instead of dark")
    css = ":root{\n" + "".join("  --%s: %s; /* %s */\n" % (x, v["hex"], v["oklch"]) for x, v in P.items()) + \
          "  --font-display: '%s', serif;\n  --font-text: '%s', sans-serif;\n}" % (d, t)
    if not a.dry_run:
        os.makedirs(ST, exist_ok=True)
        with open(HF, "a") as f:
            f.write(json.dumps({"t": int(time.time()), "subject": a.subject, "concept": a.concept,
                                "h1": a.h1, "h2": a.h2, "display": d, "text": t}) + "\n")
    if a.out:
        with open(a.out, "w") as f:
            f.write(preview(a, P, bg, fg, d, t, ratios))
    print(json.dumps({"ok": True, "saved": not a.dry_run, "concept": a.concept, "ground": a.ground,
                      "palette": P, "fonts": {"display": d, "text": t}, "contrast": ratios,
                      "vibe": a.vibe, "avoid": DO_NOT, "use": USE[a.vibe],
                      "taste": {"fonts": tw, "light": a.light, "proportion": "ground 60 / dominant 30 / accent 10"},
                      "warnings": warn, "css": css, "preview": a.out}, indent=1))


def preview(a, P, bg, fg, d, t, rt):
    e, q = html.escape, urllib.parse.quote_plus
    H = {x: v["hex"] for x, v in P.items()}
    on_dom = H["neutral"] if rt["neutral_on_dominant"] >= rt["dark_on_dominant"] else H["dark"]
    on_acc = H["dark"] if rt["dark_on_accent"] >= 4.5 else H["neutral"]
    title = e(a.concept.split(" - ")[0])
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
<style>*{{box-sizing:border-box;margin:0}}body{{background:{bg["hex"]};color:{fg["hex"]};font:17px/1.6 '{e(t)}',sans-serif}}
.hero{{background:{H["dominant"]};color:{on_dom};min-height:84vh;padding:5vw 6vw 0;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;position:relative}}
.hero:after{{content:"";position:absolute;inset:0;background:{grain};opacity:.09;mix-blend-mode:multiply;pointer-events:none}}
.top{{display:flex;justify-content:space-between;font-size:12px;letter-spacing:.16em;text-transform:uppercase}}
h1{{font:400 clamp(56px,14vw,190px)/.86 '{e(d)}',serif;word-break:break-word;margin:6vw 0}}
.band{{height:clamp(30px,5vw,64px);background:{H["accent"]};color:{on_acc};margin:0 -10vw 5vw;transform:rotate(-3deg);display:flex;align-items:center;padding:0 12vw;font-size:12px;letter-spacing:.22em;text-transform:uppercase;white-space:nowrap;overflow:hidden}}
.sw{{display:grid;grid-template-columns:repeat(6,1fr);min-height:240px}}.sw div{{padding:14px;display:flex;flex-direction:column;justify-content:flex-end;font:11px/1.45 ui-monospace,monospace;overflow:hidden}}.sw i{{font-style:normal;opacity:.75;text-transform:uppercase;letter-spacing:.1em}}.sw b{{font-size:13px}}
.prop{{display:flex;height:38px;font:11px/38px ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;overflow:hidden}}.prop span{{padding:0 12px}}
.spec{{display:grid;grid-template-columns:1.1fr .9fr;gap:6vw;padding:7vw 6vw;align-items:end}}
.spec h2{{font:400 clamp(32px,4.6vw,60px)/1.02 '{e(d)}',serif;margin-bottom:20px}}.spec p{{max-width:46ch}}
.btn{{display:inline-block;margin-top:22px;padding:13px 24px;background:{H["accent"]};color:{on_acc};font-weight:600}}
.ghost{{display:inline-block;margin:22px 0 0 10px;padding:11px 22px;border:2px solid {fg["hex"]};color:{fg["hex"]};font-weight:600}}
.big{{font:400 clamp(90px,15vw,210px)/.85 '{e(d)}',serif;color:{big}}}
.tag{{margin-top:18px;padding:14px 16px;background:{H["tint"]};color:{H["dark"] if lum(H["tint"]) > .3 else H["neutral"]};font-size:14px}}
@media(max-width:760px){{.sw{{grid-template-columns:repeat(2,1fr)}}.spec{{grid-template-columns:1fr}}}}{min_css}</style>
<div class="hero"><div class="top"><span>{e(a.subject)}</span><span>{e(d)} / {e(t)}</span></div><h1>{title}</h1>{rule}
<div class="band">{(e(d) + " &nbsp;+&nbsp; " + e(t) + " &nbsp;&nbsp;&nbsp; ") * 4}</div></div>
<div class="sw">{sw}</div>
<div class="prop"><span style="flex:60;color:{fg["hex"]}">ground 60</span><span style="flex:30;background:{H["dominant"]};color:{on_dom}">dominant 30</span><span style="flex:10;background:{H["accent"]};color:{on_acc}">accent 10</span></div>
<div class="spec"><div><h2>{e(a.subject)}, set in {e(d)}</h2><p>The display face carries the concept. The text face stays quiet so long lines read easily at small sizes, on this ground at {rt["text_on_ground"]}:1 contrast.</p>
<span class="btn">Primary action</span><span class="ghost">Secondary</span></div>
<div><div class="big">Aa 09</div><div class="tag">Tint role: notes, tags, quiet panels.</div></div></div></html>'''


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
    b.add_argument("--justify", help="reason for a deliberate exception to a slop rule, e.g. the object is genuinely violet")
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
    a = p.parse_args()
    {"seed": cmd_seed, "build": cmd_build, "history": cmd_history}[a.c](a)


if __name__ == "__main__":
    main()
