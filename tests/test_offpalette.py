import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "offpalette.py")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import offpalette as op

BASE = ["--subject", "bakery", "--concept", "Bread wrapper labels - 1970s", "--h1", "28", "--h2", "95",
        "--display", "Bowlby One", "--text", "IBM Plex Mono"]

class Cli(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.env = dict(os.environ, OFFPALETTE_STATE=self.d)
    def run_cli(self, *a):
        r = subprocess.run([sys.executable, SCRIPT, *a], capture_output=True, text=True, env=self.env)
        return r.returncode, r.stdout
    def build(self, **over):
        args = list(BASE)
        for k, v in over.items():
            args[args.index("--" + k) + 1] = str(v)
        return self.run_cli("build", *args)
    def test_build_ok_and_saved(self):
        c, o = self.build(); self.assertEqual(c, 0); self.assertTrue(json.loads(o)["saved"])
    def test_same_concept_rejected(self):
        self.build(); c, o = self.build(); self.assertEqual(c, 2); self.assertIn("concept", o)
    def test_near_hue_rejected(self):
        self.build(); c, o = self.build(concept="Flour sack stencils", h1=35, display="Syne", text="Karla")
        self.assertEqual(c, 2); self.assertIn("hue", o)
    def test_recent_font_rejected(self):
        self.build(); c, o = self.build(concept="Flour sack stencils", h1=200, text="Karla")
        self.assertEqual(c, 2); self.assertIn("font", o)
    def test_banned_font_rejected(self):
        c, o = self.build(display="Inter"); self.assertEqual(c, 2); self.assertIn("banned", o)
    def test_distinct_result_accepted(self):
        self.build()
        c, _ = self.build(concept="Flour sack stencils", h1=200, display="Syne", text="Karla"); self.assertEqual(c, 0)
    def test_dry_run_does_not_record(self):
        self.run_cli("build", *BASE, "--dry-run"); c, _ = self.build(); self.assertEqual(c, 0)
    def test_seed_avoids_used_hue(self):
        self.build()
        for _ in range(20):
            lo, hi = json.loads(self.run_cli("seed")[1])["hue_slot"]
            mid = (lo + 18) % 360
            self.assertGreaterEqual(op.hue_dist(mid, 28), 35)
    def test_preview_written(self):
        p = os.path.join(self.d, "p.html")
        self.run_cli("build", *BASE, "--out", p)
        with open(p) as f:
            self.assertIn("Bowlby+One", f.read())

class Math(unittest.TestCase):
    def test_contrast_extremes(self): self.assertAlmostEqual(op.contrast("#000000", "#ffffff"), 21, 1)
    def test_color_in_gamut_hex(self):
        for h in range(0, 360, 15):
            hx = op.color(.6, .3, h)["hex"]; self.assertRegex(hx, r"^#[0-9a-f]{6}$")
    def test_body_contrast_guaranteed(self):
        class A: pass
        for g in ("light", "dark"):
            for h in range(0, 360, 20):
                a = A(); a.ground, a.mood, a.h1, a.h2 = g, "loud", h, (h + 150) % 360
                P = op.make_palette(a, __import__("random").Random(h))
                self.assertGreaterEqual(op.contrast(P["dark"]["hex"], P["neutral"]["hex"]), 7)
                self.assertGreaterEqual(max(op.contrast(P[x]["hex"], P["dominant"]["hex"]) for x in ("dark", "neutral")), 3)

if __name__ == "__main__":
    unittest.main()


class Taste(unittest.TestCase):
    def pair(self, d, t, dm=None, tm=None):
        return op.taste_fonts(d, t, op.font_meta(d, dm), op.font_meta(t, tm))
    def test_good_pair_passes(self):
        bad, _ = self.pair("Rozha One", "Karla"); self.assertEqual(bad, [])
    def test_display_face_cannot_be_body(self):
        bad, _ = self.pair("Rozha One", "Rye"); self.assertTrue(any("display face" in b or "casual" in b for b in bad))
    def test_script_cannot_be_body(self):
        bad, _ = self.pair("Rozha One", "x", None, "class=script,width=normal,xh=mid,mood=neutral,role=both")
        self.assertTrue(any("readable" in b for b in bad))
    def test_low_xheight_body_rejected(self):
        bad, _ = self.pair("Bowlby One", "EB Garamond"); self.assertTrue(any("x-height" in b for b in bad))
    def test_same_class_mud_rejected(self):
        bad, _ = self.pair("Gloock", "Source Serif 4"); self.assertTrue(any("mud" in b for b in bad))
    def test_heavy_display_over_sans_allowed(self):
        bad, _ = self.pair("Bowlby One", "Work Sans"); self.assertEqual(bad, [])
    def test_formal_casual_clash(self):
        bad, _ = self.pair("Rozha One", "Courier Prime"); self.assertTrue(any("clash" in b for b in bad))
    def test_unknown_font_needs_meta(self):
        bad, _ = self.pair("Rozha One", "Totally Unknown"); self.assertTrue(any("unknown" in b for b in bad))
    def test_accent_most_chromatic_and_value_gap(self):
        class A: pass
        for g in ("light", "dark"):
            for m in ("muted", "loud"):
                for h in range(0, 360, 30):
                    a = A(); a.ground, a.mood, a.h1, a.h2 = g, m, h, (h + 140) % 360
                    P = op.make_palette(a, __import__("random").Random(h))
                    c = lambda x: float(P[x]["oklch"].split()[1]); L = lambda x: float(P[x]["oklch"].split()[0][6:])
                    self.assertGreaterEqual(abs(L("accent") - L("dominant")), .1)
                    self.assertGreater(c("accent"), c("dominant") - .001)
    def test_light_temperature_shifts_hue(self):
        class A: pass
        a = A(); a.ground, a.mood, a.h1, a.h2, a.light = "light", "muted", 150, 30, "warm"
        w = op.make_palette(a, __import__("random").Random(1)); a.light = "neutral"
        n = op.make_palette(a, __import__("random").Random(1))
        self.assertNotEqual(w["dark"]["oklch"].split()[-1], n["dark"]["oklch"].split()[-1])


class Slop(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.env = dict(os.environ, OFFPALETTE_STATE=self.d)
    def run_cli(self, *a):
        r = subprocess.run([sys.executable, SCRIPT, *a], capture_output=True, text=True, env=self.env)
        return r.returncode, r.stdout
    def build(self, extra=(), **o):
        v = dict(subject="x", concept="Flour sack stencils", h1="28", h2="95", display="Bowlby One", text="IBM Plex Mono"); v.update(o)
        args = ["build"] + [x for k, val in v.items() for x in ("--" + k, str(val))] + list(extra)
        return self.run_cli(*args, "--dry-run")
    def test_violet_rejected_unless_justified(self):
        c, o = self.build(h1="280", h2="150"); self.assertEqual(c, 2); self.assertIn("violet", o)
        c, o = self.build(("--justify", "the glaze is genuinely violet",), h1="280", h2="150"); self.assertEqual(c, 0)
    def test_cyan_on_dark_vibrant_rejected(self):
        c, o = self.build(("--ground", "dark", "--vibe", "vibrant"), h1="200", h2="20"); self.assertEqual(c, 2); self.assertIn("cyan", o)
    def test_vibrant_needs_hue_contrast(self):
        c, o = self.build(("--vibe", "vibrant"), h1="28", h2="50"); self.assertEqual(c, 2); self.assertIn("45", o)
    def test_minimal_single_family(self):
        c, o = self.build(("--vibe", "minimal"), h1="28", h2="150"); self.assertEqual(c, 2); self.assertIn("60", o)
        c, _ = self.build(("--vibe", "minimal"), h1="28", h2="55"); self.assertEqual(c, 0)
    def test_minimal_rejects_playful_display(self):
        c, o = self.build(("--vibe", "minimal"), h1="28", h2="55", display="Rye"); self.assertEqual(c, 2)
    def test_result_carries_avoid_list(self):
        c, o = self.build(("--vibe", "minimal"), h1="28", h2="55"); j = json.loads(o)
        self.assertTrue(any("italic" in x for x in j["avoid"])); self.assertEqual(j["vibe"], "minimal")
    def test_overused_font_warns(self):
        c, o = self.build(("--vibe", "balanced",), display="Fraunces", text="Work Sans")
        self.assertEqual(c, 0); self.assertTrue(any("AI landing" in w for w in json.loads(o)["taste"]["fonts"]))
    def test_seed_respects_vibe(self):
        for v, ok in (("minimal", {"same family, far lightness", "analogous (20-40 deg)"}), ("vibrant", set(op.REL["vibrant"]))):
            for _ in range(15):
                j = json.loads(self.run_cli("seed", "--vibe", v)[1]); self.assertIn(j["accent_relation"], ok); self.assertEqual(j["vibe"], v)
    def test_no_cream_ground(self):
        class A: pass
        for h in range(0, 360, 10):
            a = A(); a.ground, a.mood, a.h1, a.h2, a.light = "light", "muted", h, (h + 120) % 360, "warm"
            P = op.make_palette(a, __import__("random").Random(h))
            nh = float(P["neutral"]["oklch"].split()[-1].rstrip(")"))
            self.assertFalse(55 <= nh <= 105, (h, nh))
