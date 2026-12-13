/* WGI Learn — site behaviour (theme, text size, search, progress, shelves, reader). */
(function () {
  "use strict";
  var doc = document.documentElement;
  var ROOT = (function () {
    var s = document.querySelector('script[src*="wgi.js"]');
    return s ? s.getAttribute("src").replace(/assets\/js\/wgi\.js.*$/, "") : "";
  })();

  /* ---------- storage helpers ---------- */
  function load(key, def) { try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : def; } catch (e) { return def; } }
  function save(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }
  function progress() { return load("wgi-progress", {}); }
  function bookProgress(slug) { var p = progress(); return p[slug] || { done: [], visited: [], last: null }; }
  function setBookProgress(slug, bp) { var p = progress(); p[slug] = bp; save("wgi-progress", p); }

  /* ---------- top bar tools ---------- */
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-act]");
    if (!b) return;
    var act = b.getAttribute("data-act");
    if (act === "theme") {
      var t = doc.dataset.theme === "dark" ? "light" : "dark";
      doc.dataset.theme = t; try { localStorage.setItem("wgi-theme", t); } catch (x) {}
      document.dispatchEvent(new CustomEvent("wgi-theme"));
    } else if (act === "font+" || act === "font-") {
      var cur = parseFloat(getComputedStyle(doc).getPropertyValue("--reader-scale")) || 1;
      cur = Math.min(1.35, Math.max(0.8, cur + (act === "font+" ? 0.07 : -0.07)));
      doc.style.setProperty("--reader-scale", cur.toFixed(2));
      try { localStorage.setItem("wgi-font", cur.toFixed(2)); } catch (x) {}
    } else if (act === "menu") {
      var sb = document.querySelector(".sidebar");
      if (sb) sb.classList.toggle("open"); else document.body.classList.toggle("body-nav-open");
    } else if (act === "complete") {
      var slug = document.body.dataset.book, page = document.body.dataset.page;
      var bp = bookProgress(slug);
      var i = bp.done.indexOf(page);
      if (i >= 0) bp.done.splice(i, 1); else bp.done.push(page);
      setBookProgress(slug, bp); markComplete();
    }
  });

  /* highlight current top-nav item */
  (function () {
    var here = location.pathname.split("/").pop() || "index.html";
    document.querySelectorAll(".topnav a").forEach(function (a) {
      var h = a.getAttribute("href").split("/").pop();
      if (h === here && !document.body.classList.contains("reader") && !document.body.classList.contains("landing")) a.classList.add("active");
      if ((document.body.classList.contains("reader") || document.body.classList.contains("landing")) && h === "bookshelf.html") a.classList.add("active");
    });
  })();

  /* ---------- search ---------- */
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function setupSearch(input) {
    var slug = input.getAttribute("data-search");
    var box = input.parentElement.querySelector(".search-results");
    var data = (window.WGI_SEARCH || {})[slug] || [];
    var prefix = document.body.classList.contains("reader") || document.body.classList.contains("landing") ? "" : "books/" + slug + "/";
    input.addEventListener("input", function () {
      var q = input.value.trim().toLowerCase();
      if (q.length < 2) { box.classList.remove("show"); box.innerHTML = ""; return; }
      var terms = q.split(/\s+/).filter(function (t) { return t.length > 1; });
      var hits = [];
      data.forEach(function (d) {
        var low = d.t.toLowerCase(), score = 0, first = -1;
        for (var i = 0; i < terms.length; i++) {
          var k = low.indexOf(terms[i]);
          if (k < 0 && d.s.toLowerCase().indexOf(terms[i]) < 0) return;
          if (k >= 0 && (first < 0 || k < first)) first = k;
          score += (d.s.toLowerCase().indexOf(terms[i]) >= 0 ? 5 : 0) + (low.split(terms[i]).length - 1);
        }
        hits.push({ d: d, score: score, at: Math.max(0, first) });
      });
      hits.sort(function (a, b) { return b.score - a.score; });
      if (!hits.length) { box.innerHTML = '<div class="sr-none">No results for “' + esc(q) + '”.</div>'; box.classList.add("show"); return; }
      box.innerHTML = hits.slice(0, 12).map(function (h) {
        var t = h.d.t, s = Math.max(0, h.at - 60), snip = (s > 0 ? "…" : "") + t.substr(s, 170) + "…";
        snip = esc(snip);
        terms.forEach(function (term) { snip = snip.replace(new RegExp("(" + term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi"), "<mark>$1</mark>"); });
        return '<a href="' + prefix + h.d.p + (h.d.id ? "#" + h.d.id : "") + '"><div class="sr-where">' + esc(h.d.c) + " · " + esc(h.d.s) + '</div><div class="sr-text">' + snip + "</div></a>";
      }).join("");
      box.classList.add("show");
    });
    document.addEventListener("click", function (e) { if (!input.parentElement.contains(e.target)) box.classList.remove("show"); });
    input.addEventListener("keydown", function (e) { if (e.key === "Escape") { box.classList.remove("show"); input.blur(); } });
  }

  /* ---------- covers & shelves ---------- */
  function coverHTML(b, extra) {
    return '<div class="cover ' + (extra || "") + '" style="--cover:' + b.color + '">' +
      (b.pdfOnly ? '<span class="cover-badge">PDF</span>' : (b.interactive ? '<span class="cover-badge">INTERACTIVE</span>' : "")) +
      '<div class="cover-band"></div><div class="cover-title' + (Math.max.apply(null, b.title.split(" ").map(function (w) { return w.length; })) > 10 ? " long" : "") + '">' + esc(b.title) + '</div><div class="cover-sub">' + esc(b.subtitle || "") +
      '</div><div class="cover-author">' + esc(b.author || "") + '</div><div class="cover-pub">WGI LEARN</div></div>';
  }
  function bookPct(b) {
    if (!b.chapters) return 0;
    var bp = bookProgress(b.slug);
    return Math.round(100 * bp.done.filter(function (p) { return b.chapters.indexOf(p) >= 0; }).length / b.chapters.length);
  }
  function renderShelves(el, opts) {
    var cat = window.WGI_CATALOG; if (!cat) return;
    var shelves = cat.shelves.slice();
    var html = "";
    if (opts.filter) {
      html += '<div class="shelf-filter"><button class="on" data-shelf="*">All shelves</button>' +
        shelves.map(function (s) { return '<button data-shelf="' + esc(s) + '">' + esc(s) + "</button>"; }).join("") + "</div>";
    }
    shelves.forEach(function (s) {
      var books = cat.books.filter(function (b) { return b.shelf === s; });
      if (opts.onlyFilled && !books.length) return;
      html += '<section class="shelf" data-shelf="' + esc(s) + '"><div class="shelf-head"><h3>' + esc(s) + '</h3><span class="count">' +
        (books.length ? books.length + (books.length > 1 ? " books" : " book") : "coming soon") + '</span></div><div class="shelf-row">';
      books.forEach(function (b) {
        var pct = bookPct(b);
        html += '<div class="book-slot"><a href="' + ROOT + b.href + '" title="' + esc(b.blurb || "") + '"' + (b.pdfOnly ? " target=\"_blank\" rel=\"noopener\"" : "") + ">" + coverHTML(b) + "</a>" +
          '<div class="book-meta"><b>' + esc(b.title) + "</b><span>" + (b.pdfOnly ? "PDF edition" : (pct ? pct + "% complete" : "Interactive web book")) + "</span></div></div>";
      });
      if (!books.length) html += '<div class="book-slot"><div class="empty-slot">New books for this shelf are being written</div></div>';
      html += "</div></section>";
    });
    el.innerHTML = html;
    el.querySelectorAll(".shelf-filter button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        el.querySelectorAll(".shelf-filter button").forEach(function (x) { x.classList.remove("on"); });
        btn.classList.add("on");
        var s = btn.getAttribute("data-shelf");
        el.querySelectorAll("section.shelf").forEach(function (sec) { sec.style.display = s === "*" || sec.getAttribute("data-shelf") === s ? "" : "none"; });
      });
    });
  }
  function renderHeroCovers(el) {
    var cat = window.WGI_CATALOG; if (!cat) return;
    var demo = cat.books.slice(0, 2).concat([{ title: "Econometrics", subtitle: "Coming soon", author: "WGI Team", color: "#C8962E" }]);
    el.innerHTML = demo.map(function (b) { return coverHTML(b); }).join("");
  }
  function renderMyLearning(el) {
    var cat = window.WGI_CATALOG; if (!cat) return;
    var p = progress(), cards = "";
    cat.books.forEach(function (b) {
      if (!b.chapters) return;
      var bp = p[b.slug]; if (!bp || (!bp.visited.length && !bp.done.length)) return;
      var pct = bookPct(b);
      var last = bp.last ? ROOT + "books/" + b.slug + "/" + bp.last + ".html" : ROOT + b.href;
      cards += '<div class="learn-card">' + coverHTML(b) + '<div><h3>' + esc(b.title) + '</h3><div class="meta">' + bp.done.length + " of " + b.chapters.length +
        ' sections completed</div><div class="progress-bar"><span style="width:' + pct + '%"></span></div>' +
        '<a class="btn btn-primary" style="margin-top:8px;padding:8px 14px;font-size:14px" href="' + last + '">Continue reading</a></div></div>';
    });
    el.innerHTML = cards || '<div class="empty-state"><h3>Your learning journey starts here</h3><p>Open any book from the bookshelf. Chapters you read and mark as complete will appear here, so you can always continue where you left off.</p><a class="btn btn-primary" href="' + ROOT + 'bookshelf.html">Go to the bookshelf</a></div>';
  }

  /* ---------- reader ---------- */
  function markComplete() {
    var slug = document.body.dataset.book, page = document.body.dataset.page;
    var bp = bookProgress(slug);
    var btn = document.querySelector(".btn-complete");
    if (btn) {
      var done = bp.done.indexOf(page) >= 0;
      btn.classList.toggle("done", done);
      btn.textContent = done ? "✓ Completed — click to undo" : "Mark this chapter as complete";
    }
    document.querySelectorAll(".toc-side a[data-page]").forEach(function (a) {
      a.classList.toggle("done", bp.done.indexOf(a.getAttribute("data-page")) >= 0);
    });
  }
  function setupReader() {
    var slug = document.body.dataset.book, page = document.body.dataset.page;
    var bp = bookProgress(slug);
    bp.last = page; bp.at = Date.now(); if (bp.visited.indexOf(page) < 0) bp.visited.push(page);
    setBookProgress(slug, bp);
    document.querySelectorAll(".toc-side a[data-page]").forEach(function (a) {
      if (a.getAttribute("data-page") === page) { a.classList.add("current"); setTimeout(function () { a.scrollIntoView({ block: "center" }); }, 50); }
    });
    markComplete();
    // on this page
    var list = document.querySelector(".otp-list");
    var heads = Array.prototype.slice.call(document.querySelectorAll(".chapter h2[id], .chapter h3[id]"));
    if (list) {
      list.innerHTML = heads.map(function (h) {
        var txt = h.textContent.replace(/^\s*[\d.]+\s*/, "");
        return '<li><a class="' + (h.tagName === "H3" ? "l3" : "l2") + '" href="#' + h.id + '">' + esc(txt) + "</a></li>";
      }).join("");
      var links = list.querySelectorAll("a");
      var spy = function () {
        var y = window.scrollY + 110, cur = 0;
        heads.forEach(function (h, i) { if (h.offsetTop <= y) cur = i; });
        links.forEach(function (l, i) { l.classList.toggle("active", i === cur); });
      };
      window.addEventListener("scroll", spy, { passive: true }); spy();
    }
    // reading progress strip
    var bar = document.createElement("div"); bar.className = "read-progress"; document.body.appendChild(bar);
    window.addEventListener("scroll", function () {
      var h = document.documentElement.scrollHeight - innerHeight;
      bar.style.width = (h > 0 ? 100 * scrollY / h : 0) + "%";
    }, { passive: true });
    // close sidebar after navigation on mobile
    document.querySelectorAll(".sidebar a").forEach(function (a) { a.addEventListener("click", function () { document.querySelector(".sidebar").classList.remove("open"); }); });
  }
  function setupLanding() {
    var slug = document.body.dataset.book;
    var bp = bookProgress(slug);
    var items = document.querySelectorAll(".toc-ch");
    var n = 0;
    items.forEach(function (li) { if (bp.done.indexOf(li.dataset.page) >= 0) { li.classList.add("done"); n++; } });
    var pct = items.length ? Math.round(100 * n / items.length) : 0;
    var bar = document.querySelector(".progress-bar span"), txt = document.querySelector(".progress-text");
    if (bar) bar.style.width = pct + "%";
    if (txt) txt.textContent = n ? n + " of " + items.length + " completed" : "Not started yet";
    var cont = document.querySelector("[data-continue]");
    if (cont && bp.last) { cont.href = bp.last + ".html"; cont.textContent = "Continue reading"; }
  }

  /* ---------- maths & widgets ---------- */
  function renderMath(root) {
    if (window.renderMathInElement) {
      renderMathInElement(root || document.body, {
        delimiters: [{ left: "\\[", right: "\\]", display: true }, { left: "\\(", right: "\\)", display: false }, { left: "$", right: "$", display: false }],
        macros: { "\\E": "\\mathbb{E}", "\\dd": "\\,\\mathrm{d}" },
        throwOnError: false, ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code", "input"]
      });
    }
  }
  window.WGI = { renderMath: renderMath, root: ROOT };
  function initWidgets() {
    document.querySelectorAll(".widget[data-widget]").forEach(function (el) {
      var name = el.getAttribute("data-widget");
      var fn = (window.WGI_WIDGETS || {})[name];
      if (fn) { try { fn(el); } catch (err) { el.innerHTML = '<div class="err">This figure could not be drawn (' + esc(String(err.message || err)) + ").</div>"; console.error(err); } }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("input[data-search]").forEach(setupSearch);
    var sh = document.getElementById("shelves"); if (sh) renderShelves(sh, { filter: sh.dataset.filter === "1", onlyFilled: sh.dataset.filled === "1" });
    var hc = document.getElementById("hero-covers"); if (hc) renderHeroCovers(hc);
    var ml = document.getElementById("my-learning"); if (ml) renderMyLearning(ml);
    if (document.body.classList.contains("reader")) setupReader();
    if (document.body.classList.contains("landing")) setupLanding();
    initWidgets();
    renderMath(document.body);
  });
})();
