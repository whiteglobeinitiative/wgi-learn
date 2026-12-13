# WGI Learn

**Interactive textbooks in economics, mathematics, statistics and econometrics.**
A learning platform of [White Globe Initiative](https://whiteglobeinitiative.org) — *Education Without Borders*.

| Page | What it is |
|---|---|
| `index.html` | Home page |
| `bookshelf.html` | The bookcase: WGI books and free books from other publishers, shelf by shelf |
| `books/<book>/index.html` | A book's landing page: cover, search, contents, PDF download |
| `books/<book>/ch-NN.html` | Chapters, with sidebar, "on this page", interactive figures |
| `lab.html`, `calculator.html`, `console.html` | Virtual Lab: graphing; calculator (normal, calculus, matrix); code console (Python, R, STATA, LaTeX) |
| `my-learning.html` | Reading progress (saved privately in the reader's browser) |
| `start.html` | Find your starting point: a short adaptive check for a book |

Books available now:

- **Public Finance: Theory and Policy** (First edition), Biplob Kumar Nandi and Gazi Quamrul Hasan (interactive web edition + PDF)
- **Intermediate Macroeconomics II**, Biplob Kumar Nandi (PDF edition; more chapters coming)
- **STATA** (coming soon)

The whole site is plain HTML, CSS and JavaScript. After changing the LaTeX source run `python3 tools/build_book.py source/public-finance`; after changing a design run `python3 tools/build_pages.py`. It needs no server, no database and no build step to run, so it can be hosted free on GitHub Pages.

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
├── design/                       ← screen designs (*.dc.html) the main pages are built from
└── tools/
    ├── build_book.py             ← converts the LaTeX book into web pages
    └── build_pages.py            ← builds index, bookshelf, lab, my-learning and start pages from design/
```

---

## Credits
*Public Finance: Theory and Policy* (First edition) — Biplob Kumar Nandi and Gazi Quamrul Hasan. Prepared by Atikur Rahman and Anisur Rahman; typeset by Atikur Rahman.
Site design and interactive figures: White Globe Initiative. Mathematics rendered with [KaTeX](https://katex.org).

© 2026 White Globe Initiative. All rights reserved unless a licence is added.
