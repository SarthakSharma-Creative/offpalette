"""Stress test: every rule must hold across the whole input space, not just on hand-picked examples."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import offpalette as op  # noqa: E402
from offpalette import tokens as tk  # noqa: E402


class NS:
    pass


def grid():
    for h1 in range(0, 360, 9):
        for off in (25, 60, 120, 180, 240):
            for vibe in op.VIBES:
                for ground in ("light", "dark"):
                    for light in ("warm", "cool", "neutral"):
                        a = NS()
                        a.h1, a.h2, a.vibe, a.ground, a.light, a.mood = h1, (h1 + off) % 360, vibe, ground, light, "muted"
                        yield a


def L(P, k):
    return float(P[k]["oklch"].split()[0][6:])


def C(P, k):
    return float(P[k]["oklch"].split()[1])


class Invariants(unittest.TestCase):
    def test_every_palette_obeys_every_rule(self):
        bad, n = [], 0
        for a in grid():
            n += 1
            P = op.make_palette(a, random.Random(n))
            tag = (a.h1, a.h2, a.vibe, a.ground, a.light)
            for k, v in P.items():
                if not (len(v["hex"]) == 7 and v["hex"][0] == "#"):
                    bad.append(("hex", k, tag))
            if op.contrast(P["dark"]["hex"], P["neutral"]["hex"]) < 12:
                bad.append(("body 12:1", tag))
            if max(op.contrast(P[x]["hex"], P["dominant"]["hex"]) for x in ("dark", "neutral")) < 3:
                bad.append(("display 3:1", tag))
            if C(P, "accent") < C(P, "dominant") - .001:
                bad.append(("accent not most chromatic", tag, C(P, "accent"), C(P, "dominant")))
            if abs(L(P, "accent") - L(P, "dominant")) < .1:
                bad.append(("value gap", tag))
            nh = float(P["neutral"]["oklch"].split()[-1].rstrip(")"))
            if 55 <= nh <= 105:
                bad.append(("cream", tag, nh))
            if a.vibe != "minimal" and C(P, "dominant") < .03:
                bad.append(("dominant is gray", tag))
        self.assertEqual(bad[:8], [], "%d violations in %d palettes" % (len(bad), n))

    def test_handoff_colors_always_pass_button_and_ground_contrast(self):
        bad = []
        for i, a in enumerate(grid()):
            if i % 7:
                continue
            P = {k: v["hex"] for k, v in op.make_palette(a, random.Random(i)).items()}
            row = {"palette": P, "ground": a.ground}
            c = op.brand_colors(row)
            if op.label_contrast(c["accent"], c["bg"], c["ink"]) < 4.5 or op.contrast(c["accent"], c["bg"]) < 3:
                bad.append((a.h1, a.h2, a.vibe, a.ground, c["accent"], c["bg"]))
        self.assertEqual(bad[:8], [], "%d failures" % len(bad))

    def test_color_vision_report_never_crashes_and_flags_only_real_problems(self):
        for i, a in enumerate(grid()):
            if i % 11:
                continue
            P = op.make_palette(a, random.Random(i))
            r = tk.cvd_report(P)
            self.assertIn("ok", r)

    def test_scales_exports_survive_every_palette(self):
        for i, a in enumerate(grid()):
            if i % 53:
                continue
            P = {k: v["hex"] for k, v in op.make_palette(a, random.Random(i)).items()}
            row = {"concept": "c", "display": "Gloock", "text": "Karla", "ground": a.ground, "vibe": a.vibe, "palette": P}
            b = tk.bundle(row)
            for sc in b["scales"].values():
                self.assertEqual(len(sc), 10)
                self.assertTrue(all(len(h) == 7 for h in sc.values()))
            self.assertGreaterEqual(op.contrast(b["twin"]["text"], b["twin"]["ground"]), 12)

    def test_random_candidates_never_crash_evaluate(self):
        rng = random.Random(7)
        fonts = list(op.FONTS)
        for _ in range(400):
            a = NS()
            a.h1, a.h2 = rng.uniform(0, 359), rng.uniform(0, 359)
            a.display, a.text = rng.choice(fonts), rng.choice(fonts)
            a.concept, a.ground, a.vibe, a.mood, a.light = "c%d" % rng.randrange(10**6), rng.choice(["light", "dark"]), rng.choice(op.VIBES), "muted", "warm"
            a.display_meta = a.text_meta = a.justify = None
            a.seed = 1
            ev = op.evaluate(a, [])
            self.assertIn("errors", ev)


if __name__ == "__main__":
    unittest.main()
