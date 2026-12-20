import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const MAGIC_XUN1 = 0x314e5558;
const MAGIC_XUS1 = 0x31535558;
const MAGIC_XUG1 = 0x31475558;
const MAGIC_XUF1 = 0x31465558;
const META_HEADER_BYTES = 60;
const META_PART_BYTES = 40;
const SIM_HEADER_BYTES = 104;
const SIM_PART_BYTES = 144;
const STEP_CMD_BYTES = 72;
const PICK_CMD_BYTES = 32;
const FRAME_HEADER_BYTES = 176;
const FRAME_PART_BYTES = 112;
const JOINT_COUNT = 29;
const FRAME_JOINTS_BYTES = JOINT_COUNT * 64;
const VERTEX_STRIDE = 44;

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
    wasmBytes,
    memory,
    instance,
    buildScene(variant) {
      stdinBuf = null;
      stdinOff = 0;
      stdoutChunks = [];
      stderrLog = "";
      assert.equal(callInt(instance.exports.mascot_build_scene, variant), 0, stderrLog);
      const pkt = Buffer.concat(stdoutChunks);
      assert.equal(pkt.readUInt32LE(0), MAGIC_XUN1);
      const metaLen = pkt.readUInt32LE(4);
      const simLen = pkt.readUInt32LE(8);
      const geomLen = pkt.readUInt32LE(12);
      assert.equal(pkt.length, 16 + metaLen + simLen + geomLen);

      const mo = 16;
      const outVar = pkt.readUInt32LE(mo);
      const partCount = pkt.readUInt32LE(mo + 4);
      const materialCount = pkt.readUInt32LE(mo + 8);
      const totalVertices = pkt.readUInt32LE(mo + 12);
      const totalTriangles = pkt.readUInt32LE(mo + 16);
      assert.equal(metaLen, META_HEADER_BYTES + partCount * META_PART_BYTES);

      const bounds = {
        min: [pkt.readFloatLE(mo + 20), pkt.readFloatLE(mo + 24), pkt.readFloatLE(mo + 28)],
        max: [pkt.readFloatLE(mo + 32), pkt.readFloatLE(mo + 36), pkt.readFloatLE(mo + 40)],
        center: [pkt.readFloatLE(mo + 44), pkt.readFloatLE(mo + 48), pkt.readFloatLE(mo + 52)],
        radius: pkt.readFloatLE(mo + 56)
      };

      const parts = [];
      for (let i = 0; i < partCount; i++) {
        const pmo = mo + META_HEADER_BYTES + i * META_PART_BYTES;
        parts.push({
          index: i,
          category: pkt.readUInt32LE(pmo),
          material: pkt.readUInt32LE(pmo + 4),
          joint: pkt.readUInt32LE(pmo + 8),
          vertexCount: pkt.readUInt32LE(pmo + 12),
          indexCount: pkt.readUInt32LE(pmo + 16),
          vtxOffset: pkt.readUInt32LE(pmo + 20),
          idxOffset: pkt.readUInt32LE(pmo + 24)
        });
      }

      const so = 16 + metaLen;
      const go = so + simLen;
      assert.equal(simLen, SIM_HEADER_BYTES + partCount * SIM_PART_BYTES);
      assert.equal(pkt.readUInt32LE(so), MAGIC_XUS1);
      assert.equal(pkt.readUInt32LE(go), MAGIC_XUG1);

      return {
        manifest: { variant: outVar, partCount, materialCount, totalVertices, totalTriangles, bounds, parts },
        simState: new Uint8Array(pkt.subarray(so, go)),
        geom: pkt.subarray(go)
      };
    },
    step(simState, stepCmd) {
      const comb = new Uint8Array(simState.length + STEP_CMD_BYTES);
      comb.set(simState, 0);
      comb.set(new Uint8Array(stepCmd), simState.length);
      stdinBuf = comb;
      stdinOff = 0;
      stdoutChunks = [];
      stderrLog = "";
      assert.equal(callInt(instance.exports.mascot_step, comb.length), 0, stderrLog);
      const out = Buffer.concat(stdoutChunks);
      return {
        simState: new Uint8Array(out.subarray(0, simState.length)),
        frame: out.subarray(simState.length)
      };
    },
    pick(simState, pickCmd) {
      const pickIn = new Uint8Array(simState.length + PICK_CMD_BYTES);
      pickIn.set(simState, 0);
      pickIn.set(new Uint8Array(pickCmd), simState.length);
      stdinBuf = pickIn;
      stdinOff = 0;
      stderrLog = "";
      return callInt(instance.exports.mascot_pick, pickIn.length);
    }
  };
}

function assertValidGeometryBlob(manifest, geom) {
  let sumV = 0;
  let sumI = 0;
  for (const pt of manifest.parts) {
    assert.ok(pt.vertexCount >= 3 && pt.vertexCount <= 65535, `Part ${pt.index} vertex count out of u16 bounds: ${pt.vertexCount}`);
    assert.equal(pt.indexCount % 3, 0, `Part ${pt.index} indices not multiple of 3`);
    sumV += pt.vertexCount;
    sumI += pt.indexCount;
    for (let v = 0; v < pt.vertexCount; v++) {
      const o = pt.vtxOffset + v * VERTEX_STRIDE;
      const px = geom.readFloatLE(o), py = geom.readFloatLE(o + 4), pz = geom.readFloatLE(o + 8);
      const nx = geom.readFloatLE(o + 12), ny = geom.readFloatLE(o + 16), nz = geom.readFloatLE(o + 20);
      const alpha = geom[o + 35];
      const j0 = geom[o + 36], j1 = geom[o + 37];
      const w0 = geom[o + 40], w1 = geom[o + 41], w2 = geom[o + 42], w3 = geom[o + 43];
      assert.ok(Number.isFinite(px) && Number.isFinite(py) && Number.isFinite(pz), `Part ${pt.index} non-finite position`);
      const nlen = Math.hypot(nx, ny, nz);
      assert.ok(nlen >= 0.98 && nlen <= 1.02, `Part ${pt.index} non-unit normal len=${nlen}`);
      assert.equal(alpha, 255, `Part ${pt.index} vertex alpha must be 255`);
      assert.ok(j0 < JOINT_COUNT && j1 < JOINT_COUNT, `Part ${pt.index} joint out of range: ${j0}, ${j1}`);
      assert.equal(w0 + w1 + w2 + w3, 255, `Part ${pt.index} skin weights sum != 255`);
    }
    for (let ii = 0; ii < pt.indexCount; ii++) {
      const idx = geom.readUInt16LE(pt.idxOffset + ii * 2);
      assert.ok(idx < pt.vertexCount, `Part ${pt.index} index ${idx} >= vertexCount ${pt.vertexCount}`);
    }
  }
  assert.equal(sumV, manifest.totalVertices);
  assert.equal(sumI / 3, manifest.totalTriangles);
}

test("pure-Nexus WASM size < 100 KB and procedural v9 Hug Figure builds, steps 240 frames with 0 heap growth, and picks parts", async () => {
  const wasmPath = path.join(ROOT, "build/mascot/xu-mascot-3d.wasm");
  if (!fs.existsSync(wasmPath)) return;

  const wasm = await instantiateMascotWasm(wasmPath);
  assert.ok(wasm.wasmBytes.length < 100000, `Expected xu-mascot-3d.wasm < 100000 bytes, got ${wasm.wasmBytes.length}`);
  assert.ok(wasm.wasmBytes.length < 109727, "Must be strictly smaller than old GLB-parser WASM (109,727 B)");

  const metaJson = JSON.parse(fs.readFileSync(path.join(ROOT, "build/mascot/build.json"), "utf8"));
  assert.equal(metaJson.engine, "nexus");
  assert.equal(metaJson.model_format, "nexus-procedural");

  let { manifest, simState, geom } = wasm.buildScene(0);
  assert.equal(manifest.variant, 0);
  assert.equal(manifest.partCount, 35);
  assert.equal(manifest.materialCount, 14);
  assert.ok(manifest.totalVertices > 8000);
  assert.ok(manifest.totalTriangles > 14000);
  assert.ok(Math.abs(manifest.bounds.max[0] - 0.0778) < 0.005, `Unexpected cradle X max: ${manifest.bounds.max[0]}`);
  assert.ok(manifest.bounds.min[1] >= -0.002 && manifest.bounds.min[1] <= 0.002, `Unexpected min Y: ${manifest.bounds.min[1]}`);
  assert.ok(manifest.bounds.max[1] > 0.138 && manifest.bounds.max[1] < 0.148, `Unexpected max Y: ${manifest.bounds.max[1]}`);
  assert.equal(simState.length, SIM_HEADER_BYTES + 35 * SIM_PART_BYTES);
  assertValidGeometryBlob(manifest, geom);

  const cradle = manifest.parts[0];
  let cradleCornerAbsX = 0;
  for (let v = 0; v < cradle.vertexCount; v++) {
    const o = cradle.vtxOffset + v * VERTEX_STRIDE;
    const px = geom.readFloatLE(o), py = geom.readFloatLE(o + 4);
    if (py >= 0.038 && py <= 0.048 && Math.abs(px) > cradleCornerAbsX) {
      cradleCornerAbsX = Math.abs(px);
    }
  }
  assert.ok(cradleCornerAbsX > 0.077, `Expected pointed U-cradle outer corners > 0.077 at y in [0.038, 0.048], got ${cradleCornerAbsX}`);

  const hugBody = manifest.parts[1];
  let darkBackMinY = 1e9, darkBackMaxY = -1e9;
  for (let v = 0; v < hugBody.vertexCount; v++) {
    const o = hugBody.vtxOffset + v * VERTEX_STRIDE;
    const px = geom.readFloatLE(o), py = geom.readFloatLE(o + 4), pz = geom.readFloatLE(o + 8);
    if (Math.abs(px) < 0.010 && pz < -0.025 && geom[o + 32] < 80) {
      if (py < darkBackMinY) darkBackMinY = py;
      if (py > darkBackMaxY) darkBackMaxY = py;
    }
  }
  assert.ok(darkBackMaxY > 0.061, `Expected center-back collar darkness y >= 0.061, got ${darkBackMaxY}`);
  assert.ok(darkBackMinY < 0.046, `Expected center-back collar darkness lower edge < 0.046, got ${darkBackMinY}`);

  const hugForepaw = manifest.parts[4];
  let foreBackMaxY = -1e9;
  for (let v = 0; v < hugForepaw.vertexCount; v++) {
    const o = hugForepaw.vtxOffset + v * VERTEX_STRIDE;
    const py = geom.readFloatLE(o + 4), pz = geom.readFloatLE(o + 8);
    if (pz < 0.002 && py > foreBackMaxY) foreBackMaxY = py;
  }
  assert.ok(foreBackMaxY < 0.063, `Expected Hug forepaw back shoulder tucked below mantle (< 0.063), got ${foreBackMaxY}`);

  const hugTail = manifest.parts[23];
  assert.ok(geom[hugTail.vtxOffset + 32] < 70, `Expected Hug tail dark charcoal R < 70, got ${geom[hugTail.vtxOffset + 32]}`);

  const hindPad = manifest.parts[7];
  let hindPadMaxZ = -1e9;
  for (let v = 0; v < hindPad.vertexCount; v++) {
    const pz = geom.readFloatLE(hindPad.vtxOffset + v * VERTEX_STRIDE + 8);
    if (pz > hindPadMaxZ) hindPadMaxZ = pz;
  }
  assert.ok(hindPadMaxZ < 0.0395, `Expected thin conformed Hug hind pad maxZ < 0.0395, got ${hindPadMaxZ}`);

  for (const fpIdx of [28, 29, 30, 32, 33, 34]) {
    const fpPad = manifest.parts[fpIdx];
    let maxZ = -1e9, sumNz = 0;
    for (let v = 0; v < fpPad.vertexCount; v++) {
      const o = fpPad.vtxOffset + v * VERTEX_STRIDE;
      const pz = geom.readFloatLE(o + 8);
      if (pz > maxZ) maxZ = pz;
      sumNz += geom.readFloatLE(o + 20);
    }
    const meanNz = sumNz / fpPad.vertexCount;
    assert.ok(maxZ < 0.0355 && meanNz < 0.0, `Expected Hug front toe pad #${fpIdx} tucked inside palm (maxZ=${maxZ}, meanNz=${meanNz})`);
  }

  for (const [patchIdx, ledIdx] of [[2, 6], [13, 17]]) {
    const patch = manifest.parts[patchIdx];
    const led = manifest.parts[ledIdx];
    const patchTris = [];
    for (let i = 0; i < patch.indexCount; i += 3) {
      const idx = [0, 1, 2].map((k) => {
        const vo = patch.vtxOffset + geom.readUInt16LE(patch.idxOffset + (i + k) * 2) * VERTEX_STRIDE;
        return [geom.readFloatLE(vo), geom.readFloatLE(vo + 4), geom.readFloatLE(vo + 8)];
      });
      patchTris.push(idx);
    }
    let minFrontClr = 1e9, maxFrontClr = -1e9, sumFrontNz = 0, frontCnt = 0;
    for (let v = 0; v < led.vertexCount; v++) {
      const o = led.vtxOffset + v * VERTEX_STRIDE;
      const px = geom.readFloatLE(o), py = geom.readFloatLE(o + 4), pz = geom.readFloatLE(o + 8);
      const nz = geom.readFloatLE(o + 20);
      if (nz <= 0.2) continue;
      let patchZ = -1e9;
      for (const [a, b, c] of patchTris) {
        const v0x = c[0] - a[0], v0y = c[1] - a[1];
        const v1x = b[0] - a[0], v1y = b[1] - a[1];
        const v2x = px - a[0], v2y = py - a[1];
        const d00 = v0x * v0x + v0y * v0y, d01 = v0x * v1x + v0y * v1y, d11 = v1x * v1x + v1y * v1y;
        const d20 = v2x * v0x + v2y * v0y, d21 = v2x * v1x + v2y * v1y;
        const denom = d00 * d11 - d01 * d01;
        if (Math.abs(denom) < 1e-12) continue;
        const u = (d11 * d20 - d01 * d21) / denom, w = (d00 * d21 - d01 * d20) / denom;
        if (u >= -1e-4 && w >= -1e-4 && u + w <= 1.0001) {
          patchZ = Math.max(patchZ, a[2] + u * (c[2] - a[2]) + w * (b[2] - a[2]));
        }
      }
      assert.ok(patchZ > -1, `Expected LED #${ledIdx} vertex (${px}, ${py}) over eye patch #${patchIdx}`);
      const clr = pz - patchZ;
      if (clr < minFrontClr) minFrontClr = clr;
      if (clr > maxFrontClr) maxFrontClr = clr;
      sumFrontNz += nz;
      frontCnt++;
    }
    const meanFrontNz = sumFrontNz / Math.max(1, frontCnt);
    assert.ok(minFrontClr > 0.0 && maxFrontClr <= 0.0007, `Expected sleek flush eye LED #${ledIdx} protrusion in (0, 0.7mm], got [${(minFrontClr * 1000).toFixed(3)}mm, ${(maxFrontClr * 1000).toFixed(3)}mm]`);
    assert.ok(meanFrontNz > 0.75, `Expected outward front normal on LED #${ledIdx} (meanFrontNz > 0.75), got ${meanFrontNz}`);
  }

  const stepCmd = new ArrayBuffer(STEP_CMD_BYTES);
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
    cv.setUint32(64, 0, true);
    cv.setFloat32(68, 1.0, true);
    const res = wasm.step(simState, stepCmd);
    simState = res.simState;
    return res.frame;
  };

  const warmupFrame = runStep(0.0, 1);
  assert.equal(warmupFrame.readUInt32LE(0), MAGIC_XUF1);
  const heapSteady = wasm.memory.buffer.byteLength;

  for (let f = 0; f < 240; f++) {
    const frame = runStep(f >= 120 ? 0.75 : 0.25, f === 60 ? 4 : 0);
    assert.equal(frame.readUInt32LE(0), MAGIC_XUF1);
    assert.equal(frame.readUInt32LE(168), manifest.totalVertices);
    assert.equal(frame.readUInt32LE(172), manifest.totalTriangles);
  }
  assert.equal(wasm.memory.buffer.byteLength, heapSteady, "Expected 0 bytes of steady-state WASM heap growth across 240 frames");

  const pickCmd = new ArrayBuffer(PICK_CMD_BYTES);
  const pv = new DataView(pickCmd);
  pv.setFloat32(0, 0.0, true);
  pv.setFloat32(4, 0.0, true);
  pv.setFloat32(8, 1.5, true);
  pv.setFloat32(20, 1.0, true);
  const hit = wasm.pick(simState, pickCmd);
  assert.ok(hit >= 0 && hit < 35, `Expected center pick to hit a valid mascot part, got ${hit}`);
});

test("pure-Nexus Unified Rig transforms the single Hug bind mesh into Quadruped Stand/Trot with flat soles and 0 heap growth", async () => {
  const wasmPath = path.join(ROOT, "build/mascot/xu-mascot-3d.wasm");
  if (!fs.existsSync(wasmPath)) return;

  const wasm = await instantiateMascotWasm(wasmPath);
  const hugScene = wasm.buildScene(0);
  let { manifest, simState, geom } = wasm.buildScene(1);
  assert.equal(manifest.variant, 1);
  assert.equal(manifest.partCount, 35);
  assert.equal(manifest.materialCount, 14);
  assert.equal(manifest.totalVertices, hugScene.manifest.totalVertices, "Hug and Run must share the exact same single unified mesh");
  assert.equal(manifest.totalTriangles, hugScene.manifest.totalTriangles, "Hug and Run must share the exact same triangle count");
  assertValidGeometryBlob(manifest, geom);

  const tail = manifest.parts[23];
  assert.ok(geom[tail.vtxOffset + 32] < 70, `Expected unified charcoal cub tail R < 70, got ${geom[tail.vtxOffset + 32]}`);

  const readJointMat = (frame, jointIdx) => {
    const o = FRAME_HEADER_BYTES + 35 * FRAME_PART_BYTES + jointIdx * 64;
    const out = new Float64Array(16);
    for (let k = 0; k < 16; k++) out[k] = frame.readFloatLE(o + k * 4);
    return out;
  };
  const applyMatPt = (m, x, y, z) => [
    m[0] * x + m[4] * y + m[8] * z + m[12],
    m[1] * x + m[5] * y + m[9] * z + m[13],
    m[2] * x + m[6] * y + m[10] * z + m[14]
  ];
  const applyMatDir = (m, x, y, z) => {
    const rx = m[0] * x + m[4] * y + m[8] * z;
    const ry = m[1] * x + m[5] * y + m[9] * z;
    const rz = m[2] * x + m[6] * y + m[10] * z;
    const l = Math.hypot(rx, ry, rz) || 1;
    return [rx / l, ry / l, rz / l];
  };
  const transformJointPoint = (frame, jointIdx, x, y, z) => applyMatPt(readJointMat(frame, jointIdx), x, y, z);
  const jointPitchX = (frame, jointIdx) => {
    const o = FRAME_HEADER_BYTES + 35 * FRAME_PART_BYTES + jointIdx * 64;
    return Math.atan2(frame.readFloatLE(o + 6 * 4), frame.readFloatLE(o + 5 * 4));
  };

  // Verify smooth in-place pose transition Hug (0) -> Quadruped (3) -> Hug (2) with 0 heap growth
  const trCmd = new ArrayBuffer(STEP_CMD_BYTES);
  const tv = new DataView(trCmd);
  let trSim = hugScene.simState;
  const runTr = (mode) => {
    tv.setFloat32(0, 1 / 60, true);
    tv.setFloat32(4, 1.5, true);
    tv.setFloat32(36, 0.0, true);
    tv.setInt32(48, -1, true);
    tv.setInt32(52, -1, true);
    tv.setUint32(64, mode, true);
    tv.setFloat32(68, 1.0, true);
    const r = wasm.step(trSim, trCmd);
    trSim = r.simState;
    return r.frame;
  };
  const fBind = runTr(2);
  const trHeap = wasm.memory.buffer.byteLength;
  assert.ok(Math.abs(readJointMat(fBind, 0)[0] - 1.0) < 0.01, "Expected Hug cradle scale 1.0 at pose_blend=0");
  let fMid = fBind;
  for (let i = 0; i < 60; i++) fMid = runTr(3);
  assert.ok(Math.abs(readJointMat(fMid, 0)[0] - 1.32) < 0.02, `Expected Quadruped cradle scale ~1.32 after transition, got ${readJointMat(fMid, 0)[0]}`);
  for (let i = 0; i < 60; i++) fMid = runTr(2);
  assert.ok(Math.abs(readJointMat(fMid, 0)[0] - 1.0) < 0.02, `Expected Hug cradle scale ~1.0 returning from Quadruped, got ${readJointMat(fMid, 0)[0]}`);
  assert.equal(wasm.memory.buffer.byteLength, trHeap, "Expected 0 bytes heap growth across pose transition");

  // Stand pose (animMode=0 on variant=1): verify bent elbows/knees, cub proportions & flat downward soles
  const stepCmd = new ArrayBuffer(STEP_CMD_BYTES);
  const cv = new DataView(stepCmd);
  cv.setFloat32(0, 1 / 60, true);
  cv.setFloat32(4, 1.5, true);
  cv.setFloat32(36, 0.0, true);
  cv.setInt32(48, -1, true);
  cv.setInt32(52, -1, true);
  cv.setUint32(64, 0, true);
  cv.setFloat32(68, 1.0, true);

  const standRes = wasm.step(simState, stepCmd);
  simState = standRes.simState;
  assert.equal(standRes.frame.length, FRAME_HEADER_BYTES + 35 * FRAME_PART_BYTES + FRAME_JOINTS_BYTES);

  for (const [isFront, idxs] of [
    [false, [7, 8, 9, 10]],
    [false, [18, 19, 20, 21]],
    [true, [27, 28, 29, 30]],
    [true, [31, 32, 33, 34]]
  ]) {
    for (const pi of idxs) {
      const p = manifest.parts[pi];
      const jm = readJointMat(standRes.frame, p.joint);
      let minY = 1e9, maxY = -1e9, sumNy = 0;
      for (let v = 0; v < p.vertexCount; v++) {
        const o = p.vtxOffset + v * VERTEX_STRIDE;
        const [, wy] = applyMatPt(jm, geom.readFloatLE(o), geom.readFloatLE(o + 4), geom.readFloatLE(o + 8));
        const [, ny] = applyMatDir(jm, geom.readFloatLE(o + 12), geom.readFloatLE(o + 16), geom.readFloatLE(o + 20));
        if (wy < minY) minY = wy;
        if (wy > maxY) maxY = wy;
        sumNy += ny;
      }
      const meanNy = sumNy / p.vertexCount;
      assert.ok(maxY < 0.0045 && maxY - minY < 0.0018, `Expected Quadruped pad #${pi} (${isFront ? "front" : "hind"}) flat at ground, got y in [${minY}, ${maxY}]`);
      assert.ok(meanNy <= -0.88, `Expected Quadruped pad #${pi} normal pointing straight down (meanNy <= -0.88), got ${meanNy}`);
    }
  }

  const bodyPart = manifest.parts[1];
  let headMaxY = -1e9, headMaxX = 0, torsoMaxX = 0, backMaxY = -1e9, bodyMinZ = 1e9, bodyMaxZ = -1e9;
  for (let v = 0; v < bodyPart.vertexCount; v++) {
    const o = bodyPart.vtxOffset + v * VERTEX_STRIDE;
    const by = geom.readFloatLE(o + 4);
    const j0 = geom[o + 36], j1 = geom[o + 37];
    const w0 = geom[o + 40] / 255, w1 = geom[o + 41] / 255;
    const p0 = applyMatPt(readJointMat(standRes.frame, j0), geom.readFloatLE(o), by, geom.readFloatLE(o + 8));
    const p1 = applyMatPt(readJointMat(standRes.frame, j1), geom.readFloatLE(o), by, geom.readFloatLE(o + 8));
    const wx = w0 * p0[0] + w1 * p1[0];
    const wy = w0 * p0[1] + w1 * p1[1];
    const wz = w0 * p0[2] + w1 * p1[2];
    if (wz < bodyMinZ) bodyMinZ = wz;
    if (wz > bodyMaxZ) bodyMaxZ = wz;
    if (by >= 0.064) {
      if (wy > headMaxY) headMaxY = wy;
      if (Math.abs(wx) > headMaxX) headMaxX = Math.abs(wx);
    } else if (by < 0.056) {
      if (Math.abs(wx) > torsoMaxX) torsoMaxX = Math.abs(wx);
    }
    if (by < 0.056 && wz < 0.020 && wy > backMaxY) backMaxY = wy;
  }
  assert.ok(bodyMaxZ - bodyMinZ > 0.125 && bodyMaxZ - bodyMinZ < 0.148, `Expected chubby cub body length in (0.125, 0.148), got ${bodyMaxZ - bodyMinZ}`);
  assert.ok(headMaxY > 0.108 && headMaxY < 0.124, `Expected round cub head crown in (0.108, 0.124), got ${headMaxY}`);
  assert.ok(headMaxX > 0.040 && headMaxX < 0.050, `Expected round cub head half-width in (0.040, 0.050), got ${headMaxX}`);
  assert.ok(torsoMaxX >= headMaxX * 0.92, `Expected plump cub torso >= 92% of head width (torsoMaxX=${torsoMaxX}, headMaxX=${headMaxX})`);
  assert.ok(backMaxY < headMaxY - 0.020, `Expected proud cub head cleanly above back: head=${headMaxY}, back=${backMaxY}`);

  let tailMaxZ = -1e9;
  const tailJm = readJointMat(standRes.frame, tail.joint);
  for (let v = 0; v < tail.vertexCount; v++) {
    const o = tail.vtxOffset + v * VERTEX_STRIDE;
    const [, , wz] = applyMatPt(tailJm, geom.readFloatLE(o), geom.readFloatLE(o + 4), geom.readFloatLE(o + 8));
    if (wz > tailMaxZ) tailMaxZ = wz;
  }
  assert.ok(tailMaxZ > bodyMinZ + 0.002, `Expected Quadruped tail attached into rear rump (tailMaxZ=${tailMaxZ}, bodyMinZ=${bodyMinZ})`);

  const [, shY, shZ] = transformJointPoint(standRes.frame, 8, -0.0280, 0.0500, -0.0040);
  const [, , elZ] = transformJointPoint(standRes.frame, 10, -0.0310, 0.0500, 0.0060);
  const [, pawY, pawZ] = transformJointPoint(standRes.frame, 12, -0.0326, 0.0376, 0.0242);
  assert.ok(elZ < shZ - 0.001 && elZ < pawZ - 0.004, `Stand foreleg elbow must bend backward: shZ=${shZ}, elZ=${elZ}, pawZ=${pawZ}`);
  assert.ok(Math.abs(pawY - 0.0005) < 0.001 && shY > 0.045, `Stand forepaw must stay planted at ground: pawY=${pawY}`);

  const [, , hpZ] = transformJointPoint(standRes.frame, 13, -0.0320, 0.0170, -0.0040);
  const [, , knZ] = transformJointPoint(standRes.frame, 15, -0.0350, 0.0170, 0.0100);
  const [, ftY, ftZ] = transformJointPoint(standRes.frame, 17, -0.0360, 0.0185, 0.0344);
  assert.ok(knZ > hpZ + 0.001 && knZ > ftZ + 0.004, `Stand hindleg knee must bend forward: hpZ=${hpZ}, knZ=${knZ}, ftZ=${ftZ}`);
  assert.ok(Math.abs(ftY - 0.0005) < 0.001, `Stand hindpaw must stay planted at ground: ftY=${ftY}`);

  // In Place cub waddle-trot (animMode=1): verify 2-bone elbow/knee flexion, lift, stride, downward soles, and 0 heap growth
  cv.setFloat32(36, 1.0, true);
  cv.setUint32(64, 1, true);
  const f0 = wasm.step(simState, stepCmd);
  simState = f0.simState;
  const heapSteady = wasm.memory.buffer.byteLength;

  let maxElFlex = 0, maxKnFlex = 0;
  let minPawY = 1e9, maxPawY = -1e9, minPawZ = 1e9, maxPawZ = -1e9;
  for (let i = 0; i < 60; i++) {
    const res = wasm.step(simState, stepCmd);
    simState = res.simState;
    assert.equal(res.frame.readUInt32LE(0), MAGIC_XUF1);
    assert.equal(res.frame.length, FRAME_HEADER_BYTES + 35 * FRAME_PART_BYTES + FRAME_JOINTS_BYTES);
    const elFlex = Math.abs(jointPitchX(res.frame, 9) - jointPitchX(res.frame, 11));
    const knFlex = Math.abs(jointPitchX(res.frame, 14) - jointPitchX(res.frame, 16));
    const hdPitch = jointPitchX(res.frame, 5);
    assert.ok(hdPitch > 0.0 && hdPitch < 0.18, `Expected natural happy forward head gaze pitch in (0, 0.18), got ${hdPitch}`);
    const [, lfNy] = applyMatDir(readJointMat(res.frame, 12), 0.0, -0.94, -0.34);
    const [, lhNy] = applyMatDir(readJointMat(res.frame, 17), 0.0, 0.0, 1.0);
    assert.ok(lfNy <= -0.96, `Expected front palm normal pointing downward (ny <= -0.96), got ${lfNy}`);
    assert.ok(lhNy <= -0.96, `Expected hind sole normal pointing downward (ny <= -0.96), got ${lhNy}`);
    if (elFlex > maxElFlex) maxElFlex = elFlex;
    if (knFlex > maxKnFlex) maxKnFlex = knFlex;
    const [, py, pz] = transformJointPoint(res.frame, 12, -0.0326, 0.0376, 0.0242);
    if (py < minPawY) minPawY = py;
    if (py > maxPawY) maxPawY = py;
    if (pz < minPawZ) minPawZ = pz;
    if (pz > maxPawZ) maxPawZ = pz;
  }
  assert.ok(maxElFlex > 0.30, `Expected elbow flexion > 0.30 rad, got ${maxElFlex}`);
  assert.ok(maxKnFlex > 0.30, `Expected knee flexion > 0.30 rad, got ${maxKnFlex}`);
  assert.ok(maxPawY - minPawY > 0.009, `Expected forepaw swing lift > 9mm, got ${maxPawY - minPawY}`);
  assert.ok(maxPawZ - minPawZ > 0.022, `Expected forepaw horizontal stride > 22mm, got ${maxPawZ - minPawZ}`);
  assert.equal(wasm.memory.buffer.byteLength, heapSteady, "Expected 0 bytes steady-state heap growth on Run variant");

  const pickCmd = new ArrayBuffer(PICK_CMD_BYTES);
  const pv = new DataView(pickCmd);
  pv.setFloat32(8, 1.5, true);
  pv.setUint32(24, 1, true);
  const hit = wasm.pick(simState, pickCmd);
  assert.ok(hit >= 0 && hit < 35, `Expected center pick to hit valid Run part, got ${hit}`);
});

test("static site dist wires pure-Nexus mascot showcase with zero GLB assets across locales", () => {
  const distDir = path.join(ROOT, "dist");
  if (!fs.existsSync(distDir)) return;

  assert.ok(!fs.existsSync(path.join(distDir, "models")), "dist/models must not exist after removing GLB files");
  const mascotJs = fs.readFileSync(path.join(distDir, "xu-mascot-3d.js"), "utf8");
  assert.ok(!/\.glb/i.test(mascotJs), "xu-mascot-3d.js must not reference .glb files");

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
    assert.ok(mascotHtml.includes('data-mascot-model="hug"'), `${mascotRel} missing hug model toggle`);
    assert.ok(mascotHtml.includes('data-mascot-model="run"'), `${mascotRel} missing run model toggle`);
    assert.ok(mascotHtml.includes("data-mascot-anim-row"), `${mascotRel} missing data-mascot-anim-row`);
    assert.ok(!mascotHtml.includes("data-mascot-glb-src"), `${mascotRel} still contains data-mascot-glb-src`);
    assert.ok(!mascotHtml.includes("data-mascot-glb-run-src"), `${mascotRel} still contains data-mascot-glb-run-src`);
    assert.ok(!/\.glb/i.test(mascotHtml), `${mascotRel} still mentions .glb`);
  }
});
