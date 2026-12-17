"""Sample the real colors of a reference image (optional; needs Pillow). Gives hue evidence for h1/h2."""
import json
import sys


def cmd_fromimage(a):
    try:
        from PIL import Image
    except ImportError:
        print(json.dumps({"ok": False, "reason": "Pillow is not installed (pip install pillow); the rest of offpalette works without it"}))
        sys.exit(2)
    from . import core as op
    im = Image.open(a.image).convert("RGB")
    im.thumbnail((128, 128))
    q = im.quantize(colors=a.clusters, method=getattr(Image, "Quantize", Image).MEDIANCUT)
    pal = q.getpalette()
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    cl = []
    for n, idx in counts:
        r, g, b = pal[idx * 3:idx * 3 + 3]
        hx = "#%02x%02x%02x" % (r, g, b)
        L, c, h = op.hex_to_oklch(hx)
        cl.append({"hex": hx, "share": round(n / total, 3), "L": round(L, 2), "C": round(c, 3), "h": round(h)})
    chroma = [x for x in cl if x["C"] >= .04 and .15 < x["L"] < .96]
    if not chroma:
        print(json.dumps({"ok": False, "reason": "the image has no chromatic colors; choose a different reference", "clusters": cl}))
        sys.exit(2)
    h1 = max(chroma, key=lambda x: x["share"] * (1 + x["C"] * 4))
    rest = [x for x in chroma if op.hue_dist(x["h"], h1["h"]) >= 25]
    h2 = max(rest, key=lambda x: x["share"] * (1 + x["C"] * 4) + op.hue_dist(x["h"], h1["h"]) / 360) if rest else None
    light = sorted(cl, key=lambda x: -x["L"])[0]
    dark = sorted(cl, key=lambda x: x["L"])[0]
    print(json.dumps({"ok": True, "source": a.image, "suggest": {"h1": h1["h"], "h2": h2["h"] if h2 else (h1["h"] + 40) % 360},
                      "evidence": {"dominant": h1, "accent": h2, "lightest": light, "darkest": dark},
                      "clusters": cl,
                      "note": "Measured from the reference. Use h1/h2 as the evidence for the concept and name where each appears on the real object."}, indent=1))
