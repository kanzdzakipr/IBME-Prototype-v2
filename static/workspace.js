/* Workspace navigation and view controls. No operational records are written. */
(() => {
  'use strict';
  if (window.IBMEWorkspaceReady) return;
  window.IBMEWorkspaceReady = true;

  const body = document.body;
  const isBim = body.dataset.workspacePage === 'bim' || body.classList.contains('ibme-bim-page');
  const STORAGE_KEY = 'ibme.workspace.v1';
  const panels = ['browser', 'properties', 'dock'];
  const panelNames = {browser: 'elemen', properties: 'properti', dock: 'hasil'};
  function mobileViewport() {
    try {
      if (typeof window.matchMedia === 'function') return window.matchMedia('(max-width: 760px)').matches;
    } catch (_) {}
    return typeof window.innerWidth === 'number' && window.innerWidth <= 760;
  }
  let stored = {};
  let resizeTimer;
  const chrome = document.getElementById('workspaceChrome');
  function measureChrome() {
    if (!chrome) return false;
    const height = Math.ceil(chrome.getBoundingClientRect().height);
    const next = height + 'px';
    if (body.style.getPropertyValue('--workspace-chrome-height') === next) return false;
    body.style.setProperty('--workspace-chrome-height', next);
    return true;
  }
  try {
    const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    if (value && typeof value === 'object' && !Array.isArray(value)) stored = value;
  } catch (_) { /* Storage is optional, including in private browser sessions. */ }

  function resizeView() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      measureChrome();
      window.dispatchEvent(new Event('resize'));
      let viewer = window.forgeViewer;
      // The legacy BIM page declares its viewer with top-level let.
      try { if (!viewer && typeof forgeViewer !== 'undefined') viewer = forgeViewer; } catch (_) {}
      if (viewer && typeof viewer.resize === 'function') {
        try { viewer.resize(); } catch (_) { /* A viewer may still be initializing. */ }
      }
    }, 180);
  }

  function persist() {
    const state = {};
    panels.forEach(name => { state[name] = body.classList.contains('ibme-hide-' + name); });
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (_) {}
  }

  function syncControls() {
    document.querySelectorAll('[data-panel-toggle]').forEach(button => {
      const name = button.dataset.panelToggle;
      if (!panels.includes(name)) return;
      const mobilePanel = mobileViewport() && name !== 'dock';
      const visible = !body.classList.contains('ibme-focus-mode') && (mobilePanel
        ? body.classList.contains('ibme-mobile-' + name)
        : !body.classList.contains('ibme-hide-' + name));
      button.setAttribute('aria-pressed', String(visible));
      button.setAttribute('aria-expanded', String(visible));
      const label = (visible ? 'Sembunyikan' : 'Tampilkan') + ' panel ' + panelNames[name];
      button.title = label;
      button.setAttribute('aria-label', label);
    });
    document.querySelectorAll('[data-workspace-action="focus"]').forEach(button => {
      const focused = body.classList.contains('ibme-focus-mode');
      button.setAttribute('aria-pressed', String(focused));
      button.title = focused ? 'Kembalikan panel ruang kerja' : 'Maksimalkan area model';
      button.setAttribute('aria-label', button.title);
    });
    document.querySelectorAll('[data-workspace-action="fullscreen"]').forEach(button => {
      const full = Boolean(document.fullscreenElement);
      button.setAttribute('aria-pressed', String(full));
      button.title = full ? 'Keluar dari layar penuh' : 'Buka layar penuh';
      button.setAttribute('aria-label', button.title);
    });
  }

  if (isBim) {
    panels.forEach(name => {
      if (typeof stored[name] === 'boolean') body.classList.toggle('ibme-hide-' + name, stored[name]);
    });
  }

  document.querySelectorAll('[data-panel-toggle]').forEach(button => {
    button.addEventListener('click', () => {
      if (!isBim || !panels.includes(button.dataset.panelToggle)) return;
      body.classList.remove('ibme-focus-mode');
      const name = button.dataset.panelToggle;
      if (mobileViewport() && name !== 'dock') {
        const showing = body.classList.toggle('ibme-mobile-' + name);
        if (showing) body.classList.remove('ibme-mobile-' + (name === 'browser' ? 'properties' : 'browser'));
      } else {
        body.classList.toggle('ibme-hide-' + name);
        persist();
      }
      syncControls();
      resizeView();
    });
  });
  document.querySelectorAll('[data-workspace-action="focus"]').forEach(button => {
    button.addEventListener('click', () => {
      if (!isBim) return;
      body.classList.toggle('ibme-focus-mode');
      if (body.classList.contains('ibme-focus-mode')) {
        body.classList.remove('ibme-mobile-browser');
        body.classList.remove('ibme-mobile-properties');
      }
      syncControls();
      resizeView();
    });
  });
  document.querySelectorAll('[data-workspace-action="fullscreen"]').forEach(button => {
    button.addEventListener('click', async () => {
      try {
        if (document.fullscreenElement && typeof document.exitFullscreen === 'function') {
          await document.exitFullscreen();
        } else if (typeof document.documentElement.requestFullscreen === 'function') {
          await document.documentElement.requestFullscreen();
        } else if (typeof window.showToast === 'function') {
          window.showToast('Gunakan F11 untuk membuka layar penuh.', 'info');
        }
      } catch (_) {
        if (typeof window.showToast === 'function') window.showToast('Layar penuh tidak diizinkan browser. Gunakan F11.', 'info');
      }
      syncControls();
      resizeView();
    });
  });
  document.addEventListener('fullscreenchange', () => { syncControls(); resizeView(); });
  measureChrome();
  if (chrome && typeof ResizeObserver === 'function') {
    const chromeObserver = new ResizeObserver(() => { if (measureChrome()) resizeView(); });
    chromeObserver.observe(chrome);
  }
  window.addEventListener('resize', () => { measureChrome(); syncControls(); });

  const dialog = document.getElementById('workspaceSearchDialog');
  const input = document.getElementById('workspaceSearchInput');
  const results = document.getElementById('workspaceSearchResults');
  const opener = document.getElementById('workspaceSearchOpen');
  let previousFocus = null;

  function navigationItems() {
    const seen = new Map();
    const items = [];
    document.querySelectorAll('a[data-workspace-link]').forEach(link => {
      const href = link.getAttribute('href');
      const label = (link.dataset.searchLabel || link.textContent || '').replace(/\s+/g, ' ').trim();
      const searchText = [link.textContent, link.dataset.searchLabel, link.dataset.searchHint,
        link.getAttribute('title'), link.getAttribute('aria-label')]
        .filter(value => typeof value === 'string').join(' ').replace(/\s+/g, ' ').trim().toLocaleLowerCase('id-ID');
      if (!href || !label) return;
      try {
        const url = new URL(href, window.location.href);
        if (!['http:', 'https:'].includes(url.protocol) || url.origin !== window.location.origin) return;
        if (/\/(logout|signout)(\/|$)/i.test(url.pathname)) return;
        const key = url.pathname + url.search + url.hash;
        if (seen.has(key)) {
          seen.get(key).searchText += ' ' + searchText;
          return;
        }
        const item = {href: key, label, searchText};
        seen.set(key, item);
        items.push(item);
      } catch (_) {}
    });
    return items;
  }

  function renderSearch() {
    if (!input || !results) return;
    const query = input.value.trim().toLocaleLowerCase('id-ID');
    const matches = navigationItems().filter(item => item.searchText.includes(query));
    results.replaceChildren();
    if (!matches.length) {
      const item = document.createElement('li');
      item.textContent = 'Tidak ada fitur yang cocok. Coba nama modul lain.';
      item.className = 'workspace-search-empty';
      results.append(item);
      return;
    }
    matches.forEach(item => {
      const row = document.createElement('li');
      const link = document.createElement('a');
      link.href = item.href;
      link.textContent = item.label;
      row.append(link);
      results.append(row);
    });
  }

  function openSearch() {
    if (!dialog || !input || !results) return false;
    previousFocus = document.activeElement;
    input.value = '';
    renderSearch();
    if (typeof dialog.showModal === 'function') {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute('open', '');
    }
    input.focus();
    return true;
  }
  function closeSearch() {
    if (!dialog) return;
    if (typeof dialog.close === 'function') dialog.close();
    else dialog.removeAttribute('open');
  }
  if (opener) opener.addEventListener('click', openSearch);
  if (input) {
    input.addEventListener('input', renderSearch);
    input.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        const first = results && results.querySelector('a');
        if (first) { event.preventDefault(); first.focus(); }
      } else if (event.key === 'Enter') {
        const first = results && results.querySelector('a');
        if (first) { event.preventDefault(); first.click(); }
      }
    });
  }
  if (dialog) {
    dialog.querySelectorAll('[data-workspace-search-close]').forEach(button => button.addEventListener('click', closeSearch));
    dialog.addEventListener('close', () => {
      if (previousFocus && previousFocus.isConnected && typeof previousFocus.focus === 'function') previousFocus.focus();
    });
  }

  if (body.classList.contains('ibme-embedded')) {
    const modulePaths = new Set([
      '/', '/dashboard', '/database', '/bim', '/inspeksi', '/drone-route',
      '/laser-scanner', '/agent-office', '/evidence-lab', '/ai-decision',
      '/risk-register', '/year-simulation', '/innovation-evaluation',
      '/testing-guide', '/prototype-guide', '/laporan', '/settings'
    ]);
    // Delegation also covers links created after an embedded module has loaded.
    document.addEventListener('click', event => {
      if (event.defaultPrevented || (typeof event.button === 'number' && event.button !== 0)
          || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const target = event.target instanceof Element ? event.target : event.target && event.target.parentElement;
      const link = target && target.closest('a[href]');
      if (!link || link.getAttribute('target') !== null || link.getAttribute('download') !== null) return;
      const href = (link.getAttribute('href') || '').trim();
      if (!href || href.startsWith('#')) return;
      try {
        const url = new URL(href, window.location.href);
        if (!['http:', 'https:'].includes(url.protocol) || url.origin !== window.location.origin
            || url.hash || !modulePaths.has(url.pathname)) return;
        link.setAttribute('target', '_top');
      } catch (_) { /* Leave malformed or non-navigation links unchanged. */ }
    }, true);
  }

  function modalVisible() {
    return [...document.querySelectorAll('dialog[open], [role="dialog"][aria-modal="true"]')]
      .some(element => element.getClientRects().length > 0);
  }
  document.addEventListener('keydown', event => {
    const target = event.target;
    const editing = target instanceof Element && (target.closest('input, textarea, select, [contenteditable="true"]') || target.isContentEditable);
    if ((event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === 'k') {
      if (!modalVisible() && openSearch()) event.preventDefault();
    } else if (event.key === '/' && !editing && !event.ctrlKey && !event.metaKey && !event.altKey) {
      if (!modalVisible() && openSearch()) event.preventDefault();
    } else if (event.key === 'Escape' && !editing && !modalVisible()) {
      let changed = false;
      if (mobileViewport()) {
        ['browser', 'properties'].forEach(name => {
          if (body.classList.contains('ibme-mobile-' + name)) {
            body.classList.remove('ibme-mobile-' + name);
            changed = true;
          }
        });
      }
      if (body.classList.contains('ibme-focus-mode')) {
        body.classList.remove('ibme-focus-mode');
        changed = true;
      }
      if (changed) { syncControls(); resizeView(); }
    }
  });

  syncControls();
})();
