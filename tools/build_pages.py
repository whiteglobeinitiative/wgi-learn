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
    ("order.html", "Order", "Order a printed copy | WGI Learn", "Order printed copies of White Globe Initiative books."),
]
LINKS = {
    "Main.dc.html": "index.html", "Bookshelf.dc.html": "bookshelf.html", "Grapher.dc.html": "lab.html",
    "Calc.dc.html": "calculator.html", "Console.dc.html": "console.html", "Dashboard.dc.html": "my-learning.html",
    "Tests.dc.html": "start.html", "Order.dc.html": "order.html", "Course.dc.html": "books/public-finance/index.html",
    "Reader.dc.html": "books/public-finance/ch-03.html",
}
BLOB = "/_blob/67e89eba8f97d5ca286b558db52ce6db"
COVERS = {  # book covers uploaded to the design canvas -> the same images on the site
    "/_blob/dab8df6fdad8fdab0d9ee8dee445e114": "books/public-finance/cover.jpg",
    "/_blob/51f0e1f75b202f83a5d926b405966e9c": "books/intermediate-macroeconomics/cover.jpg",
    "/_blob/183ac78834f7ea052cfad779100f4325": "books/data-starts-with-a-question/cover.jpg",
    "/_blob/c890d43067ad5b5e8b0b0a867f911b9a": "books/complete-latex-guide/cover.jpg",
}
FLOAT_LAB = {"bookshelf.html"}  # pages that show the floating Virtual Lab button
BOOK_ORDER = ["public-finance", "intermediate-macroeconomics", "data-starts-with-a-question", "complete-latex-guide"]
COLORS = {"public-finance": "#212D61", "intermediate-macroeconomics": "#6E2F34", "data-starts-with-a-question": "#2F4A3E", "complete-latex-guide": "#0F2340"}


def write_catalog():
    """assets/js/catalog.js: every built book, its pages and their names (used for progress)."""
    import json
    books = []
    for slug in BOOK_ORDER:
        cfg = json.loads((ROOT / "source" / slug / "book.json").read_text(encoding="utf-8"))
        meta = json.loads((ROOT / "books" / slug / "pages.json").read_text(encoding="utf-8"))
        books.append({"slug": slug, "title": cfg["title"], "subtitle": cfg["subtitle"], "author": cfg["author"],
                      "shelf": cfg["shelf"], "color": COLORS.get(slug, "#212D61"), "href": "books/%s/index.html" % slug,
                      "cover": "books/%s/cover.jpg" % slug, "pdf": "books/%s/%s" % (slug, cfg["pdf"]),
                      "chapters": meta["pages"], "names": meta["names"], "interactive": True, "blurb": cfg["description"]})
    js = "/* WGI Learn — the books on the site. Written by tools/build_pages.py; do not edit by hand. */\nwindow.WGI_CATALOG = %s;\n" % json.dumps(
        {"books": books}, ensure_ascii=False, indent=1)
    (ROOT / "assets" / "js" / "catalog.js").write_text(js, encoding="utf-8")
    print("wrote assets/js/catalog.js (%d books)" % len(books))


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
    for blob, path in COVERS.items():
        s = s.replace(blob, path)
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
<script>if(/[?&]embed=1/.test(location.search))document.documentElement.classList.add("wgi-embed");</script>
<style>.wgi-embed header,.wgi-embed nav[aria-label="Virtual Lab tools"]{display:none!important}.wgi-embed body{background:#FBF8F2}</style>
%s
<style>body{margin:0;background:#FBF8F2;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1E1B16}#app>noscript{display:block;padding:40px;font-family:sans-serif}</style>
</head>
<body>
<div id="app"><noscript>WGI Learn needs JavaScript turned on.</noscript></div>
%s
<script>window.WGI_SITE = true;</script>
<script src="assets/js/catalog.js"></script>
<script src="assets/js/dc-lite.js"></script>
<script>
%s
DC.mount(%r, document.getElementById('app'));
</script>%s
</body>
</html>
""" % (html.escape(title), html.escape(desc), "\n".join(dict.fromkeys(heads)), tpl, defs, main,
       '\n<script src="assets/js/lab-float.js"></script>' if out in FLOAT_LAB else "")
    (ROOT / out).write_text(fix(page), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    write_catalog()
    for p in PAGES:
        build(*p)
