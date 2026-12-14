/* XU Ecosystem Shared Shell Runtime (v1)
 * Cross-subdomain theme/lang cookie sync, ecosystem switcher, and federated Cmd+K search.
 */
(function () {
  var THEME_KEY = 'xu-theme';
  var LANG_KEY = 'xu-lang';
  var ECO_CACHE_KEY = 'xu-ecosystem-v1';

  function cookieDomainAttr() {
    var host = (window.location && window.location.hostname) || '';
    if (host === 'xulang.org' || host.endsWith('.xulang.org')) {
      return '; Domain=.xulang.org; Secure';
    }
    return '';
  }

  function readCookie(name) {
    try {
      var escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      var m = (document.cookie || '').match(new RegExp('(?:^|;\\s*)' + escaped + '=([^;]+)'));
      return m ? decodeURIComponent(m[1]) : '';
    } catch (_) {
      return '';
    }
  }

  function writeCookie(name, value) {
    var dom = cookieDomainAttr();
    try {
      if (dom) {
        document.cookie = name + '=; Max-Age=0; Path=/; SameSite=Lax';
      }
      document.cookie = name + '=' + encodeURIComponent(value) +
        '; Path=/; Max-Age=31536000; SameSite=Lax' + dom;
    } catch (_) {}
  }

  function saveTheme(theme) {
    try { localStorage.setItem(THEME_KEY, theme); } catch (_) {}
    writeCookie(THEME_KEY, theme);
  }

  function saveLang(lang) {
    try { localStorage.setItem(LANG_KEY, lang); } catch (_) {}
    writeCookie(LANG_KEY, lang);
  }

  function currentLang() {
    var htmlLang = (document.documentElement.getAttribute('lang') || 'en').toLowerCase();
    return htmlLang.startsWith('zh') ? 'zh' : 'en';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    var btn = document.getElementById('xu-theme-toggle');
    if (btn) {
      var isZh = currentLang() === 'zh';
      var isLight = theme === 'light';
      btn.setAttribute('aria-pressed', String(isLight));
      btn.setAttribute('aria-label', isZh ? (isLight ? '切换暗色模式' : '切换亮色模式') : (isLight ? 'Switch to dark theme' : 'Switch to light theme'));
      var lbl = btn.querySelector('.xu-theme-icon');
      if (lbl) lbl.textContent = isLight ? '☀' : '☾';
      var txt = btn.querySelector('.xu-ctl-label');
      if (txt) txt.textContent = isZh ? (isLight ? '浅色' : '深色') : (isLight ? 'Light' : 'Dark');
    }
  }

  // Initial theme reconciliation (cookie takes priority over origin localStorage for cross-subdomain sync)
  var cookieTheme = readCookie(THEME_KEY);
  var lsTheme = '';
  try { lsTheme = localStorage.getItem(THEME_KEY) || ''; } catch (_) {}
  var reconciledTheme = (cookieTheme === 'light' || cookieTheme === 'dark') ? cookieTheme : ((lsTheme === 'light' || lsTheme === 'dark') ? lsTheme : '');
  if (reconciledTheme && document.documentElement.getAttribute('data-theme') !== reconciledTheme) {
    applyTheme(reconciledTheme);
  } else if (document.documentElement.getAttribute('data-theme') !== 'light' && document.documentElement.getAttribute('data-theme') !== 'dark') {
    applyTheme(reconciledTheme || 'dark');
  }
  if (cookieTheme === 'light' || cookieTheme === 'dark') {
    try { localStorage.setItem(THEME_KEY, cookieTheme); } catch (_) {}
  }

  window.addEventListener('pageshow', function () {
    var ct = readCookie(THEME_KEY);
    if ((ct === 'light' || ct === 'dark') && document.documentElement.getAttribute('data-theme') !== ct) {
      try { localStorage.setItem(THEME_KEY, ct); } catch (_) {}
      applyTheme(ct);
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    applyTheme(document.documentElement.getAttribute('data-theme') || 'dark');

    var themeBtn = document.getElementById('xu-theme-toggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', function () {
        var next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
        saveTheme(next);
        applyTheme(next);
      });
    }

    var langBtn = document.getElementById('xu-lang-toggle');
    if (langBtn) {
      langBtn.addEventListener('click', function () {
        var target = langBtn.getAttribute('data-lang') || (currentLang() === 'zh' ? 'en' : 'zh');
        saveLang(target);
      });
    }

    // Mobile drawer
    var mobBtn = document.getElementById('xu-mobile-toggle');
    var drawer = document.getElementById('xu-mobile-drawer');
    if (mobBtn && drawer) {
      mobBtn.addEventListener('click', function () {
        var open = drawer.hidden;
        drawer.hidden = !open;
        mobBtn.setAttribute('aria-expanded', String(open));
      });
    }

    // Ecosystem Switcher dropdown + live version refresh
    var ecoBtn = document.getElementById('xu-eco-btn');
    var ecoMenu = document.getElementById('xu-eco-menu');
    if (ecoBtn && ecoMenu) {
      function setEco(open) {
        ecoMenu.hidden = !open;
        ecoBtn.setAttribute('aria-expanded', String(open));
      }
      ecoBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        setEco(ecoMenu.hidden);
      });
      document.addEventListener('click', function (e) {
        if (!ecoMenu.hidden && !ecoMenu.contains(e.target) && !ecoBtn.contains(e.target)) {
          setEco(false);
        }
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !ecoMenu.hidden) {
          setEco(false);
          ecoBtn.focus();
        }
      });

      function hydrateVersions(eco) {
        if (!eco || !Array.isArray(eco.sites)) return;
        eco.sites.forEach(function (site) {
          if (!site.id || !site.version) return;
          var el = ecoMenu.querySelector('[data-eco-ver="' + site.id + '"]');
          if (el) el.textContent = 'v' + site.version;
        });
      }

      try {
        var cached = sessionStorage.getItem(ECO_CACHE_KEY);
        if (cached) hydrateVersions(JSON.parse(cached));
      } catch (_) {}

      if (typeof window.fetch === 'function') {
        window.fetch('https://xulang.org/ecosystem.json', { mode: 'cors' })
          .then(function (r) { return r && r.ok ? r.json() : null; })
          .then(function (data) {
            if (!data || !Array.isArray(data.sites)) return;
            hydrateVersions(data);
            try { sessionStorage.setItem(ECO_CACHE_KEY, JSON.stringify(data)); } catch (_) {}
          })
          .catch(function () {});
      }
    }

    // Federated Cmd+K / Ctrl+K Search
    var searchBtn = document.getElementById('xu-search-btn');
    if (searchBtn && typeof HTMLDialogElement === 'function') {
      var isZh = currentLang() === 'zh';
      var siteId = document.documentElement.getAttribute('data-product') || 'site';
      var dialog = document.createElement('dialog');
      dialog.className = 'xu-search-dialog';
      dialog.setAttribute('aria-label', isZh ? '全局生态搜索' : 'Global ecosystem search');
      dialog.innerHTML =
        '<div class="xu-search-head">' +
        '<input type="search" id="xu-search-input" autocomplete="off" spellcheck="false" placeholder="' +
        (isZh ? '搜索当前站点文档、标准库与 Xu 全生态…' : 'Search this site, Xu docs, APIs & ecosystem…') + '">' +
        '<button type="button" class="xu-ctl-btn" data-close>Esc</button>' +
        '</div>' +
        '<div class="xu-search-scopes">' +
        '<button type="button" class="is-active" data-scope="all">' + (isZh ? '全部' : 'All') + '</button>' +
        '<button type="button" data-scope="local">' + (isZh ? '当前站' : 'This site') + '</button>' +
        '<button type="button" data-scope="ecosystem">' + (isZh ? '全生态' : 'Ecosystem') + '</button>' +
        '<button type="button" data-scope="doc">' + (isZh ? '文档' : 'Docs') + '</button>' +
        '</div>' +
        '<ul class="xu-search-results" id="xu-search-results"></ul>';
      document.body.appendChild(dialog);

      var input = dialog.querySelector('#xu-search-input');
      var list = dialog.querySelector('#xu-search-results');
      var scopeBtns = dialog.querySelectorAll('.xu-search-scopes button');
      var scope = 'all';
      var selected = 0;
      var entries = [];
      var loaded = false;

      function loadIndexes() {
        if (loaded || typeof window.fetch !== 'function') return;
        loaded = true;
        var lang = isZh ? 'zh' : 'en';
        var localReq = window.fetch('/search-index-' + lang + '.json')
          .then(function (r) { return r && r.ok ? r.json() : []; })
          .catch(function () { return []; });
        var hubReq = window.fetch('https://xulang.org/search-index-' + lang + '.json', { mode: 'cors' })
          .then(function (r) { return r && r.ok ? r.json() : []; })
          .catch(function () { return []; });
        Promise.all([localReq, hubReq]).then(function (res) {
          var seen = Object.create(null);
          var merged = [];
          (res[0] || []).forEach(function (item) {
            item._local = true;
            var key = (item.href || '') + '|' + (item.title || '');
            if (!seen[key]) { seen[key] = true; merged.push(item); }
          });
          (res[1] || []).forEach(function (item) {
            if (!item || !item.href) return;
            var href = item.href.indexOf('http') === 0 ? item.href : ('https://xulang.org' + (item.href.charAt(0) === '/' ? '' : '/') + item.href);
            var copy = { title: item.title, desc: item.desc, category: item.category, site: item.site || 'XU', href: href, _local: false };
            var key = copy.href + '|' + copy.title;
            if (!seen[key]) { seen[key] = true; merged.push(copy); }
          });
          entries = merged;
          renderResults();
        });
      }

      function renderResults() {
        var q = (input.value || '').trim().toLowerCase();
        var terms = q ? q.split(/\s+/) : [];
        var filtered = entries.filter(function (e) {
          if (scope === 'local' && !e._local) return false;
          if (scope === 'ecosystem' && e.category !== 'ecosystem' && e._local) return false;
          if (scope === 'doc' && e.category !== 'doc') return false;
          if (!terms.length) return true;
          var hay = ((e.title || '') + ' ' + (e.desc || '') + ' ' + (e.site || '') + ' ' + (e.href || '')).toLowerCase();
          return terms.every(function (t) { return hay.indexOf(t) !== -1; });
        }).slice(0, 28);

        list.replaceChildren();
        if (!filtered.length) {
          var empty = document.createElement('li');
          empty.className = 'xu-search-empty';
          empty.textContent = isZh ? '未找到匹配结果。' : 'No matching results.';
          list.appendChild(empty);
          selected = -1;
          return;
        }
        selected = 0;
        filtered.forEach(function (item, idx) {
          var li = document.createElement('li');
          if (idx === 0) li.classList.add('is-selected');
          var a = document.createElement('a');
          a.href = item.href;
          var top = document.createElement('div');
          top.className = 'xu-search-row-top';
          var badge = document.createElement('span');
          badge.className = 'xu-search-badge';
          badge.textContent = item.site || (item._local ? siteId.toUpperCase() : 'XU');
          var title = document.createElement('span');
          title.className = 'xu-search-title';
          title.textContent = item.title || item.href;
          top.appendChild(badge);
          top.appendChild(title);
          var desc = document.createElement('div');
          desc.className = 'xu-search-desc';
          desc.textContent = item.desc || '';
          a.appendChild(top);
          a.appendChild(desc);
          a.addEventListener('click', function () { dialog.close(); });
          li.appendChild(a);
          list.appendChild(li);
        });
      }

      function openSearch() {
        loadIndexes();
        if (!dialog.open) dialog.showModal();
        renderResults();
        input.focus();
      }

      searchBtn.addEventListener('click', openSearch);
      dialog.querySelector('[data-close]').addEventListener('click', function () { dialog.close(); });
      dialog.addEventListener('click', function (e) { if (e.target === dialog) dialog.close(); });
      input.addEventListener('input', renderResults);
      scopeBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
          scope = btn.getAttribute('data-scope') || 'all';
          scopeBtns.forEach(function (b) { b.classList.toggle('is-active', b === btn); });
          renderResults();
        });
      });
      input.addEventListener('keydown', function (e) {
        var items = list.querySelectorAll('li a');
        if (!items.length) return;
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          selected = (selected + 1) % items.length;
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          selected = (selected - 1 + items.length) % items.length;
        } else if (e.key === 'Enter' && selected >= 0 && items[selected]) {
          e.preventDefault();
          items[selected].click();
          return;
        } else {
          return;
        }
        list.querySelectorAll('li').forEach(function (li, i) { li.classList.toggle('is-selected', i === selected); });
      });
      document.addEventListener('keydown', function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
          e.preventDefault();
          openSearch();
        }
      });
    }

    // Showcase tab switcher (accessible keyboard + click)
    document.querySelectorAll('[data-xu-tabs]').forEach(function (root) {
      var tabs = Array.prototype.slice.call(root.querySelectorAll('[role="tab"]'));
      var panels = Array.prototype.slice.call(root.querySelectorAll('[role="tabpanel"]'));
      if (!tabs.length) return;
      function activate(tab, moveFocus) {
        var targetId = tab.getAttribute('data-tab-target');
        tabs.forEach(function (t) {
          var on = t === tab;
          t.setAttribute('aria-selected', on ? 'true' : 'false');
          t.setAttribute('tabindex', on ? '0' : '-1');
        });
        panels.forEach(function (p) {
          p.hidden = p.id !== targetId;
        });
        if (moveFocus) tab.focus();
      }
      tabs.forEach(function (tab, idx) {
        tab.addEventListener('click', function () { activate(tab, false); });
        tab.addEventListener('keydown', function (e) {
          if (e.key === 'ArrowRight') {
            e.preventDefault();
            activate(tabs[(idx + 1) % tabs.length], true);
          } else if (e.key === 'ArrowLeft') {
            e.preventDefault();
            activate(tabs[(idx - 1 + tabs.length) % tabs.length], true);
          }
        });
      });
    });
  });
})();
