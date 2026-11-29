import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {createRuntime} from '../www/xu-play-runtime.mjs';

const wasmBytes = readFileSync(new URL('../build/playground/xu-play.wasm', import.meta.url));
const catalog = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url), 'utf8'));
const projects = catalog.projects;

const canvas = {};
vm.runInNewContext(readFileSync(new URL('../www/xu-play-canvas.js', import.meta.url), 'utf8'), canvas);

function exampleSource(example) {
  return '@main\n' + Object.entries(example.files)
    .filter(([path]) => !path.includes('/') && path.endsWith('.xu'))
    .map(([, source]) => source.replace(/^\s*@main\s*$/gm, ''))
    .join('\n\n');
}

const click = (x, y) => [
  {kind: 72, x, y, button: 1, buttons: 1},
  {kind: 73, x, y, button: 1, buttons: 0},
];
const key = k => [{kind: 78, key: k}, {kind: 79, key: k}];

// Track clip_rect stack against enclosed layout_text calls.
function clipViolations(commandsText) {
  const cmds = Array.from(canvas.XuPlayCanvas.frame(commandsText));
  const stateStack = [];
  let currentClip = null;
  const violations = [];
  for (const cmd of cmds) {
    if (cmd.op === 'push') {
      stateStack.push(currentClip);
    } else if (cmd.op === 'pop') {
      currentClip = stateStack.length ? stateStack.pop() : null;
    } else if (cmd.op === 'clip_rect') {
      const [x, y, w, h] = cmd.args;
      currentClip = {x, y, w, h};
    } else if (cmd.op === 'layout_text' && currentClip) {
      const [x, y, size, , width, text] = cmd.args;
      const lineH = size * 1.25;
      if (
        x < currentClip.x - 0.5 ||
        x + width > currentClip.x + currentClip.w + 0.5 ||
        y < currentClip.y - 0.5 ||
        y + lineH > currentClip.y + currentClip.h + 0.5
      ) {
        violations.push({
          text,
          label: {x, y, width, lineH},
          clip: currentClip,
        });
      }
    }
  }
  return violations;
}

// Widgets whose internal layout intentionally scrolls or truncates text inside clips.
const ALLOW_CLIP_SCROLL = new Set([
  'ui-gallery',
  'ui-text-selection',
  'widget-scroll',
  'widget-input',
  'widget-text-area',
  'widget-field',
  'widget-field-area',
  'widget-password-input',
  'widget-table',
  'widget-tree-view',
  'widget-multi-select',
  'widget-combo-box',
  'widget-web-view',
]);

test('all 75 playground catalog projects execute cleanly without NUL corruption or unintended clipping', async () => {
  const entries = Object.entries(projects);
  assert.equal(entries.length, 75);
  const runtime = await createRuntime(wasmBytes);

  for (const [id, project] of entries) {
    const result = runtime.run(exampleSource(project));
    assert.ok(!result.stdout.includes('\u0000'), `${id}: stdout contains NUL byte`);
    if (id === 'borrow') {
      assert.notEqual(result.exit, 0);
      assert.ok(result.stderr.includes(project.expected.value));
      continue;
    }
    assert.equal(result.exit, 0, `${id}: ${result.stderr}`);
    assert.equal(result.stdout, project.expected.value, `${id}: unexpected stdout`);
    if (result.ui?.commands) {
      assert.ok(!result.ui.commands.includes('\u0000'), `${id}: UI commands contain NUL byte`);
      const parsed = Array.from(canvas.XuPlayCanvas.frame(result.ui.commands));
      assert.ok(parsed.length > 0, `${id}: expected draw commands`);
      if (!ALLOW_CLIP_SCROLL.has(id)) {
        const badClips = clipViolations(result.ui.commands);
        assert.deepEqual(badClips, [], `${id}: unexpected layout_text clip violations`);
      }
    }
  }
});

test('interactive state and rendering audit across previously broken widget and gallery examples', async () => {
  const runtime = await createRuntime(wasmBytes);

  // 1. widget-breadcrumbs: retained strings survive RAII without NUL corruption
  {
    const src = projects['widget-breadcrumbs'].files['main.xu'];
    const initial = runtime.run(src);
    const labels = Array.from(canvas.XuPlayCanvas.frame(initial.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    for (const expectedCrumb of ['Design', 'Develop', 'Review']) {
      assert.ok(labels.includes(expectedCrumb), `missing breadcrumb "${expectedCrumb}"`);
    }
    const clicked = runtime.run(src, {events: click(150, 108)});
    assert.equal(clicked.stdout, 'Activated: 1\n');
  }

  // 2. widget-button-group: retained option labels stay intact and selection updates
  {
    const src = projects['widget-button-group'].files['main.xu'];
    const initial = runtime.run(src);
    const labels = Array.from(canvas.XuPlayCanvas.frame(initial.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    for (const label of ['Design', 'Develop', 'Review']) {
      assert.ok(labels.includes(label), `missing button-group label "${label}"`);
    }
    const switched = runtime.run(src, {events: [...key(257), ...key(262), ...key(258)]});
    assert.equal(switched.stdout, 'Selected: 2\n');
  }

  // 3. widget-multi-select: initial prompt and selected item show clean text without NUL/truncation
  {
    const src = projects['widget-multi-select'].files['main.xu'];
    const initial = runtime.run(src);
    const initLabels = Array.from(canvas.XuPlayCanvas.frame(initial.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    assert.ok(initLabels.includes('Choose options'), 'initial multi-select should include Choose options');
    assert.ok(!initLabels.some(l => l.includes('\u0000')));
    const selected = runtime.run(src, {events: [...click(100, 108), ...click(100, 150)]});
    assert.equal(selected.stdout, 'Selected count: 1\n');
    const selectedLabels = Array.from(canvas.XuPlayCanvas.frame(selected.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    assert.ok(selectedLabels.includes('Design'), 'selected multi-select item should render clean Design label');
  }

  // 4. widget-modal: open modal fits "Cancel 取消" and "Apply 应用" without clip, and Escape closes
  {
    const src = projects['widget-modal'].files['main.xu'];
    const opened = runtime.run(src, {events: click(120, 120)});
    assert.match(opened.stdout, /Modal: open\n/);
    const labels = Array.from(canvas.XuPlayCanvas.frame(opened.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    assert.ok(labels.includes('Cancel 取消'));
    assert.ok(labels.includes('Apply 应用'));
    assert.deepEqual(clipViolations(opened.ui.commands), [], 'open modal labels must not clip');
    const closed = runtime.run(src, {events: [...click(120, 120), ...key(256)]});
    assert.match(closed.stdout, /Modal: closed\n/);
  }

  // 5. widget-tooltip: visible opaque surface on activation/focus and unclipped label; Escape hides
  {
    const src = projects['widget-tooltip'].files['main.xu'];
    const shown = runtime.run(src, {events: click(120, 150)});
    assert.equal(shown.stdout, 'Tooltip: visible\n');
    const cmds = Array.from(canvas.XuPlayCanvas.frame(shown.ui.commands));
    assert.ok(cmds.some(c => c.op === 'layout_text' && c.args[5] === 'Focus help · Escape closes this tooltip.'));
    assert.ok(cmds.some(c => c.op === 'path_fill' && c.args[0] === '#fffdfbff'), 'tooltip surface must paint opaque fill');
    assert.deepEqual(clipViolations(shown.ui.commands), [], 'tooltip text must not clip');
    const hidden = runtime.run(src, {events: [...click(120, 150), ...key(256)]});
    assert.equal(hidden.stdout, 'Tooltip: hidden\n');
  }

  // 6. widget-date-picker: compact popup fits within 640x360 and handles Clear/Reset/day select
  {
    const src = projects['widget-date-picker'].files['main.xu'];
    const opened = runtime.run(src, {events: click(100, 96)});
    const cmds = Array.from(canvas.XuPlayCanvas.frame(opened.ui.commands));
    const popCursor = cmds.filter(c => c.op === 'cursor_rect').at(-1);
    assert.ok(popCursor.args[1] + popCursor.args[3] <= 360, 'date-picker popup must fit inside 360px canvas');
    assert.equal(runtime.run(src, {events: click(480, 96)}).stdout, 'Date: Choose date 选择日期\n');
    assert.equal(runtime.run(src, {events: [...click(480, 96), ...click(342, 96)]}).stdout, 'Date: 2026-10-31\n');
    assert.equal(runtime.run(src, {events: [...click(100, 96), ...click(241, 249)]}).stdout, 'Date: 2026-10-25\n');
  }

  // 7. widget-icon-button: star icon fits inside clip rect and click toggles favorite
  {
    const src = projects['widget-icon-button'].files['main.xu'];
    const initial = runtime.run(src);
    assert.deepEqual(clipViolations(initial.ui.commands), []);
    const toggled = runtime.run(src, {events: click(72, 138)});
    assert.equal(toggled.stdout, 'Favorited: true\n');
  }

  // 8. ui-gallery Tab 2 ("Display"): Editor uses light normal fill and selected Badge uses light on-accent ink
  {
    const src = projects['ui-gallery'].files['main.xu'];
    const displayTab = runtime.run(src, {events: click(520, 62)});
    assert.equal(displayTab.exit, 0);
    assert.match(displayTab.stdout, /^Page: 2 \|/);
    const cmds = Array.from(canvas.XuPlayCanvas.frame(displayTab.ui.commands));
    assert.ok(!cmds.some(c => c.op === 'fill_rect' && c.args[4] === '#231f27ff'), 'light-theme gallery must not paint dark Editor box');
    assert.ok(cmds.some(c => c.op === 'fill_rect' && c.args[4] === '#eeebe7ff'), 'light-theme Editor should paint #eeebe7ff fill');
    const selectedBadge = cmds.find(c => c.op === 'layout_text' && c.args[5] === 'Shared Xu');
    assert.ok(selectedBadge, 'Display tab renders Shared Xu badge');
    assert.equal(selectedBadge.args[3], '#fff8faff', 'selected light-theme Badge must use light on-accent text');
  }
});

test('multiline fields support Enter newlines, arrow navigation, backspace merging, and scrolling', async () => {
  const runtime = await createRuntime(wasmBytes);
  const typeText = (text) => Array.from(text).map(ch => ({
    kind: 78,
    key: ch.codePointAt(0),
    modifiers: 16,
    repeat: 0,
  }));

  // 1. widget-field-area: Enter creates line 2, Backspace merges back, arrows navigate across lines, copy/paste keeps newlines.
  {
    const src = projects['widget-field-area'].files['main.xu'];
    const twoLines = runtime.run(src, {
      events: [
        ...click(520, 134),
        ...key(258),
        ...typeText('Line 2'),
      ],
    });
    assert.equal(twoLines.exit, 0, twoLines.stderr);
    assert.equal(twoLines.stdout, 'FieldArea: 2 lines | 36 characters\n');
    const cmds = Array.from(canvas.XuPlayCanvas.frame(twoLines.ui.commands));
    const line1 = cmds.find(c => c.op === 'layout_text' && c.args[5] === 'Build notes 构建说明 · 中文与 emoji 🙂');
    const line2 = cmds.find(c => c.op === 'layout_text' && c.args[5] === 'Line 2');
    assert.ok(line1 && line2, 'both lines must paint distinctly');
    assert.ok(Math.abs((line2.args[1] - line1.args[1]) - 24.0) < 0.01, 'lines advance by 24px');

    // Backspace at start of line 2 merges lines back to 1 line.
    const merged = runtime.run(src, {
      events: [
        ...click(520, 134),
        ...key(258),
        ...key(259),
      ],
    });
    assert.equal(merged.stdout, 'FieldArea: 30 characters\n');

    // Up arrow after Enter moves caret back to line 1; typing inserts on line 1; Ctrl+A + Ctrl+C preserves \n.
    const copied = runtime.run(src, {
      events: [
        ...click(520, 134),
        ...key(258),
        ...typeText('B'),
        ...key(263),
        ...typeText('A'),
        {kind: 78, key: 65, modifiers: 2},
        {kind: 78, key: 67, modifiers: 2},
      ],
    });
    assert.equal(copied.stdout, 'FieldArea: 2 lines | 32 characters\n');
    const clip = Array.from(canvas.XuPlayCanvas.frame(copied.ui.commands)).find(c => c.op === 'clipboard');
    assert.ok(clip && clip.args[1].includes('\\nB'), 'clipboard keeps multiline newline');
  }

  // 2. widget-text-area: Enter splits lines, vertical scroll activates at >4 lines, Backspace merges back.
  {
    const src = projects['widget-text-area'].files['main.xu'];
    const split = runtime.run(src, {
      events: [
        ...click(160, 140),
        ...key(258),
      ],
    });
    assert.equal(split.exit, 0, split.stderr);
    assert.equal(split.stdout, 'Lines: 4 | Characters: 76\n');

    const manyLines = runtime.run(src, {
      events: [
        ...click(500, 164),
        ...key(258),
        ...key(258),
        ...key(258),
        ...typeText('Bottom line'),
      ],
    });
    assert.equal(manyLines.exit, 0, manyLines.stderr);
    assert.equal(manyLines.stdout, 'Lines: 6 | Characters: 87\n');
    const cmds = Array.from(canvas.XuPlayCanvas.frame(manyLines.ui.commands));
    assert.ok(cmds.some(c => c.op === 'layout_text' && c.args[5] === 'Bottom line'));

    const merged = runtime.run(src, {
      events: [
        ...click(160, 140),
        ...key(258),
        ...key(259),
      ],
    });
    assert.equal(merged.stdout, 'Lines: 3 | Characters: 76\n');
  }

  // 3. ui-text-selection: Enter splits line 0 cleanly and Backspace merges lines back.
  {
    const src = exampleSource(projects['ui-text-selection']);
    const split = runtime.run(src, {
      events: [
        ...click(90, 112),
        ...key(258),
        ...typeText('X'),
        {kind: 78, key: 65, modifiers: 2},
      ],
    });
    assert.equal(split.exit, 0, split.stderr);
    const splitLabels = Array.from(canvas.XuPlayCanvas.frame(split.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    assert.ok(splitLabels.some(t => t.startsWith('X')), 'split line should begin with X');

    const merged = runtime.run(src, {
      events: [
        ...click(90, 112),
        ...key(258),
        ...key(259),
      ],
    });
    assert.equal(merged.exit, 0, merged.stderr);
    const mergedLabels = Array.from(canvas.XuPlayCanvas.frame(merged.ui.commands))
      .filter(c => c.op === 'layout_text')
      .map(c => c.args[5]);
    assert.ok(mergedLabels.includes('Xu compiles natively to ARM64, x64, and WASM.'));
  }
});
