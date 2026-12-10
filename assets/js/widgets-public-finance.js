/* WGI Learn — interactive figures and calculators for "Public Finance: Theory and Policy".
   Each entry draws into a <div class="widget" data-widget="name">. */
(function () {
  "use strict";
  var P = window.WGIPlot, f2 = function (v) { return P.fmt(v, 2); }, f1 = function (v) { return P.fmt(v, 1); }, f0 = function (v) { return P.fmt(v, 0); };
  var pct = function (v, d) { return P.fmt(v * 100, d === undefined ? 1 : d) + "%"; };
  var taka = function (v) { return "Tk " + Math.round(v).toLocaleString("en-US"); };
  var W = window.WGI_WIDGETS = window.WGI_WIDGETS || {};
  function div(parent, cls, html) { var d = document.createElement("div"); if (cls) d.className = cls; if (html) d.innerHTML = html; parent.appendChild(d); return d; }
  function badge(el) { div(el, "fig-badge", "Interactive"); }

  /* ================= Chapter 1 ================= */
  W["intro-redistribution"] = function (el) {
    el.innerHTML =
      '<div class="flow"><div class="flow-label">Indirect method</div><div class="flow-node">Rich</div><div class="flow-arrow">taxes</div>' +
      '<div class="flow-node gov">Government</div><div class="flow-arrow">expenditure</div><div class="flow-node">Poor</div></div>' +
      '<div class="flow"><div class="flow-label">Direct method</div><div class="flow-node gov">Government</div><div class="flow-arrow">direct transfers</div><div class="flow-node">Poor</div></div>';
  };

  W["intro-monopoly"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 11, ymin: 0, ymax: 11, xlabel: "Q", ylabel: "P" });
    var out = P.readout(el);
    var draw = function (v) {
      var a = 10, b = 0.7, m = 0.5, k = v.c;
      var Qc = (a - k) / (b + m), Pc = a - b * Qc, Qm = (a - k) / (2 * b + m), Pm = a - b * Qm, MCm = k + m * Qm;
      var dwl = 0.5 * (Pm - MCm) * (Qc - Qm);
      c.clear();
      c.poly([[Qm, Pm], [Qc, Pc], [Qm, MCm]], { cls: "c-red", strong: true });
      c.fn(function (q) { return a - b * q; }, { cls: "c-blue", domain: [0, 10] });
      c.fn(function (q) { return a - 2 * b * q; }, { cls: "c-green", thin: true, domain: [0, a / (2 * b)] });
      c.fn(function (q) { return k + m * q; }, { cls: "c-gold", domain: [0, 10] });
      c.guide(Qm, Pm, { xl: "Q_M", yl: "P_M" }); c.guide(Qc, Pc, { xl: "Q_C", yl: "P_C" }); c.guide(Qm, MCm, { noX: true });
      c.dot(Qc, Pc); c.dot(Qm, Pm); c.dot(Qm, MCm);
      c.label(Qc, Pc, "E_1", { pos: "ne" }); c.label(Qm, Pm, "D", { pos: "ne" }); c.label(Qm, MCm, "E_2", { pos: "se" });
      c.label(10, a - b * 10, "D=MU", { pos: "e", anchor: "left", cls: "c-blue" });
      c.label(10, k + m * 10, "MC", { pos: "e", anchor: "left", cls: "c-gold" });
      c.label(a / (2 * b) - 0.3, 0.6, "MR", { cls: "c-green" });
      c.label((Qm * 2 + Qc) / 3, (Pm + Pc + MCm) / 3, "DWL", { small: true });
      out([{ k: "Monopoly price (P_M)", v: f2(Pm), cls: "gold" }, { k: "Competitive price (P_C)", v: f2(Pc), cls: "blue" },
        { k: "Output lost", v: f2(Qc - Qm) }, { k: "Deadweight loss", v: f2(dwl), cls: "red" }]);
    };
    P.controls(el, [{ id: "c", label: "\\text{MC intercept}", min: 0.5, max: 6, step: 0.1, value: 1.5, dec: 1 }], draw);
    draw({ c: 1.5 });
  };

  /* ================= Chapter 2 ================= */
  W["inc-cases"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 10, ymin: 0, ymax: 10, xlabel: "Q", ylabel: "P" });
    var bar = div(el, "sharebar", '<div class="cons"></div><div class="prod"></div>');
    var out = P.readout(el);
    var draw = function (v) {
      var eD = v.ed <= -9.95 ? -1e6 : v.ed, eS = v.es, t = v.t;
      var dPc = eS * t / (eS - eD);          // rise in consumer price
      var Pc = 5 + dPc, Pp = Pc - t;
      var Q1 = 5 + eS * (Pp - 5);
      c.clear();
      var dem = [], s0 = [], s1 = [];
      for (var i = 0; i <= 200; i++) {
        var p = 10 * i / 200;
        dem.push([5 + eD * (p - 5), p]); s0.push([5 + eS * (p - 5), p]); s1.push([5 + eS * (p - t - 5), p]);
      }
      if (eD < -1e5) c.seg(0, 5, 9.6, 5, { cls: "c-blue" }); else c.polyline(dem, { cls: "c-blue" });
      c.polyline(s0, { cls: "c-gold" }); c.polyline(s1, { cls: "c-gold", dash: true });
      if (t > 0.01 && Q1 > 0) {
        c.poly([[0, 5], [Q1, 5], [Q1, Pc], [0, Pc]], { cls: "c-blue" });
        c.poly([[0, Pp], [Q1, Pp], [Q1, 5], [0, 5]], { cls: "c-gold" });
      }
      c.guide(5, 5, { xl: "Q_0", yl: "P_0" });
      if (Q1 > 0) { c.guide(Q1, Pc, { yl: "P_c" }); c.guide(Q1, Pp, { yl: "P_p" }); c.dot(Q1, Pc, { cls: "c-red" }); c.label(Q1, Pc, "E_1", { pos: "nw" }); }
      c.dot(5, 5); c.label(5, 5, "E_0", { pos: "se" });
      var lab = function (pts, s, cls) {
        var pt = null; pts.forEach(function (q) { if (q[0] >= 0 && q[0] <= 9.6 && q[1] <= 9.6 && q[1] >= 0.3) pt = q; });
        if (pt) c.label(pt[0], pt[1], s, { pos: "e", anchor: "left", cls: cls });
      };
      if (eD < -1e5) c.label(9.6, 5, "D", { pos: "e", anchor: "left", cls: "c-blue" }); else lab(dem.slice().reverse(), "D", "c-blue");
      lab(s0, "S_0", "c-gold"); lab(s1, "S_1", "c-gold");
      var cs = t > 0 ? dPc / t : 0.5;
      bar.children[0].style.flexBasis = (100 * cs) + "%"; bar.children[0].textContent = cs > 0.08 ? "Consumers " + Math.round(100 * cs) + "%" : "";
      bar.children[1].style.flexBasis = (100 * (1 - cs)) + "%"; bar.children[1].textContent = 1 - cs > 0.08 ? "Producers " + Math.round(100 * (1 - cs)) + "%" : "";
      out([{ k: "Change in consumers' price", v: "+" + f2(dPc), cls: "blue" }, { k: "Change in producers' price", v: f2(Pp - 5), cls: "gold" },
        { k: "New quantity", v: f2(Math.max(Q1, 0)) }, { k: "Tax revenue", v: f2(t * Math.max(Q1, 0)), cls: "green" }]);
    };
    var defs = [
      { id: "ed", label: "\\varepsilon_D", min: -10, max: 0, step: 0.05, value: -1, fmt: function (x) { return x <= -9.95 ? "−∞" : f2(x); } },
      { id: "es", label: "\\varepsilon_S", min: 0.1, max: 5, step: 0.05, value: 1 },
      { id: "t", label: "\\text{tax } t", min: 0, max: 4, step: 0.05, value: 2 }];
    var ctl = P.controls(el, defs, draw);
    P.presets(el, [
      { label: "Perfectly elastic demand", values: { ed: -10 } },
      { label: "Perfectly inelastic demand", values: { ed: 0 } },
      { label: "Inelastic demand, elastic supply", values: { ed: -0.4, es: 3 } },
      { label: "Elastic demand, inelastic supply", values: { ed: -3, es: 0.4 } }], ctl.set);
    draw(ctl.values);
  };

  W["inc-general"] = function (el) {
    var r = P.row(el);
    var a = P.chart(r, { xmin: 0, xmax: 150, ymin: 0, ymax: 22, xlabel: "Q_X", ylabel: "P_X", title: "Crude oil market", small: true });
    a.fn(function (q) { return 25 - 0.15 * q; }, { cls: "c-blue", domain: [0, 140] });
    a.fn(function (q) { return 0.1 * q; }, { cls: "c-gold", domain: [0, 140] });
    a.fn(function (q) { return 5 + 0.1 * q; }, { cls: "c-gold", dash: true, domain: [0, 140] });
    a.guide(100, 10, { xl: "100", yl: "10" }); a.guide(80, 13, { xl: "80", yl: "13" });
    a.dot(100, 10); a.dot(80, 13, { cls: "c-red" }); a.label(100, 10, "E_1", { pos: "se" }); a.label(80, 13, "E_2", { pos: "n" });
    a.label(140, 4, "D_1", { pos: "e", cls: "c-blue" }); a.label(140, 14, "S_1", { pos: "e", cls: "c-gold" }); a.label(140, 19, "S_2", { pos: "e", cls: "c-gold" });
    var b = P.chart(r, { xmin: 0, xmax: 150, ymin: 0, ymax: 22, xlabel: "Q_Z", ylabel: "P_Z", title: "RMG market", small: true });
    b.fn(function (q) { return 20 - 0.1 * q; }, { cls: "c-blue", domain: [0, 140] });
    b.fn(function (q) { return -4 + 0.2 * q; }, { cls: "c-gold", domain: [20, 120] });
    b.fn(function (q) { return 0.2 * q; }, { cls: "c-gold", dash: true, domain: [0, 105] });
    b.guide(80, 12, { xl: "80", yl: "12" }); b.guide(66.7, 13.33, { noX: true });
    b.dot(80, 12); b.dot(66.7, 13.33, { cls: "c-red" }); b.label(80, 12, "E_1", { pos: "se" }); b.label(66.7, 13.33, "E_2", { pos: "nw" });
    b.label(140, 6, "D_1", { pos: "e", cls: "c-blue" }); b.label(120, 20, "S_1", { pos: "e", cls: "c-gold" }); b.label(105, 21, "S_2", { pos: "w", cls: "c-gold" });
  };

  /* ================= Chapter 3 ================= */
  W["eff-dwl"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 170, ymin: 0, ymax: 26, xlabel: "Q", ylabel: "P", xticks: [50, 100, 150], yticks: [5, 10, 15, 20] });
    var out = P.readout(el);
    var draw = function (v) {
      var t = v.t, Q = (25 - t) / 0.25, Pc = 25 - 0.15 * Q, Pp = Pc - t;
      c.clear();
      c.poly([[0, 10], [Q, 10], [Q, Pc], [0, Pc]], { cls: "c-blue" });
      c.poly([[0, Pp], [Q, Pp], [Q, 10], [0, 10]], { cls: "c-gold" });
      c.poly([[Q, Pc], [100, 10], [Q, Pp]], { cls: "c-red", strong: true });
      c.fn(function (q) { return 25 - 0.15 * q; }, { cls: "c-blue", domain: [0, 160] });
      c.fn(function (q) { return 0.1 * q; }, { cls: "c-gold", domain: [0, 160] });
      c.fn(function (q) { return t + 0.1 * q; }, { cls: "c-gold", dash: true, domain: [0, 160] });
      c.guide(100, 10); c.guide(Q, Pc); c.guide(Q, Pp, { noX: false });
      c.dot(100, 10); c.dot(Q, Pc, { cls: "c-red" });
      c.label(100, 10, "E_1", { pos: "e", anchor: "left" }); c.label(Q, Pc, "E_2", { pos: "ne" });
      if (t > 1.5) { c.label(Q / 2, (Pc + 10) / 2, "\\text{consumer burden}", { small: true }); c.label(Q / 2, (Pp + 10) / 2, "\\text{producer burden}", { small: true }); }
      c.label(160, 1, "D", { pos: "e", cls: "c-blue" }); c.label(160, 16, "S_1", { pos: "e", cls: "c-gold" }); if (t > 0.5) c.label(160, t + 16, "S_2", { pos: "e", cls: "c-gold" });
      var dwl = 0.5 * t * (100 - Q);
      out([{ k: "Consumers pay", v: f2(Pc), cls: "blue" }, { k: "Producers receive", v: f2(Pp), cls: "gold" }, { k: "Quantity", v: f1(Q) },
        { k: "Revenue = Q × t", v: f1(Q * t), cls: "green" }, { k: "Deadweight loss", v: f1(dwl), cls: "red" }, { k: "DWL per taka of revenue", v: Q * t > 0 ? f2(dwl / (Q * t)) : "—" }]);
    };
    var ctl = P.controls(el, [{ id: "t", label: "\\text{tax per unit } t", min: 0, max: 20, step: 0.5, value: 5, dec: 1 }], draw);
    draw(ctl.values);
  };

  /* ================= Chapter 4 ================= */
  var SLABS = [[30000, 0], [10000, 0.10], [20000, 0.15], [30000, 0.20], [Infinity, 0.30]];
  function slabTax(y) {
    var rest = y, tax = 0, rows = [], lo = 0;
    SLABS.forEach(function (s) {
      var amt = Math.max(0, Math.min(rest, s[0])); rest -= amt;
      rows.push({ lo: lo, hi: s[0] === Infinity ? null : lo + s[0], rate: s[1], amt: amt, tax: amt * s[1] });
      tax += amt * s[1]; lo += s[0];
    });
    return { tax: tax, rows: rows };
  }
  function mtr(y) { var cum = 0; for (var i = 0; i < SLABS.length; i++) { cum += SLABS[i][0]; if (y < cum) return SLABS[i][1]; } return 0.3; }

  W["pit-calc"] = function (el) {
    var fields = [["basic", "Basic salary", 50000], ["hra", "House rent allowance", 20000], ["med", "Medical allowance", 5000],
      ["bonus", "Festival bonus", 30000], ["interest", "Interest income from bank", 10000], ["other", "Other sources", 5000]];
    var html = '<table class="calc-table"><thead><tr><th>Income source</th><th>Amount (Tk)</th></tr></thead><tbody>';
    fields.forEach(function (f) { html += '<tr><td>' + f[1] + '</td><td><input type="number" min="0" step="1000" data-k="' + f[0] + '" value="' + f[2] + '"></td></tr>'; });
    html += '<tr><td>Tax deducted at source</td><td><input type="number" min="0" step="500" data-k="source" value="1500"></td></tr></tbody></table>';
    var inp = div(el, "", html);
    var res = div(el, "");
    var out = P.readout(el);
    function calc() {
      var v = {}; inp.querySelectorAll("input").forEach(function (i) { v[i.dataset.k] = Math.max(0, parseFloat(i.value) || 0); });
      var gross = v.basic + v.hra + v.med + v.bonus + v.interest + v.other;
      var taxable = v.basic + Math.max(0, v.hra - 15000) + Math.max(0, v.med - 5000) + v.bonus + v.interest + v.other;
      var st = slabTax(taxable);
      var invest = Math.min(gross * 0.30, 100000), rebate = invest * 0.20;
      var net = Math.max(0, st.tax - rebate) - v.source, burden = Math.max(0, st.tax - rebate);
      var t = '<table class="calc-table"><thead><tr><th>Slab of taxable income</th><th>Rate</th><th>Income in slab</th><th>Tax</th></tr></thead><tbody>';
      st.rows.forEach(function (r) {
        t += "<tr><td>" + (r.hi === null ? "Above Tk " + r.lo.toLocaleString("en-US") : "Tk " + r.lo.toLocaleString("en-US") + " – " + r.hi.toLocaleString("en-US")) + "</td><td>" + (r.rate * 100) + "%</td><td>" + taka(r.amt) + "</td><td>" + taka(r.tax) + "</td></tr>";
      });
      t += '<tr class="total"><td>Gross tax liability</td><td></td><td>' + taka(taxable) + "</td><td>" + taka(st.tax) + "</td></tr></tbody></table>";
      res.innerHTML = t;
      out([{ k: "Gross income", v: taka(gross) }, { k: "Taxable income", v: taka(taxable), cls: "blue" }, { k: "Rebate (20% of allowable investment)", v: taka(rebate), cls: "green" },
        { k: net >= 0 ? "Net tax due" : "Refund due", v: taka(Math.abs(net)), cls: "red" }, { k: "Total tax burden", v: taka(burden), cls: "gold" },
        { k: "Average rate (on gross)", v: gross ? pct(burden / gross) : "—" }, { k: "Marginal rate", v: pct(mtr(taxable), 0) }]);
    }
    inp.addEventListener("input", calc); calc();
  };

  W["pit-structure"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 300, ymin: 0, ymax: 35, xlabel: "\\text{Taxable income (Tk '000)}", ylabel: "\\text{Rate (\\%)}", xticks: [50, 100, 150, 200, 250], yticks: [10, 20, 30] });
    var out = P.readout(el), mode = { flat: false };
    var draw = function (v) {
      c.clear();
      var mt = [], at = [];
      for (var i = 1; i <= 300; i++) {
        var y = i * 1000;
        mt.push([i, 100 * (mode.flat ? 0.15 : mtr(y - 1))]);
        at.push([i, 100 * (mode.flat ? 0.15 : slabTax(y).tax / y)]);
      }
      c.polyline(mt, { cls: "c-blue" }); c.polyline(at, { cls: "c-gold" });
      c.label(300, mt[299][1], "MTR", { pos: "n", cls: "c-blue" });
      c.label(300, at[299][1], mode.flat ? "ATR=MTR" : "ATR", { pos: mode.flat ? "s" : "s", cls: "c-gold" });
      var y0 = v.y * 1000, a = mode.flat ? 0.15 : (y0 ? slabTax(y0).tax / y0 : 0), m = mode.flat ? 0.15 : mtr(y0);
      c.seg(v.y, 0, v.y, 34, { cls: "c-grey", dash: true, thin: true });
      c.dot(v.y, 100 * a, { cls: "c-gold" }); c.dot(v.y, 100 * m, { cls: "c-blue" });
      out([{ k: "Taxable income", v: taka(y0) }, { k: "Tax", v: taka(mode.flat ? 0.15 * y0 : slabTax(y0).tax) }, { k: "Average tax rate", v: pct(a), cls: "gold" },
        { k: "Marginal tax rate", v: pct(m, 0), cls: "blue" }, { k: "Structure", v: mode.flat ? "Proportional" : (a < m ? "Progressive" : "—") }]);
    };
    var ctl = P.controls(el, [{ id: "y", label: "\\text{Taxable income (Tk '000)}", min: 0, max: 300, step: 1, value: 100, dec: 0 }], draw);
    P.presets(el, [{ label: "Progressive slab schedule", values: { flat: false } }, { label: "Flat 15% tax", values: { flat: true } }], function (p) { mode.flat = p.flat; draw(ctl.values); });
    draw(ctl.values);
  };

  var poor = function (t) { return 2 + 0.02 * t * t; }, rich = function (t) { return 0.5 + 0.015556 * t * t; };
  W["pit-ramsey"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 26, ymin: 0, ymax: 10, xlabel: "\\text{PIT rate (\\%)}", ylabel: "MU/MR" });
    c.fn(poor, { cls: "c-blue", domain: [0, 22.4], static: true }); c.fn(rich, { cls: "c-gold", domain: [0, 24.6], static: true });
    c.label(22.4, 10, "\\text{Poor}", { pos: "w", anchor: "right", cls: "c-blue", static: true }); c.label(24.6, 9.9, "\\text{Rich}", { pos: "e", anchor: "left", cls: "c-gold", static: true });
    var out = P.readout(el);
    var draw = function (v) {
      var L = v.l, tp = Math.sqrt(Math.max(0, (L - 2) / 0.02)), tr = Math.sqrt(Math.max(0, (L - 0.5) / 0.015556));
      c.clear(); c.hline(L, { cls: "c-grey", dash: true, thin: true }); c.ylab(L, "\\lambda");
      c.guide(tp, L, { noX: true, xl: f1(tp) + "\\%" }); c.guide(tr, L, { noX: true, xl: f1(tr) + "\\%" });
      c.dot(tp, L, { cls: "c-blue" }); c.dot(tr, L, { cls: "c-gold" });
      out([{ k: "Optimal rate on the poor", v: f1(tp) + "%", cls: "blue" }, { k: "Optimal rate on the rich", v: f1(tr) + "%", cls: "gold" }, { k: "Gap (rich − poor)", v: f1(tr - tp) + " pts", cls: "green" }]);
    };
    var ctl = P.controls(el, [{ id: "l", label: "\\lambda", min: 2.1, max: 9.5, step: 0.05, value: 4 }], draw);
    draw(ctl.values);
  };

  W["pit-flat"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 26, ymin: 0, ymax: 10, xlabel: "\\text{PIT rate (\\%)}", ylabel: "MU/MR" });
    c.fn(poor, { cls: "c-blue", domain: [0, 22.4], static: true }); c.fn(rich, { cls: "c-gold", domain: [0, 24.6], static: true });
    c.label(22.4, 10, "\\text{Poor}", { pos: "w", anchor: "right", cls: "c-blue", static: true }); c.label(24.6, 9.9, "\\text{Rich}", { pos: "e", anchor: "left", cls: "c-gold", static: true });
    var vd = P.verdict(el);
    var draw = function (v) {
      var t = v.t, a = poor(t), b = rich(t);
      c.clear(); c.vline(t, { cls: "c-grey", dash: true, thin: true }); c.xlab(t, f0(t) + "\\%");
      c.dot(t, a, { cls: "c-blue" }); c.dot(t, b, { cls: "c-gold" });
      c.label(t, a, "(MU/MR)_P=" + f2(a), { pos: "w", anchor: "right", small: true }); c.label(t, b, "(MU/MR)_R=" + f2(b), { pos: "e", anchor: "left", small: true });
      vd("At a common rate of " + f0(t) + "%, the poor group's ratio exceeds the rich group's by <b>" + f2(a - b) + "</b>. The Ramsey condition $MU_P/MR_P = MU_R/MR_R$ fails: welfare rises if part of the burden moves to the rich.", "bad");
    };
    var ctl = P.controls(el, [{ id: "t", label: "\\text{Common rate (\\%)}", min: 1, max: 22, step: 1, value: 10, dec: 0 }], draw);
    draw(ctl.values);
  };

  /* ================= Chapter 5 ================= */
  function invChart(el) { return P.chart(el, { xmin: 0, xmax: 11, ymin: 0, ymax: 10, xlabel: "\\text{Capital } K", ylabel: "MB,\\ MC" }); }
  var MB = function (k) { return 9 - 0.8 * k; };
  W["cit-opt"] = function (el) {
    badge(el);
    var c = invChart(el), out = P.readout(el);
    var draw = function (v) {
      var mc = v.r + v.d, K = (9 - mc) / 0.8;
      c.clear();
      c.fn(MB, { cls: "c-blue", domain: [0, 11] }); c.hline(mc, { cls: "c-gold" });
      c.guide(K, mc, { xl: "K^*", noX: true }); c.dot(K, mc); c.label(K, mc, "E_1", { pos: "ne" });
      c.label(10.7, mc, "\\rho+\\delta", { pos: "n", cls: "c-gold" }); c.label(10.6, MB(10.6), "MB", { pos: "e", anchor: "left", cls: "c-blue" });
      out([{ k: "User cost ρ + δ", v: f1(mc) }, { k: "Optimal capital K*", v: f2(K), cls: "blue" }]);
    };
    var ctl = P.controls(el, [{ id: "r", label: "\\rho", min: 0.5, max: 5, step: 0.1, value: 2.5, dec: 1 }, { id: "d", label: "\\delta", min: 0.5, max: 3, step: 0.1, value: 1.5, dec: 1 }], draw);
    draw(ctl.values);
  };
  W["cit-tax"] = function (el) {
    badge(el);
    var c = invChart(el), out = P.readout(el);
    var draw = function (v) {
      var t = v.t / 100, mc = 4, K0 = (9 - mc) / 0.8, Kt = Math.max(0, (9 - mc / (1 - t)) / 0.8);
      c.clear();
      c.fn(MB, { cls: "c-blue", domain: [0, 11] }); c.fn(function (k) { return (1 - t) * MB(k); }, { cls: "c-blue", dash: true, domain: [0, 11] }); c.hline(mc, { cls: "c-gold" });
      c.guide(K0, mc, { xl: "K^*", noX: true }); c.dot(K0, mc); c.label(K0, mc, "E_1", { pos: "ne" });
      if (Kt > 0) { c.guide(Kt, mc, { xl: "K^*_t", noX: true }); c.dot(Kt, mc, { cls: "c-red" }); c.label(Kt, mc, "E_2", { pos: "n" }); }
      c.label(10.6, MB(10.6), "MB", { pos: "e", anchor: "left", cls: "c-blue" });
      c.label(1, (1 - t) * MB(1), "MB(1-t)", { pos: "sw", anchor: "right", cls: "c-blue", small: true });
      c.label(10.7, mc, "\\rho+\\delta", { pos: "n", cls: "c-gold" });
      out([{ k: "Capital without tax", v: f2(K0) }, { k: "Capital with tax", v: f2(Kt), cls: "red" }, { k: "Fall in capital", v: pct((K0 - Kt) / K0), cls: "red" }]);
    };
    var ctl = P.controls(el, [{ id: "t", label: "\\text{CIT rate (\\%)}", min: 0, max: 50, step: 1, value: 25, dec: 0 }], draw);
    draw(ctl.values);
  };
  W["cit-incentive"] = function (el) {
    badge(el);
    var c = invChart(el), out = P.readout(el);
    var draw = function (v) {
      var t = 0.25, mc = 4, mc2 = mc * (1 - v.s / 100), Kt = (9 - mc / (1 - t)) / 0.8, K2 = Math.min(11, (9 - mc2 / (1 - t)) / 0.8);
      c.clear();
      c.fn(function (k) { return (1 - t) * MB(k); }, { cls: "c-blue", dash: true, domain: [0, 11] });
      c.hline(mc, { cls: "c-gold" }); c.hline(mc2, { cls: "c-gold", dot: true });
      c.guide(Kt, mc, { xl: "K^*_t", noX: true }); c.dot(Kt, mc); c.label(Kt, mc, "E_2", { pos: "n" });
      c.guide(K2, mc2, { xl: "K^{**}", noX: true }); c.dot(K2, mc2, { cls: "c-green" }); c.label(K2, mc2, "E_3", { pos: "ne" });
      c.label(10.7, mc, "MC", { pos: "n", cls: "c-gold" }); c.label(10.7, mc2, "MC'", { pos: "s", cls: "c-gold" });
      c.label(10.5, (1 - t) * MB(10.5), "MB^t", { pos: "e", anchor: "left", cls: "c-blue" });
      out([{ k: "Effective MC", v: f2(mc2) }, { k: "Capital with CIT only", v: f2(Kt) }, { k: "Capital with incentive", v: f2(K2), cls: "green" }]);
    };
    var ctl = P.controls(el, [{ id: "s", label: "\\text{Cut in effective MC (\\%)}", min: 0, max: 50, step: 1, value: 37.5, dec: 1 }], draw);
    draw(ctl.values);
  };
  W["pdv-calc"] = function (el) {
    var c = P.chart(el, { xmin: 0, xmax: 21, ymin: 0, ymax: 100, xlabel: "\\text{Tax life (years)}", ylabel: "\\text{PDV (\\% of cost)}", xticks: [5, 10, 15], yticks: [25, 50, 75] });
    var out = P.readout(el);
    var pdv = function (r, L) { var s = 0; for (var k = 0; k < L; k++) s += (1 / L) / Math.pow(1 + r, k); return s; };
    var draw = function (v) {
      var r = v.r / 100; c.clear();
      var pts = []; for (var L = 1; L <= 20; L++) pts.push([L, 100 * pdv(r, L)]);
      c.polyline(pts, { cls: "c-blue" }); pts.forEach(function (p) { c.dot(p[0], p[1], { cls: "c-blue", r: 3 }); });
      var p = 100 * pdv(r, v.L); c.dot(v.L, p, { cls: "c-red", r: 6 }); c.guide(v.L, p);
      out([{ k: "Machine cost", v: taka(v.cost) }, { k: "Annual allowance", v: taka(v.cost / v.L) }, { k: "PDV of allowances", v: taka(v.cost * p / 100), cls: "blue" },
        { k: "Value lost to waiting", v: taka(v.cost * (1 - p / 100)), cls: "red" }]);
    };
    var ctl = P.controls(el, [{ id: "cost", label: "\\text{Cost (Tk)}", min: 50000, max: 500000, step: 10000, value: 100000, fmt: taka },
      { id: "r", label: "\\text{Interest rate } r\\ (\\%)", min: 0, max: 25, step: 0.5, value: 10, dec: 1 },
      { id: "L", label: "\\text{Tax life (years)}", min: 1, max: 20, step: 1, value: 10, dec: 0 }], draw);
    P.presets(el, [{ label: "10-year life (Worked example 8.1)", values: { L: 10, r: 10, cost: 100000 } }, { label: "5-year life", values: { L: 5, r: 10, cost: 100000 } }], ctl.set);
    draw(ctl.values);
  };

  /* ================= Chapter 6 ================= */
  W["ev-opt"] = function (el) {
    var r = P.row(el);
    var a = P.chart(r, { xmin: 0, xmax: 11, ymin: 0, ymax: 10, xlabel: "N_y", ylabel: "MB,\\ MC", title: "Proportional tax", small: true });
    a.hline(4, { cls: "c-gold" }); a.fn(function (x) { return 0.8 * x; }, { cls: "c-blue", domain: [0, 11] });
    a.guide(5, 4, { xl: "N_y^*", yl: "t" }); a.dot(5, 4); a.label(5, 4, "E", { pos: "nw" });
    a.seg(2.5, 0, 2.5, 4, { cls: "c-grey", dash: true, thin: true }); a.xlab(2.5, "y_1"); a.seg(7.5, 0, 7.5, 6, { cls: "c-grey", dash: true, thin: true }); a.xlab(7.5, "y_2");
    a.label(10.7, 4, "MB", { pos: "n", cls: "c-gold" }); a.label(11, 8.8, "MC", { pos: "e", cls: "c-blue" });
    var b = P.chart(r, { xmin: 0, xmax: 11, ymin: 0, ymax: 10, xlabel: "N_y", ylabel: "MB,\\ MC", title: "Progressive tax", small: true });
    b.fn(function (x) { return 2 + 0.4 * x; }, { cls: "c-gold", domain: [0, 11] }); b.fn(function (x) { return 0.9 * x; }, { cls: "c-blue", domain: [0, 11] });
    b.guide(4, 3.6, { xl: "N_y^*" }); b.dot(4, 3.6); b.label(4, 3.6, "E", { pos: "nw" });
    b.label(11, 6.4, "MB", { pos: "e", cls: "c-gold" }); b.label(11, 9.9, "MC", { pos: "e", cls: "c-blue" });
  };
  W["ev-rate"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 12, ymin: 0, ymax: 70, xlabel: "N_y\\ (\\text{Tk '000})", ylabel: "MB,\\ MC\\ (\\%)", yticks: [25, 50] });
    var out = P.readout(el);
    var draw = function (v) {
      var t = v.t, k = v.k, N0 = 25 / k, N = t / k;
      c.clear();
      c.fn(function (x) { return k * x; }, { cls: "c-blue", domain: [0, 12] });
      c.hline(25, { cls: "c-gold", dash: true, thin: true }); c.hline(t, { cls: "c-gold" });
      if (N0 <= 12) { c.guide(N0, 25, { xl: "N_{y1}", noX: true }); c.dot(N0, 25, { cls: "c-grey" }); }
      if (N <= 12) { c.guide(N, t, { xl: "N_y^*", noX: true }); c.dot(N, t, { cls: "c-red" }); c.label(N, t, "E", { pos: "nw" }); }
      c.label(11.6, t, "MB=t", { pos: "n", cls: "c-gold" }); c.label(Math.min(12, 68 / k), Math.min(68, 12 * k), "MC", { pos: "e", anchor: "left", cls: "c-blue" });
      out([{ k: "Tax rate t", v: f0(t) + "%" }, { k: "Hidden income", v: taka(N * 1000), cls: "blue" }, { k: "Tax evaded", v: taka(t / 100 * N * 1000), cls: "red" },
        { k: "Change vs t = 25%", v: (N >= N0 ? "+" : "") + pct((N - N0) / N0, 0) }]);
    };
    var ctl = P.controls(el, [{ id: "t", label: "\\text{Tax rate } t\\ (\\%)", min: 5, max: 65, step: 1, value: 50, dec: 0 },
      { id: "k", label: "\\text{Enforcement (slope of } MC)", min: 3, max: 15, step: 0.5, value: 6, dec: 1 }], draw);
    draw(ctl.values);
  };

  /* ================= Chapter 7 ================= */
  W["sav-tax"] = function (el) {
    badge(el);
    var Y = 10, r = 0.5;
    var c = P.chart(el, { xmin: 0, xmax: 12, ymin: 0, ymax: 16, xlabel: "c^W", ylabel: "c^R", xticks: [2, 4, 6, 8], yticks: [5, 10, 15] });
    var out = P.readout(el), vd = P.verdict(el);
    function solve(R, s) { return Y / (1 + Math.pow(R, s - 1)); }
    function util(cw, cr, rho) { return Math.abs(rho) < 1e-6 ? Math.sqrt(cw * cr) : Math.pow(0.5 * Math.pow(cw, rho) + 0.5 * Math.pow(cr, rho), 1 / rho); }
    function icY(U, x, rho) {
      if (Math.abs(rho) < 1e-6) return U * U / x;
      var val = 2 * Math.pow(U, rho) - Math.pow(x, rho);
      if (val <= 0) return NaN;
      return Math.pow(val, 1 / rho);
    }
    var draw = function (v) {
      var s = Math.abs(v.s - 1) < 0.02 ? 1.0001 : v.s, rho = (s - 1) / s, t = v.t / 100;
      var R0 = 1 + r, R1 = 1 + r * (1 - t);
      var cw0 = solve(R0, s), cr0 = R0 * (Y - cw0), cw1 = solve(R1, s), cr1 = R1 * (Y - cw1);
      var U0 = util(cw0, cr0, rho), U1 = util(cw1, cr1, rho);
      // compensated (hypothetical) bundle: same U0 at new price ratio
      var k = Math.pow(R1, s);           // cR/cW
      var cwh = U0 / util(1, k, rho), crh = k * cwh;
      c.clear();
      c.fn(function (x) { return R0 * (Y - x); }, { cls: "c-blue", domain: [0, Y] });
      c.fn(function (x) { return R1 * (Y - x); }, { cls: "c-blue", dash: true, domain: [0, Y] });
      c.fn(function (x) { return icY(U0, x, rho); }, { cls: "c-grey", thin: true, domain: [0.3, 12], samples: 300 });
      c.fn(function (x) { return icY(U1, x, rho); }, { cls: "c-gold", thin: true, domain: [0.3, 12], samples: 300 });
      if (t > 0.02) { c.fn(function (x) { return crh + R1 * (cwh - x); }, { cls: "c-green", dot: true, domain: [Math.max(0, cwh - 4), Math.min(12, cwh + 4)] }); c.dot(cwh, crh, { cls: "c-green", r: 3.5 }); }
      c.guide(cw0, cr0, { noX: true }); c.guide(cw1, cr1, { noX: true });
      c.dot(cw0, cr0); c.dot(cw1, cr1, { cls: "c-red" });
      c.label(cw0, cr0, "E_1", { pos: "ne" }); c.label(cw1, cr1, "E_2", { pos: cw1 > cw0 ? "se" : "sw" });
      c.xlab(Y, "Y");
      var S0 = Y - cw0, S1 = Y - cw1, SE = cwh - cw0, IE = cw1 - cwh;
      out([{ k: "Saving before tax", v: f2(S0) }, { k: "Saving after tax", v: f2(S1), cls: S1 < S0 ? "red" : "green" },
        { k: "Substitution effect on current consumption", v: (SE >= 0 ? "+" : "") + f2(SE), cls: "blue" }, { k: "Income effect on current consumption", v: (IE >= 0 ? "+" : "") + f2(IE), cls: "gold" }]);
      if (t < 0.02) vd("Move the tax slider to see the effects.");
      else if (Math.abs(S1 - S0) < 0.01) vd("With $\\sigma = 1$ the two effects cancel exactly: saving does not change.");
      else if (S1 < S0) vd("$|SE| > |IE|$: current consumption rises and <b>saving falls</b> (Case 1).", "bad");
      else vd("$|IE| > |SE|$: current consumption falls and <b>saving rises</b> (Case 2).", "good");
    };
    var ctl = P.controls(el, [{ id: "t", label: "\\text{Tax on interest } t\\ (\\%)", min: 0, max: 100, step: 1, value: 50, dec: 0 },
      { id: "s", label: "\\text{Elasticity of substitution } \\sigma", min: 0.3, max: 3, step: 0.05, value: 2 }], draw);
    P.presets(el, [{ label: "Case 1: SE dominates (σ = 2)", values: { s: 2, t: 50 } }, { label: "Case 2: IE dominates (σ = 0.5)", values: { s: 0.5, t: 50 } }, { label: "Effects cancel (σ = 1)", values: { s: 1 } }], ctl.set);
    div(el, "fig-note", '<p style="font-size:12.5px;color:var(--muted);margin:8px 4px 0">Grey: original indifference curve. Gold: new indifference curve. Green dotted line and point: the hypothetical bundle with the new interest rate and the original level of utility, which separates the substitution effect from the income effect.</p>');
    draw(ctl.values);
  };

  /* ================= Chapter 8 ================= */
  W["import-calc"] = function (el) {
    var form = div(el, "controls", '<div class="ctl"><label>Imports (million USD)</label><input type="number" data-k="usd" value="12" min="0" step="0.5"></div>' +
      '<div class="ctl"><label>Exchange rate (Tk per USD)</label><input type="number" data-k="xr" value="85" min="1" step="1"></div>' +
      '<div class="ctl"><label>Customs duty (%)</label><input type="number" data-k="cd" value="10" min="0" step="1"></div>' +
      '<div class="ctl"><label>Import VAT (%)</label><input type="number" data-k="vat" value="15" min="0" step="1"></div>' +
      '<div class="ctl"><label>Supplementary duty (%)</label><input type="number" data-k="sd" value="200" min="0" step="5"></div>');
    var res = div(el, "");
    P.presets(el, [{ label: "Commodity A (necessity)", values: { usd: 20, cd: 10, vat: 5, sd: 0 } }, { label: "Commodity B (luxury)", values: { usd: 12, cd: 10, vat: 15, sd: 200 } }], function (p) {
      for (var k in p) form.querySelector('[data-k="' + k + '"]').value = p[k]; calc();
    });
    function calc() {
      var v = {}; form.querySelectorAll("input").forEach(function (i) { v[i.dataset.k] = Math.max(0, parseFloat(i.value) || 0); });
      var base = v.usd * v.xr, cd = base * v.cd / 100, vb = base + cd, iv = vb * v.vat / 100, sb = vb + iv, sd = sb * v.sd / 100, tot = cd + iv + sd;
      var m = function (x) { return P.fmt(x, 1); };
      res.innerHTML = '<table class="calc-table"><thead><tr><th>Tax</th><th>Base (million Tk)</th><th>Rate</th><th>Tax (million Tk)</th></tr></thead><tbody>' +
        "<tr><td>Customs duty</td><td>" + m(base) + "</td><td>" + v.cd + "%</td><td>" + m(cd) + "</td></tr>" +
        "<tr><td>Import VAT</td><td>" + m(vb) + "</td><td>" + v.vat + "%</td><td>" + m(iv) + "</td></tr>" +
        "<tr><td>Supplementary duty</td><td>" + m(sb) + "</td><td>" + v.sd + "%</td><td>" + m(sd) + "</td></tr>" +
        '<tr class="total"><td>Total import taxes</td><td></td><td>' + (base ? P.fmt(100 * tot / base, 1) + "% of value" : "") + "</td><td>" + m(tot) + "</td></tr></tbody></table>";
    }
    form.addEventListener("input", calc); calc();
  };

  W["vat-calc"] = function (el) {
    var form = div(el, "controls", '<div class="ctl"><label>Logger sells at (Tk)</label><input type="number" data-k="s1" value="100" min="0"></div>' +
      '<div class="ctl"><label>Manufacturer sells at (Tk)</label><input type="number" data-k="s2" value="300" min="0"></div>' +
      '<div class="ctl"><label>Retailer sells at (Tk)</label><input type="number" data-k="s3" value="350" min="0"></div>' +
      '<div class="ctl"><label>Tax rate (%)</label><input type="number" data-k="r" value="20" min="0" max="100"></div>');
    var res = div(el, ""), out = P.readout(el);
    function calc() {
      var v = {}; form.querySelectorAll("input").forEach(function (i) { v[i.dataset.k] = Math.max(0, parseFloat(i.value) || 0); });
      var r = v.r / 100, st = [["Logger", 0, v.s1], ["Manufacturer", v.s1, v.s2], ["Retailer", v.s2, v.s3]];
      var tv = 0, ts = 0, rows = "";
      st.forEach(function (s) {
        var va = s[2] - s[1], vat = va * r, sales = s[2] * r; tv += vat; ts += sales;
        rows += "<tr><td>" + s[0] + "</td><td>" + f0(s[1]) + "</td><td>" + f0(s[2]) + "</td><td>" + f0(va) + "</td><td>" + f2(vat) + "</td><td>" + f2(sales) + "</td></tr>";
      });
      res.innerHTML = '<table class="calc-table"><thead><tr><th>Agent</th><th>Purchase</th><th>Sale</th><th>Value added</th><th>VAT</th><th>Sales tax (no credit)</th></tr></thead><tbody>' + rows +
        '<tr class="total"><td>Total</td><td></td><td></td><td>' + f0(v.s3) + "</td><td>" + f2(tv) + "</td><td>" + f2(ts) + "</td></tr></tbody></table>";
      out([{ k: "VAT as % of final price", v: v.s3 ? pct(tv / v.s3) : "—", cls: "green" }, { k: "Sales tax as % of final price", v: v.s3 ? pct(ts / v.s3) : "—", cls: "red" }, { k: "Cascading (extra tax)", v: f2(ts - tv), cls: "red" }]);
    }
    form.addEventListener("input", calc); calc();
  };

  /* ================= Chapter 9 ================= */
  W["efficiency-calc"] = function (el) {
    var form = div(el, "controls", '<div class="ctl"><label>Tax revenue, last year</label><input type="number" data-k="t0" value="3000"></div>' +
      '<div class="ctl"><label>Tax revenue, this year</label><input type="number" data-k="t1" value="3390"></div>' +
      '<div class="ctl"><label>Nominal GDP, last year</label><input type="number" data-k="y0" value="40000"></div>' +
      '<div class="ctl"><label>Nominal GDP, this year</label><input type="number" data-k="y1" value="44000"></div>' +
      '<div class="ctl"><label>Average statutory tax rate (%)</label><input type="number" data-k="atr" value="15"></div>');
    var out = P.readout(el), vd = P.verdict(el);
    function calc() {
      var v = {}; form.querySelectorAll("input").forEach(function (i) { v[i.dataset.k] = parseFloat(i.value) || 0; });
      var gt = v.t0 ? v.t1 / v.t0 - 1 : 0, gy = v.y0 ? v.y1 / v.y0 - 1 : 0, tb = gy ? gt / gy : NaN, tg = v.y1 ? v.t1 / v.y1 : 0, tp = v.atr ? tg * 100 / v.atr : NaN;
      out([{ k: "Revenue growth", v: pct(gt) }, { k: "NGDP growth", v: pct(gy) }, { k: "Tax buoyancy", v: isFinite(tb) ? f2(tb) : "—", cls: "blue" },
        { k: "Tax-to-GDP ratio", v: pct(tg), cls: tg >= 0.15 ? "green" : "red" }, { k: "Tax productivity", v: isFinite(tp) ? f2(tp) : "—", cls: tp >= 1 ? "green" : "red" }]);
      vd((isFinite(tb) ? (tb > 1 ? "Buoyancy above 1: revenue grows faster than the economy. " : "Buoyancy below 1: revenue grows more slowly than the economy. ") : "") +
        (tg < 0.15 ? "The tax-to-GDP ratio is below the 15–20% range regarded as adequate. " : "The tax-to-GDP ratio is within or above the 15–20% range. ") +
        (isFinite(tp) ? (tp >= 1 ? "Tax productivity ≥ 1: the base effect dominates the rate effect." : "Tax productivity < 1: the system collects far less than its rates imply — a sign of a narrow base, exemptions or evasion.") : ""),
        tp >= 1 && tg >= 0.15 ? "good" : "bad");
    }
    form.addEventListener("input", calc); calc();
  };

  /* ================= Chapter 11 ================= */
  W["debt-paths"] = function (el) {
    badge(el);
    var c = P.chart(el, { xmin: 0, xmax: 100, ymin: 0, ymax: 250, xlabel: "\\text{Year } t", ylabel: "b_t\\ (\\%\\ \\text{of GDP})", xticks: [20, 40, 60, 80], yticks: [50, 100, 150, 200, 250], gridY: [50, 100, 150, 200, 250] });
    var out = P.readout(el), vd = P.verdict(el);
    var draw = function (v) {
      var i = v.i / 100, n = v.n / 100, d = v.d / 100, b0 = v.b0 / 100, a = (1 + i) / (1 + n);
      c.clear();
      var pts = [], b = b0, at = {};
      for (var t = 0; t <= 100; t++) { pts.push([t, 100 * b]); at[t] = b; b = d + a * b; }
      var bbar = Math.abs(1 - a) > 1e-9 ? d / (1 - a) : NaN;
      if (a < 1 && 100 * bbar <= 250 && bbar >= 0) { c.hline(100 * bbar, { cls: "c-gold", dash: true, thin: true }); c.label(97, 100 * bbar, "\\bar b=" + f1(100 * bbar) + "\\%", { pos: "n", anchor: "right", small: true }); }
      c.polyline(pts, { cls: a < 1 ? "c-blue" : "c-red" });
      c.dot(0, 100 * b0);
      out([{ k: "a = (1+i)/(1+n)", v: P.fmt(a, 4), cls: a < 1 ? "green" : "red" }, { k: "Steady state b̄", v: a < 1 ? f1(100 * bbar) + "%" : "none", cls: "gold" },
        { k: "b after 10 years", v: f1(100 * at[10]) + "%" }, { k: "b after 50 years", v: f1(100 * at[50]) + "%" }, { k: "b after 100 years", v: f1(100 * at[100]) + "%" }]);
      if (a < 1) vd("Stable: $i \\lt n$, so $a^t \\to 0$ and the debt ratio converges to $\\bar b = \\frac{d(1+n)}{n-i} = " + f1(100 * bbar) + "\\%$ of GDP.", "good");
      else if (a === 1) vd("Knife-edge: $i=n$, so the debt ratio rises by $d$ every year without limit.", "bad");
      else vd("Unstable: $i \\gt n$, so $a^t\\to\\infty$. With a primary deficit the debt ratio grows without limit; only primary surpluses can stabilise it.", "bad");
    };
    var ctl = P.controls(el, [{ id: "i", label: "\\text{Interest rate } i\\ (\\%)", min: 0, max: 20, step: 0.25, value: 9 },
      { id: "n", label: "\\text{Nominal GDP growth } n\\ (\\%)", min: 0, max: 20, step: 0.25, value: 12 },
      { id: "d", label: "\\text{Primary deficit } d\\ (\\%\\ \\text{GDP})", min: -3, max: 8, step: 0.25, value: 3 },
      { id: "b0", label: "\\text{Initial debt } b_0\\ (\\%\\ \\text{GDP})", min: 0, max: 150, step: 1, value: 40, dec: 0 }], draw);
    P.presets(el, [{ label: "Worked example 14.1 (stable)", values: { i: 9, n: 12, d: 3, b0: 40 } }, { label: "Reverse: i = 12%, n = 9% (unstable)", values: { i: 12, n: 9, d: 3, b0: 40 } },
      { label: "Primary surplus with i > n", values: { i: 12, n: 9, d: -2, b0: 60 } }], ctl.set);
    draw(ctl.values);
  };
})();
