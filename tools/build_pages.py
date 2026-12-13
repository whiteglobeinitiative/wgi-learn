#!/usr/bin/env python3
"""
WGI Learn — builds the site pages from the screen designs in design/*.dc.html.

Each design file holds its markup inside <x-dc>…</x-dc> and its logic in a
<script type="text/x-dc"> class. This script wraps them into ordinary web pages
that run with assets/js/dc-lite.js.  Usage (from the repository root):

    python3 tools/build_pages.py
"""
import re, pathlib, html

ROOT = pathlib.Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"

PAGES = [  # output file, design, page title, description
    ("index.html", "Main", "WGI Learn — free interactive books in economics | White Globe Initiative",
     "Free interactive textbooks in economics, mathematics, statistics and research skills from White Globe Initiative."),
    ("bookshelf.html", "Bookshelf", "Bookshelf | WGI Learn", "Every book on WGI Learn, arranged on shelves by subject."),
    ("lab.html", "Grapher", "Graphing · Virtual Lab | WGI Learn", "Plot several functions and see where they meet."),
    ("calculator.html", "Calc", "Calculator · Virtual Lab | WGI Learn", "Calculator, calculus with graphs, and matrices."),
    ("console.html", "Console", "Code console · Virtual Lab | WGI Learn", "Try Python, R, STATA and LaTeX in the browser."),
    ("my-learning.html", "Dashboard", "My learning | WGI Learn", "Your books, your progress and where to start."),
    ("start.html", "Tests", "Find your starting point | WGI Learn", "A short check that tells you where in a book to begin."),
]
LINKS = {
    "Main.dc.html": "index.html", "Bookshelf.dc.html": "bookshelf.html", "Grapher.dc.html": "lab.html",
    "Calc.dc.html": "calculator.html", "Console.dc.html": "console.html", "Dashboard.dc.html": "my-learning.html",
    "Tests.dc.html": "start.html", "Course.dc.html": "books/public-finance/index.html",
    "Reader.dc.html": "books/public-finance/ch-03.html",
}
BLOB = "/_blob/67e89eba8f97d5ca286b558db52ce6db"


def parts(name):
    src = (DESIGN / (name + ".dc.html")).read_text(encoding="utf-8")
    xdc = re.search(r"<x-dc>(.*)</x-dc>", src, re.S).group(1)
    helmet = re.search(r"<helmet>(.*?)</helmet>", xdc, re.S)
    head = helmet.group(1) if helmet else ""
    logic = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', src, re.S)
    logic = logic.group(1) if logic else "class Component extends DCLogic { renderVals() { return {}; } }"
    imports = re.findall(r'<dc-import name="(\w+)"', xdc)
    return xdc, head, logic, imports


def fix(s):
    for k, v in LINKS.items():
        s = s.replace(k, v)
    s = s.replace("/_blob/291335536ad8c1791a288b4c77ea8391", "books/public-finance/cover.jpg")
    s = s.replace("/_blob/adcee5d7f3ef7de6ed6fc713f1e797a4", "books/eco477-macro/cover.jpg")
    return s.replace(BLOB, "assets/img/wgi-logo.png")


def build(out, main, title, desc):
    order, heads, seen = [], [], set()
    def add(n):
        if n in seen: return
        seen.add(n)
        xdc, head, logic, imports = parts(n)
        for i in imports: add(i)
        order.append((n, xdc, logic)); heads.append(head)
    add(main)
    tpl = "\n".join('<template id="dc-%s"><x-dc>%s</x-dc></template>' % (n, x) for n, x, _ in order)
    defs = "\n".join('DC.def(%r, (function () {\n%s\nreturn Component;\n})());' % (n, l) for n, _, l in order)
    page = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<link rel="icon" href="assets/img/favicon.png" type="image/png">
%s
<style>body{margin:0;background:#FBF8F2;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1E1B16}#app>noscript{display:block;padding:40px;font-family:sans-serif}</style>
</head>
<body>
<div id="app"><noscript>WGI Learn needs JavaScript turned on.</noscript></div>
%s
<script>window.WGI_SITE = true;</script>
<script src="assets/js/dc-lite.js"></script>
<script>
%s
DC.mount(%r, document.getElementById('app'));
</script>
</body>
</html>
""" % (html.escape(title), html.escape(desc), "\n".join(dict.fromkeys(heads)), tpl, defs, main)
    (ROOT / out).write_text(fix(page), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    for p in PAGES:
        build(*p)
