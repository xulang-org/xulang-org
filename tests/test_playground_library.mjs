import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';
import assert from 'node:assert/strict';

const catalog = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url), 'utf8'));
const visibleProjects = Object.values(catalog.projects).filter(project => !project.hidden).length;
const uiProjects = Object.values(catalog.projects).filter(project => project.group === 'ui' && !project.hidden).length;

class Element {
  constructor(tag = 'div') {
    this.tag = tag;
    this.children = [];
    this.listeners = {};
    this.attributes = {};
    this.value = '';
    this.className = '';
    this.dataset = {};
    this.scrollTop = 0;
    this.scrollLeft = 0;
  }
  set textContent(value) { this.content = value; this.children = []; }
  get textContent() { return (this.content || '') + this.children.map(child => child.textContent).join(''); }
  appendChild(child) { this.children.push(child); child.parentNode = this; return child; }
  removeChild(child) {
    const idx = this.children.indexOf(child);
    if (idx !== -1) this.children.splice(idx, 1);
    child.parentNode = null;
    return child;
  }
  setAttribute(key, value) { this.attributes[key] = value; }
  getAttribute(key) { return this.attributes[key]; }
  addEventListener(type, handler) { (this.listeners[type] ||= []).push(handler); }
  dispatchEvent(event) { for (const handler of this.listeners[event.type] || []) handler(event); }
  click() { if (!this.disabled) this.dispatchEvent({type: 'click'}); }
  focus() { this.focused = true; }
  showModal() { this.open = true; }
  close() { this.open = false; this.dispatchEvent({type: 'close'}); }
}

function mount(saved = {}, lang = 'en', options = {}) {
  const elements = Object.create(null);
  const get = name => elements['xu-play-' + name] ||= new Element();
  if (options.withTree !== false) {
    // Wire explorer -> source-pane parent relationship so sidebar collapse works.
    get('source-pane').appendChild(get('explorer'));
    get('library-tree');
    get('sidebar-tab-templates');
    get('sidebar-tab-files');
    get('sidebar-templates');
    get('sidebar-files');
    get('tree-search');
    get('tree-search-clear');
    get('tree-locate');
    get('tree-empty');
    get('tree-reset');
    get('tree-count');
    get('tree-prev');
    get('tree-next');
    get('tree-detail');
    get('toggle-sidebar');
    get('run');
  }
  const storageMap = options.storage || new Map();
  const localStorageMock = {
    getItem: key => (storageMap.has(key) ? storageMap.get(key) : null),
    setItem: (key, val) => storageMap.set(key, String(val))
  };
  const context = {
    document: {getElementById: id => get(id.replace('xu-play-', '')), createElement: tag => new Element(tag), documentElement: {lang}},
    window: {addEventListener() {}},
    localStorage: localStorageMock,
    setTimeout,
    clearTimeout,
    Event: class { constructor(type) { this.type = type; } }
  };
  vm.runInNewContext(readFileSync(new URL('../www/xu-play-library.js', import.meta.url), 'utf8'), context);
  context.window.XuPlayLibrary.load(catalog, () => saved);
  const initialActive = options.initialActive || 'hello';
  context.window.XuPlayLibrary.setActive(initialActive);
  if (options.openDialog !== false) get('browse').click();
  return {
    get,
    storage: storageMap,
    library: context.window.XuPlayLibrary,
    search(value) { get('library-search').value = value; get('library-search').dispatchEvent({type: 'input'}); },
    category(name) { get('library-groups').children.find(button => button.textContent === name).click(); },
    treeSearch(value) { get('tree-search').value = value; get('tree-search').dispatchEvent({type: 'input'}); },
    findTreeGroup(id) { return get('library-tree').children.find(d => d.dataset.groupId === id); },
    findTreeNode(key) {
      for (const grp of get('library-tree').children) {
        const list = grp.children[1];
        for (const li of list.children) {
          const btn = li.children[0];
          if (btn.dataset.projectKey === key) return btn;
        }
      }
      return null;
    },
    findTreeRunButton(key) {
      for (const grp of get('library-tree').children) {
        const list = grp.children[1];
        for (const li of list.children) {
          const btn = li.children[0];
          if (btn.dataset.projectKey === key) return li.children[1];
        }
      }
      return null;
    }
  };
}

test('search finds a project by filename and previews its complete file set', () => {
  const page = mount();
  assert.equal(page.get('library-list').children.length, visibleProjects);
  page.search('pricing.xu');
  assert.ok(page.get('library-list').children.length >= 1);
  const detail = page.get('library-detail').textContent;
  for (const value of ['main.xu', 'pricing.xu', 'notes/README.md', 'xu.xun', '180']) assert.ok(detail.includes(value), value);
});

test('diagnostics and UI categories make their expected behavior explicit', () => {
  const page = mount();
  page.category('Diagnostics');
  assert.equal(page.get('library-list').children.length, 2);
  page.get('library-list').children.find(button => button.textContent.includes('Borrow checking')).click();
  assert.match(page.get('library-detail').textContent, /compiler diagnostic/);
  page.category('UI & assets');
  assert.equal(page.get('library-ui').hidden, true);
  assert.equal(page.get('library-list').children.length, uiProjects);
  assert.equal(page.get('library-open').disabled, false);
});

test('a search with no result offers a working clear-filters action', () => {
  const page = mount();
  page.search('not-a-project-92816');
  assert.equal(page.get('library-empty').hidden, false);
  assert.equal(page.get('library-open').disabled, true);
  page.get('library-reset').click();
  assert.equal(page.get('library-list').children.length, visibleProjects);
  assert.equal(page.get('library-open').disabled, false);
});

test('custom and legacy drafts can be reopened with their actual files', () => {
  const page = mount({
    custom: {'main.xu': '@main', 'notes/draft.md': 'my notes', 'xu.xun': 'manifest'},
    coroutine: {'main.xu': '@main', 'legacy.xu': 'retained source'}
  });
  page.category('My drafts');
  assert.equal(page.get('library-list').children.length, 2);
  page.get('library-list').children.find(button => button.textContent.includes('Custom project')).click();
  assert.match(page.get('library-detail').textContent, /notes\/draft.md/);
  assert.doesNotMatch(page.get('library-detail').textContent, /Template output/);
  let changed = false;
  page.get('ex').addEventListener('change', () => { changed = true; });
  page.get('library-open').click();
  assert.equal(page.get('ex').value, 'custom');
  assert.equal(page.get('library').open, false);
  assert.equal(changed, true);
});

test('selecting a template does not load it before Open project is pressed', () => {
  const page = mount();
  let changed = false;
  page.get('ex').addEventListener('change', () => { changed = true; });
  page.search('checkout');
  assert.equal(changed, false);
  page.get('library-open').click();
  assert.equal(changed, true);
  assert.equal(page.get('ex').value, 'checkout');
});

test('category navigation translates vertical mouse wheel to horizontal scrolling', () => {
  const page = mount();
  const nav = page.get('library-groups');
  let prevented = false;
  nav.scrollLeft = 0;
  nav.dispatchEvent({
    type: 'wheel',
    deltaY: 60,
    deltaX: 0,
    preventDefault() { prevented = true; }
  });
  assert.equal(prevented, true);
  assert.equal(nav.scrollLeft, 60);
});

test('search finds UI components by localized exercise keywords like 图表', () => {
  const page = mount();
  page.search('图表');
  assert.ok(page.get('library-list').children.length >= 1);
  assert.match(page.get('library-detail').textContent, /Chart/);
});

test('non-en/zh locales display exercise text and support keyboard navigation, dblclick, and backdrop close', () => {
  const page = mount({}, 'ja');
  assert.ok(page.get('library-detail').textContent.includes('Try a change'));
  const helloExercise = catalog.projects.hello.exercise.en;
  assert.ok(page.get('library-detail').textContent.includes(helloExercise));

  const searchInput = page.get('library-search');
  const firstSelected = page.get('library-list').children.find(b => b.getAttribute('aria-current') === 'true').textContent;
  searchInput.dispatchEvent({type: 'keydown', key: 'ArrowDown', preventDefault() {}});
  const secondBtn = page.get('library-list').children.find(b => b.getAttribute('aria-current') === 'true');
  assert.notEqual(secondBtn.textContent, firstSelected);

  searchInput.dispatchEvent({type: 'keydown', key: 'ArrowUp', preventDefault() {}});
  const backBtn = page.get('library-list').children.find(b => b.getAttribute('aria-current') === 'true');
  assert.equal(backBtn.textContent, firstSelected);

  // Backdrop click closes dialog without changing selected project
  const dialog = page.get('library');
  dialog.dispatchEvent({type: 'click', target: dialog});
  assert.equal(dialog.open, false);

  // Reopen, move down once, and press Enter to open
  page.get('browse').click();
  let changed = false;
  page.get('ex').addEventListener('change', () => { changed = true; });
  searchInput.dispatchEvent({type: 'keydown', key: 'ArrowDown', preventDefault() {}});
  searchInput.dispatchEvent({type: 'keydown', key: 'Enter', preventDefault() {}});
  assert.equal(changed, true);
  assert.equal(dialog.open, false);

  // Reopen and dblclick a template item to open directly
  page.get('browse').click();
  changed = false;
  const targetItem = page.get('library-list').children[2];
  targetItem.dispatchEvent({type: 'dblclick'});
  assert.equal(changed, true);
  assert.equal(dialog.open, false);
});

test('left template tree switches immediately on click, preserves scroll, and runs on dblclick', () => {
  const page = mount({}, 'zh', {openDialog: false});
  const tree = page.get('library-tree');
  assert.equal(tree.children.length, catalog.groups.length);
  assert.equal(page.findTreeGroup('basics').open, true);
  assert.equal(page.findTreeGroup('widgets').open, false);

  // Expand widgets group, scroll down, and click a widget item
  const widgetsGroup = page.findTreeGroup('widgets');
  widgetsGroup.open = true;
  widgetsGroup.dispatchEvent({type: 'toggle'});
  tree.scrollTop = 420;
  let scrolledIntoView = false;
  const sliderBtn = page.findTreeNode('widget-slider');
  sliderBtn.scrollIntoView = () => { scrolledIntoView = true; };

  let changed = false;
  page.get('ex').addEventListener('change', () => {
    changed = true;
    page.library.setActive(page.get('ex').value);
  });
  sliderBtn.click();
  assert.equal(changed, true);
  assert.equal(page.get('ex').value, 'widget-slider');
  assert.equal(sliderBtn.getAttribute('aria-current'), 'true');
  assert.equal(page.get('library').open, undefined);
  assert.equal(scrolledIntoView, false);
  assert.equal(tree.scrollTop, 420);

  // Double-clicking a tree item triggers run
  let ran = false;
  page.get('run').addEventListener('click', () => { ran = true; });
  sliderBtn.dispatchEvent({type: 'dblclick'});
  assert.equal(ran, true);
});

test('tree state (lastKey, expandedGroups, scrollTop, sidebarTab, sidebarCollapsed) persists across reloads', () => {
  const storage = new Map();
  const page1 = mount({}, 'zh', {openDialog: false, storage});
  const widgetsGroup = page1.findTreeGroup('widgets');
  widgetsGroup.open = true;
  widgetsGroup.dispatchEvent({type: 'toggle'});
  page1.get('library-tree').scrollTop = 365;
  page1.get('ex').addEventListener('change', () => page1.library.setActive(page1.get('ex').value));
  page1.findTreeNode('widget-table').click();
  page1.get('sidebar-tab-files').click();
  page1.get('toggle-sidebar').click();

  const page2 = mount({}, 'zh', {openDialog: false, storage, initialActive: 'widget-table'});
  assert.equal(page2.library.getLastKey(), 'widget-table');
  assert.equal(page2.findTreeGroup('widgets').open, true);
  assert.equal(page2.get('library-tree').scrollTop, 365);
  assert.equal(page2.get('sidebar-tab-files').getAttribute('aria-selected'), 'true');
  assert.equal(page2.get('sidebar-templates').hidden, true);
  assert.equal(page2.get('sidebar-files').hidden, false);
  assert.equal(page2.get('toggle-sidebar').getAttribute('aria-expanded'), 'false');
  assert.ok(page2.get('source-pane').className.includes('is-sidebar-collapsed'));
});

test('tree search filters groups without clobbering saved expanded state and locate reveals active item', () => {
  const page = mount({}, 'zh', {openDialog: false});
  assert.equal(page.findTreeGroup('basics').open, true);
  assert.equal(page.findTreeGroup('checks').open, false);

  page.treeSearch('borrow');
  assert.equal(page.findTreeGroup('checks').hidden, false);
  assert.equal(page.findTreeGroup('checks').open, true);
  assert.equal(page.findTreeGroup('basics').hidden, true);
  assert.equal(page.get('tree-search-clear').hidden, false);

  // Clicking a search result switches project without losing search
  page.get('ex').addEventListener('change', () => page.library.setActive(page.get('ex').value));
  page.findTreeNode('borrow').click();
  assert.equal(page.get('ex').value, 'borrow');
  assert.equal(page.get('tree-search').value, 'borrow');

  // Clearing search restores saved groups plus active item's group
  page.get('tree-search-clear').click();
  assert.equal(page.get('tree-search').value, '');
  assert.equal(page.findTreeGroup('basics').open, true);
  assert.equal(page.findTreeGroup('checks').open, true);

  // Switching sidebar tab via keyboard and locating active template
  page.get('sidebar-tab-templates').dispatchEvent({type: 'keydown', key: 'ArrowRight', preventDefault() {}});
  assert.equal(page.get('sidebar-files').hidden, false);
  page.get('tree-locate').click();
  assert.equal(page.get('sidebar-templates').hidden, false);
  assert.equal(page.findTreeNode('borrow').focused, true);
});

test('reopening template modal preserves browsed category vs explicit active details', () => {
  const storage = new Map();
  const page = mount({}, 'en', {storage});
  page.get('ex').addEventListener('change', () => page.library.setActive(page.get('ex').value));

  // Switch active template to widget-slider (in widgets category) via tree
  page.findTreeNode('widget-slider').click();
  page.get('browse').click();
  // Browse another category ('Language basics') and close modal without opening
  page.category('Language basics');
  page.get('library-list').scrollTop = 180;
  page.get('library-list').children[2].click();
  page.get('library-close').click();

  // Reopening via #xu-play-browse preserves 'Language basics' & scrollTop because active did not change
  page.get('browse').click();
  const pressedGroup = page.get('library-groups').children.find(b => b.getAttribute('aria-pressed') === 'true');
  assert.equal(pressedGroup.textContent, 'Language basics');
  assert.equal(page.get('library-list').scrollTop, 180);
  page.get('library-close').click();

  // Clicking #xu-play-tree-detail explicitly inspects the active template ('widget-slider')
  page.get('tree-detail').click();
  const detailGroup = page.get('library-groups').children.find(b => b.getAttribute('aria-pressed') === 'true');
  assert.match(detailGroup.textContent, /XUUI Component Catalog/);
  assert.match(page.get('library-detail').textContent, /widget-slider/);
});

test('inline tree quick-run button switches and runs immediately without scroll reset', () => {
  const page = mount({}, 'zh', {openDialog: false});
  const tree = page.get('library-tree');
  tree.scrollTop = 280;
  let changed = false;
  let ran = false;
  page.get('ex').addEventListener('change', () => {
    changed = true;
    page.library.setActive(page.get('ex').value);
  });
  page.get('run').addEventListener('click', () => { ran = true; });
  page.findTreeRunButton('widget-button').click();
  assert.equal(changed, true);
  assert.equal(ran, true);
  assert.equal(page.get('ex').value, 'widget-button');
  assert.equal(tree.scrollTop, 280);
});

test('prev/next buttons step across templates and respect search filter', () => {
  const page = mount({}, 'en', {openDialog: false});
  page.get('ex').addEventListener('change', () => page.library.setActive(page.get('ex').value));
  assert.equal(page.get('ex').value || 'hello', 'hello');
  page.get('tree-next').click();
  assert.equal(page.get('ex').value, 'bindings');
  page.get('tree-prev').click();
  assert.equal(page.get('ex').value, 'hello');

  // When filtered to a single item, prev/next are disabled
  page.treeSearch('borrow');
  assert.equal(page.get('tree-prev').disabled, true);
  assert.equal(page.get('tree-next').disabled, true);
});

test('restoreTreePosition restores saved treeScrollTop on reveal', () => {
  const storage = new Map();
  const page = mount({}, 'zh', {openDialog: false, storage});
  const tree = page.get('library-tree');
  tree.scrollTop = 310;
  tree.dispatchEvent({type: 'scroll'});
  tree.scrollTop = 0;
  page.library.restoreTreePosition();
  assert.equal(tree.scrollTop, 310);
});
