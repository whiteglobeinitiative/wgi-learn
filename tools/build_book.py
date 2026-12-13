#!/usr/bin/env python3
"""
WGI Learn — LaTeX-to-web book builder.

Converts a book written in the WGI LaTeX house style (chapters with tcolorbox
environments such as definition, keyresult, example ...) into the static web
pages used by WGI Learn.

Usage (from the repository root):
    python3 tools/build_book.py source/public-finance

Requirements: Python 3.8+ and pandoc (https://pandoc.org/installing.html).
The output is written to books/<slug>/ and assets/js/search-<slug>.js.
"""
import json, re, subprocess, sys, html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

BOX_ENVS = {
    "objectives":  ("box-objectives", "Learning objectives", False),
    "definition":  ("box-definition", "Definition", True),
    "assumption":  ("box-assumption", "Assumption", True),
    "keyresult":   ("box-key", "Key result", False),
    "intuition":   ("box-intuition", "Economic intuition", False),
    "example":     ("box-example", "Worked example", True),
    "question":    ("box-question", "Key question", False),
    "summarybox":  ("box-summary", "Chapter summary", False),
    "exercises":   ("box-exercises", "Review questions", False),
    "policybox":   ("box-policy", "Policy focus", False),
}


def read(p):
    return pathlib.Path(p).read_text(encoding="utf-8")


def find_matching_brace(s, i):
    """s[i] == '{'; return index of matching '}'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return j
    raise ValueError("unbalanced braces")


def braced_arg(s, cmd):
    """Return content of the first {...} after cmd."""
    k = s.find(cmd)
    if k < 0:
        return None
    b = s.index("{", k + len(cmd) - 1)
    e = find_matching_brace(s, b)
    return s[b + 1:e]


class Book:
    def __init__(self, src_dir):
        self.src = pathlib.Path(src_dir).resolve()
        self.cfg = json.loads(read(self.src / "book.json"))
        self.slug = self.cfg["slug"]
        self.out = ROOT / "books" / self.slug
        self.out.mkdir(parents=True, exist_ok=True)
        # chapter list in order
        self.chapters = []
        n = 0
        for pi, part in enumerate(self.cfg["parts"]):
            for f in part["chapters"]:
                n += 1
                self.chapters.append({"file": f, "num": n, "part": pi, "disp": str(n),
                                      "page": "ch-%02d.html" % n, "kicker": "Chapter %d" % n})
        apx = self.cfg.get("appendix")
        if apx:
            n += 1
            self.chapters.append({"file": apx["file"], "num": n, "part": None, "disp": apx["letter"],
                                  "page": apx["page"], "kicker": "Appendix %s" % apx["letter"], "appendix": True})
        self.labels = {}  # label -> (kind, number, page)

    # ------------------------------------------------------------------
    # Pass 1: collect labels (chapters, figures, tables, equations)
    # ------------------------------------------------------------------
    def collect_labels(self):
        for ch in self.chapters:
            tex = read(self.src / ch["file"])
            page = ch["page"]
            ch["title"] = braced_arg(tex, "\\chapter{")
            m = re.search(r"\\chapter\{.*?\}\\label\{(.*?)\}", tex)
            if m:
                self.labels[m.group(1)] = ("chapter", ch["disp"], page)
            # figures and tables
            fig = tab = 0
            for env in re.finditer(r"\\begin\{(figure|table)\}(.*?)\\end\{\1\}", tex, re.S):
                lab = re.search(r"\\label\{(.*?)\}", env.group(2))
                if env.group(1) == "figure":
                    fig += 1; num = "%s.%d" % (ch["disp"], fig); kind = "figure"
                else:
                    tab += 1; num = "%s.%d" % (ch["disp"], tab); kind = "table"
                if lab:
                    self.labels[lab.group(1)] = (kind, num, page)
            # equations: numbered in order of appearance
            eq = 0
            for m in re.finditer(r"\\begin\{(equation|align)\}(.*?)\\end\{\1\}", tex, re.S):
                for lab in re.findall(r"\\label\{(.*?)\}", m.group(2)):
                    eq += 1
                    self.labels[lab] = ("equation", "%s.%d" % (ch["disp"], eq), page)
            # sections: \section{Title}\label{...}
            sec = 0
            for m in re.finditer(r"\\section\{(.*?)\}(\\label\{(.*?)\})?", tex):
                sec += 1
                if m.group(3):
                    slug = re.sub(r"[^a-z0-9 -]", "", re.sub(r"\$.*?\$", "", m.group(1)).lower()).strip().replace(" ", "-")
                    self.labels[m.group(3)] = ("section", "%s.%d" % (ch["disp"], sec), page + "#" + m.group(3))

    # ------------------------------------------------------------------
    # Pre-processing of LaTeX before pandoc
    # ------------------------------------------------------------------
    def link(self, label, text=None, paren=False):
        if label not in self.labels:
            return "??"
        kind, num, page = self.labels[label]
        t = text or num
        if paren:
            t = "(%s)" % t
        anchor = {"figure": "fig-", "table": "tab-", "equation": "eq-"}.get(kind)
        if kind in ("chapter", "section"):
            href = page
        else:
            href = "%s#%s%s" % (page, anchor, label.replace(":", "-"))
        return "@@LINK:%s|%s@@" % (href, t)

    def preprocess(self, tex, chnum=None):
        # widgets inserted after anchor text
        for w in self.cfg.get("insert_widgets", []):
            if w["after"] in tex:
                tex = tex.replace(w["after"], w["after"] + "\n\n@@WIDGET:%s@@ %s\n\n" % (w["widget"], w["caption"]))

        # remove comments
        tex = re.sub(r"(?<!\\)%.*", "", tex)

        # index entries (\index{...}, possibly nested braces) are for the printed book only
        while "\\index{" in tex:
            k = tex.index("\\index{"); e = find_matching_brace(tex, k + 6)
            tex = tex[:k] + tex[e + 1:]

        # figures -> placeholder paragraphs
        def fig_repl(m):
            body = m.group(1)
            cap = braced_arg(body, "\\caption{") or ""
            lab = re.search(r"\\label\{(.*?)\}", body)
            lab = lab.group(1) if lab else "fig-unnamed"
            num = self.labels.get(lab, ("", "", ""))[1]
            cap = self.cfg.get("web_captions", {}).get(lab, cap)
            return "\n\n@@FIG:%s:%s@@ %s\n\n" % (lab, num, cap)
        tex = re.sub(r"\\begin\{figure\}(?:\[.*?\])?(.*?)\\end\{figure\}", fig_repl, tex, flags=re.S)

        # tables: caption paragraph + content
        def tab_repl(m):
            body = m.group(1)
            cap = braced_arg(body, "\\caption{") or ""
            lab = re.search(r"\\label\{(.*?)\}", body)
            lab = lab.group(1) if lab else ""
            num = self.labels.get(lab, ("", "", ""))[1]
            body = re.sub(r"\\caption\{.*?\}\s*\\label\{.*?\}", "", body, flags=re.S)
            body = body.replace("\\centering", "")
            return "\n\n@@TABCAP:%s:%s@@ %s\n\n%s\n\n" % (lab, num, cap, body)
        tex = re.sub(r"\\begin\{table\}(?:\[.*?\])?(.*?)\\end\{table\}", tab_repl, tex, flags=re.S)

        # tcolorbox legends (preface)
        def tcb_repl(m):
            title = re.search(r"title=\{(.*?)\}", m.group(1))
            title = title.group(1) if title else ""
            cls = "box-generic"
            if "Definition" in title: cls = "box-definition"
            elif "Assumption" in title: cls = "box-assumption"
            elif "example" in title.lower(): cls = "box-example"
            return "\n\n@@BOXC:%s@@ %s\n\n%s\n\n@@ENDBOX@@\n\n" % (cls, title, m.group(2))
        tex = re.sub(r"\\begin\{tcolorbox\}\[(.*?)\](.*?)\\end\{tcolorbox\}", tcb_repl, tex, flags=re.S)

        # house-style boxes
        def box_open(m):
            env, title = m.group(1), m.group(2) or ""
            return "\n\n@@BOX:%s@@ %s\n\n" % (env, title)
        envs = "|".join(BOX_ENVS)
        tex = re.sub(r"\\begin\{(%s)\}(?:\[((?:[^\[\]]|\[[^\]]*\])*)\])?" % envs, box_open, tex)
        tex = re.sub(r"\\end\{(%s)\}" % envs, "\n\n@@ENDBOX@@\n\n", tex)

        # equations with labels -> \[ ... \tag{} \] with anchors
        def eq_repl(m):
            body = m.group(1)
            lab = re.search(r"\\label\{(.*?)\}", body)
            body = re.sub(r"\\label\{.*?\}", "", body)
            if lab:
                num = self.labels[lab.group(1)][1]
                return "\n@@EQANCHOR:%s@@\n\\[%s\\tag{%s}\\]" % (lab.group(1).replace(":", "-"), body, num)
            return "\\[%s\\]" % body
        tex = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", eq_repl, tex, flags=re.S)

        def align_repl(m):
            body = m.group(1)
            if "\\label" not in body:
                return "\\begin{align*}%s\\end{align*}" % body
            rows = re.split(r"\\\\(?![a-zA-Z])", body)
            out = []
            buf = []
            for r in rows:
                lab = re.search(r"\\label\{(.*?)\}", r)
                if lab:
                    if buf:
                        out.append("\\begin{align*}%s\\end{align*}" % "\\\\".join(buf)); buf = []
                    r2 = re.sub(r"\\label\{.*?\}", "", r).replace("&", "")
                    num = self.labels[lab.group(1)][1]
                    out.append("\n@@EQANCHOR:%s@@\n\\[%s\\tag{%s}\\]" % (lab.group(1).replace(":", "-"), r2, num))
                else:
                    if r.strip():
                        buf.append(r)
            if buf:
                out.append("\\begin{align*}%s\\end{align*}" % "\\\\".join(buf))
            return "\n".join(out)
        tex = re.sub(r"\\begin\{align\}(.*?)\\end\{align\}", align_repl, tex, flags=re.S)

        # references
        tex = re.sub(r"\\eqref\{(.*?)\}", lambda m: self.link(m.group(1), paren=True), tex)
        tex = re.sub(r"(Figures?|Chapters?|Tables?|Part)~\\ref\{(.*?)\}",
                     lambda m: self.link(m.group(2), "%s %s" % (m.group(1), self.labels.get(m.group(2), ("", "??", ""))[1])), tex)
        tex = re.sub(r"\\ref\{(.*?)\}", lambda m: self.link(m.group(1)), tex)

        # small fixes
        tex = re.sub(r"\\paragraph\{(.*?)\}", r"\\textbf{\1}", tex)
        tex = tex.replace("\\subsubsection{", "\\subsubsection*{")
        tex = re.sub(r"\\begin\{enumerate\}\[.*?\]", r"\\begin{enumerate}", tex)
        tex = tex.replace("\\fbox{", "\\textbf{")
        tex = re.sub(r"\\(noindent|hfill|centering|par)\b", "", tex)
        tex = re.sub(r"\\vspace\*?\{.*?\}", "", tex)
        tex = re.sub(r"\\addcontentsline\{.*?\}\{.*?\}\{.*?\}", "", tex)
        tex = re.sub(r"\\markboth\{.*?\}\{.*?\}", "", tex)
        return tex

    # ------------------------------------------------------------------
    def pandoc(self, tex, offset):
        doc = "\\documentclass{book}\n\\begin{document}\n%s\n\\end{document}\n" % tex
        args = ["pandoc", "-f", "latex", "-t", "html", "--mathjax",
                "--top-level-division=chapter", "--number-sections",
                "--number-offset=%d" % offset, "--wrap=none"]
        r = subprocess.run(args, input=doc.encode(), capture_output=True)
        if r.returncode != 0:
            sys.stderr.write(r.stderr.decode())
            raise SystemExit("pandoc failed")
        return r.stdout.decode()

    def postprocess(self, h, chnum):
        counters = {}

        def box(m):
            env, rest = m.group(1), m.group(2).strip()
            cls, label, numbered = BOX_ENVS[env]
            if numbered and chnum:
                counters[env] = counters.get(env, 0) + 1
                label = "%s %s.%d" % (label, chnum, counters[env])
            title = label + (": " + rest if rest else "")
            if env == "keyresult" and rest:
                title = rest
            if env == "intuition" and rest:
                title = rest
            if env == "policybox" and rest:
                title = rest
            if env == "question" and rest:
                title = rest
            return '<div class="box %s"><div class="box-title">%s</div><div class="box-body">' % (cls, title)
        h = re.sub(r"<p>@@BOX:(\w+)@@(.*?)</p>", box, h, flags=re.S)
        h = re.sub(r"<p>@@BOXC:([\w-]+)@@(.*?)</p>",
                   lambda m: '<div class="box %s"><div class="box-title">%s</div><div class="box-body">' % (m.group(1), m.group(2).strip()), h, flags=re.S)
        h = re.sub(r"<p>@@ENDBOX@@</p>", "</div></div>", h)

        def fig(m):
            lab, num, cap = m.group(1), m.group(2), m.group(3).strip()
            wid = lab.split(":", 1)[-1]
            if wid in self.cfg.get("svg_figures", []):
                alt = html.escape(re.sub(r"<[^>]+>", "", cap))
                svg = (self.out / "fig" / (wid + ".svg")).read_text()[:600]
                wpt = float(re.search(r'width="([\d.]+)(?:pt)?"', svg).group(1))
                wpx = int(round(wpt * 4 / 3 * 1.35))
                return ('<figure class="wgi-figure" id="fig-%s"><div class="fig-static"><img src="fig/%s.svg" alt="%s" loading="lazy" style="width:%dpx"></div>'
                        '<figcaption><span class="fig-num">Figure %s.</span> %s</figcaption></figure>') % (lab.replace(":", "-"), wid, alt, wpx, num, cap)
            return ('<figure class="wgi-figure" id="fig-%s"><div class="widget" data-widget="%s"></div>'
                    '<figcaption><span class="fig-num">Figure %s.</span> %s</figcaption></figure>') % (lab.replace(":", "-"), wid, num, cap)
        h = re.sub(r"<p>@@FIG:([\w:-]+):([\d.]*)@@(.*?)</p>", fig, h, flags=re.S)

        h = re.sub(r"<p>@@WIDGET:([\w-]+)@@(.*?)</p>",
                   lambda m: ('<figure class="wgi-figure wgi-tool"><div class="tool-badge">Interactive tool</div>'
                              '<div class="widget" data-widget="%s"></div><figcaption>%s</figcaption></figure>') % (m.group(1), m.group(2).strip()),
                   h, flags=re.S)
        h = re.sub(r"<p>@@TABCAP:([\w:-]*):([\d.]*)@@(.*?)</p>",
                   lambda m: '<p class="table-caption" id="tab-%s"><span class="fig-num">Table %s.</span> %s</p>' % (m.group(1).replace(":", "-"), m.group(2), m.group(3).strip()),
                   h, flags=re.S)
        # equation anchors (may sit inside a paragraph)
        h = re.sub(r"@@EQANCHOR:([\w-]+)@@", r'<span class="eq-anchor" id="eq-\1"></span>', h)
        h = re.sub(r"@@LINK:(.*?)\|(.*?)@@", r'<a href="\1">\2</a>', h)
        # tidy empty paragraphs
        h = re.sub(r"<p>\s*</p>", "", h)
        h = h.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
        return h

    # ------------------------------------------------------------------
    def page_shell(self, title, body, page_id, prev=None, nxt=None, chapter_label=None):
        c = self.cfg
        side = ['<nav class="toc-side" aria-label="Book contents">']
        side.append('<a class="side-home" href="index.html">%s</a>' % html.escape(c["title"]))
        side.append('<ul>')
        side.append('<li><a href="preface.html" data-page="preface">Preface</a></li>')
        for pi, part in enumerate(c["parts"]):
            side.append('<li class="side-part">Part %s &middot; %s</li>' % (["I", "II", "III", "IV", "V", "VI"][pi], html.escape(part["title"])))
            for ch in self.chapters:
                if ch["part"] == pi:
                    side.append('<li><a href="%s" data-page="%s"><span class="side-num">%s</span> %s</a></li>' % (
                        ch["page"], ch["page"].replace(".html", ""), ch["disp"], ch["title"]))
        for ch in self.chapters:
            if ch.get("appendix"):
                side.append('<li class="side-part">Appendix</li>')
                side.append('<li><a href="%s" data-page="%s"><span class="side-num">%s</span> %s</a></li>' % (
                    ch["page"], ch["page"].replace(".html", ""), ch["disp"], ch["title"]))
        side.append('<li class="side-part">&nbsp;</li>')
        side.append('<li><a href="further-reading.html" data-page="further-reading">Further Reading</a></li>')
        side.append('</ul></nav>')

        def navlink(p, cls, arrow):
            if not p:
                return '<span></span>'
            return '<a class="pn %s" href="%s"><span class="pn-dir">%s</span><span class="pn-title">%s</span></a>' % (cls, p[0], arrow, p[1])
        header = ""
        if chapter_label:
            header = '<header class="chapter-head"><div class="chapter-kicker">%s &middot; %s</div><h1>%s</h1></header>' % (html.escape(c["title"]), chapter_label, title)
        else:
            header = '<header class="chapter-head"><h1>%s</h1></header>' % title
        widgets = '<script src="../../assets/js/%s"></script>' % c["widgets"] if c.get("widgets") else ""
        return TEMPLATE_READER.format(
            title=html.escape(re.sub("<.*?>", "", title)), book=html.escape(c["title"]), slug=self.slug,
            page_id=page_id, sidebar="\n".join(side), header=header, body=body,
            prev=navlink(prev, "prev", "&larr; Previous"), next=navlink(nxt, "next", "Next &rarr;"),
            pdf=c["pdf"], widgets=widgets, crumb=html.escape(chapter_label or re.sub("<.*?>", "", title)))

    # ------------------------------------------------------------------
    def build(self):
        self.collect_labels()
        pages = []  # (page, title, html, chapter_label)
        search = []

        # preface
        fr = self.cfg["front"]
        ftex = read(self.src / fr["file"])
        ftex = ftex[ftex.index(fr["start"]) + len(fr["start"]):ftex.index(fr["end"])]
        ftex = ftex.replace("\\section*{", "\\section*{")
        fhtml = self.postprocess(self.pandoc(self.preprocess(ftex), 0), None)
        pages.append(("preface.html", fr["title"], fhtml, None))

        for ch in self.chapters:
            tex = read(self.src / ch["file"])
            tex = self.preprocess(tex, ch["disp"])
            h = self.pandoc(tex, ch["num"] - 1)
            h = re.sub(r"<h1[^>]*>.*?</h1>", "", h, count=1, flags=re.S)
            if ch.get("appendix"):
                h = re.sub(r'(data-number="|header-section-number">)%d\.' % ch["num"], r"\g<1>%s." % ch["disp"], h)
            h = self.postprocess(h, ch["disp"])
            pages.append((ch["page"], ch["title"], h, ch["kicker"]))

        bk = self.cfg["back"]
        btex = read(self.src / bk["file"])
        btex = re.sub(r"\\chapter\*\{.*?\}", "", btex)
        bhtml = self.postprocess(self.pandoc(self.preprocess(btex), 0), None)
        pages.append(("further-reading.html", bk["title"], bhtml, None))

        # write pages with prev/next
        for i, (page, title, h, lab) in enumerate(pages):
            prev = (pages[i - 1][0], pages[i - 1][1]) if i > 0 else None
            nxt = (pages[i + 1][0], pages[i + 1][1]) if i + 1 < len(pages) else None
            out = self.page_shell(title, h, page.replace(".html", ""), prev, nxt, lab)
            (self.out / page).write_text(out, encoding="utf-8")
            # search index by h2 section
            parts = re.split(r'(<h2[^>]*>.*?</h2>)', h, flags=re.S)
            cur_title, cur_id = title, ""
            for seg in parts:
                mm = re.match(r'<h2[^>]*id="([^"]+)"[^>]*>(.*?)</h2>', seg, re.S)
                if mm:
                    cur_id = mm.group(1)
                    cur_title = re.sub("<.*?>", "", mm.group(2)).strip()
                    continue
                txt = re.sub(r"<[^>]+>", " ", seg)
                txt = html.unescape(re.sub(r"\s+", " ", txt)).strip()
                if txt:
                    search.append({"p": page, "c": lab or title, "s": cur_title, "id": cur_id, "t": txt[:4000]})

        # landing page
        toc = []
        toc.append(self.toc_item("preface.html", "", "Preface", pages[0][2]))
        for pi, part in enumerate(self.cfg["parts"]):
            toc.append('<li class="toc-part">Part %s &middot; %s</li>' % (["I", "II", "III", "IV", "V", "VI"][pi], html.escape(part["title"])))
            for ch in self.chapters:
                if ch["part"] == pi:
                    ph = [p for p in pages if p[0] == ch["page"]][0][2]
                    toc.append(self.toc_item(ch["page"], str(ch["num"]), ch["title"], ph))
        for ch in self.chapters:
            if ch.get("appendix"):
                toc.append('<li class="toc-part">Appendix</li>')
                ph = [p for p in pages if p[0] == ch["page"]][0][2]
                toc.append(self.toc_item(ch["page"], ch["disp"], ch["title"], ph))
        toc.append(self.toc_item("further-reading.html", "", "Further Reading", pages[-1][2]))
        c = self.cfg
        landing = TEMPLATE_LANDING.format(
            title=html.escape(c["title"]), subtitle=html.escape(c["subtitle"]), tagline=html.escape(c["tagline"]),
            author=html.escape(c["author"]), aff=html.escape(c["author_affiliation"]),
            prepared=html.escape(c["prepared_by"]), edition=html.escape(c["edition"]),
            description=html.escape(c["description"]), pdf=c["pdf"], slug=self.slug,
            nch=len([c for c in self.chapters if not c.get("appendix")]), toc="\n".join(toc), cover_color=c["cover_color"],
            first=self.chapters[0]["page"], shelf=html.escape(c["shelf"]))
        (self.out / "index.html").write_text(landing, encoding="utf-8")

        js = "window.WGI_SEARCH = window.WGI_SEARCH || {};\nwindow.WGI_SEARCH[%s] = %s;\n" % (
            json.dumps(self.slug), json.dumps(search, ensure_ascii=False))
        (ROOT / "assets" / "js" / ("search-%s.js" % self.slug)).write_text(js, encoding="utf-8")
        print("Built %d pages into %s" % (len(pages) + 1, self.out.relative_to(ROOT)))

    def toc_item(self, page, num, title, h):
        words = len(re.sub(r"<[^>]+>", " ", h).split())
        mins = max(2, round(words / 180))
        static = set(self.cfg.get("static_widgets", []))
        nfig = len([w for w in re.findall(r'data-widget="([^"]+)"', h) if w not in static])
        badge = '<span class="toc-int" title="Interactive graphs and tools">%s</span>' % ("%d interactive" % nfig if nfig else "")
        return ('<li class="toc-ch" data-page="%s"><a href="%s"><span class="toc-num">%s</span>'
                '<span class="toc-title">%s</span>%s<span class="toc-time">%d min</span>'
                '<span class="toc-done" aria-label="completed">&#10003;</span></a></li>') % (
            page.replace(".html", ""), page, num, title, badge, mins)


HEAD = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0B5CAD">
<link rel="icon" href="../../assets/img/favicon.png" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@600;700;800&family=EB+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Inter:wght@400;500;600;700;800&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<link rel="stylesheet" href="../../assets/css/wgi.css">
<link rel="stylesheet" href="../../assets/css/book-theme.css">
<script>try{{var f=localStorage.getItem('wgi-font');if(f)document.documentElement.style.setProperty('--reader-scale',f);}}catch(e){{}}</script>"""

TOPBAR = """<header class="site-head" style="position: sticky; top: 0; z-index: 10; background: #FFFFFF; border-bottom: 1px solid #ECE6DA">
<div style="max-width: 1200px; margin: 0 auto; padding: 8px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 32px">
<a href="../../index.html" aria-label="WGI Learn home" style="display: flex; align-items: center; gap: 10px; text-decoration: none">
<img src="../../assets/img/wgi-logo.png" alt="WGI" style="height: 34px; width: auto; display: block">
<span style="font-family: 'Archivo Black', sans-serif; font-size: 24px; letter-spacing: -0.01em; color: #22A4A4; line-height: 1; padding-top: 6px">Learn</span>
</a>
<nav aria-label="Main" style="display: flex; flex-wrap: wrap; gap: 2px 28px; flex: 1 1 auto; font-size: 16px; font-weight: 500">
<a href="../../bookshelf.html" aria-current="page" style="color: #212D61; font-weight: 700; text-decoration: none; padding: 12px 0; border-bottom: 3px solid #22A4A4">Bookshelf</a>
<a href="../../lab.html" style="color: #3A3F55; text-decoration: none; padding: 12px 0; border-bottom: 3px solid transparent">Virtual Lab</a>
<a href="../../my-learning.html" style="color: #3A3F55; text-decoration: none; padding: 12px 0; border-bottom: 3px solid transparent">My learning</a>
</nav>
<a href="https://whiteglobeinitiative.org" style="display: inline-flex; align-items: center; gap: 6px; height: 44px; padding: 0 18px; border-radius: 999px; border: 1.5px solid #22A4A4; background: #FFFFFF; color: #1A7F7F; text-decoration: none; font-weight: 700; font-size: 14px">White Globe Initiative<svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#1A7F7F" style="stroke-width: 2.4; stroke-linecap: round"><path d="M14 4h6v6"></path><path d="M20 4l-9 9"></path><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"></path></svg></a>
</div>
</header>"""

TEMPLATE_READER = ("""<!DOCTYPE html>
<html lang="en">
<head>
""" + HEAD + """
<title>{title} — {book} | WGI Learn</title>
</head>
<body class="reader" data-book="{slug}" data-page="{page_id}">
""" + TOPBAR + """
<div class="crumbs"><div class="crumbs-in">
  <button class="tbtn menu-btn" data-act="menu" aria-label="Open contents">&#9776;</button>
  <nav class="crumb-path" aria-label="Breadcrumb"><a href="../../bookshelf.html">Bookshelf</a> &rsaquo; <a href="index.html">{book}</a> &rsaquo; <span>{crumb}</span></nav>
  <div class="crumb-progress" aria-hidden="true"><div class="cp-bar"><span></span></div><span class="cp-txt">0% of chapter</span></div>
  <div class="tools"><button class="tbtn" data-act="font-" title="Smaller text" aria-label="Smaller text">A&minus;</button><button class="tbtn" data-act="font+" title="Larger text" aria-label="Larger text">A+</button></div>
</div></div>
<div class="reader-grid">
  <aside class="sidebar">
    <div class="side-search"><input type="search" placeholder="Search this book…" aria-label="Search this book" data-search="{slug}"><div class="search-results"></div></div>
    {sidebar}
    <a class="side-pdf" href="{pdf}" download>&#8681; Download PDF</a>
  </aside>
  <main class="content" id="content">
    {header}
    <article class="chapter">
{body}
    </article>
    <div class="complete-row"><button class="btn-complete" data-act="complete">Mark this chapter as complete</button></div>
    <nav class="prevnext">{prev}{next}</nav>
  </main>
  <aside class="onthispage"><div class="otp-title">On this page</div><ul class="otp-list"></ul></aside>
</div>
<footer class="site-foot"><div class="sf-in"><div class="sf-brand"><img src="../../assets/img/wgi-logo.png" alt="WGI"><b>Learn</b></div><nav><a href="../../bookshelf.html">Bookshelf</a><a href="../../lab.html">Virtual Lab</a><a href="../../my-learning.html">My learning</a><a href="https://whiteglobeinitiative.org">whiteglobeinitiative.org &#8599;</a></nav><div class="sf-copy">&copy; 2026 White Globe Initiative</div></div></footer>
<script src="../../assets/js/catalog.js"></script>
<script src="../../assets/js/search-{slug}.js"></script>
<script src="../../assets/js/plot.js"></script>
{widgets}
<script src="../../assets/js/wgi.js"></script>
<script>(function(){{var b=document.querySelector(".cp-bar span"),t=document.querySelector(".cp-txt"),a=document.querySelector("article.chapter");function u(){{if(!a)return;var r=a.getBoundingClientRect(),h=r.height-window.innerHeight*0.6,p=Math.max(0,Math.min(1,-r.top/(h>0?h:1)));b.style.width=(p*100).toFixed(0)+"%";t.textContent=Math.round(p*100)+"% of chapter";}}window.addEventListener("scroll",u,{{passive:true}});u();}})();</script>
</body>
</html>
""")

TEMPLATE_LANDING = ("""<!DOCTYPE html>
<html lang="en">
<head>
""" + HEAD + """
<title>{title}: {subtitle} | WGI Learn</title>
<meta name="description" content="{description}">
</head>
<body class="landing" data-book="{slug}">
""" + TOPBAR + """
<div class="crumbs"><div class="crumbs-in"><nav class="crumb-path" aria-label="Breadcrumb"><a href="../../bookshelf.html">Bookshelf</a> &rsaquo; <a href="../../bookshelf.html">{shelf}</a> &rsaquo; <span>{title}</span></nav></div></div>
<main class="landing-main">
  <section class="book-hero">
    <img class="cover-img" src="cover.jpg" alt="Cover of {title}: {subtitle}" width="692" height="900">
    <div class="hero-text">
      <div class="kicker">{shelf} &middot; {edition}</div>
      <h1>{title}<span>{subtitle}</span></h1>
      <p class="tagline">{tagline}</p>
      <p class="byline"><b>{author}</b><br><span>Prepared by {prepared}</span></p>
      <p class="desc">{description}</p>
      <div class="hero-actions">
        <a class="btn btn-primary" data-continue href="{first}">Start reading</a>
        <a class="btn" href="{pdf}" download>&#8681; Download PDF</a>
        <a class="btn" href="../../start.html">Find your starting point</a>
      </div>
      <div class="progress-line"><div class="progress-bar"><span></span></div><span class="progress-text"></span></div>
    </div>
  </section>
  <section class="landing-search">
    <input type="search" placeholder="Search the book — type at least two characters" aria-label="Search the book" data-search="{slug}">
    <div class="search-results"></div>
  </section>
  <section class="landing-toc">
    <h2>Contents <small>{nch} chapters</small></h2>
    <ol class="toc-list">
{toc}
    </ol>
  </section>
</main>
<footer class="site-foot"><div class="sf-in"><div class="sf-brand"><img src="../../assets/img/wgi-logo.png" alt="WGI"><b>Learn</b></div><nav><a href="../../bookshelf.html">Bookshelf</a><a href="../../lab.html">Virtual Lab</a><a href="../../my-learning.html">My learning</a><a href="https://whiteglobeinitiative.org">whiteglobeinitiative.org &#8599;</a></nav><div class="sf-copy">&copy; 2026 White Globe Initiative</div></div></footer>
<script src="../../assets/js/catalog.js"></script>
<script src="../../assets/js/search-{slug}.js"></script>
<script src="../../assets/js/wgi.js"></script>
</body>
</html>
""")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    Book(sys.argv[1]).build()
