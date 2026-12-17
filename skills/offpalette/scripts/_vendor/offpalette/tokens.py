"""Tonal scales, exports and color-vision checks for offpalette. Standard library only."""
import json
import math

# Machado et al. 2009, severity 1.0, applied in linear sRGB.
CVD = {
    "protanopia": [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]],
    "deuteranopia": [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]],
    "tritanopia": [[1.255528, -.076749, -.178779], [-.078411, .930809, .147602], [.004733, .691367, .303900]],
}
STEPS = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900)
LS = (.975, .94, .89, .82, .74, .65, .56, .47, .38, .29)


def _op():
    from . import core
    return core


def _lin(hx):
    v = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]


def _oklab(rgb):
    r, g, b = rgb
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    return (.2104542553 * l + .793617785 * m - .0040720468 * s,
            1.9779984951 * l - 2.428592205 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .808675766 * s)


def _sim(hx, mode):
    m = CVD[mode]
    c = _lin(hx)
    return [min(1, max(0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]


def delta(a, b, mode=None):
    la = _oklab(_sim(a, mode) if mode else _lin(a))
    lb = _oklab(_sim(b, mode) if mode else _lin(b))
    return math.dist(la, lb)


def cvd_report(P, need=.08):
    """Dominant, accent and ground must stay distinguishable under the three common color-vision types."""
    ground = P["neutral"]["hex"]
    pairs = {"dominant_vs_accent": (P["dominant"]["hex"], P["accent"]["hex"]),
             "accent_vs_ground": (P["accent"]["hex"], ground)}
    worst, notes = 9.0, []
    for name, (x, y) in pairs.items():
        for mode in CVD:
            dv = delta(x, y, mode)
            worst = min(worst, dv)
            if dv < need:
                notes.append("%s are hard to tell apart in %s (distance %.2f); keep a lightness gap and never encode meaning by hue alone"
                             % (name.replace("_", " "), mode, dv))
    return {"ok": not notes, "min_distance": round(worst, 3), "notes": notes}


def scale(hx, hue_shift=None):
    """50-900 ramp around a role color. The role itself sits on its nearest step."""
    op = _op()
    L0, c0, h0 = op.hex_to_oklch(hx)
    out, near = {}, min(range(10), key=lambda i: abs(LS[i] - L0))
    for i, st in enumerate(STEPS):
        taper = .35 + .65 * math.sin(math.pi * (i + .5) / 10)
        h = h0
        if hue_shift:
            h = op.toward(h0, hue_shift[0] if LS[i] > L0 else hue_shift[1], 14 * abs(LS[i] - L0) / .4)
        out[str(st)] = hx if i == near else op.color(LS[i], c0 * taper, h)["hex"]
    return out


def semantic(P, vibe="balanced"):
    op = _op()
    c = {"vibrant": .17, "balanced": .13, "minimal": .08}.get(vibe, .13)
    ground = P["neutral"]["hex"]
    out = {}
    for name, h in (("danger", 25), ("warning", 80), ("success", 150), ("info", 235)):
        L = .55
        hx = op.color(L, c, h)["hex"]
        while op.contrast(hx, ground) < 4.5 and L > .3:
            L -= .02
            hx = op.color(L, c, h)["hex"]
        out[name] = hx
    return out


def twin(P, ground):
    """The same palette on the opposite ground."""
    op = _op()
    if ground == "light":
        bg, fg = P["dark"]["hex"], P["neutral"]["hex"]
    else:
        bg, fg = P["neutral"]["hex"], P["dark"]["hex"]
    out = {"ground": bg, "text": fg}
    for role in ("dominant", "accent"):
        hx = P[role]["hex"]
        if op.contrast(hx, bg) < 3:
            L, c, h = op.hex_to_oklch(hx)
            for i in range(1, 60):
                for sg in ((1, -1) if ground == "light" else (-1, 1)):
                    cand = op.color(min(.98, max(.05, L + sg * i * .01)), c, h)["hex"]
                    if op.contrast(cand, bg) >= 3:
                        hx = cand
                        break
                else:
                    continue
                break
        out[role] = hx
    return out


def bundle(row, vibe=None):
    P = {k: {"hex": v} for k, v in row["palette"].items()}
    ground = row.get("ground", "light")
    scales = {k: scale(v["hex"], (70, 255)) for k, v in P.items() if k in ("dominant", "accent", "neutral", "dark", "mid", "tint")}
    return {"scales": scales, "semantic": semantic(P, vibe or row.get("vibe", "balanced")), "twin": twin(P, ground),
            "fonts": {"display": row["display"], "text": row["text"]}, "ground": ground}


def to_css(b, row):
    L = [":root{"]
    for r, sc in b["scales"].items():
        for st, hx in sc.items():
            L.append("  --%s-%s: %s;" % (r, st, hx))
    for r, hx in row["palette"].items():
        L.append("  --%s: %s;" % (r, hx))
    for n, hx in b["semantic"].items():
        L.append("  --%s: %s;" % (n, hx))
    L.append("  --font-display: '%s', %s;" % (b["fonts"]["display"], _op().font_stack(row.get("dclass"))))
    L.append("  --font-text: '%s', %s;" % (b["fonts"]["text"], _op().font_stack(row.get("tclass", "sans"))))
    L.append("}")
    twin_ = b["twin"]
    L += ["", "/* the same palette on the opposite ground */", ".alt-ground{", "  --ground: %s;" % twin_["ground"], "  --text: %s;" % twin_["text"],
          "  --dominant: %s;" % twin_["dominant"], "  --accent: %s;" % twin_["accent"], "}"]
    return "\n".join(L)


def to_tailwind(b, row):
    L = ["/** @type {import('tailwindcss').Config} */", "module.exports = {", "  theme: {", "    extend: {", "      colors: {"]
    for r, sc in b["scales"].items():
        L.append("        %s: {" % r)
        L += ["          %s: '%s'," % (st, hx) for st, hx in sc.items()]
        L.append("        },")
    L += ["        %s: '%s'," % (n, hx) for n, hx in b["semantic"].items()]
    L += ["      },", "      fontFamily: {", "        display: ['%s', %s]," % (b["fonts"]["display"], _op().font_stack(row.get("dclass")).split(",")[-1].strip().join("''")),
          "        text: ['%s', %s]," % (b["fonts"]["text"], _op().font_stack(row.get("tclass", "sans")).split(",")[-1].strip().join("''")), "      },", "    },", "  },", "};", ""]
    return "\n".join(L)


def to_tokens(b, row):
    """W3C Design Tokens format (also read by Tokens Studio for Figma)."""
    t = {"color": {}, "font": {"display": {"$type": "fontFamily", "$value": b["fonts"]["display"]},
                               "text": {"$type": "fontFamily", "$value": b["fonts"]["text"]}}}
    for r, sc in b["scales"].items():
        t["color"][r] = {st: {"$type": "color", "$value": hx} for st, hx in sc.items()}
    t["color"]["semantic"] = {n: {"$type": "color", "$value": hx} for n, hx in b["semantic"].items()}
    t["$description"] = row["concept"]
    return json.dumps(t, indent=2)
