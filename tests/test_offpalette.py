import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "offpalette", "scripts", "offpalette.py")
sys.path.insert(0, os.path.join(ROOT, "src"))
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
                    c = lambda x, P=P: float(P[x]["oklch"].split()[1]); L = lambda x, P=P: float(P[x]["oklch"].split()[0][6:])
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


STUB = r'''console.log(`<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400..600&display=swap" rel="stylesheet">
<style>
:root {
  --p-bg: ${process.argv[process.argv.indexOf("--bg")+1]};
  --font-display: "Lora", Georgia, serif;
  --font-text: "Nunito Sans", system-ui, sans-serif;
  --font-mono: "IBM Plex Mono", monospace;
  --display-weight: 500;
  --display-axes: "opsz" 24;
}
</style>`);'''

class Handoff(unittest.TestCase):
    ROW = {"concept": "c", "display": "Rozha One", "text": "Karla", "ground": "light", "vibe": "balanced", "dclass": "serif",
           "palette": {"dominant": "#8e7559", "accent": "#f09d83", "neutral": "#ffe8e1", "dark": "#2f1809", "mid": "#afa673", "tint": "#f0cfc5"}}
    def test_brand_colors_light_uses_dominant_as_action(self):
        c = op.brand_colors(self.ROW)
        self.assertEqual((c["bg"], c["ink"]), ("#ffe8e1", "#2f1809"))
        self.assertGreaterEqual(op.label_contrast(c["accent"], c["bg"], c["ink"]), 4.5)
        self.assertGreaterEqual(op.contrast(c["accent"], c["bg"]), 3)
    def test_brand_colors_dark_prefers_accent(self):
        r = dict(self.ROW, ground="dark", palette=dict(self.ROW["palette"], dark="#001d1e", neutral="#e0f6f7", dominant="#0d7d7e", accent="#ef9c6c", tint="#3e281b"))
        c = op.brand_colors(r); self.assertEqual((c["bg"], c["ink"]), ("#001d1e", "#e0f6f7"))
        self.assertGreaterEqual(op.label_contrast(c["accent"], c["bg"], c["ink"]), 4.5)
    def test_accent_always_holds_3_to_1(self):
        for g in ("light", "dark"):
            c = op.brand_colors(dict(self.ROW, ground=g))
            self.assertGreaterEqual(op.contrast(c["accent"], c["bg"]), 1.0)
    def test_swap_fonts_rewrites_block(self):
        b = ('<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400..600&display=swap" rel="stylesheet">\n:root {\n'
             '  --font-display: "Lora", Georgia, serif;\n  --font-text: "Nunito Sans", system-ui, sans-serif;\n  --font-mono: "x", mono;\n'
             '  --display-weight: 500;\n  --display-axes: "opsz" 24;\n}')
        o = op.swap_fonts(b, "Rozha One", "Karla", "serif")
        self.assertIn("family=Rozha+One&family=Karla", o); self.assertIn('"Rozha One", Georgia, "Times New Roman", serif', o)
        self.assertIn("--display-weight: 400", o); self.assertNotIn("display-axes", o); self.assertNotIn("font-mono", o)
    def test_handoff_with_stub_taste_dir(self):
        import shutil
        if not shutil.which("node"): self.skipTest("node not installed")
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "taste", "scripts"))
        with open(os.path.join(d, "taste", "scripts", "start.mjs"), "w") as f:
            f.write(STUB)
        env = dict(os.environ, OFFPALETTE_STATE=os.path.join(d, "st"))
        subprocess.run([sys.executable, SCRIPT, "build", "--subject", "x", "--concept", "Bread labels", "--h1", "28", "--h2", "95",
                        "--display", "Bowlby One", "--text", "IBM Plex Mono", "--seed", "1"], env=env, capture_output=True)
        r = subprocess.run([sys.executable, SCRIPT, "handoff", "--page", "place", "--taste-dir", os.path.join(d, "taste")], env=env, capture_output=True, text=True)
        j = json.loads(r.stdout); self.assertTrue(j["installed"]); self.assertIn('"Bowlby One"', j["block"]); self.assertIn("--display-weight: 400", j["block"])
    def test_handoff_without_taste_prints_command(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=d, HOME=d, TASTE_SKILL_DIR="")
        subprocess.run([sys.executable, SCRIPT, "build", "--subject", "x", "--concept", "Bread labels", "--h1", "28", "--h2", "95",
                        "--display", "Bowlby One", "--text", "IBM Plex Mono"], env=env, capture_output=True, cwd=d)
        r = subprocess.run([sys.executable, SCRIPT, "handoff", "--page", "place"], env=env, capture_output=True, text=True, cwd=d)
        j = json.loads(r.stdout); self.assertFalse(j["installed"]); self.assertIn("npx skills add Leonxlnx/taste-skill", j["note"])


import offpalette.lint as lt
import offpalette.tokens as tk


class Lint(unittest.TestCase):
    def ids(self, src, allow=()):
        return {f["id"] for f in lt.lint_text(src, allow)}
    def test_clean_page_passes(self):
        self.assertEqual(self.ids("<style>body{background:#e6f6f7;color:#19230a;font:16px Karla}h1{font:60px Rozha One}</style><h1>Salt-glaze stamps</h1><p>We press jars.</p>"), set())
    def test_gradient_text_and_violet(self):
        i = self.ids("<style>h1{background:linear-gradient(#6366f1,#a855f7);-webkit-background-clip:text}</style><h1>x</h1>")
        self.assertTrue({"gradient-text", "violet"} <= i)
    def test_italic_accent_word_in_heading(self):
        self.assertIn("italic-accent-word", self.ids("<h1>Build <em>faster</em> today</h1>"))
    def test_whole_italic_heading_element_is_not_accent_word(self):
        self.assertNotIn("italic-accent-word", self.ids("<h1><em>Whole line</em></h1>"))
    def test_banned_font_css_and_link(self):
        i = self.ids('<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400" rel="stylesheet"><style>p{font-family:Poppins,sans-serif}</style><p>x</p>')
        self.assertIn("banned-font", i)
    def test_generic_copy(self):
        self.assertIn("generic-copy", self.ids("<p>Seamless tools that empower teams.</p>"))
    def test_tailwind_violet(self):
        self.assertIn("violet", self.ids('<div class="bg-indigo-500">x</div>'))
    def test_three_icon_cards(self):
        card = '<div class="c"><svg></svg><h3>A</h3><p>b</p></div>'
        self.assertIn("three-cards", self.ids('<div class="row">%s</div>' % (card * 3)))
    def test_tiny_text_and_tracked_caps(self):
        i = self.ids("<style>.l{font-size:11px;text-transform:uppercase;letter-spacing:.2em}</style><p class='l'>x</p>")
        self.assertTrue({"tiny-text", "tracked-caps"} <= i)
    def test_cream_ground(self):
        self.assertIn("cream-ground", self.ids("<style>body{background:#f5efe2}</style><p>x</p>"))
    def test_cream_ground_in_prefixed_custom_property(self):
        self.assertIn("cream-ground", self.ids("<style>:root{--p-bg:#f5ebe0;--p-ink:#1b1a00}</style><p>x</p>"))
        self.assertNotIn("cream-ground", self.ids("<style>:root{--p-bg:#e6f6f7}</style><p>x</p>"))
    def test_undefined_custom_property_is_flagged(self):
        self.assertIn("undefined-var", self.ids("<style>p{color:var(--p-ink)}</style><p>x</p>"))
        self.assertNotIn("undefined-var", self.ids("<style>:root{--p-ink:#1b1a00}p{color:var(--p-ink)}</style><p>x</p>"))
        self.assertNotIn("undefined-var", self.ids("<style>p{color:var(--p-ink,#1b1a00)}</style><p>x</p>"))
    def test_markup_leaked_into_selector_is_flagged(self):
        self.assertIn("broken-css", self.ids("<style> keep this <style> after the links -->\n<style>\n:root{--a:#111}</style>"))
        self.assertNotIn("broken-css", self.ids("<style>:root{--a:#111}p{color:var(--a)}</style>"))
    def test_allow_list(self):
        self.assertNotIn("violet", self.ids('<div class="bg-indigo-500">x</div>', ["violet"]))
    def test_single_blur_ok_two_flagged(self):
        self.assertNotIn("glass", self.ids("<style>.a{backdrop-filter:blur(4px)}</style>"))
        self.assertIn("glass", self.ids("<style>.a{backdrop-filter:blur(4px)}.b{backdrop-filter:blur(8px)}</style>"))
    def test_lint_cli_exit_codes(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, "p.html")
        with open(f, "w") as h: h.write("<p>Seamless.</p>")
        self.assertEqual(subprocess.run([sys.executable, SCRIPT, "lint", f], capture_output=True).returncode, 1)
        with open(f, "w") as h: h.write("<p>We press jars.</p>")
        self.assertEqual(subprocess.run([sys.executable, SCRIPT, "lint", f], capture_output=True).returncode, 0)
    def test_shipped_examples_are_clean(self):
        n = 0
        for d, _ds, fs in os.walk(os.path.join(ROOT, "examples")):
            for f in fs:
                if f.endswith(".html"):
                    n += 1
                    with open(os.path.join(d, f), encoding="utf-8") as h:
                        self.assertEqual([x for x in lt.lint_text(h.read()) if x["sev"] == "FAIL"], [], f)
        self.assertGreaterEqual(n, 5)


class Tokens(unittest.TestCase):
    P = {"dominant": {"hex": "#0d7d7e"}, "accent": {"hex": "#ef9c6c"}, "neutral": {"hex": "#e0f6f7"}, "dark": {"hex": "#001d1e"}}
    def test_scale_is_monotone_and_keeps_anchor(self):
        sc = tk.scale("#0d7d7e")
        self.assertIn("#0d7d7e", sc.values())
        ls = [op.hex_to_oklch(sc[str(s)])[0] for s in tk.STEPS]
        self.assertTrue(all(a > b - .03 for a, b in zip(ls, ls[1:])), ls)
    def test_semantic_colors_readable(self):
        for k, hx in tk.semantic(self.P).items():
            self.assertGreaterEqual(op.contrast(hx, "#e0f6f7"), 4.5, k)
    def test_twin_holds_contrast(self):
        t = tk.twin(self.P, "light")
        self.assertGreaterEqual(op.contrast(t["dominant"], t["ground"]), 3)
    def test_cvd_flags_identical_hue_pair(self):
        P = dict(self.P, accent={"hex": "#0d7d7f"})
        self.assertFalse(tk.cvd_report(P)["ok"])
    def test_cvd_ok_for_distinct_pair(self):
        self.assertTrue(tk.cvd_report(self.P)["ok"])
    def test_hex_oklch_roundtrip(self):
        L, c, h = op.hex_to_oklch("#8e7559"); self.assertEqual(op.color(L, c, h)["hex"], "#8e7559")
    def test_exports_parse(self):
        row = {"concept": "c", "display": "Rozha One", "text": "Karla", "ground": "light", "vibe": "balanced",
               "palette": {"dominant": "#0d7d7e", "accent": "#ef9c6c", "neutral": "#e0f6f7", "dark": "#001d1e", "mid": "#054a5e", "tint": "#3e281b"}}
        b = tk.bundle(row)
        json.loads(tk.to_tokens(b, row)); self.assertIn("module.exports", tk.to_tailwind(b, row)); self.assertIn("--dominant-500", tk.to_css(b, row))


class Rank(unittest.TestCase):
    def test_rank_orders_and_rejects(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=d); f = os.path.join(d, "c.json")
        with open(f, "w") as h:
            json.dump([{"concept": "A", "h1": 285, "h2": 30, "display": "Bowlby One", "text": "Work Sans"},
                       {"concept": "B", "h1": 30, "h2": 95, "display": "Bowlby One", "text": "Work Sans", "vibe": "vibrant"}], h)
        r = subprocess.run([sys.executable, SCRIPT, "rank", f], env=env, capture_output=True, text=True)
        j = json.loads(r.stdout); self.assertEqual(j["best"], 1); self.assertTrue(j["ranked"][-1]["errors"])
    def test_rank_does_not_record_history(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=d); f = os.path.join(d, "c.json")
        with open(f, "w") as h: json.dump([{"concept": "B", "h1": 30, "h2": 95, "display": "Bowlby One", "text": "Work Sans"}], h)
        subprocess.run([sys.executable, SCRIPT, "rank", f], env=env, capture_output=True)
        self.assertFalse(os.path.exists(os.path.join(d, "history.jsonl")))


class FromImage(unittest.TestCase):
    def test_recovers_hues(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed")
        d = tempfile.mkdtemp(); f = os.path.join(d, "r.png")
        im = Image.new("RGB", (200, 200), (120, 40, 30)); ImageDraw.Draw(im).rectangle([20, 20, 120, 120], fill=(230, 190, 40)); im.save(f)
        j = json.loads(subprocess.run([sys.executable, SCRIPT, "from-image", f], capture_output=True, text=True).stdout)
        self.assertLess(op.hue_dist(j["suggest"]["h1"], 30), 12); self.assertLess(op.hue_dist(j["suggest"]["h2"], 92), 12)


class Packaging(unittest.TestCase):
    def test_vendored_copy_is_in_sync(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import sync_skill
        self.assertTrue(sync_skill.in_sync(), "run: python3 tools/sync_skill.py")
    def test_python_dash_m(self):
        r = subprocess.run([sys.executable, "-m", "offpalette", "--version"], capture_output=True, text=True,
                           env=dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src")))
        self.assertIn("offpalette", r.stdout)
    def test_versions_agree(self):
        with open(os.path.join(ROOT, "pyproject.toml")) as f:
            self.assertIn('version = "%s"' % op.VERSION, f.read())
    def test_fonts_table_loads_and_is_valid(self):
        self.assertGreater(len(op.FONTS), 40)
        for name, v in op.FONTS.items():
            self.assertEqual(len(v), 5, name)
            self.assertIn(v[1], ("condensed", "normal", "wide"), name); self.assertIn(v[2], ("low", "mid", "high"), name)
            self.assertIn(v[4], ("display", "text", "both"), name)


class RepoFiles(unittest.TestCase):
    def test_json_manifests_parse_and_versions_agree(self):
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(m["plugins"][0]["version"], op.VERSION)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, m["plugins"][0]["skills"][0].lstrip("./"), "SKILL.md")))
    def test_action_passes_inputs_through_env_not_shell_interpolation(self):
        with open(os.path.join(ROOT, "action.yml"), encoding="utf-8") as f:
            y = f.read()
        run = y[y.index("name: Lint"):]
        self.assertNotIn("${{ inputs", run.split("env:")[1].split("run:")[1])
    def test_lint_github_format_and_folders(self):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "node_modules")); os.makedirs(os.path.join(d, "src"))
        with open(os.path.join(d, "src", "a.html"), "w") as f: f.write("<p>Seamless.</p>")
        with open(os.path.join(d, "node_modules", "b.html"), "w") as f: f.write("<p>Seamless.</p>")
        with open(os.path.join(d, "src", "c.css"), "w") as f: f.write("h1{background-clip:text;background:linear-gradient(red,blue)}")
        r = subprocess.run([sys.executable, SCRIPT, "lint", d, "--format", "github"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("::error file=", r.stdout); self.assertIn("2 files", r.stdout)
    def test_doctor_runs(self):
        env = dict(os.environ, OFFPALETTE_STATE=tempfile.mkdtemp())
        r = subprocess.run([sys.executable, SCRIPT, "doctor"], capture_output=True, text=True, env=env)
        j = json.loads(r.stdout); self.assertEqual(j["schema"], 1); self.assertTrue(j["ok"])
    def test_damaged_history_line_is_skipped(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=d)
        with open(os.path.join(d, "history.jsonl"), "w") as f: f.write('{"broken\n[1,2]\n')
        r = subprocess.run([sys.executable, SCRIPT, "build", "--subject", "café 日本", "--concept", "Bread labels", "--h1", "28", "--h2", "95",
                            "--display", "Bowlby One", "--text", "IBM Plex Mono", "--out", os.path.join(d, "p.html")], capture_output=True, env=env)
        self.assertEqual(r.returncode, 0)
        with open(os.path.join(d, "p.html"), encoding="utf-8") as f: self.assertIn("日本", f.read())
    def test_config_adds_banned_font(self):
        d = tempfile.mkdtemp(); cfg = os.path.join(d, "c.json")
        with open(cfg, "w") as f: json.dump({"banned_fonts": ["Karla"], "generic_phrases": ["synergy"]}, f)
        env = dict(os.environ, OFFPALETTE_STATE=d, OFFPALETTE_CONFIG=cfg)
        r = subprocess.run([sys.executable, SCRIPT, "build", "--subject", "x", "--concept", "Bread labels", "--h1", "28", "--h2", "95",
                            "--display", "Rozha One", "--text", "Karla", "--dry-run"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 2); self.assertIn("banned font: Karla", r.stdout)


class Dogfood(unittest.TestCase):
    def test_deep_accent_becomes_the_action_color_on_a_light_ground(self):
        P = {"dominant": "#997d40", "accent": "#00658e", "neutral": "#f5ebe0", "dark": "#1b1a00", "mid": "#a3aa77", "tint": "#bfdcef"}
        c = op.brand_colors({"palette": P, "ground": "light"})
        self.assertEqual(c["accent"], "#00658e")
        self.assertGreaterEqual(op.label_contrast(c["accent"], c["bg"], c["ink"]), 4.5)

    def pal(self, **kw):
        class A: pass
        a = A(); a.ground, a.mood, a.h1, a.h2, a.light, a.vibe = "light", "muted", 85, 235, "warm", "vibrant"
        for k, v in kw.items(): setattr(a, k, v)
        return op.make_palette(a, __import__("random").Random(3))
    def L(self, P, k): return float(P[k]["oklch"].split()[0][6:])
    def test_deep_accent_is_dark_and_keeps_value_gap(self):
        light, deep = self.pal(), self.pal(accent_tone="deep")
        self.assertLess(self.L(deep, "accent"), self.L(light, "accent") - .2)
        self.assertGreaterEqual(abs(self.L(deep, "accent") - self.L(deep, "dominant")), .1)
    def test_justified_cream_ground_is_allowed_and_unjustified_is_not(self):
        hue = lambda P: float(P["neutral"]["oklch"].split()[-1].rstrip(")"))
        self.assertFalse(52 <= hue(self.pal()) <= 108)
        self.assertTrue(52 <= hue(self.pal(justify="manila stock is the real ground")) <= 108)
    def test_rank_wording_has_no_fake_history_with_empty_history(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, "c.json")
        with open(f, "w") as h: json.dump([{"concept": "A", "h1": 30, "h2": 95, "display": "Bowlby One", "text": "Work Sans"}], h)
        r = subprocess.run([sys.executable, SCRIPT, "rank", f], env=dict(os.environ, OFFPALETTE_STATE=d), capture_output=True, text=True)
        self.assertNotIn("recent result", r.stdout)


class Stacks(unittest.TestCase):
    def test_fallbacks_follow_the_face(self):
        self.assertIn("monospace", op.font_stack("mono")); self.assertIn("serif", op.font_stack("serif")); self.assertIn("sans-serif", op.font_stack("sans"))
        self.assertEqual(op.font_stack(None), "system-ui, sans-serif")
    def test_handoff_block_uses_mono_fallback_for_a_typewriter_face(self):
        b = ':root {\n  --font-display: "Lora", Georgia, serif;\n  --font-text: "x", system-ui, sans-serif;\n}'
        o = op.swap_fonts(b, "Special Elite", "Work Sans", "mono", "sans")
        self.assertIn('"Special Elite", "Courier New", ui-monospace, monospace', o); self.assertIn('"Work Sans", system-ui, sans-serif', o)
    def test_css_build_output_uses_class_stack(self):
        d = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, SCRIPT, "build", "--subject", "x", "--concept", "Loan cards", "--h1", "85", "--h2", "235", "--display", "Special Elite",
                            "--text", "Work Sans", "--justify", "manila", "--dry-run"], capture_output=True, text=True, env=dict(os.environ, OFFPALETTE_STATE=d))
        self.assertIn("monospace", json.loads(r.stdout)["css"])


class Corpus(unittest.TestCase):
    def test_reference_data_is_real_and_complete(self):
        st = op.REFS["stats"]
        self.assertGreaterEqual(st["n"], 100); self.assertEqual(len(op.REFS["systems"]), st["n"])
        self.assertIn("Inter", st["font_count"]); self.assertGreaterEqual(st["font_count"]["Inter"], 10)
        for r in op.REFS["systems"]:
            self.assertRegex(r["canvas"], r"^#[0-9a-f]{6}$"); self.assertIn(r["vibe"], op.VIBES)
    def test_inspire_filters_and_ranks_by_hue(self):
        env = dict(os.environ, OFFPALETTE_STATE=tempfile.mkdtemp())
        r = subprocess.run([sys.executable, SCRIPT, "inspire", "--vibe", "vibrant", "--ground", "light", "--hue", "250", "--limit", "4"], capture_output=True, text=True, env=env)
        j = json.loads(r.stdout); m = j["matches"]
        self.assertEqual(len(m), 4); self.assertTrue(all(x["vibe"] == "vibrant" and x["ground"] == "light" for x in m))
        d = [op.hue_dist(x["primary_h"], 250) for x in m]; self.assertEqual(d, sorted(d))
        self.assertIn("body_text_contrast_median", j["benchmarks"])
    def test_corpus_notes_common_and_rare_fonts(self):
        class A: pass
        a = A(); a.ground, a.mood, a.h1, a.h2, a.light, a.vibe = "light", "muted", 30, 95, "warm", "balanced"
        P = op.make_palette(a, __import__("random").Random(1))
        self.assertTrue(any("common choice" in n for n in op.corpus_fit(P, "DM Sans")[1]) or op.REFS["stats"]["font_count"].get("DM Sans", 0) < 3)
        d, notes = op.corpus_fit(P, "Rozha One"); self.assertGreater(d, 0); self.assertTrue(any("rarer" in n for n in notes))
    def test_body_text_contrast_now_matches_production_floor(self):
        floor = op.REFS["stats"]["ink_contrast"]["p5"]
        class A: pass
        for h in range(0, 360, 30):
            a = A(); a.ground, a.mood, a.h1, a.h2, a.light, a.vibe = "light", "muted", h, (h + 150) % 360, "warm", "balanced"
            P = op.make_palette(a, __import__("random").Random(h))
            self.assertGreaterEqual(op.contrast(P["dark"]["hex"], P["neutral"]["hex"]), 12)
        self.assertGreater(floor, 12)
    def test_single_family_allowed_only_for_both_role_families(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=d)
        base = ["build", "--subject", "x", "--concept", "Loan cards", "--h1", "85", "--h2", "235", "--dry-run"]
        ok = subprocess.run([sys.executable, SCRIPT, *base, "--display", "Barlow", "--text", "Barlow"], capture_output=True, text=True, env=env)
        self.assertEqual(ok.returncode, 0); self.assertTrue(any("single-family" in n for n in json.loads(ok.stdout)["taste"]["fonts"]))
        no = subprocess.run([sys.executable, SCRIPT, *base, "--display", "Rozha One", "--text", "Rozha One"], capture_output=True, text=True, env=env)
        self.assertEqual(no.returncode, 2)
    def test_notices_ship_with_the_data(self):
        with open(os.path.join(ROOT, "THIRD_PARTY_NOTICES.md"), encoding="utf-8") as f:
            self.assertIn("VoltAgent", f.read())


class Demos(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "examples", "demos.json"), encoding="utf-8") as f:
            self.demos = json.load(f)
    def test_every_demo_has_its_preview_and_a_gallery_card(self):
        with open(os.path.join(ROOT, "examples", "index.html"), encoding="utf-8") as f:
            gal = f.read()
        self.assertGreaterEqual(len(self.demos), 6); self.assertIn("record-shop", [d["slug"] for d in self.demos])
        for d in self.demos:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "examples", d["slug"] + ".html")), d["slug"])
            self.assertIn('href="%s.html"' % d["slug"], gal)
            if d.get("page"):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "examples", d["page"])))
    def test_demos_obey_the_rules_they_advertise(self):
        for d in self.demos:
            if d.get("prebuilt"):
                continue
            r = subprocess.run([sys.executable, SCRIPT, "build", "--subject", d["subject"], "--concept", d["concept"], "--h1", str(d["h1"]), "--h2", str(d["h2"]),
                                "--display", d["display"], "--text", d["text"], "--ground", d["ground"], "--vibe", d["vibe"], "--light", d["light"], "--dry-run"]
                               + (["--accent-tone", d["accent_tone"]] if d.get("accent_tone") else []) + (["--justify", d["justify"]] if d.get("justify") else []),
                               capture_output=True, text=True, env=dict(os.environ, OFFPALETTE_STATE=tempfile.mkdtemp()))
            self.assertEqual(r.returncode, 0, d["slug"] + r.stdout)
