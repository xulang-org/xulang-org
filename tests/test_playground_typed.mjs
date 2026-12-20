import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import vm from 'node:vm';
import {createRuntime} from '../www/xu-play-runtime.mjs';

const bytes = readFileSync(new URL('../build/playground/xu-play.wasm', import.meta.url));
const module = await WebAssembly.compile(bytes);
const runtime = await createRuntime(module);
const version = readFileSync(new URL('../VERSION', import.meta.url), 'utf8').trim();
const {projects} = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url), 'utf8'));
const canvas = {};
vm.runInNewContext(readFileSync(new URL('../www/xu-play-canvas.js', import.meta.url), 'utf8'), canvas);

function sourceFor(name) {
  return '@main\n' + Object.entries(projects[name].files)
    .filter(([path]) => !path.includes('/') && path.endsWith('.xu'))
    .map(([, source]) => source.replace(/^\s*@main\s*$/gm, ''))
    .join('\n\n');
}

test('the published SDK version and sandbox limit are recorded in the WASM', () => {
  const [identity] = WebAssembly.Module.customSections(module, 'xu.source');
  const build = JSON.parse(new TextDecoder().decode(identity));
  assert.equal(build.xu_version, version);
  assert.equal(build.target, 'wasm32-wasi');
  assert.match(build.sources_sha256, /^[0-9a-f]{64}$/);
  assert.ok(WebAssembly.Module.imports(module).every(({module}) => module === 'wasi_snapshot_preview1'));
  const imports = Object.fromEntries(WebAssembly.Module.imports(module).map(({name}) => [name, () => 52]));
  const {memory} = new WebAssembly.Instance(module, {wasi_snapshot_preview1: imports}).exports;
  assert.throws(() => memory.grow(4097 - memory.buffer.byteLength / 65536), RangeError);
});

test('Canvas receives replayed click, keyboard, pointer, and scroll input', () => {
  const counter = runtime.run(sourceFor('ui-counter'), {events: [{x: 300, y: 200}]});
  assert.equal(counter.exit, 0, counter.stderr);
  assert.equal(counter.stdout, 'Count: 1\n');
  assert.equal(counter.ui.input, false);
  assert.equal(counter.ui.interactive, true);

  const click = (x, y) => [{kind: 72, x, y, button: 1}, {kind: 73, x, y, button: 1}];
  const key = code => [{kind: 78, key: code}, {kind: 79, key: code}];
  const widget = runtime.run(sourceFor('ui-widgets'), {events: [
    ...click(80, 120), ...key(258), ...click(60, 185), ...key(32),
    ...click(60, 240), ...click(470, 190), ...key(262),
  ]});
  assert.equal(widget.exit, 0, widget.stderr);
  assert.equal(widget.stdout, 'Count: 2 | Checkbox: false | Switch: true | Slider: 55\n');
  assert.equal(widget.ui.input, true);
  assert.ok(canvas.XuPlayCanvas.frame(widget.ui.commands));

  const sel = runtime.run(sourceFor('ui-text-selection'), {events: [
    {kind: 78, key: 67, modifiers: 2},
    {kind: 72, x: 60, y: 112, button: 1, buttons: 1},
    {kind: 74, x: 180, y: 112, button: 1, buttons: 1},
    {kind: 73, x: 180, y: 112, button: 1, buttons: 0},
  ]});
  assert.equal(sel.exit, 0, sel.stderr);
  assert.equal(sel.stdout, 'Selected: Xu compiles n | Clipboard: Zero GC ownership\n');
  assert.equal(sel.ui.input, true);
  assert.ok(canvas.XuPlayCanvas.frame(sel.ui.commands));

  const selBackspace = runtime.run(sourceFor('ui-text-selection'), {events: [
    {kind: 78, key: 67, modifiers: 2},
    {kind: 72, x: 60, y: 112, button: 1, buttons: 1},
    {kind: 74, x: 180, y: 112, button: 1, buttons: 1},
    {kind: 73, x: 180, y: 112, button: 1, buttons: 0},
    {kind: 78, key: 259},
  ]});
  assert.equal(selBackspace.exit, 0, selBackspace.stderr);
  assert.equal(selBackspace.stdout, 'Selected: (none) | Clipboard: Zero GC ownership\n');

  const scroll = runtime.run(`@main
#playground
fn main() int {
    event := playground.next_input()
    assert(event.kind == 76 && event.dx == -2.25 && event.dy == 12.5)
    << 0
}`, {events: [{kind: 76, dx: -2.25, dy: 12.5}]});
  assert.equal(scroll.exit, 0, scroll.stderr);
});

test('input checkpoints replay only the suffix and match complete replay', async () => {
  const source = sourceFor('ui-gallery');
  const fast = await createRuntime(module);
  const reference = await createRuntime(module, {checkpoints: false});
  const click = (x, y) => [{kind: 72, x, y, button: 1, buttons: 1}, {kind: 73, x, y, button: 1}];
  const first = click(100, 125);
  const second = [...first, ...click(260, 125)];
  const changed = [...first, ...click(520, 62)];
  const scroll = [...changed, ...click(320, 62), {kind: 80, x: 450, y: 170, dy: 42.5}];
  const long = Array.from({length: 32}, () => click(100, 125)).flat();
  for (const [events, resume, replayed] of [
    [[], false, 0], [first, true, 2], [second, true, 2], [changed, false, 4],
    [scroll, true, 3], [first, false, 2], [[], false, 0],
    [long, true, 64], [long, true, 0], [[...long, ...first], true, 2],
  ]) {
    const {timings, ...result} = fast.run(source, {events, profile: true});
    assert.equal(result.exit, 0, result.stderr);
    assert.deepEqual(result, reference.run(source, {events}));
    assert.equal(timings.resumeHit, resume);
    assert.equal(timings.replayedEvents, replayed);
    assert.ok(timings.checkpointBytes > 0 && timings.checkpointBytes <= 8 * 1024 * 1024);
  }
});

test('checkpoint previews retain prefix output and discard exhausted-read effects', async () => {
  const source = `@main
#playground
fn main() int {
    $count := 0
    println("start")
    while true {
        click := playground.next_click()
        if click.ok == 0 { <- }
        count += 1
        println(click.x)
    }
    println("end " + str(count))
    << 0
}`;
  const runtime = await createRuntime(module);
  assert.equal(runtime.run(source).stdout, 'start\nend 0\n');
  const clicked = runtime.run(source, {events: [{x: 14, y: 2}], profile: true});
  assert.equal(clicked.timings.resumeHit, true);
  assert.equal(clicked.stdout, 'start\n14\nend 1\n');
  const two = runtime.run(source, {events: [{x: 14, y: 2}, {x: 25, y: 2}], profile: true});
  assert.equal(two.timings.replayedEvents, 1);
  assert.equal(two.stdout, 'start\n14\n25\nend 2\n');
});

test('tasks and checkpoints larger than 8 MiB use full replay', async () => {
  const runtime = await createRuntime(module);
  const reference = await createRuntime(module, {checkpoints: false});
  const counter = sourceFor('ui-counter');
  const concurrent = counter.replace('fn main() int {', 'fn noop() {}\nfn main() int {\n    xu noop()');
  const large = counter.replace('fn main() int {', `fn main() int {
    $values := make_ints(1200000)
    for i in 0:140 { values[i * 8192] = i + 1 }
    assert(values[100 * 8192] == 101)`);
  const events = [{x: 300, y: 200}];
  for (const source of [concurrent, large]) {
    for (const history of [[], events]) {
      const {timings, ...result} = runtime.run(source, {events: history, profile: true});
      assert.equal(result.exit, 0, result.stderr);
      assert.equal(timings.resumeHit, false);
      assert.equal(timings.checkpointBytes, 0);
      assert.deepEqual(result, reference.run(source, {events: history}));
    }
  }
});

test('the console preserves the bounded output prefix and reports truncation', () => {
  const result = runtime.run(`@main
fn main() int {
    $text := "x"
    for i in 0:19 { text = text + text }
    println(text)
    << 0
}`);
  assert.equal(result.exit, 0, result.stderr);
  assert.equal(result.stdout, 'x'.repeat(256 * 1024));
  assert.equal(result.truncated, true);
});

test('widget-input supports selection, clipboard copy/cut/paste, UTF-8 deletion, cursor_rect, and synced caret', () => {
  const inputSrc = sourceFor('widget-input');
  const fakeCanvas = {ownerDocument: {defaultView: {devicePixelRatio: 1}, createElement: () => ({getContext: () => fakeCtx})}, getContext: () => fakeCtx};
  const fakeCtx = new Proxy({measureText: () => ({width: 12, actualBoundingBoxAscent: 10, actualBoundingBoxDescent: 2})}, {get: (t, k) => k in t ? t[k] : () => {}});
  const renderResult = res => {
    assert.equal(res.exit, 0, res.stderr);
    canvas.XuPlayCanvas.render(fakeCanvas, res.ui.commands);
    return canvas.XuPlayCanvas;
  };
  // Hover cursor region for input field + non-overlapping font transition around editable value.
  const initRes = runtime.run(inputSrc);
  const hostApi = renderResult(initRes);
  assert.equal(hostApi.cursorAt(fakeCanvas, 120, 136), 'text');
  assert.equal(hostApi.cursorAt(fakeCanvas, 10, 10), '');
  assert.match(initRes.ui.commands, /font\tmono\nlayout_text\t.*\tdeveloper@xulang\.org\nfont\tsans/);
  assert.doesNotMatch(initRes.ui.commands, /font\tmono\nlayout_text\t.*\tUser email 用户邮箱/);

  // Click at index 9 ('@'), type UTF-8 '中', copy word on double-click, cut, paste, word-delete.
  const atX = 62 + 9 * 9;
  const typed = runtime.run(inputSrc, {events: [
    {kind: 72, x: atX, y: 136, button: 1, buttons: 1},
    {kind: 73, x: atX, y: 136, button: 1},
    {kind: 78, key: 0x4E2D, modifiers: 16},
    {kind: 78, key: 259},
  ]});
  assert.equal(typed.stdout, 'Value: developer@xulang.org\n');
  const pasted = runtime.run(inputSrc, {events: [
    {kind: 72, x: atX, y: 136, button: 1, buttons: 1},
    {kind: 73, x: atX, y: 136, button: 1},
    {kind: 78, key: 0x4E2D, modifiers: 16},
  ]});
  assert.equal(pasted.stdout, 'Value: developer中@xulang.org\n');
  const caretLine = canvas.XuPlayCanvas.frame(pasted.ui.commands).filter(c => c.op === 'line').at(-1);
  assert.equal(caretLine.args[0], 62 + 11 * 9, 'caret advances by 2 mono cells for CJK char');

  // Double-click 'developer' then Ctrl+C emits clipboard and Ctrl+X cuts.
  const copied = runtime.run(inputSrc, {events: [
    {kind: 72, x: 80, y: 136, button: 1, buttons: 1, repeat: 2},
    {kind: 73, x: 80, y: 136, button: 1},
    {kind: 78, key: 67, modifiers: 2},
  ]});
  renderResult(copied);
  assert.deepEqual({...hostApi.clipboardOf(fakeCanvas)}, {seq: 1, text: 'developer'});
  const cut = runtime.run(inputSrc, {events: [
    {kind: 72, x: 80, y: 136, button: 1, buttons: 1, repeat: 2},
    {kind: 73, x: 80, y: 136, button: 1},
    {kind: 78, key: 88, modifiers: 2},
  ]});
  assert.equal(cut.stdout, 'Value: @xulang.org\n');

  // Alt+Backspace deletes word before caret.
  const wordDel = runtime.run(inputSrc, {events: [
    {kind: 72, x: atX, y: 136, button: 1, buttons: 1},
    {kind: 73, x: atX, y: 136, button: 1},
    {kind: 78, key: 259, modifiers: 4},
  ]});
  assert.equal(wordDel.stdout, 'Value: @xulang.org\n');

  // widget-field clear cursor & field-area CJK UTF-8 caret + deletion.
  const fieldRes = runtime.run(sourceFor('widget-field'));
  renderResult(fieldRes);
  assert.equal(hostApi.cursorAt(fakeCanvas, 120, 134), 'text');
  assert.equal(hostApi.cursorAt(fakeCanvas, 460, 130), 'pointer');
  const faClickX = 60 + 14 * 9; // after "Build notes 构" (12 + 2 cells = 14)
  const faDel = runtime.run(sourceFor('widget-field-area'), {events: [
    {kind: 72, x: faClickX, y: 132, button: 1, buttons: 1},
    {kind: 73, x: faClickX, y: 132, button: 1},
    {kind: 78, key: 259},
  ]});
  assert.equal(faDel.exit, 0, faDel.stderr);
  assert.equal(faDel.stdout, 'FieldArea: 29 characters\n');
  assert.match(faDel.ui.commands, /Build notes 建说明 · 中文与 emoji 🙂/);

  // ui-text-selection Copy button emits clipboard and Ctrl+X cuts.
  const selCopy = runtime.run(sourceFor('ui-text-selection'), {events: [
    {kind: 72, x: 200, y: 232, button: 1, buttons: 1},
    {kind: 73, x: 200, y: 232, button: 1},
  ]});
  renderResult(selCopy);
  assert.deepEqual({...hostApi.clipboardOf(fakeCanvas)}, {seq: 1, text: 'Zero GC ownership'});

  // Password input forbids copy/cut.
  const pwdRes = runtime.run(sourceFor('widget-password-input'), {events: [
    {kind: 72, x: 80, y: 135, button: 1, buttons: 1},
    {kind: 73, x: 80, y: 135, button: 1},
    {kind: 78, key: 65, modifiers: 2},
    {kind: 78, key: 67, modifiers: 2},
    {kind: 78, key: 88, modifiers: 2},
  ]});
  assert.equal(pwdRes.stdout, 'Password: masked (15 chars)\n');
  assert.doesNotMatch(pwdRes.ui.commands, /^clipboard\t/m);
});

test('SplitView double-click resets ratio via click_count and repeat', () => {
  const src = sourceFor('widget-split-view');
  for (const dbl of [
    {kind: 72, x: 266, y: 176, button: 1, buttons: 1, click_count: 2},
    {kind: 72, x: 266, y: 176, button: 1, buttons: 1, repeat: 2},
  ]) {
    const res = runtime.run(src, {events: [dbl, {kind: 73, x: 266, y: 176, button: 1}]});
    assert.equal(res.exit, 0, res.stderr);
    assert.equal(res.stdout, 'Ratio: 50\n');
  }
});

test('Chart Ctrl+Wheel zooms and double-click resets viewport', () => {
  const src = sourceFor('widget-chart');
  const focused = runtime.run(src, {events: [{kind: 78, key: 257}, {kind: 79, key: 257}]});
  assert.equal(focused.exit, 0, focused.stderr);
  const zoomed = runtime.run(src, {events: [
    {kind: 80, x: 300, y: 180, dy: -120, modifiers: 2},
  ]});
  assert.equal(zoomed.exit, 0, zoomed.stderr);
  assert.notEqual(zoomed.ui.commands, focused.ui.commands, 'Ctrl+Wheel should zoom chart viewport');
  const reset = runtime.run(src, {events: [
    {kind: 80, x: 300, y: 180, dy: -120, modifiers: 2},
    {kind: 72, x: 300, y: 180, button: 1, buttons: 1, click_count: 2},
    {kind: 73, x: 300, y: 180, button: 1},
  ]});
  assert.equal(reset.exit, 0, reset.stderr);
  assert.equal(reset.ui.commands, focused.ui.commands, 'double-click should reset chart viewport');
});

test('widget-input Shift+Click extends selection and ComboBox filters Chinese UTF-8 input', () => {
  const inputSrc = sourceFor('widget-input');
  const firstX = 62 + 2 * 9;
  const secondX = 62 + 9 * 9;
  const selCopy = runtime.run(inputSrc, {events: [
    {kind: 72, x: firstX, y: 136, button: 1, buttons: 1},
    {kind: 73, x: firstX, y: 136, button: 1},
    {kind: 72, x: secondX, y: 136, button: 1, buttons: 1, modifiers: 1},
    {kind: 73, x: secondX, y: 136, button: 1, modifiers: 1},
    {kind: 78, key: 67, modifiers: 2},
  ]});
  assert.equal(selCopy.exit, 0, selCopy.stderr);
  assert.match(selCopy.ui.commands, /^clipboard\t1\tveloper$/m);

  const comboSrc = sourceFor('widget-combo-box');
  const combo = runtime.run(comboSrc, {events: [
    {kind: 78, key: 257}, {kind: 79, key: 257},
    ...Array.from({length: 13}, () => ({kind: 78, key: 259})),
    {kind: 78, key: 0x5386, modifiers: 16},
    {kind: 78, key: 0x53F2, modifiers: 16},
    {kind: 78, key: 258}, {kind: 79, key: 258},
  ]});
  assert.equal(combo.exit, 0, combo.stderr);
  assert.equal(combo.stdout, 'Selected: History 历史\n');
});

test('ui-counter supports 400 clicks without fd 5 overflow or cumulative step-limit failure', async () => {
  const fast = await createRuntime(module);
  const counterSrc = sourceFor('ui-counter');
  const events = [];
  let last;
  for (let batch = 0; batch < 8; batch++) {
    for (let i = 0; i < 50; i++) events.push({x: 320, y: 200});
    last = fast.run(counterSrc, {events, profile: true});
    assert.equal(last.exit, 0, last.stderr);
    assert.equal(last.stdout, `Count: ${(batch + 1) * 50}\n`);
    assert.equal(last.timings.resumeHit, batch > 0);
    assert.equal(last.timings.replayedEvents, 50);
  }
  assert.equal(last.stdout, 'Count: 400\n');
  assert.ok(last.ui.commands.trimEnd().split('\n').length < 30, 'fd 5 retains only the latest committed frame');
  assert.ok(canvas.XuPlayCanvas.frame(last.ui.commands).some(c => c.op === 'text' && c.args[4] === 'Count: 400'));
});

test('long interactive widget sessions do not hit cumulative step limit across incremental runs', async () => {
  const fast = await createRuntime(module);
  const src = sourceFor('ui-gallery');
  const click = (x, y) => [{kind: 72, x, y, button: 1, buttons: 1}, {kind: 73, x, y, button: 1}];
  const events = [];
  for (let i = 0; i < 60; i++) {
    events.push(...click(100, 125));
    const res = fast.run(src, {events, profile: true});
    assert.equal(res.exit, 0, res.stderr);
  }
  const final = fast.run(src, {events});
  assert.match(final.stdout, /Count: 60/);
});

test('ui-chart focuses on initial pointerdown, emits cursor_rect, and clears focus on pointer cancel', () => {
  const src = sourceFor('ui-chart');
  const initial = runtime.run(src);
  assert.equal(initial.exit, 0, initial.stderr);
  assert.match(initial.ui.commands, /^cursor_rect\t32\t86\t550\t180\tpointer$/m);

  const clicked = runtime.run(src, {events: [
    {kind: 72, x: 120, y: 180, button: 1, buttons: 1},
    {kind: 73, x: 120, y: 180, button: 1},
  ]});
  assert.equal(clicked.exit, 0, clicked.stderr);
  const focused = runtime.run(src, {events: [{kind: 78, key: 257}, {kind: 79, key: 257}]});
  assert.match(focused.ui.commands, /^path_stroke\t#be123cff\t2/m);
  assert.match(clicked.ui.commands, /^path_stroke\t#be123cff\t2/m, 'first click immediately renders focused border without 1-frame lag');

  const cancelled = runtime.run(src, {events: [
    {kind: 72, x: 120, y: 180, button: 1, buttons: 1},
    {kind: 77},
  ]});
  assert.equal(cancelled.exit, 0, cancelled.stderr);
  assert.doesNotMatch(cancelled.ui.commands, /^path_stroke\t#be123cff\t2/m, 'pointer cancel clears chart focus');
});

test('ui-text-selection supports KEY_UP/KEY_DOWN (with Shift) and click_count 2/3 selection', () => {
  const src = sourceFor('ui-text-selection');
  const arrowDown = runtime.run(src, {events: [
    {kind: 72, x: 150, y: 112, button: 1, buttons: 1},
    {kind: 73, x: 150, y: 112, button: 1},
    {kind: 78, key: 264, modifiers: 1},
    {kind: 78, key: 67, modifiers: 2},
  ]});
  assert.equal(arrowDown.exit, 0, arrowDown.stderr);
  assert.match(arrowDown.ui.commands, /^clipboard\t1\ts natively to ARM64/m, 'Shift+Down selects across lines');

  const dblClick = runtime.run(src, {events: [
    {kind: 72, x: 120, y: 112, button: 1, buttons: 1, click_count: 2},
    {kind: 73, x: 120, y: 112, button: 1},
  ]});
  assert.equal(dblClick.exit, 0, dblClick.stderr);
  assert.equal(dblClick.stdout, 'Selected: compiles | Clipboard: (empty)\n');

  const triClick = runtime.run(src, {events: [
    {kind: 72, x: 120, y: 112, button: 1, buttons: 1, click_count: 3},
    {kind: 73, x: 120, y: 112, button: 1},
  ]});
  assert.equal(triClick.exit, 0, triClick.stderr);
  assert.equal(triClick.stdout, 'Selected: Xu compiles natively to ARM64, x64, and WASM. | Clipboard: (empty)\n');

  const arrowUp = runtime.run(src, {events: [
    {kind: 72, x: 120, y: 140, button: 1, buttons: 1},
    {kind: 73, x: 120, y: 140, button: 1},
    {kind: 78, key: 263, modifiers: 1},
    {kind: 78, key: 67, modifiers: 2},
  ]});
  assert.equal(arrowUp.exit, 0, arrowUp.stderr);
  assert.match(arrowUp.ui.commands, /^clipboard\t1\t/m, 'Shift+Up selects upward across lines');
});
