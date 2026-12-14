// Drive the production UI controller against a worker that never finishes.
// Fake time makes cancellation deterministic; real Xu execution is tested separately.
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';
import assert from 'node:assert/strict';
const fixtureModule = await WebAssembly.compile(new Uint8Array([0,97,115,109,1,0,0,0]));

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.listeners = {};
    this.attributes = {};
    this.dataset = {};
    this.className = '';
    this.classList = {
      contains: name => this.className.split(' ').includes(name),
      add: name => { if (!this.classList.contains(name)) this.className += ' ' + name; },
      remove: name => { this.className = this.className.split(' ').filter(value => value !== name).join(' '); }
    };
  }
  appendChild(child) {
    if (child.parentNode) child.parentNode.children.splice(child.parentNode.children.indexOf(child), 1);
    this.children.push(child);
    child.parentNode = this;
  }
  insertBefore(child, next) {
    this.children.splice(this.children.indexOf(next), 0, child);
    child.parentNode = this;
  }
  matches(selector) { return selector.startsWith('.') ? this.classList.contains(selector.slice(1)) : this.tag === selector; }
  querySelector(selector) {
    for (const child of this.children) {
      if (child.matches(selector)) return child;
      const found = child.querySelector(selector);
      if (found) return found;
    }
    return null;
  }
  closest(selector) { return this.matches(selector) ? this : this.parentNode?.closest(selector); }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) {
    delete this.attributes[name];
    if (name.startsWith('data-')) {
      delete this.dataset[name.slice(5).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())];
    }
  }
  focus() { this.focused = true; }
  addEventListener(name, handler) { this.listeners[name] = handler; }
  click() { if (!this.disabled) this.listeners.click(); }
}

async function mount({blocks, en = false, lang = en ? 'en' : 'zh-CN', available = true, supported = true, ui = false, workspace, resetButton = false, quickExamples = []} = {}) {
  const elements = {};
  for (const id of blocks ? [] : ['src', 'ex', 'run', 'out', 'meta']) {
    elements['xu-play-' + id] = {
      listeners: {}, value: '', disabled: false,
      addEventListener(name, handler) { this.listeners[name] = handler; },
      click() { if (!this.disabled) this.listeners.click(); }
    };
  }
  if (resetButton) {
    elements['xu-play-reset'] = new Element('button');
  }
  const quickNodes = quickExamples.map(slug => {
    const btn = new Element('button');
    btn.setAttribute('data-quick-example', slug);
    btn.getAttribute = name => btn.attributes[name] ?? null;
    return btn;
  });
  if (ui) {
    for (const id of ['ui', 'canvas', 'ui-status']) elements['xu-play-' + id] = new Element(id);
    elements['xu-play-ui'].hidden = true;
    elements['xu-play-canvas'].getBoundingClientRect = () => ({left: 10, top: 20, width: 320, height: 180});
  }
  const timers = new Map();
  const workers = [];
  const fetches = [];
  const copied = [];
  const pageEvents = {};
  const pres = [];
  if (blocks) {
    const main = new Element('main');
    for (const {source, api, local, project, signature, codeClass = '', preClass = ''} of blocks) {
      const pre = new Element('pre');
      const code = new Element('code');
      pre.className = preClass;
      code.className = codeClass;
      code.textContent = source;
      pre.appendChild(code);
      pres.push(pre);
      // API pages already have wrappers; docs can contain plain pre elements.
      if (api || signature || local || project) {
        const wrapper = new Element('div');
        wrapper.className = 'code-block-wrapper' + (local ? ' xu-local-only' : '') + (project ? ' xu-project-example' : '');
        const header = new Element('div');
        header.className = 'code-block-header';
        wrapper.appendChild(header);
        wrapper.appendChild(pre);
        if (signature) {
          const item = new Element('article');
          item.className = 'api-item';
          item.appendChild(wrapper);
          main.appendChild(item);
        } else main.appendChild(wrapper);
      } else main.appendChild(pre);
    }
  }
  let nextTimer = 0;
  const wasm = Object.create(WebAssembly);
  wasm.compile = async () => fixtureModule;
  class Worker {
    constructor(url, options) {
      assert.equal(String(url), 'https://example.org/repo/xu-play-worker.js?v=fixture');
      assert.equal(options.type, 'module');
      this.messages = [];
      workers.push(this);
    }
    postMessage(message) {
      this.messages.push(message);
      if (message.type === 'init') queueMicrotask(() => this.respond({type: 'ready'}));
    }
    respond(data) { this.onmessage({data}); }
    terminate() { this.terminated = true; }
  }
  const context = {
    document: {
      currentScript: {src: 'https://example.org/repo/xu-play.js?v=fixture', getAttribute: () => String(available)},
      documentElement: {lang, setAttribute() {}}, readyState: 'loading',
      getElementById: id => elements[id],
      createElement: tag => new Element(tag),
      querySelectorAll: sel => sel === '[data-quick-example]' ? quickNodes : pres,
      addEventListener(name, handler) { (pageEvents[name] ||= []).push(handler); }
    },
    window: {Worker: supported ? Worker : null, WebAssembly: wasm, location: Object.freeze({href: 'https://example.org/repo/zh/docs/tutorial/01/'}), addEventListener() {}}, Worker, URL,
    navigator: {clipboard: {writeText: async value => { copied.push(value); }}},
    fetch: async url => {
      fetches.push(String(url));
      if (String(url) === 'https://example.org/repo/xu-play.wasm?v=fixture') {
        return {ok: true, arrayBuffer: async () => new ArrayBuffer(8)};
      }
      assert.equal(String(url), 'https://example.org/repo/xu-play-examples.json?v=fixture');
      return {ok: true, json: async () => ({
        hello: {source: '@main', description: {zh: 'Hello', en: 'Hello'}},
        'ui-counter': {source: '@main\n// counter', description: {zh: '计数器', en: 'Counter'}}
      })};
    },
    setTimeout(handler, delay) { const id = ++nextTimer; timers.set(id, {handler, delay}); return id; },
    clearTimeout(id) { timers.delete(id); }
  };
  if (ui) context.window.XuPlayCanvas = {maxEvents: 100000, stopped: 0, render(canvas, commands) { canvas.commands = commands; return true; }, stop() { this.stopped += 1; }};
  if (workspace) context.window.XuPlayWorkspace = workspace;
  if (blocks) vm.runInNewContext(readFileSync(new URL('../www/theme.js', import.meta.url), 'utf8'), context);
  vm.runInNewContext(readFileSync(new URL('../www/xu-play.js?v=fixture', import.meta.url), 'utf8'), context);
  for (const handler of pageEvents.DOMContentLoaded) handler();
  await new Promise(setImmediate);
  return {elements, workers, timers, fetches, pres, context, copied, quickNodes};
}

test('Stop terminates the busy worker, preserves code, and permits another run', async () => {
  const {elements, workers} = await mount();
  const button = elements['xu-play-run'];
  elements['xu-play-src'].value = 'user program';
  button.click();
  assert.match(button.innerHTML, /停止运行/);
  assert.equal(workers[0].messages.at(-1).source, 'user program');
  button.click();
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated, true);
  assert.equal(elements['xu-play-src'].value, 'user program');
  assert.match(elements['xu-play-out'].textContent, /运行已停止/);
  button.click();
  workers[1].respond({type: 'result', exit: 0, stdout: '42\n', stderr: ''});
  assert.equal(elements['xu-play-out'].textContent, '42\n');
  assert.equal(elements['xu-play-meta'].textContent, 'exit 0');
});

test('inline loading downloads once and hands the compiled module to restarted workers', async () => {
  const {context, pres, workers, fetches} = await mount({blocks: [{source:'@main\nfn main() int { << 0 }'}]});
  const button = pres[0].closest('.code-block-wrapper').querySelector('.code-run-btn');
  assert.deepEqual(fetches, []);
  context.window.WebAssembly.Instance = () => { throw new Error('No main-thread instantiation'); };
  button.click();
  await new Promise(setImmediate);
  assert.equal(workers[0].messages[0].module, fixtureModule);
  button.click();
  button.click();
  await new Promise(setImmediate);
  assert.equal(workers[1].messages[0].module, fixtureModule);
  assert.equal(fetches.length, 1);
});

test('failed module download can be retried without reloading the page', async () => {
  const {context, pres, workers} = await mount({blocks: [{source:'@main\nfn main() int { << 0 }'}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  const button = wrapper.querySelector('.code-run-btn');
  let attempts = 0;
  context.fetch = async () => {
    if (++attempts === 1) throw new Error('download unavailable');
    return {ok:true,arrayBuffer:async()=>new ArrayBuffer(8)};
  };
  button.click();
  await new Promise(setImmediate);
  assert.match(wrapper.querySelector('.xu-play-out').textContent,/download unavailable/);
  assert.equal(workers[0].terminated,true);
  button.click();
  await new Promise(setImmediate);
  assert.equal(attempts,2);
  assert.equal(workers[1].messages[0].module,fixtureModule);
});

test('stopping during download never initializes the abandoned worker', async () => {
  const {context,pres,workers} = await mount({blocks:[{source:'@main\nfn main() int { << 0 }'}]});
  const button=pres[0].closest('.code-block-wrapper').querySelector('.code-run-btn');
  let finishDownload;
  context.fetch=()=>new Promise(resolve=>{finishDownload=resolve;});
  button.click();
  button.click();
  finishDownload({ok:true,arrayBuffer:async()=>new ArrayBuffer(8)});
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated,true);
  assert.equal(workers[0].messages.length,0);
  button.click();
  await new Promise(setImmediate);
  assert.equal(workers[1].messages[0].module,fixtureModule);
});

test('module transport failure is reported instead of waiting for a loading timeout', async () => {
  const {context,pres,workers}=await mount({blocks:[{source:'@main\nfn main() int { << 0 }'}]});
  context.Worker.prototype.postMessage=()=>{throw new Error('module transport unavailable');};
  const wrapper=pres[0].closest('.code-block-wrapper');
  wrapper.querySelector('.code-run-btn').click();
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated,true);
  assert.match(wrapper.querySelector('.xu-play-out').textContent,/module transport unavailable/);
});

test('switching inline programs during download or execution abandons the previous owner', async () => {
  const {context,pres,workers}=await mount({blocks:[
    {source:'@main\nfn main() int { println("first")\n << 0 }'},
    {source:'@main\nfn main() int { println("second")\n << 0 }'}
  ]});
  const wrappers=pres.map(pre=>pre.closest('.code-block-wrapper'));
  const buttons=wrappers.map(wrapper=>wrapper.querySelector('.code-run-btn'));
  let finishDownload;
  context.fetch=()=>new Promise(resolve=>{finishDownload=resolve;});
  buttons[0].click();buttons[1].click();
  assert.equal(workers[0].terminated,true);
  finishDownload({ok:true,arrayBuffer:async()=>new ArrayBuffer(8)});
  await new Promise(setImmediate);
  assert.equal(workers[0].messages.length,0);
  assert.match(workers[1].messages.at(-1).source,/second/);
  workers[1].respond({type:'result',exit:0,stdout:'second\n',stderr:''});
  buttons[0].click();buttons[1].click();
  await new Promise(setImmediate);
  assert.equal(workers[1].terminated,true);
  assert.match(workers[2].messages.at(-1).source,/second/);
  workers[1].respond({type:'result',exit:0,stdout:'stale first\n',stderr:''});
  assert.equal(wrappers[1].querySelector('.xu-play-out').textContent.includes('stale'),false);
  workers[2].respond({type:'result',exit:0,stdout:'second\n',stderr:''});
  assert.equal(wrappers[1].querySelector('.xu-play-out').textContent,'second\n');
});

test('Timeout terminates execution and late results cannot overwrite the next run', async () => {
  const {elements, workers, timers} = await mount();
  const button = elements['xu-play-run'];
  button.click();
  const timeout = [...timers.values()].find(timer => timer.delay === 10000);
  assert.ok(timeout, 'execution must have a deadline');
  timeout.handler();
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated, true);
  assert.match(elements['xu-play-out'].textContent, /运行超过 10 秒/);
  button.click();
  workers[1].respond({type: 'result', exit: 0, stdout: 'fresh result\n', stderr: ''});
  workers[0].respond({type: 'result', exit: 0, stdout: 'stale result\n', stderr: ''});
  assert.equal(elements['xu-play-out'].textContent, 'fresh result\n');
});

test('Widgets programs have a bounded 30-second budget and still terminate on timeout', async () => {
  const {elements, workers, timers} = await mount();
  elements['xu-play-src'].value = '@main\n#ui/widgets\nfn main() int { << 0 }';
  elements['xu-play-run'].click();
  const timeout = [...timers.values()].find(timer => timer.delay === 30000);
  assert.ok(timeout, 'a widget program has a separate finite execution budget');
  timeout.handler();
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated, true);
  assert.match(elements['xu-play-out'].textContent, /运行超过 30 秒/);
});

test('opening a different project stops old execution and ignores its late result', async () => {
  const {elements, workers} = await mount();
  elements['xu-play-src'].value = 'busy program';
  elements['xu-play-run'].click();
  elements['xu-play-ex'].value = 'hello';
  elements['xu-play-ex'].listeners.change();
  await new Promise(setImmediate);
  assert.equal(workers[0].terminated, true);
  assert.equal(elements['xu-play-src'].value, '@main');
  workers[0].respond({type: 'result', exit: 0, stdout: 'stale output', stderr: ''});
  assert.doesNotMatch(elements['xu-play-out'].textContent, /stale output/);
  elements['xu-play-run'].click();
  workers[1].respond({type: 'result', exit: 0, stdout: 'new project', stderr: ''});
  assert.equal(elements['xu-play-out'].textContent, 'new project');
});

for (const en of [false, true]) {
  test('Local SDK examples show local steps and retain Copy (' + (en ? 'en' : 'zh') + ')', async () => {
    const source = '@main\n#net/http\nfn main() { http.listen_and_serve("127.0.0.1:8080", ".") }';
    const {pres, copied, workers} = await mount({en, blocks: [{source, api: true, local: true, codeClass: 'language-xu'}]});
    const wrapper = pres[0].parentNode;
    assert.equal(wrapper.querySelector('.code-run-btn'), null);
    assert.equal(wrapper.querySelector('.code-edit-btn'), null);
    const help = wrapper.querySelector('.code-local-help').innerHTML;
    assert.match(help, /xu run main\.xu/);
    assert.match(help, en ? /complete project.*dependencies/ : /完整工程及其依赖/);
    wrapper.querySelector('.code-copy-btn').click();
    await new Promise(setImmediate);
    assert.deepEqual(copied, [source]);
    assert.deepEqual(workers, []);
  });

  test('Signatures, declarations and incomplete snippets retain only Copy (' + (en ? 'en' : 'zh') + ')', async () => {
    const blocks = [
      {source: 'pub fn example(x int) int', signature: true},
      {source: 'pub fn main() int', signature: true, codeClass: 'language-xu'},
      {source: 'pub struct Value { n int }', signature: true},
      {source: 'pub fn example(x int) int', api: true},
      {source: 'fn main() int', codeClass: 'language-xu'},
      {source: '@main\nfn main() int {\n    if true { << 0 }'},
      {source: 'fn main() int { << 0 }\nfn helper() int {'},
      {source: 'fn outer() {\nfn main() int { << 0 }\n}'},
      {source: '@main'},
      {source: 'fn helper() int { << 0 }'},
      {source: 'println("a fragment")'},
      {source: '#errors\nprintln("imported fragment")'},
      {source: '// fn main() int { << 0 }\npub fn example(x int) int'},
      {source: '/*\nfn main() int { << 0 }\n*/'},
      {source: 'const source = `\nfn main() int { << 0 }\n`'},
      {source: 'const source = "\nfn main() int { << 0 }\n"'},
      {source: 'fn main() int { << 0 }', preClass: 'block-api'}
    ];
    const {pres, copied, workers} = await mount({en, blocks});
    for (const [i, pre] of pres.entries()) {
      const wrapper = pre.closest('.code-block-wrapper');
      assert.equal(wrapper.querySelector('.code-run-btn'), null, blocks[i].source);
      assert.equal(wrapper.querySelector('.code-edit-btn'), null, blocks[i].source);
      wrapper.querySelector('.code-copy-btn').click();
    }
    await new Promise(setImmediate);
    assert.deepEqual(copied, blocks.map(block => block.source));
    assert.deepEqual(workers, []);
    assert.ok(pres[0].closest('.code-block-wrapper').classList.contains('block-kind-api'));
  });

  test('Complete entry points tolerate comments, literals and nested blocks (' + (en ? 'en' : 'zh') + ')', async () => {
    const source = '// fn main() is described here\nfn main() /* entry */ {\n    if true { println("}") }\n    /* { */\n}';
    const {pres, workers} = await mount({en, blocks: [{source}]});
    const wrapper = pres[0].closest('.code-block-wrapper');
    wrapper.querySelector('.code-run-btn').click();
    await new Promise(setImmediate);
    assert.equal(workers[0].messages.at(-1).source, '@main\n\n' + source);
  });
}

for (const en of [false, true]) {
  test(`Docs and API buttons render independent inline results (${en ? 'en' : 'zh'})`, async () => {
    const {pres, workers, fetches, context} = await mount({en, blocks: [
      {source: 'fn main() int { println("inline")\n    << 0\n}'},
      {source: 'fn main() int { << 3 }', api: true}
    ]});
    assert.equal(workers.length, 0, 'reading a page must not load WASM');
    const wrappers = pres.map(pre => pre.closest('.code-block-wrapper'));
    assert.match(wrappers[0].querySelector('.code-block-header-title').innerHTML, en ? /WASM subset/ : /WASM 子集/);
    const buttons = wrappers.map(wrapper => wrapper.querySelector('.code-run-btn'));

    // Hover prefetch warms up the shared singleton worker
    buttons[0].listeners.mouseenter();
    await new Promise(setImmediate);
    assert.equal(workers.length, 1, 'hovering run button must preheat the shared worker');
    assert.equal(workers[0].messages[0].type, 'init');

    buttons[0].click();
    await new Promise(setImmediate);
    assert.match(workers[0].messages.at(-1).source, /^@main\n\nfn main\(\) int \{/);
    assert.match(workers[0].messages.at(-1).source, /println\("inline"\)/);
    workers[0].respond({type: 'result', exit: 0, stdout: '<script>output is text</script>\n', stderr: ''});
    assert.equal(wrappers[0].querySelector('.xu-play-out').textContent, '<script>output is text</script>\n');
    assert.equal(wrappers[0].querySelector('.xu-play-meta').textContent, 'exit 0');
    assert.notEqual(workers[0].terminated, true, 'shared singleton worker stays alive for instant next run');

    buttons[1].click();
    await new Promise(setImmediate);
    assert.equal(workers.length, 1, 'subsequent inline runs reuse the shared singleton worker');
    assert.equal(workers[0].messages.at(-1).source, '@main\n\nfn main() int { << 3 }');
    workers[0].respond({type: 'result', exit: 3, stdout: '', stderr: 'error: invalid code\n'});
    assert.match(wrappers[1].querySelector('.xu-play-out').className, /is-err/);
    assert.equal(wrappers[1].querySelector('.xu-play-out').textContent, 'error: invalid code\n');
    assert.equal(wrappers[1].querySelector('.xu-play-meta').textContent, 'exit 3');
    assert.equal(wrappers[0].querySelector('.xu-play-out').textContent, '<script>output is text</script>\n', 'first block result is independent');
    assert.equal(buttons[0].attributes['aria-expanded'], 'true');
    assert.notEqual(buttons[0].attributes['aria-controls'], buttons[1].attributes['aria-controls']);
    assert.notEqual(workers[0].terminated, true);
    assert.deepEqual(fetches, ['https://example.org/repo/xu-play.wasm?v=fixture'], 'inline runs load the module once without the example catalog');
    assert.equal(context.window.location.href, 'https://example.org/repo/zh/docs/tutorial/01/');

    buttons[0].click();
    await new Promise(setImmediate);
    assert.equal(workers.length, 1);
    workers[0].respond({type: 'result', exit: 0, stdout: '', stderr: '', truncated: true});
    assert.match(wrappers[0].querySelector('.xu-play-out').textContent, en ? /Output truncated/ : /输出过长/);
    assert.equal(wrappers[0].children.filter(child => child.className === 'code-run-result').length, 1);
  });
}

test('Inline stop, timeout, and retry ignore late results', async () => {
  const {pres, workers, timers} = await mount({blocks: [{source: '@main\nfn main() int { for {} }'}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  const button = wrapper.querySelector('.code-run-btn');
  const output = () => wrapper.querySelector('.xu-play-out');
  button.click();
  await new Promise(setImmediate);
  button.click();
  assert.equal(workers[0].terminated, true);
  assert.match(output().textContent, /运行已停止/);
  button.click();
  await new Promise(setImmediate);
  [...timers.values()].find(timer => timer.delay === 10000).handler();
  assert.equal(workers[1].terminated, true);
  assert.match(output().textContent, /运行超过 10 秒/);
  button.click();
  await new Promise(setImmediate);
  workers[2].respond({type: 'error', message: 'Failed to fetch WASM'});
  assert.equal(button.textContent, '重试');
  assert.equal(workers[2].terminated, true);
  button.click();
  await new Promise(setImmediate);
  workers[3].respond({type: 'result', exit: 0, stdout: 'recovered\n', stderr: ''});
  workers[0].respond({type: 'result', exit: 0, stdout: 'stale\n', stderr: ''});
  assert.equal(output().textContent, 'recovered\n');
});

test('Unavailable WASM and unsupported browsers show inline feedback without starting workers', async () => {
  for (const options of [{available: false}, {supported: false}]) {
    const {pres, workers} = await mount({...options, blocks: [{source: 'fn main() int { println(1)\n    << 0\n}'}]});
    const wrapper = pres[0].closest('.code-block-wrapper');
    wrapper.querySelector('.code-run-btn').click();
    assert.match(wrapper.querySelector('.xu-play-out').textContent, options.available === false ? /暂未启用/ : /此浏览器不支持/);
    assert.equal(workers.length, 0);
  }
});

test('Shell commands retain Copy without a Run action and show terminal controls', async () => {
  const {pres} = await mount({blocks: [{source: 'xu run main.xu'}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  assert.ok(wrapper.classList.contains('block-kind-shell'));
  assert.match(wrapper.querySelector('.code-block-header-title').innerHTML, /terminal-dots/);
  assert.ok(wrapper.querySelector('.code-copy-btn'));
  assert.match(wrapper.querySelector('.code-copy-btn').innerHTML, /复制命令/);
  assert.equal(wrapper.querySelector('.code-run-btn'), null);
  assert.equal(wrapper.querySelector('.code-edit-btn'), null);
});

test('multi-file catalog previews keep Copy and use their full-project CTA for execution', async () => {
  const catalog = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url), 'utf8'));
  for (const en of [false, true]) {
    const {pres, workers} = await mount({en, blocks: Object.values(catalog.projects['chan-workers'].files).map(source => ({source, project: true}))});
    for (const pre of pres) {
      const wrapper = pre.closest('.code-block-wrapper');
      assert.ok(wrapper.querySelector('.code-copy-btn'));
      assert.equal(wrapper.querySelector('.code-run-btn'), null);
      assert.equal(wrapper.querySelector('.code-edit-btn'), null);
    }
    assert.equal(workers.length, 0);
  }
});

test('CLI help blocks retain Copy without Run action and show help badge', async () => {
  const {pres} = await mount({blocks: [{source: 'xu help\nUsage: xu <subcommand> [flags]'}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  assert.ok(wrapper.classList.contains('block-kind-help'));
  assert.ok(wrapper.querySelector('.code-copy-btn'));
  assert.match(wrapper.querySelector('.code-copy-btn').innerHTML, /复制说明/);
  assert.equal(wrapper.querySelector('.code-run-btn'), null);
  assert.equal(wrapper.querySelector('.code-edit-btn'), null);
});

test('Browser HTMLCollection parent.children without indexOf does not throw', async () => {
  const {pres} = await mount({blocks: [{source: '@main\nfn main() int { << 0 }'}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  assert.ok(wrapper.classList.contains('block-kind-xu'));
  assert.ok(wrapper.querySelector('.code-run-btn'));
});

for (const lang of ['zh', 'en']) {
  test(`Control-flow tutorial is runnable Xu despite its continue arrow (${lang})`, async () => {
    const html = readFileSync(new URL(`../content/${lang}/docs/tutorial/03.html`, import.meta.url), 'utf8');
    const source = html.match(/<pre><code>([\s\S]*?)<\/code><\/pre>/)[1]
      .replace(/\r\n?/g, '\n') // HTML parsing normalizes source newlines.
      .replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&');
    const {pres, workers} = await mount({en: lang === 'en', blocks: [{source}]});
    const wrapper = pres[0].closest('.code-block-wrapper');
    assert.ok(wrapper.classList.contains('block-kind-xu'));
    assert.doesNotMatch(wrapper.querySelector('.code-block-header-title').innerHTML, /SPEC/);
    assert.ok(wrapper.querySelector('.code-edit-btn'));
    wrapper.querySelector('.code-run-btn').click();
    await new Promise(setImmediate);
    assert.equal(workers[0].messages.at(-1).source, source.trim());
  });
}

test('Flowchart arrows and explicitly marked diagrams retain SPEC without Run', async () => {
  const {pres} = await mount({blocks: [
    {source: 'Start\n->\nFinish'},
    {source: '@main\nfn main() int { << 0 }', codeClass: 'language-diagram'}
  ]});
  for (const pre of pres) {
    const wrapper = pre.closest('.code-block-wrapper');
    assert.ok(wrapper.classList.contains('block-kind-diagram'));
    assert.equal(wrapper.querySelector('.code-run-btn'), null);
  }
});

for (const en of [false, true]) {
  test(`Editing docs and API code updates every run and copy (${en ? 'en' : 'zh'})`, async () => {
    const {pres, workers, copied} = await mount({en, blocks: [
      {source: 'fn main() int { println("original docs")\n    << 0\n}'},
      {source: 'fn main() int { << 0 }', api: true}
    ]});
    const wrappers = pres.map(pre => pre.closest('.code-block-wrapper'));
    const edit = wrappers[0].querySelector('.code-edit-btn');
    const run = wrappers[0].querySelector('.code-run-btn');
    assert.equal(wrappers[0].querySelector('.code-block-editor'), null);
    run.click();
    await new Promise(setImmediate);
    workers[0].respond({type: 'result', exit: 0, stdout: 'original docs\n', stderr: ''});
    edit.click();
    const editor = wrappers[0].querySelector('.code-block-editor');
    assert.equal(editor.focused, true);
    assert.equal(editor.hidden, false);
    assert.equal(pres[0].hidden, true);
    assert.equal(editor.value, 'fn main() int { println("original docs")\n    << 0\n}');
    assert.equal(edit.attributes['aria-pressed'], 'true');
    assert.match(edit.innerHTML, en ? /Done/ : /完成/);
    editor.value = 'fn main() int { println("first edit")\n    << 0\n}';
    run.click();
    editor.value = 'fn main() int { println("second edit")\n    << 0\n}';
    await new Promise(setImmediate);
    assert.match(workers[0].messages.at(-1).source, /first edit/);
    assert.doesNotMatch(workers[0].messages.at(-1).source, /second edit/);
    workers[0].respond({type: 'result', exit: 0, stdout: 'first edit\n', stderr: ''});
    let prevented = false;
    editor.listeners.keydown({key: 'Enter', metaKey: true, preventDefault() { prevented = true; }});
    await new Promise(setImmediate);
    assert.equal(prevented, true);
    assert.match(workers[0].messages.at(-1).source, /second edit/);
    workers[0].respond({type: 'result', exit: 0, stdout: 'second edit\n', stderr: ''});
    wrappers[0].querySelector('.code-copy-btn').click();
    await new Promise(setImmediate);
    assert.deepEqual(copied, ['fn main() int { println("second edit")\n    << 0\n}']);
    edit.click();
    assert.equal(editor.hidden, true);
    assert.equal(pres[0].hidden, false);
    assert.equal(pres[0].querySelector('code').textContent, editor.value);
    assert.equal(edit.attributes['aria-pressed'], 'false');
    edit.click();
    assert.equal(editor.value, 'fn main() int { println("second edit")\n    << 0\n}', 'reopening must preserve changes');
    assert.equal(wrappers[0].children.filter(child => child.className === 'code-block-editor').length, 1);

    wrappers[1].querySelector('.code-edit-btn').click();
    const apiEditor = wrappers[1].querySelector('.code-block-editor');
    assert.equal(apiEditor.value, 'fn main() int { << 0 }');
    assert.notEqual(editor.id, apiEditor.id);
    apiEditor.value = '@main\nfn main() int {\n    println("edited API")\n    << 0\n}';
    wrappers[1].querySelector('.code-run-btn').click();
    await new Promise(setImmediate);
    assert.equal(workers[0].messages.at(-1).source, apiEditor.value);
    assert.equal(workers.length, 1, 'all edits and runs share the single warm worker instance');
    assert.equal(editor.value, 'fn main() int { println("second edit")\n    << 0\n}', 'editing API code must not change another block');
  });
}

test('Complete programs keep imports and function definitions unchanged when adding @main', async () => {
  const source = '#errors\nfn helper() string { << "imported" }\nfn main() int { println(helper())\n    << 0\n}';
  const {pres, workers} = await mount({blocks: [{source}]});
  const wrapper = pres[0].closest('.code-block-wrapper');
  assert.ok(wrapper.querySelector('.code-edit-btn'));
  wrapper.querySelector('.code-run-btn').click();
  await new Promise(setImmediate);
  assert.equal(workers[0].messages.at(-1).source, '@main\n\n' + source);
});

test('Diagrams, C code, manifests, and outputs retain copy without run or edit buttons', async () => {
  const blocks = [
    {source: '+----------------+\n| Magic: XULIB   |\n+----------------+'},
    {source: '#include "xu_native.h"\nxu_int add(xu_int a) { return a; }'},
    {source: '{\n  "module": "test",\n  "abi": "xu-c-1"\n}'},
    {source: 'module: test_proj\nversion: 1.0.0\nnative:\n  - name: test'},
    {source: '=== Xu Native Demo ===\n42'}
  ];
  const {pres} = await mount({blocks});
  const wrappers = pres.map(p => p.closest('.code-block-wrapper'));

  assert.ok(wrappers[0].classList.contains('block-kind-diagram'));
  assert.equal(wrappers[0].querySelector('.code-run-btn'), null);
  assert.equal(wrappers[0].querySelector('.code-edit-btn'), null);
  assert.ok(wrappers[0].querySelector('.code-copy-btn'));

  assert.ok(wrappers[1].classList.contains('block-kind-c'));
  assert.equal(wrappers[1].querySelector('.code-run-btn'), null);
  assert.equal(wrappers[1].querySelector('.code-edit-btn'), null);
  assert.ok(wrappers[1].querySelector('.code-copy-btn'));

  assert.ok(wrappers[2].classList.contains('block-kind-json'));
  assert.equal(wrappers[2].querySelector('.code-run-btn'), null);
  assert.equal(wrappers[2].querySelector('.code-edit-btn'), null);
  assert.ok(wrappers[2].querySelector('.code-copy-btn'));

  assert.ok(wrappers[3].classList.contains('block-kind-xun'));
  assert.equal(wrappers[3].querySelector('.code-run-btn'), null);
  assert.equal(wrappers[3].querySelector('.code-edit-btn'), null);
  assert.ok(wrappers[3].querySelector('.code-copy-btn'));

  assert.ok(wrappers[4].classList.contains('block-kind-output'));
  assert.equal(wrappers[4].querySelector('.code-run-btn'), null);
  assert.equal(wrappers[4].querySelector('.code-edit-btn'), null);
  assert.ok(wrappers[4].querySelector('.code-copy-btn'));
});

test('inline doc blocks with non-WASM imports or unsafe features are marked local-only without Run/Edit buttons', async () => {
  const blocks = [
    {source: '@main\n#net\n#net/http\nfn main() int { << 0 }'},
    {source: '@main\n#fmt\nfn main() int { << 0 }'},
    {source: '@main\nfn main() int {\n    unsafe { x := 1 }\n    << 0\n}'},
    {source: '@main\nfn id(p *raw void) *raw void { << p }\nfn main() int { << 0 }'},
    {source: '@main\n#math\n#strings\nfn main() int {\n    // #net is only in a comment and "unsafe {}" is in a string\n    println("#fmt unsafe {}")\n    << 0\n}'}
  ];
  const {pres} = await mount({blocks});
  const wrappers = pres.map(p => p.closest('.code-block-wrapper'));
  for (let i = 0; i < 4; i += 1) {
    assert.equal(wrappers[i].querySelector('.code-run-btn'), null, 'block ' + i + ' should not have Run');
    assert.equal(wrappers[i].querySelector('.code-edit-btn'), null, 'block ' + i + ' should not have Edit');
  }
  assert.ok(wrappers[4].querySelector('.code-run-btn'), 'WASM subset block should have Run');
  assert.ok(wrappers[4].querySelector('.code-edit-btn'), 'WASM subset block should have Edit');
});


test('project UI previews and event replays use the complete workspace source', async () => {
  let program = '@main\nfn main() int { << helper() }\nfn helper() int { << 0 }';
  const workspace = {getSource: () => program, setExample() {}, showConsole() {}};
  const {elements, workers} = await mount({ui: true, workspace});
  elements['xu-play-src'].value = 'fn helper() int { << 0 }';
  let previews = 0;
  elements['xu-play-preview-tab'] = {click() { previews += 1; }};
  elements['xu-play-run'].click();
  assert.equal(workers[0].messages.at(-1).source, program);
  const result = {type: 'result', exit: 0, stdout: '', stderr: '', ui: {commands: 'frame', interactive: true}};
  workers[0].respond(result);
  assert.equal(elements['xu-play-ui'].hidden, false);
  assert.equal(previews, 1);
  elements['xu-play-canvas'].listeners.click({clientX: 170, clientY: 120});
  assert.equal(workers[0].messages.at(-1).source, program);
  assert.equal(workers[0].messages.at(-1).events.length, 1);
  program += '\n// changed helper';
  workers[0].respond(result);
  assert.equal(elements['xu-play-ui'].hidden, true);
});

test('Canvas clicks scale to Xu coordinates; edits and fresh runs reset replay', async () => {
  const {elements, workers} = await mount({ui: true});
  const button = elements['xu-play-run'], canvas = elements['xu-play-canvas'];
  const panel = elements['xu-play-ui'], source = elements['xu-play-src'];
  source.value = 'user UI source';
  button.click();
  const result = {type: 'result', exit: 0, stdout: 'Count: 0\n', stderr: '', ui: {commands: 'frame', interactive: true}};
  workers[0].respond(result);
  assert.equal(panel.hidden, false);
  assert.equal(canvas.commands, 'frame');
  canvas.listeners.click({clientX: 170, clientY: 120});
  const message = workers[0].messages.at(-1);
  assert.equal(message.source, source.value);
  assert.equal(JSON.stringify(message.events), '[{"x":320,"y":200}]');
  assert.equal(canvas.attributes['aria-disabled'], 'true');
  const count = workers[0].messages.length;
  canvas.listeners.click({clientX: 170, clientY: 120});
  assert.equal(workers[0].messages.length, count, 'ignore clicks while the worker is busy');
  source.value = 'edited UI source';
  source.listeners.input();
  workers[0].respond(result);
  assert.equal(panel.hidden, true, 'old source must not reopen an edited UI');
  button.click();
  assert.equal(JSON.stringify(workers[0].messages.at(-1).events), '[]');
  workers[0].respond(result);
  canvas.listeners.keydown({key: 'Enter', preventDefault() {}});
  assert.equal(JSON.stringify(workers[0].messages.at(-1).events), '[{"x":320,"y":180}]');
  workers[0].respond({...result, ui: null});
  assert.equal(panel.hidden, true, 'stdout-only runs hide the canvas');
});

test('widgets preserve real down/up, drag, key release, blur, and pending input across worker runs', async () => {
  const {elements, workers} = await mount({ui: true});
  const canvas = elements['xu-play-canvas'];
  elements['xu-play-src'].value = 'widget source';
  elements['xu-play-run'].click();
  const result = {type:'result', exit:0, stdout:'widgets', stderr:'', ui:{commands:'frame', interactive:true, input:true}};
  workers[0].respond(result);
  assert.equal(canvas.dataset.widgetInput, 'true', 'widget input owns its focused boundary');
  const pointer = {clientX:50,clientY:80,button:0,buttons:1,pointerId:7,preventDefault(){}};
  canvas.listeners.pointerdown(pointer);
  let events = workers[0].messages.at(-1).events;
  assert.equal(events.length, 1);
  assert.equal(events[0].kind, 72);
  assert.equal(events[0].x, 80);
  assert.equal(events[0].y, 120);
  assert.equal(canvas.focused, true);
  canvas.listeners.pointermove({...pointer, clientX:60});
  canvas.listeners.pointermove({...pointer, clientX:70});
  canvas.listeners.pointerup({...pointer, clientX:70, buttons:0});
  canvas.listeners.click(pointer);
  assert.equal(workers[0].messages.at(-1).events.length, 1, 'pending input does not mutate an already posted snapshot');
  workers[0].respond(result);
  events = workers[0].messages.at(-1).events;
  assert.deepEqual(Array.from(events, e=>e.kind), [72,74,73]);
  assert.equal(events[1].x, 120, 'motion coalesces before release');
  workers[0].respond(result);
  canvas.listeners.keydown({key:'Tab',shiftKey:true,preventDefault(){}});
  canvas.listeners.keyup({key:'Tab',preventDefault(){}});
  workers[0].respond(result);
  events = workers[0].messages.at(-1).events;
  assert.deepEqual(Array.from(events.slice(-2),e=>e.kind), [78,79]);
  assert.equal(events.at(-2).key, 257);
  assert.equal(events.at(-2).modifiers, 1);
  canvas.listeners.keydown({key:'Backspace',ctrlKey:true,preventDefault(){}});
  workers[0].respond(result);
  const backspaceEvent = workers[0].messages.at(-1).events.at(-1);
  assert.equal(backspaceEvent.kind, 78);
  assert.equal(backspaceEvent.key, 259);
  assert.equal(backspaceEvent.modifiers, 2);
  canvas.listeners.keydown({key:'a',preventDefault(){}});
  workers[0].respond(result);
  const charEvent = workers[0].messages.at(-1).events.at(-1);
  assert.equal(charEvent.kind, 78);
  assert.equal(charEvent.key, 65);
  workers[0].respond(result);
  const posts = workers[0].messages.length;
  canvas.listeners.blur({relatedTarget:elements['xu-play-run']});
  assert.equal(workers[0].messages.length,posts,'Run Code focus must not trigger a blur replay and become Stop');
  canvas.listeners.blur();
  assert.equal(workers[0].messages.at(-1).events.at(-1).kind,77);
  elements['xu-play-src'].value = 'changed';
  elements['xu-play-src'].listeners.input();
  assert.equal(canvas.dataset.widgetInput, undefined, 'editing clears the widget focus marker');
  workers[0].respond(result);
  assert.equal(elements['xu-play-ui'].hidden,true);
  elements['xu-play-run'].click();
  assert.equal(workers[0].messages.at(-1).events.length,0);
});

test('wheel host scales line/page units and queues fractional deltas without widget logic', async () => {
  const {elements, workers} = await mount({ui: true});
  const canvas = elements['xu-play-canvas'];
  elements['xu-play-src'].value = 'gallery source';
  elements['xu-play-run'].click();
  const result = {type:'result',exit:0,stdout:'gallery',stderr:'',ui:{commands:'frame',interactive:true,input:true}};
  workers[0].respond(result);
  let prevented = 0;
  canvas.listeners.wheel({clientX:210,clientY:100,deltaX:1.5,deltaY:2.25,deltaMode:1,preventDefault(){prevented++;}});
  let events = workers[0].messages.at(-1).events;
  assert.equal(events.at(-1).kind,80);
  assert.equal(events.at(-1).x,400);
  assert.equal(events.at(-1).y,160);
  assert.equal(events.at(-1).dx,24);
  assert.equal(events.at(-1).dy,36);
  canvas.listeners.wheel({clientX:210,clientY:100,deltaX:0,deltaY:0.5,deltaMode:2,preventDefault(){prevented++;}});
  workers[0].respond(result);
  events = workers[0].messages.at(-1).events;
  assert.equal(events.at(-1).dy,180);
  assert.equal(prevented,2);
  workers[0].respond(result);
  elements['xu-play-src'].listeners.input();
  canvas.listeners.wheel({preventDefault(){throw Error('cleared UI must permit page scrolling');}});
});


test('rapid widget clicks retain both complete gestures while the worker is busy', async () => {
  const {elements,workers}=await mount({ui:true});
  const canvas=elements['xu-play-canvas'];
  elements['xu-play-src'].value='widget source';
  elements['xu-play-run'].click();
  const result={type:'result',exit:0,stdout:'selection',stderr:'',ui:{commands:'frame',interactive:true,input:true}};
  workers[0].respond(result);
  const pointer={clientX:50,clientY:80,button:0,buttons:1,pointerId:7,preventDefault(){}};
  canvas.listeners.pointerdown(pointer);
  canvas.listeners.pointerup({...pointer,buttons:0});
  canvas.listeners.pointerdown({...pointer,clientY:100});
  canvas.listeners.pointerup({...pointer,clientY:100,buttons:0});
  assert.equal(canvas.attributes['aria-disabled'],'false','interactive updates keep the preview enabled');
  assert.equal(elements['xu-play-out'].textContent,'selection','dragging does not flash Running in the output');
  workers[0].respond(result);
  assert.deepEqual(Array.from(workers[0].messages.at(-1).events,e=>e.kind),[72,73,72,73]);
  workers[0].respond(result);
  canvas.listeners.keydown({key:'Escape',preventDefault(){}});
  assert.equal(canvas.focused,true,'Escape is handled by the focused Xu control');
});


test('mobile presentation receives fresh-run results and cancels follow on source edits',async()=>{
 const {context,elements,workers}=await mount({ui:true});
 const calls=[];context.window.XuPlayMobile={cancelRun(){calls.push('cancel');},beginRun(){calls.push('begin');},completeRun(ui){calls.push(ui);}};
 elements['xu-play-src'].value='mobile source';elements['xu-play-run'].click();
 assert.deepEqual(calls,['cancel','begin']);
 const result={type:'result',exit:0,stdout:'value',stderr:'',ui:{commands:'frame',interactive:true,input:true}};
 workers[0].respond(result);assert.equal(calls.at(-1),true);
 elements['xu-play-canvas'].listeners.pointerdown({clientX:50,clientY:80,button:0,buttons:1,pointerId:1,preventDefault(){}});
 assert.equal(calls.filter(x=>x==='begin').length,1,'widget updates are not fresh runs');
 elements['xu-play-src'].value='edited source';elements['xu-play-src'].listeners.input();assert.equal(calls.at(-1),'cancel');
 workers[0].respond(result);assert.equal(calls.at(-1),false,'edited programs cannot reopen stale previews');
 elements['xu-play-run'].click();workers[0].respond({...result,ui:null});assert.equal(calls.at(-1),false);
});

test('canvas hover cursor, clipboard sync, and paste integrate cleanly with browser events', async () => {
  let fakeClipboard = null;
  const {elements, workers, copied, context} = await mount({ui: true});
  const canvas = elements['xu-play-canvas'];
  canvas.style = {};
  context.window.XuPlayCanvas.cursorAt = (_cv, x) => (x < 300 ? 'text' : 'pointer');
  context.window.XuPlayCanvas.clipboardOf = () => fakeClipboard;
  elements['xu-play-src'].value = 'widget input';
  elements['xu-play-run'].click();
  fakeClipboard = {seq: 1, text: 'hello xu'};
  workers[0].respond({type: 'result', exit: 0, stdout: 'Value: hello xu', stderr: '', ui: {commands: 'frame', interactive: true, input: true}});
  await new Promise(setImmediate);
  assert.deepEqual(copied, ['hello xu']);
  canvas.listeners.pointermove({clientX: 60, clientY: 80});
  assert.equal(canvas.style.cursor, 'text');
  canvas.listeners.pointerdown({clientX: 60, clientY: 80, button: 0, buttons: 1, pointerId: 1, preventDefault(){}});
  canvas.listeners.pointerup({clientX: 60, clientY: 80, button: 0, buttons: 0, pointerId: 1});
  workers[0].respond({type: 'result', exit: 0, stdout: 'Value: ok', stderr: '', ui: {commands: 'frame', interactive: true, input: true}});
  await new Promise(setImmediate);
  workers[0].respond({type: 'result', exit: 0, stdout: 'Value: ok', stderr: '', ui: {commands: 'frame', interactive: true, input: true}});
  await new Promise(setImmediate);
  canvas.listeners.lostpointercapture();
  assert.equal(canvas.style.cursor, 'text');
  canvas.listeners.pointermove({clientX: 250, clientY: 80});
  assert.equal(canvas.style.cursor, 'pointer');
  canvas.listeners.pointerleave();
  assert.equal(canvas.style.cursor, '');
  canvas.listeners.paste({clipboardData: {getData: () => '中!'}, preventDefault(){}});
  workers[0].respond({type: 'result', exit: 0, stdout: 'Value: 中!', stderr: '', ui: {commands: 'frame', interactive: true, input: true}});
  await new Promise(setImmediate);
  canvas.listeners.compositionend({data: '赞'});
  const sent = workers[0].messages.at(-1).events.slice(-3);
  assert.deepEqual(Array.from(sent, e => [e.key, e.modifiers]), [[0x4E2D, 16], [33, 16], [0x8D5E, 16]]);
});

test('pointer/wheel modifiers, throttled idle hover/leave, wheel coalescing, and clearUI stop', async () => {
  const {elements, workers, timers, context} = await mount({ui: true});
  const canvas = elements['xu-play-canvas'];
  elements['xu-play-src'].value = 'widget source';
  elements['xu-play-run'].click();
  const res = {type: 'result', exit: 0, stdout: 'ok', stderr: '', ui: {commands: 'frame', interactive: true, input: true}};
  workers[0].respond(res);

  // Idle hover uses 48ms timer, leave uses 16ms timer
  canvas.listeners.pointermove({clientX: 60, clientY: 80, shiftKey: true});
  const hoverTimer = [...timers.values()].find(t => t.delay === 48);
  assert.ok(hoverTimer, 'idle pointermove schedules 48ms hover timer');
  hoverTimer.handler();
  let evs = workers[0].messages.at(-1).events;
  assert.equal(evs.at(-1).kind, 74);
  assert.equal(evs.at(-1).modifiers, 1);
  workers[0].respond(res);

  canvas.listeners.pointerleave();
  const leaveTimer = [...timers.values()].find(t => t.delay === 16);
  assert.ok(leaveTimer, 'pointerleave schedules 16ms leave timer');
  leaveTimer.handler();
  evs = workers[0].messages.at(-1).events;
  assert.equal(evs.at(-1).kind, 76);
  workers[0].respond(res);

  // Pointerdown + drag + up carry modifiers
  const ptr = {clientX: 50, clientY: 80, button: 0, buttons: 1, pointerId: 2, shiftKey: true, preventDefault() {}};
  canvas.listeners.pointerdown(ptr);
  assert.equal(workers[0].messages.at(-1).events.at(-1).modifiers, 1);
  canvas.listeners.pointermove({...ptr, clientX: 70});
  canvas.listeners.pointerup({...ptr, clientX: 70, buttons: 0});
  workers[0].respond(res);
  evs = workers[0].messages.at(-1).events;
  assert.equal(evs.at(-2).modifiers, 1);
  assert.equal(evs.at(-1).modifiers, 1);
  workers[0].respond(res);

  // Consecutive queued wheel events with same modifiers coalesce
  canvas.listeners.wheel({clientX: 100, clientY: 80, deltaX: 2, deltaY: 10, deltaMode: 0, ctrlKey: true, preventDefault() {}});
  canvas.listeners.wheel({clientX: 110, clientY: 90, deltaX: 3, deltaY: 15, deltaMode: 0, ctrlKey: true, preventDefault() {}});
  canvas.listeners.wheel({clientX: 120, clientY: 100, deltaX: 1, deltaY: 5, deltaMode: 0, ctrlKey: true, preventDefault() {}});
  workers[0].respond(res);
  evs = workers[0].messages.at(-1).events;
  assert.equal(evs.at(-1).kind, 80);
  assert.equal(evs.at(-1).modifiers, 2);
  assert.equal(evs.at(-1).dx, 4);
  assert.equal(evs.at(-1).dy, 20);
  assert.equal(evs.at(-1).x, 220);
  workers[0].respond(res);

  const stopsBefore = context.window.XuPlayCanvas.stopped;
  elements['xu-play-src'].listeners.input();
  assert.equal(context.window.XuPlayCanvas.stopped, stopsBefore + 1, 'clearUI calls XuPlayCanvas.stop');
});

test('clipboard fallback, preview toolbar focus, double Escape, F10/keyup filtering, paste dedup, and clickAt', async () => {
  const {elements, workers, timers, context} = await mount({ui: true});
  const canvas = elements['xu-play-canvas'];
  let blurred = 0;
  canvas.blur = () => { blurred += 1; canvas.focused = false; };
  context.document.body = {appendChild() {}, removeChild() {}};
  context.document.execCommand = () => { canvas.listeners.blur({relatedTarget: null}); return true; };
  context.navigator.clipboard = {
    writeText: async () => { throw new Error('denied'); },
    readText: async () => 'via-api'
  };
  context.window.XuPlayCanvas.clipboardOf = () => ({seq: 1, text: 'secret'});

  elements['xu-play-src'].value = 'widget source';
  elements['xu-play-run'].click();
  const res = {type: 'result', exit: 0, stdout: 'ok', stderr: '', ui: {commands: 'frame', interactive: true, input: true}};
  workers[0].respond(res);
  await new Promise(setImmediate);
  assert.equal(workers[0].messages.at(-1).events.length, 0, 'fallbackCopyText must not emit EV_POINTER_CANCEL');

  // Preview toolbar focus does not cancel widget state
  const previewBtn = new Element('button');
  previewBtn.closest = sel => (sel === '.play-preview-actions' ? {} : null);
  const countBeforeBlur = workers[0].messages.length;
  canvas.listeners.blur({relatedTarget: previewBtn});
  assert.equal(workers[0].messages.length, countBeforeBlur, 'toolbar focus must not emit EV_POINTER_CANCEL');

  // First Escape goes to Xu, second consecutive Escape blurs canvas
  canvas.listeners.keydown({key: 'Escape', preventDefault() {}});
  assert.equal(blurred, 0);
  assert.equal(workers[0].messages.at(-1).events.at(-1).key, 256);
  workers[0].respond(res);
  canvas.listeners.keydown({key: 'Escape', preventDefault() {}});
  assert.equal(blurred, 1, 'second consecutive Escape leaves canvas');

  // Ordinary letter keyup does not trigger redundant worker run; F10 maps to 297
  canvas.listeners.keydown({key: 'a', preventDefault() {}});
  workers[0].respond(res);
  const msgsAfterA = workers[0].messages.length;
  canvas.listeners.keyup({key: 'a', preventDefault() {}});
  assert.equal(workers[0].messages.length, msgsAfterA, 'ordinary letter keyup skips redundant EV_KEY_UP');
  canvas.listeners.keydown({key: 'F10', shiftKey: true, preventDefault() {}});
  assert.equal(workers[0].messages.at(-1).events.at(-1).key, 297);
  assert.equal(workers[0].messages.at(-1).events.at(-1).modifiers, 1);
  workers[0].respond(res);

  // Ctrl+V followed by native paste does not double-paste
  canvas.listeners.keydown({key: 'v', ctrlKey: true, preventDefault() {}});
  canvas.listeners.paste({clipboardData: {getData: () => 'xy'}, preventDefault() {}});
  const pasteTimer = [...timers.values()].find(t => t.delay === 20);
  if (pasteTimer) pasteTimer.handler();
  await new Promise(setImmediate);
  assert.equal(workers[0].messages.at(-1).events.filter(e => e.modifiers === 16).length, 2);
  workers[0].respond(res);

  // Legacy next_click mode (ui-counter) does not flash Running...
  elements['xu-play-src'].value = 'counter source';
  elements['xu-play-run'].click();
  workers[0].respond({type: 'result', exit: 0, stdout: 'Count: 0\n', stderr: '', ui: {commands: 'frame', interactive: true, input: false}});
  canvas.listeners.click({clientX: 170, clientY: 120});
  assert.equal(elements['xu-play-out'].textContent, 'Count: 0\n', 'clickAt must not flash Running...');
  assert.equal(canvas.attributes['aria-disabled'], 'true');
});

test('non-zh/en locale falls back to English, reset clears UI, quick example runs, and IME proxy positions near text click', async () => {
  const {elements, workers, context, quickNodes} = await mount({
    lang: 'ja',
    ui: true,
    resetButton: true,
    quickExamples: ['ui-counter']
  });
  const button = elements['xu-play-run'];
  assert.doesNotMatch(elements['xu-play-meta'].textContent, /[\u4e00-\u9fff]/, 'Japanese page must fall back to English, not Chinese');
  assert.match(button.innerHTML, /Run Code/);

  // Wrap canvas in a container so ensureImeProxy appends proxy child and exposes style positioning.
  const origCreate = context.document.createElement;
  context.document.createElement = tag => {
    const el = origCreate(tag);
    if (tag === 'textarea') el.style = {};
    return el;
  };
  const container = new Element('div');
  const canvas = elements['xu-play-canvas'];
  container.appendChild(canvas);
  canvas.blur = () => {};
  canvas.clientWidth = 640;
  canvas.clientHeight = 360;
  canvas.offsetLeft = 10;
  canvas.offsetTop = 20;
  context.window.XuPlayCanvas.cursorAt = (_cv, x) => (x >= 100 ? 'text' : '');

  // Quick-launch switches example and triggers run.
  quickNodes[0].click();
  assert.equal(elements['xu-play-ex'].value, 'ui-counter');
  assert.equal(elements['xu-play-src'].value, '@main\n// counter');
  assert.match(workers[0].messages.at(-1).source, /counter/);

  workers[0].respond({type: 'result', exit: 0, stdout: 'ready', stderr: '', ui: {commands: 'frame', interactive: true, input: true}});
  assert.match(elements['xu-play-ui-status'].textContent, /Double-Esc or Shift\+Esc to leave/);

  // Pointerdown inside text cursor region positions IME proxy near click coordinates.
  canvas.listeners.pointerdown({clientX: 170, clientY: 110, button: 0, buttons: 1, pointerId: 3, preventDefault() {}});
  const proxy = container.children.find(child => child.className === 'xu-play-ime-proxy');
  assert.ok(proxy, 'IME proxy textarea should be created');
  assert.equal(proxy.style.left, '330px');
  assert.equal(proxy.style.top, '200px');

  // Reset button clears UI overlay and calls XuPlayCanvas.stop.
  const stopsBefore = context.window.XuPlayCanvas.stopped;
  elements['xu-play-reset'].listeners.click();
  assert.equal(elements['xu-play-ui'].hidden, true);
  assert.equal(context.window.XuPlayCanvas.stopped, stopsBefore + 1);
});

test('mobile touch focus, Android 229 backspace, IME preview, and duplicate-commit guards work on canvas text inputs', async () => {
  const {elements, workers, context} = await mount({ui: true});
  const origCreate = context.document.createElement;
  context.document.createElement = tag => {
    const el = origCreate(tag);
    el.style = {};
    if (tag === 'textarea') {
      el.value = '';
      el.blur = () => {
        if (context.document.activeElement === el) context.document.activeElement = null;
      };
    }
    return el;
  };
  const container = new Element('div');
  const canvas = elements['xu-play-canvas'];
  container.appendChild(canvas);
  canvas.blur = () => {
    if (context.document.activeElement === canvas) context.document.activeElement = null;
  };
  canvas.clientWidth = 640;
  canvas.clientHeight = 360;
  canvas.offsetLeft = 0;
  canvas.offsetTop = 0;
  context.window.XuPlayCanvas.cursorAt = (_cv, x) => (x >= 100 ? 'text' : 'pointer');

  elements['xu-play-src'].value = 'widget input';
  elements['xu-play-run'].click();
  const res = {type: 'result', exit: 0, stdout: 'ok', stderr: '', ui: {commands: 'frame', interactive: true, input: true}};
  workers[0].respond(res);

  // Touch tap inside 'text' region must not preventDefault or setPointerCapture on pointerdown.
  let downPrevented = 0;
  let pointerCaptures = 0;
  canvas.setPointerCapture = () => { pointerCaptures += 1; };
  canvas.listeners.touchstart();
  canvas.listeners.pointerdown({
    pointerType: 'touch', clientX: 170, clientY: 110, button: -1, buttons: 1, pointerId: 11,
    preventDefault() { downPrevented += 1; }
  });
  assert.equal(downPrevented, 0, 'touch tap on text input must keep browser gesture alive for iOS keyboard');
  assert.equal(pointerCaptures, 0, 'touch tap on text input must not grab pointer capture');
  const proxy = container.children.find(child => child.className === 'xu-play-ime-proxy');
  assert.ok(proxy, 'IME proxy textarea created on touch tap');
  assert.equal(proxy.attributes['aria-hidden'], undefined, 'focusable IME proxy must not carry aria-hidden');
  assert.equal(proxy.value, '\u200B', 'proxy initialized with sentinel for virtual keyboard Backspace');

  // Wire activeElement tracking on proxy to simulate real browser focus/blur.
  let proxyFocusCount = 0;
  proxy.focus = () => {
    proxyFocusCount += 1;
    proxy.focused = true;
    context.document.activeElement = proxy;
  };
  proxy.focus();
  proxyFocusCount = 0;

  // Minor fingertip jitter (<= 6px in canvas coords) does not emit drag EV_POINTER_MOVE.
  canvas.listeners.pointermove({pointerType: 'touch', clientX: 171, clientY: 110, button: -1, buttons: 1, pointerId: 11});
  workers[0].respond(res);
  assert.ok(!workers[0].messages.at(-1).events.some(e => e.kind === 74), 'tiny touch jitter must not select characters');

  // Re-tapping while IME proxy already focused: transient blur with null relatedTarget must not emit kind 77.
  const msgsBeforeRetap = workers[0].messages.length;
  canvas.listeners.touchstart();
  proxy.listeners.blur({target: proxy, relatedTarget: null});
  assert.equal(workers[0].messages.length, msgsBeforeRetap, 'touch tap transient blur must not send EV_POINTER_CANCEL');

  // Release + touchend + click focus IME proxy cleanly (for iOS Safari activation).
  canvas.listeners.pointerup({pointerType: 'touch', clientX: 170, clientY: 110, button: -1, buttons: 0, pointerId: 11});
  workers[0].respond(res);
  canvas.listeners.touchend();
  canvas.listeners.click({clientX: 170, clientY: 110});
  assert.ok(proxyFocusCount >= 2, 'touchend and click focus IME proxy so iOS keyboard opens');

  // Android Gboard 229 / Unidentified keydown ignored; deleting sentinel emits KEY_BACKSPACE cleanly.
  const msgsBefore229 = workers[0].messages.length;
  proxy.listeners.keydown({key: 'Unidentified', keyCode: 229, preventDefault() {}});
  assert.equal(workers[0].messages.length, msgsBefore229);
  proxy.value = '';
  proxy.listeners.input({inputType: 'deleteContentBackward', data: null});
  assert.equal(workers[0].messages.at(-1).events.at(-1).key, 259);
  assert.equal(proxy.value, '\u200B', 'sentinel restored after backspace');
  workers[0].respond(res);

  // deleteWordBackward maps to Ctrl+Backspace (key 259, modifiers 2).
  proxy.listeners.input({inputType: 'deleteWordBackward', data: null});
  assert.equal(workers[0].messages.at(-1).events.at(-1).key, 259);
  assert.equal(workers[0].messages.at(-1).events.at(-1).modifiers, 2);
  workers[0].respond(res);

  // Printable keydown on proxy skips preventDefault/append so input emits once (including repeated chars).
  let keyPrevented = 0;
  proxy.listeners.keydown({key: 'o', preventDefault() { keyPrevented += 1; }});
  assert.equal(keyPrevented, 0);
  proxy.value = '\u200Bo';
  proxy.listeners.input({inputType: 'insertText', data: 'o'});
  workers[0].respond(res);
  proxy.listeners.keydown({key: 'o', preventDefault() { keyPrevented += 1; }});
  proxy.value = '\u200Bo';
  proxy.listeners.input({inputType: 'insertText', data: 'o'});
  assert.deepEqual(
    Array.from(workers[0].messages.at(-1).events.slice(-2), e => [e.kind, e.key, e.modifiers]),
    [[78, 111, 16], [78, 111, 16]]
  );
  workers[0].respond(res);

  // IME composition updates preview and avoids double-commit on trailing Safari insertFromComposition.
  proxy.listeners.compositionstart({data: ''});
  proxy.value = '\u200Bni';
  proxy.listeners.compositionupdate({data: 'ni'});
  const preview = container.children.find(child => child.className === 'xu-play-ime-preview');
  assert.ok(preview && !preview.hidden);
  assert.equal(preview.textContent, 'ni');
  proxy.value = '\u200B你好';
  proxy.listeners.compositionend({data: '你好'});
  assert.equal(preview.hidden, true);
  assert.deepEqual(
    Array.from(workers[0].messages.at(-1).events.slice(-2), e => [e.key, e.modifiers]),
    [[0x4F60, 16], [0x597D, 16]]
  );
  // Trailing insertFromComposition / duplicate input must be ignored.
  const msgsAfterCompose = workers[0].messages.length;
  proxy.value = '\u200B你好';
  proxy.listeners.input({inputType: 'insertFromComposition', data: '你好'});
  assert.equal(workers[0].messages.length, msgsAfterCompose);
  workers[0].respond(res);

  // Insert line break via virtual keyboard maps to KEY_ENTER (258).
  proxy.listeners.input({inputType: 'insertLineBreak', data: null});
  assert.equal(workers[0].messages.at(-1).events.at(-1).key, 258);
  workers[0].respond(res);

  // pointercancel while IME proxy holds focus finishes pointer gesture (kind 73) without EV_POINTER_CANCEL (77).
  canvas.listeners.pointerdown({pointerType: 'touch', clientX: 170, clientY: 110, button: 0, buttons: 1, pointerId: 12});
  workers[0].respond(res);
  canvas.listeners.pointercancel();
  assert.equal(workers[0].messages.at(-1).events.at(-1).kind, 73);
  workers[0].respond(res);

  // Genuine blur during an active composition flushes uncommitted English word before emitting EV_POINTER_CANCEL.
  proxy.listeners.compositionstart({data: ''});
  proxy.value = '\u200Bhi';
  proxy.listeners.blur({target: proxy, relatedTarget: null});
  assert.deepEqual(
    Array.from(workers[0].messages.at(-1).events.slice(-2), e => [e.kind, e.key, e.modifiers]),
    [[78, 104, 16], [78, 105, 16]]
  );
  workers[0].respond(res);
  assert.equal(workers[0].messages.at(-1).events.at(-1).kind, 77);
  assert.ok(!workers[0].messages.at(-1).events.some(e => e.key === 0x200B), 'sentinel never leaked to Xu');
});
