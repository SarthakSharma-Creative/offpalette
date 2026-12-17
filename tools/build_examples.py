#!/usr/bin/env python3
"""Rebuild every demo in examples/demos.json (each with its own clean history) and the gallery page examples/index.html."""
import html
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")
CLI = os.path.join(ROOT, "skills", "offpalette", "scripts", "offpalette.py")


def build(d):
    st = tempfile.mkdtemp()
    cmd = [sys.executable, CLI, "build", "--subject", d["subject"], "--concept", d["concept"], "--h1", str(d["h1"]), "--h2", str(d["h2"]),
           "--display", d["display"], "--text", d["text"], "--ground", d["ground"], "--vibe", d["vibe"], "--light", d["light"],
           "--seed", str(d["seed"]), "--out", os.path.join(EX, d["slug"] + ".html")]
    if d.get("accent_tone"):
        cmd += ["--accent-tone", d["accent_tone"]]
    if d.get("justify"):
        cmd += ["--justify", d["justify"]]
    r = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, OFFPALETTE_STATE=st))
    if r.returncode:
        raise SystemExit("build failed for %s: %s" % (d["slug"], r.stdout or r.stderr))
    return {k: v["hex"] for k, v in json.loads(r.stdout)["palette"].items()}


def gallery(demos):
    cards = []
    for d in demos:
        sw = "".join('<i style="background:%s" title="%s %s"></i>' % (h, r, h) for r, h in d["palette"].items())
        page = ('<a href="%s">page</a>' % html.escape(d["page"])) if d.get("page") else ""
        cards.append('<article><div class="sw">%s</div><h2><a href="%s.html">%s</a></h2><p class="c">%s</p>'
                     '<p class="m">%s, %s, %s ground. %s + %s. %s</p></article>' % (
                         sw, d["slug"], html.escape(d["subject"]), html.escape(d["concept"]), d["vibe"], d["light"] + " light", d["ground"],
                         html.escape(d["display"]), html.escape(d["text"]), page))
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>offpalette demos</title>
<style>
:root{--bg:#f2eee8;--ink:#1d1a16;--muted:#5c554b;--rule:#cfc7ba}
@media (prefers-color-scheme:dark){:root{--bg:#171512;--ink:#ece7df;--muted:#a79f92;--rule:#3a352e}}
*{box-sizing:border-box;margin:0}
body{background:var(--bg);color:var(--ink);font:17px/1.55 "Trebuchet MS",Verdana,sans-serif;padding:clamp(20px,5vw,56px)}
h1{font:400 clamp(34px,6vw,64px)/1 Georgia,serif;margin-bottom:12px}
.lead{color:var(--muted);max-width:56ch;margin-bottom:40px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:28px}
article{border-top:2px solid var(--ink);padding-top:14px}
.sw{display:flex;height:56px;margin-bottom:14px}.sw i{flex:1}
h2{font:400 24px/1.2 Georgia,serif}h2 a{color:inherit}
.c{margin:6px 0 10px}.m{color:var(--muted);font-size:15px}.m a{color:var(--ink)}
</style></head><body>
<h1>offpalette demos</h1>
<p class="lead">Each card is a real run of the skill: a concept taken from an object, a palette measured in OKLCH, and a font pair that passed the taste rules. Open a demo to see the preview.</p>
<div class="grid">%s</div>
</body></html>""" % "\n".join(cards)


def main():
    with open(os.path.join(EX, "demos.json"), encoding="utf-8") as f:
        demos = json.load(f)
    for d in demos:
        if d.get("prebuilt"):
            if not os.path.isfile(os.path.join(EX, d["slug"] + ".html")):
                raise SystemExit("missing prebuilt demo " + d["slug"])
        else:
            d["palette"] = build(d)
    with open(os.path.join(EX, "index.html"), "w", encoding="utf-8") as f:
        f.write(gallery(demos))
    print("built %d demos and examples/index.html" % len(demos))


if __name__ == "__main__":
    main()
