/* WGI Learn — floating Virtual Lab.
   A button that stays in the corner while you read. It opens the Virtual Lab
   (graphing, calculator, code console) in a pop-up, and one tap docks it to the
   side of the page so you can read and work at the same time. */
(function () {
  if (window.self !== window.top) return;                // never inside the lab itself
  var me = document.currentScript && document.currentScript.src;
  var ROOT = me ? me.replace(/assets\/js\/lab-float\.js.*$/, '') : '';
  var TOOLS = [
    { id: 'graph', name: 'Graphing', url: 'lab.html' },
    { id: 'calc', name: 'Calculator', url: 'calculator.html' },
    { id: 'console', name: 'Code console', url: 'console.html' }
  ];
  var KEY = 'wgi-lab-float';
  var S = { open: false, mode: 'pop', tool: 'graph' };
  try { Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { } }

  var css = document.createElement('style');
  css.textContent = [
    '.wlf-btn{position:fixed;right:22px;bottom:22px;z-index:900;display:flex;align-items:center;gap:10px;height:56px;padding:0 20px 0 16px;border-radius:999px;border:0;background:#212D61;color:#fff;font:700 15px/1 Inter,system-ui,sans-serif;box-shadow:0 10px 28px rgba(20,25,50,.35);cursor:pointer}',
    '.wlf-btn:hover{background:#151D42}.wlf-btn:focus-visible,.wlf-panel button:focus-visible{outline:3px solid #22A4A4;outline-offset:2px}',
    '.wlf-btn svg{flex:none}',
    '.wlf-panel{position:fixed;z-index:901;background:#FBF8F2;display:none;flex-direction:column;font-family:Inter,system-ui,sans-serif;color:#1E1B16}',
    '.wlf-panel.is-open{display:flex}',
    '.wlf-panel.pop{right:22px;bottom:22px;width:min(480px,calc(100vw - 44px));height:min(680px,calc(100vh - 44px));border-radius:20px;box-shadow:0 24px 64px rgba(20,25,50,.38);overflow:hidden;border:1px solid #E3DCCD}',
    '.wlf-panel.dock{top:0;right:0;bottom:0;width:var(--wlf-w);border-left:1px solid #E3DCCD;box-shadow:-10px 0 30px rgba(20,25,50,.12)}',
    'html.wlf-docked body{margin-right:var(--wlf-w)!important}',
    'html.wlf-docked .site-head,html.wlf-docked header{max-width:100%}',
    '.wlf-head{display:flex;align-items:center;gap:6px;padding:10px 10px 10px 14px;background:#212D61;color:#fff}',
    '.wlf-title{font:400 16px/1 "Archivo Black",Inter,sans-serif;margin-right:auto;white-space:nowrap}',
    '.wlf-icon{width:38px;height:38px;border-radius:50%;border:0;background:rgba(255,255,255,.12);color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer}',
    '.wlf-icon:hover{background:rgba(255,255,255,.24)}',
    '.wlf-tabs{display:flex;gap:6px;padding:10px 12px;background:#F4EADA;border-bottom:1px solid #EADFCB;overflow-x:auto}',
    '.wlf-tab{height:36px;padding:0 14px;border-radius:999px;border:1px solid #DCCFB8;background:#fff;color:#212D61;font:600 14px/1 Inter,sans-serif;cursor:pointer;white-space:nowrap}',
    '.wlf-tab[aria-selected=true]{background:#212D61;border-color:#212D61;color:#fff}',
    '.wlf-body{position:relative;flex:1;min-height:0}',
    '.wlf-body iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#FBF8F2}',
    '.wlf-grip{position:absolute;left:-5px;top:0;bottom:0;width:10px;cursor:col-resize;display:none}',
    '.wlf-panel.dock .wlf-grip{display:block}',
    '@media (max-width:820px){.wlf-panel.pop,.wlf-panel.dock{inset:0;width:auto;height:auto;border-radius:0}html.wlf-docked body{margin-right:0!important}.wlf-dockbtn{display:none!important}.wlf-btn span{display:none}.wlf-btn{padding:0 16px}}',
    '@media print{.wlf-btn,.wlf-panel{display:none!important}}'
  ].join('\n');
  document.head.appendChild(css);

  var FLASK = '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7.5 15h9"/></svg>';
  var btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'wlf-btn';
  btn.setAttribute('aria-haspopup', 'dialog');
  btn.innerHTML = FLASK + '<span>Virtual Lab</span>';
  btn.setAttribute('aria-label', 'Open the Virtual Lab');

  var panel = document.createElement('section');
  panel.className = 'wlf-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', 'Virtual Lab');
  panel.innerHTML =
    '<div class="wlf-grip" aria-hidden="true"></div>' +
    '<div class="wlf-head"><span class="wlf-title">Virtual Lab</span>' +
    '<button type="button" class="wlf-icon wlf-dockbtn"></button>' +
    '<a class="wlf-icon wlf-full" target="_blank" rel="noopener" aria-label="Open in a new tab" title="Open in a new tab"><svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg></a>' +
    '<button type="button" class="wlf-icon wlf-close" aria-label="Close the Virtual Lab" title="Close"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' +
    '<div class="wlf-tabs" role="tablist" aria-label="Virtual Lab tools"></div>' +
    '<div class="wlf-body"></div>';
  var tabs = panel.querySelector('.wlf-tabs'), body = panel.querySelector('.wlf-body');
  var dockBtn = panel.querySelector('.wlf-dockbtn'), full = panel.querySelector('.wlf-full');
  var frames = {};
  TOOLS.forEach(function (t) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'wlf-tab'; b.setAttribute('role', 'tab'); b.dataset.tool = t.id; b.textContent = t.name;
    b.addEventListener('click', function () { S.tool = t.id; save(); render(); });
    tabs.appendChild(b);
  });
  document.body.appendChild(panel);
  document.body.appendChild(btn);

  var DOCK_IN = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M14 4v16"/></svg>';
  var DOCK_OUT = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><rect x="3" y="9" width="12" height="11" rx="2"/><path d="M9 5h10a2 2 0 0 1 2 2v8"/></svg>';

  function width() {
    var w = S.w || Math.round(Math.min(640, Math.max(400, window.innerWidth * 0.4)));
    return Math.min(Math.max(360, w), Math.max(360, window.innerWidth - 420));
  }
  function render() {
    var tool = TOOLS.filter(function (t) { return t.id === S.tool; })[0] || TOOLS[0];
    panel.classList.toggle('is-open', !!S.open);
    panel.classList.toggle('dock', S.mode === 'dock');
    panel.classList.toggle('pop', S.mode !== 'dock');
    document.documentElement.style.setProperty('--wlf-w', width() + 'px');
    document.documentElement.classList.toggle('wlf-docked', !!S.open && S.mode === 'dock');
    document.documentElement.classList.toggle('wlf-narrow', window.innerWidth - width() < 1000);
    btn.style.display = S.open ? 'none' : '';
    btn.setAttribute('aria-expanded', S.open ? 'true' : 'false');
    dockBtn.innerHTML = S.mode === 'dock' ? DOCK_OUT : DOCK_IN;
    dockBtn.setAttribute('aria-label', S.mode === 'dock' ? 'Float the Virtual Lab as a pop-up' : 'Keep the Virtual Lab at the side of the page');
    dockBtn.title = S.mode === 'dock' ? 'Pop out' : 'Keep at the side';
    full.href = ROOT + tool.url;
    Array.prototype.forEach.call(tabs.children, function (b) { b.setAttribute('aria-selected', b.dataset.tool === tool.id ? 'true' : 'false'); });
    if (S.open && !frames[tool.id]) {
      var f = document.createElement('iframe');
      f.title = 'Virtual Lab: ' + tool.name;
      f.src = ROOT + tool.url + '?embed=1';
      frames[tool.id] = f; body.appendChild(f);
    }
    Object.keys(frames).forEach(function (k) { frames[k].style.visibility = k === tool.id ? 'visible' : 'hidden'; });
    window.dispatchEvent(new Event('resize'));
  }
  btn.addEventListener('click', function () { S.open = true; save(); render(); var t = tabs.querySelector('[aria-selected=true]'); if (t) t.focus(); });
  panel.querySelector('.wlf-close').addEventListener('click', function () { S.open = false; save(); render(); btn.focus(); });
  dockBtn.addEventListener('click', function () { S.mode = S.mode === 'dock' ? 'pop' : 'dock'; save(); render(); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && S.open && S.mode !== 'dock') { S.open = false; save(); render(); btn.focus(); } });

  // drag the left edge of the docked panel to make it wider or narrower
  var grip = panel.querySelector('.wlf-grip');
  grip.addEventListener('pointerdown', function (e) {
    e.preventDefault(); grip.setPointerCapture(e.pointerId);
    Object.keys(frames).forEach(function (k) { frames[k].style.pointerEvents = 'none'; });
    function mv(ev) { S.w = Math.round(window.innerWidth - ev.clientX); render(); }
    function up() { grip.removeEventListener('pointermove', mv); grip.removeEventListener('pointerup', up); Object.keys(frames).forEach(function (k) { frames[k].style.pointerEvents = ''; }); save(); }
    grip.addEventListener('pointermove', mv); grip.addEventListener('pointerup', up);
  });
  // in full-screen (the reading desk), keep the button and the lab inside the full-screen element
  document.addEventListener('fullscreenchange', function () {
    var host = document.fullscreenElement || document.body;
    host.appendChild(panel); host.appendChild(btn);
  });
  window.addEventListener('resize', function () { document.documentElement.style.setProperty('--wlf-w', width() + 'px'); document.documentElement.classList.toggle('wlf-narrow', window.innerWidth - width() < 1000); });
  render();
})();
