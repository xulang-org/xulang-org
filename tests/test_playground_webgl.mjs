// Regression tests for the playground WebGL 3D stdlib, WASM interaction loop,
// offscreen WebGL 1.0 compositor, 2D fallback, and 2D <-> WebGL canvas switching.
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createRuntime} from '../www/xu-play-runtime.mjs';

const runtime = await createRuntime(readFileSync(new URL('../build/playground/xu-play.wasm', import.meta.url)));
const examples = JSON.parse(readFileSync(new URL('../www/xu-play-examples.json', import.meta.url))).projects;

function loadWebGLHost() {
  const noop = () => {};
  const make2DContext = () => ({
    ops: [],
    font: '12px sans-serif',
    fillStyle: '#000',
    strokeStyle: '#000',
    lineWidth: 1,
    globalAlpha: 1,
    globalCompositeOperation: 'source-over',
    textBaseline: 'top',
    textAlign: 'left',
    setTransform() {},
    save() {},
    restore() {},
    beginPath() {},
    closePath() {},
    moveTo() {},
    lineTo() {},
    arc() {},
    rect(...args) { this.ops.push(['rect', ...args]); },
    clip() {},
    fillRect(...args) { this.ops.push(['fillRect', ...args]); },
    strokeRect(...args) { this.ops.push(['strokeRect', ...args]); },
    clearRect() {},
    fill() { this.ops.push(['fill']); },
    stroke() { this.ops.push(['stroke']); },
    fillText(...args) { this.ops.push(['fillText', ...args]); },
    measureText(t) { return {width: String(t).length * 7}; },
    drawImage(...args) { this.ops.push(['drawImage', ...args]); },
  });

  const makeMockGL = () => {
    let lost = false;
    let nextId = 1;
    let getErrorCalls = 0;
    const gl = {
      VERTEX_SHADER: 0x8B31,
      FRAGMENT_SHADER: 0x8B30,
      COMPILE_STATUS: 0x8B81,
      LINK_STATUS: 0x8B82,
      ARRAY_BUFFER: 0x8892,
      ELEMENT_ARRAY_BUFFER: 0x8893,
      STATIC_DRAW: 0x88E4,
      DYNAMIC_DRAW: 0x88E8,
      FLOAT: 0x1406,
      UNSIGNED_SHORT: 0x1403,
      TRIANGLES: 0x0004,
      LINES: 0x0001,
      COLOR_BUFFER_BIT: 0x4000,
      DEPTH_BUFFER_BIT: 0x0100,
      DEPTH_TEST: 0x0B71,
      CULL_FACE: 0x0B44,
      BACK: 0x0405,
      LEQUAL: 0x0203,
      calls: [],
      get getErrorCalls() { return getErrorCalls; },
      setLost(v) { lost = Boolean(v); },
      isContextLost() { return lost; },
      getError() { getErrorCalls += 1; return 0; },
      createShader() { return {id: nextId++}; },
      shaderSource: noop,
      compileShader: noop,
      getShaderParameter() { return true; },
      getShaderInfoLog() { return ''; },
      deleteShader: noop,
      createProgram() { return {id: nextId++}; },
      attachShader: noop,
      linkProgram: noop,
      getProgramParameter() { return true; },
      getProgramInfoLog() { return ''; },
      deleteProgram: noop,
      useProgram: noop,
      getAttribLocation(_p, name) { return name === 'aPos' ? 0 : 1; },
      getUniformLocation(_p, name) { return {name}; },
      enableVertexAttribArray: noop,
      disableVertexAttribArray: noop,
      vertexAttribPointer: noop,
      vertexAttrib3f: noop,
      createBuffer() { return {id: nextId++}; },
      bindBuffer: noop,
      bufferData: noop,
      bufferSubData: noop,
      uniformMatrix3fv: noop,
      uniformMatrix4fv: noop,
      uniform3f: noop,
      uniform4f: noop,
      uniform1f: noop,
      viewport: noop,
      clearColor: noop,
      clearDepth: noop,
      clear: noop,
      enable: noop,
      disable: noop,
      depthFunc: noop,
      cullFace: noop,
      drawArrays(mode, first, count) { gl.calls.push(['drawArrays', mode, first, count]); },
      drawElements(mode, count, type, offset) { gl.calls.push(['drawElements', mode, count, type, offset]); },
    };
    return gl;
  };

  const createdOffscreen = [];
  const createCanvas = (mode = 'webgl') => {
    const listeners = new Map();
    const ctx2d = make2DContext();
    const gl = mode === 'webgl' ? makeMockGL() : null;
    const offscreen = {
      width: 0,
      height: 0,
      listeners,
      addEventListener(type, fn) {
        if (!listeners.has(type)) listeners.set(type, []);
        listeners.get(type).push(fn);
      },
      removeEventListener(type, fn) {
        if (!listeners.has(type)) return;
        listeners.set(type, listeners.get(type).filter(item => item !== fn));
      },
      dispatch(type, extra = {}) {
        const event = {
          type,
          defaultPrevented: false,
          preventDefault() { this.defaultPrevented = true; },
          ...extra,
        };
        for (const fn of listeners.get(type) || []) fn(event);
        return event;
      },
      getContext(kind) {
        if (kind === 'webgl' || kind === 'experimental-webgl') return gl;
        if (kind === '2d') return ctx2d;
        return null;
      },
      _gl: gl,
      _ctx2d: ctx2d,
    };
    createdOffscreen.push(offscreen);
    return offscreen;
  };

  const makeMainCanvas = (width = 640, height = 360) => {
    const ctx2d = make2DContext();
    const mainContextRequests = [];
    return {
      width,
      height,
      style: {},
      clientWidth: width,
      clientHeight: height,
      ownerDocument: {
        defaultView: {devicePixelRatio: 1},
        createElement: () => createCanvas('none'),
      },
      mainContextRequests,
      getContext(kind) {
        mainContextRequests.push(kind);
        if (kind === '2d') return ctx2d;
        throw new Error(`Unexpected context request on main canvas: ${kind}`);
      },
      _ctx2d: ctx2d,
    };
  };

  const context = {console};
  vm.runInNewContext(readFileSync(new URL('../www/xu-play-webgl.js', import.meta.url), 'utf8'), context);
  vm.runInNewContext(readFileSync(new URL('../www/xu-play-canvas.js', import.meta.url), 'utf8'), context);
  return {
    XuPlayWebGL: context.XuPlayWebGL,
    XuPlayCanvas: context.XuPlayCanvas,
    createCanvas,
    makeMainCanvas,
    createdOffscreen,
  };
}

test('ui-webgl-3d compiles with zero warnings and handles relative orbit, zoom, pan, axes, and reset', () => {
  const src = examples['ui-webgl-3d'].files['main.xu'];
  const base = runtime.run(src);
  assert.equal(base.exit, 0, base.stderr);
  assert.equal(base.stderr, '');
  assert.equal(base.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=on\n');
  assert.equal(base.ui.interactive, true);
  assert.match(base.ui.commands, /gl_begin/);
  assert.match(base.ui.commands, /gl_camera/);
  assert.match(base.ui.commands, /gl_cube/);
  assert.match(base.ui.commands, /gl_axes/);
  assert.match(base.ui.commands, /gl_hud/);

  // 1. Pressing anywhere on canvas must NOT jump camera angles or distance.
  const pressed = runtime.run(src, {events: [{kind: 72, x: 540, y: 60, button: 1}]});
  assert.equal(pressed.exit, 0, pressed.stderr);
  assert.equal(pressed.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=on\n');

  // 2. Relative drag rotates camera, and releasing preserves orientation without snapping back.
  const dragged = runtime.run(src, {
    events: [
      {kind: 72, x: 540, y: 60, button: 1},
      {kind: 74, x: 460, y: 100, buttons: 1},
      {kind: 73, x: 460, y: 100, button: 1},
    ],
  });
  assert.equal(dragged.exit, 0, dragged.stderr);
  assert.notEqual(dragged.stdout, base.stdout);
  assert.match(dragged.stdout, /dist=6\.50 axes=on\n$/);

  // 3. Wheel zoom adjusts camera distance.
  const zoomed = runtime.run(src, {
    events: [{kind: 80, x: 320, y: 180, dy: -120}],
  });
  assert.equal(zoomed.exit, 0, zoomed.stderr);
  assert.notEqual(zoomed.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=on\n');
  assert.match(zoomed.stdout, /^WebGL 3D camera yaw=0\.65 pitch=0\.38 dist=\d+\.\d+ axes=on\n$/);

  // 4. Shift + drag pans target while keeping yaw/pitch unchanged.
  const panned = runtime.run(src, {
    events: [
      {kind: 72, x: 320, y: 180, button: 1, modifiers: 1},
      {kind: 74, x: 380, y: 140, buttons: 1, modifiers: 1},
      {kind: 73, x: 380, y: 140, button: 1, modifiers: 1},
    ],
  });
  assert.equal(panned.exit, 0, panned.stderr);
  assert.match(panned.stdout, /^WebGL 3D camera yaw=0\.65 pitch=0\.38 dist=6\.50 axes=on\n$/);
  const camLine = panned.ui.commands.split('\n').find(line => line.startsWith('gl_camera'));
  assert.ok(camLine);
  const cols = camLine.split('\t');
  assert.notEqual(Number(cols[4]), 0); // target_x shifted

  // 5. W toggles axes off; R resets camera; double-click resets camera.
  const toggled = runtime.run(src, {events: [{kind: 78, key: 87}]});
  assert.equal(toggled.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=off\n');
  assert.ok(!toggled.ui.commands.includes('\ngl_axes'));

  const resetKey = runtime.run(src, {
    events: [
      {kind: 72, x: 320, y: 180, button: 1},
      {kind: 74, x: 420, y: 140, buttons: 1},
      {kind: 80, x: 320, y: 180, dy: -240},
      {kind: 78, key: 82},
    ],
  });
  assert.equal(resetKey.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=on\n');

  const resetDbl = runtime.run(src, {
    events: [
      {kind: 72, x: 320, y: 180, button: 1},
      {kind: 74, x: 420, y: 140, buttons: 1},
      {kind: 73, x: 420, y: 140, button: 1},
      {kind: 72, x: 320, y: 180, button: 1, click_count: 2},
    ],
  });
  assert.equal(resetDbl.stdout, 'WebGL 3D camera yaw=0.65 pitch=0.38 dist=6.50 axes=on\n');
});

test('XuPlayWebGL renders via offscreen WebGL1 + drawImage compositing with zero hot-path getError and handles context loss', () => {
  const {XuPlayWebGL, createCanvas, makeMainCanvas, createdOffscreen} = loadWebGLHost();
  const mainCanvas = makeMainCanvas();
  const res = runtime.run(examples['ui-webgl-3d'].files['main.xu']);
  const ok = XuPlayWebGL.render(mainCanvas, res.ui.commands, {
    createCanvas: () => createCanvas('webgl'),
  });
  assert.equal(ok, true);
  assert.deepEqual(mainCanvas.mainContextRequests, ['2d']);
  assert.equal(createdOffscreen.length, 1);
  const gl = createdOffscreen[0]._gl;
  assert.equal(gl.getErrorCalls, 0);
  assert.ok(gl.calls.length > 0);
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'drawImage'));
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'fillText'));

  // Simulate webglcontextlost -> software 2D fallback still succeeds without throwing
  const lostEv = createdOffscreen[0].dispatch('webglcontextlost');
  assert.equal(lostEv.defaultPrevented, true);
  gl.setLost(true);
  mainCanvas._ctx2d.ops.length = 0;
  const fallbackOk = XuPlayWebGL.render(mainCanvas, res.ui.commands, {
    createCanvas: () => createCanvas('webgl'),
  });
  assert.equal(fallbackOk, true);
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'fillRect'));
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'fill'));

  // Restore context -> offscreen WebGL resumes drawing cleanly
  gl.setLost(false);
  createdOffscreen[0].dispatch('webglcontextrestored');
  mainCanvas._ctx2d.ops.length = 0;
  const restoredOk = XuPlayWebGL.render(mainCanvas, res.ui.commands, {
    createCanvas: () => createCanvas('webgl'),
  });
  assert.equal(restoredOk, true);
  assert.equal(gl.getErrorCalls, 0);
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'drawImage'));
});

test('XuPlayWebGL falls back to 2D painter rendering without WebGL, rejects malformed commands, and switches cleanly between 2D and WebGL', () => {
  const {XuPlayWebGL, XuPlayCanvas, createCanvas, makeMainCanvas} = loadWebGLHost();
  const mainCanvas = makeMainCanvas();
  const res = runtime.run(examples['ui-webgl-3d'].files['main.xu']);

  // No WebGL available -> 2D fallback renders
  assert.equal(XuPlayWebGL.render(mainCanvas, res.ui.commands, {createCanvas: () => createCanvas('none')}), true);
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'fill'));
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'fillText'));

  // Malformed numeric inputs must be safely ignored without throwing
  const malformed = [
    'gl_begin\t640\t360\t#112233\t45\t0.1\t100',
    'gl_camera\tNaN\t0.3\t6.5\t0\t0\t0\t45\t0.1\t100',
    'gl_cube\t0\t0\t0\t-1\t1\t1\t0\t0\t0\t#ff0000\t0',
    'gl_cube\t0\t0\t0\t1\t1\t1\t0\t0\t0\t#38bdf8\t0',
    'gl_end',
  ].join('\n');
  assert.doesNotThrow(() => XuPlayWebGL.render(mainCanvas, malformed, {createCanvas: () => createCanvas('none')}));

  // Seamless WebGL -> 2D -> WebGL switching on the same main canvas
  const glDisplay = XuPlayCanvas.frame(res.ui.commands);
  assert.ok(glDisplay && glDisplay.length > 0);
  XuPlayCanvas.draw(mainCanvas, glDisplay);
  const drawDisplay = XuPlayCanvas.frame('begin\nfill_rect\t10\t20\t30\t40\t#22c55e\npresent\n');
  XuPlayCanvas.draw(mainCanvas, drawDisplay);
  assert.ok(mainCanvas.__xu_staging._ctx2d.ops.some(op => op[0] === 'rect' && op[1] === 10 && op[2] === 20 && op[3] === 30 && op[4] === 40));
  assert.ok(mainCanvas.__xu_staging._ctx2d.ops.some(op => op[0] === 'fill'));
  assert.ok(mainCanvas._ctx2d.ops.some(op => op[0] === 'drawImage' && op[1] === mainCanvas.__xu_staging));
  XuPlayCanvas.draw(mainCanvas, glDisplay);
});
