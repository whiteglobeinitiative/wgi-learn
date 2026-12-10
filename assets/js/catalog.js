/* WGI Learn — catalogue of shelves and books.
   To add a book: build it with tools/build_book.py, then add an entry below. */
window.WGI_CATALOG = {
  shelves: [
    "Microeconomics",
    "Macroeconomics",
    "Public Economics",
    "Mathematics for Economics",
    "Statistics & Econometrics",
    "Skills: Programming & Tools"
  ],
  books: [
    {
      slug: "public-finance",
      title: "Public Finance",
      subtitle: "Theory and Policy",
      author: "Biplob Kumar Nandi and Gazi Quamrul Hasan",
      shelf: "Public Economics",
      color: "#0B5CAD",
      href: "books/public-finance/index.html",
      chapters: ["preface","ch-01","ch-02","ch-03","ch-04","ch-05","ch-06","ch-07","ch-08","ch-09","ch-10","ch-11","ch-12","ch-13","ch-14","appendix-a","further-reading"],
      interactive: true,
      blurb: "Tax incidence and efficiency, optimal taxation, taxes on work, saving and investment, the tax system, deficits and debt dynamics."
    },
    {
      slug: "eco477-macro",
      title: "Intermediate Macroeconomics II",
      subtitle: "Growth, Generations, Consumption and RBC",
      author: "Biplob Kumar Nandi",
      shelf: "Macroeconomics",
      color: "#2E5E4E",
      href: "books/eco477-macro/ECO477-Intermediate-Macroeconomics-II.pdf",
      pdfOnly: true,
      blurb: "Solow, OLG, consumption–saving and real business cycle models. PDF edition; interactive edition coming soon."
    }
  ]
};
