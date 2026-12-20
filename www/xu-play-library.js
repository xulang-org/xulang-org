/* Browse project templates via the persistent left tree or detail modal. */
(function () {
  'use strict';
  function el(id) { return document.getElementById('xu-play-' + id); }
  var dialog = el('library');
  if (!dialog) return;
  var docLang = (document.documentElement.lang || 'en').toLowerCase();
  var lang = 'en';
  if (docLang.indexOf('zh-tw') === 0 || docLang.indexOf('zh-hant') === 0) lang = 'zh-tw';
  else if (docLang.indexOf('zh') === 0) lang = 'zh';
  else if (docLang.indexOf('ja') === 0) lang = 'ja';
  else if (docLang.indexOf('ko') === 0) lang = 'ko';
  else if (docLang.indexOf('es') === 0) lang = 'es';
  else if (docLang.indexOf('fr') === 0) lang = 'fr';
  else if (docLang.indexOf('de') === 0) lang = 'de';
  else if (docLang.indexOf('ru') === 0) lang = 'ru';
  else if (docLang.indexOf('pt') === 0) lang = 'pt-br';
  var en = !(lang === 'zh' || lang === 'zh-tw');
  function text(zh, english) { return en ? english : zh; }
  function getProp(obj, prop) {
    if (!obj || !obj[prop]) return '';
    return obj[prop][lang] || obj[prop].en || obj[prop].zh || '';
  }
  function node(tag, className, value) {
    var result = document.createElement(tag);
    if (className) result.className = className;
    if (value !== undefined) result.textContent = value;
    return result;
  }
  function icon(name) {
    var result = node('i', 'xi xi-' + name);
    result.setAttribute('aria-hidden', 'true');
    return result;
  }
  function setClass(elNode, cls, enabled) {
    if (!elNode) return;
    if (elNode.classList && typeof elNode.classList.toggle === 'function') {
      elNode.classList.toggle(cls, !!enabled);
      return;
    }
    var parts = (elNode.className || '').split(/\s+/).filter(Boolean);
    var idx = parts.indexOf(cls);
    if (enabled && idx === -1) parts.push(cls);
    else if (!enabled && idx !== -1) parts.splice(idx, 1);
    elNode.className = parts.join(' ');
  }

  var stateKey = 'xu-play-library-state-v1';
  var state = {
    lastKey: null,
    expandedGroups: null,
    treeScrollTop: 0,
    sidebarTab: 'templates',
    sidebarCollapsed: false,
    dialogGroup: 'all',
    dialogSelected: null,
    dialogActiveKey: null,
    dialogScrollTop: 0
  };
  var hasSavedExpanded = false;

  function storageBackend() {
    try {
      if (typeof localStorage !== 'undefined' && localStorage) return localStorage;
    } catch (_) {}
    try {
      if (typeof sessionStorage !== 'undefined' && sessionStorage) return sessionStorage;
    } catch (_) {}
    return null;
  }
  function loadState() {
    var store = storageBackend();
    if (!store || typeof store.getItem !== 'function') return;
    try {
      var raw = store.getItem(stateKey);
      if (!raw) return;
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return;
      if (typeof parsed.lastKey === 'string' && parsed.lastKey && parsed.lastKey !== 'custom') {
        state.lastKey = parsed.lastKey;
      }
      if (Array.isArray(parsed.expandedGroups)) {
        state.expandedGroups = parsed.expandedGroups.filter(function (id) { return typeof id === 'string'; });
        hasSavedExpanded = true;
      }
      if (typeof parsed.treeScrollTop === 'number' && Number.isFinite(parsed.treeScrollTop) && parsed.treeScrollTop >= 0) {
        state.treeScrollTop = parsed.treeScrollTop;
      }
      if (parsed.sidebarTab === 'templates' || parsed.sidebarTab === 'files') {
        state.sidebarTab = parsed.sidebarTab;
      }
      if (typeof parsed.sidebarCollapsed === 'boolean') {
        state.sidebarCollapsed = parsed.sidebarCollapsed;
      }
      if (typeof parsed.dialogGroup === 'string' && parsed.dialogGroup) {
        state.dialogGroup = parsed.dialogGroup;
      }
      if (typeof parsed.dialogSelected === 'string' && parsed.dialogSelected) {
        state.dialogSelected = parsed.dialogSelected;
      }
      if (typeof parsed.dialogActiveKey === 'string' && parsed.dialogActiveKey) {
        state.dialogActiveKey = parsed.dialogActiveKey;
      }
      if (typeof parsed.dialogScrollTop === 'number' && Number.isFinite(parsed.dialogScrollTop) && parsed.dialogScrollTop >= 0) {
        state.dialogScrollTop = parsed.dialogScrollTop;
      }
    } catch (_) {}
  }
  function saveState() {
    var store = storageBackend();
    if (!store || typeof store.setItem !== 'function') return;
    try {
      store.setItem(stateKey, JSON.stringify({
        lastKey: state.lastKey,
        expandedGroups: Array.from(expandedGroups),
        treeScrollTop: Math.max(0, Math.round(state.treeScrollTop || 0)),
        sidebarTab: state.sidebarTab,
        sidebarCollapsed: !!state.sidebarCollapsed,
        dialogGroup: group,
        dialogSelected: state.dialogSelected,
        dialogActiveKey: state.dialogActiveKey,
        dialogScrollTop: Math.max(0, Math.round(state.dialogScrollTop || 0))
      }));
    } catch (_) {}
  }
  loadState();

  var initialSavedKey = state.lastKey;
  var initialSavedScrollTop = state.treeScrollTop;
  var expandedGroups = new Set(hasSavedExpanded ? state.expandedGroups : ['basics']);
  var catalog;
  var group = state.dialogGroup || 'all';
  var selected = 'hello';
  var active = 'hello';
  var savedProjects;
  var drafts = Object.create(null);
  var treeEl = el('library-tree');
  var treeGroupEls = Object.create(null);
  var treeNodeEls = Object.create(null);
  var treeOrderedNodes = [];
  var treeBuilt = false;
  var treeQuery = '';
  var suppressTreeScroll = false;
  var hasInitializedTree = false;
  var treeScrollTimer = null;
  var dialogScrollTimer = null;
  var lastDraftSignature = '';

  function filePaths(project) {
    var paths = Object.keys(project.files || {'main.xu': project.source});
    return paths.includes('xu.xun') ? paths : paths.concat('xu.xun');
  }
  function refreshDrafts() {
    drafts = savedProjects ? savedProjects() : Object.create(null);
    var files = drafts.custom;
    if (!files) return;
    catalog.projects.custom = {
      group: 'drafts', draft: true, entry: 'main.xu', files: files,
      title: {zh: '自定义项目', en: 'Custom project'},
      description: {zh: '从文档带入的代码与当前会话中保存的文件。', en: 'Code opened from the documentation and files saved in this session.'}
    };
  }
  function projectFor(key, useDrafts) {
    var project = catalog.projects[key];
    if (!project) return null;
    return useDrafts && drafts[key] ? Object.assign({}, project, {
      files: drafts[key], draft: true, expected: null, exercise: null,
      description: {zh: '继续编辑这个项目在本次会话中保存的文件。', en: 'Continue editing the files saved for this project in this session.'}
    }) : project;
  }
  function projectHaystack(key, project) {
    var exercise = project.exercise ? [project.exercise.zh, project.exercise.en, getProp(project, 'exercise')] : [];
    return [
      key,
      project.title && project.title.zh,
      project.title && project.title.en,
      getProp(project, 'title'),
      project.description && project.description.zh,
      project.description && project.description.en,
      getProp(project, 'description')
    ].concat(exercise).concat(filePaths(project)).filter(Boolean).join(' ').toLowerCase();
  }
  function matchesQuery(key, project, query) {
    if (!query) return true;
    var words = query.split(/\s+/).filter(Boolean);
    if (!words.length) return true;
    var haystack = projectHaystack(key, project);
    return words.every(function (word) { return haystack.includes(word); });
  }
  function groupOfKey(key) {
    if (!catalog || !catalog.projects[key]) return null;
    if (key === 'custom') return 'drafts';
    return catalog.projects[key].group || null;
  }
  function treeGroupLabel(category) {
    var full = getProp(category, 'title');
    return full
      .replace(/\s*[·•]\s*\d+\s*个组件示例$/, '')
      .replace(/\s*\(\d+\s*examples?\)$/i, '');
  }
  function templateIconName(key, project) {
    if (project.draft || key === 'custom') return 'edit';
    if (project.expected && project.expected.kind === 'diagnostic') return 'alert-triangle';
    if (project.component || project.group === 'ui' || project.group === 'widgets') return 'xuui';
    return 'file-code';
  }
  function switchToProject(key) {
    if (!catalog || !catalog.projects[key]) return;
    if (key !== 'custom') state.lastKey = key;
    saveState();
    var select = el('ex');
    if (select) {
      select.value = key;
      if (typeof Event === 'function' && typeof select.dispatchEvent === 'function') {
        select.dispatchEvent(new Event('change'));
      }
    }
  }
  function isTreeVisible() {
    if (!treeEl) return false;
    if (typeof treeEl.clientHeight === 'number' && treeEl.clientHeight === 0) return false;
    return true;
  }

  /* Sidebar tabs & collapsible state */
  var tabTemplates = el('sidebar-tab-templates');
  var tabFiles = el('sidebar-tab-files');
  var paneTemplates = el('sidebar-templates');
  var paneFiles = el('sidebar-files');
  var toggleSidebarBtn = el('toggle-sidebar');
  function sourcePaneContainer() {
    var explorer = el('explorer');
    if (explorer && explorer.parentNode) return explorer.parentNode;
    var panes = el('panes');
    if (panes && typeof panes.querySelector === 'function') return panes.querySelector('.play-source-pane');
    return null;
  }
  function restoreTreePosition() {
    if (!treeEl || !treeBuilt) return;
    var activeGroup = (treeNodeEls[active] && treeNodeEls[active]._groupId) || groupOfKey(active);
    if (activeGroup && treeGroupEls[activeGroup] && !treeQuery) {
      expandedGroups.add(activeGroup);
      treeGroupEls[activeGroup].details.open = true;
    }
    var savedTop = state.treeScrollTop;
    if (typeof savedTop === 'number' && savedTop > 0) {
      treeEl.scrollTop = savedTop;
    }
    var applyAfterLayout = function () {
      if (!treeEl || !isTreeVisible()) return;
      if (typeof savedTop === 'number' && savedTop > 0) {
        treeEl.scrollTop = savedTop;
      }
      var activeBtn = treeNodeEls[active];
      if (!activeBtn) return;
      if (typeof savedTop === 'number' && savedTop > 0) {
        if (typeof activeBtn.getBoundingClientRect === 'function' && typeof treeEl.getBoundingClientRect === 'function') {
          var tRect = treeEl.getBoundingClientRect();
          var bRect = activeBtn.getBoundingClientRect();
          if (tRect.height > 0 && (bRect.bottom < tRect.top || bRect.top > tRect.bottom)) {
            if (typeof activeBtn.scrollIntoView === 'function') activeBtn.scrollIntoView({block: 'center'});
            state.treeScrollTop = treeEl.scrollTop || 0;
            saveState();
          }
        }
      } else if (typeof activeBtn.scrollIntoView === 'function') {
        activeBtn.scrollIntoView({block: 'center'});
        state.treeScrollTop = treeEl.scrollTop || 0;
        saveState();
      }
    };
    if (typeof requestAnimationFrame === 'function') requestAnimationFrame(applyAfterLayout);
    else applyAfterLayout();
  }
  function setSidebarTab(nextTab, moveFocus) {
    if (!tabTemplates || !tabFiles || !paneTemplates || !paneFiles) return;
    if (nextTab !== 'templates' && nextTab !== 'files') nextTab = 'templates';
    state.sidebarTab = nextTab;
    var isTemplates = nextTab === 'templates';
    tabTemplates.setAttribute('aria-selected', String(isTemplates));
    tabTemplates.tabIndex = isTemplates ? 0 : -1;
    tabFiles.setAttribute('aria-selected', String(!isTemplates));
    tabFiles.tabIndex = !isTemplates ? 0 : -1;
    paneTemplates.hidden = !isTemplates;
    paneFiles.hidden = isTemplates;
    if (isTemplates) restoreTreePosition();
    if (moveFocus) {
      var targetTab = isTemplates ? tabTemplates : tabFiles;
      if (typeof targetTab.focus === 'function') targetTab.focus();
    }
    saveState();
  }
  function setSidebarCollapsed(collapsed) {
    state.sidebarCollapsed = !!collapsed;
    var pane = sourcePaneContainer();
    if (pane) setClass(pane, 'is-sidebar-collapsed', state.sidebarCollapsed);
    if (toggleSidebarBtn) toggleSidebarBtn.setAttribute('aria-expanded', String(!state.sidebarCollapsed));
    if (!state.sidebarCollapsed && state.sidebarTab === 'templates') restoreTreePosition();
    saveState();
  }
  if (tabTemplates && tabFiles) {
    tabTemplates.addEventListener('click', function () { setSidebarTab('templates', false); });
    tabFiles.addEventListener('click', function () { setSidebarTab('files', false); });
    [tabTemplates, tabFiles].forEach(function (tabBtn) {
      tabBtn.addEventListener('keydown', function (event) {
        if (!event) return;
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight' || event.key === 'Home' || event.key === 'End') {
          if (typeof event.preventDefault === 'function') event.preventDefault();
          var target = event.key === 'Home' ? 'templates' : event.key === 'End' ? 'files' : (state.sidebarTab === 'templates' ? 'files' : 'templates');
          setSidebarTab(target, true);
        }
      });
    });
    setSidebarTab(state.sidebarTab, false);
  }
  if (toggleSidebarBtn) {
    toggleSidebarBtn.addEventListener('click', function () {
      setSidebarCollapsed(!state.sidebarCollapsed);
    });
    setSidebarCollapsed(state.sidebarCollapsed);
  }

  /* Left-side template tree */
  function createTreeNode(key, project, groupId) {
    var item = node('li', 'play-tree-item' + (key === active ? ' is-active' : ''));
    var button = node('button', 'play-template-node');
    button.type = 'button';
    if (button.dataset) button.dataset.projectKey = key;
    button._projectKey = key;
    button._groupId = groupId;
    button.setAttribute('aria-current', String(key === active));
    var titleText = getProp(project, 'title');
    var descText = getProp(project, 'description');
    button.title = descText ? titleText + ' — ' + descText : titleText;
    button.appendChild(icon(templateIconName(key, project)));
    button.appendChild(node('span', '', titleText));
    button.addEventListener('click', function () {
      if (treeEl && isTreeVisible()) state.treeScrollTop = treeEl.scrollTop || 0;
      suppressTreeScroll = true;
      try {
        switchToProject(key);
      } finally {
        suppressTreeScroll = false;
      }
      saveState();
    });
    button.addEventListener('dblclick', function () {
      if (active !== key) {
        if (treeEl && isTreeVisible()) state.treeScrollTop = treeEl.scrollTop || 0;
        suppressTreeScroll = true;
        try { switchToProject(key); } finally { suppressTreeScroll = false; }
      }
      var runBtn = el('run');
      if (runBtn && !runBtn.disabled && typeof runBtn.click === 'function') runBtn.click();
    });
    button.addEventListener('keydown', function (event) {
      if (!event || (event.key !== 'ArrowDown' && event.key !== 'ArrowUp')) return;
      var visible = visibleTreeNodes();
      if (!visible.length) return;
      var idx = visible.indexOf(button);
      if (idx === -1) return;
      if (typeof event.preventDefault === 'function') event.preventDefault();
      var next = visible[(idx + (event.key === 'ArrowDown' ? 1 : -1) + visible.length) % visible.length];
      if (next && typeof next.focus === 'function') next.focus();
    });
    item.appendChild(button);

    var quickRun = node('button', 'play-template-run');
    quickRun.type = 'button';
    quickRun.setAttribute('aria-label', text('运行 ', 'Run ') + titleText);
    quickRun.title = text('切换并运行', 'Switch and run');
    quickRun.appendChild(icon('play'));
    quickRun.addEventListener('click', function () {
      if (treeEl && isTreeVisible()) state.treeScrollTop = treeEl.scrollTop || 0;
      if (active !== key) {
        suppressTreeScroll = true;
        try { switchToProject(key); } finally { suppressTreeScroll = false; }
      }
      var mainRun = el('run');
      if (mainRun && !mainRun.disabled && typeof mainRun.click === 'function') mainRun.click();
    });
    item.appendChild(quickRun);
    return {item: item, button: button};
  }
  function createTreeGroup(groupId, titleText, fullTitleText, keys, useDrafts) {
    var details = node('details', 'play-tree-group');
    if (details.dataset) details.dataset.groupId = groupId;
    details._groupId = groupId;
    details.open = expandedGroups.has(groupId);
    var summary = node('summary');
    summary.title = fullTitleText || titleText;
    summary.appendChild(node('span', 'play-tree-group-title', titleText));
    summary.appendChild(node('span', 'play-tree-count', String(keys.length)));
    details.appendChild(summary);
    var list = node('ul');
    var nodes = [];
    keys.forEach(function (key) {
      var project = projectFor(key, useDrafts);
      if (!project) return;
      var created = createTreeNode(key, project, groupId);
      list.appendChild(created.item);
      treeNodeEls[key] = created.button;
      nodes.push({key: key, item: created.item, button: created.button});
    });
    details.appendChild(list);
    details.addEventListener('toggle', function () {
      if (treeQuery) return;
      if (details.open) expandedGroups.add(groupId);
      else expandedGroups.delete(groupId);
      saveState();
    });
    treeGroupEls[groupId] = {details: details, summary: summary, list: list, nodes: nodes};
    return details;
  }
  function rebuildOrderedNodes() {
    treeOrderedNodes = [];
    Object.keys(treeGroupEls).forEach(function (gid) {
      treeGroupEls[gid].nodes.forEach(function (entry) {
        treeOrderedNodes.push(entry.button);
      });
    });
  }
  function visibleTreeNodes() {
    return treeOrderedNodes.filter(function (btn) {
      var parentItem = btn.parentNode;
      var gid = btn._groupId;
      var groupEntry = gid && treeGroupEls[gid];
      if (!groupEntry || groupEntry.details.hidden || (parentItem && parentItem.hidden)) return false;
      return !!groupEntry.details.open;
    });
  }
  function matchingTreeNodes() {
    return treeOrderedNodes.filter(function (btn) {
      var parentItem = btn.parentNode;
      var gid = btn._groupId;
      var groupEntry = gid && treeGroupEls[gid];
      return !!(groupEntry && !groupEntry.details.hidden && (!parentItem || !parentItem.hidden));
    });
  }
  function syncDraftTreeGroup() {
    if (!treeEl || !catalog) return;
    var draftKeys = Object.keys(drafts);
    var sig = draftKeys.slice().sort().join(',');
    if (sig === lastDraftSignature) return;
    lastDraftSignature = sig;
    var existing = treeGroupEls.drafts;
    if (existing && existing.details && existing.details.parentNode === treeEl && typeof treeEl.removeChild === 'function') {
      treeEl.removeChild(existing.details);
    }
    delete treeGroupEls.drafts;
    if (treeNodeEls.custom && treeNodeEls.custom._groupId === 'drafts') delete treeNodeEls.custom;
    if (draftKeys.length) {
      var customKeys = draftKeys.filter(function (k) { return k === 'custom'; });
      if (customKeys.length) {
        var title = text('我的草稿', 'My drafts');
        treeEl.appendChild(createTreeGroup('drafts', title, title, customKeys, true));
      }
    }
    rebuildOrderedNodes();
  }
  function buildTree() {
    if (!treeEl || !catalog) return;
    treeEl.textContent = '';
    treeGroupEls = Object.create(null);
    treeNodeEls = Object.create(null);
    treeOrderedNodes = [];
    lastDraftSignature = '';
    catalog.groups.forEach(function (category) {
      var keys = Object.keys(catalog.projects).filter(function (key) {
        var project = catalog.projects[key];
        return project && !project.hidden && project.group === category.id;
      });
      if (!keys.length) return;
      var fullTitle = getProp(category, 'title');
      treeEl.appendChild(createTreeGroup(category.id, treeGroupLabel(category), fullTitle, keys, false));
    });
    syncDraftTreeGroup();
    rebuildOrderedNodes();
    treeBuilt = true;
    applyTreeFilter();
  }
  function applyTreeFilter() {
    if (!treeEl || !treeBuilt || !catalog) return;
    var searchInput = el('tree-search');
    var clearBtn = el('tree-search-clear');
    var emptyEl = el('tree-empty');
    var countEl = el('tree-count');
    var prevBtn = el('tree-prev');
    var nextBtn = el('tree-next');
    treeQuery = searchInput ? searchInput.value.trim().toLowerCase() : '';
    if (clearBtn) clearBtn.hidden = !treeQuery;
    var matchCount = 0;
    Object.keys(treeGroupEls).forEach(function (gid) {
      var entry = treeGroupEls[gid];
      var groupVisible = 0;
      entry.nodes.forEach(function (itemEntry) {
        var project = projectFor(itemEntry.key, gid === 'drafts');
        var matched = !!project && matchesQuery(itemEntry.key, project, treeQuery);
        itemEntry.item.hidden = !matched;
        if (matched) {
          groupVisible++;
          matchCount++;
        }
      });
      entry.details.hidden = groupVisible === 0;
      if (treeQuery) {
        entry.details.open = groupVisible > 0;
      } else {
        entry.details.open = expandedGroups.has(gid);
      }
    });
    if (emptyEl) emptyEl.hidden = matchCount > 0;
    if (countEl) countEl.textContent = matchCount + text(' 个模板', ' templates');
    if (prevBtn) prevBtn.disabled = matchCount <= 1;
    if (nextBtn) nextBtn.disabled = matchCount <= 1;
  }
  function revealTreeKey(key, block) {
    if (!treeEl || !treeBuilt) return;
    var btn = treeNodeEls[key];
    var gid = (btn && btn._groupId) || groupOfKey(key);
    if (gid && treeGroupEls[gid]) {
      expandedGroups.add(gid);
      treeGroupEls[gid].details.open = true;
    }
    if (btn && typeof btn.scrollIntoView === 'function') {
      btn.scrollIntoView({block: block || 'nearest'});
    }
    if (isTreeVisible()) state.treeScrollTop = treeEl.scrollTop || 0;
    saveState();
  }
  function stepTemplate(delta) {
    if (!treeBuilt) return;
    var nodes = matchingTreeNodes();
    if (!nodes.length) return;
    var idx = nodes.findIndex(function (btn) {
      return ((btn.dataset && btn.dataset.projectKey) || btn._projectKey) === active;
    });
    var nextIdx = idx < 0 ? (delta > 0 ? 0 : nodes.length - 1) : (idx + delta + nodes.length) % nodes.length;
    var targetBtn = nodes[nextIdx];
    var targetKey = (targetBtn.dataset && targetBtn.dataset.projectKey) || targetBtn._projectKey;
    if (!targetKey) return;
    switchToProject(targetKey);
  }
  function syncTreeActive(key, revealMode) {
    if (!treeEl || !treeBuilt) return;
    syncDraftTreeGroup();
    var activeGroup = (treeNodeEls[key] && treeNodeEls[key]._groupId) || groupOfKey(key);
    Object.keys(treeNodeEls).forEach(function (nodeKey) {
      var btn = treeNodeEls[nodeKey];
      var isCurrent = nodeKey === key;
      btn.setAttribute('aria-current', String(isCurrent));
      setClass(btn.parentNode, 'is-active', isCurrent);
    });
    Object.keys(treeGroupEls).forEach(function (gid) {
      setClass(treeGroupEls[gid].details, 'has-active', gid === activeGroup);
    });
    if (revealMode === 'none') return;
    if (revealMode === 'restore') {
      if (activeGroup && treeGroupEls[activeGroup]) {
        expandedGroups.add(activeGroup);
        treeGroupEls[activeGroup].details.open = true;
      }
      if (initialSavedKey && initialSavedKey === key && typeof initialSavedScrollTop === 'number' && initialSavedScrollTop > 0) {
        state.treeScrollTop = initialSavedScrollTop;
        restoreTreePosition();
      } else {
        restoreTreePosition();
      }
      saveState();
      return;
    }
    if (revealMode === 'reveal') {
      revealTreeKey(key, 'nearest');
    }
  }

  if (treeEl) {
    treeEl.addEventListener('scroll', function () {
      if (!isTreeVisible()) return;
      state.treeScrollTop = treeEl.scrollTop || 0;
      clearTimeout(treeScrollTimer);
      treeScrollTimer = setTimeout(saveState, 120);
    });
  }
  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
    window.addEventListener('pagehide', function () {
      if (treeEl && state.sidebarTab === 'templates' && isTreeVisible()) state.treeScrollTop = treeEl.scrollTop || 0;
      saveState();
    });
  }
  var treeSearchInput = el('tree-search');
  if (treeSearchInput) {
    treeSearchInput.addEventListener('input', function () {
      applyTreeFilter();
      if (!treeQuery) syncTreeActive(active, 'reveal');
    });
    treeSearchInput.addEventListener('keydown', function (event) {
      if (!event) return;
      if (event.key === 'Escape' && treeSearchInput.value) {
        if (typeof event.preventDefault === 'function') event.preventDefault();
        treeSearchInput.value = '';
        applyTreeFilter();
        syncTreeActive(active, 'reveal');
      } else if (event.key === 'ArrowDown') {
        var visible = visibleTreeNodes();
        if (visible.length) {
          if (typeof event.preventDefault === 'function') event.preventDefault();
          if (typeof visible[0].focus === 'function') visible[0].focus();
        }
      } else if (event.key === 'Enter') {
        var matched = visibleTreeNodes();
        if (matched.length) {
          if (typeof event.preventDefault === 'function') event.preventDefault();
          var firstKey = (matched[0].dataset && matched[0].dataset.projectKey) || matched[0]._projectKey;
          if (firstKey) {
            suppressTreeScroll = true;
            try { switchToProject(firstKey); } finally { suppressTreeScroll = false; }
          }
        }
      }
    });
  }
  function clearTreeSearch(focusInput) {
    if (!treeSearchInput) return;
    treeSearchInput.value = '';
    applyTreeFilter();
    syncTreeActive(active, 'reveal');
    if (focusInput && typeof treeSearchInput.focus === 'function') treeSearchInput.focus();
  }
  if (el('tree-search-clear')) {
    el('tree-search-clear').addEventListener('click', function () { clearTreeSearch(true); });
  }
  if (el('tree-reset')) {
    el('tree-reset').addEventListener('click', function () { clearTreeSearch(true); });
  }
  if (el('tree-locate')) {
    el('tree-locate').addEventListener('click', function () {
      if (!catalog) return;
      setSidebarTab('templates', false);
      if (treeSearchInput && treeSearchInput.value && (!treeNodeEls[active] || (treeNodeEls[active].parentNode && treeNodeEls[active].parentNode.hidden))) {
        treeSearchInput.value = '';
        applyTreeFilter();
      }
      revealTreeKey(active, 'center');
      if (treeNodeEls[active] && typeof treeNodeEls[active].focus === 'function') treeNodeEls[active].focus();
    });
  }
  if (el('tree-prev')) {
    el('tree-prev').addEventListener('click', function () { stepTemplate(-1); });
  }
  if (el('tree-next')) {
    el('tree-next').addEventListener('click', function () { stepTemplate(1); });
  }

  /* Detail modal (#xu-play-library) */
  function renderDetail(key) {
    var project = projectFor(key, group === 'drafts');
    if (!project) return;
    var detail = el('library-detail');
    detail.textContent = '';
    detail.appendChild(node('p', 'play-template-kicker', (project.draft ? text('会话草稿', 'SESSION DRAFT') : text('项目模板', 'PROJECT TEMPLATE')) + ' / ' + key));
    detail.appendChild(node('h3', '', getProp(project, 'title')));
    detail.appendChild(node('p', 'play-template-description', getProp(project, 'description')));
    var heading = node('h4', '', text('项目文件', 'Project files'));
    detail.appendChild(heading);
    var fileList = node('ul', 'play-template-files');
    filePaths(project).forEach(function (path) {
      var item = node('li');
      item.appendChild(icon(path.endsWith('.xu') ? 'file-code' : 'file-text'));
      item.appendChild(node('span', '', path));
      if (path === (project.entry || 'main.xu')) item.appendChild(node('small', '', text('入口', 'Entry')));
      fileList.appendChild(item);
    });
    detail.appendChild(fileList);
    var expected = project.expected;
    if (expected) {
      detail.appendChild(node('h4', '', expected.kind === 'diagnostic' ? text('预期：编译诊断', 'Expected: compiler diagnostic') : text('模板预期输出', 'Template output')));
      detail.appendChild(node('pre', 'play-template-expected' + (expected.kind === 'diagnostic' ? ' is-diagnostic' : ''), expected.value || text('（无输出，正常退出）', '(no output, successful exit)')));
    }
    if (project.exercise) {
      detail.appendChild(node('h4', '', text('试着修改', 'Try a change')));
      detail.appendChild(node('p', 'play-template-exercise', getProp(project, 'exercise')));
    }
    el('library-open').textContent = key === active ? text('继续编辑', 'Continue editing') : project.draft ? text('打开草稿', 'Open draft') : text('打开项目', 'Open project');
    el('library-open').appendChild(icon('arrow-right'));
  }
  function render() {
    if (window.XuPlayMobile) window.XuPlayMobile.templateList();
    var query = el('library-search').value.trim().toLowerCase();
    var keys = Object.keys(catalog.projects).filter(function (key) {
      var project = projectFor(key, group === 'drafts');
      if (!project) return false;
      if (group === 'drafts') {
        if (!drafts[key]) return false;
      } else if (project.hidden || (group !== 'all' && project.group !== group)) return false;
      return matchesQuery(key, project, query);
    });
    var navigation = el('library-groups');
    navigation.textContent = '';
    var groups = catalog.groups.slice();
    if (Object.keys(drafts).length) groups.push({id: 'drafts', title: {zh: '我的草稿', en: 'My drafts'}});
    [{id: 'all', title: {zh: '全部', en: 'All projects'}}].concat(groups).forEach(function (category) {
      var button = node('button', '', getProp(category, 'title'));
      button.type = 'button';
      button.setAttribute('aria-pressed', String(category.id === group));
      button.addEventListener('click', function () {
        group = category.id;
        state.dialogGroup = group;
        state.dialogScrollTop = 0;
        el('library-search').value = '';
        render();
        state.dialogSelected = selected;
        saveState();
        // Re-rendering replaces the button that received focus.
        Array.from(navigation.children).find(function (item) { return item.getAttribute('aria-pressed') === 'true'; }).focus();
      });
      navigation.appendChild(button);
    });
    var category = catalog.groups.find(function (item) { return item.id === group; });
    el('library-group-help').textContent = group === 'drafts' ? text('本次会话中打开过的项目，保留你添加的文件与修改。', 'Projects opened in this session, including your added files and edits.') : category ? getProp(category, 'description') : text('从语言入门到多个文件，选择你想完成的目标。', 'Choose a goal, from language basics to a project with several files.');
    el('library-count').textContent = keys.length + text(' 个项目', ' projects');
    var list = el('library-list');
    list.textContent = '';
    var empty = !keys.length;
    var ui = empty && group === 'ui' && !query;
    el('library-detail').hidden = empty;
    el('library-empty').hidden = !empty || ui;
    el('library-ui').hidden = !ui;
    el('library-open').disabled = empty;
    if (empty) return;
    if (!keys.includes(selected)) selected = keys[0];
    keys.forEach(function (key) {
      var project = projectFor(key, group === 'drafts');
      var button = node('button', 'play-template-item');
      button.type = 'button';
      if (button.dataset) button.dataset.projectKey = key;
      button._projectKey = key;
      button.setAttribute('aria-current', String(key === selected));
      var title = node('span', 'play-template-item-title', getProp(project, 'title'));
      var badge = project.expected && project.expected.kind === 'diagnostic' ? text('诊断练习', 'Diagnostic') : filePaths(project).length + text(' 个文件', ' files');
      title.appendChild(node('small', '', badge));
      button.appendChild(title);
      button.appendChild(node('span', 'play-template-item-description', getProp(project, 'description')));
      button.addEventListener('click', function () {
        selected = key;
        state.dialogSelected = key;
        state.dialogActiveKey = active;
        Array.from(list.children).forEach(function (item) { item.setAttribute('aria-current', String(item === button)); });
        renderDetail(key);
        saveState();
        if (window.XuPlayMobile) window.XuPlayMobile.templateDetail();
      });
      button.addEventListener('dblclick', function () {
        selected = key;
        el('library-open').click();
      });
      list.appendChild(button);
    });
    renderDetail(selected);
  }
  var dialogList = el('library-list');
  if (dialogList) {
    dialogList.addEventListener('scroll', function () {
      state.dialogScrollTop = dialogList.scrollTop || 0;
      clearTimeout(dialogScrollTimer);
      dialogScrollTimer = setTimeout(saveState, 120);
    });
  }
  function openLibraryModal(focusActive) {
    if (!catalog) return;
    refreshDrafts();
    var activeChanged = state.dialogActiveKey !== active;
    if (focusActive || activeChanged || !state.dialogSelected) {
      selected = active;
      if (group !== 'all') {
        var nextGroup = group;
        if (group === 'drafts') {
          if (!drafts[active]) nextGroup = 'all';
        } else {
          var activeProject = catalog.projects[active];
          if (!activeProject || activeProject.hidden || activeProject.group !== group) {
            nextGroup = (activeProject && !activeProject.hidden && activeProject.group) ? activeProject.group : 'all';
          }
        }
        if (nextGroup !== group) {
          group = nextGroup;
          state.dialogScrollTop = 0;
        }
      }
      if (focusActive) state.dialogScrollTop = 0;
    } else {
      selected = state.dialogSelected || active;
    }
    state.dialogActiveKey = active;
    state.dialogGroup = group;
    state.dialogSelected = selected;
    el('library-search').value = '';
    render();
    dialog.showModal();
    if (dialogList) {
      if (typeof state.dialogScrollTop === 'number' && state.dialogScrollTop > 0) {
        dialogList.scrollTop = state.dialogScrollTop;
      } else {
        var currentBtn = Array.from(dialogList.children).find(function (item) {
          return item.getAttribute && item.getAttribute('aria-current') === 'true';
        });
        if (currentBtn && typeof currentBtn.scrollIntoView === 'function') currentBtn.scrollIntoView({block: 'nearest'});
      }
    }
    saveState();
    el('library-search').focus();
  }
  el('browse').addEventListener('click', function () { openLibraryModal(false); });
  if (el('tree-detail')) {
    el('tree-detail').addEventListener('click', function () { openLibraryModal(true); });
  }
  dialog.addEventListener('click', function (event) {
    if (event && event.target === dialog && typeof dialog.close === 'function') dialog.close();
  });
  if (typeof dialog.addEventListener === 'function') {
    dialog.addEventListener('close', function () {
      if (dialogList) state.dialogScrollTop = dialogList.scrollTop || 0;
      state.dialogGroup = group;
      state.dialogSelected = selected;
      state.dialogActiveKey = active;
      saveState();
    });
  }
  el('library-close').addEventListener('click', function () { dialog.close(); });
  el('library-search').addEventListener('input', render);
  el('library-search').addEventListener('keydown', function (event) {
    if (!event) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      var list = el('library-list');
      var items = Array.from((list && list.children) || []);
      if (!items.length) return;
      var currentIndex = items.findIndex(function (item) {
        return typeof item.getAttribute === 'function' && item.getAttribute('aria-current') === 'true';
      });
      var step = event.key === 'ArrowDown' ? 1 : -1;
      var nextIndex = currentIndex < 0 ? (step > 0 ? 0 : items.length - 1) : (currentIndex + step + items.length) % items.length;
      var nextBtn = items[nextIndex];
      var nextKey = (nextBtn.dataset && nextBtn.dataset.projectKey) || nextBtn._projectKey;
      if (typeof event.preventDefault === 'function') event.preventDefault();
      if (nextKey) {
        selected = nextKey;
        state.dialogSelected = nextKey;
        items.forEach(function (item) {
          if (typeof item.setAttribute === 'function') item.setAttribute('aria-current', String(item === nextBtn));
        });
        renderDetail(selected);
        if (typeof nextBtn.scrollIntoView === 'function') nextBtn.scrollIntoView({block: 'nearest'});
      }
    } else if (event.key === 'Enter' && !el('library-open').disabled) {
      if (typeof event.preventDefault === 'function') event.preventDefault();
      el('library-open').click();
    }
  });
  var navGroups = el('library-groups');
  if (navGroups) {
    navGroups.addEventListener('wheel', function (event) {
      if (event.deltaY && !event.deltaX) {
        event.preventDefault();
        navGroups.scrollLeft += event.deltaY;
      }
    }, { passive: false });
  }
  el('library-reset').addEventListener('click', function () {
    group = 'all';
    state.dialogGroup = 'all';
    state.dialogScrollTop = 0;
    el('library-search').value = '';
    render();
    state.dialogSelected = selected;
    saveState();
    el('library-search').focus();
  });
  el('library-open').addEventListener('click', function () {
    if (!catalog.projects[selected]) return;
    if (dialogList) state.dialogScrollTop = dialogList.scrollTop || 0;
    state.dialogGroup = group;
    state.dialogSelected = selected;
    switchToProject(selected);
    state.dialogActiveKey = active;
    saveState();
    dialog.close();
  });
  window.XuPlayLibrary = {
    load: function (value, getSavedProjects) {
      catalog = {groups: value.groups, projects: Object.assign({}, value.projects)};
      var select = el('ex');
      var current = select.value || 'hello';
      select.textContent = '';
      Object.keys(catalog.projects).concat(['custom']).forEach(function (key) {
        var option = node('option', '', key === 'custom' ? text('自定义项目', 'Custom project') : getProp(catalog.projects[key], 'title'));
        option.value = key;
        select.appendChild(option);
      });
      select.value = current;
      savedProjects = getSavedProjects;
      refreshDrafts();
      buildTree();
      el('browse').disabled = false;
    },
    setActive: function (key) {
      refreshDrafts();
      active = key;
      if (key && key !== 'custom') state.lastKey = key;
      var project = catalog && catalog.projects[key];
      el('project-title').textContent = project ? getProp(project, 'title') : text('自定义项目', 'Custom project');
      if (treeBuilt) {
        var mode = suppressTreeScroll ? 'none' : !hasInitializedTree ? 'restore' : 'reveal';
        hasInitializedTree = true;
        syncTreeActive(key, mode);
      }
      saveState();
    },
    getLastKey: function () {
      return state.lastKey && state.lastKey !== 'custom' ? state.lastKey : null;
    },
    restoreTreePosition: restoreTreePosition
  };
}());
