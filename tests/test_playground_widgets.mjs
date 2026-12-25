import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createRuntime} from '../www/xu-play-runtime.mjs';
const runtime = await createRuntime(readFileSync(new URL('../build/playground/xu-play.wasm', import.meta.url)));
const source = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url))).projects['ui-widgets'].files['main.xu'];
const context = {};
vm.runInNewContext(readFileSync(new URL('../www/xu-play-canvas.js', import.meta.url), 'utf8'), context);
const host = context.XuPlayCanvas;
const run = (events = [], code = source) => {
  const result = runtime.run(code, {events});
  assert.equal(result.exit, 0, result.stderr);
  return result;
};
const click = (x,y) => [{kind:72, x,y,button:1}, {kind:73, x,y,button:1}];
const key = code => [{kind:78,key:code}, {kind:79,key:code}];
const labels = result => host.frame(result.ui.commands).filter(c => c.op === 'layout_text');

test('desktop widget input contract runs unchanged inside the WASM interpreter', () => {
  const result = run([], readFileSync(new URL('fixtures/playground_widgets.xu', import.meta.url), 'utf8'));
  assert.equal(result.stdout, 'widgets contract passed\n');
});

test('gallery uses real measurements, press/release states, focus rings, and cubic paths', () => {
  const initial = run();
  assert.equal(initial.ui.input, true);
  assert.equal(initial.ui.interactive, true);
  assert.equal(labels(initial)[0].args[4], 72.38);
  const measured = host.frame(initial.ui.commands).find(c => c.op === 'clip_rect');
  // Styled painting clips the label to the measured bounds minus 16 px padding
  // on each side, rather than clipping the entire button as basic paint did.
  assert.equal(measured.args[2], 88.38);
  assert.equal(measured.args[3], 28);
  assert.ok(host.frame(initial.ui.commands).some(c => c.op === 'path_cubic'));
  const pressed = run(click(80,120).slice(0,1));
  assert.match(pressed.stdout, /Count: 0/);
  assert.match(pressed.ui.commands, /path_fill\t#141418ff/, 'pressed controls use the pinned dark control-pressed token');
  assert.match(pressed.ui.commands, /path_stroke\t#fb7185ff\t2/);
  assert.match(run(click(80,120)).stdout, /Count: 1/);
  const edited = run([], source.replace('14.0', '22.0'));
  assert.notEqual(labels(edited)[0].args[4], labels(initial)[0].args[4]);
  assert.equal(host.frame(edited.ui.commands).find(c => c.op === 'clip_rect').args[2], 129.74);
});

test('mouse, key, slider dragging, Shift+Tab, and cancellation drive Xu control state', () => {
  const events = [...click(80,120), ...key(258), ...click(60,185), ...key(32), ...click(60,240),
    ...click(470,190), ...key(262)];
  assert.equal(run(events).stdout, 'Count: 2 | Checkbox: false | Switch: true | Slider: 55\n');
  assert.match(run([...key(257), ...key(258), ...key(257), ...key(32)]).stdout, /Count: 1 \| Checkbox: true/);
  assert.match(run([...key(257), {kind:78,key:257,modifiers:1}, ...key(266)]).stdout, /Slider: 100/);
  assert.match(run([{kind:72,x:80,y:120,button:1}, {kind:77}, {kind:73,x:80,y:120,button:1}]).stdout, /Count: 0/);
  assert.match(run([{kind:72,x:80,y:120,button:1}, {kind:73,x:210,y:120,button:1}]).stdout, /Count: 0/);
  assert.match(run([{kind:72,x:340,y:190,button:1}, {kind:74,x:700,y:190}, {kind:73,x:700,y:190,button:1}]).stdout, /Slider: 100/);
  assert.match(run(Array.from({length:32}, () => click(80,120)).flat()).stdout, /Count: 32/);
});

test('editable Xu code changes widget state and styled theme painting', () => {
  const edited = source.replace('count += 1', 'count += 7').replace('styles.font.size = options.size',
    'styles.font.size = options.size\n    styles.button.palette.hovered = draw.rgb(220,40,80)');
  const result = run(click(80,120), edited);
  assert.match(result.stdout, /Count: 7/);
  assert.match(result.ui.commands, /#dc2850ff/);
  assert.match(run(click(80,120), source.replace('$count := 0', 'button.set_enabled(false)\n    $count := 0')).stdout, /Count: 0/);
});

test('checked checkbox and switch paint the pinned brand color instead of SDK blue', () => {
  assert.equal(source, readFileSync(new URL('../playground/examples/ui-widgets.xu', import.meta.url), 'utf8'));
  const initial = run();
  const selected = run([...click(60,185), ...click(60,240)]);
  assert.match(selected.stdout, /Checkbox: true \| Switch: true/);
  const fills = result => host.frame(result.ui.commands).filter(c =>
    c.op === 'path_fill' && c.args[0] === '#dc1a45ff').length;
  assert.equal(fills(selected), fills(initial) + 2, 'both checked fills use the XUUI dark brand-solid token');
  assert.doesNotMatch(selected.ui.commands, /#3b82f6(?:ff)?/i);
  assert.match(selected.ui.commands, /#ffffffff/, 'marks and thumbs use on-brand-solid ink');
});

test('typed input rejects invalid records and Canvas validates fractional paths and text', () => {
  for (const event of [{kind:999}, {kind:78,key:NaN}, {kind:72,button:-1}, {kind:74,x:Infinity}])
    assert.throws(() => runtime.run(source, {events:[event]}), /Invalid UI/);
  assert.doesNotThrow(() => host.frame('begin\nfill_rect\t0.5\t1.25\t2.5\t3.5\t#ffffff\npresent'));
  for (const cmd of ['path_fill\t#ffffff', 'path_cubic\t0\t0\t0\t0\t0\t0',
    'layout_text\t0\t0\t16\t#ffffff\t-1\tbad', 'fill_rect\tNaN\t0\t2\t2\t#ffffff'])
    assert.throws(() => host.frame('begin\n' + cmd + '\npresent'));
});

test('masked text layout keeps plain metrics and conceals painted text', () => {
  const program = `@main
#ui
#ui/draw

fn probe() int {
    context := draw.default_context()
    $options := draw.text_options(16.0)
    options.family = "mono"
    secret := "hunter2"
    plain := context.layout_text(&secret,&options) >>>
    masked := context.layout_masked_text(&secret,&options) >>>
    assert(masked.metrics.width == plain.metrics.width)
    assert(masked.metrics.height == plain.metrics.height)
    hit := masked.caret(3,false) >>>
    reference := plain.caret(3,false) >>>
    assert(hit.index == 3)
    assert(hit.x == reference.x)
    sans := draw.text_options(16.0)
    sans_masked := context.layout_masked_text(&secret,&sans) >>>
    sans_hit := sans_masked.caret(3,false) >>>
    assert(sans_masked.metrics.width == 7.0 * 16.0 * 0.6)
    assert(sans_hit.x == 3.0 * 16.0 * 0.6)
    $frame := context.new_frame(8192)
    frame.begin() >>>
    frame.text_layout(&masked,0.0,0.0,draw.rgb(255,255,255)) >>>
    frame.present() >>>
    println("masked layout ok")
    << 0
}
fn main() int {
    << probe() >>> (err) { eprintln(err.msg())
        << 1 }
}
`;
  const result = run([], program);
  assert.equal(result.stdout, 'masked layout ok\n');
  assert.match(result.ui.commands, /layout_text\t.*\t\*{7}\n/);
  assert.doesNotMatch(result.ui.commands, /hunter2/);
});

test('masked browser layouts conceal paint while preserving original UTF-8 caret positions', () => {
  const result = run([], `@main
#ui/draw
fn paint() int {
    context := draw.default_context()
    value := "a中🙂"
    options := draw.text_options(10.0)
    masked := context.layout_masked_text(&value,&options) >>>
    hit := masked.caret(4,false) >>>
    println(int(masked.metrics.width))
    println(int(hit.x))
    println(hit.index)
    selection := masked.selection_rects(1,8) >>>
    println(int(selection[0].width))
    $frame := context.new_frame(16)
    frame.begin() >>>
    frame.text_layout(&masked,0.0,0.0,draw.rgb(255,255,255)) >>>
    frame.present() >>>
    << 0
}
fn main() int { paint() >>> (err) { eprintln(err.msg())
    << 1 }
    << 0
}`);
  assert.equal(result.stdout, '18\n12\n4\n12\n');
  assert.deepEqual(Array.from(labels(result), label => label.args.at(-1)), ['***']);
  assert.ok(!result.ui.commands.includes('a中🙂'));
});
