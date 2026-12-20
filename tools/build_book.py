"""
WGI Learn — LaTeX-to-web book builder.

Converts a WGI book written in LaTeX into the static web pages used by WGI Learn:
chapters with the house-style boxes, code listings (with their compiled output
for LaTeX examples), figures (TikZ drawn as SVG straight from the source, or the
book's own images), tables, equations, cross-references and a search index.

Usage (from the repository root):
    python3 tools/build_book.py source/<book>

Each source folder has a book.json that describes the book (title, parts, which
files are chapters, which LaTeX environments are boxes or code, and so on).
Requirements: Python 3.8+, pandoc, and for figures XeLaTeX + pdftocairo.
The output is written to books/<slug>/ and assets/js/search-<slug>.js.
"""
import json, re, subprocess, sys, html, pathlib, hashlib, shutil, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

# env -> (css class, label, numbered, use [optional arg] as the title)
BOX_ENVS = {
    "objectives":  ("box-objectives", "Learning objectives", False, False),
    "definition":  ("box-definition", "Definition", True, False),
    "assumption":  ("box-assumption", "Assumption", True, False),
    "keyresult":   ("box-key", "Key result", False, True),
    "intuition":   ("box-intuition", "Economic intuition", False, True),
    "example":     ("box-example", "Worked example", True, False),
    "question":    ("box-question", "Key question", False, True),
    "summarybox":  ("box-summary", "Chapter summary", False, False),
    "exercises":   ("box-exercises", "Review questions", False, False),
    "policybox":   ("box-policy", "Policy focus", False, True),
}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def read(p):
    return pathlib.Path(p).read_text(encoding="utf-8")


def find_matching_brace(s, i, open_="{", close="}"):
    """s[i] == open_; return index of the matching close."""
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == open_:
            depth += 1
        elif c == close:
            depth -= 1
            if depth == 0:
                return j
        j += 1
    raise ValueError("unbalanced braces")


def braced_arg(s, cmd):
    """Return the content of the first {...} after cmd."""
    k = s.find(cmd)
    if k < 0:
        return None
    b = s.index("{", k + len(cmd) - 1)
    e = find_matching_brace(s, b)
    return s[b + 1:e]


def args_at(s, k, n, optional_first=False):
    """Parse n brace arguments starting at s[k] (skipping spaces); returns (args, end)."""
    out, j = [], k
    if optional_first:
        while j < len(s) and s[j] in " \t":
            j += 1
        if j < len(s) and s[j] == "[":
            e = find_matching_brace(s, j, "[", "]")
            j = e + 1
    for _ in range(n):
        while j < len(s) and s[j] in " \t\n":
            j += 1
        if j >= len(s) or s[j] != "{":
            return None, k
        e = find_matching_brace(s, j)
        out.append(s[j + 1:e])
        j = e + 1
    return out, j


def replace_cmd(tex, name, nargs, fn):
    """Replace every \\name{a1}...{an} (brace-aware) by fn(args)."""
    pat = re.compile(r"\\%s(?![a-zA-Z])" % re.escape(name))
    pos = 0
    out = []
    while True:
        m = pat.search(tex, pos)
        if not m:
            break
        args, end = args_at(tex, m.end(), nargs)
        if args is None:
            out.append(tex[pos:m.end()]); pos = m.end(); continue
        out.append(tex[pos:m.start()]); out.append(fn(args)); pos = end
    out.append(tex[pos:])
    return "".join(out)


def tex_inline(s):
    """A chapter or section title in LaTeX -> short HTML."""
    s = re.sub(r"\\(code|texttt|cmd|env|pkg|file)\{((?:[^{}]|\{[^{}]*\})*)\}",
               lambda m: "<code>%s%s</code>" % ("\\" if m.group(1) == "cmd" else "", m.group(2)), s)
    s = re.sub(r"\\(emph|textit)\{([^{}]*)\}", r"<em>\2</em>", s)
    s = re.sub(r"\\textbf\{([^{}]*)\}", r"<b>\1</b>", s)
    s = s.replace("\\XeLaTeX", "XeLaTeX").replace("\\LuaLaTeX", "LuaLaTeX").replace("\\pdfLaTeX", "pdfLaTeX")
    s = s.replace("\\BibTeX", "BibTeX").replace("\\LaTeX", "LaTeX").replace("\\TeX", "TeX")
    s = re.sub(r"\\texorpdfstring\{((?:[^{}]|\{[^{}]*\})*)\}\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1", s)
    s = s.replace("\\&", "&amp;").replace("\\%", "%").replace("\\_", "_").replace("\\#", "#")
    s = s.replace("\\textbackslash", "\\").replace("\\textquotedbl{}", '"').replace("~", " ").replace("--", "–")
    s = s.replace("\\allowbreak{}", "").replace("\\ ", " ").replace("\\{", "{").replace("\\}", "}")
    s = re.sub(r"\\[a-zA-Z]+\*?\s*", "", s)
    return s.replace("{", "").replace("}", "").strip()


def esc(s):
    return html.escape(s, quote=False)


STATA_KW = set("""generate gen replace egen drop keep list summarize sum su tabulate tab tab1 tab2 describe des
browse use save merge append collapse reshape by bysort sort gsort if in using clear count display di local global
foreach forvalues while label rename recode format codebook isid duplicates assert preserve restore histogram graph
scatter twoway line bar mean svyset svy set cd log capture quietly noisily inspect misstable mvdecode order compress
destring tostring encode decode xtile pctile egen total mean max min sd rowtotal rowmean group cond inlist inrange
missing exp ln log sqrt round floor ceil abs sum regress reg predict test help search ssc net do run exit return
ereturn scalar matrix tabstat table export import excel delimited insheet outsheet putexcel cap qui noi nogen keepusing
update replace force double float byte int long str strL sysuse webuse""".split())


def highlight(code, lang):
    out = []
    if lang == "latex":
        tok = re.compile(r"(%[^\n]*)|(\\[a-zA-Z@]+\*?|\\.)|([{}\[\]])|(\$)")
        pos = 0
        for m in tok.finditer(code):
            out.append(esc(code[pos:m.start()]))
            if m.group(1): out.append('<span class="tk-com">%s</span>' % esc(m.group(1)))
            elif m.group(2): out.append('<span class="tk-cmd">%s</span>' % esc(m.group(2)))
            elif m.group(3): out.append('<span class="tk-brace">%s</span>' % esc(m.group(3)))
            else: out.append('<span class="tk-math">$</span>')
            pos = m.end()
        out.append(esc(code[pos:]))
        return "".join(out)
    if lang == "stata":
        lines = []
        for line in code.split("\n"):
            if re.match(r"\s*\*", line):
                lines.append('<span class="tk-com">%s</span>' % esc(line)); continue
            com = ""
            k = line.find("//")
            if k >= 0:
                line, com = line[:k], line[k:]
            parts = re.split(r'("[^"]*"|`[^\']*\')', line)
            buf = []
            for p in parts:
                if p.startswith('"') or p.startswith("`"):
                    buf.append('<span class="tk-str">%s</span>' % esc(p))
                else:
                    buf.append(re.sub(r"\b([a-z][a-z0-9]*)\b",
                                      lambda m: '<span class="tk-kw">%s</span>' % m.group(1) if m.group(1) in STATA_KW else m.group(1),
                                      esc(p)))
            lines.append("".join(buf) + ('<span class="tk-com">%s</span>' % esc(com) if com else ""))
        return "\n".join(lines)
    return esc(code)


class Book:
    def __init__(self, src_dir):
        self.src = pathlib.Path(src_dir).resolve()
        self.cfg = json.loads(read(self.src / "book.json"))
        self.slug = self.cfg["slug"]
        self.out = ROOT / "books" / self.slug
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / "fig").mkdir(exist_ok=True)
        self.boxes = dict(BOX_ENVS)
        for k, v in self.cfg.get("boxes", {}).items():
            self.boxes[k] = tuple(v)
        self.code_envs = {"lstlisting": {"kind": "code", "lang": self.cfg.get("code_lang", "text")},
                          "verbatim": {"kind": "code", "lang": "text"}}
        self.code_envs.update(self.cfg.get("code_envs", {}))
        self.codes = []          # extracted code blocks
        self.cache = {}
        # chapter list in order
        self.chapters = []
        n = 0
        for pi, part in enumerate(self.cfg["parts"]):
            for f in part["chapters"]:
                n += 1
                self.chapters.append({"file": f, "num": n, "part": pi, "disp": str(n),
                                      "page": "ch-%02d.html" % n, "kicker": "Chapter %d" % n})
        apx = self.cfg.get("appendices") or ([self.cfg["appendix"]] if self.cfg.get("appendix") else [])
        for a in apx:
            n += 1
            self.chapters.append({"file": a["file"], "num": n, "part": None, "disp": a["letter"],
                                  "page": a.get("page", "appendix-%s.html" % a["letter"].lower()),
                                  "kicker": "Appendix %s" % a["letter"], "appendix": True})
        fr = self.cfg.get("front", [])
        self.front = fr if isinstance(fr, list) else [fr]
        bk = self.cfg.get("back", [])
        self.back = bk if isinstance(bk, list) else [bk]
        for p in self.front + self.back:
            p["page"] = p["page"] if p["page"].endswith(".html") else p["page"] + ".html"
        self.labels = {}  # label -> (kind, number, page)
        self.figimg = {}

    # ------------------------------------------------------------------
    # Reading a source file: code is taken out first, then macros expanded
    # ------------------------------------------------------------------
    def extract_code(self, tex):
        names = "|".join(re.escape(e) for e in self.code_envs)
        pat = re.compile(r"\\begin\{(%s)\}" % names)
        out, pos = [], 0
        while True:
            m = pat.search(tex, pos)
            if not m:
                break
            env = m.group(1)
            spec = self.code_envs[env]
            j = m.end()
            opts = ""
            if j < len(tex) and tex[j] == "[":
                e = find_matching_brace(tex, j, "[", "]")
                opts = tex[j + 1:e]; j = e + 1
            arg = ""
            if spec.get("arg"):
                k = j
                while tex[k] in " \t":
                    k += 1
                if tex[k] == "{":
                    e = find_matching_brace(tex, k)
                    arg = tex[k + 1:e]; j = e + 1
            endtag = "\\end{%s}" % env
            e = tex.index(endtag, j)
            body = tex[j:e]
            body = re.sub(r"^[ \t]*\n", "", body, count=1).rstrip()
            # undo common indentation
            lines = body.split("\n")
            ind = min([len(l) - len(l.lstrip()) for l in lines if l.strip()] or [0])
            body = "\n".join(l[ind:] for l in lines)
            out.append(tex[pos:m.start()])
            out.append("\n\n@@CODE:%d@@\n\n" % len(self.codes))
            self.codes.append({"env": env, "opts": opts, "arg": arg, "body": body})
            pos = e + len(endtag)
        out.append(tex[pos:])
        return "".join(out)

    def load(self, f):
        if f in self.cache:
            return self.cache[f]
        path, _, nth = f.partition("#")
        tex = read(self.src / path)
        if nth:  # one file holding several chapters: "file.tex#1" is the second
            pieces = re.split(r"(?=\\chapter\{)", tex)
            tex = [p for p in pieces if p.startswith("\\chapter{")][int(nth)]
        # \verb and \lstinline keep their content literally: protect them from the code extractor
        tex = self.extract_code(tex)
        # macro-figures such as \shot{file}{width}{caption}{kind}
        mf = self.cfg.get("figure_macro")
        if mf:
            def shot(a):
                fname = a[mf["file"] - 1]; cap = a[mf["caption"] - 1]
                kind = a[mf["kind"] - 1] if mf.get("kind") else ""
                lab = mf.get("label", "fig:{file}").replace("{file}", fname)
                return "\n\\begin{figure}%s\\includegraphics{%s/%s}\\caption{%s}\\label{%s}\\end{figure}\n" % (
                    ("\\figkind{%s}" % kind) if kind else "", mf.get("dir", "figures"), fname, cap, lab)
            tex = replace_cmd(tex, mf["name"], mf["nargs"], shot)
        for old, new in self.cfg.get("rewrite", []):
            tex = re.sub(old, new, tex)
        self.cache[f] = tex
        return tex

    # ------------------------------------------------------------------
    # Pass 1: collect labels (chapters, figures, tables, equations, sections)
    # ------------------------------------------------------------------
    def collect_labels(self):
        for ch in self.chapters:
            tex = self.load(ch["file"])
            page = ch["page"]
            k = tex.index("\\chapter{")
            b = tex.index("{", k)
            e = find_matching_brace(tex, b)
            ch["title_tex"] = tex[b + 1:e]
            ch["title"] = tex_inline(ch["title_tex"])
            m = re.match(r"\s*\\label\{(.*?)\}", tex[e + 1:])
            if m:
                self.labels[m.group(1)] = ("chapter", ch["disp"], page)
            fig = tab = 0
            for env in re.finditer(r"\\begin\{(figure|table)\}(.*?)\\end\{\1\}", tex, re.S):
                lab = re.search(r"\\label\{(.*?)\}", env.group(2))
                if env.group(1) == "figure":
                    fig += 1; num = "%s.%d" % (ch["disp"], fig); kind = "figure"
                else:
                    tab += 1; num = "%s.%d" % (ch["disp"], tab); kind = "table"
                if lab:
                    self.labels[lab.group(1)] = (kind, num, page)
            eq = 0
            for m in re.finditer(r"\\begin\{(equation|align)\}(.*?)\\end\{\1\}", tex, re.S):
                labs = re.findall(r"\\label\{(.*?)\}", m.group(2))
                if not labs:
                    eq += 1
                for lab in labs:
                    eq += 1
                    self.labels[lab] = ("equation", "%s.%d" % (ch["disp"], eq), page)
            sec = 0
            for m in re.finditer(r"\\section\{", tex):
                sec += 1
                e = find_matching_brace(tex, m.end() - 1)
                lm = re.match(r"\s*\\label\{(.*?)\}", tex[e + 1:])
                if lm:
                    self.labels[lm.group(1)] = ("section", "%s.%d" % (ch["disp"], sec), page + "#" + lm.group(1).replace(":", "-"))
                    self.sec_ids = getattr(self, "sec_ids", {})
                    self.sec_ids.setdefault(ch["file"], {})[sec] = lm.group(1).replace(":", "-")

    # ------------------------------------------------------------------
    def link(self, label, text=None, paren=False):
        if label not in self.labels:
            sys.stderr.write("  unresolved reference: %s\n" % label)
            return text or ""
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

    def convert_long_tables(self, tex):
        """xltabular / tabularx / longtable -> plain tabular that pandoc reads."""
        def colspec(spec):
            spec = re.sub(r"@\{[^{}]*\}", "", spec)
            cols, mono = [], []
            i = 0
            pending_mono = False
            while i < len(spec):
                c = spec[i]
                if c == ">" and spec[i + 1] == "{":
                    e = find_matching_brace(spec, i + 1)
                    pending_mono = "ttfamily" in spec[i + 2:e]
                    i = e + 1; continue
                if c == "<" and spec[i + 1] == "{":
                    i = find_matching_brace(spec, i + 1) + 1; continue
                if c in "lcr":
                    cols.append(c); mono.append(pending_mono); pending_mono = False
                elif c in "XYZ":
                    cols.append("l"); mono.append(pending_mono); pending_mono = False
                elif c in "pmb" and i + 1 < len(spec) and spec[i + 1] == "{":
                    e = find_matching_brace(spec, i + 1)
                    cols.append("l"); mono.append(pending_mono); pending_mono = False
                    i = e + 1; continue
                elif c == "*" and spec[i + 1] == "{":
                    e1 = find_matching_brace(spec, i + 1)
                    nrep = int(spec[i + 2:e1]); e2 = find_matching_brace(spec, e1 + 1)
                    sub, smono = colspec(spec[e1 + 2:e2])
                    cols += sub * nrep; mono += smono * nrep
                    i = e2 + 1; continue
                i += 1
            return cols, mono

        def one(env, nhead, tex):
            pat = re.compile(r"\\begin\{%s\}" % env)
            out, pos = [], 0
            while True:
                m = pat.search(tex, pos)
                if not m:
                    break
                args, j = args_at(tex, m.end(), nhead)
                if args is None:
                    break
                e = tex.index("\\end{%s}" % env, j)
                body = tex[j:e]
                cols, mono = colspec(args[-1])
                # header handling: keep the first head, drop repeats and foot
                if "\\endfirsthead" in body:
                    head, rest = body.split("\\endfirsthead", 1)
                    rest = rest.split("\\endhead", 1)[1] if "\\endhead" in rest else rest
                    body = head + rest
                elif "\\endhead" in body:
                    body = body.replace("\\endhead", "")
                if "\\endlastfoot" in body:
                    foot, rest = body.split("\\endlastfoot", 1)
                    if "\\midrule" in foot or "\\toprule" in foot:
                        # first part before \endlastfoot belongs to head+foot; foot is after the last \endhead
                        pass
                    body = re.sub(r"\\bottomrule\s*$", "", foot.strip()) + "\n" + rest + "\n\\bottomrule"
                body = body.replace("\\endfoot", "")
                if any(mono):
                    rows = re.split(r"(\\\\(?:\[[^\]]*\])?)", body)
                    for ri in range(0, len(rows), 2):
                        cells = rows[ri].split("&")
                        if len(cells) == len(cols):
                            for ci, mo in enumerate(mono):
                                if mo and re.sub(r"\\(toprule|midrule|bottomrule|hline)", "", cells[ci]).strip() and "\\tablehead" not in cells[ci]:
                                    pre = re.match(r"\s*((?:\\(?:toprule|midrule|bottomrule|hline)\s*)*)", cells[ci]).group(1)
                                    cells[ci] = " " + pre + "\\texttt{" + cells[ci][len(pre):].strip().replace("\\leavevmode", "") + "} "
                            rows[ri] = "&".join(cells)
                    body = "".join(rows)
                out.append(tex[pos:m.start()])
                tag = ("\n\n@@CODETABLE:%d@@\n\n" % (mono.index(True) + 1)) if any(mono) else ""
                out.append("%s\\begin{tabular}{%s}%s\\end{tabular}" % (tag, "".join(cols), body))
                pos = e + len("\\end{%s}" % env)
            out.append(tex[pos:])
            return "".join(out)
        tex = one("xltabular", 2, tex)
        tex = one("tabularx", 2, tex)
        tex = one("longtable", 1, tex)
        return tex

    def preprocess(self, tex, chnum=None):
        for w in self.cfg.get("insert_widgets", []):
            if w["after"] in tex:
                tex = tex.replace(w["after"], w["after"] + "\n\n@@WIDGET:%s@@ %s\n\n" % (w["widget"], w["caption"]))

        tex = re.sub(r"(?<!\\)%.*", "", tex)
        while "\\index{" in tex:
            k = tex.index("\\index{"); e = find_matching_brace(tex, k + 6)
            tex = tex[:k] + tex[e + 1:]

        # step labels (e.g. "Type this", "Stata answers")
        for mac, lab in self.cfg.get("step_labels", {}).items():
            tex = re.sub(r"\\%s(?![a-zA-Z])" % mac, "\n\n@@STEP:%s@@\n\n" % lab, tex)
        tex = re.sub(r"\\needspace\{[^{}]*\}", "", tex)

        # figures -> placeholder paragraphs
        figcount = [0]
        def fig_repl(m):
            body = m.group(1)
            figcount[0] += 1
            cap = braced_arg(body, "\\caption{") or ""
            lab = re.search(r"\\label\{(.*?)\}", body)
            lab = lab.group(1) if lab else "fig:auto-%s-%d" % (chnum or "x", figcount[0])
            num = self.labels.get(lab, ("", "", ""))[1]
            cap = self.cfg.get("web_captions", {}).get(lab, cap)
            kind = braced_arg(body, "\\figkind{") or ""
            imgs = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", body)
            if imgs and "tikzpicture" not in body:
                names = []
                for p in imgs:
                    src = self.src / p
                    if not src.suffix:
                        cands = [src.with_suffix(x) for x in (".png", ".jpg", ".jpeg", ".pdf")]
                        src = next((c for c in cands if c.exists()), src)
                    if src.suffix == ".pdf":
                        dst = self.out / "fig" / (src.stem + ".png")
                        if not dst.exists():
                            subprocess.run(["pdftocairo", "-png", "-singlefile", "-r", "160", str(src), str(dst.with_suffix(""))], check=True)
                    else:
                        dst = self.out / "fig" / src.name
                        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
                            shutil.copy(src, dst)
                    names.append(dst.name)
                self.figimg[lab] = names
            return "\n\n@@FIG:%s:%s:%s@@ %s\n\n" % (lab, num, kind, cap)
        tex = re.sub(r"\\begin\{figure\*?\}(?:\[.*?\])?(.*?)\\end\{figure\*?\}", fig_repl, tex, flags=re.S)

        tex = self.convert_long_tables(tex)

        def tab_repl(m):
            body = m.group(1)
            cap = braced_arg(body, "\\caption{") or ""
            lab = re.search(r"\\label\{(.*?)\}", body)
            lab = lab.group(1) if lab else ""
            num = self.labels.get(lab, ("", "", ""))[1]
            k = body.find("\\caption{")
            if k >= 0:
                e = find_matching_brace(body, body.index("{", k))
                body = body[:k] + body[e + 1:]
            body = re.sub(r"\\label\{.*?\}", "", body).replace("\\centering", "")
            return "\n\n@@TABCAP:%s:%s@@ %s\n\n%s\n\n" % (lab, num, cap, body)
        tex = re.sub(r"\\begin\{table\}(?:\[.*?\])?(.*?)\\end\{table\}", tab_repl, tex, flags=re.S)

        def tcb_repl(m):
            title = re.search(r"title=\{(.*?)\}", m.group(1))
            title = title.group(1) if title else ""
            cls = "box-generic"
            if "Definition" in title: cls = "box-definition"
            elif "Assumption" in title: cls = "box-assumption"
            elif "example" in title.lower(): cls = "box-example"
            return "\n\n@@BOXC:%s@@ %s\n\n%s\n\n@@ENDBOX@@\n\n" % (cls, title, m.group(2))
        tex = re.sub(r"\\begin\{tcolorbox\}\[(.*?)\](.*?)\\end\{tcolorbox\}", tcb_repl, tex, flags=re.S)

        def box_open(m):
            env, title = m.group(1), m.group(2) or ""
            return "\n\n@@BOX:%s@@ %s\n\n" % (env, title)
        envs = "|".join(re.escape(e) for e in self.boxes)
        tex = re.sub(r"\\begin\{(%s)\}(?:\[((?:[^\[\]]|\[[^\]]*\])*)\])?" % envs, box_open, tex)
        tex = re.sub(r"\\end\{(%s)\}" % envs, "\n\n@@ENDBOX@@\n\n", tex)

        def eq_repl(m):
            body = m.group(1)
            lab = re.search(r"\\label\{(.*?)\}", body)
            body = re.sub(r"\\label\{.*?\}", "", body)
            if lab and lab.group(1) in self.labels:
                num = self.labels[lab.group(1)][1]
                return "\n@@EQANCHOR:%s@@\n\\[%s\\tag{%s}\\]" % (lab.group(1).replace(":", "-"), body, num)
            return "\\[%s\\]" % body
        tex = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", eq_repl, tex, flags=re.S)
        tex = re.sub(r"\\begin\{equation\*\}(.*?)\\end\{equation\*\}", r"\\[\1\\]", tex, flags=re.S)

        def align_repl(m):
            body = m.group(1)
            if "\\label" not in body:
                return "\\begin{align*}%s\\end{align*}" % body
            rows = re.split(r"\\\\(?![a-zA-Z])", body)
            out, buf = [], []
            for r in rows:
                lab = re.search(r"\\label\{(.*?)\}", r)
                if lab and lab.group(1) in self.labels:
                    if buf:
                        out.append("\\begin{align*}%s\\end{align*}" % "\\\\".join(buf)); buf = []
                    r2 = re.sub(r"\\label\{.*?\}", "", r).replace("&", "")
                    num = self.labels[lab.group(1)][1]
                    out.append("\n@@EQANCHOR:%s@@\n\\[%s\\tag{%s}\\]" % (lab.group(1).replace(":", "-"), r2, num))
                elif r.strip():
                    buf.append(re.sub(r"\\label\{.*?\}", "", r))
            if buf:
                out.append("\\begin{align*}%s\\end{align*}" % "\\\\".join(buf))
            return "\n".join(out)
        tex = re.sub(r"\\begin\{align\}(.*?)\\end\{align\}", align_repl, tex, flags=re.S)

        # references
        tex = re.sub(r"\\eqref\{(.*?)\}", lambda m: self.link(m.group(1), paren=True), tex)
        tex = re.sub(r"(?:pages?|p\.)[~ ]\\pageref\{.*?\}", "", tex)
        tex = re.sub(r"\\pageref\{.*?\}", "", tex)

        def cref(m):
            out = []
            for lab in m.group(2).split(","):
                lab = lab.strip()
                kind, num, _ = self.labels.get(lab, ("", "", ""))
                word = {"chapter": "Chapter", "section": "Section", "figure": "Figure", "table": "Table", "equation": "Equation"}.get(kind, "")
                if m.group(1) == "cref" and word:
                    word = word.lower() if word != "Chapter" else "chapter"
                out.append(self.link(lab, ("%s %s" % (word, num)).strip()))
            return " and ".join(out)
        tex = re.sub(r"\\(cref|Cref|autoref)\{(.*?)\}", cref, tex)
        tex = re.sub(r"(Figures?|Chapters?|Tables?|Part|Section|Sections|Appendix)[~ ]\\ref\{(.*?)\}",
                     lambda m: self.link(m.group(2), "%s %s" % (m.group(1), self.labels.get(m.group(2), ("", "", ""))[1])), tex)
        tex = re.sub(r"\\ref\{(.*?)\}", lambda m: self.link(m.group(1)), tex)

        # small fixes
        tex = re.sub(r"\\paragraph\{(.*?)\}", r"\\textbf{\1}", tex)
        tex = tex.replace("\\subsubsection{", "\\subsubsection*{")
        tex = re.sub(r"\\begin\{(enumerate|itemize)\}\[.*?\]", r"\\begin{\1}", tex)
        tex = tex.replace("\\fbox{", "\\textbf{")
        tex = re.sub(r"\\(noindent|hfill|centering|par|leavevmode|begingroup|endgroup|FloatBarrier|clearpage|newpage|cleardoublepage|medskip|bigskip|smallskip|raggedright|dotfill)\b", " ", tex)
        tex = re.sub(r"\\(small|footnotesize|scriptsize|large|Large|normalsize)\b(?!\{)", "", tex)
        tex = re.sub(r"\\fontsize\{[^}]*\}\{[^}]*\}\\selectfont", "", tex)
        tex = re.sub(r"\\allowbreak(\{\})?", "", tex)
        tex = re.sub(r"\\(vspace|hspace)\*?\{.*?\}", "", tex)
        tex = re.sub(r"\\addcontentsline\{.*?\}\{.*?\}\{.*?\}", "", tex)
        tex = re.sub(r"\\markboth\{.*?\}\{.*?\}", "", tex)
        tex = re.sub(r"\\thispagestyle\{.*?\}", "", tex)
        tex = re.sub(r"\\renewcommand\{\\arraystretch\}\{[^}]*\}", "", tex)
        tex = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", tex)
        return tex

    # ------------------------------------------------------------------
    def pandoc(self, tex, offset):
        doc = "\\documentclass{book}\n%s\n\\begin{document}\n%s\n\\end{document}\n" % (self.cfg.get("pandoc_macros", ""), tex)
        args = ["pandoc", "-f", "latex", "-t", "html", "--mathjax",
                "--top-level-division=chapter", "--number-sections",
                "--number-offset=%d" % offset, "--wrap=none"]
        r = subprocess.run(args, input=doc.encode(), capture_output=True)
        if r.returncode != 0:
            open("/tmp/pandoc-fail.tex", "w").write(doc)
            sys.stderr.write(r.stderr.decode())
            raise SystemExit("pandoc failed (input saved to /tmp/pandoc-fail.tex)")
        return r.stdout.decode()

    # ------------------------------------------------------------------
    def render_code(self, idx):
        c = self.codes[idx]
        spec = dict(self.code_envs[c["env"]])
        style = re.search(r"style=(\w+)", c["opts"])
        style = style.group(1) if style else ""
        for k, v in self.cfg.get("code_styles", {}).items():
            if style == k:
                spec.update(v)
        kind, lang = spec.get("kind", "code"), spec.get("lang", "text")
        body = c["body"]
        lang_name = {"latex": "LaTeX", "stata": "Stata", "text": ""}.get(lang, lang)
        title = c["arg"] and tex_inline(c["arg"]) or ""
        copy = '<button class="code-copy" type="button" aria-label="Copy code">Copy</button>'
        if kind == "output":
            return ('<div class="codeblock is-output"><div class="code-head"><span>%s</span></div>'
                    '<pre><code>%s</code></pre></div>') % (spec.get("label", "Output"), esc(body))
        head = title or spec.get("label") or lang_name or "Code"
        code_html = ('<div class="codeblock lang-%s"><div class="code-head"><span>%s</span>%s</div>'
                     '<pre><code>%s</code></pre></div>') % (lang, esc(head), copy, highlight(body, lang))
        if kind == "code+result":
            img = self.snippets.get(idx)
            res = ('<div class="code-result"><div class="code-head"><span>Output</span></div><img src="out/%s" alt="The output of the code above" loading="lazy"></div>' % img) if img else ""
            try_it = ('<a class="code-try" href="../../console.html#latex=%s">Try it in the Virtual Lab &rarr;</a>' % html.escape(
                __import__("urllib.parse").parse.quote(body), quote=True)) if lang == "latex" else ""
            cls = "code-pair side" if c["env"] in self.cfg.get("side_envs", []) else "code-pair"
            return '<div class="%s">%s%s</div>%s' % (cls, code_html, res, try_it)
        return code_html

    def render_snippets(self):
        """Compile code+result examples with the book's own style and keep a cropped PNG of each."""
        self.snippets = {}
        tpl = self.cfg.get("snippet_preamble")
        if not tpl:
            return
        outdir = self.out / "out"
        outdir.mkdir(exist_ok=True)
        todo = [(i, c) for i, c in enumerate(self.codes) if self.code_envs[c["env"]].get("kind") == "code+result"]
        for i, c in todo:
            h = hashlib.sha1((tpl + c["env"] + c["body"]).encode()).hexdigest()[:12]
            png = outdir / ("%s.png" % h)
            if png.exists():
                self.snippets[i] = png.name
                continue
            doc = tpl.replace("@@BODY@@", c["body"])
            if c["env"] in self.cfg.get("side_envs", []):
                doc = doc.replace("{minipage}{150mm}", "{minipage}{68mm}")
            with tempfile.TemporaryDirectory() as td:
                tdp = pathlib.Path(td)
                (tdp / "s.tex").write_text(doc, encoding="utf-8")
                for extra in self.cfg.get("snippet_files", []):
                    shutil.copytree(self.src / extra, tdp / extra) if (self.src / extra).is_dir() else shutil.copy(self.src / extra, tdp)
                ok = True
                for _ in range(2):
                    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "s.tex"], cwd=td, capture_output=True, timeout=120)
                    if r.returncode != 0:
                        ok = False
                        break
                if not ok:
                    sys.stderr.write("  example %d did not compile; shown as code only\n" % i)
                    continue
                subprocess.run(["pdftocairo", "-png", "-r", "170", "-singlefile", "s.pdf", "s"], cwd=td, check=True)
                shutil.copy(tdp / "s.png", png)
            self.snippets[i] = png.name
        print("  %d of %d LaTeX examples have a rendered output" % (len(self.snippets), len(todo)))

    def render_figures(self):
        """Draw every TikZ figure as SVG with the book's own style (cached by content)."""
        tpl = self.cfg.get("figure_preamble")
        if not tpl:
            return
        skip = set(self.cfg.get("figure_skip", []))
        files = [c["file"] for c in self.chapters]
        n = 0
        for f in files:
            tex = self.load(f)
            for m in re.finditer(r"\\begin\{figure\*?\}(?:\[.*?\])?(.*?)\\end\{figure\*?\}", tex, re.S):
                body = m.group(1)
                if "tikzpicture" not in body:
                    continue
                lab = re.search(r"\\label\{(.*?)\}", body)
                if not lab:
                    continue
                wid = lab.group(1).split(":", 1)[-1]
                if wid in skip:
                    continue
                k = body.find("\\caption{")
                if k >= 0:
                    e = find_matching_brace(body, body.index("{", k))
                    body = body[:k] + body[e + 1:]
                body = re.sub(r"\\label\{.*?\}", "", body).replace("\\centering", "")
                body = re.sub(r"(?<!\\)%.*", "", body)
                h = hashlib.sha1((tpl + body).encode()).hexdigest()[:12]
                svg = self.out / "fig" / (wid + ".svg")
                stamp = self.out / "fig" / (wid + ".hash")
                if svg.exists() and stamp.exists() and stamp.read_text() == h:
                    continue
                with tempfile.TemporaryDirectory() as td:
                    (pathlib.Path(td) / "f.tex").write_text(tpl.replace("@@BODY@@", body), encoding="utf-8")
                    for extra in self.cfg.get("snippet_files", []):
                        p = self.src / extra
                        shutil.copytree(p, pathlib.Path(td) / extra) if p.is_dir() else shutil.copy(p, td)
                    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "f.tex"], cwd=td, capture_output=True, timeout=180)
                    if r.returncode != 0:
                        sys.stderr.write("  figure %s did not compile\n%s\n" % (wid, r.stdout.decode(errors="ignore")[-800:]))
                        continue
                    subprocess.run(["pdftocairo", "-svg", "f.pdf", str(svg)], cwd=td, check=True)
                stamp.write_text(h)
                n += 1
        print("  drew %d figure(s)" % n)

    def postprocess(self, h, chnum):
        counters = {}

        def box(m):
            env, rest = m.group(1), m.group(2).strip()
            cls, label, numbered, argtitle = self.boxes[env]
            if numbered and chnum:
                counters[env] = counters.get(env, 0) + 1
                label = "%s %s.%d" % (label, chnum, counters[env])
            title = label + (": " + rest if rest else "")
            if argtitle and rest:
                title = rest
            return '<div class="box %s"><div class="box-title">%s</div><div class="box-body">' % (cls, title)
        h = re.sub(r"<p>@@BOX:([\w*]+)@@(.*?)</p>", box, h, flags=re.S)
        h = re.sub(r"<p>@@BOXC:([\w-]+)@@(.*?)</p>",
                   lambda m: '<div class="box %s"><div class="box-title">%s</div><div class="box-body">' % (m.group(1), m.group(2).strip()), h, flags=re.S)
        h = re.sub(r"<p>@@ENDBOX@@</p>", "</div></div>", h)
        h = re.sub(r"<p>@@CODETABLE:(\d)@@</p>\s*<table>", r'<table class="code-col-\1">', h)
        h = re.sub(r"<p>@@STEP:(.*?)@@</p>", r'<div class="step-label">\1</div>', h)
        h = re.sub(r"<p>@@CODE:(\d+)@@</p>", lambda m: self.render_code(int(m.group(1))), h)
        h = re.sub(r"@@CODE:(\d+)@@", lambda m: self.render_code(int(m.group(1))), h)

        def fig(m):
            lab, num, kind, cap = m.group(1), m.group(2), m.group(3), m.group(4).strip()
            wid = lab.split(":", 1)[-1]
            fid = lab.replace(":", "-")
            alt = html.escape(re.sub(r"<[^>]+>", "", cap))
            numtxt = '<span class="fig-num">Figure %s.</span> ' % num if num else ""
            kindtxt = '<div class="fig-kind">%s</div>' % kind if kind else ""
            if lab in self.figimg:
                imgs = "".join('<img src="fig/%s" alt="%s" loading="lazy">' % (n, alt) for n in self.figimg[lab])
                return '<figure class="wgi-figure is-image" id="fig-%s">%s<div class="fig-static">%s</div><figcaption>%s%s</figcaption></figure>' % (
                    fid, kindtxt, imgs, numtxt, cap)
            use_widget = self.cfg.get("widgets") and wid not in self.cfg.get("svg_figures", [])
            svgp = self.out / "fig" / (wid + ".svg")
            if not use_widget and svgp.exists():
                svg = svgp.read_text()[:600]
                wpt = float(re.search(r'width="([\d.]+)(?:pt)?"', svg).group(1))
                wpx = int(round(wpt * 4 / 3 * self.cfg.get("figure_scale", 1.35)))
                return ('<figure class="wgi-figure" id="fig-%s"><div class="fig-static"><img src="fig/%s.svg" alt="%s" loading="lazy" style="width:%dpx"></div>'
                        '<figcaption>%s%s</figcaption></figure>') % (fid, wid, alt, wpx, numtxt, cap)
            if use_widget:
                return ('<figure class="wgi-figure" id="fig-%s"><div class="widget" data-widget="%s"></div>'
                        '<figcaption>%s%s</figcaption></figure>') % (fid, wid, numtxt, cap)
            return '<figure class="wgi-figure" id="fig-%s"><figcaption>%s%s</figcaption></figure>' % (fid, numtxt, cap)
        h = re.sub(r"<p>@@FIG:([\w:.-]+):([\w.]*):(.*?)@@(.*?)</p>", fig, h, flags=re.S)

        h = re.sub(r"<p>@@WIDGET:([\w-]+)@@(.*?)</p>",
                   lambda m: ('<figure class="wgi-figure wgi-tool"><div class="tool-badge">Interactive tool</div>'
                              '<div class="widget" data-widget="%s"></div><figcaption>%s</figcaption></figure>') % (m.group(1), m.group(2).strip()),
                   h, flags=re.S)
        h = re.sub(r"<p>@@TABCAP:([\w:-]*):([\w.]*)@@(.*?)</p>",
                   lambda m: '<p class="table-caption" id="tab-%s">%s%s</p>' % (
                       m.group(1).replace(":", "-"), ('<span class="fig-num">Table %s.</span> ' % m.group(2)) if m.group(2) else "", m.group(3).strip()),
                   h, flags=re.S)
        h = re.sub(r"@@EQANCHOR:([\w-]+)@@", r'<span class="eq-anchor" id="eq-\1"></span>', h)
        h = re.sub(r"@@LINK:(.*?)\|(.*?)@@", r'<a href="\1">\2</a>', h)
        h = re.sub(r"<p>\s*</p>", "", h)
        h = re.sub(r"<table( class=\"[^\"]*\")?>", lambda m: '<div class="table-wrap"><table%s>' % (m.group(1) or ""), h).replace("</table>", "</table></div>")
        # section ids that match \label{} so cross-references land on them
        return h

    # ------------------------------------------------------------------
    def side_list(self):
        c = self.cfg
        side = ['<nav class="toc-side" aria-label="Book contents">']
        side.append('<a class="side-home" href="index.html">%s</a>' % html.escape(c["title"]))
        side.append('<ul>')
        for p in self.front:
            side.append('<li><a href="%s" data-page="%s">%s</a></li>' % (p["page"], p["page"][:-5], esc(p["title"])))
        for pi, part in enumerate(c["parts"]):
            side.append('<li class="side-part">Part %s &middot; %s</li>' % (ROMAN[pi], html.escape(part["title"])))
            for ch in self.chapters:
                if ch["part"] == pi:
                    side.append('<li><a href="%s" data-page="%s"><span class="side-num">%s</span><span class="side-title">%s</span></a></li>' % (
                        ch["page"], ch["page"][:-5], ch["disp"], ch["title"]))
        apx = [ch for ch in self.chapters if ch.get("appendix")]
        if apx:
            side.append('<li class="side-part">%s</li>' % ("Appendices" if len(apx) > 1 else "Appendix"))
            for ch in apx:
                side.append('<li><a href="%s" data-page="%s"><span class="side-num">%s</span><span class="side-title">%s</span></a></li>' % (
                    ch["page"], ch["page"][:-5], ch["disp"], ch["title"]))
        if self.back:
            side.append('<li class="side-part">&nbsp;</li>')
            for p in self.back:
                side.append('<li><a href="%s" data-page="%s">%s</a></li>' % (p["page"], p["page"][:-5], esc(p["title"])))
        side.append('</ul></nav>')
        return "\n".join(side)

    def page_shell(self, title, body, page_id, prev=None, nxt=None, chapter_label=None):
        c = self.cfg

        def navlink(p, cls, arrow):
            if not p:
                return '<span></span>'
            return '<a class="pn %s" href="%s"><span class="pn-dir">%s</span><span class="pn-title">%s</span></a>' % (cls, p[0], arrow, p[1])
        if chapter_label:
            header = '<header class="chapter-head"><div class="chapter-kicker">%s &middot; %s</div><h1>%s</h1></header>' % (html.escape(c["title"]), chapter_label, title)
        else:
            header = '<header class="chapter-head"><div class="chapter-kicker">%s</div><h1>%s</h1></header>' % (html.escape(c["title"]), title)
        widgets = '<script src="../../assets/js/%s"></script>' % c["widgets"] if c.get("widgets") else ""
        return TEMPLATE_READER.format(
            title=html.escape(re.sub("<.*?>", "", title)), book=html.escape(c["title"]), slug=self.slug,
            page_id=page_id, sidebar=self.side_list(), header=header, body=body,
            prev=navlink(prev, "prev", "&larr; Previous"), next=navlink(nxt, "next", "Next &rarr;"),
            pdf=c["pdf"], widgets=widgets, crumb=html.escape(chapter_label or re.sub("<.*?>", "", title)))

    def front_back_html(self, p):
        tex = self.load(p["file"])
        if p.get("start"):
            tex = tex[tex.index(p["start"]) + len(p["start"]):]
        if p.get("end") and p["end"] in tex:
            tex = tex[:tex.index(p["end"])]
        tex = re.sub(r"\\chapter\*\{.*?\}", "", tex, count=1)
        return self.postprocess(self.pandoc(self.preprocess(tex), 0), None)

    # ------------------------------------------------------------------
    def build(self):
        self.collect_labels()
        self.render_figures()
        self.render_snippets()
        pages = []  # (page, title, html, chapter_label)
        search = []

        for p in self.front:
            pages.append((p["page"], p["title"], self.front_back_html(p), None))

        for ch in self.chapters:
            tex = self.load(ch["file"])
            k = tex.index("\\chapter{")
            e = find_matching_brace(tex, tex.index("{", k))
            tex = tex[:k] + "\\chapter{CHAPTERTITLE}" + tex[e + 1:]
            tex = self.preprocess(tex, ch["disp"])
            h = self.pandoc(tex, ch["num"] - 1)
            h = re.sub(r"<h1[^>]*>.*?</h1>", "", h, count=1, flags=re.S)
            if ch.get("appendix"):
                h = re.sub(r'(data-number="|header-section-number">)%d\.' % ch["num"], r"\g<1>%s." % ch["disp"], h)
            # give labelled sections the id their \label{} names
            for sec, sid in getattr(self, "sec_ids", {}).get(ch["file"], {}).items():
                num = "%s.%d" % (ch["disp"], sec)
                h = re.sub(r'<section id="[^"]*" class="level2" data-number="%s">' % re.escape(num),
                           '<section id="%s" class="level2" data-number="%s">' % (sid, num), h, count=1)
            h = self.postprocess(h, ch["disp"])
            pages.append((ch["page"], ch["title"], h, ch["kicker"]))

        for p in self.back:
            pages.append((p["page"], p["title"], self.front_back_html(p), None))

        for i, (page, title, h, lab) in enumerate(pages):
            prev = (pages[i - 1][0], pages[i - 1][1]) if i > 0 else None
            nxt = (pages[i + 1][0], pages[i + 1][1]) if i + 1 < len(pages) else None
            out = self.page_shell(title, h, page[:-5], prev, nxt, lab)
            (self.out / page).write_text(out, encoding="utf-8")
            parts = re.split(r'(<h2[^>]*>.*?</h2>)', h, flags=re.S)
            cur_title, cur_id = title, ""
            for seg in parts:
                mm = re.match(r'<h2[^>]*id="([^"]+)"[^>]*>(.*?)</h2>', seg, re.S)
                if not mm:
                    mm2 = re.match(r'<h2[^>]*>(.*?)</h2>', seg, re.S)
                if mm:
                    cur_id = mm.group(1)
                    cur_title = re.sub("<.*?>", "", mm.group(2)).strip()
                    continue
                seg = re.sub(r'<div class="codeblock is-output">.*?</div></div>', " ", seg, flags=re.S)
                txt = re.sub(r"<[^>]+>", " ", seg)
                txt = html.unescape(re.sub(r"\s+", " ", txt)).strip()
                if txt:
                    search.append({"p": page, "c": lab or title, "s": cur_title, "id": cur_id, "t": txt[:4000]})

        # landing page
        toc = []
        for p in self.front:
            toc.append(self.toc_item(p["page"], "", p["title"], [x for x in pages if x[0] == p["page"]][0][2]))
        for pi, part in enumerate(self.cfg["parts"]):
            toc.append('<li class="toc-part">Part %s &middot; %s</li>' % (ROMAN[pi], html.escape(part["title"])))
            for ch in self.chapters:
                if ch["part"] == pi:
                    ph = [p for p in pages if p[0] == ch["page"]][0][2]
                    toc.append(self.toc_item(ch["page"], str(ch["num"]), ch["title"], ph))
        apx = [ch for ch in self.chapters if ch.get("appendix")]
        if apx:
            toc.append('<li class="toc-part">%s</li>' % ("Appendices" if len(apx) > 1 else "Appendix"))
            for ch in apx:
                ph = [p for p in pages if p[0] == ch["page"]][0][2]
                toc.append(self.toc_item(ch["page"], ch["disp"], ch["title"], ph))
        for p in self.back:
            toc.append(self.toc_item(p["page"], "", p["title"], [x for x in pages if x[0] == p["page"]][0][2]))
        c = self.cfg
        actions = ['<a class="btn btn-primary" data-continue href="%s">Start reading</a>' % self.chapters[0]["page"]]
        actions.append('<a class="btn" href="../../bookshelf.html#desk=%s">Open on the desk</a>' % self.slug)
        actions.append('<a class="btn" href="%s" download>&#8681; Download PDF</a>' % c["pdf"])
        if c.get("hardcopy", True):
            actions.append('<a class="btn btn-buy" href="../../order.html?book=%s">Buy the printed book</a>' % self.slug)
        if c.get("placement"):
            actions.append('<a class="btn" href="../../start.html">Find your starting point</a>')
        prepared = ('<br><span>Prepared by %s</span>' % html.escape(c["prepared_by"])) if c.get("prepared_by") else ""
        landing = TEMPLATE_LANDING.format(
            title=html.escape(c["title"]), subtitle=html.escape(c["subtitle"]), tagline=html.escape(c["tagline"]),
            author=html.escape(c["author"]), prepared=prepared, edition=html.escape(c["edition"]),
            description=html.escape(c["description"]), slug=self.slug, actions="\n        ".join(actions),
            nch=len([x for x in self.chapters if not x.get("appendix")]), toc="\n".join(toc),
            shelf=html.escape(c["shelf"]))
        (self.out / "index.html").write_text(landing, encoding="utf-8")

        js = "window.WGI_SEARCH = window.WGI_SEARCH || {};\nwindow.WGI_SEARCH[%s] = %s;\n" % (
            json.dumps(self.slug), json.dumps(search, ensure_ascii=False))
        (ROOT / "assets" / "js" / ("search-%s.js" % self.slug)).write_text(js, encoding="utf-8")
        # page list for My learning
        meta = {"slug": self.slug, "pages": [p[0][:-5] for p in pages],
                "names": {p[0][:-5]: (p[3] or p[1]) for p in pages}}
        (self.out / "pages.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        print("Built %d pages into %s" % (len(pages) + 1, self.out.relative_to(ROOT)))

    def toc_item(self, page, num, title, h):
        words = len(re.sub(r"<[^>]+>", " ", h).split())
        mins = max(2, round(words / 180))
        static = set(self.cfg.get("static_widgets", []))
        nfig = len([w for w in re.findall(r'data-widget="([^"]+)"', h) if w not in static])
        ncode = h.count('class="code-pair')
        badge = ""
        if nfig:
            badge = '<span class="toc-int" title="Interactive graphs and tools">%d interactive</span>' % nfig
        elif ncode:
            badge = '<span class="toc-int" title="Code examples with their output">%d examples</span>' % ncode
        return ('<li class="toc-ch" data-page="%s"><a href="%s"><span class="toc-num">%s</span>'
                '<span class="toc-title">%s</span>%s<span class="toc-time">%d min</span>'
                '<span class="toc-done" aria-label="completed">&#10003;</span></a></li>') % (
            page[:-5], page, num, title, badge, mins)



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
<script src="../../assets/js/lab-float.js"></script>
<script>document.addEventListener("click",function(e){{var b=e.target.closest(".code-copy");if(!b)return;var c=b.closest(".codeblock").querySelector("code").innerText;navigator.clipboard&&navigator.clipboard.writeText(c).then(function(){{b.textContent="Copied";setTimeout(function(){{b.textContent="Copy"}},1500)}})}});</script>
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
      <p class="byline"><b>{author}</b>{prepared}</p>
      <p class="desc">{description}</p>
      <div class="hero-actions">
        {actions}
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
<script src="../../assets/js/lab-float.js"></script>
</body>
</html>
""")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    Book(sys.argv[1]).build()
