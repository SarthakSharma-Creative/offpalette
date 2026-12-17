#!/usr/bin/env python3
"""Measure a corpus of real design systems and write src/offpalette/data/references.json.
Source: voltagent/awesome-design-md (MIT), 134 DESIGN.md files extracted from production sites.
Usage: python3 tools/build_references.py <path to a clone of awesome-design-md>"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from offpalette import core as op  # noqa: E402

HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def front_matter(text):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    return m.group(1) if m else ""


def parse(fm):
    """Tiny parser for the indentation-based subset used by DESIGN.md front matter."""
    root, stack = {}, [(-1, {})]
    stack[0] = (-1, root)
    for raw in fm.split("\n"):
        if not raw.strip() or raw.lstrip().startswith(("#", "-")):
            continue
        ind = len(raw) - len(raw.lstrip())
        key, _, val = raw.strip().partition(":")
        val = val.strip().strip("\"'")
        while stack and stack[-1][0] >= ind:
            stack.pop()
        parent = stack[-1][1]
        if val == "":
            parent[key] = {}
            stack.append((ind, parent[key]))
        else:
            parent[key] = val
    return root


def norm_hex(h):
    h = h.lower()
    return "#" + "".join(c * 2 for c in h[1:]) if len(h) == 4 else h


def family(v):
    return (v or "").split(",")[0].strip().strip("\"'")


def pct(vals, q):
    v = sorted(vals)
    return round(v[min(len(v) - 1, max(0, int(round(q * (len(v) - 1)))))], 3)


def main(root):
    base = os.path.join(root, "design-md")
    out = []
    for slug in sorted(os.listdir(base)):
        p = os.path.join(base, slug, "DESIGN.md")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        d = parse(front_matter(text))
        colors = {k: norm_hex(v) for k, v in (d.get("colors") or {}).items() if isinstance(v, str) and HEX.match(v)}
        canvas = colors.get("canvas") or colors.get("background") or colors.get("page") or colors.get("bg")
        primary = colors.get("primary") or colors.get("brand") or colors.get("accent")
        ink = colors.get("ink") or colors.get("text") or colors.get("on-canvas") or colors.get("foreground")
        if not (canvas and primary):
            continue
        ty = d.get("typography") or {}
        def pick(words, ty=ty):
            for k, v in ty.items():
                if isinstance(v, dict) and v.get("fontFamily") and any(w in k.lower() for w in words):
                    return family(v["fontFamily"])
            return ""
        display, body = pick(("display", "headline", "heading", "hero", "h1", "title")), pick(("body", "text", "paragraph", "copy"))
        Lc, Cc, hc = op.hex_to_oklch(canvas)
        Lp, Cp, hp = op.hex_to_oklch(primary)
        chroma = []
        for hx in dict.fromkeys(colors.values()):
            L, C, h = op.hex_to_oklch(hx)
            if C >= .06 and .12 < L < .97 and all(op.hue_dist(h, x[2]) >= 12 or abs(L - x[0]) >= .06 for x in chroma):
                chroma.append((L, C, h))
        vibe = "vibrant" if Cp >= .15 else "minimal" if Cp < .06 else "balanced"
        desc = re.search(r"^description:\s*(.+)$", front_matter(text), re.M)
        out.append({"slug": slug, "name": (d.get("name") or slug).replace(" Analysis", ""), "ground": "dark" if Lc < .5 else "light",
                    "canvas": canvas, "primary": primary, "ink": ink, "canvas_C": round(Cc, 3), "primary_L": round(Lp, 2),
                    "primary_C": round(Cp, 3), "primary_h": round(hp), "n_chromatic": len(chroma), "vibe": vibe,
                    "ink_contrast": round(op.contrast(ink, canvas), 1) if ink else None,
                    "primary_contrast": round(op.contrast(primary, canvas), 1), "display": display, "text": body,
                    "note": (desc.group(1).strip().strip("\"'")[:150] if desc else "")})
    stats = {"n": len(out), "dark_share": round(sum(r["ground"] == "dark" for r in out) / len(out), 2),
             "same_family_share": round(sum(1 for r in out if r["display"] and r["display"] == r["text"]) / len(out), 2)}
    for k in ("primary_C", "primary_contrast", "ink_contrast", "n_chromatic", "canvas_C"):
        vals = [r[k] for r in out if r[k] is not None]
        stats[k] = {q: pct(vals, v) for q, v in (("p5", .05), ("p25", .25), ("p50", .5), ("p75", .75), ("p95", .95))}
    stats["vibe_share"] = {v: round(sum(r["vibe"] == v for r in out) / len(out), 2) for v in op.VIBES}
    fonts = {}
    for r in out:
        for f in {r["display"], r["text"]} - {""}:
            fonts[f] = fonts.get(f, 0) + 1
    stats["font_count"] = dict(sorted(fonts.items(), key=lambda kv: -kv[1])[:40])
    dest = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "offpalette", "data", "references.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump({"source": "voltagent/awesome-design-md (MIT)", "stats": stats, "systems": out}, f, indent=1, ensure_ascii=False)
    print("wrote", dest, "-", len(out), "systems")


if __name__ == "__main__":
    main(sys.argv[1])
