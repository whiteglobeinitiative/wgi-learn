# WGI Learn

**Interactive textbooks in economics, mathematics, statistics and econometrics.**
A learning platform of [White Globe Initiative](https://whiteglobeinitiative.org) — *Education Without Borders*.

| Page | What it is |
|---|---|
| `index.html` | Home page |
| `bookshelf.html` | All books, arranged on shelves by subject |
| `books/<book>/index.html` | A book's landing page: cover, search, contents, PDF download |
| `books/<book>/ch-NN.html` | Chapters, with sidebar, "on this page", interactive figures |
| `my-learning.html` | Reading progress (saved privately in the reader's browser) |
| `lab.html` | Virtual Lab: a grapher for your own functions |

Books available now:

- **Public Finance: Theory and Policy**, Biplob Kumar Nandi (interactive web edition + PDF)
- **Intermediate Macroeconomics II**, Biplob Kumar Nandi (PDF edition)

The whole site is plain HTML, CSS and JavaScript. It needs no server, no database and no build step to run, so it can be hosted free on GitHub Pages.

---

## Repository layout

```
wgi-learn/
├── index.html, bookshelf.html, my-learning.html, lab.html
├── .nojekyll                     ← tells GitHub Pages to serve files as they are
├── assets/
│   ├── css/wgi.css               ← the whole design system (light + dark)
│   ├── img/wgi-mark.svg          ← logo / favicon
│   └── js/
│       ├── catalog.js            ← list of shelves and books  (edit to add a book)
│       ├── wgi.js                ← search, progress, dark mode, text size, shelves
│       ├── plot.js               ← small SVG graphing library used by all figures
│       ├── widgets-public-finance.js   ← interactive figures for Public Finance
│       └── search-public-finance.js    ← search index (generated)
├── books/
│   ├── public-finance/           ← generated web pages + PDF
│   └── eco477-macro/             ← PDF edition
├── source/
│   └── public-finance/           ← the LaTeX source of the book + book.json
└── tools/
    └── build_book.py             ← converts the LaTeX book into web pages
```

---

## Publish the site on GitHub (step by step)

You only need a free GitHub account. No programming is required for steps 1–4.

### 1. Create the repository
1. Sign in at <https://github.com>.
2. Click **+** (top right) → **New repository**.
3. Name it `wgi-learn` (or anything you like). Choose **Public**. Do **not** tick "Add a README". Click **Create repository**.

### 2. Upload the files

**Option A — in the browser (easiest)**
1. Unzip `wgi-learn.zip` on your computer.
2. On the new repository page click **uploading an existing file**.
3. Open the unzipped `wgi-learn` folder, select **everything inside it** (including the `assets`, `books`, `source`, `tools` folders) and drag it onto the page.
4. The hidden file `.nojekyll` may not be dragged by your system. If it is missing after upload, click **Add file → Create new file**, name it `.nojekyll`, leave it empty, and commit.
5. Write a message such as "First version of WGI Learn" and click **Commit changes**.

**Option B — with Git (recommended once you are comfortable)**
```bash
cd wgi-learn
git init
git add .
git commit -m "First version of WGI Learn"
git branch -M main
git remote add origin https://github.com/<your-username>/wgi-learn.git
git push -u origin main
```
GitHub Desktop (<https://desktop.github.com>) does the same thing with buttons.

### 3. Turn on GitHub Pages
1. In the repository, open **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **Deploy from a branch**.
3. Branch: **main**, folder: **/ (root)**. Click **Save**.
4. Wait 1–2 minutes and refresh. GitHub shows the address, for example
   `https://<your-username>.github.io/wgi-learn/`

That address is your live site. Share it with anyone.

### 4. (Optional) Use your own domain
To serve the site at, say, `learn.whiteglobeinitiative.org`:
1. At your domain provider, add a **CNAME** record: `learn` → `<your-username>.github.io`.
2. In **Settings → Pages → Custom domain**, type `learn.whiteglobeinitiative.org` and save. Tick **Enforce HTTPS** once it becomes available.

### 5. Updating the site
Every time you upload or push changed files to `main`, GitHub Pages republishes automatically within a minute or two.

---

## Adding or editing a book

### Edit text in an existing book
1. Edit the `.tex` files in `source/public-finance/`.
2. Rebuild the web pages (needs Python 3 and [pandoc](https://pandoc.org/installing.html)):
   ```bash
   python3 tools/build_book.py source/public-finance
   ```
3. Rebuild the PDF from the same `.tex` files with `pdflatex main.tex` (twice) and copy it to `books/public-finance/`.
4. Commit and push.

### Add a new book
1. Write it in the same LaTeX house style (chapters with `definition`, `keyresult`, `example`, `intuition`, `summarybox`, `exercises` boxes; figures with `\label{fig:...}`).
2. Put the `.tex` files in `source/<new-slug>/` and copy `book.json` from Public Finance, changing the title, author, shelf, chapter list and colour.
3. Run `python3 tools/build_book.py source/<new-slug>`.
4. Add an entry to `assets/js/catalog.js` so the book appears on the bookshelf.
5. For a PDF-only book, just put the PDF in `books/<slug>/` and add a catalogue entry with `pdfOnly: true`.

### Make a figure interactive
Each LaTeX figure becomes `<div class="widget" data-widget="NAME">`, where `NAME` is the figure label without `fig:`
(`\label{fig:debt-paths}` → `debt-paths`). Write a function with that name in the book's `widgets-<slug>.js` file using the
`WGIPlot` helpers. Example:

```js
WGI_WIDGETS["my-figure"] = function (el) {
  var c = WGIPlot.chart(el, { xmin: 0, xmax: 10, ymin: 0, ymax: 10, xlabel: "Q", ylabel: "P" });
  var draw = function (v) {
    c.clear();
    c.fn(function (q) { return 10 - v.b * q; }, { cls: "c-blue" });   // demand
    c.fn(function (q) { return 1 + 0.5 * q; }, { cls: "c-gold" });    // supply
  };
  var ctl = WGIPlot.controls(el, [{ id: "b", label: "\\text{slope}", min: 0.2, max: 2, value: 1 }], draw);
  draw(ctl.values);
};
```

To insert a calculator that is not a figure, add an `insert_widgets` entry to `book.json` (see the Public Finance file).

---

## Preview on your own computer
Open a terminal in the `wgi-learn` folder and run
```bash
python3 -m http.server 8000
```
then visit <http://localhost:8000>. (Opening `index.html` by double-clicking also works for most pages.)

## Credits
*Public Finance: Theory and Policy* — Biplob Kumar Nandi, Department of Economics, East West University. Prepared and typeset by Atikur Rahman.
Site design and interactive figures: White Globe Initiative. Mathematics rendered with [KaTeX](https://katex.org).

© 2026 White Globe Initiative. All rights reserved unless a licence is added.
