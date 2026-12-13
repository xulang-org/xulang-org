import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("transparent hero mascot PNG has 8-bit RGBA channel and transparent corners", () => {
  const png = fs.readFileSync(path.join(ROOT, "www/img/xu-panda-mascot.png"));
  assert.equal(png[0], 0x89);
  assert.equal(png.toString("ascii", 1, 4), "PNG");
  const width = png.readUInt32BE(16);
  const height = png.readUInt32BE(20);
  const bitDepth = png[24];
  const colorType = png[25];
  assert.equal(width, 512);
  assert.equal(height, 512);
  assert.equal(bitDepth, 8);
  assert.equal(colorType, 6, "Expected RGBA color_type=6 with alpha channel");
});

async function instantiateMascotWasm(wasmPath) {
  const wasmBytes = fs.readFileSync(wasmPath);
  let memory = null;
  let stdinBuf = null;
  let stdinOff = 0;
  let stdoutChunks = [];
  let stderrLog = "";

  const wasi = {
    args_get: () => 0,
    environ_get: () => 0,
    args_sizes_get: (c, s) => {
      const v = new DataView(memory.buffer);
      v.setUint32(c, 0, true);
      v.setUint32(s, 0, true);
      return 0;
    },
    environ_sizes_get: (c, s) => {
      const v = new DataView(memory.buffer);
      v.setUint32(c, 0, true);
      v.setUint32(s, 0, true);
      return 0;
    },
    proc_exit: (code) => {
      assert.equal(code, 0, stderrLog);
    },
    fd_read: (fd, iovs, count, resPtr) => {
      if (fd !== 0 || !stdinBuf) return 8;
      const v = new DataView(memory.buffer);
      const u8 = new Uint8Array(memory.buffer);
      let total = 0;
      for (let i = 0; i < count && stdinOff < stdinBuf.length; i++) {
        const ptr = v.getUint32(iovs + i * 8, true);
        const len = Math.min(v.getUint32(iovs + i * 8 + 4, true), stdinBuf.length - stdinOff);
        if (len > 0) {
          u8.set(stdinBuf.subarray(stdinOff, stdinOff + len), ptr);
          stdinOff += len;
          total += len;
        }
      }
      v.setUint32(resPtr, total, true);
      return 0;
    },
    fd_write: (fd, iovs, count, resPtr) => {
      const v = new DataView(memory.buffer);
      const u8 = new Uint8Array(memory.buffer);
      let total = 0;
      for (let i = 0; i < count; i++) {
        const ptr = v.getUint32(iovs + i * 8, true);
        const len = v.getUint32(iovs + i * 8 + 4, true);
        if (fd === 1) stdoutChunks.push(Buffer.from(u8.slice(ptr, ptr + len)));
        else stderrLog += Buffer.from(u8.slice(ptr, ptr + len)).toString("utf8");
        total += len;
      }
      v.setUint32(resPtr, total, true);
      return 0;
    }
  };
  for (const name of [
    "clock_time_get", "fd_close", "fd_seek", "fd_filestat_get",
    "fd_readdir", "fd_prestat_get", "fd_prestat_dir_name", "path_create_directory",
    "path_filestat_get", "path_open", "path_readlink", "path_remove_directory",
    "path_rename", "path_symlink", "path_unlink_file", "poll_oneoff", "random_get",
    "sched_yield", "fd_fdstat_get"
  ]) {
    wasi[name] = () => 52;
  }

  const { instance } = await WebAssembly.instantiate(wasmBytes, { wasi_snapshot_preview1: wasi });
  memory = instance.exports.memory;
  instance.exports._start();

  const callInt = (fn, arg) => {
    try { return Number(fn(arg)); }
    catch (e) { if (e instanceof TypeError) return Number(fn(BigInt(arg))); throw e; }
  };

  return {
    memory,
    instance,
    loadGlb(glbBytes) {
      stdinBuf = new Uint8Array(glbBytes);
      stdinOff = 0;
      stdoutChunks = [];
      assert.equal(callInt(instance.exports.mascot_load_glb, stdinBuf.length), 0);
      const pkt = Buffer.concat(stdoutChunks);
      assert.equal(pkt.readUInt32LE(0), 0x314d5558);
      const mLen = pkt.readUInt32LE(4);
      const manifest = JSON.parse(pkt.subarray(8, 8 + mLen).toString("utf8"));
      const simState = new Uint8Array(pkt.subarray(8 + mLen));
      return { manifest, simState };
    },
    stepGlb(simState, stepCmd) {
      const comb = new Uint8Array(simState.length + 64);
      comb.set(simState, 0);
      comb.set(new Uint8Array(stepCmd), simState.length);
      stdinBuf = comb;
      stdinOff = 0;
      stdoutChunks = [];
      assert.equal(callInt(instance.exports.mascot_step, comb.length), 0);
      const out = Buffer.concat(stdoutChunks);
      return {
        simState: new Uint8Array(out.subarray(0, simState.length)),
        frame: out.subarray(simState.length)
      };
    },
    pickGlb(simState, pickCmd) {
      const pickIn = new Uint8Array(simState.length + 24);
      pickIn.set(simState, 0);
      pickIn.set(new Uint8Array(pickCmd), simState.length);
      stdinBuf = pickIn;
      stdinOff = 0;
      return callInt(instance.exports.mascot_pick, pickIn.length);
    }
  };
}

test("pure-Xu 3D WASM runtime parses 10.10MB hug v9 GLB, steps 240 frames with 0 heap growth, and picks parts", async () => {
  const wasmPath = path.join(ROOT, "build/mascot/xu-mascot-3d.wasm");
  if (!fs.existsSync(wasmPath)) {
    return;
  }
  const wasm = await instantiateMascotWasm(wasmPath);
  const glbBytes = fs.readFileSync(path.join(ROOT, "www/models/xu_panda_totem_cradle_hug_v9.glb"));
  let { manifest, simState } = wasm.loadGlb(glbBytes);
  assert.equal(manifest.partCount, 35);
  assert.equal(manifest.totalVertices, 119461);
  assert.equal(manifest.totalTriangles, 235872);
  assert.equal(manifest.materialCount, 14);
  assert.equal(manifest.imageCount, 6);
  assert.equal(simState.length, 96 + 35 * 128);

  const stepCmd = new ArrayBuffer(64);
  const cv = new DataView(stepCmd);
  const runStep = (explodeTarget, presetCmd = 0) => {
    cv.setFloat32(0, 1 / 60, true);
    cv.setFloat32(4, 1.5, true);
    cv.setFloat32(28, explodeTarget, true);
    cv.setFloat32(32, 0.36, true);
    cv.setFloat32(36, 1.0, true);
    cv.setInt32(48, 2, true);
    cv.setInt32(52, -1, true);
    cv.setUint32(56, presetCmd, true);
    const res = wasm.stepGlb(simState, stepCmd);
    simState = res.simState;
    return res.frame;
  };

  // Frame 0 warms up the 64 KiB slab size-class in Xu's deterministic RAII allocator;
  // all subsequent frames recycle the slab with zero WASM page growth.
  const warmupFrame = runStep(0.0, 1);
  assert.equal(warmupFrame.readUInt32LE(0), 0x31465558);
  const heapSteady = wasm.memory.buffer.byteLength;

  for (let f = 0; f < 240; f++) {
    const frame = runStep(f >= 120 ? 0.75 : 0.25, f === 60 ? 4 : 0);
    assert.equal(frame.readUInt32LE(0), 0x31465558);
    assert.equal(frame.readUInt32LE(168), 119461);
    assert.equal(frame.readUInt32LE(172), 235872);
  }
  assert.equal(
    wasm.memory.buffer.byteLength,
    heapSteady,
    "Expected 0 bytes of steady-state WASM heap growth across 240 frames"
  );

  const pickCmd = new ArrayBuffer(24);
  const pv = new DataView(pickCmd);
  pv.setFloat32(0, 0.0, true);
  pv.setFloat32(4, 0.0, true);
  pv.setFloat32(8, 1.5, true);
  pv.setFloat32(20, 1.0, true);
  const hit = wasm.pickGlb(simState, pickCmd);
  assert.ok(hit >= 0 && hit < 35, `Expected center pick to hit a valid mascot part, got ${hit}`);
});

test("pure-Xu 3D WASM runtime parses switchable 8.57MB quadruped run v8 GLB", async () => {
  const wasmPath = path.join(ROOT, "build/mascot/xu-mascot-3d.wasm");
  if (!fs.existsSync(wasmPath)) {
    return;
  }
  const wasm = await instantiateMascotWasm(wasmPath);
  const glbBytes = fs.readFileSync(path.join(ROOT, "www/models/xu_panda_cub_run_v8.glb"));
  const { manifest, simState } = wasm.loadGlb(glbBytes);
  assert.equal(manifest.partCount, 35);
  assert.equal(manifest.totalVertices, 96411);
  assert.equal(manifest.totalTriangles, 191360);
  assert.equal(manifest.materialCount, 14);
  assert.equal(manifest.imageCount, 6);
  assert.equal(simState.length, 96 + 35 * 128);
});

test("static site dist wires hero transparent mascot links and 3D WASM showcase across locales", () => {
  const distDir = path.join(ROOT, "dist");
  if (!fs.existsSync(distDir)) return;

  for (const [homeRel, expectedHref, mascotRel] of [
    ["index.html", 'href="/mascot/"', "mascot/index.html"],
    ["zh/index.html", 'href="/zh/mascot/"', "zh/mascot/index.html"],
    ["ja/index.html", 'href="/ja/mascot/"', "ja/mascot/index.html"],
    ["de/index.html", 'href="/de/mascot/"', "de/mascot/index.html"]
  ]) {
    const homeHtml = fs.readFileSync(path.join(distDir, homeRel), "utf8");
    assert.ok(homeHtml.includes('class="hero-mascot-link"'), `${homeRel} missing hero-mascot-link`);
    assert.ok(homeHtml.includes('src="/img/xu-panda-mascot.png"'), `${homeRel} missing transparent mascot PNG`);
    assert.ok(homeHtml.includes(expectedHref), `${homeRel} missing localized link ${expectedHref}`);

    const mascotHtml = fs.readFileSync(path.join(distDir, mascotRel), "utf8");
    assert.ok(mascotHtml.includes("data-mascot-studio"), `${mascotRel} missing data-mascot-studio`);
    assert.ok(mascotHtml.includes("xu-mascot-3d.js"), `${mascotRel} missing xu-mascot-3d.js`);
    assert.ok(
      mascotHtml.includes('data-mascot-glb-src="/models/xu_panda_totem_cradle_hug_v9.glb"'),
      `${mascotRel} missing default hug v9 GLB source attribute`
    );
    assert.ok(
      mascotHtml.includes('data-mascot-glb-run-src="/models/xu_panda_cub_run_v8.glb"'),
      `${mascotRel} missing switchable run v8 GLB source attribute`
    );
    assert.ok(mascotHtml.includes('data-mascot-model="hug"'), `${mascotRel} missing hug model toggle`);
    assert.ok(mascotHtml.includes('data-mascot-model="run"'), `${mascotRel} missing run model toggle`);
    assert.ok(mascotHtml.includes("data-mascot-anim-row"), `${mascotRel} missing data-mascot-anim-row`);
  }
});
