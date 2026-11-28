/* Offscreen WebGL 1.0 renderer and 2D painter's-algorithm fallback for #ui/webgl. */
(function (root) {
  'use strict';

  var DEFAULT_WIDTH = 640;
  var DEFAULT_HEIGHT = 360;
  var DEFAULT_BG = '#0b1120';
  var DEFAULT_FOV = 45;
  var DEFAULT_NEAR = 0.1;
  var DEFAULT_FAR = 100;
  var MAX_DIMENSION = 4096;
  var MAX_COMMANDS = 8192;
  var MAX_GRID_LINES_PER_AXIS = 500;
  var FONT_STACK = '"Avenir Next", "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  var GL_OPS = {
    gl_begin: true,
    gl_camera: true,
    gl_light: true,
    gl_grid: true,
    gl_axes: true,
    gl_cube: true,
    gl_hud: true,
    gl_end: true
  };
  var AXIS_COLORS = [
    {hex: '#ef4444', r: 239 / 255, g: 68 / 255, b: 68 / 255, a: 1},
    {hex: '#22c55e', r: 34 / 255, g: 197 / 255, b: 94 / 255, a: 1},
    {hex: '#3b82f6', r: 59 / 255, g: 130 / 255, b: 246 / 255, a: 1}
  ];
  var IDENTITY_MAT3 = new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);

  // Unit cube [-0.5, 0.5]^3 vertices, faces, normals, and wire edges.
  var CUBE_VERTS = [
    [-0.5, -0.5,  0.5], [ 0.5, -0.5,  0.5], [ 0.5,  0.5,  0.5], [-0.5,  0.5,  0.5],
    [-0.5, -0.5, -0.5], [ 0.5, -0.5, -0.5], [ 0.5,  0.5, -0.5], [-0.5,  0.5, -0.5]
  ];
  var CUBE_FACES = [
    {indices: [0, 1, 2, 3], normal: [ 0,  0,  1]}, // +Z front
    {indices: [5, 4, 7, 6], normal: [ 0,  0, -1]}, // -Z back
    {indices: [1, 5, 6, 2], normal: [ 1,  0,  0]}, // +X right
    {indices: [4, 0, 3, 7], normal: [-1,  0,  0]}, // -X left
    {indices: [3, 2, 6, 7], normal: [ 0,  1,  0]}, // +Y top
    {indices: [4, 5, 1, 0], normal: [ 0, -1,  0]}  // -Y bottom
  ];
  var CUBE_EDGES = [
    [0, 1], [1, 2], [2, 3], [3, 0],
    [4, 5], [5, 6], [6, 7], [7, 4],
    [0, 4], [1, 5], [2, 6], [3, 7]
  ];

  var SOLID_CUBE_POS = (function () {
    var out = new Float32Array(36 * 3);
    var p = 0;
    for (var f = 0; f < CUBE_FACES.length; f++) {
      var idx = CUBE_FACES[f].indices;
      var tris = [idx[0], idx[1], idx[2], idx[0], idx[2], idx[3]];
      for (var i = 0; i < tris.length; i++) {
        var v = CUBE_VERTS[tris[i]];
        out[p++] = v[0]; out[p++] = v[1]; out[p++] = v[2];
      }
    }
    return out;
  })();

  var SOLID_CUBE_NORM = (function () {
    var out = new Float32Array(36 * 3);
    var p = 0;
    for (var f = 0; f < CUBE_FACES.length; f++) {
      var n = CUBE_FACES[f].normal;
      for (var i = 0; i < 6; i++) {
        out[p++] = n[0]; out[p++] = n[1]; out[p++] = n[2];
      }
    }
    return out;
  })();

  var WIRE_CUBE_POS = (function () {
    var out = new Float32Array(CUBE_EDGES.length * 6);
    var p = 0;
    for (var i = 0; i < CUBE_EDGES.length; i++) {
      var a = CUBE_VERTS[CUBE_EDGES[i][0]];
      var b = CUBE_VERTS[CUBE_EDGES[i][1]];
      out[p++] = a[0]; out[p++] = a[1]; out[p++] = a[2];
      out[p++] = b[0]; out[p++] = b[1]; out[p++] = b[2];
    }
    return out;
  })();

  var VERT_SRC = [
    'attribute vec3 a_position;',
    'attribute vec3 a_normal;',
    'uniform mat4 u_mvp;',
    'uniform mat3 u_normalMat;',
    'varying vec3 v_normal;',
    'void main() {',
    '  gl_Position = u_mvp * vec4(a_position, 1.0);',
    '  v_normal = u_normalMat * a_normal;',
    '}'
  ].join('\n');

  var FRAG_SRC = [
    'precision mediump float;',
    'uniform vec4 u_color;',
    'uniform vec3 u_lightDir;',
    'uniform float u_ambient;',
    'uniform float u_diffuse;',
    'uniform float u_lit;',
    'varying vec3 v_normal;',
    'void main() {',
    '  if (u_lit < 0.5) {',
    '    gl_FragColor = u_color;',
    '    return;',
    '  }',
    '  float len = length(v_normal);',
    '  vec3 n = len > 0.00001 ? (v_normal / len) : vec3(0.0, 1.0, 0.0);',
    '  float ndotl = max(dot(n, u_lightDir), 0.0);',
    '  float factor = clamp(u_ambient + u_diffuse * ndotl, 0.0, 1.5);',
    '  gl_FragColor = vec4(min(u_color.rgb * factor, vec3(1.0)), u_color.a);',
    '}'
  ].join('\n');

  function isWebGLCommand(line) {
    if (typeof line !== 'string') return false;
    var trimmed = line.replace(/^\s+/, '');
    var m = /^(gl_[a-z]+)(?:$|\s)/.exec(trimmed);
    return !!(m && GL_OPS[m[1]]);
  }

  function parseNumber(token) {
    if (typeof token !== 'string' || !/^-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(token)) {
      return NaN;
    }
    var n = Number(token);
    return Number.isFinite(n) ? n : NaN;
  }

  function parseHexColor(token) {
    if (typeof token !== 'string') return null;
    var m = /^#([0-9a-f]{3}|[0-9a-f]{4}|[0-9a-f]{6}|[0-9a-f]{8})$/i.exec(token);
    if (!m) return null;
    var raw = m[1];
    var r, g, b, a = 255;
    if (raw.length === 3 || raw.length === 4) {
      r = parseInt(raw[0] + raw[0], 16);
      g = parseInt(raw[1] + raw[1], 16);
      b = parseInt(raw[2] + raw[2], 16);
      if (raw.length === 4) a = parseInt(raw[3] + raw[3], 16);
    } else {
      r = parseInt(raw.slice(0, 2), 16);
      g = parseInt(raw.slice(2, 4), 16);
      b = parseInt(raw.slice(4, 6), 16);
      if (raw.length === 8) a = parseInt(raw.slice(6, 8), 16);
    }
    return {
      hex: token,
      r: r / 255,
      g: g / 255,
      b: b / 255,
      a: a / 255
    };
  }

  function splitLine(rawLine) {
    var line = rawLine.replace(/\r$/, '');
    if (!line || /^\s*$/.test(line)) return null;
    if (line.indexOf('\t') !== -1) return line.split('\t');
    var trimmed = line.replace(/^\s+/, '');
    if (trimmed.indexOf('gl_hud') === 0 && (trimmed.length === 6 || /\s/.test(trimmed[6]))) {
      var m = /^gl_hud(?:\s+(\S+))(?:\s+(\S+))(?:\s+(\S+))(?:\s+(.*))?$/.exec(trimmed);
      if (!m) return trimmed.split(/\s+/);
      return ['gl_hud', m[1], m[2], m[3], m[4] !== undefined ? m[4] : ''];
    }
    return trimmed.replace(/\s+$/, '').split(/\s+/);
  }

  function createEmptyScene() {
    var bg = parseHexColor(DEFAULT_BG);
    return {
      valid: false,
      hasBegin: false,
      hasEnd: false,
      complete: false,
      width: DEFAULT_WIDTH,
      height: DEFAULT_HEIGHT,
      bgColor: bg,
      camera: {
        yaw: 0.6,
        pitch: 0.4,
        distance: 6,
        tx: 0,
        ty: 0,
        tz: 0,
        fov: DEFAULT_FOV,
        near: DEFAULT_NEAR,
        far: DEFAULT_FAR
      },
      light: {lx: 3, ly: 5, lz: 4, ambient: 0.3, diffuse: 0.7},
      grids: [],
      axes: [],
      cubes: [],
      huds: [],
      commands: []
    };
  }

  function parseWebGLCommands(input) {
    var lines;
    if (typeof input === 'string') {
      lines = input.split('\n');
    } else if (Array.isArray(input)) {
      lines = input;
    } else {
      return createEmptyScene();
    }
    if (lines.length > MAX_COMMANDS) lines = lines.slice(0, MAX_COMMANDS);

    var pendingScene = null;
    var committedScene = null;
    var looseScene = createEmptyScene();
    var sawFrameBegin = false;
    var inDrawBegin = false;

    function targetScene() {
      return pendingScene || looseScene;
    }

    for (var i = 0; i < lines.length; i++) {
      var raw = lines[i];
      if (typeof raw !== 'string') continue;
      var parts = splitLine(raw);
      if (!parts || !parts.length) continue;
      var op = parts[0];

      if (op === 'begin' && parts.length === 1) {
        sawFrameBegin = true;
        inDrawBegin = true;
        pendingScene = createEmptyScene();
        continue;
      }
      if (op === 'cancel' && parts.length === 1) {
        inDrawBegin = false;
        pendingScene = null;
        continue;
      }
      if (op === 'present' && parts.length === 1) {
        if (inDrawBegin && pendingScene && pendingScene.commands.length) {
          pendingScene.valid = true;
          if (!pendingScene.hasBegin || pendingScene.hasEnd) {
            pendingScene.complete = true;
            committedScene = pendingScene;
          }
        }
        inDrawBegin = false;
        pendingScene = null;
        continue;
      }

      if (!GL_OPS[op]) continue;

      if (op === 'gl_begin') {
        if (parts.length !== 7) continue;
        var w = parseNumber(parts[1]);
        var h = parseNumber(parts[2]);
        var bg = parseHexColor(parts[3]);
        var fov = parseNumber(parts[4]);
        var near = parseNumber(parts[5]);
        var far = parseNumber(parts[6]);
        if (!Number.isFinite(w) || !Number.isFinite(h) || w <= 0 || h <= 0 || w > MAX_DIMENSION || h > MAX_DIMENSION) continue;
        if (!bg) continue;
        if (!Number.isFinite(fov) || fov <= 0 || fov >= 180) continue;
        if (!Number.isFinite(near) || !Number.isFinite(far) || near <= 0 || far <= near) continue;

        var next = createEmptyScene();
        next.hasBegin = true;
        next.valid = true;
        next.width = w;
        next.height = h;
        next.bgColor = bg;
        next.camera.fov = fov;
        next.camera.near = near;
        next.camera.far = far;
        next.commands.push({op: op, args: [w, h, bg.hex, fov, near, far]});
        pendingScene = next;
        continue;
      }

      if (op === 'gl_end') {
        if (parts.length !== 1) continue;
        var cur = targetScene();
        cur.hasEnd = true;
        cur.commands.push({op: op, args: []});
        if (cur.hasBegin || cur.commands.length > 1) {
          cur.valid = true;
          cur.complete = true;
          if (!inDrawBegin) committedScene = cur;
        }
        if (!inDrawBegin) pendingScene = null;
        continue;
      }

      var scene = targetScene();

      if (op === 'gl_camera') {
        if (parts.length !== 10) continue;
        var yaw = parseNumber(parts[1]);
        var pitch = parseNumber(parts[2]);
        var dist = parseNumber(parts[3]);
        var tx = parseNumber(parts[4]);
        var ty = parseNumber(parts[5]);
        var tz = parseNumber(parts[6]);
        var cfov = parseNumber(parts[7]);
        var cnear = parseNumber(parts[8]);
        var cfar = parseNumber(parts[9]);
        if (!Number.isFinite(yaw) || !Number.isFinite(pitch) || !Number.isFinite(dist) || dist <= 0) continue;
        if (!Number.isFinite(tx) || !Number.isFinite(ty) || !Number.isFinite(tz)) continue;
        if (!Number.isFinite(cfov) || cfov <= 0 || cfov >= 180) continue;
        if (!Number.isFinite(cnear) || !Number.isFinite(cfar) || cnear <= 0 || cfar <= cnear) continue;
        scene.camera = {yaw: yaw, pitch: pitch, distance: dist, tx: tx, ty: ty, tz: tz, fov: cfov, near: cnear, far: cfar};
        scene.valid = true;
        scene.commands.push({op: op, args: [yaw, pitch, dist, tx, ty, tz, cfov, cnear, cfar]});
      } else if (op === 'gl_light') {
        if (parts.length !== 6) continue;
        var lx = parseNumber(parts[1]);
        var ly = parseNumber(parts[2]);
        var lz = parseNumber(parts[3]);
        var amb = parseNumber(parts[4]);
        var diff = parseNumber(parts[5]);
        if (!Number.isFinite(lx) || !Number.isFinite(ly) || !Number.isFinite(lz)) continue;
        if (!Number.isFinite(amb) || amb < 0 || amb > 2 || !Number.isFinite(diff) || diff < 0 || diff > 2) continue;
        scene.light = {lx: lx, ly: ly, lz: lz, ambient: amb, diffuse: diff};
        scene.valid = true;
        scene.commands.push({op: op, args: [lx, ly, lz, amb, diff]});
      } else if (op === 'gl_grid') {
        if (parts.length !== 4) continue;
        var halfSize = parseNumber(parts[1]);
        var step = parseNumber(parts[2]);
        var gcol = parseHexColor(parts[3]);
        if (!Number.isFinite(halfSize) || !Number.isFinite(step) || halfSize <= 0 || step <= 0 || !gcol) continue;
        scene.grids.push({halfSize: halfSize, step: step, color: gcol});
        scene.valid = true;
        scene.commands.push({op: op, args: [halfSize, step, gcol.hex]});
      } else if (op === 'gl_axes') {
        if (parts.length !== 2) continue;
        var axisLen = parseNumber(parts[1]);
        if (!Number.isFinite(axisLen) || axisLen <= 0) continue;
        scene.axes.push({length: axisLen});
        scene.valid = true;
        scene.commands.push({op: op, args: [axisLen]});
      } else if (op === 'gl_cube') {
        if (parts.length !== 12) continue;
        var cx = parseNumber(parts[1]);
        var cy = parseNumber(parts[2]);
        var cz = parseNumber(parts[3]);
        var sx = parseNumber(parts[4]);
        var sy = parseNumber(parts[5]);
        var sz = parseNumber(parts[6]);
        var rx = parseNumber(parts[7]);
        var ry = parseNumber(parts[8]);
        var rz = parseNumber(parts[9]);
        var ccol = parseHexColor(parts[10]);
        var wireStr = parts[11];
        if (!Number.isFinite(cx) || !Number.isFinite(cy) || !Number.isFinite(cz)) continue;
        if (!Number.isFinite(sx) || !Number.isFinite(sy) || !Number.isFinite(sz) || sx < 0 || sy < 0 || sz < 0) continue;
        if (!Number.isFinite(rx) || !Number.isFinite(ry) || !Number.isFinite(rz) || !ccol) continue;
        if (wireStr !== '0' && wireStr !== '1') continue;
        var wireOnly = wireStr === '1';
        scene.cubes.push({
          cx: cx, cy: cy, cz: cz,
          sx: sx, sy: sy, sz: sz,
          rx: rx, ry: ry, rz: rz,
          color: ccol,
          wireOnly: wireOnly
        });
        scene.valid = true;
        scene.commands.push({op: op, args: [cx, cy, cz, sx, sy, sz, rx, ry, rz, ccol.hex, wireOnly ? 1 : 0]});
      } else if (op === 'gl_hud') {
        if (parts.length < 4 || parts.length > 5) continue;
        var hx = parseNumber(parts[1]);
        var hy = parseNumber(parts[2]);
        var hcol = parseHexColor(parts[3]);
        var text = parts.length === 5 ? parts[4] : '';
        if (!Number.isFinite(hx) || !Number.isFinite(hy) || !hcol || typeof text !== 'string' || text.length > 4096) continue;
        scene.huds.push({x: hx, y: hy, color: hcol, text: text});
        scene.valid = true;
        scene.commands.push({op: op, args: [hx, hy, hcol.hex, text]});
      }
    }

    if (committedScene) return committedScene;
    if (pendingScene) return pendingScene;
    if (sawFrameBegin) return createEmptyScene();
    return looseScene;
  }

  function toFovRadians(fov) {
    return fov <= Math.PI ? fov : (fov * Math.PI / 180);
  }

  function normalize3(x, y, z) {
    var len = Math.hypot(x, y, z);
    if (!Number.isFinite(len) || len < 1e-8) return [0, 1, 0];
    return [x / len, y / len, z / len];
  }

  function mat4Multiply(a, b) {
    var out = new Float32Array(16);
    for (var col = 0; col < 4; col++) {
      var b0 = b[col * 4], b1 = b[col * 4 + 1], b2 = b[col * 4 + 2], b3 = b[col * 4 + 3];
      out[col * 4]     = a[0] * b0 + a[4] * b1 + a[8]  * b2 + a[12] * b3;
      out[col * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9]  * b2 + a[13] * b3;
      out[col * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
      out[col * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
    }
    return out;
  }

  function mat4Perspective(fovRad, aspect, near, far) {
    var f = 1.0 / Math.tan(fovRad * 0.5);
    var nf = 1.0 / (near - far);
    var out = new Float32Array(16);
    out[0] = f / aspect;
    out[5] = f;
    out[10] = (far + near) * nf;
    out[11] = -1;
    out[14] = 2 * far * near * nf;
    return out;
  }

  function computeCamera(cam, aspect) {
    var d = Math.max(0.001, cam.distance);
    var cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    var cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    var eye = [cam.tx + d * cp * sy, cam.ty + d * sp, cam.tz + d * cp * cy];
    var fwd = [-cp * sy, -sp, -cp * cy];
    var right = [cy, 0, -sy];
    var up = [
      right[1] * fwd[2] - right[2] * fwd[1],
      right[2] * fwd[0] - right[0] * fwd[2],
      right[0] * fwd[1] - right[1] * fwd[0]
    ];
    var view = new Float32Array([
      right[0], up[0], -fwd[0], 0,
      right[1], up[1], -fwd[1], 0,
      right[2], up[2], -fwd[2], 0,
      -(right[0] * eye[0] + right[1] * eye[1] + right[2] * eye[2]),
      -(up[0] * eye[0] + up[1] * eye[1] + up[2] * eye[2]),
      (fwd[0] * eye[0] + fwd[1] * eye[1] + fwd[2] * eye[2]),
      1
    ]);
    var proj = mat4Perspective(toFovRadians(cam.fov), aspect, cam.near, cam.far);
    return {eye: eye, view: view, proj: proj, vp: mat4Multiply(proj, view)};
  }

  function computeCubeMatrices(cube) {
    var cx = Math.cos(cube.rx), sx = Math.sin(cube.rx);
    var cy = Math.cos(cube.ry), sy = Math.sin(cube.ry);
    var cz = Math.cos(cube.rz), sz = Math.sin(cube.rz);
    // Euler R = Rz * Ry * Rx (column-major 3x3).
    var r00 = cz * cy;
    var r10 = sz * cy;
    var r20 = -sy;
    var r01 = cz * sy * sx - sz * cx;
    var r11 = sz * sy * sx + cz * cx;
    var r21 = cy * sx;
    var r02 = cz * sy * cx + sz * sx;
    var r12 = sz * sy * cx - cz * sx;
    var r22 = cy * cx;

    var normalMat = new Float32Array([r00, r10, r20, r01, r11, r21, r02, r12, r22]);
    var modelMat = new Float32Array([
      r00 * cube.sx, r10 * cube.sx, r20 * cube.sx, 0,
      r01 * cube.sy, r11 * cube.sy, r21 * cube.sy, 0,
      r02 * cube.sz, r12 * cube.sz, r22 * cube.sz, 0,
      cube.cx, cube.cy, cube.cz, 1
    ]);
    return {modelMat: modelMat, normalMat: normalMat};
  }

  function buildGridVertices(grid) {
    var half = grid.halfSize;
    var step = grid.step;
    var count = Math.min(MAX_GRID_LINES_PER_AXIS, Math.floor(half / step + 1e-6));
    var totalLines = (count * 2 + 1) * 2;
    var data = new Float32Array(totalLines * 6);
    var p = 0;
    for (var i = -count; i <= count; i++) {
      var c = i * step;
      // Line along X at Z = c
      data[p++] = -half; data[p++] = 0; data[p++] = c;
      data[p++] =  half; data[p++] = 0; data[p++] = c;
      // Line along Z at X = c
      data[p++] = c; data[p++] = 0; data[p++] = -half;
      data[p++] = c; data[p++] = 0; data[p++] =  half;
    }
    return data;
  }

  function compileShader(gl, type, source) {
    var shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  function initGLState(gl) {
    var vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
    var fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
    if (!vs || !fs) {
      if (vs) gl.deleteShader(vs);
      if (fs) gl.deleteShader(fs);
      return null;
    }
    var prog = gl.createProgram();
    if (!prog) {
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      return null;
    }
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      gl.deleteProgram(prog);
      return null;
    }
    var solidPosBuf = gl.createBuffer();
    var solidNormBuf = gl.createBuffer();
    var wirePosBuf = gl.createBuffer();
    var lineBuf = gl.createBuffer();
    if (!solidPosBuf || !solidNormBuf || !wirePosBuf || !lineBuf) {
      gl.deleteProgram(prog);
      return null;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, solidPosBuf);
    gl.bufferData(gl.ARRAY_BUFFER, SOLID_CUBE_POS, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, solidNormBuf);
    gl.bufferData(gl.ARRAY_BUFFER, SOLID_CUBE_NORM, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, wirePosBuf);
    gl.bufferData(gl.ARRAY_BUFFER, WIRE_CUBE_POS, gl.STATIC_DRAW);

    return {
      initialized: true,
      lost: false,
      program: prog,
      attribs: {
        position: gl.getAttribLocation(prog, 'a_position'),
        normal: gl.getAttribLocation(prog, 'a_normal')
      },
      uniforms: {
        mvp: gl.getUniformLocation(prog, 'u_mvp'),
        normalMat: gl.getUniformLocation(prog, 'u_normalMat'),
        color: gl.getUniformLocation(prog, 'u_color'),
        lightDir: gl.getUniformLocation(prog, 'u_lightDir'),
        ambient: gl.getUniformLocation(prog, 'u_ambient'),
        diffuse: gl.getUniformLocation(prog, 'u_diffuse'),
        lit: gl.getUniformLocation(prog, 'u_lit')
      },
      solidPosBuf: solidPosBuf,
      solidNormBuf: solidNormBuf,
      wirePosBuf: wirePosBuf,
      lineBuf: lineBuf
    };
  }

  function ensureOffscreenGL(canvas, targetW, targetH, createCanvasFn) {
    var glCanvas = canvas.__xu_gl_canvas;
    if (!glCanvas) {
      if (typeof createCanvasFn !== 'function') return null;
      glCanvas = createCanvasFn();
      if (!glCanvas || typeof glCanvas.getContext !== 'function') return null;
      canvas.__xu_gl_canvas = glCanvas;
    }
    if (!glCanvas.__xu_gl_listeners_attached && typeof glCanvas.addEventListener === 'function') {
      glCanvas.__xu_gl_listeners_attached = true;
      glCanvas.addEventListener('webglcontextlost', function (e) {
        if (e && typeof e.preventDefault === 'function') e.preventDefault();
        if (canvas.__xu_gl_state) canvas.__xu_gl_state.lost = true;
      });
      glCanvas.addEventListener('webglcontextrestored', function () {
        if (canvas.__xu_gl_state) {
          canvas.__xu_gl_state.lost = false;
          canvas.__xu_gl_state.initialized = false;
        }
      });
    }
    if (glCanvas.width !== targetW) glCanvas.width = targetW;
    if (glCanvas.height !== targetH) glCanvas.height = targetH;

    var state = canvas.__xu_gl_state;
    if (state && state.lost) return null;

    var gl = state && state.gl;
    if (!gl) {
      var ctxOpts = {alpha: false, antialias: true, depth: true, preserveDrawingBuffer: true};
      try { gl = glCanvas.getContext('webgl', ctxOpts) || glCanvas.getContext('experimental-webgl', ctxOpts); }
      catch (_) { gl = null; }
      if (!gl) return null;
      state = {gl: gl, lost: false, initialized: false};
      canvas.__xu_gl_state = state;
    }
    if (typeof gl.isContextLost === 'function' && gl.isContextLost()) {
      state.lost = true;
      return null;
    }
    if (!state.initialized) {
      var inited = initGLState(gl);
      if (!inited) return null;
      inited.gl = gl;
      canvas.__xu_gl_state = inited;
      state = inited;
    }
    return {glCanvas: glCanvas, state: state};
  }

  function renderWebGLPass(gl, state, scene, targetW, targetH) {
    var aspect = scene.width / scene.height;
    var cam = computeCamera(scene.camera, aspect);
    var lightDir = normalize3(scene.light.lx, scene.light.ly, scene.light.lz);
    var bg = scene.bgColor;

    gl.viewport(0, 0, targetW, targetH);
    gl.clearColor(bg.r, bg.g, bg.b, bg.a);
    gl.clearDepth(1.0);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    gl.useProgram(state.program);
    gl.uniform3f(state.uniforms.lightDir, lightDir[0], lightDir[1], lightDir[2]);
    gl.uniform1f(state.uniforms.ambient, scene.light.ambient);
    gl.uniform1f(state.uniforms.diffuse, scene.light.diffuse);

    var posLoc = state.attribs.position;
    var normLoc = state.attribs.normal;
    if (posLoc >= 0) gl.enableVertexAttribArray(posLoc);

    // Draw unlit lines: grids + axes.
    if (scene.grids.length || scene.axes.length) {
      if (normLoc >= 0) {
        gl.disableVertexAttribArray(normLoc);
        gl.vertexAttrib3f(normLoc, 0, 1, 0);
      }
      gl.uniform1f(state.uniforms.lit, 0.0);
      gl.uniformMatrix4fv(state.uniforms.mvp, false, cam.vp);
      gl.uniformMatrix3fv(state.uniforms.normalMat, false, IDENTITY_MAT3);
      gl.bindBuffer(gl.ARRAY_BUFFER, state.lineBuf);
      if (posLoc >= 0) gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);

      for (var gi = 0; gi < scene.grids.length; gi++) {
        var g = scene.grids[gi];
        var gridData = buildGridVertices(g);
        gl.bufferData(gl.ARRAY_BUFFER, gridData, gl.DYNAMIC_DRAW);
        gl.uniform4f(state.uniforms.color, g.color.r, g.color.g, g.color.b, g.color.a);
        gl.drawArrays(gl.LINES, 0, gridData.length / 3);
      }

      for (var ai = 0; ai < scene.axes.length; ai++) {
        var len = scene.axes[ai].length;
        var axisDirs = [[len, 0, 0], [0, len, 0], [0, 0, len]];
        for (var k = 0; k < 3; k++) {
          var ac = AXIS_COLORS[k];
          var d = axisDirs[k];
          var seg = new Float32Array([0, 0, 0, d[0], d[1], d[2]]);
          gl.bufferData(gl.ARRAY_BUFFER, seg, gl.DYNAMIC_DRAW);
          gl.uniform4f(state.uniforms.color, ac.r, ac.g, ac.b, ac.a);
          gl.drawArrays(gl.LINES, 0, 2);
        }
      }
    }

    // Draw cubes (solid lit or wireframe unlit).
    for (var ci = 0; ci < scene.cubes.length; ci++) {
      var cube = scene.cubes[ci];
      var mats = computeCubeMatrices(cube);
      var mvp = mat4Multiply(cam.vp, mats.modelMat);
      gl.uniformMatrix4fv(state.uniforms.mvp, false, mvp);
      gl.uniformMatrix3fv(state.uniforms.normalMat, false, mats.normalMat);
      gl.uniform4f(state.uniforms.color, cube.color.r, cube.color.g, cube.color.b, cube.color.a);

      if (cube.wireOnly) {
        if (normLoc >= 0) {
          gl.disableVertexAttribArray(normLoc);
          gl.vertexAttrib3f(normLoc, 0, 1, 0);
        }
        gl.uniform1f(state.uniforms.lit, 0.0);
        gl.bindBuffer(gl.ARRAY_BUFFER, state.wirePosBuf);
        if (posLoc >= 0) gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.LINES, 0, 24);
      } else {
        gl.uniform1f(state.uniforms.lit, 1.0);
        gl.bindBuffer(gl.ARRAY_BUFFER, state.solidPosBuf);
        if (posLoc >= 0) gl.vertexAttribPointer(posLoc, 3, gl.FLOAT, false, 0, 0);
        if (normLoc >= 0) {
          gl.enableVertexAttribArray(normLoc);
          gl.bindBuffer(gl.ARRAY_BUFFER, state.solidNormBuf);
          gl.vertexAttribPointer(normLoc, 3, gl.FLOAT, false, 0, 0);
        }
        gl.drawArrays(gl.TRIANGLES, 0, 36);
      }
    }
  }

  function transformVec4(m, x, y, z) {
    return [
      m[0] * x + m[4] * y + m[8]  * z + m[12],
      m[1] * x + m[5] * y + m[9]  * z + m[13],
      m[2] * x + m[6] * y + m[10] * z + m[14],
      m[3] * x + m[7] * y + m[11] * z + m[15]
    ];
  }

  function transformPoint3(m, x, y, z) {
    return [
      m[0] * x + m[4] * y + m[8]  * z + m[12],
      m[1] * x + m[5] * y + m[9]  * z + m[13],
      m[2] * x + m[6] * y + m[10] * z + m[14]
    ];
  }

  function projectLine2D(vp, view, ax, ay, az, bx, by, bz, w, h) {
    var ca = transformVec4(vp, ax, ay, az);
    var cb = transformVec4(vp, bx, by, bz);
    var da = ca[2] + ca[3];
    var db = cb[2] + cb[3];
    if (da < 0 && db < 0) return null;
    if (da < 0 || db < 0) {
      var denom = da - db;
      if (Math.abs(denom) < 1e-8) return null;
      var t = da / denom;
      var ix = ca[0] + (cb[0] - ca[0]) * t;
      var iy = ca[1] + (cb[1] - ca[1]) * t;
      var iz = ca[2] + (cb[2] - ca[2]) * t;
      var iw = ca[3] + (cb[3] - ca[3]) * t;
      if (da < 0) ca = [ix, iy, iz, iw];
      else cb = [ix, iy, iz, iw];
    }
    if (ca[3] <= 1e-5 || cb[3] <= 1e-5) return null;
    var va = transformPoint3(view, ax, ay, az);
    var vb = transformPoint3(view, bx, by, bz);
    return {
      x1: (ca[0] / ca[3] * 0.5 + 0.5) * w,
      y1: (0.5 - ca[1] / ca[3] * 0.5) * h,
      x2: (cb[0] / cb[3] * 0.5 + 0.5) * w,
      y2: (0.5 - cb[1] / cb[3] * 0.5) * h,
      depth: (va[2] + vb[2]) * 0.5
    };
  }

  function renderFallback2D(ctx, scene, ratio) {
    var w = scene.width;
    var h = scene.height;
    var cam = computeCamera(scene.camera, w / h);
    var lightDir = normalize3(scene.light.lx, scene.light.ly, scene.light.lz);
    var items = [];

    for (var gi = 0; gi < scene.grids.length; gi++) {
      var grid = scene.grids[gi];
      var gData = buildGridVertices(grid);
      for (var k = 0; k < gData.length; k += 6) {
        var glLine = projectLine2D(cam.vp, cam.view, gData[k], gData[k + 1], gData[k + 2], gData[k + 3], gData[k + 4], gData[k + 5], w, h);
        if (glLine) {
          glLine.kind = 'line';
          glLine.color = grid.color.hex;
          glLine.width = 1;
          items.push(glLine);
        }
      }
    }

    for (var ai = 0; ai < scene.axes.length; ai++) {
      var len = scene.axes[ai].length;
      var dirs = [[len, 0, 0], [0, len, 0], [0, 0, len]];
      for (var d = 0; d < 3; d++) {
        var axLine = projectLine2D(cam.vp, cam.view, 0, 0, 0, dirs[d][0], dirs[d][1], dirs[d][2], w, h);
        if (axLine) {
          axLine.kind = 'line';
          axLine.color = AXIS_COLORS[d].hex;
          axLine.width = 1.75;
          items.push(axLine);
        }
      }
    }

    for (var ci = 0; ci < scene.cubes.length; ci++) {
      var cube = scene.cubes[ci];
      var mats = computeCubeMatrices(cube);
      var worldVerts = new Array(8);
      for (var vi = 0; vi < 8; vi++) {
        var lv = CUBE_VERTS[vi];
        worldVerts[vi] = transformPoint3(mats.modelMat, lv[0], lv[1], lv[2]);
      }
      if (cube.wireOnly) {
        for (var ei = 0; ei < CUBE_EDGES.length; ei++) {
          var a = worldVerts[CUBE_EDGES[ei][0]];
          var b = worldVerts[CUBE_EDGES[ei][1]];
          var wLine = projectLine2D(cam.vp, cam.view, a[0], a[1], a[2], b[0], b[1], b[2], w, h);
          if (wLine) {
            wLine.kind = 'line';
            wLine.color = cube.color.hex;
            wLine.width = 1.25;
            items.push(wLine);
          }
        }
      } else {
        var nm = mats.normalMat;
        for (var fi = 0; fi < CUBE_FACES.length; fi++) {
          var face = CUBE_FACES[fi];
          var ln = face.normal;
          var wn = [
            nm[0] * ln[0] + nm[3] * ln[1] + nm[6] * ln[2],
            nm[1] * ln[0] + nm[4] * ln[1] + nm[7] * ln[2],
            nm[2] * ln[0] + nm[5] * ln[1] + nm[8] * ln[2]
          ];
          var idx = face.indices;
          var p0 = worldVerts[idx[0]], p1 = worldVerts[idx[1]], p2 = worldVerts[idx[2]], p3 = worldVerts[idx[3]];
          var fcx = (p0[0] + p1[0] + p2[0] + p3[0]) * 0.25;
          var fcy = (p0[1] + p1[1] + p2[1] + p3[1]) * 0.25;
          var fcz = (p0[2] + p1[2] + p2[2] + p3[2]) * 0.25;
          var toEyeX = cam.eye[0] - fcx;
          var toEyeY = cam.eye[1] - fcy;
          var toEyeZ = cam.eye[2] - fcz;
          if (wn[0] * toEyeX + wn[1] * toEyeY + wn[2] * toEyeZ <= 0) continue;

          var pts = new Array(4);
          var validFace = true;
          var depthSum = 0;
          for (var qi = 0; qi < 4; qi++) {
            var wp = worldVerts[idx[qi]];
            var clip = transformVec4(cam.vp, wp[0], wp[1], wp[2]);
            if (clip[3] <= 1e-5 || clip[2] < -clip[3]) {
              validFace = false;
              break;
            }
            var vpPt = transformPoint3(cam.view, wp[0], wp[1], wp[2]);
            depthSum += vpPt[2];
            pts[qi] = [
              (clip[0] / clip[3] * 0.5 + 0.5) * w,
              (0.5 - clip[1] / clip[3] * 0.5) * h
            ];
          }
          if (!validFace) continue;

          var ndotl = Math.max(0, wn[0] * lightDir[0] + wn[1] * lightDir[1] + wn[2] * lightDir[2]);
          var factor = Math.min(1.5, Math.max(0, scene.light.ambient + scene.light.diffuse * ndotl));
          var cr = Math.min(255, Math.round(cube.color.r * 255 * factor));
          var cg = Math.min(255, Math.round(cube.color.g * 255 * factor));
          var cb = Math.min(255, Math.round(cube.color.b * 255 * factor));
          var fill = cube.color.a < 1
            ? ('rgba(' + cr + ',' + cg + ',' + cb + ',' + cube.color.a.toFixed(3) + ')')
            : ('rgb(' + cr + ',' + cg + ',' + cb + ')');
          items.push({kind: 'poly', pts: pts, color: fill, depth: depthSum * 0.25});
        }
      }
    }

    items.sort(function (a, b) { return a.depth - b.depth; });

    ctx.save();
    if (typeof ctx.setTransform === 'function') ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.fillStyle = scene.bgColor.hex;
    ctx.fillRect(0, 0, w, h);

    for (var ii = 0; ii < items.length; ii++) {
      var item = items[ii];
      ctx.beginPath();
      if (item.kind === 'line') {
        ctx.moveTo(item.x1, item.y1);
        ctx.lineTo(item.x2, item.y2);
        ctx.strokeStyle = item.color;
        ctx.lineWidth = item.width;
        ctx.stroke();
      } else {
        ctx.moveTo(item.pts[0][0], item.pts[0][1]);
        ctx.lineTo(item.pts[1][0], item.pts[1][1]);
        ctx.lineTo(item.pts[2][0], item.pts[2][1]);
        ctx.lineTo(item.pts[3][0], item.pts[3][1]);
        ctx.closePath();
        ctx.fillStyle = item.color;
        ctx.fill();
        ctx.strokeStyle = item.color;
        ctx.lineWidth = 0.75;
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  function drawHud(ctx, scene, ratio, fontStack) {
    if (!scene.huds.length) return;
    ctx.save();
    if (typeof ctx.setTransform === 'function') ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.font = '13px ' + (fontStack || FONT_STACK);
    ctx.textBaseline = 'top';
    for (var i = 0; i < scene.huds.length; i++) {
      var hud = scene.huds[i];
      if (!hud.text) continue;
      ctx.fillStyle = hud.color.hex;
      ctx.fillText(hud.text, hud.x, hud.y);
    }
    ctx.restore();
  }

  function render(canvas, commands, options) {
    if (!canvas || typeof canvas.getContext !== 'function') return false;
    var scene = parseWebGLCommands(commands);
    if (!scene || !scene.valid || (scene.hasBegin && !scene.complete)) return false;

    var opts = options || {};
    var ratio = Number(opts.devicePixelRatio || canvas.ownerDocument?.defaultView?.devicePixelRatio) || 1;
    ratio = Math.max(1, Math.min(3, ratio));
    var targetW = Math.round(scene.width * ratio);
    var targetH = Math.round(scene.height * ratio);

    if (canvas.width !== targetW) canvas.width = targetW;
    if (canvas.height !== targetH) canvas.height = targetH;

    var ctx = canvas.getContext('2d');
    if (!ctx) throw Error('Canvas 2D is unavailable');

    var createCanvasFn = typeof opts.createCanvas === 'function'
      ? opts.createCanvas
      : (canvas.ownerDocument && typeof canvas.ownerDocument.createElement === 'function'
          ? function () { return canvas.ownerDocument.createElement('canvas'); }
          : (typeof document !== 'undefined' && typeof document.createElement === 'function'
              ? function () { return document.createElement('canvas'); }
              : null));

    var offscreen = opts.forceFallback ? null : ensureOffscreenGL(canvas, targetW, targetH, createCanvasFn);
    if (offscreen) {
      renderWebGLPass(offscreen.state.gl, offscreen.state, scene, targetW, targetH);
      if (typeof ctx.setTransform === 'function') ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
      ctx.drawImage(offscreen.glCanvas, 0, 0, canvas.width, canvas.height);
    } else {
      renderFallback2D(ctx, scene, ratio);
    }

    drawHud(ctx, scene, ratio, opts.fontStack);
    return true;
  }

  function stop(canvas) {
    if (!canvas) return;
    canvas.__xu_gl_active = false;
  }

  var XuPlayWebGL = {
    isWebGLCommand: isWebGLCommand,
    parseWebGLCommands: parseWebGLCommands,
    render: render,
    stop: stop,
    fontStack: FONT_STACK
  };

  root.XuPlayWebGL = XuPlayWebGL;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      XuPlayWebGL: XuPlayWebGL,
      isWebGLCommand: isWebGLCommand,
      parseWebGLCommands: parseWebGLCommands,
      render: render,
      stop: stop
    };
  }
})(typeof window === 'undefined' ? globalThis : window);
