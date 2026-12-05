/* WGI Learn — lightweight SVG plotting library for economics diagrams.
   No dependencies (uses KaTeX, if loaded, for labels). Colours follow the
   site theme, so graphs switch automatically between light and dark mode.

   const c = WGIPlot.chart(el, {xmin:0,xmax:10,ymin:0,ymax:10,xlabel:"Q",ylabel:"P"});
   c.fn(x => 10 - x, {cls:"c-blue"});  c.dot(5,5);  c.label(5,5,"E",{pos:"ne"});
*/
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function tex(node, s, plain) {
    if (plain || !window.katex) { node.textContent = s; return; }
    try { window.katex.render(s, node, { throwOnError: false }); } catch (e) { node.textContent = s; }
  }
  function fmt(v, d) {
    if (d === undefined) d = 2;
    var s = Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
    return s;
  }

  function chart(parent, o) {
    o = Object.assign({ w: 520, h: 380, xmin: 0, xmax: 10, ymin: 0, ymax: 10, ml: 46, mr: 26, mt: 18, mb: 38 }, o || {});
    var box = document.createElement("div");
    box.className = "plot-box" + (o.small ? " small" : "");
    if (o.title) { var t = document.createElement("div"); t.className = "plot-title"; tex(t, o.title, !o.titleTex); box.appendChild(t); }
    var holder = document.createElement("div"); holder.style.position = "relative"; box.appendChild(holder);
    var svg = el("svg", { viewBox: "0 0 " + o.w + " " + o.h, class: "plot-svg", role: "img", "aria-label": o.aria || o.title || "graph" }, holder);
    var defs = el("defs", {}, svg);
    var mk = el("marker", { id: "ah" + Math.random().toString(36).slice(2), viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs);
    el("path", { d: "M0,0 L10,5 L0,10 z", class: "arrowhead" }, mk);
    var mkid = mk.getAttribute("id");
    var base = el("g", {}, svg), layer = el("g", {}, svg);
    var labels = document.createElement("div"); holder.appendChild(labels);
    var dynLabels = document.createElement("div"); holder.appendChild(dynLabels);
    parent.appendChild(box);

    var X0 = o.ml, X1 = o.w - o.mr, Y0 = o.h - o.mb, Y1 = o.mt;
    function sx(x) { return X0 + (x - o.xmin) / (o.xmax - o.xmin) * (X1 - X0); }
    function sy(y) { return Y0 - (y - o.ymin) / (o.ymax - o.ymin) * (Y0 - Y1); }

    // axes
    var axMk = el("marker", { id: mkid + "x", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 8, markerHeight: 8, orient: "auto" }, defs);
    el("path", { d: "M0,1 L10,5 L0,9 z", fill: "var(--plot-axis)" }, axMk);
    var oy = sy(Math.max(o.ymin, Math.min(o.ymax, 0))), ox = sx(Math.max(o.xmin, Math.min(o.xmax, 0)));
    if (o.gridX) o.gridX.forEach(function (x) { el("line", { x1: sx(x), x2: sx(x), y1: Y0, y2: Y1, class: "grid" }, base); });
    if (o.gridY) o.gridY.forEach(function (y) { el("line", { x1: X0, x2: X1, y1: sy(y), y2: sy(y), class: "grid" }, base); });
    el("line", { x1: X0, y1: oy, x2: X1 + 10, y2: oy, class: "axis", "marker-end": "url(#" + mkid + "x)" }, base);
    el("line", { x1: ox, y1: Y0, x2: ox, y2: Y1 - 10, class: "axis", "marker-end": "url(#" + mkid + "x)" }, base);

    function place(container, x, y, s, opt) {
      opt = opt || {};
      var d = document.createElement("div");
      d.className = "plot-label " + (opt.cls || "") + (opt.small ? " small" : "");
      var px = (typeof x === "number" ? sx(x) : x.px) + (opt.dx || 0), py = (typeof y === "number" ? sy(y) : y.py) + (opt.dy || 0);
      var off = { n: [0, -16], s: [0, 16], e: [16, 0], w: [-16, 0], ne: [15, -14], nw: [-15, -14], se: [15, 14], sw: [-15, 14], c: [0, 0] }[opt.pos || "c"];
      px += off[0]; py += off[1];
      d.style.left = (100 * px / o.w) + "%"; d.style.top = (100 * py / o.h) + "%";
      var tf = "translate(-50%,-50%)";
      if (opt.anchor === "left") tf = "translate(0,-50%)";
      if (opt.anchor === "right") tf = "translate(-100%,-50%)";
      d.style.transform = tf;
      if (opt.color) d.style.color = opt.color;
      if (opt.cls && /^c-/.test(opt.cls)) d.style.color = "var(--c)";
      tex(d, s, opt.plain);
      container.appendChild(d);
      return d;
    }
    // axis titles & ticks (static)
    if (o.xlabel) place(labels, { px: X1 + 4 }, { py: oy + 22 }, o.xlabel, { anchor: "right", plain: o.plainLabels });
    if (o.ylabel) place(labels, { px: ox + 8 }, { py: Y1 - 6 }, o.ylabel, { anchor: "left", plain: o.plainLabels });
    if (o.xticks) o.xticks.forEach(function (v) {
      el("line", { x1: sx(v), x2: sx(v), y1: oy, y2: oy + 4, class: "axis" }, base);
      var t = el("text", { x: sx(v), y: oy + 16, "text-anchor": "middle", class: "tick" }, base); t.textContent = o.xtickFmt ? o.xtickFmt(v) : v;
    });
    if (o.yticks) o.yticks.forEach(function (v) {
      el("line", { x1: ox - 4, x2: ox, y1: sy(v), y2: sy(v), class: "axis" }, base);
      var t = el("text", { x: ox - 7, y: sy(v) + 4, "text-anchor": "end", class: "tick" }, base); t.textContent = o.ytickFmt ? o.ytickFmt(v) : v;
    });

    var api = {
      opts: o, sx: sx, sy: sy, svg: svg,
      clear: function () { layer.innerHTML = ""; dynLabels.innerHTML = ""; return api; },
      fn: function (f, opt) {
        opt = opt || {};
        var a = opt.domain ? opt.domain[0] : o.xmin, b = opt.domain ? opt.domain[1] : o.xmax, n = opt.samples || 160;
        var d = "", pen = false;
        for (var i = 0; i <= n; i++) {
          var x = a + (b - a) * i / n, y = f(x);
          if (!isFinite(y) || y > o.ymax + (o.ymax - o.ymin) * 0.02 || y < o.ymin - (o.ymax - o.ymin) * 0.02) { pen = false; continue; }
          d += (pen ? "L" : "M") + sx(x).toFixed(2) + "," + sy(y).toFixed(2); pen = true;
        }
        return el("path", { d: d, class: "curve " + (opt.cls || "c-blue") + (opt.dash ? " dash" : "") + (opt.dot ? " dot" : "") + (opt.thin ? " thin" : "") }, opt.static ? base : layer);
      },
      polyline: function (pts, opt) {
        opt = opt || {};
        var d = "", pen = false;
        pts.forEach(function (p) {
          var ok = isFinite(p[0]) && isFinite(p[1]) && p[0] >= o.xmin - 1e-9 && p[0] <= o.xmax + 1e-9 && p[1] >= o.ymin - 1e-9 && p[1] <= o.ymax + 1e-9;
          if (!ok) { pen = false; return; }
          d += (pen ? "L" : "M") + sx(p[0]).toFixed(2) + "," + sy(p[1]).toFixed(2); pen = true;
        });
        return el("path", { d: d, class: "curve " + (opt.cls || "c-blue") + (opt.dash ? " dash" : "") + (opt.thin ? " thin" : "") }, opt.static ? base : layer);
      },
      seg: function (x1, y1, x2, y2, opt) {
        opt = opt || {};
        return el("line", { x1: sx(x1), y1: sy(y1), x2: sx(x2), y2: sy(y2), class: "curve " + (opt.cls || "c-blue") + (opt.dash ? " dash" : "") + (opt.dot ? " dot" : "") + (opt.thin ? " thin" : "") }, opt.static ? base : layer);
      },
      vline: function (x, opt) { return api.seg(x, Math.max(o.ymin, 0), x, o.ymax * 0.97, opt); },
      hline: function (y, opt) { return api.seg(Math.max(o.xmin, 0), y, o.xmax * 0.97, y, opt); },
      guide: function (x, y, opt) {
        opt = opt || {};
        var g = el("path", { d: (opt.noY ? "" : "M" + sx(x) + "," + sy(y) + "L" + sx(x) + "," + sy(Math.max(o.ymin, 0))) +
          (opt.noX ? "" : "M" + sx(x) + "," + sy(y) + "L" + sx(Math.max(o.xmin, 0)) + "," + sy(y)), class: "guide" }, layer);
        if (opt.xl) place(dynLabels, x, { py: sy(Math.max(o.ymin, 0)) + 15 }, opt.xl, { small: true });
        if (opt.yl) place(dynLabels, { px: sx(Math.max(o.xmin, 0)) - 8 }, y, opt.yl, { anchor: "right", small: true });
        return g;
      },
      poly: function (pts, opt) {
        opt = opt || {};
        return el("polygon", { points: pts.map(function (p) { return sx(p[0]).toFixed(2) + "," + sy(p[1]).toFixed(2); }).join(" "), class: "area " + (opt.cls || "c-blue") + (opt.strong ? " strong" : "") }, opt.static ? base : layer);
      },
      areaUnder: function (f, g, a, b, opt) {
        var pts = [], n = 60, i;
        for (i = 0; i <= n; i++) { var x = a + (b - a) * i / n; pts.push([x, f(x)]); }
        for (i = n; i >= 0; i--) { var x2 = a + (b - a) * i / n; pts.push([x2, g(x2)]); }
        return api.poly(pts, opt);
      },
      dot: function (x, y, opt) { opt = opt || {}; return el("circle", { cx: sx(x), cy: sy(y), r: opt.r || 4.5, class: "pt " + (opt.cls || "c-ink") }, opt.static ? base : layer); },
      arrow: function (x1, y1, x2, y2, opt) {
        opt = opt || {};
        return el("line", { x1: sx(x1), y1: sy(y1), x2: sx(x2), y2: sy(y2), class: "arrow " + (opt.cls || "c-grey"), "marker-end": "url(#" + mkid + ")" }, opt.static ? base : layer);
      },
      label: function (x, y, s, opt) { opt = opt || {}; return place(opt.static ? labels : dynLabels, x, y, s, opt); },
      xlab: function (x, s, opt) { opt = Object.assign({ small: true }, opt || {}); return place(opt.static ? labels : dynLabels, x, { py: sy(Math.max(o.ymin, 0)) + 15 }, s, opt); },
      ylab: function (y, s, opt) { opt = Object.assign({ small: true, anchor: "right" }, opt || {}); return place(opt.static ? labels : dynLabels, { px: sx(Math.max(o.xmin, 0)) - 8 }, y, s, opt); }
    };
    return api;
  }

  function row(parent) { var r = document.createElement("div"); r.className = "plot-row"; parent.appendChild(r); return r; }

  function controls(parent, defs, onChange) {
    var wrap = document.createElement("div"); wrap.className = "controls";
    var vals = {};
    defs.forEach(function (d) {
      vals[d.id] = d.value;
      var c = document.createElement("div"); c.className = "ctl";
      var lab = document.createElement("label");
      var name = document.createElement("span"); tex(name, d.label, d.plain);
      var out = document.createElement("b");
      lab.appendChild(name); lab.appendChild(out);
      var inp = document.createElement("input");
      inp.type = "range"; inp.min = d.min; inp.max = d.max; inp.step = d.step || (d.max - d.min) / 100; inp.value = d.value;
      inp.setAttribute("aria-label", d.aria || d.label);
      var show = function () { out.textContent = d.fmt ? d.fmt(vals[d.id]) : fmt(vals[d.id], d.dec === undefined ? 2 : d.dec); };
      inp.addEventListener("input", function () { vals[d.id] = parseFloat(inp.value); show(); onChange(vals); });
      d._set = function (v) { inp.value = v; vals[d.id] = v; show(); };
      show();
      c.appendChild(lab); c.appendChild(inp); wrap.appendChild(c);
    });
    parent.appendChild(wrap);
    return {
      values: vals,
      set: function (obj) { defs.forEach(function (d) { if (obj[d.id] !== undefined) d._set(obj[d.id]); }); onChange(vals); }
    };
  }

  function presets(parent, list, apply) {
    var w = document.createElement("div"); w.className = "presets";
    list.forEach(function (p) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = p.label;
      b.addEventListener("click", function () { apply(p.values); });
      w.appendChild(b);
    });
    parent.appendChild(w);
    return w;
  }

  function readout(parent) {
    var w = document.createElement("div"); w.className = "readout"; parent.appendChild(w);
    return function (items) {
      w.innerHTML = "";
      items.forEach(function (it) {
        var s = document.createElement("div"); s.className = "stat " + (it.cls || "");
        var k = document.createElement("div"); k.className = "k"; tex(k, it.k, !it.tex);
        var v = document.createElement("div"); v.className = "v"; v.textContent = it.v;
        s.appendChild(k); s.appendChild(v); w.appendChild(s);
      });
    };
  }

  function verdict(parent) {
    var v = document.createElement("div"); v.className = "verdict"; parent.appendChild(v);
    return function (html, kind) {
      v.className = "verdict " + (kind || "");
      v.innerHTML = html;
      if (window.WGI && window.WGI.renderMath) window.WGI.renderMath(v);
    };
  }

  window.WGIPlot = { chart: chart, row: row, controls: controls, presets: presets, readout: readout, verdict: verdict, fmt: fmt, tex: tex };
})();
