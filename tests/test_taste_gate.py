"""Optional end-to-end check: a handed-off palette must pass Taste Skill's own browser gate on button and text contrast.
Runs only when TASTE_SKILL_DIR (folder with scripts/start.mjs), CHROME_PATH and node are available."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "offpalette", "scripts", "offpalette.py")
TD, CH = os.environ.get("TASTE_SKILL_DIR"), os.environ.get("CHROME_PATH")


@unittest.skipUnless(TD and CH and shutil.which("node") and os.path.isfile(os.path.join(TD or "", "scripts", "consistency.mjs")),
                     "set TASTE_SKILL_DIR and CHROME_PATH to run")
class Gate(unittest.TestCase):
    def test_handoff_passes_contrast_checks(self):
        d = tempfile.mkdtemp(); env = dict(os.environ, OFFPALETTE_STATE=os.path.join(d, "st"))
        for i, (h1, h2, g, v) in enumerate([(28, 95, "light", "vibrant"), (195, 50, "dark", "balanced"), (150, 120, "light", "minimal")]):
            subprocess.run([sys.executable, SCRIPT, "build", "--subject", "x", "--concept", "Source %d" % i, "--h1", str(h1), "--h2", str(h2),
                            "--display", ["Bowlby One", "Rozha One", "Gloock"][i], "--text", ["IBM Plex Mono", "Karla", "Public Sans"][i],
                            "--ground", g, "--vibe", v, "--seed", str(i)], env=env, capture_output=True, check=True)
            blk = subprocess.run([sys.executable, SCRIPT, "handoff", "--page", "place", "--taste-dir", TD], env=env, capture_output=True, text=True)
            block = json.loads(blk.stdout)["block"]
            proj = os.path.join(d, "p%d" % i); shutil.copytree(os.path.join(TD, "assets"), os.path.join(proj, "assets"))
            page = open(os.path.join(proj, "assets", "starter.html")).read()
            page = re.sub(r"<style>:root \{ /\* --p-\*.*?\*/ \}</style>", lambda m, b=block: b, page, count=1, flags=re.S)
            open(os.path.join(proj, "index.html"), "w").write(page)
            r = subprocess.run(["node", os.path.join(TD, "scripts", "consistency.mjs"), "index.html", "--quick", "--widths", "1440,390",
                                "--profile", ".taste-skill/chrome", "--page", "place", "--no-slow", "--json"], cwd=proj, capture_output=True, text=True,
                               env=dict(os.environ, CHROME_PATH=CH), timeout=280)
            j = json.loads(r.stdout)
            self.assertEqual(j["checks"].get("button-contrast"), "PASS", i)
            self.assertNotEqual(j["checks"].get("text-contrast"), "FAIL", i)


if __name__ == "__main__":
    unittest.main()
