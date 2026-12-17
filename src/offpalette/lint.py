"""offpalette lint: static checks for the AI-slop tells in a finished HTML/CSS page. Standard library only."""
import os
import re
import sys
from html.parser import HTMLParser

from . import core as _core

BAN_FONTS = _core.BAN
OVERUSED = _core.OVERUSED
GENERIC = ["streamline", "empower", "supercharge", "seamless", "world-class", "enterprise-grade", "cutting-edge", "unlock the power",
           "elevate your", "revolutionize", "game-changer", "game changing", "next-generation", "next-gen", "all-in-one",
           "to the next level", "in today's fast-paced", "welcome to", "harness the power", "reimagine", "leverage"]
GENERIC += [str(x).lower() for x in _core.CONFIG.get("generic_phrases", [])]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705\u2728]")
TW_VIOLET = re.compile(r"\b(?:bg|text|from|via|to|border|ring|fill|stroke|shadow|outline|decoration)-(?:indigo|violet|purple|fuchsia)-\d{2,3}\b")
VOID = {"br", "hr", "img", "input", "meta", "link", "area", "base", "col", "embed", "source", "track", "wbr"}


def _oklch(hx):
    from . import core
    return core.hex_to_oklch(hx)


def _to_hex(tok):
    tok = tok.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", tok)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        return "#" + h[:6] if len(h) >= 6 else None
    m = re.fullmatch(r"rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)", tok)
    if m:
        return "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups())
    m = re.fullmatch(r"hsla?\(\s*([\d.]+)(?:deg)?[ ,]+([\d.]+)%[ ,]+([\d.]+)%", tok)
    if m:
        import colorsys
        h, sa, l = float(m.group(1)) / 360, float(m.group(2)) / 100, float(m.group(3)) / 100
        r, g, b = colorsys.hls_to_rgb(h, l, sa)
        return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))
    return None


class Node:
    def __init__(self, tag, attrs, line):
        self.tag, self.attrs, self.line, self.kids, self.text, self.parent = tag, dict(attrs), line, [], "", None

    def classes(self):
        return (self.attrs.get("class") or self.attrs.get("classname") or "").split()

    def all_text(self):
        return (self.text + "".join(k.all_text() for k in self.kids)).strip()

    def walk(self):
        yield self
        for k in self.kids:
            yield from k.walk()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [], 0)
        self.cur = self.root
        self.styles, self.in_style, self.links = [], False, []

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.getpos()[0])
        n.parent = self.cur
        self.cur.kids.append(n)
        if tag == "link":
            self.links.append((n.attrs.get("href", ""), n.line))
        if tag == "style":
            self.in_style = True
            self.styles.append([n.line, ""])
        if tag not in VOID:
            self.cur = n

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False
        c = self.cur
        while c is not self.root and c.tag != tag:
            c = c.parent
        if c is not self.root:
            self.cur = c.parent

    def handle_data(self, data):
        if self.in_style:
            self.styles[-1][1] += data
        elif self.cur.tag not in ("script",):
            self.cur.text += data


def _css_rules(css, base_line=1):
    """Yield (selector, body, line) for each rule, flattening at-rules."""
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel = m.group(1).strip()
        sel = sel.split("}")[-1].strip()
        yield sel, m.group(2), base_line + css.count("\n", 0, m.start())


def lint_text(src, allow=()):
    allow = set(allow)
    F = []

    def add(id_, sev, line, msg):
        if id_ not in allow:
            F.append({"id": id_, "sev": sev, "line": line, "msg": msg})

    t = Tree()
    t.feed(src)
    css_blocks = [(ln, css) for ln, css in t.styles]
    for n in t.root.walk():
        if n.attrs.get("style"):
            css_blocks.append((n.line, "x{%s}" % n.attrs["style"]))
    rules = []
    for ln, css in css_blocks:
        css = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), css, flags=re.S)
        rules += list(_css_rules(css, ln))

    # colors: violet and pure black/white
    for sel, body, ln in rules:
        for prop, val in re.findall(r"([\w-]+)\s*:\s*([^;]+)", body):
            for tok in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)", val):
                hx = _to_hex(tok)
                if not hx:
                    continue
                L, c, h = _oklch(hx)
                if c >= .04 and 262 <= h <= 330:
                    add("violet", "FAIL", ln, "violet/indigo color %s in '%s': the best-known AI default" % (tok, sel[:40]))
                if hx in ("#000000", "#ffffff") and prop in ("color", "background", "background-color"):
                    add("pure-bw", "WARN", ln, "pure %s as %s in '%s'; use a tinted near-black or near-white" % (tok, prop, sel[:40]))
            if re.search(r"\b(?:purple|violet|indigo|lavender|fuchsia)\b", val, re.I) and not prop.startswith("--") or \
               (prop.startswith("--") and re.search(r"\b(?:purple|violet|indigo|lavender)\b", val, re.I)):
                add("violet", "FAIL", ln, "named violet color in '%s'" % sel[:40])
            if re.search(r"oklch\(\s*[\d.%]+\s+([\d.]+)\s+([\d.]+)", val):
                for cc, hh in re.findall(r"oklch\(\s*[\d.%]+\s+([\d.]+)\s+([\d.]+)", val):
                    if float(cc) >= .04 and 262 <= float(hh) <= 330:
                        add("violet", "FAIL", ln, "violet oklch color in '%s'" % sel[:40])
        # gradient text
        if re.search(r"background-clip\s*:\s*text", body) and "gradient" in body:
            add("gradient-text", "FAIL", ln, "gradient text in '%s'" % sel[:40])
        elif re.search(r"background-clip\s*:\s*text", body):
            add("gradient-text", "WARN", ln, "background-clip:text in '%s' (a gradient is likely applied elsewhere)" % sel[:40])
        # italic headline
        if re.search(r"\bh[1-3]\b", sel) and re.search(r"font-style\s*:\s*italic", body) and not re.search(r"\b(em|i|span)\b", sel):
            add("italic-hero", "FAIL", ln, "italic headline in '%s'" % sel[:40])
        # small text
        for sz in re.findall(r"font-size\s*:\s*([\d.]+)(px|rem|em)", body):
            px = float(sz[0]) * (1 if sz[1] == "px" else 16)
            if px < 12:
                add("tiny-text", "FAIL", ln, "font-size %s%s (%dpx) in '%s'; nothing under 13px" % (sz[0], sz[1], px, sel[:40]))
            elif px < 13:
                add("tiny-text", "WARN", ln, "font-size %s%s (%dpx) in '%s'; nothing under 13px" % (sz[0], sz[1], px, sel[:40]))
        # tracked capitals
        if re.search(r"text-transform\s*:\s*uppercase", body):
            ls = re.search(r"letter-spacing\s*:\s*([\d.]+)(em|px)", body)
            if ls and ((ls.group(2) == "em" and float(ls.group(1)) >= .08) or (ls.group(2) == "px" and float(ls.group(1)) >= 1.5)):
                add("tracked-caps", "WARN", ln, "tracked capitals in '%s'; use sentence-case labels" % sel[:40])
        # pills, stripes, glass
        if re.search(r"(badge|pill|eyebrow|chip)", sel, re.I) and re.search(r"border-radius\s*:\s*(?:9{3,}|\d{3,}px|999)", body):
            add("pill-badge", "WARN", ln, "badge/pill '%s'" % sel[:40])
        if re.search(r"border-left\s*:\s*([3-9]|\d{2})px", body) and not re.search(r"\bnav\b|\bli\b|blockquote", sel):
            add("left-stripe", "WARN", ln, "left-border accent stripe on '%s'" % sel[:40])
        if re.search(r"backdrop-filter\s*:\s*blur", body):
            add("glass", "WARN", ln, "backdrop blur on '%s'" % sel[:40])
        # fonts in CSS
        for fam in re.findall(r"font-family\s*:\s*([^;]+)", body):
            first = fam.split(",")[0].strip().strip("'\"").lower()
            if first in BAN_FONTS:
                add("banned-font", "FAIL", ln, "banned font '%s' in '%s'" % (first, sel[:40]))
            elif first in OVERUSED:
                add("overused-font", "WARN", ln, "'%s' is a favorite of AI landing pages; keep it roman" % first)
        if re.search(r"(?:^|[\s,>])(h[1-3]|\.hero[\w-]*|\.headline)\s+(?:em|i)\b", sel) and re.search(r"font-style\s*:\s*italic", body):
            add("italic-accent-word", "FAIL", ln, "italic accent word styled inside a headline ('%s')" % sel[:40])
    if sum(1 for f in F if f["id"] == "glass") < 2:  # one blur is fine; glass on glass needs two
        F[:] = [f for f in F if f["id"] != "glass"]
    # Google Fonts links
    for href, ln in t.links:
        if "fonts.googleapis.com" in href:
            for fam in re.findall(r"family=([^&:;]+)", href):
                name = fam.replace("+", " ").lower()
                if name in BAN_FONTS:
                    add("banned-font", "FAIL", ln, "banned font '%s' loaded" % name)
                elif name in OVERUSED:
                    add("overused-font", "WARN", ln, "'%s' is a favorite of AI landing pages" % name)

    # DOM checks
    for n in t.root.walk():
        cls = " ".join(n.classes())
        if TW_VIOLET.search(cls):
            add("violet", "FAIL", n.line, "violet/indigo Tailwind class '%s'" % TW_VIOLET.search(cls).group(0))
        if re.search(r"\bbg-clip-text\b", cls) and re.search(r"bg-gradient|from-", cls):
            add("gradient-text", "FAIL", n.line, "gradient text via Tailwind (bg-clip-text)")
        if n.tag in ("h1", "h2", "h3"):
            whole = n.all_text()
            for k in n.walk():
                if k is n or k.tag not in ("em", "i", "span"):
                    continue
                ital = k.tag in ("em", "i") or re.search(r"italic", k.attrs.get("style", "") + " " + " ".join(k.classes()))
                if ital and k.all_text() and len(k.all_text()) < len(whole):
                    add("italic-accent-word", "FAIL", k.line, "one italic word inside a headline: '%s'" % k.all_text()[:30])
                    break
            if EMOJI.search(whole):
                add("emoji-icon", "WARN", n.line, "emoji in a heading")
        if n.tag in ("li", "button", "a") and EMOJI.match(n.all_text()[:2] or "x"):
            add("emoji-icon", "WARN", n.line, "emoji used as an icon in <%s>" % n.tag)
        if re.search(r"(badge|pill|eyebrow)", cls, re.I) and n.tag in ("span", "div", "p"):
            add("pill-badge", "WARN", n.line, "badge/eyebrow pill '%s'" % cls[:30])
        # three identical cards
        kids = [k for k in n.kids if k.tag not in ("script", "style")]
        if len(kids) == 3 and len({(k.tag, tuple(k.classes())) for k in kids}) == 1 and kids[0].classes():
            if all(any(x.tag in ("h3", "h4") for x in k.walk()) and any(x.tag == "p" for x in k.walk()) for k in kids) and \
               all(any(x.tag in ("svg", "img", "i") or EMOJI.search(x.text) for x in k.walk()) for k in kids):
                add("three-cards", "WARN", n.line, "a row of three identical icon cards")
    # markup leaked into CSS (a stray comment or tag in a selector): the browser drops that whole rule
    for sel, _body, ln in rules:
        if re.search(r"<|-->|<!--", sel):
            add("broken-css", "FAIL", ln, "markup leaked into a CSS selector ('%s'); the browser drops this rule and everything in it" % " ".join(sel.split())[:60])
    # custom properties used but never defined: a broken :root block silently drops the whole palette
    defined = set()
    for _sel, body_, _ln in rules:
        defined |= set(re.findall(r"(--[\w-]+)\s*:", body_))
    has_sheet = any(n.tag == "link" and "stylesheet" in (n.attrs.get("rel") or "") and "fonts.g" not in (n.attrs.get("href") or "") for n in t.root.walk())
    reported = set()
    for _sel, body_, ln in rules:
        for m in re.finditer(r"var\(\s*(--[\w-]+)\s*\)", body_):
            if m.group(1) not in defined and m.group(1) not in reported:
                reported.add(m.group(1))
                add("undefined-var", "WARN" if has_sheet else "FAIL", ln,
                    "var(%s) is used but never defined in this file; a broken :root block drops the palette silently" % m.group(1))
    # copy
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S | re.I)
    plain = re.sub(r"<[^>]+>", lambda m: " " * len(m.group(0)), body)
    for phrase in GENERIC:
        for m in re.finditer(re.escape(phrase), plain, re.I):
            add("generic-copy", "FAIL", plain.count("\n", 0, m.start()) + 1, "generic copy: '%s'; say what the thing literally does" % phrase)
    # cream ground
    for sel, body_, ln in rules:
        if re.fullmatch(r"(?:html|body|:root|html\s*,\s*body)", sel.strip()):
            for _prop, val in re.findall(r"(background(?:-color)?|--[\w-]*(?:bg|background|ground)[\w-]*)\s*:\s*([^;]+)", body_):
                hx = _to_hex(val.strip().split()[0]) if val.strip() else None
                if hx:
                    L, c, h = _oklch(hx)
                    if L > .9 and c < .05 and 55 <= h <= 105:
                        add("cream-ground", "WARN", ln, "cream/beige page ground %s: the AI-default background" % hx)
    seen, out = set(), []
    for f in sorted(F, key=lambda x: (x["line"], x["id"])):
        k = (f["id"], f["line"], f["msg"])
        if k not in seen:
            seen.add(k)
            out.append(f)
    return out


EXTS = (".html", ".htm", ".css", ".vue", ".svelte", ".astro", ".jsx", ".tsx")
SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__"}


def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for d, ds, fs in os.walk(p):
                ds[:] = sorted(x for x in ds if x not in SKIP)
                out += [os.path.join(d, f) for f in sorted(fs) if f.lower().endswith(EXTS)]
        else:
            out.append(p)
    return out


def lint_file(path, allow):
    with open(path, encoding="utf-8", errors="replace") as f:
        src = f.read()
    if path.lower().endswith(".css"):
        src = "<style>" + src + "</style>"  # same first line, so reported lines match the file
    return lint_text(src, allow)


def cmd_lint(a):
    files = collect(a.files)
    if not files:
        _core.jprint({"ok": False, "reason": "no HTML, CSS, Vue, Svelte, Astro, JSX or TSX files found"})
        sys.exit(2)
    allow = [x for x in (a.allow or "").split(",") if x] + [str(x) for x in _core.CONFIG.get("lint_allow", [])]
    results, nf, nw = {}, 0, 0
    for f in files:
        try:
            res = lint_file(f, allow)
        except OSError as e:
            _core.jprint({"ok": False, "reason": "cannot read %s: %s" % (f, e.strerror)})
            sys.exit(2)
        results[f] = res
        nf += sum(1 for r in res if r["sev"] == "FAIL")
        nw += sum(1 for r in res if r["sev"] != "FAIL")
    fmt = "json" if a.json else a.format
    if fmt == "json":
        _core.jprint({"ok": nf == 0, "files": len(files), "fail": nf, "warn": nw,
                      "findings": [dict(r, file=f) for f, rs in results.items() for r in rs]})
    else:
        for f, rs in results.items():
            for r in rs:
                if fmt == "github":
                    lvl = "error" if r["sev"] == "FAIL" else "warning"
                    print("::%s file=%s,line=%d,title=offpalette %s::%s" % (lvl, f, r["line"], r["id"], r["msg"]))
                else:
                    print("%s  %s:%d  [%s] %s" % (r["sev"], f, r["line"], r["id"], r["msg"]))
        print("%d files, %d FAIL, %d WARN" % (len(files), nf, nw))
    sys.exit(1 if nf else 0)
