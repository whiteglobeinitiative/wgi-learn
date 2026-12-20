/* WGI Learn — dc-lite
   A small renderer for the WGI Learn screen designs (the *.dc.html files in /design).
   It understands {{ holes }}, <sc-for>, <sc-if>, <dc-import> and on* event holes,
   and patches the page in place so sliders and text boxes keep working while you use them. */
(function () {
  var DEFS = {};      // name -> component class
  var TPLS = {};      // name -> template root (DocumentFragment)

  window.DCLogic = function (props) { this.props = props || {}; this.state = null; };
  window.DCLogic.prototype.setState = function (o) {
    this.state = Object.assign({}, this.state || {}, o);
    schedule(this);
  };

  var queue = [], pending = false;
  function schedule(inst) {
    if (queue.indexOf(inst) < 0) queue.push(inst);
    if (pending) return;
    pending = true;
    Promise.resolve().then(function () {
      pending = false;
      var q = queue; queue = [];
      q.forEach(function (i) { if (i.el && i.el.isConnected) render(i); });
    });
  }

  // ---------- holes ----------
  var HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
  function lookup(path, scope) {
    path = path.trim();
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (/^-?\d+(\.\d+)?$/.test(path)) return parseFloat(path);
    var parts = path.split('.'), v = scope;
    for (var i = 0; i < parts.length; i++) {
      if (v == null) return undefined;
      v = v[parts[i]];
    }
    return v;
  }
  function interp(str, scope) {
    var m = /^\{\{\s*([^}]+?)\s*\}\}$/.exec(str.trim());
    if (m) return lookup(m[1], scope);
    return str.replace(HOLE, function (_, p) { var v = lookup(p, scope); return v == null ? '' : String(v); });
  }

  // ---------- build a fresh DOM tree from the template ----------
  var EVENTS = { onclick: 'click', onchange: 'change', onkeydown: 'keydown', oninput: 'input', onfocus: 'focus', onblur: 'blur',
    onpointerdown: 'pointerdown', onpointermove: 'pointermove', onpointerup: 'pointerup', onpointercancel: 'pointercancel',
    onmouseenter: 'mouseenter', onmouseleave: 'mouseleave', onsubmit: 'submit', onwheel: 'wheel' };
  var BOOL = { disabled: 1, checked: 1, hidden: 1, selected: 1, readonly: 1, required: 1 };

  function build(node, scope, inst, out) {
    if (node.nodeType === 3) {
      var t = node.nodeValue;
      out.appendChild(document.createTextNode(t.indexOf('{{') >= 0 ? interp(t, scope) == null ? '' : String(interp(t, scope)) : t));
      return;
    }
    if (node.nodeType !== 1) return;
    var name = node.localName;
    if (name === 'sc-if') {
      if (lookup((node.getAttribute('value') || '').replace(/^\{\{|\}\}$/g, ''), scope)) kids(node, scope, inst, out);
      return;
    }
    if (name === 'sc-for') {
      var list = lookup((node.getAttribute('list') || '').replace(/^\{\{|\}\}$/g, ''), scope) || [];
      var as = node.getAttribute('as') || 'item';
      for (var i = 0; i < list.length; i++) {
        var s = Object.create(scope); s[as] = list[i];
        kids(node, s, inst, out);
      }
      return;
    }
    if (name === 'dc-import') {
      var cname = node.getAttribute('name');
      var props = {};
      for (var a = 0; a < node.attributes.length; a++) {
        var at = node.attributes[a];
        if (at.name === 'name' || at.name.indexOf('hint-') === 0) continue;
        props[at.name] = interp(at.value, scope);
      }
      inst.__k = (inst.__k || 0) + 1;
      var key = cname + '#' + inst.__k;
      inst.__kids = inst.__kids || {};
      var child = inst.__kids[key];
      if (!child) { child = inst.__kids[key] = new DEFS[cname](props); }
      child.props = props;
      var holder = document.createElement('div');
      holder.style.display = 'contents';
      holder.__dcChild = child;
      out.appendChild(holder);
      return;
    }
    var el = node.namespaceURI === 'http://www.w3.org/2000/svg'
      ? document.createElementNS('http://www.w3.org/2000/svg', name)
      : document.createElement(name);
    var handlers = null, props2 = null;
    for (var j = 0; j < node.attributes.length; j++) {
      var att = node.attributes[j], an = att.name;
      if (an.indexOf('hint-') === 0) continue;
      var val = att.value.indexOf('{{') >= 0 ? interp(att.value, scope) : att.value;
      if (EVENTS[an]) { if (typeof val === 'function') { handlers = handlers || {}; handlers[EVENTS[an]] = val; } continue; }
      if (an === 'value' && (name === 'input' || name === 'textarea' || name === 'select')) { props2 = props2 || {}; props2.value = val == null ? '' : String(val); continue; }
      if (BOOL[an]) { if (val === false || val === 'false' || val == null) continue; el.setAttribute(an, ''); continue; }
      if (val == null || val === false) continue;
      el.setAttribute(an, val === true ? 'true' : String(val));
    }
    // a change handler on text-like controls should fire as you type, like React's onChange
    if (handlers && handlers.change && (name === 'textarea' || (name === 'input' && !/^(checkbox|radio|file)$/i.test(node.getAttribute('type') || '')))) {
      handlers.input = handlers.change; delete handlers.change;
    }
    el.__h = handlers; el.__p = props2;
    kids(node, scope, inst, el);
    out.appendChild(el);
  }
  function kids(node, scope, inst, out) {
    var c = node.childNodes;
    for (var i = 0; i < c.length; i++) build(c[i], scope, inst, out);
  }

  // ---------- event delegation ----------
  var bound = {};
  function bind(type) {
    if (bound[type]) return; bound[type] = true;
    var capture = type === 'focus' || type === 'blur' || type === 'mouseenter' || type === 'mouseleave';
    document.addEventListener(type, function (e) {
      var n = e.target;
      while (n && n !== document) {
        if (n.__h && n.__h[type]) {
          if (capture && n !== e.target) return;
          var ev = new Proxy(e, { get: function (t, k) { if (k === 'currentTarget') return n; var v = t[k]; return typeof v === 'function' ? v.bind(t) : v; } });
          n.__h[type](ev);
          return;
        }
        n = n.parentNode;
      }
    }, type === 'wheel' ? { passive: false } : capture);
  }

  // ---------- patch old DOM to match new DOM ----------
  function sameKind(a, b) { return a.nodeType === b.nodeType && (a.nodeType !== 1 || (a.localName === b.localName && a.namespaceURI === b.namespaceURI)); }
  function patch(parent, next) {
    var oldKids = Array.prototype.slice.call(parent.childNodes);
    var newKids = Array.prototype.slice.call(next.childNodes);
    for (var i = 0; i < newKids.length; i++) {
      var o = oldKids[i], n = newKids[i];
      if (!o) { parent.appendChild(n); afterInsert(n); continue; }
      if (!sameKind(o, n) || (o.__dcChild && n.__dcChild && o.__dcChild !== n.__dcChild)) { parent.replaceChild(n, o); afterInsert(n); continue; }
      if (o.nodeType === 3) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; continue; }
      patchEl(o, n);
    }
    for (var k = newKids.length; k < oldKids.length; k++) parent.removeChild(oldKids[k]);
  }
  function patchEl(o, n) {
    if (n.__dcChild) { o.__dcChild = n.__dcChild; n.__dcChild.el = o; render(n.__dcChild); return; }
    var oa = o.attributes, na = n.attributes, i;
    for (i = oa.length - 1; i >= 0; i--) { if (!n.hasAttribute(oa[i].name)) o.removeAttribute(oa[i].name); }
    for (i = 0; i < na.length; i++) { if (o.getAttribute(na[i].name) !== na[i].value) o.setAttribute(na[i].name, na[i].value); }
    o.__h = n.__h; if (o.__h) Object.keys(o.__h).forEach(bind);
    patch(o, n);
    applyProps(o, n.__p);
  }
  function applyProps(el, p) {
    el.__p = p;
    if (p && 'value' in p && el.value !== p.value) el.value = p.value;
  }
  function afterInsert(n) {
    if (n.nodeType !== 1) return;
    walk(n);
  }
  function walk(el) {
    if (el.__dcChild) { el.__dcChild.el = el; render(el.__dcChild); return; }
    if (el.__h) Object.keys(el.__h).forEach(bind);
    for (var c = el.firstChild; c; c = c.nextSibling) if (c.nodeType === 1) walk(c);
    if (el.__p) applyProps(el, el.__p);
  }

  // ---------- render a component instance into its element ----------
  function render(inst) {
    var vals;
    inst.__k = 0;
    try { vals = inst.renderVals() || {}; }
    catch (err) { console.error(err); return; }
    var frag = document.createDocumentFragment();
    kids(TPLS[inst.__name], vals, inst, frag);
    patch(inst.el, frag);
  }

  window.DC = {
    def: function (name, Cls) {
      var C = function (props) { window.DCLogic.call(this, props); this.__name = name; };
      C.prototype = Object.create(Cls.prototype); C.prototype.constructor = C;
      DEFS[name] = C;
      var t = document.getElementById('dc-' + name);
      var x = t.content.querySelector('x-dc') || t.content;
      var root = t.content.ownerDocument.createDocumentFragment();
      Array.prototype.slice.call(x.childNodes).forEach(function (c) {
        if (c.nodeType === 1 && c.localName === 'helmet') return;
        root.appendChild(c.cloneNode(true));
      });
      TPLS[name] = root;
    },
    mount: function (name, el) {
      var inst = new DEFS[name]({});
      inst.el = el;
      render(inst);
      return inst;
    }
  };
})();
