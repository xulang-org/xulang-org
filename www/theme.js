(function () {
  // Language choice is independent of theme. Only an unprefixed home visit is automatic.
  var languageKey = 'xu-lang';
  var locationURL = new URL(window.location.href);
  var script = document.currentScript;
  var base = script ? new URL(script.src, window.location.href).pathname.replace(/\/theme\.js$/, '') : '';
  var supportedLangs = ['en', 'zh', 'zh-tw', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'pt-br'];
  function validLanguage(value) { return supportedLangs.indexOf(value) !== -1; }
  function cookieDomainAttr() {
    var host = (window.location && window.location.hostname) || '';
    if (host === 'xulang.org' || host.endsWith('.xulang.org')) {
      return '; Domain=.xulang.org; Secure';
    }
    return '';
  }
  function saveLanguage(value) {
    var dom = cookieDomainAttr();
    try { localStorage.setItem(languageKey, value); } catch (e) {}
    try {
      if (dom) {
        document.cookie = languageKey + '=; Max-Age=0; Path=/; SameSite=Lax';
      }
      document.cookie = languageKey + '=' + value + '; Max-Age=31536000; Path=' + (dom ? '/' : (base || '/')) + '; SameSite=Lax' + dom;
    } catch (e) {}
  }
  var cookieLang = '';
  try {
    var cookieMatch = (document.cookie || '').match(/(?:^|;\s*)xu-lang=(en|zh|zh-tw|ja|ko|es|fr|de|ru|pt-br)(?:;|$)/);
    cookieLang = cookieMatch ? cookieMatch[1] : '';
  } catch (e) {}
  var lsLang = '';
  try { lsLang = localStorage.getItem(languageKey) || ''; } catch (e) {}
  var preference = validLanguage(cookieLang) ? cookieLang : (validLanguage(lsLang) ? lsLang : '');
  if (validLanguage(cookieLang)) {
    try { localStorage.setItem(languageKey, cookieLang); } catch (e) {}
  }
  // Explicit links also work when both persistence mechanisms are blocked.
  var explicit = locationURL.searchParams.get('lang');
  if (validLanguage(explicit)) {
    preference = explicit;
    saveLanguage(explicit);
  }
  var homePath = locationURL.pathname.replace(/\/+$/, '') || '/';
  if (homePath === (base || '/') && preference !== 'en') {
    if (preference === 'zh' || (!preference && /^zh(?:-cn|-hans)?$/i.test(navigator.language || ''))) {
      window.location.replace(base + '/zh/' + locationURL.search + locationURL.hash);
    } else if (preference === 'ru' || (!preference && /^ru(?:-[a-z]+)?$/i.test(navigator.language || ''))) {
      window.location.replace(base + '/ru/' + locationURL.search + locationURL.hash);
    } else if (preference && preference !== 'en' && validLanguage(preference)) {
      window.location.replace(base + '/' + preference + '/' + locationURL.search + locationURL.hash);
    }
  }

  var key = 'xu-theme';
  var cookieThemeVal = '';
  try {
    var themeCookie = (document.cookie || '').match(/(?:^|;\s*)xu-theme=(light|dark)(?:;|$)/);
    if (themeCookie) cookieThemeVal = themeCookie[1];
  } catch (e) {}
  var lsThemeVal = '';
  try {
    lsThemeVal = localStorage.getItem(key) || '';
  } catch (e) {}
  var savedTheme = (cookieThemeVal === 'light' || cookieThemeVal === 'dark') ? cookieThemeVal : lsThemeVal;
  if (cookieThemeVal === 'light' || cookieThemeVal === 'dark') {
    try { localStorage.setItem(key, cookieThemeVal); } catch (e) {}
  }
  var hasSavedTheme = savedTheme === 'light' || savedTheme === 'dark';
  var initialTheme = hasSavedTheme ? savedTheme : 'light';
  var syncThemeBtn = null;

  function saveThemeCookie(next) {
    var dom = cookieDomainAttr();
    try {
      if (dom) {
        document.cookie = key + '=; Max-Age=0; Path=/; SameSite=Lax';
      }
      document.cookie = key + '=' + next + '; Max-Age=31536000; Path=/; SameSite=Lax' + dom;
    } catch (e) {}
  }

  function applyTheme(next) {
    if (document.documentElement && typeof document.documentElement.setAttribute === 'function') {
      document.documentElement.setAttribute('data-theme', next);
    }
    if (typeof syncThemeBtn === 'function') {
      syncThemeBtn();
    }
  }

  applyTheme(initialTheme);
  if (window && typeof window.addEventListener === 'function') {
    window.addEventListener('pageshow', function () {
      try {
        var m = (document.cookie || '').match(/(?:^|;\s*)xu-theme=(light|dark)(?:;|$)/);
        if (m && (m[1] === 'light' || m[1] === 'dark')) {
          localStorage.setItem(key, m[1]);
          applyTheme(m[1]);
        }
      } catch (e) {}
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    var languageSwitch = document.getElementById('language-switch');
    if (languageSwitch) {
      languageSwitch.addEventListener('click', function () {
        var h = languageSwitch.getAttribute('hreflang');
        var choice = h === 'en' ? 'en' : (h === 'ru' ? 'ru' : 'zh');
        saveLanguage(choice);
      });
      var destination = new URL(languageSwitch.href, window.location.href);
      var h = languageSwitch.getAttribute('hreflang');
      destination.searchParams.set('lang', h === 'en' ? 'en' : (h === 'ru' ? 'ru' : 'zh'));
      languageSwitch.href = destination.href;
    }

    var langOpts = document.querySelectorAll('.lang-opt');
    langOpts.forEach(function (opt) {
      opt.addEventListener('click', function () {
        var h = opt.getAttribute('hreflang') || 'en';
        var lang = h === 'zh-CN' ? 'zh' : h.toLowerCase();
        saveLanguage(lang);
      });
    });

    // Theme toggle
    var themeBtn = document.getElementById('theme-toggle-btn');
    if (themeBtn) {
      syncThemeBtn = function () {
        var light = document.documentElement.getAttribute('data-theme') === 'light';
        themeBtn.innerHTML = light
          ? '<i class="xi xi-sun xi-gold"></i> <span>Light</span>'
          : '<i class="xi xi-moon"></i> <span>Dark</span>';
        themeBtn.setAttribute('aria-pressed', String(light));
      };
      themeBtn.addEventListener('click', function () {
        var current = document.documentElement.getAttribute('data-theme') || 'light';
        var next = current === 'light' ? 'dark' : 'light';
        try { localStorage.setItem(key, next); } catch (e) {}
        saveThemeCookie(next);
        applyTheme(next);
      });
      syncThemeBtn();
    }

    // Mobile navigation toggle
    var menuBtn = document.getElementById('mobile-menu-btn');
    var scrim = document.getElementById('mobile-nav-scrim');
    var siteNav = document.getElementById('site-nav');
    if (menuBtn && siteNav) {
      function setMenu(open) {
        var isOpen = typeof open === 'boolean' ? open : !document.body.classList.contains('mobile-nav-open');
        document.body.classList.toggle('mobile-nav-open', isOpen);
        menuBtn.setAttribute('aria-expanded', String(isOpen));
        menuBtn.innerHTML = isOpen
          ? '<i class="xi xi-close"></i>'
          : '<i class="xi xi-menu"></i>';
      }
      menuBtn.addEventListener('click', function () { setMenu(); });
      if (scrim) {
        scrim.addEventListener('click', function () { setMenu(false); });
      }
      siteNav.querySelectorAll('a').forEach(function (link) {
        link.addEventListener('click', function () { setMenu(false); });
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && document.body.classList.contains('mobile-nav-open')) {
          setMenu(false);
        }
      });
      window.addEventListener('resize', function () {
        if (window.innerWidth > 1100 && document.body.classList.contains('mobile-nav-open')) {
          setMenu(false);
        }
      });
    }

    // Initialize code block copy and run toolbars
    initCodeToolbars();

    // Fragment links reveal examples and FAQ answers, including bookmarks.
    function revealLinkedDetails() {
      var hash = window.location.hash || '';
      if (!hash) return;
      var target = document.getElementById(hash.slice(1));
      if (target && target.classList && (target.classList.contains('api-example') || target.classList.contains('faq-item'))) {
        target.open = true;
        if (target.classList.add) target.classList.add('is-target');
        if (typeof setTimeout === 'function') {
          setTimeout(function () {
            if (target.scrollIntoView) {
              try {
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
              } catch (_) {
                target.scrollIntoView(true);
              }
            }
          }, 80);
          setTimeout(function () {
            if (target.classList.remove) target.classList.remove('is-target');
          }, 2500);
        }
      }
    }
    window.addEventListener('hashchange', revealLinkedDetails);
    revealLinkedDetails();

    // Initialize hero install tab switcher
    initHeroInstallTabs();

    // Initialize homepage capability atlas domain filters
    initCapabilityAtlas();

    // Initialize curated 3x2 pillars toggle on homepage
    initHomePillarsToggle();

    // Initialize FAQ search and category filters
    initFaq();

    // Initialize global search command palette
    initGlobalSearch();

    // Initialize ecosystem switcher dropdown
    initEcosystemSwitcher();

    // Initialize scroll reveal for [data-reveal] elements
    initScrollReveal();

    // Initialize interactive 6-platform homepage proof switcher
    initHomeProof();

    // Initialize platform recommendation highlight on download page
    initDownloadRecommendation();

    // Initialize document TOC scroll-spy
    initDocTocSpy();

    // Initialize sidebar quick filter & active-link scroll
    initSidebarNavigation();
  });

  function initSidebarNavigation() {
    if (typeof document === 'undefined' || typeof document.querySelector !== 'function') return;
    var side = document.querySelector('aside.side');
    if (!side) return;
    var sideDir = document.getElementById('side-directory');
    if (sideDir && typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
      var sideMedia = window.matchMedia('(max-width: 860px)');
      function syncSideDirectory() {
        sideDir.open = !sideMedia.matches;
      }
      syncSideDirectory();
      if (typeof sideMedia.addEventListener === 'function') {
        sideMedia.addEventListener('change', syncSideDirectory);
      }
    }
    var content = side.querySelector('.side-content');

    // Restore sidebar scroll position across page navigations, then ensure active link is visible
    if (content) {
      var sideScope = document.getElementById('api-directory') ? 'api' : (window.location && /\/blog\b/.test(window.location.pathname) ? 'blog' : 'docs');
      var scrollKey = 'xu-side-scroll-' + sideScope;
      var saveSideScroll = function () {
        try {
          if (typeof sessionStorage !== 'undefined' && sessionStorage && content.clientHeight > 0) {
            sessionStorage.setItem(scrollKey, String(Math.max(0, Math.round(content.scrollTop || 0))));
          }
        } catch (_) {}
      };
      try {
        if (typeof sessionStorage !== 'undefined' && sessionStorage) {
          var savedTop = Number(sessionStorage.getItem(scrollKey));
          if (Number.isFinite(savedTop) && savedTop > 0) content.scrollTop = savedTop;
        }
      } catch (_) {}
      var scrollSaveTimer = null;
      content.addEventListener('scroll', function () {
        clearTimeout(scrollSaveTimer);
        scrollSaveTimer = setTimeout(saveSideScroll, 120);
      });
      content.addEventListener('click', function (event) {
        if (event && event.target && typeof event.target.closest === 'function' && event.target.closest('a[href]')) {
          saveSideScroll();
        }
      });
      if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
        window.addEventListener('pagehide', saveSideScroll);
      }

      var activeLink = content.querySelector('a.on[aria-current="page"]');
      if (activeLink && typeof activeLink.getBoundingClientRect === 'function') {
        var cRect = content.getBoundingClientRect();
        var aRect = activeLink.getBoundingClientRect();
        if (aRect.top < cRect.top + 12 || aRect.bottom > cRect.bottom - 12) {
          content.scrollTop += (aRect.top - cRect.top) - Math.max(40, (cRect.height - aRect.height) / 3);
        }
      }
    }

    var filterBox = side.querySelector('[data-side-filter]');
    if (!filterBox) return;
    filterBox.hidden = false;
    var input = filterBox.querySelector('.side-filter-input');
    var clearBtn = filterBox.querySelector('.side-filter-clear');
    var emptyHint = side.querySelector('.side-filter-empty');
    if (!input) return;

    var filtering = false;

    function snapshotState() {
      side.querySelectorAll('.side-group').forEach(function (g) {
        g.setAttribute('data-pre-open', g.classList.contains('is-open') ? '1' : '0');
        var badge = g.querySelector(':scope > button.side-h .side-badge');
        if (badge && !badge.hasAttribute('data-full-count')) {
          badge.setAttribute('data-full-count', badge.textContent);
        }
      });
      side.querySelectorAll('.side-api-bucket, .side-api-topic').forEach(function (d) {
        d.setAttribute('data-pre-open', d.open ? '1' : '0');
        var badge = d.querySelector(':scope > summary .side-badge');
        if (badge && !badge.hasAttribute('data-full-count')) {
          badge.setAttribute('data-full-count', badge.textContent);
        }
      });
    }

    function restoreState() {
      side.querySelectorAll('.side-group').forEach(function (g) {
        var wasOpen = g.getAttribute('data-pre-open') === '1';
        g.hidden = false;
        g.classList.toggle('is-open', wasOpen);
        var btn = g.querySelector('button.side-h');
        if (btn) btn.setAttribute('aria-expanded', String(wasOpen));
        var badge = g.querySelector(':scope > button.side-h .side-badge');
        if (badge && badge.hasAttribute('data-full-count')) {
          badge.textContent = badge.getAttribute('data-full-count');
        }
        g.querySelectorAll('.side-list li').forEach(function (li) { li.hidden = false; });
      });
      side.querySelectorAll('.side-api-bucket, .side-api-topic').forEach(function (d) {
        d.hidden = false;
        d.open = d.getAttribute('data-pre-open') === '1';
        var badge = d.querySelector(':scope > summary .side-badge');
        if (badge && badge.hasAttribute('data-full-count')) {
          badge.textContent = badge.getAttribute('data-full-count');
        }
      });
      side.querySelectorAll('.side-api-links li, .side-api-index li').forEach(function (li) {
        li.hidden = false;
      });
      if (emptyHint) emptyHint.hidden = true;
    }

    function applyFilter() {
      var raw = input.value.trim();
      if (clearBtn) clearBtn.hidden = !raw;
      if (!raw) {
        if (filtering) {
          restoreState();
          filtering = false;
        }
        return;
      }
      if (!filtering) {
        snapshotState();
        filtering = true;
      }
      var terms = raw.toLowerCase().replace(/^#+/, '').split(/\s+/).filter(Boolean);
      var totalMatches = 0;

      function matches(text, href) {
        var hay = (text + ' ' + href).toLowerCase();
        return terms.every(function (t) { return hay.indexOf(t) !== -1; });
      }

      side.querySelectorAll('.side-group').forEach(function (g) {
        var groupTitle = (g.querySelector('.side-h-title') || {}).textContent || '';
        var groupHits = 0;
        g.querySelectorAll('.side-list li').forEach(function (li) {
          var a = li.querySelector('a');
          var ok = a && matches(a.textContent + ' ' + groupTitle, a.getAttribute('href') || '');
          li.hidden = !ok;
          if (ok) groupHits++;
        });
        g.hidden = groupHits === 0;
        if (groupHits > 0) {
          g.classList.add('is-open');
          var btn = g.querySelector('button.side-h');
          if (btn) btn.setAttribute('aria-expanded', 'true');
          var badge = g.querySelector(':scope > button.side-h .side-badge');
          if (badge) badge.textContent = String(groupHits);
        }
        totalMatches += groupHits;
      });

      side.querySelectorAll('.side-api-index li').forEach(function (li) {
        var a = li.querySelector('a');
        var ok = a && matches(a.textContent, a.getAttribute('href') || '');
        li.hidden = !ok;
        if (ok) totalMatches++;
      });

      side.querySelectorAll('.side-api-bucket').forEach(function (bucket) {
        var bucketTitle = (bucket.querySelector(':scope > summary') || {}).textContent || '';
        var bucketHits = 0;
        bucket.querySelectorAll('.side-api-topic').forEach(function (topic) {
          var topicTitle = (topic.querySelector(':scope > summary') || {}).textContent || '';
          var topicHits = 0;
          topic.querySelectorAll('.side-api-links li').forEach(function (li) {
            var a = li.querySelector('a');
            var ok = a && matches(a.textContent + ' ' + topicTitle + ' ' + bucketTitle, a.getAttribute('href') || '');
            li.hidden = !ok;
            if (ok) topicHits++;
          });
          topic.hidden = topicHits === 0;
          if (topicHits > 0) {
            topic.open = true;
            var tBadge = topic.querySelector(':scope > summary .side-badge');
            if (tBadge) tBadge.textContent = String(topicHits);
          }
          bucketHits += topicHits;
        });
        bucket.hidden = bucketHits === 0;
        if (bucketHits > 0) {
          bucket.open = true;
          var bBadge = bucket.querySelector(':scope > summary .side-badge');
          if (bBadge) bBadge.textContent = String(bucketHits);
        }
        totalMatches += bucketHits;
      });

      if (emptyHint) emptyHint.hidden = totalMatches > 0;
    }

    input.addEventListener('input', applyFilter);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && input.value) {
        e.preventDefault();
        input.value = '';
        applyFilter();
      }
    });
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        input.value = '';
        applyFilter();
        input.focus();
      });
    }
  }

  // 侧边栏菜单分组折叠/收起与滚动控制
  window.toggleSideGroup = function (btn) {
    var group = btn.closest('.side-group');
    if (!group) return;
    var isOpen = group.classList.toggle('is-open');
    btn.setAttribute('aria-expanded', String(isOpen));
  };

  window.toggleAllSideGroups = function (btn) {
    var side = btn.closest('.side');
    if (!side) return;
    var groups = side.querySelectorAll('.side-group');
    var apiGroups = side.querySelectorAll('.side-api-bucket, .side-api-topic');
    var allOpen = Array.from(groups).every(function (g) { return g.classList.contains('is-open'); }) &&
      Array.from(apiGroups).every(function (g) { return g.open; });
    var nextState = !allOpen;
    groups.forEach(function (g) {
      g.classList.toggle('is-open', nextState);
      var h = g.querySelector('button.side-h');
      if (h) h.setAttribute('aria-expanded', String(nextState));
    });
    apiGroups.forEach(function (g) { g.open = nextState; });
    side.querySelectorAll('.side-toggle-all-btn, .side-footer-btn').forEach(function (b) {
      if (b.querySelector('.xi-sliders')) b.setAttribute('data-expanded', String(nextState));
    });
  };

  window.scrollSideToTop = function (btn) {
    var side = btn.closest('.side');
    if (!side) return;
    var content = side.querySelector('.side-content') || side;
    content.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // Code blocks share an editable source buffer for copying and running.
  function initCodeToolbars() {
    var isEn = document.documentElement.lang === 'en';
    var copyText = isEn ? 'Copy' : '复制';
    var copiedText = isEn ? '✓ Copied' : '✓ 已复制';
    var runText = isEn ? 'Run' : '运行';
    var runTitle = isEn ? 'Run in the browser WASM subset (MIR interpreter)' : '在浏览器 WASM 子集中运行（MIR 解释器）';
    var resultId = 0;
    var editorId = 0;

    var WASM_SUBSET_IMPORTS = {
      playground: true,
      'ui/webgl': true,
      errors: true,
      'math/bits': true,
      ui: true,
      'ui/draw': true,
      'ui/widgets': true,
      'ui/layout': true,
      'ui/internal/codec': true,
      math: true,
      time: true,
      'unicode/utf8': true,
      unicode: true,
      strings: true,
      strconv: true
    };

    function stripCommentsAndStrings(value) {
      return value.replace(/\/\/[^\n]*|\/\*[\s\S]*?\*\/|"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|`[^`]*`/g, ' ');
    }

    function usesLocalOnlyFeatures(value) {
      var source = stripCommentsAndStrings(value);
      if (/\bunsafe\s*\{|\*raw\b/.test(source)) return true;
      var importRe = /(?:^|\n)\s*#([A-Za-z0-9_./-]+)(?:\s+as\s+[A-Za-z0-9_]+)?(?=[ \t]*(?:\n|$))/g;
      var match;
      while ((match = importRe.exec(source)) !== null) {
        if (!WASM_SUBSET_IMPORTS[match[1]]) return true;
      }
      return false;
    }

    function isCompleteProgram(value) {
      // Ignore comments and literals: mentioning an entry point is not defining it.
      var source = stripCommentsAndStrings(value);
      var entry = /(?:^|\n)\s*(?:pub\s+)?fn\s+main\s*\(\s*\)\s*(?:int\s*)?\{/.exec(source);
      if (!entry) return false;
      var mainBrace = entry.index + entry[0].length - 1;
      var depth = 0;
      for (var i = 0; i < source.length; i++) {
        if (i === mainBrace && depth !== 0) return false;
        if (source[i] === '{') depth++;
        if (source[i] === '}' && --depth < 0) return false;
      }
      return depth === 0;
    }

    function prepareCode(value) {
      return /(?:^|\n)\s*@main\b/.test(value) ? value : '@main\n\n' + value;
    }

    function detectBlockKind(pre, rawCode) {
      var code = pre.querySelector('code');
      var cls = ((code && code.className) || '') + ' ' + (pre.className || '');

      // Explicit class markers
      if (/\blang(?:uage)?-(?:sh|bash|shell|cmd)\b|\bblock-shell\b/.test(cls)) return 'shell';
      if (/\blang(?:uage)?-(?:c|cpp)\b|\bblock-c\b/.test(cls)) return 'c';
      if (/\blang(?:uage)?-json\b|\bblock-json\b/.test(cls)) return 'json';
      if (/\blang(?:uage)?-(?:xun|yaml)\b|\bblock-xun\b/.test(cls)) return 'xun';
      if (/\blang(?:uage)?-(?:diagram|ascii|tree)\b|\bblock-diagram\b/.test(cls)) return 'diagram';
      if (/\blang(?:uage)?-(?:output|console)\b|\bblock-output\b/.test(cls)) return 'output';
      if (/\bblock-api\b/.test(cls)) return 'api';
      if (/\blang(?:uage)?-xu\b|\bblock-xu\b/.test(cls)) return 'xu';

      if (pre.closest && pre.closest('.api-item')) return 'api';

      var lines = rawCode.split('\n');
      var firstLine = lines[0].trim();

      // Check for preceding output indicator in DOM if possible
      var parent = pre.parentNode;
      var prev = pre.previousElementSibling;
      if (!prev && parent && parent.children) {
        var children = Array.prototype.slice.call(parent.children);
        var idx = children.indexOf(pre);
        if (idx > 0) prev = children[idx - 1];
      }
      if (prev && prev.textContent) {
        var prevText = prev.textContent.trim().toLowerCase();
        if (/^(?:运行输出|输出|output|stdout|stderr)$/i.test(prevText)) {
          return 'output';
        }
      }

      // 0. Explicit or Heuristic CLI Help
      if (/\blang(?:uage)?-help\b|\bblock-help\b/.test(cls)) return 'help';
      if (/^(?:xu\s+help\b|xu\s+.*--help\b|usage:|用法:|subcommands:|options:)/i.test(firstLine)) {
        return 'help';
      }

      // Xu's standalone -> is continue, so recognize complete programs before
      // applying diagram heuristics. Explicit block markers still take priority.
      if (isCompleteProgram(rawCode)) return 'xu';

      // 1. ASCII Diagram / Layout / Flowchart / Tree / EBNF
      if (/^[+]{3,}|^[+]-+|^[|].*[|]$|^┌─|^└──|^├──/.test(firstLine)) {
        return 'diagram';
      }
      if (lines.filter(function (l) { return /^[+]-+[-+]+$/.test(l.trim()) || /^[|].*[|]$/.test(l.trim()); }).length >= 2) {
        return 'diagram';
      }
      if (lines.some(function (l) { return /^[ \t]*(?:↓|->|-->|=>|▼|▲)[ \t]*$/.test(l); })) {
        return 'diagram';
      }
      if (/^[A-Za-z0-9_.-]+\/(?:[ \t]*\n)?/.test(rawCode) && (rawCode.indexOf('├──') !== -1 || rawCode.indexOf('└──') !== -1)) {
        return 'diagram';
      }
      if (/^File\s*=\s*"@"/.test(rawCode) || (rawCode.indexOf('=') !== -1 && rawCode.indexOf('{') !== -1 && rawCode.indexOf('}') !== -1 && lines.some(function (l) { return /\.\s*$/.test(l.trim()); }))) {
        return 'diagram';
      }

      // 2. Command Output
      if (/^===\s*.*===\s*$/.test(firstLine) || /^(?:exit\s+\d+|output:\s*)/i.test(firstLine)) {
        return 'output';
      }
      if (/^[0-9\s]+$/.test(rawCode) && lines.length <= 6 && !lines.some(function (l) { return l.indexOf(';') !== -1 || l.indexOf('=') !== -1; })) {
        return 'output';
      }

      // 3. C / C++ Source Code
      if (/^#include\s+[<"]/.test(firstLine) || /\bXU_NATIVE_SYMBOL\b/.test(rawCode) || /\bxu_int\b/.test(rawCode)) {
        return 'c';
      }

      // 4. Shell / Terminal Commands
      // Note: Must match 'xu run main.xu'
      if (/^(?:xu\s+(?:run|build|test|fmt|check|doc|map|doctor|setup|install|get|init|up|update|env|--version|-v)|git\s+|curl\s+|irm\s+|wget\s+|python3?\s+|make\s+|cd\s+|mkdir\s+|clang\s+|gcc\s+|\$|npm\s+|brew\s+|cargo\s+|docker\s+|tar\s+|unzip\s+)/.test(firstLine) ||
          (lines.length === 1 && firstLine.startsWith('xu ')) ||
          /^XUPROXY=|^XU_|^export\s+/.test(firstLine)) {
        return 'shell';
      }
      if (/^#(?:\s+|$)/.test(firstLine) && lines.some(function (l) {
        return /^(?:xu\s+|python3?\s+|git\s+|curl\s+|make\s+|\$|cd\s+|clang\s+|gcc\s+)/.test(l.trim());
      })) {
        return 'shell';
      }

      // 5. JSON Manifest
      if ((firstLine === '{' || firstLine.startsWith('{')) && rawCode.endsWith('}') &&
          (rawCode.indexOf('"module"') !== -1 || rawCode.indexOf('"abi"') !== -1 || rawCode.indexOf('"slices"') !== -1)) {
        return 'json';
      }

      // 6. Xun Manifest (xu.xun)
      if (/^module:\s+/m.test(rawCode) && (rawCode.indexOf('native:') !== -1 || rawCode.indexOf('require:') !== -1 || rawCode.indexOf('version:') !== -1)) {
        return 'xun';
      }

      return 'xu';
    }

    var pres = document.querySelectorAll('main.doc pre, main.home pre, .api-item pre');
    pres.forEach(function (pre) {
      if ((pre.closest && (pre.closest('#bench-src-modal') || pre.closest('.code-window'))) || pre.classList.contains('xu-play-out') || pre.querySelector('.code-actions')) return;
      var code = pre.querySelector('code');
      if (!code) return;

      var rawCode = (code.textContent || '').trim();
      if (!rawCode) return;
      var editor = null;
      var editorHelp = null;
      function currentCode() { return editor ? editor.value : rawCode; }

      var kind = detectBlockKind(pre, rawCode);
      var isLocalOnly = kind === 'xu' && (!!pre.closest('.xu-local-only') || usesLocalOnlyFeatures(rawCode));
      // Project previews need every file; their explicit catalog link opens the
      // complete workspace. Running just the entry file would lose its helpers.
      var isProjectPreview = !!pre.closest('.xu-project-example');
      var isRunnable = kind === 'xu' && !isLocalOnly && !isProjectPreview && isCompleteProgram(rawCode);

      var kindMeta = {
        xu: { icon: 'xi-code xi-brand', title: isEn ? 'Xu Source' : 'Xu 代码', badge: isRunnable ? '<span class="code-badge">' + (isEn ? 'WASM subset' : 'WASM 子集') + '</span>' : '' },
        api: { icon: 'xi-interface xi-brand', title: isEn ? 'API Signature' : 'API 声明', badge: '<span class="code-badge">Xu</span>' },
        shell: { icon: 'xi-terminal', title: isEn ? 'Terminal' : '终端命令', badge: '<span class="code-badge terminal-badge">SHELL</span>' },
        help: { icon: 'xi-help-circle', title: isEn ? 'Command Help & Options' : '命令帮助与参数说明', badge: '<span class="code-badge help-badge">' + (isEn ? 'HELP' : '帮助') + '</span>' },
        diagram: { icon: 'xi-flow', title: isEn ? 'Specification & Architecture' : '结构与说明图示', badge: '<span class="code-badge diagram-badge">SPEC</span>' },
        output: { icon: 'xi-terminal-box', title: isEn ? 'Output' : '运行输出', badge: '<span class="code-badge output-badge">OUTPUT</span>' },
        c: { icon: 'xi-code', title: isEn ? 'C / C++ Source' : '原生 C 源码', badge: '<span class="code-badge">C/C++</span>' },
        json: { icon: 'xi-file-code', title: isEn ? 'JSON Manifest' : 'JSON 契约清单', badge: '<span class="code-badge">JSON</span>' },
        xun: { icon: 'xi-file-code', title: isEn ? 'xu.xun Manifest' : 'xu.xun 工程清单', badge: '<span class="code-badge">Xun</span>' }
      }[kind] || { icon: 'xi-code xi-brand', title: isEn ? 'Xu Source' : 'Xu 代码', badge: '' };

      var dotsHtml = kind === 'shell'
        ? '<span class="terminal-dots" aria-hidden="true"><span class="terminal-dot dot-red"></span><span class="terminal-dot dot-yellow"></span><span class="terminal-dot dot-green"></span></span>'
        : '';

      var titleHtml = dotsHtml + '<i class="xi ' + kindMeta.icon + '"></i> <span>' + kindMeta.title + '</span>' + (kindMeta.badge ? ' ' + kindMeta.badge : '');

      var wrapper = pre.closest('.code-block-wrapper');
      var header = null;

      if (!wrapper) {
        wrapper = document.createElement('div');
        wrapper.className = 'code-block-wrapper block-kind-' + kind;
        pre.parentNode.insertBefore(wrapper, pre);

        header = document.createElement('div');
        header.className = 'code-block-header';

        var titleSpan = document.createElement('span');
        titleSpan.className = 'code-block-header-title';
        titleSpan.innerHTML = titleHtml;
        header.appendChild(titleSpan);

        wrapper.appendChild(header);
        wrapper.appendChild(pre);
      } else {
        wrapper.classList.add('block-kind-' + kind);
        header = wrapper.querySelector('.code-block-header');
        if (!header) {
          header = document.createElement('div');
          header.className = 'code-block-header';
          wrapper.insertBefore(header, wrapper.firstChild);
        }
        var titleSpan = header.querySelector('.code-block-header-title');
        if (!titleSpan) {
          titleSpan = document.createElement('span');
          titleSpan.className = 'code-block-header-title';
          titleSpan.innerHTML = titleHtml;
          header.insertBefore(titleSpan, header.firstChild);
        }
      }

      if (header.querySelector('.code-actions')) return;

      if (isLocalOnly) {
        var localHelp = document.createElement('div');
        localHelp.className = 'code-editor-help code-local-help';
        localHelp.innerHTML = isEn
          ? '<span>Use the local Xu SDK with the complete project and its dependencies. From the project directory, run <code>xu run main.xu</code> (replace main.xu with the entry file).</span>'
          : '<span>使用本地 Xu SDK，保留完整工程及其依赖。在工程目录运行 <code>xu run main.xu</code>（将 main.xu 替换为入口文件）。</span>';
        wrapper.insertBefore(localHelp, pre);
      }

      var actions = document.createElement('div');
      actions.className = 'code-actions';

      var copyLabel = copyText;
      if (kind === 'shell') copyLabel = isEn ? 'Copy' : '复制命令';
      else if (kind === 'help') copyLabel = isEn ? 'Copy' : '复制说明';

      // 复制按钮
      var copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'code-action-btn code-copy-btn';
      copyBtn.innerHTML = '<i class="xi xi-copy"></i> <span>' + copyLabel + '</span>';
      copyBtn.title = kind === 'shell' ? (isEn ? 'Copy command' : '复制终端命令') : (isEn ? 'Copy code' : '复制代码');
      copyBtn.addEventListener('click', function () {
        navigator.clipboard.writeText(currentCode()).then(function () {
          copyBtn.classList.add('copied');
          copyBtn.innerHTML = '<i class="xi xi-check"></i> <span>' + copiedText + '</span>';
          setTimeout(function () {
            copyBtn.classList.remove('copied');
            copyBtn.innerHTML = '<i class="xi xi-copy"></i> <span>' + copyLabel + '</span>';
          }, 1500);
        });
      });
      actions.appendChild(copyBtn);

      // Only complete browser examples receive edit and run actions.
      if (isRunnable) {
        var editBtn = document.createElement('button');
        editBtn.type = 'button';
        editBtn.className = 'code-action-btn code-edit-btn';
        editBtn.innerHTML = '<i class="xi xi-edit"></i> <span>' + (isEn ? 'Edit' : '编辑') + '</span>';
        editBtn.title = isEn ? 'Edit code on this page' : '在当前页面编辑代码';
        editBtn.setAttribute('aria-pressed', 'false');
        editBtn.addEventListener('click', function () {
          if (!editor) {
            editor = document.createElement('textarea');
            editor.className = 'code-block-editor';
            editor.id = 'code-editor-' + (++editorId);
            editor.value = rawCode;
            editor.rows = Math.min(24, Math.max(6, rawCode.split('\n').length + 1));
            editor.spellcheck = false;
            editor.wrap = 'off';
            editor.hidden = true;
            editor.setAttribute('autocapitalize', 'off');
            editor.setAttribute('autocomplete', 'off');
            editor.setAttribute('aria-label', isEn ? 'Xu code editor' : 'Xu 代码编辑器');
            editorHelp = document.createElement('div');
            editorHelp.className = 'code-editor-help';
            editorHelp.id = editor.id + '-help';
            var isTouchScreen = typeof window !== 'undefined' && typeof window.innerWidth === 'number' && (window.innerWidth <= 640 || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || ''));
            editorHelp.innerHTML = '<i class="xi xi-info-circle"></i> <span>' +
              (isTouchScreen
                ? (isEn ? 'Run your changes with Run.' : '修改后点击「运行」。')
                : (isEn ? 'Run your changes with Run or Ctrl / Cmd + Enter.' : '修改后点击「运行」，或按 Ctrl / Cmd + Enter。')) +
              '</span>';
            editor.setAttribute('aria-describedby', editorHelp.id);
            editor.addEventListener('keydown', function (event) {
              if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
                event.preventDefault();
                if (!runBtn.disabled) runBtn.click();
              }
            });
            wrapper.insertBefore(editor, pre);
            wrapper.insertBefore(editorHelp, pre);
            editBtn.setAttribute('aria-controls', editor.id);
          }
          var editing = editor.hidden;
          editor.hidden = editorHelp.hidden = !editing;
          pre.hidden = editing;
          editBtn.setAttribute('aria-pressed', String(editing));
          editBtn.innerHTML = editing
            ? '<i class="xi xi-check"></i> <span>' + (isEn ? 'Done' : '完成') + '</span>'
            : '<i class="xi xi-edit"></i> <span>' + (isEn ? 'Edit' : '编辑') + '</span>';
          editBtn.title = editing ? (isEn ? 'Finish editing' : '完成编辑') : (isEn ? 'Edit code on this page' : '在当前页面编辑代码');
          if (editing) editor.focus();
          else if (code.textContent !== editor.value) code.textContent = editor.value;
        });
        actions.appendChild(editBtn);

        var runBtn = document.createElement('button');
        runBtn.type = 'button';
        runBtn.className = 'code-action-btn code-run-btn';
        runBtn.innerHTML = '<i class="xi xi-play"></i> <span>' + runText + '</span>';
        runBtn.title = runTitle;
        runBtn.setAttribute('aria-expanded', 'false');
        var runInline = null;
        var runSource = {value: ''};
        function prefetch() {
          if (window.XuPlay && typeof window.XuPlay.warmup === 'function') {
            window.XuPlay.warmup();
          }
        }
        runBtn.addEventListener('mouseenter', prefetch);
        runBtn.addEventListener('focus', prefetch);
        if (editBtn) {
          editBtn.addEventListener('mouseenter', prefetch);
          editBtn.addEventListener('focus', prefetch);
        }
        if (typeof window !== 'undefined' && typeof window.IntersectionObserver === 'function') {
          try {
            var observer = new window.IntersectionObserver(function (entries) {
              entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                  prefetch();
                  observer.unobserve(entry.target);
                }
              });
            }, {rootMargin: '200px 0px'});
            observer.observe(wrapper);
          } catch (_) {}
        }
        runBtn.addEventListener('click', function () {
          runSource.value = prepareCode(currentCode());
          if (!runInline) {
            var result = document.createElement('div');
            result.className = 'code-run-result';
            result.id = 'code-run-result-' + (++resultId);
            var resultHeader = document.createElement('div');
            resultHeader.className = 'code-run-result-header';
            var resultTitle = document.createElement('span');
            resultTitle.textContent = isEn ? 'Output' : '运行结果';
            var meta = document.createElement('span');
            meta.className = 'xu-play-meta';
            meta.setAttribute('role', 'status');
            resultHeader.appendChild(resultTitle);
            resultHeader.appendChild(meta);
            var output = document.createElement('pre');
            output.className = 'xu-play-out';
            output.setAttribute('aria-label', isEn ? 'Execution output' : '执行输出');
            output.setAttribute('aria-live', 'polite');
            output.tabIndex = 0;
            result.appendChild(resultHeader);
            result.appendChild(output);
            wrapper.appendChild(result);
            runBtn.setAttribute('aria-controls', result.id);
            runBtn.setAttribute('aria-expanded', 'true');

            runInline = window.XuPlay.bind({source: runSource, button: runBtn, output: output, meta: meta});
          }
          runInline();
        });
        actions.appendChild(runBtn);
      }

      header.appendChild(actions);
    });
  }

  function initHeroInstallTabs() {
    if (typeof document.querySelectorAll !== 'function') return;
    var installs = document.querySelectorAll('.hero-install');
    if (!installs || !installs.length) return;
    var isWin = /windows|win32|win64/i.test((typeof navigator !== 'undefined' && (navigator.userAgent || navigator.platform)) || '');
    installs.forEach(function (box) {
      if (!box || typeof box.querySelectorAll !== 'function') return;
      var tabs = box.querySelectorAll('.hero-install-tab');
      var panes = box.querySelectorAll('.hero-install-pane');
      if (!tabs || !panes) return;
      function switchTab(target) {
        tabs.forEach(function (tab) {
          var active = tab.getAttribute('data-tab') === target;
          tab.classList.toggle('is-active', active);
          tab.setAttribute('aria-selected', String(active));
        });
        panes.forEach(function (pane) {
          var active = pane.getAttribute('data-pane') === target;
          pane.classList.toggle('is-active', active);
        });
      }
      tabs.forEach(function (tab) {
        if (typeof tab.addEventListener === 'function') {
          tab.addEventListener('click', function () {
            var t = tab.getAttribute('data-tab');
            if (t) switchTab(t);
          });
        }
      });
      if (isWin) {
        switchTab('win');
      }
    });
  }

  function initHomePillarsToggle() {
    if (typeof document === 'undefined' || typeof document.querySelector !== 'function' || typeof document.createElement !== 'function') return;
    var pillarsEl = document.querySelector('main.home.home-index .pillars[data-layout="bento"]');
    if (!pillarsEl || typeof pillarsEl.querySelectorAll !== 'function') return;
    var cards = Array.prototype.slice.call(pillarsEl.querySelectorAll('.pillar'));
    if (cards.length <= 6 || (pillarsEl.nextElementSibling && pillarsEl.nextElementSibling.classList && pillarsEl.nextElementSibling.classList.contains('pillars-toggle-wrap'))) {
      return;
    }

    cards.forEach(function (card, idx) {
      if (idx >= 6 && card.classList) {
        card.classList.add('is-pillar-extra');
      }
    });
    if (pillarsEl.classList) pillarsEl.classList.add('is-curated');

    var rawLang = String((document.documentElement && document.documentElement.lang) || 'en').toLowerCase();
    var langKey = 'en';
    if (rawLang === 'zh-tw' || rawLang === 'zh-hant') langKey = 'zh-tw';
    else if (rawLang === 'zh' || rawLang.indexOf('zh-') === 0) langKey = 'zh';
    else if (rawLang === 'pt-br' || rawLang.indexOf('pt-') === 0) langKey = 'pt-br';
    else if (['ja', 'ko', 'de', 'es', 'fr', 'ru'].indexOf(rawLang.slice(0, 2)) !== -1) langKey = rawLang.slice(0, 2);

    var n = cards.length;
    var copy = {
      en: { show: 'Explore all ' + n + ' capabilities', hide: 'Show fewer capabilities' },
      zh: { show: '展开全部 ' + n + ' 项核心能力', hide: '收起更多能力' },
      'zh-tw': { show: '展開全部 ' + n + ' 項核心能力', hide: '收起更多能力' },
      ja: { show: '全 ' + n + ' 項目のコア機能を表示', hide: '表示を折りたたむ' },
      ko: { show: '핵심 기능 ' + n + '개 모두 보기', hide: '접기' },
      de: { show: 'Alle ' + n + ' Kernfunktionen ansehen', hide: 'Weniger anzeigen' },
      es: { show: 'Explorar las ' + n + ' capacidades', hide: 'Mostrar menos' },
      fr: { show: 'Explorer les ' + n + ' capacités', hide: 'Réduire' },
      'pt-br': { show: 'Explorar todas as ' + n + ' capacidades', hide: 'Mostrar menos' },
      ru: { show: 'Показать все ' + n + ' возможностей', hide: 'Свернуть' }
    }[langKey];

    var wrap = document.createElement('div');
    wrap.className = 'pillars-toggle-wrap';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'pillars-toggle-btn';
    btn.setAttribute('aria-expanded', 'false');

    var labelSpan = document.createElement('span');
    labelSpan.textContent = copy.show;
    var iconSvg = '<svg class="pillars-toggle-chevron" width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4 6l4 4 4-4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    btn.appendChild(labelSpan);
    btn.insertAdjacentHTML('beforeend', iconSvg);

    btn.addEventListener('click', function () {
      var expanded = !pillarsEl.classList.contains('is-expanded');
      pillarsEl.classList.toggle('is-expanded', expanded);
      btn.setAttribute('aria-expanded', String(expanded));
      btn.classList.toggle('is-expanded', expanded);
      labelSpan.textContent = expanded ? copy.hide : copy.show;
    });

    wrap.appendChild(btn);
    if (pillarsEl.parentNode) {
      pillarsEl.parentNode.insertBefore(wrap, pillarsEl.nextSibling);
    }
  }

  function initCapabilityAtlas() {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
    var atlases = document.querySelectorAll('.capability-atlas');
    if (!atlases || !atlases.length) return;
    var canDom = typeof document.createElement === 'function';
    var rawLang = String((document.documentElement && document.documentElement.lang) || 'en').toLowerCase();
    var isZhHans = rawLang === 'zh' || rawLang === 'zh-cn';
    var isZhHant = rawLang === 'zh-tw' || rawLang === 'zh-hant';

    atlases.forEach(function (atlas) {
      if (!atlas || typeof atlas.querySelectorAll !== 'function') return;
      var filters = Array.prototype.slice.call(atlas.querySelectorAll('.atlas-filter'));
      var grid = atlas.querySelector ? atlas.querySelector('.atlas-grid') : null;
      var groups = Array.prototype.slice.call(atlas.querySelectorAll('.atlas-group'));
      if (!filters.length || !groups.length) return;

      var titleEl = null;
      var statusEl = null;
      if (canDom && grid && typeof grid.querySelector === 'function' && !grid.querySelector('.atlas-window-bar')) {
        var bar = document.createElement('div');
        bar.className = 'atlas-window-bar';
        var dots = document.createElement('span');
        dots.className = 'atlas-window-dots';
        dots.setAttribute('aria-hidden', 'true');
        dots.innerHTML = '<span></span><span></span><span></span>';
        titleEl = document.createElement('span');
        titleEl.className = 'atlas-window-title';
        statusEl = document.createElement('span');
        statusEl.className = 'atlas-window-status';
        bar.appendChild(dots);
        bar.appendChild(titleEl);
        bar.appendChild(statusEl);

        var body = document.createElement('div');
        body.className = 'atlas-window-body';
        groups.forEach(function (g) { body.appendChild(g); });
        grid.appendChild(bar);
        grid.appendChild(body);
        if (grid.classList) grid.classList.add('has-window-chrome');
      }

      function applyFilter(domain) {
        var isFiltered = Boolean(domain && domain !== 'all');
        if (grid && grid.classList && typeof grid.classList.toggle === 'function') {
          grid.classList.toggle('is-filtered', isFiltered);
        }
        var activeLabel = '';
        filters.forEach(function (btn) {
          var active = btn.getAttribute('data-filter') === domain;
          if (active) activeLabel = (btn.textContent || '').trim();
          if (btn.classList && typeof btn.classList.toggle === 'function') {
            btn.classList.toggle('is-active', active);
          }
          if (typeof btn.setAttribute === 'function') {
            btn.setAttribute('aria-pressed', String(active));
          }
        });
        var visibleItems = 0;
        var visibleGroupHeading = '';
        groups.forEach(function (group) {
          var match = !isFiltered || group.getAttribute('data-domain') === domain;
          group.hidden = !match;
          if (match) {
            if (!visibleGroupHeading && typeof group.querySelector === 'function') {
              var h4 = group.querySelector('h4');
              if (h4) visibleGroupHeading = (h4.textContent || '').trim();
            }
            if (typeof group.querySelectorAll === 'function') {
              visibleItems += group.querySelectorAll('.atlas-item').length;
            }
          }
        });
        if (titleEl) {
          titleEl.textContent = isFiltered ? (visibleGroupHeading || activeLabel) : activeLabel;
        }
        if (statusEl) {
          statusEl.textContent = isZhHant
            ? visibleItems + ' 項規格'
            : (isZhHans ? visibleItems + ' 项规格' : visibleItems + ' specs');
        }
      }

      filters.forEach(function (btn, idx) {
        if (typeof btn.addEventListener === 'function') {
          btn.addEventListener('click', function () {
            var domain = btn.getAttribute('data-filter') || 'all';
            applyFilter(domain);
          });
          btn.addEventListener('keydown', function (e) {
            var nextIdx = -1;
            if (e.key === 'ArrowRight') nextIdx = (idx + 1) % filters.length;
            else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + filters.length) % filters.length;
            else if (e.key === 'Home') nextIdx = 0;
            else if (e.key === 'End') nextIdx = filters.length - 1;
            if (nextIdx >= 0) {
              e.preventDefault();
              if (typeof filters[nextIdx].focus === 'function') filters[nextIdx].focus();
              applyFilter(filters[nextIdx].getAttribute('data-filter') || 'all');
            }
          });
        }
      });

      var isHome = typeof atlas.closest === 'function' && Boolean(atlas.closest('main.home.home-index'));
      if (isHome) {
        var firstSpecific = null;
        for (var i = 0; i < filters.length; i++) {
          var d = filters[i].getAttribute('data-filter');
          if (d && d !== 'all') {
            firstSpecific = d;
            break;
          }
        }
        if (firstSpecific) {
          applyFilter(firstSpecific);
        }
      }
    });
  }

  function initFaq() {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
    var faqList = document.querySelector ? document.querySelector('.faq-list') : null;
    if (!faqList) return;
    var faqItems = faqList.querySelectorAll ? faqList.querySelectorAll('.faq-item') : null;
    if (!faqItems || !faqItems.length) return;

    var docLang = (document.documentElement && document.documentElement.lang) || 'en';
    var isZh = docLang.indexOf('zh') === 0;
    var activeCategory = 'all';
    var searchQuery = '';

    var toolbar = document.querySelector ? document.querySelector('.faq-toolbar') : null;
    var catButtons = document.querySelectorAll('.faq-cat-btn');

    function getAttr(el, name, fallback) {
      var val = el && el.getAttribute ? el.getAttribute(name) : null;
      return val ? val : fallback;
    }

    var countTemplate = getAttr(toolbar, 'data-count-template', isZh ? '显示 {shown} / {total} 个问题' : 'Showing {shown} of {total} questions');
    var emptyTemplate = getAttr(toolbar, 'data-empty-template', isZh ? '未找到包含 “{q}” 的相关问题，请尝试换用其他关键词。' : 'No questions found matching "{q}". Try another keyword.');
    var linkLabel = getAttr(toolbar, 'data-link-label', isZh ? '直链' : 'Link');
    var copiedLabel = getAttr(toolbar, 'data-copied-label', isZh ? '已复制' : 'Copied');
    var copyTitle = getAttr(toolbar, 'data-copy-title', isZh ? '复制问题直链' : 'Copy link to question');

    var catLabels = {
      start: isZh ? '入门与安装' : (docLang === 'ja' ? '入門とインストール' : (docLang === 'ko' ? '시작 및 설치' : 'Getting Started')),
      lang: isZh ? '语言与内存' : (docLang === 'ja' ? '言語とメモリ' : (docLang === 'ko' ? '언어 및 메모리' : 'Language & Memory')),
      os: isZh ? '操作系统与内核' : (docLang === 'ja' ? 'OS・カーネル' : (docLang === 'ko' ? '운영체제 및 커널' : 'OS & Kernel')),
      ai: isZh ? 'AI 研发与 GPU' : (docLang === 'ja' ? 'AI と GPU' : (docLang === 'ko' ? 'AI 및 GPU' : 'AI & GPU')),
      ui: isZh ? '原生 UI 与移动端' : (docLang === 'ja' ? 'ネイティブ UI・モバイル' : (docLang === 'ko' ? '네이티브 UI 및 모바일' : 'Native UI & Mobile')),
      tools: isZh ? '工具链与生态' : (docLang === 'ja' ? 'ツールチェーン' : (docLang === 'ko' ? '툴체인 및 생태계' : 'Toolchain & Ecosystem')),
      xacp: isZh ? 'XACP 协议' : 'XACP Protocol',
      project: isZh ? '项目与社区' : (docLang === 'ja' ? 'プロジェクトとコミュニティ' : (docLang === 'ko' ? '프로젝트 및 커뮤니티' : 'Project & Community'))
    };

    if (catButtons && catButtons.length) {
      catButtons.forEach(function (btn) {
        var catKey = btn.getAttribute && btn.getAttribute('data-cat');
        if (!catKey || catKey === 'all') return;
        var label = (btn.textContent || '').replace(/\s*\(\d+\)\s*$/, '').trim();
        if (label) catLabels[catKey] = label;
      });
    }

    function setCopyBtnContent(btn, iconClass, text) {
      btn.textContent = '';
      var icon = document.createElement('i');
      icon.className = iconClass;
      var span = document.createElement('span');
      span.textContent = text;
      btn.appendChild(icon);
      btn.appendChild(document.createTextNode(' '));
      btn.appendChild(span);
    }

    faqItems.forEach(function (item) {
      var id = item.id;
      var cat = item.getAttribute ? item.getAttribute('data-category') : '';
      var answer = item.querySelector ? item.querySelector('.faq-answer') : null;
      if (!answer) return;

      var existingMeta = answer.querySelector ? answer.querySelector('.faq-item-meta') : null;
      if (!existingMeta && (cat || id)) {
        var meta = document.createElement('div');
        meta.className = 'faq-item-meta';

        if (cat && catLabels[cat]) {
          var pill = document.createElement('span');
          pill.className = 'faq-cat-pill';
          pill.textContent = catLabels[cat];
          meta.appendChild(pill);
        }

        if (id) {
          var copyBtn = document.createElement('button');
          copyBtn.type = 'button';
          copyBtn.className = 'faq-copy-anchor';
          copyBtn.title = copyTitle;
          if (copyBtn.setAttribute) {
            copyBtn.setAttribute('aria-label', copyTitle);
          }
          setCopyBtnContent(copyBtn, 'xi xi-link', linkLabel);
          copyBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            var targetHash = '#' + id;
            var origin = (window.location && window.location.origin) || '';
            var pathname = (window.location && window.location.pathname) || '';
            var fullUrl = origin + pathname + targetHash;
            var copied = false;
            if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
              navigator.clipboard.writeText(fullUrl).then(function () {
                if (copyBtn.classList && copyBtn.classList.add) copyBtn.classList.add('is-copied');
                setCopyBtnContent(copyBtn, 'xi xi-check', copiedLabel);
                if (typeof setTimeout === 'function') {
                  setTimeout(function () {
                    if (copyBtn.classList && copyBtn.classList.remove) copyBtn.classList.remove('is-copied');
                    setCopyBtnContent(copyBtn, 'xi xi-link', linkLabel);
                  }, 2000);
                }
              }).catch(function () {
                if (window.location) window.location.hash = id;
              });
              copied = true;
            }
            if (!copied && window.location) {
              window.location.hash = id;
            }
          });
          meta.appendChild(copyBtn);
        }

        if (answer.insertBefore && answer.firstChild) {
          answer.insertBefore(meta, answer.firstChild);
        } else if (answer.appendChild) {
          answer.appendChild(meta);
        }
      }
    });

    var searchInput = document.getElementById('faq-search');
    var clearBtn = document.getElementById('faq-search-clear');
    var countBadge = document.getElementById('faq-count');
    var expandAllBtn = document.getElementById('faq-expand-all');
    var collapseAllBtn = document.getElementById('faq-collapse-all');
    var sortSelect = document.getElementById('faq-sort');
    var defaultItems = Array.prototype.slice.call(faqItems);

    function applySort(mode) {
      var sorted = defaultItems.slice();
      if (mode === 'os-first') {
        sorted.sort(function (a, b) {
          var catA = (a.getAttribute && a.getAttribute('data-category')) === 'os' ? 0 : 1;
          var catB = (b.getAttribute && b.getAttribute('data-category')) === 'os' ? 0 : 1;
          if (catA !== catB) return catA - catB;
          return defaultItems.indexOf(a) - defaultItems.indexOf(b);
        });
      } else if (mode === 'ai-first') {
        sorted.sort(function (a, b) {
          var catA = (a.getAttribute && a.getAttribute('data-category')) === 'ai' ? 0 : 1;
          var catB = (b.getAttribute && b.getAttribute('data-category')) === 'ai' ? 0 : 1;
          if (catA !== catB) return catA - catB;
          return defaultItems.indexOf(a) - defaultItems.indexOf(b);
        });
      } else if (mode === 'category') {
        var catPriority = { start: 0, lang: 1, os: 2, ai: 3, ui: 4, tools: 5, xacp: 6, project: 7 };
        sorted.sort(function (a, b) {
          var ca = (a.getAttribute && a.getAttribute('data-category')) || '';
          var cb = (b.getAttribute && b.getAttribute('data-category')) || '';
          var pA = Object.prototype.hasOwnProperty.call(catPriority, ca) ? catPriority[ca] : 99;
          var pB = Object.prototype.hasOwnProperty.call(catPriority, cb) ? catPriority[cb] : 99;
          if (pA !== pB) return pA - pB;
          return defaultItems.indexOf(a) - defaultItems.indexOf(b);
        });
      } else if (mode === 'title') {
        sorted.sort(function (a, b) {
          var hA = a.querySelector ? a.querySelector('h3') : null;
          var hB = b.querySelector ? b.querySelector('h3') : null;
          var tA = (hA ? hA.textContent : '').trim();
          var tB = (hB ? hB.textContent : '').trim();
          return tA.localeCompare ? tA.localeCompare(tB, docLang) : (tA > tB ? 1 : (tA < tB ? -1 : 0));
        });
      }

      var frag = document.createDocumentFragment();
      sorted.forEach(function (item) {
        frag.appendChild(item);
      });
      var emptyEl = document.getElementById('faq-empty-state');
      if (emptyEl && emptyEl.parentNode === faqList) {
        frag.appendChild(emptyEl);
      }
      faqList.appendChild(frag);
      filterFaq();
    }

    if (sortSelect) {
      sortSelect.addEventListener('change', function () {
        var mode = sortSelect.value || 'default';
        applySort(mode);
        try {
          if (window.history && window.history.replaceState && window.location) {
            var url = new URL(window.location.href);
            if (mode === 'default') {
              url.searchParams.delete('sort');
            } else {
              url.searchParams.set('sort', mode);
            }
            window.history.replaceState(null, '', url.toString());
          }
        } catch (e) {}
      });

      try {
        if (window.location && window.location.search) {
          var match = /[?&]sort=([a-z-]+)/i.exec(window.location.search);
          if (match && match[1]) {
            var initialSort = match[1].toLowerCase();
            if (['default', 'os-first', 'ai-first', 'category', 'title'].indexOf(initialSort) !== -1) {
              sortSelect.value = initialSort;
              applySort(initialSort);
            }
          }
        }
      } catch (e) {}
    }

    function filterFaq() {
      var visibleCount = 0;
      var q = searchQuery.trim().toLowerCase();

      faqItems.forEach(function (item) {
        var cat = (item.getAttribute && item.getAttribute('data-category')) || '';
        var matchCat = activeCategory === 'all' || cat === activeCategory;
        var text = (item.textContent || '').toLowerCase();
        var matchQuery = !q || text.indexOf(q) !== -1;

        if (matchCat && matchQuery) {
          if (item.style) item.style.display = '';
          visibleCount++;
          if (q.length >= 2) {
            item.open = true;
          }
        } else {
          if (item.style) item.style.display = 'none';
        }
      });

      if (countBadge) {
        countBadge.textContent = countTemplate
          .replace('{shown}', String(visibleCount))
          .replace('{total}', String(faqItems.length));
      }

      var emptyEl = document.getElementById('faq-empty-state');
      if (visibleCount === 0) {
        if (!emptyEl) {
          emptyEl = document.createElement('div');
          emptyEl.id = 'faq-empty-state';
          emptyEl.className = 'faq-empty-state';
          var icon = document.createElement('i');
          icon.className = 'xi xi-search';
          icon.style.cssText = 'font-size:2rem;margin-bottom:0.75rem;display:block;opacity:0.5;';
          var emptyP = document.createElement('p');
          emptyEl.appendChild(icon);
          emptyEl.appendChild(emptyP);
          if (faqList.appendChild) faqList.appendChild(emptyEl);
        }
        var pNode = emptyEl.querySelector ? emptyEl.querySelector('p') : null;
        if (pNode) {
          pNode.textContent = emptyTemplate.replace('{q}', searchQuery);
        }
        if (emptyEl && emptyEl.style) emptyEl.style.display = '';
      } else if (emptyEl && emptyEl.style) {
        emptyEl.style.display = 'none';
      }
    }

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        searchQuery = searchInput.value || '';
        if (clearBtn) clearBtn.hidden = !searchQuery;
        filterFaq();
      });
      if (clearBtn) {
        clearBtn.addEventListener('click', function () {
          searchInput.value = '';
          searchQuery = '';
          clearBtn.hidden = true;
          if (searchInput.focus) searchInput.focus();
          filterFaq();
        });
      }
    }

    if (expandAllBtn) {
      expandAllBtn.addEventListener('click', function () {
        faqItems.forEach(function (item) {
          if (!item.style || item.style.display !== 'none') {
            item.open = true;
          }
        });
      });
    }

    if (collapseAllBtn) {
      collapseAllBtn.addEventListener('click', function () {
        faqItems.forEach(function (item) {
          item.open = false;
        });
      });
    }

    if (catButtons && catButtons.length) {
      catButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
          catButtons.forEach(function (b) {
            if (b.classList && b.classList.remove) b.classList.remove('is-active');
            if (b.setAttribute) b.setAttribute('aria-selected', 'false');
          });
          if (btn.classList && btn.classList.add) btn.classList.add('is-active');
          if (btn.setAttribute) btn.setAttribute('aria-selected', 'true');
          activeCategory = (btn.getAttribute && btn.getAttribute('data-cat')) || 'all';
          filterFaq();
        });
      });
    }

    var inHome = typeof faqList.closest === 'function' && Boolean(faqList.closest('main.home.home-index'));
    if (inHome && !(typeof window !== 'undefined' && window.location && window.location.hash)) {
      var anyOpen = Array.prototype.some.call(faqItems, function (it) { return Boolean(it.open); });
      if (!anyOpen && faqItems[0]) {
        faqItems[0].open = true;
      }
    }
  }

  function initGlobalSearch() {
    if (typeof document === 'undefined' || typeof document.createElement !== 'function' || !document.body) return;
    var rawLang = String((document.documentElement && document.documentElement.lang) || 'en').toLowerCase();
    var siteLang = 'en';
    if (rawLang === 'zh-tw' || rawLang === 'zh-hant') siteLang = 'zh-tw';
    else if (rawLang === 'zh' || rawLang.indexOf('zh-') === 0) siteLang = 'zh';
    else if (rawLang === 'pt-br' || rawLang.indexOf('pt-') === 0) siteLang = 'pt-br';
    else if (/^(ja|ko|es|fr|de|ru)(?:-|$)/.test(rawLang)) siteLang = rawLang.split('-')[0];

    var isZhUi = siteLang === 'zh' || siteLang === 'zh-tw';
    var isEn = !isZhUi;
    var apiLang = isZhUi ? 'zh' : 'en';
    var docsPrefix = siteLang === 'en' ? '' : '/' + siteLang;
    var apiPrefix = isZhUi ? '/zh' : '';
    var basePath = '';
    if (typeof document.querySelector === 'function') {
      var cssLink = document.querySelector('link[rel="stylesheet"][href*="site.css"]');
      if (cssLink) {
        var cssHref = cssLink.getAttribute('href') || '';
        var m = cssHref.match(/^(.*?)\/site\.css(?:\?|$)/);
        if (m && m[1] && m[1].indexOf('://') === -1) basePath = m[1].replace(/\/+$/, '');
      }
    }

    function localizeIndexHref(href) {
      if (!href || href.charAt(0) !== '/') return href;
      var bare = href.replace(/^\/zh(?=\/|$)/, '') || '/';
      if (bare.indexOf('/api/') === 0 || bare === '/api') {
        return basePath + apiPrefix + bare;
      }
      if (bare === '/docs/os/' || bare === '/docs/ai/') {
        return basePath + (isZhUi ? '/zh' : '') + bare;
      }
      return basePath + docsPrefix + bare;
    }

    var fallbackEntries = [
      { title: isEn ? 'Get Started' : '起步指南', category: 'doc', desc: isEn ? 'Introduction, install, and first program' : '从零开始安装 Xu、编写首个程序与核心概念概览', href: localizeIndexHref('/docs/start/') },
      { title: isEn ? 'Installation' : '安装与工具链', category: 'doc', desc: isEn ? 'Automated scripts and binary downloads' : 'macOS, Linux, Windows 自动化安装脚本与二进制发行包', href: localizeIndexHref('/docs/install/') },
      { title: isEn ? 'OS Development' : '操作系统研发', category: 'doc', desc: isEn ? 'Freestanding kernels, UEFI, ACPI/PCI, #core' : '裸机内核、UEFI、中断处理、内联汇编与 #core', href: localizeIndexHref('/docs/os/') },
      { title: isEn ? 'AI Development' : 'AI 研发指南', category: 'doc', desc: isEn ? 'CPU/GPU inference, multi-backend GPU, agents & MCP' : 'CPU/GPU 推理、多后端加速、智能体与 MCP', href: localizeIndexHref('/docs/ai/') },
      { title: isEn ? 'FAQ' : '常见问题解答', category: 'doc', desc: isEn ? 'Memory safety, zero-GC, concurrency and FFI' : '所有权与借用检查、并发模型、零GC、原生安全边界等高频疑问', href: localizeIndexHref('/docs/faq/') },
      { title: isEn ? 'CLI Reference' : '命令行工具集', category: 'doc', desc: isEn ? 'xu build, run, check, test, fmt, lsp, native' : 'xu build, run, check, test, fmt, lsp 及 native 模块命令参数详解', href: localizeIndexHref('/docs/cli/') },
      { title: isEn ? 'Modules & Dependencies' : '模块与依赖管理', category: 'doc', desc: isEn ? 'xu.xun manifest, xu.lock, vendor and xu install' : 'xu.xun 清单配置、SemVer 版本管理、xu install 与 xu get', href: localizeIndexHref('/docs/modules/') },
      { title: isEn ? 'External Packages' : '官方扩展包生态', category: 'doc', desc: isEn ? 'AI, GPU, databases, messaging and cloud packages' : 'AI、多后端 GPU、数据库、消息队列与云基础设施扩展库', href: localizeIndexHref('/docs/packages/') },
      { title: isEn ? 'Native Modules & C FFI' : '原生模块与 C 互操作', category: 'doc', desc: isEn ? '.xulib packaging, C FFI boundaries, linking' : '.xulib 打包规范、C FFI 边界、跨架构切片构建', href: localizeIndexHref('/docs/native/') },
      { title: isEn ? 'Desktop UI & WebView' : '原生桌面 UI 与 WebView', category: 'doc', desc: isEn ? 'Retained-mode layout, GPU canvas, components' : '自研保留模式组件架构、GPU 加速画布、WebView 嵌入式集成', href: localizeIndexHref('/docs/ui/') },
      { title: isEn ? 'Mobile Apps' : '移动端应用开发', category: 'doc', desc: isEn ? 'iOS & Android targets, touch interactions' : 'iOS 与 Android 跨平台编译、触控事件与移动端界面开发', href: localizeIndexHref('/docs/phone/') },
      { title: isEn ? 'VS Code & Cursor' : 'IDE 插件支持', category: 'doc', desc: isEn ? 'Official extension, LSP server, syntax highlighting' : '官方 IDE 插件、LSP 语言服务、语法高亮与 LLDB 调试', href: localizeIndexHref('/docs/vscode/') },
      { title: isEn ? 'Limits & Status' : '限制与现状', category: 'doc', desc: isEn ? 'Platform support matrix and known boundaries' : '平台支持范围与已知实现边界', href: localizeIndexHref('/docs/status/') },
      { title: isEn ? 'Playground' : '在线演练场', category: 'tool', desc: isEn ? 'In-browser WebAssembly compiler sandbox' : '纯浏览器 WebAssembly 客户端沙盒，免安装即时运行代码', href: localizeIndexHref('/playground/') },
      { title: isEn ? 'Benchmarks' : '性能实测横测', category: 'tool', desc: isEn ? 'Six-platform cross-language verified benchmarks' : '六大操作系统与架构跨语言实测性能对比图表', href: localizeIndexHref('/benchmarks/') },
      { title: isEn ? 'Download SDK' : '下载编译器 SDK', category: 'tool', desc: isEn ? 'Official toolchain archives and install commands' : '官方 Xu 编译器 SDK 与跨平台二进制压缩包', href: localizeIndexHref('/download/') },
      { title: isEn ? 'API Catalog' : 'API 索引总览', category: 'tool', desc: isEn ? 'Standard library and package directory' : '标准库与扩展包完整目录与主题索引', href: localizeIndexHref('/api/') },
      { title: isEn ? 'Blog' : '技术博客与发布动态', category: 'tool', desc: isEn ? 'Release notes and technical deep dives' : '版本发布说明与核心架构演进技术文章', href: localizeIndexHref('/blog/') }
    ];

    // Collect any sidebar items already in DOM for instant offline/zero-latency coverage
    var domEntries = [];
    if (typeof document.querySelectorAll === 'function') {
      document.querySelectorAll('.side-api-links a').forEach(function (link) {
        var topic = link.closest('.side-api-topic');
        var topicName = topic && topic.querySelector('.side-api-topic-name');
        var bucket = link.closest('.side-api-bucket');
        var bucketName = bucket && bucket.querySelector('.side-h-title > span');
        var parts = [];
        if (bucketName) parts.push(bucketName.textContent.trim());
        if (topicName) parts.push(topicName.textContent.trim());
        domEntries.push({
          title: link.textContent.trim(),
          category: 'pkg',
          desc: parts.join(' · ') || (isEn ? 'API reference' : 'API 参考'),
          href: link.getAttribute('href') || ''
        });
      });
      document.querySelectorAll('.side-group .side-list a').forEach(function (link) {
        var grp = link.closest('.side-group');
        var grpName = grp && grp.querySelector('.side-h-title > span');
        var href = link.getAttribute('href') || '';
        domEntries.push({
          title: link.textContent.trim(),
          category: href.indexOf('/tutorial/') !== -1 ? 'tutorial' : 'doc',
          desc: grpName ? grpName.textContent.trim() : (isEn ? 'Documentation' : '文档'),
          href: href
        });
      });
    }

    // Add local page symbols if on an API page (read raw title from <code> so badge text never pollutes it)
    var localSymbols = [];
    var articles = typeof document.querySelectorAll === 'function' ? document.querySelectorAll('.api-item[id]') : [];
    if (articles && articles.length) {
      var pkgHeading = document.querySelector('main.api-page h1');
      var pkgName = pkgHeading ? pkgHeading.textContent.trim() : '';
      articles.forEach(function (art) {
        var h2 = art.querySelector('h2');
        var h2Code = h2 && h2.querySelector('code');
        var code = art.querySelector('pre code');
        var descP = art.querySelector('h3 + p');
        var title = (art.dataset && art.dataset.rawTitle) || (h2Code ? h2Code.textContent.trim() : (h2 ? h2.textContent.trim() : art.id));
        localSymbols.push({
          title: (pkgName ? pkgName + '.' : '') + title,
          category: 'sym',
          desc: descP ? descP.textContent.trim() : (code ? code.textContent.split('\n')[0] : ''),
          href: '#' + encodeURIComponent(art.id)
        });
      });
    }

    function normalizeText(str) {
      return String(str || '').toLowerCase().replace(/[#$&/.():]+/g, ' ').replace(/\s+/g, ' ').trim();
    }

    var dialog = document.createElement('dialog');
    dialog.className = 'global-search-dialog';
    dialog.id = 'global-search-dialog';
    dialog.setAttribute('aria-labelledby', 'global-search-dialog-title');
    dialog.innerHTML = '<div class="global-search-heading">' +
      '<div><h2 id="global-search-dialog-title">' + (isEn ? 'Quick Search' : '全站快捷搜索') + '</h2>' +
      '<p>' + (isEn ? 'Search documentation, tutorials, all API packages, specs, and tools' : '输入关键词快速检索文档、教程、全部 API 包、核心规范或工具') + '</p></div>' +
      '<button type="button" class="global-search-close" data-search-close title="' + (isEn ? 'Close' : '关闭') + '">×</button>' +
      '</div>' +
      '<div class="global-search-input-box">' +
      '<i class="xi xi-search" aria-hidden="true"></i>' +
      '<input type="search" id="global-search-input" placeholder="' + (isEn ? 'Search docs, packages, e.g. agent, gpu, http, ownership, cli...' : '输入关键词，例如 agent、gpu、http、所有权、并发、cli...') + '" autocomplete="off" spellcheck="false">' +
      '<kbd class="nav-search-kbd">Esc</kbd>' +
      '</div>' +
      '<div class="global-search-filters" role="group" aria-label="' + (isEn ? 'Filter scope' : '筛选范围') + '">' +
      '<button type="button" class="is-active" data-scope="all">' + (isEn ? 'All' : '全部') + '</button>' +
      (localSymbols.length ? '<button type="button" data-scope="sym">' + (isEn ? 'This page' : '本页声明') + ' (' + localSymbols.length + ')</button>' : '') +
      '<button type="button" data-scope="doc">' + (isEn ? 'Docs' : '文档') + '</button>' +
      '<button type="button" data-scope="tutorial">' + (isEn ? 'Tutorials' : '教程') + '</button>' +
      '<button type="button" data-scope="pkg">' + (isEn ? 'API Packages' : 'API 包') + '</button>' +
      '<button type="button" data-scope="ecosystem">' + (isEn ? 'Ecosystem' : '生态') + '</button>' +
      '<button type="button" data-scope="tool">' + (isEn ? 'Tools' : '工具') + '</button>' +
      '</div>' +
      '<p class="global-search-count" role="status" aria-live="polite"></p>' +
      '<ul class="global-search-results" aria-label="' + (isEn ? 'Search results' : '搜索结果') + '"></ul>' +
      '<div class="global-search-footer">' +
      '<span><kbd class="nav-search-kbd">↑</kbd> <kbd class="nav-search-kbd">↓</kbd> ' + (isEn ? 'to navigate' : '导航') + ' · <kbd class="nav-search-kbd">Enter</kbd> ' + (isEn ? 'to select' : '选择') + ' · <kbd class="nav-search-kbd">Esc</kbd> ' + (isEn ? 'to close' : '关闭') + '</span>' +
      '<span>Xu ' + (document.title.match(/v\d+\.\d+\.\d+/) ? document.title.match(/v\d+\.\d+\.\d+/)[0] : 'SDK') + '</span>' +
      '</div>';
    document.body.appendChild(dialog);

    var input = dialog.querySelector('#global-search-input');
    var resultsList = dialog.querySelector('.global-search-results');
    var countEl = dialog.querySelector('.global-search-count');
    var closeBtn = dialog.querySelector('[data-search-close]');
    var filterBtns = dialog.querySelectorAll('.global-search-filters button');
    var activeScope = 'all';
    var selectedIndex = -1;

    function mergeEntries(lists) {
      var seen = Object.create(null);
      var out = [];
      lists.forEach(function (list) {
        (list || []).forEach(function (entry) {
          if (!entry || !entry.href) return;
          var key = entry.category + '|' + entry.href.replace(/\/+$/, '');
          if (seen[key]) return;
          seen[key] = true;
          out.push(entry);
        });
      });
      return out;
    }

    var allEntries = mergeEntries([localSymbols, domEntries, fallbackEntries]);
    var remoteLoaded = false;
    var remoteLoading = false;

    function loadRemoteIndex() {
      if (remoteLoaded || remoteLoading || typeof window === 'undefined' || typeof window.fetch !== 'function') return;
      remoteLoading = true;
      window.fetch(basePath + '/search-index-' + apiLang + '.json')
        .then(function (resp) { return resp && resp.ok ? resp.json() : null; })
        .then(function (rows) {
          if (!Array.isArray(rows)) return;
          var localized = rows.map(function (row) {
            return {
              title: row.title,
              category: row.category,
              site: row.site || '',
              desc: row.desc,
              href: localizeIndexHref(row.href)
            };
          });
          allEntries = mergeEntries([localSymbols, localized, domEntries, fallbackEntries]);
          remoteLoaded = true;
          if (dialog.open) doSearch(input.value);
        })
        .catch(function () { /* keep DOM + fallback index */ })
        .finally(function () { remoteLoading = false; });
    }

    function doSearch(query) {
      var norm = normalizeText(query);
      var terms = norm.split(' ').filter(Boolean);
      var filtered = allEntries.filter(function (entry) {
        if (activeScope !== 'all') {
          if (activeScope === 'sym' && entry.category !== 'sym') return false;
          if (activeScope === 'doc' && entry.category !== 'doc') return false;
          if (activeScope === 'tutorial' && entry.category !== 'tutorial') return false;
          if (activeScope === 'pkg' && entry.category !== 'pkg' && entry.category !== 'sym') return false;
          if (activeScope === 'ecosystem' && entry.category !== 'ecosystem') return false;
          if (activeScope === 'tool' && entry.category !== 'tool') return false;
        }
        if (!terms.length) return true;
        var searchable = normalizeText(entry.title + ' ' + entry.desc + ' ' + (entry.site || '') + ' ' + entry.href + ' ' + entry.category);
        return terms.every(function (t) { return searchable.indexOf(t) !== -1; });
      });

      function score(e) {
        var t = normalizeText(e.title);
        if (t === norm) return 0;
        if (t.startsWith(norm)) return 1;
        if (t.indexOf(norm) !== -1) return 2;
        return 3;
      }
      if (terms.length) {
        filtered.sort(function (a, b) { return score(a) - score(b); });
      }

      var items = filtered.slice(0, 30);
      resultsList.replaceChildren();
      selectedIndex = items.length > 0 ? 0 : -1;

      items.forEach(function (entry, idx) {
        var li = document.createElement('li');
        if (idx === 0) li.classList.add('is-selected');

        var a = document.createElement('a');
        a.href = entry.href;

        var badgeClass = 'badge-doc';
        var badgeText = isEn ? 'Doc' : '文档';
        if (entry.category === 'tutorial') { badgeClass = 'badge-doc'; badgeText = isEn ? 'Tutorial' : '教程'; }
        else if (entry.category === 'pkg') { badgeClass = 'badge-pkg'; badgeText = isEn ? 'Package' : '包'; }
        else if (entry.category === 'ecosystem') { badgeClass = 'badge-tool'; badgeText = entry.site || (isEn ? 'Ecosystem' : '生态'); }
        else if (entry.category === 'tool') { badgeClass = 'badge-tool'; badgeText = isEn ? 'Tool' : '工具'; }
        else if (entry.category === 'sym') { badgeClass = 'badge-sym'; badgeText = isEn ? 'Symbol' : '声明'; }

        var top = document.createElement('div');
        top.className = 'global-search-res-top';
        var badgeEl = document.createElement('span');
        badgeEl.className = 'global-search-badge ' + badgeClass;
        badgeEl.textContent = badgeText;
        var titleEl = document.createElement('span');
        titleEl.className = 'global-search-title';
        titleEl.textContent = entry.title;
        top.appendChild(badgeEl);
        top.appendChild(titleEl);

        var desc = document.createElement('div');
        desc.className = 'global-search-desc';
        desc.textContent = entry.desc;

        a.appendChild(top);
        a.appendChild(desc);
        a.addEventListener('click', function () { dialog.close(); });
        li.appendChild(a);
        resultsList.appendChild(li);
      });

      countEl.textContent = filtered.length
        ? (isEn ? 'Found ' + filtered.length + ' results' : '找到 ' + filtered.length + ' 条结果')
        : (isEn ? 'No results found. Try another keyword.' : '未找到匹配结果，请尝试其他关键词。');
    }

    function openDialog(opts) {
      var initialScope = (opts && typeof opts === 'object' && typeof opts.scope === 'string') ? opts.scope : 'all';
      if (initialScope === 'sym' && !localSymbols.length) initialScope = 'pkg';
      if (dialog.open) { input.focus(); return; }
      activeScope = initialScope;
      filterBtns.forEach(function (b) { b.classList.toggle('is-active', b.dataset.scope === activeScope); });
      input.value = '';
      loadRemoteIndex();
      doSearch('');
      dialog.showModal();
      input.focus();
    }

    window.openGlobalSearch = openDialog;

    var openBtn = document.getElementById('global-search-btn');
    if (openBtn) {
      openBtn.addEventListener('click', function () { openDialog(); });
    }

    closeBtn.addEventListener('click', function () { dialog.close(); });
    dialog.addEventListener('click', function (e) {
      var rect = dialog.getBoundingClientRect();
      if (e.target === dialog && (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom)) {
        dialog.close();
      }
    });

    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        filterBtns.forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        activeScope = btn.dataset.scope;
        doSearch(input.value);
        input.focus();
      });
    });

    input.addEventListener('input', function () { doSearch(input.value); });

    dialog.addEventListener('keydown', function (e) {
      var listItems = resultsList.querySelectorAll('li');
      if (!listItems.length) return;

      if (e.key === 'ArrowDown') {
        e.preventDefault();
        selectedIndex = (selectedIndex + 1) % listItems.length;
        updateSelection(listItems);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        selectedIndex = (selectedIndex - 1 + listItems.length) % listItems.length;
        updateSelection(listItems);
      } else if (e.key === 'Enter') {
        if (selectedIndex >= 0 && selectedIndex < listItems.length) {
          e.preventDefault();
          var link = listItems[selectedIndex].querySelector('a');
          if (link) { link.click(); dialog.close(); }
        }
      }
    });

    function updateSelection(listItems) {
      listItems.forEach(function (li, idx) {
        var isSel = idx === selectedIndex;
        li.classList.toggle('is-selected', isSel);
        if (isSel) {
          li.scrollIntoView({ block: 'nearest' });
        }
      });
    }

    // Global keyboard shortcut: Ctrl/Cmd + K or slash
    document.addEventListener('keydown', function (e) {
      if (e.isComposing || e.keyCode === 229) return;
      var tag = (e.target && e.target.tagName ? e.target.tagName.toLowerCase() : '');
      var isEditing = tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable);
      var isCmdK = (e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey);
      var isSlash = e.key === '/' && !isEditing && !e.ctrlKey && !e.metaKey && !e.altKey;

      if ((isCmdK || isSlash) && !dialog.open) {
        e.preventDefault();
        openDialog(isSlash && localSymbols.length ? { scope: 'sym' } : undefined);
      }
    });
  }

  function initEcosystemSwitcher() {
    if (typeof document === 'undefined' || typeof document.getElementById !== 'function') return;
    var btn = document.getElementById('xu-eco-btn');
    var menu = document.getElementById('xu-eco-menu');
    if (!btn || !menu) return;
    function setOpen(open) {
      menu.hidden = !open;
      btn.setAttribute('aria-expanded', String(open));
    }
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      setOpen(menu.hidden);
    });
    document.addEventListener('click', function (e) {
      if (!menu.hidden && !menu.contains(e.target) && !btn.contains(e.target)) {
        setOpen(false);
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) {
        setOpen(false);
        btn.focus();
      }
    });
  }

  function initScrollReveal() {
    if (typeof window === 'undefined' || typeof window.IntersectionObserver !== 'function') return;
    if (!document.documentElement || !document.documentElement.classList) return;
    if (typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (typeof document.querySelectorAll !== 'function') return;

    var revealEls = document.querySelectorAll('[data-reveal]');
    if (!revealEls || !revealEls.length) return;

    document.documentElement.classList.add('reveal-ready');
    var observer = new window.IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          if (entry.target && entry.target.classList) {
            entry.target.classList.add('is-revealed');
          }
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });

    revealEls.forEach(function (el) {
      observer.observe(el);
    });
  }

  function initDownloadRecommendation() {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
    if (typeof navigator === 'undefined') return;

    var rows = document.querySelectorAll('main.doc.download table tr');
    if (!rows || !rows.length) return;

    var uaData = navigator.userAgentData;
    var rawPlatform = String((uaData && uaData.platform) || navigator.platform || navigator.userAgent || '').toLowerCase();
    var os = '';
    if (/win/.test(rawPlatform)) os = 'windows';
    else if (/mac|darwin/.test(rawPlatform)) os = 'macos';
    else if (/linux/.test(rawPlatform) && !/android/.test(rawPlatform)) os = 'linux';
    if (!os) return;

    function applyRecommendation(targetOs, arch) {
      var target = arch ? (targetOs + '-' + arch) : (targetOs + '-');
      rows.forEach(function (tr) {
        var cells = tr.querySelectorAll ? tr.querySelectorAll('td') : null;
        var firstCell = cells && cells.length ? cells[0] : null;
        var codeEl = firstCell && firstCell.querySelector ? firstCell.querySelector('code') : null;
        var text = codeEl ? String(codeEl.textContent || '').trim() : '';
        var matched = arch ? (text === target) : (text.indexOf(target) === 0);

        if (tr.classList) {
          tr.classList.toggle('is-recommended', matched);
        }
        if (firstCell && firstCell.querySelector) {
          var existingIcon = firstCell.querySelector('.xi-check');
          if (matched && !existingIcon && typeof document.createElement === 'function') {
            var icon = document.createElement('i');
            icon.className = 'xi xi-check';
            icon.setAttribute('aria-hidden', 'true');
            firstCell.appendChild(document.createTextNode(' '));
            firstCell.appendChild(icon);
          } else if (!matched && existingIcon && existingIcon.parentNode) {
            if (existingIcon.previousSibling && existingIcon.previousSibling.nodeType === 3 &&
                existingIcon.previousSibling.nodeValue === ' ') {
              existingIcon.parentNode.removeChild(existingIcon.previousSibling);
            }
            existingIcon.parentNode.removeChild(existingIcon);
          }
        }
      });
    }

    applyRecommendation(os, '');

    if (uaData && typeof uaData.getHighEntropyValues === 'function') {
      try {
        var entropy = uaData.getHighEntropyValues(['architecture']);
        if (entropy && typeof entropy.then === 'function') {
          entropy.then(function (values) {
            var rawArch = values && values.architecture ? String(values.architecture).toLowerCase() : '';
            var arch = '';
            if (rawArch === 'arm' || rawArch === 'arm64') arch = 'arm64';
            else if (rawArch === 'x86' || rawArch === 'x64' || rawArch === 'x86_64') arch = 'x64';
            if (arch) {
              applyRecommendation(os, arch);
            }
          }).catch(function () {});
        }
      } catch (e) {}
    }
  }

  function initDocTocSpy() {
    if (typeof window === 'undefined' || typeof window.IntersectionObserver !== 'function') return;
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;

    var links = document.querySelectorAll('.doc-toc a');
    if (!links || !links.length) return;

    var entries = [];
    links.forEach(function (link) {
      var href = link.getAttribute ? link.getAttribute('href') : '';
      if (!href || href.charAt(0) !== '#') return;
      var id = href.slice(1);
      try { id = decodeURIComponent(id); } catch (e) {}
      var heading = document.getElementById ? document.getElementById(id) : null;
      if (heading) {
        entries.push({ link: link, heading: heading });
      }
    });
    if (!entries.length) return;

    function setActive(activeLink) {
      links.forEach(function (a) {
        if (!a.setAttribute || !a.removeAttribute) return;
        if (a === activeLink) {
          a.setAttribute('aria-current', 'true');
        } else {
          a.removeAttribute('aria-current');
        }
      });
    }

    entries.forEach(function (item) {
      if (typeof item.link.addEventListener === 'function') {
        item.link.addEventListener('click', function () {
          setActive(item.link);
        });
      }
    });

    var visible = [];
    var observer = new window.IntersectionObserver(function (obsEntries) {
      obsEntries.forEach(function (obsEntry) {
        var idx = visible.indexOf(obsEntry.target);
        if (obsEntry.isIntersecting && idx === -1) {
          visible.push(obsEntry.target);
        } else if (!obsEntry.isIntersecting && idx !== -1) {
          visible.splice(idx, 1);
        }
      });
      for (var i = 0; i < entries.length; i++) {
        if (visible.indexOf(entries[i].heading) !== -1) {
          setActive(entries[i].link);
          break;
        }
      }
    }, { rootMargin: '-12% 0px -70% 0px', threshold: 0 });

    entries.forEach(function (item) {
      observer.observe(item.heading);
    });
  }

  function initHeadingAnchors() {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function' || typeof document.createElement !== 'function') return;
    var headings = document.querySelectorAll('main.doc:not(.api-page) h2[id], main.doc:not(.api-page) h3[id]');
    if (!headings || !headings.length) return;
    var isZh = ((document.documentElement && document.documentElement.lang) || '').indexOf('zh') === 0;
    var label = isZh ? '本节链接' : 'Link to this section';
    headings.forEach(function (heading) {
      if (!heading || (heading.tagName && !/^h[23]$/i.test(heading.tagName))) return;
      var id = heading.getAttribute ? heading.getAttribute('id') : heading.id;
      if (!id) return;
      if (heading.querySelector && heading.querySelector('.heading-anchor')) return;
      var anchor = document.createElement('a');
      anchor.className = 'heading-anchor';
      anchor.href = '#' + encodeURIComponent(id);
      anchor.textContent = '#';
      if (anchor.setAttribute) {
        anchor.setAttribute('aria-label', label);
      }
      if (heading.appendChild) {
        heading.appendChild(anchor);
      }
    });
  }

  function initHomeProof() {
    if (typeof document === 'undefined' || typeof document.createElement !== 'function') return;
    var proofEl = document.getElementById('proof');
    var dataEl = document.getElementById('home-proof-data');
    if (!proofEl || !dataEl || typeof proofEl.querySelector !== 'function') return;

    var payload;
    try {
      payload = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
      return;
    }
    var platforms = Array.isArray(payload.platforms) ? payload.platforms : [];
    if (!platforms.length) return;

    var byId = {};
    platforms.forEach(function (item) {
      byId[item.id] = item;
    });

    var grid = proofEl.querySelector('.proof-grid');
    if (!grid) return;

    var htmlLang = ((document.documentElement && document.documentElement.lang) || 'en').toLowerCase();
    var isZhHans = htmlLang === 'zh' || htmlLang === 'zh-cn';
    var isZhHant = htmlLang === 'zh-tw' || htmlLang === 'zh-hant';
    var winWord = isZhHant ? '勝' : (isZhHans ? '胜' : 'win');
    var passWord = isZhHant ? '通過' : (isZhHans ? '通过' : 'passed');

    var toolbar = document.createElement('div');
    toolbar.className = 'proof-toolbar';

    var tablist = document.createElement('div');
    tablist.className = 'proof-platform-tabs';
    tablist.setAttribute('role', 'tablist');
    tablist.setAttribute('aria-label', isZhHans || isZhHant ? '实测目标平台' : 'Measured target platform');

    var tabs = [];
    platforms.forEach(function (plat, idx) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'proof-plat-btn';
      btn.setAttribute('role', 'tab');
      btn.setAttribute('data-pid', plat.id);
      btn.setAttribute('aria-selected', 'false');
      btn.textContent = plat.shortLabel;
      btn.addEventListener('click', function () {
        selectPlatform(plat.id);
      });
      btn.addEventListener('keydown', function (e) {
        var nextIdx = -1;
        if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
        else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = tabs.length - 1;
        if (nextIdx >= 0) {
          e.preventDefault();
          tabs[nextIdx].focus();
          selectPlatform(tabs[nextIdx].getAttribute('data-pid'));
        }
      });
      tablist.appendChild(btn);
      tabs.push(btn);
    });

    var metaPills = document.createElement('div');
    metaPills.className = 'proof-meta-pills';
    var passBadge = document.createElement('span');
    passBadge.className = 'proof-meta-badge';
    var versionSpan = document.createElement('span');
    metaPills.appendChild(passBadge);
    metaPills.appendChild(versionSpan);

    toolbar.appendChild(tablist);
    toolbar.appendChild(metaPills);

    var headEl = proofEl.querySelector('.home-section-head');
    var dashLink = proofEl.querySelector('.proof-dashboard-link');
    if (headEl && !proofEl.querySelector('.proof-aside')) {
      var aside = document.createElement('div');
      aside.className = 'proof-aside';
      aside.appendChild(headEl);
      if (dashLink) aside.appendChild(dashLink);

      var stage = document.createElement('div');
      stage.className = 'proof-stage';
      stage.appendChild(toolbar);
      stage.appendChild(grid);

      proofEl.insertBefore(aside, dataEl.nextSibling);
      proofEl.insertBefore(stage, aside.nextSibling);
      if (proofEl.classList) proofEl.classList.add('is-split');
    } else {
      proofEl.insertBefore(toolbar, grid);
    }

    var speedRows = Array.from(proofEl.querySelectorAll('.proof-speed .proof-row'));
    var sizeRows = Array.from(proofEl.querySelectorAll('.proof-size .proof-row'));
    var speedPeers = ['c', 'cpp', 'rust', 'go'];
    var sizePeers = ['xu', 'c', 'cpp', 'rust', 'go'];
    var subtitleEl = proofEl.querySelector('.home-section-head p:not(.home-kicker)');
    var displayedPlatName = (byId[payload.defaultPlatform] || platforms[0]).platformName;

    function selectPlatform(pid) {
      var plat = byId[pid] || platforms[0];
      if (!plat) return;

      tabs.forEach(function (btn) {
        var active = btn.getAttribute('data-pid') === plat.id;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-selected', String(active));
      });

      passBadge.textContent = plat.passed + '/' + plat.total + ' ' + passWord;
      versionSpan.textContent = 'Xu v' + payload.xuVersion + ' · ' + plat.date;

      if (subtitleEl && displayedPlatName && subtitleEl.textContent.indexOf(displayedPlatName) !== -1) {
        subtitleEl.textContent = subtitleEl.textContent.replace(displayedPlatName, plat.platformName);
        displayedPlatName = plat.platformName;
      }

      speedRows.forEach(function (row, idx) {
        var peer = row.getAttribute('data-peer') || speedPeers[idx];
        var stat = plat.speed && plat.speed[peer];
        var bar = row.querySelector('.proof-bar');
        var val = row.querySelector('.proof-value');
        if (!stat) {
          row.hidden = true;
          return;
        }
        row.hidden = false;
        if (!bar || !val) return;
        bar.style.setProperty('--w', stat.pct + '%');
        bar.style.setProperty('--parity', plat.parityPct + '%');
        var available = stat.ratio !== null && stat.ratio !== undefined;
        row.classList.toggle('is-na', !available);
        val.classList.toggle('is-faster', available && stat.ratio <= 1.0);
        val.textContent = '';
        val.appendChild(document.createTextNode(stat.label));
        if (available && stat.compared > 0) {
          var sub = document.createElement('span');
          sub.className = 'proof-win-sub';
          sub.textContent = stat.wins + '/' + stat.compared + ' ' + winWord;
          val.appendChild(sub);
        }
      });

      sizeRows.forEach(function (row, idx) {
        var peer = row.getAttribute('data-peer') || sizePeers[idx];
        var stat = plat.size && plat.size[peer];
        var bar = row.querySelector('.proof-bar');
        var val = row.querySelector('.proof-value');
        if (!stat) {
          row.hidden = true;
          return;
        }
        row.hidden = false;
        if (!bar || !val) return;
        bar.style.setProperty('--w', stat.pct + '%');
        var available = stat.label && stat.label !== '—';
        row.classList.toggle('is-na', !available);
        val.textContent = stat.label || '—';
      });
    }

    selectPlatform(payload.defaultPlatform || platforms[0].id);
  }
})();

