# Data Starts with a Question — LaTeX source

*Learning Stata by Reading Survey Questionnaires*
Atikur Rahman and Gazi Quamrul Hasan · White Globe Initiative books

This is the **White Globe Initiative edition**: the same text in the WGI house style used by the other WGI books (navy and teal, Palatino text with Garamond display type, globe-ring chapter numbers, part pages, the WGI series cover), with the Stata logo on the covers.

This folder builds the complete book (189 × 246 mm, the WGI textbook trim, two-sided) as `main.pdf`, including the front and back covers. `cover-front.pdf` and `cover-back.pdf` are the two covers on their own.

## Build

The book needs **XeLaTeX** (it uses OpenType fonts). All fonts are in `fonts/`, so nothing has to be installed.

**Command line** (TeX Live or MiKTeX), run from this folder, twice:

    xelatex main.tex
    xelatex main.tex

The second run fills in the contents, page numbers and cross-references. On Windows you can double-click `build.bat`; with `latexmk` just run `latexmk` (the `latexmkrc` file selects XeLaTeX).

**TeXstudio / TeXworks:** open `main.tex`, set the compiler to XeLaTeX (TeXstudio: Options → Configure → Build → Default Compiler), and compile twice.

**Overleaf:** upload the zip as a new project, then Menu → Compiler → XeLaTeX, and Recompile.

Packages used (all standard in TeX Live 2020+ and MiKTeX): fontspec, geometry, microtype, xcolor, graphicx, booktabs, array, xltabular, enumitem, titlesec, titletoc, fancyhdr, emptypage, listings, tikz, tcolorbox, unicode-math, xparse, caption, needspace, placeins, float, amssymb, hyperref, bookmark. MiKTeX installs any missing ones automatically on the first run.

## Folders

| Path | What it is |
|---|---|
| `main.tex` | the master file: front matter, chapters, appendices |
| `preamble.tex` | the WGI style: page size, fonts, colours, headings, part pages, boxes, and the Stata code styles |
| `front/titlepages.tex` | front cover, half-title, series page, title page, imprint (fill in the ISBNs here) |
| `front/backcover.tex` | back cover: blurb, contents highlights, logos |
| `assets/` | WGI logo and the Stata logo (blue for the front cover, white for the back) |
| `chapters/00_*.tex` | Preface and How to Use This Book |
| `chapters/01_…36_*.tex` | the 36 chapters, in five parts (`chapters/chapters.tex` lists them) |
| `chapters/A_…G_*.tex` | Appendices A–G (`chapters/appendices.tex` lists them) |
| `figures/` | real Stata screenshots and exported graphs |
| `fonts/` | TeX Gyre Pagella and Pagella Math (text), EB Garamond (headings and display), TeX Gyre Heros (questionnaire boxes), DejaVu Sans Mono (code), with their licences |
| `reader-files/MyResearch/` | the files readers need, already in the book's folder layout |

## Before printing

* **ISBN:** replace the two rules in `front/titlepages.tex` (search for `ISBN`) with the numbers.
* **Blank pages:** chapters open on right-hand pages (`openright`); the blank left pages this creates carry no header, as is usual in print.
* **Colours:** all colours are defined once near the top of `preamble.tex`: the WGI navy and teal, and the Do-file Editor colours used for code. For a black-and-white print run, change them there.
* **Reader files:** `reader-files/` is not copied into this folder; it is unchanged in the original `DataStartsWithAQuestion` folder.

## The reader files

`reader-files/MyResearch/` is the main folder described in Chapter 3, ready to copy:

    MyResearch/
      Practice/        practice.do, clean_minisurvey.do, minisurvey_team1.csv, minisurvey_team2.csv
      RawData/HIES-2022/   (empty: readers put the HIES 2022 files from BBS here)
      STATA/Income/        HIES2022_INCOME.do
      STATA/Consumption/   HIES2022_CONSUMPTION.do
      STATA/Capstone/      HIES2022_SAVING.do

Every do-file starts with `cd "C:/MyResearch"`; that single line is all a reader changes. The HIES 2022 data are not included and must be obtained from the Bangladesh Bureau of Statistics. The Mini Household Survey is invented practice data.
