/* Xu Mascot 3D Showcase — WebGL2 PBR + Clearcoat Renderer driven by Pure-Xu WebAssembly (wasm32-wasi) */
(function () {
  "use strict";

  const MAGIC_XUM1 = 0x314d5558;
  const MAGIC_XUS1 = 0x31535558;
  const MAGIC_XUF1 = 0x31465558;
  const SIM_HEADER_BYTES = 96;
  const SIM_PART_BYTES = 128;
  const STEP_CMD_BYTES = 64;
  const PICK_CMD_BYTES = 24;
  const FRAME_HEADER_BYTES = 176;
  const FRAME_PART_BYTES = 112;
  const DEFAULT_FOV = 0.68;

  const UNSUPPORTED_WASI = [
    "clock_time_get", "fd_close", "fd_seek", "fd_filestat_get",
    "fd_readdir", "fd_prestat_get", "fd_prestat_dir_name", "path_create_directory",
    "path_filestat_get", "path_open", "path_readlink", "path_remove_directory",
    "path_rename", "path_symlink", "path_unlink_file", "poll_oneoff", "random_get",
    "sched_yield", "fd_fdstat_get"
  ];

  function findScriptEl() {
    if (document.currentScript) return document.currentScript;
    return document.querySelector('script[src*="xu-mascot-3d.js"]');
  }

  function callWasmInt(fn, arg) {
    try {
      return Number(fn(arg));
    } catch (err) {
      if (err instanceof TypeError) {
        return Number(fn(BigInt(arg)));
      }
      throw err;
    }
  }

  async function instantiateWasm(url, imports) {
    const resp = await fetch(url, { credentials: "same-origin" });
    if (!resp.ok) {
      throw new Error("HTTP " + resp.status + " loading " + url);
    }
    if (typeof WebAssembly.instantiateStreaming === "function") {
      try {
        const cloned = resp.clone();
        return await WebAssembly.instantiateStreaming(cloned, imports);
      } catch (_e) {
        // Fallback when server omits application/wasm MIME header
      }
    }
    const bytes = await resp.arrayBuffer();
    return await WebAssembly.instantiate(bytes, imports);
  }

  async function createXuMascotWasmRuntime(wasmUrl, glbBuffer) {
    let memory = null;
    let cachedBuf = null;
    let cachedView = null;
    let cachedU8 = null;

    function syncMem() {
      if (memory.buffer !== cachedBuf) {
        cachedBuf = memory.buffer;
        cachedView = new DataView(cachedBuf);
        cachedU8 = new Uint8Array(cachedBuf);
      }
    }

    let stdinBuf = null;
    let stdinLen = 0;
    let stdinOff = 0;
    let stdoutBuf = new Uint8Array(65536);
    let stdoutLen = 0;
    let stderrText = "";

    function ensureStdoutCap(extra) {
      if (stdoutLen + extra <= stdoutBuf.byteLength) return;
      let nextCap = stdoutBuf.byteLength * 2;
      while (nextCap < stdoutLen + extra) nextCap *= 2;
      const grown = new Uint8Array(nextCap);
      grown.set(stdoutBuf.subarray(0, stdoutLen), 0);
      stdoutBuf = grown;
    }

    function zeroSizes(cPtr, sPtr) {
      syncMem();
      cachedView.setUint32(cPtr, 0, true);
      cachedView.setUint32(sPtr, 0, true);
      return 0;
    }

    const wasi = {
      args_get: () => 0,
      environ_get: () => 0,
      args_sizes_get: zeroSizes,
      environ_sizes_get: zeroSizes,
      proc_exit(code) {
        if (code !== 0) {
          throw new Error(stderrText.trim() || ("Xu WASM exited with " + code));
        }
      },
      fd_read(fd, iovs, count, nreadPtr) {
        if (fd !== 0 || !stdinBuf) return 8;
        syncMem();
        let total = 0;
        for (let i = 0; i < count && stdinOff < stdinLen; i++) {
          const ptr = cachedView.getUint32(iovs + i * 8, true);
          const cap = cachedView.getUint32(iovs + i * 8 + 4, true);
          const take = Math.min(cap, stdinLen - stdinOff);
          if (take > 0) {
            cachedU8.set(stdinBuf.subarray(stdinOff, stdinOff + take), ptr);
            stdinOff += take;
            total += take;
          }
        }
        cachedView.setUint32(nreadPtr, total, true);
        return 0;
      },
      fd_write(fd, iovs, count, nwrittenPtr) {
        if (fd !== 1 && fd !== 2) return 8;
        syncMem();
        let total = 0;
        for (let i = 0; i < count; i++) {
          const ptr = cachedView.getUint32(iovs + i * 8, true);
          const len = cachedView.getUint32(iovs + i * 8 + 4, true);
          if (len > 0) {
            if (fd === 1) {
              ensureStdoutCap(len);
              stdoutBuf.set(cachedU8.subarray(ptr, ptr + len), stdoutLen);
              stdoutLen += len;
            } else if (stderrText.length < 2048) {
              const chunk = cachedU8.subarray(ptr, ptr + Math.min(len, 512));
              stderrText += new TextDecoder().decode(chunk);
            }
            total += len;
          }
        }
        cachedView.setUint32(nwrittenPtr, total, true);
        return 0;
      }
    };
    for (const fn of UNSUPPORTED_WASI) wasi[fn] = () => 52;

    const { instance } = await instantiateWasm(wasmUrl, { wasi_snapshot_preview1: wasi });
    const api = instance.exports;
    memory = api.memory;
    syncMem();
    if (typeof api._start === "function") {
      api._start();
    }

    const glbBytes = new Uint8Array(glbBuffer);
    stdinBuf = glbBytes;
    stdinLen = glbBytes.byteLength;
    stdinOff = 0;
    stdoutLen = 0;
    stderrText = "";

    const t0 = performance.now();
    const rc = callWasmInt(api.mascot_load_glb, glbBytes.byteLength);
    const loadMs = performance.now() - t0;
    if (rc !== 0 || stdoutLen < 16) {
      throw new Error(stderrText.trim() || "mascot_load_glb failed");
    }

    const pktView = new DataView(stdoutBuf.buffer, stdoutBuf.byteOffset, stdoutLen);
    if (pktView.getUint32(0, true) !== MAGIC_XUM1) {
      throw new Error("Invalid XUM1 header from Xu WASM");
    }
    const manifestBytesLen = pktView.getUint32(4, true);
    const manifestJson = new TextDecoder().decode(stdoutBuf.subarray(8, 8 + manifestBytesLen));
    const manifest = JSON.parse(manifestJson);

    const simLen = SIM_HEADER_BYTES + manifest.partCount * SIM_PART_BYTES;
    const frameLen = FRAME_HEADER_BYTES + manifest.partCount * FRAME_PART_BYTES;
    if (8 + manifestBytesLen + simLen !== stdoutLen) {
      throw new Error("SimState byte length mismatch");
    }

    // Pre-allocate zero-GC reusable packet buffers for 60 FPS stepping & picking
    const stepInput = new Uint8Array(simLen + STEP_CMD_BYTES);
    const stepCmdView = new DataView(stepInput.buffer, simLen, STEP_CMD_BYTES);
    const pickInput = new Uint8Array(simLen + PICK_CMD_BYTES);
    const pickCmdView = new DataView(pickInput.buffer, simLen, PICK_CMD_BYTES);
    const simState = new Uint8Array(simLen);
    simState.set(stdoutBuf.subarray(8 + manifestBytesLen, 8 + manifestBytesLen + simLen), 0);

    const initialHeapBytes = memory.buffer.byteLength;

    return {
      mode: "wasm",
      manifest,
      loadMs,
      initialHeapBytes,
      heapBytes() {
        return memory ? memory.buffer.byteLength : 0;
      },
      step(cmd) {
        stepInput.set(simState, 0);
        stepCmdView.setFloat32(0, cmd.dt, true);
        stepCmdView.setFloat32(4, cmd.aspect, true);
        stepCmdView.setFloat32(8, cmd.orbitDx, true);
        stepCmdView.setFloat32(12, cmd.orbitDy, true);
        stepCmdView.setFloat32(16, cmd.panDx, true);
        stepCmdView.setFloat32(20, cmd.panDy, true);
        stepCmdView.setFloat32(24, cmd.zoomDelta, true);
        stepCmdView.setFloat32(28, cmd.explodeTarget, true);
        stepCmdView.setFloat32(32, cmd.turntableSpeed, true);
        stepCmdView.setFloat32(36, cmd.breathingAmp, true);
        stepCmdView.setUint32(40, cmd.hiddenCatMask >>> 0, true);
        stepCmdView.setUint32(44, cmd.hiddenPartMask >>> 0, true);
        stepCmdView.setInt32(48, cmd.selectedPart | 0, true);
        stepCmdView.setInt32(52, cmd.hoveredPart | 0, true);
        stepCmdView.setUint32(56, cmd.presetCmd >>> 0, true);
        stepCmdView.setUint32(60, cmd.dragging ? 1 : 0, true);

        stdinBuf = stepInput;
        stdinLen = stepInput.byteLength;
        stdinOff = 0;
        stdoutLen = 0;
        stderrText = "";

        const s0 = performance.now();
        const sr = callWasmInt(api.mascot_step, stepInput.byteLength);
        const stepMs = performance.now() - s0;
        if (sr !== 0 || stdoutLen !== simLen + frameLen) {
          throw new Error(stderrText.trim() || "mascot_step failed");
        }
        const checkView = new DataView(stdoutBuf.buffer, stdoutBuf.byteOffset + simLen, frameLen);
        if (checkView.getUint32(0, true) !== MAGIC_XUF1) {
          throw new Error("Invalid XUF1 frame header");
        }
        simState.set(stdoutBuf.subarray(0, simLen), 0);
        return {
          frameView: checkView,
          frameBytes: stdoutBuf.subarray(simLen, simLen + frameLen),
          stepMs
        };
      },
      pick(ndcX, ndcY, aspect, hiddenCatMask, hiddenPartMask, breathingAmp) {
        pickInput.set(simState, 0);
        pickCmdView.setFloat32(0, ndcX, true);
        pickCmdView.setFloat32(4, ndcY, true);
        pickCmdView.setFloat32(8, aspect, true);
        pickCmdView.setUint32(12, hiddenCatMask >>> 0, true);
        pickCmdView.setUint32(16, hiddenPartMask >>> 0, true);
        pickCmdView.setFloat32(20, breathingAmp, true);

        stdinBuf = pickInput;
        stdinLen = pickInput.byteLength;
        stdinOff = 0;
        stderrText = "";
        return callWasmInt(api.mascot_pick, pickInput.byteLength);
      }
    };
  }

  const DIM_MAP = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

  function parseGlbContainer(glbBuffer) {
    const dv = new DataView(glbBuffer);
    if (dv.getUint32(0, true) !== 0x46546c67 || dv.getUint32(4, true) !== 2) {
      throw new Error("Invalid GLB 2.0 container");
    }
    let off = 12, jsonOff = -1, jsonLen = 0, binOff = -1, binLen = 0;
    while (off <= glbBuffer.byteLength - 8) {
      const cLen = dv.getUint32(off, true);
      const cType = dv.getUint32(off + 4, true);
      off += 8;
      if (cType === 0x4e4f534a && jsonOff < 0) { jsonOff = off; jsonLen = cLen; }
      else if (cType === 0x004e4942 && binOff < 0) { binOff = off; binLen = cLen; }
      off += cLen;
    }
    const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(glbBuffer, jsonOff, jsonLen)));
    return { gltf, dv, binOff, jsonLen, binLen };
  }

  function readAccInfo(gltf, binOff, ai, defStride) {
    if (ai === undefined || ai < 0) return [-1, 0, 0, 0, 0];
    const a = gltf.accessors[ai];
    const bv = gltf.bufferViews[a.bufferView];
    const dim = DIM_MAP[a.type] || 0;
    const bpe = a.componentType === 5126 || a.componentType === 5125 ? 4 : (a.componentType === 5123 || a.componentType === 5122 ? 2 : 1);
    return [binOff + (bv.byteOffset || 0) + (a.byteOffset || 0), bv.byteStride || defStride || dim * bpe, dim, a.count, a.componentType];
  }

  function readFloatAccessor(gltf, dv, binOff, ai) {
    const [off, stride, dim, count] = readAccInfo(gltf, binOff, ai, 0);
    if (off < 0 || count <= 0) return new Float32Array(0);
    const out = new Float32Array(count * dim);
    for (let i = 0; i < count; i++) {
      const base = off + i * stride;
      for (let k = 0; k < dim; k++) {
        out[i * dim + k] = dv.getFloat32(base + k * 4, true);
      }
    }
    return out;
  }

  function buildSkinBindingMap(gltf, binOff) {
    const map = new Map();
    const nodes = gltf.nodes || [];
    const meshes = gltf.meshes || [];
    for (let ni = 0; ni < nodes.length; ni++) {
      const nd = nodes[ni];
      if (nd.mesh === undefined || nd.mesh < 0 || nd.skin === undefined || nd.skin < 0) continue;
      const mesh = meshes[nd.mesh];
      if (!mesh) continue;
      for (const p of mesh.primitives || []) {
        if ((p.mode ?? 4) !== 4) continue;
        const attrs = p.attributes || {};
        if (attrs.POSITION === undefined || attrs.JOINTS_0 === undefined || attrs.WEIGHTS_0 === undefined) continue;
        const pos = readAccInfo(gltf, binOff, attrs.POSITION, 12);
        map.set(pos[0], {
          skinned: true,
          nodeIndex: ni,
          skinIndex: nd.skin,
          joints: readAccInfo(gltf, binOff, attrs.JOINTS_0, 0),
          weights: readAccInfo(gltf, binOff, attrs.WEIGHTS_0, 0)
        });
      }
    }
    return map;
  }

  function createSkinAnimator(gltf, dv, binOff) {
    if (!gltf.skins || gltf.skins.length === 0) return null;
    const skin = gltf.skins[0];
    const joints = skin.joints || [];
    if (joints.length === 0 || joints.length > 32) return null;

    const nodes = gltf.nodes || [];
    const nodeCount = nodes.length;
    const parents = new Int32Array(nodeCount).fill(-1);
    for (let ni = 0; ni < nodeCount; ni++) {
      for (const ci of nodes[ni].children || []) parents[ci] = ni;
    }

    const roots = gltf.scenes?.[gltf.scene ?? 0]?.nodes || [0];
    const topoOrder = [];
    const visited = new Uint8Array(nodeCount);
    const stack = roots.slice().reverse();
    while (stack.length) {
      const ni = stack.pop();
      if (ni < 0 || ni >= nodeCount || visited[ni]) continue;
      visited[ni] = 1;
      topoOrder.push(ni);
      const ch = nodes[ni].children || [];
      for (let i = ch.length - 1; i >= 0; i--) stack.push(ch[i]);
    }
    for (let ni = 0; ni < nodeCount; ni++) {
      if (!visited[ni]) topoOrder.push(ni);
    }

    const restT = new Float32Array(nodeCount * 3);
    const restR = new Float32Array(nodeCount * 4);
    const restS = new Float32Array(nodeCount * 3);
    const hasFixedMat = new Uint8Array(nodeCount);
    const fixedMats = new Float32Array(nodeCount * 16);
    for (let ni = 0; ni < nodeCount; ni++) {
      const nd = nodes[ni];
      if (nd.matrix) {
        hasFixedMat[ni] = 1;
        fixedMats.set(nd.matrix, ni * 16);
      }
      const t = nd.translation || [0, 0, 0];
      const r = nd.rotation || [0, 0, 0, 1];
      const s = nd.scale || [1, 1, 1];
      restT.set(t, ni * 3);
      restR.set(r, ni * 4);
      restS.set(s, ni * 3);
    }

    const ibmRaw = skin.inverseBindMatrices !== undefined && skin.inverseBindMatrices >= 0
      ? readFloatAccessor(gltf, dv, binOff, skin.inverseBindMatrices)
      : new Float32Array(joints.length * 16);
    if (skin.inverseBindMatrices === undefined) {
      for (let j = 0; j < joints.length; j++) {
        ibmRaw[j * 16] = ibmRaw[j * 16 + 5] = ibmRaw[j * 16 + 10] = ibmRaw[j * 16 + 15] = 1;
      }
    }

    const clips = new Map();
    for (const anim of gltf.animations || []) {
      const samplers = anim.samplers || [];
      const channels = [];
      let duration = 0;
      for (const ch of anim.channels || []) {
        const tgt = ch.target || {};
        if (tgt.node === undefined || tgt.node < 0) continue;
        if (tgt.path !== "translation" && tgt.path !== "rotation" && tgt.path !== "scale") continue;
        const smp = samplers[ch.sampler];
        if (!smp) continue;
        const times = readFloatAccessor(gltf, dv, binOff, smp.input);
        const values = readFloatAccessor(gltf, dv, binOff, smp.output);
        if (times.length === 0) continue;
        if (times[times.length - 1] > duration) duration = times[times.length - 1];
        channels.push({
          node: tgt.node,
          path: tgt.path,
          interp: smp.interpolation || "LINEAR",
          times,
          values,
          stride: tgt.path === "rotation" ? 4 : 3
        });
      }
      clips.set(anim.name || "Anim " + clips.size, { duration, channels });
    }

    // Preallocated zero-GC evaluation buffers
    const curT = new Float32Array(nodeCount * 3);
    const curR = new Float32Array(nodeCount * 4);
    const curS = new Float32Array(nodeCount * 3);
    const localMats = new Float32Array(nodeCount * 16);
    const worldMats = new Float32Array(nodeCount * 16);
    const jointMats = new Float32Array(32 * 16);
    for (let j = 0; j < 32; j++) {
      jointMats[j * 16] = jointMats[j * 16 + 5] = jointMats[j * 16 + 10] = jointMats[j * 16 + 15] = 1;
    }

    function mulMat4At(out, oOff, a, aOff, b, bOff) {
      for (let c = 0; c < 4; c++) {
        const b0 = b[bOff + c * 4], b1 = b[bOff + c * 4 + 1], b2 = b[bOff + c * 4 + 2], b3 = b[bOff + c * 4 + 3];
        out[oOff + c * 4] = a[aOff] * b0 + a[aOff + 4] * b1 + a[aOff + 8] * b2 + a[aOff + 12] * b3;
        out[oOff + c * 4 + 1] = a[aOff + 1] * b0 + a[aOff + 5] * b1 + a[aOff + 9] * b2 + a[aOff + 13] * b3;
        out[oOff + c * 4 + 2] = a[aOff + 2] * b0 + a[aOff + 6] * b1 + a[aOff + 10] * b2 + a[aOff + 14] * b3;
        out[oOff + c * 4 + 3] = a[aOff + 3] * b0 + a[aOff + 7] * b1 + a[aOff + 11] * b2 + a[aOff + 15] * b3;
      }
    }

    function slerpQuatInto(out, oOff, a, aOff, b, bOff, t) {
      let ax = a[aOff], ay = a[aOff + 1], az = a[aOff + 2], aw = a[aOff + 3];
      let bx = b[bOff], by = b[bOff + 1], bz = b[bOff + 2], bw = b[bOff + 3];
      let dot = ax * bx + ay * by + az * bz + aw * bw;
      if (dot < 0) {
        dot = -dot;
        bx = -bx; by = -by; bz = -bz; bw = -bw;
      }
      let s0, s1;
      if (dot > 0.9995) {
        s0 = 1 - t;
        s1 = t;
      } else {
        const theta = Math.acos(Math.min(1, dot));
        const sinT = Math.sin(theta);
        s0 = Math.sin((1 - t) * theta) / sinT;
        s1 = Math.sin(t * theta) / sinT;
      }
      let rx = s0 * ax + s1 * bx, ry = s0 * ay + s1 * by, rz = s0 * az + s1 * bz, rw = s0 * aw + s1 * bw;
      const invLen = 1 / (Math.hypot(rx, ry, rz, rw) || 1);
      out[oOff] = rx * invLen;
      out[oOff + 1] = ry * invLen;
      out[oOff + 2] = rz * invLen;
      out[oOff + 3] = rw * invLen;
    }

    function findSegment(times, time) {
      const n = times.length;
      if (n <= 1 || time <= times[0]) return 0;
      if (time >= times[n - 1]) return n - 1;
      let lo = 0, hi = n - 1;
      while (lo + 1 < hi) {
        const mid = (lo + hi) >> 1;
        if (times[mid] <= time) lo = mid;
        else hi = mid;
      }
      return lo;
    }

    return {
      clipNames: Array.from(clips.keys()),
      sample(clipName, t) {
        curT.set(restT);
        curR.set(restR);
        curS.set(restS);

        const clip = clips.get(clipName) || clips.values().next().value;
        if (clip && clip.channels.length > 0) {
          const time = clip.duration > 0 ? ((t % clip.duration) + clip.duration) % clip.duration : 0;
          for (let ci = 0; ci < clip.channels.length; ci++) {
            const ch = clip.channels[ci];
            const times = ch.times;
            const vals = ch.values;
            const st = ch.stride;
            const i0 = findSegment(times, time);
            const i1 = i0 + 1 < times.length ? i0 + 1 : i0;
            let alpha = 0;
            if (i1 > i0 && ch.interp !== "STEP") {
              const span = times[i1] - times[i0];
              if (span > 1e-7) alpha = (time - times[i0]) / span;
            }
            const o0 = i0 * st, o1 = i1 * st;
            if (ch.path === "translation") {
              const dst = ch.node * 3;
              curT[dst] = vals[o0] + (vals[o1] - vals[o0]) * alpha;
              curT[dst + 1] = vals[o0 + 1] + (vals[o1 + 1] - vals[o0 + 1]) * alpha;
              curT[dst + 2] = vals[o0 + 2] + (vals[o1 + 2] - vals[o0 + 2]) * alpha;
            } else if (ch.path === "scale") {
              const dst = ch.node * 3;
              curS[dst] = vals[o0] + (vals[o1] - vals[o0]) * alpha;
              curS[dst + 1] = vals[o0 + 1] + (vals[o1 + 1] - vals[o0 + 1]) * alpha;
              curS[dst + 2] = vals[o0 + 2] + (vals[o1 + 2] - vals[o0 + 2]) * alpha;
            } else {
              slerpQuatInto(curR, ch.node * 4, vals, o0, vals, o1, alpha);
            }
          }
        }

        for (let ni = 0; ni < nodeCount; ni++) {
          const mOff = ni * 16;
          if (hasFixedMat[ni]) {
            localMats.set(fixedMats.subarray(mOff, mOff + 16), mOff);
            continue;
          }
          const tOff = ni * 3, rOff = ni * 4;
          const x = curR[rOff], y = curR[rOff + 1], z = curR[rOff + 2], w = curR[rOff + 3];
          const x2 = x + x, y2 = y + y, z2 = z + z;
          const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2;
          const wx = w * x2, wy = w * y2, wz = w * z2;
          const sx = curS[tOff], sy = curS[tOff + 1], sz = curS[tOff + 2];
          localMats[mOff] = (1 - (yy + zz)) * sx;
          localMats[mOff + 1] = (xy + wz) * sx;
          localMats[mOff + 2] = (xz - wy) * sx;
          localMats[mOff + 3] = 0;
          localMats[mOff + 4] = (xy - wz) * sy;
          localMats[mOff + 5] = (1 - (xx + zz)) * sy;
          localMats[mOff + 6] = (yz + wx) * sy;
          localMats[mOff + 7] = 0;
          localMats[mOff + 8] = (xz + wy) * sz;
          localMats[mOff + 9] = (yz - wx) * sz;
          localMats[mOff + 10] = (1 - (xx + yy)) * sz;
          localMats[mOff + 11] = 0;
          localMats[mOff + 12] = curT[tOff];
          localMats[mOff + 13] = curT[tOff + 1];
          localMats[mOff + 14] = curT[tOff + 2];
          localMats[mOff + 15] = 1;
        }

        for (let k = 0; k < topoOrder.length; k++) {
          const ni = topoOrder[k];
          const pi = parents[ni];
          const mOff = ni * 16;
          if (pi < 0) {
            worldMats.set(localMats.subarray(mOff, mOff + 16), mOff);
          } else {
            mulMat4At(worldMats, mOff, worldMats, pi * 16, localMats, mOff);
          }
        }

        for (let j = 0; j < joints.length; j++) {
          mulMat4At(jointMats, j * 16, worldMats, joints[j] * 16, ibmRaw, j * 16);
        }
        return jointMats;
      }
    };
  }

  /* Minimal JS fallback runtime used only when site is built in a bare checkout without Xu compiler */
  function createJsFallbackRuntime(glbBuffer, parsedGlb) {
    const t0 = performance.now();
    const { gltf, dv, binOff, jsonLen, binLen } = parsedGlb || parseGlbContainer(glbBuffer);
    const bviews = gltf.bufferViews || [];
    const texSources = (gltf.textures || []).map((t) => t.source ?? -1);
    const images = (gltf.images || []).map((im, index) => {
      const bv = bviews[im.bufferView] || { byteOffset: 0, byteLength: 0 };
      const absOff = binOff + (bv.byteOffset || 0);
      let width = 0, height = 0;
      if (bv.byteLength >= 24 && dv.getUint8(absOff) === 137 && dv.getUint8(absOff + 1) === 80) {
        width = dv.getUint32(absOff + 16, false);
        height = dv.getUint32(absOff + 20, false);
      }
      return { index, name: im.name || "", mimeType: im.mimeType || "image/png", byteOffset: absOff, byteLength: bv.byteLength || 0, width, height };
    });
    const materials = (gltf.materials || []).map((m, index) => {
      const pbr = m.pbrMetallicRoughness || {};
      const ext = m.extensions || {};
      const cc = ext.KHR_materials_clearcoat || {};
      const es = ext.KHR_materials_emissive_strength || {};
      const sp = ext.KHR_materials_specular || {};
      return {
        index,
        name: m.name || "Material",
        baseColor: pbr.baseColorFactor || [1, 1, 1, 1],
        metallic: pbr.metallicFactor ?? 0,
        roughness: pbr.roughnessFactor ?? 0.5,
        baseTex: pbr.baseColorTexture ? (texSources[pbr.baseColorTexture.index] ?? -1) : -1,
        normalTex: m.normalTexture ? (texSources[m.normalTexture.index] ?? -1) : -1,
        normalScale: m.normalTexture?.scale ?? 1,
        emissive: m.emissiveFactor || [0, 0, 0],
        emissiveTex: m.emissiveTexture ? (texSources[m.emissiveTexture.index] ?? -1) : -1,
        emissiveStrength: es.emissiveStrength ?? 1,
        clearcoat: cc.clearcoatFactor ?? 0,
        clearcoatRoughness: cc.clearcoatRoughnessFactor ?? 0.2,
        specular: sp.specularFactor ?? 0.5,
        doubleSided: !!m.doubleSided
      };
    });

    function m4Mul(a, b) {
      const o = new Float32Array(16);
      for (let c = 0; c < 4; c++) {
        const b0 = b[c * 4], b1 = b[c * 4 + 1], b2 = b[c * 4 + 2], b3 = b[c * 4 + 3];
        o[c * 4] = a[0] * b0 + a[4] * b1 + a[8] * b2 + a[12] * b3;
        o[c * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9] * b2 + a[13] * b3;
        o[c * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
        o[c * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
      }
      return o;
    }
    function m4Trs(t, q, s) {
      const [x, y, z, w] = q;
      const x2 = x + x, y2 = y + y, z2 = z + z;
      const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2;
      const wx = w * x2, wy = w * y2, wz = w * z2;
      return new Float32Array([
        (1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0,
        (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0,
        (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0,
        t[0], t[1], t[2], 1
      ]);
    }
    function classify(nm) {
      const low = nm.toLowerCase();
      if (low.includes("cradle") || low.includes("frame")) return 0;
      if (low.includes("chevron") || low.includes("eye") || low.includes("led")) return 2;
      if (low.includes("paw") || low.includes("palm") || low.includes("sole") || low.includes("pad")) return 3;
      if (low.includes("head") || low.includes("torso") || low.includes("tuft")) return 1;
      return 4;
    }

    const nodes = (gltf.nodes || []).map((n) => ({
      name: n.name || "",
      mesh: n.mesh ?? -1,
      children: n.children || [],
      local: n.matrix ? new Float32Array(n.matrix) : m4Trs(n.translation || [0, 0, 0], n.rotation || [0, 0, 0, 1], n.scale || [1, 1, 1])
    }));
    const roots = gltf.scenes?.[gltf.scene ?? 0]?.nodes || [0];
    const stack = roots.slice().reverse().map((ni) => ({ ni, mat: new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]) }));
    const parts = [];
    const sMin = [1e9, 1e9, 1e9], sMax = [-1e9, -1e9, -1e9];
    let totalVertices = 0, totalTriangles = 0;

    function accInfo(ai, defStride) {
      return readAccInfo(gltf, binOff, ai, defStride);
    }

    while (stack.length) {
      const { ni, mat: pMat } = stack.pop();
      const nd = nodes[ni];
      const wMat = m4Mul(pMat, nd.local);
      if (nd.mesh >= 0) {
        const mesh = gltf.meshes[nd.mesh];
        for (const p of mesh.primitives || []) {
          if ((p.mode ?? 4) !== 4) continue;
          const pos = accInfo(p.attributes.POSITION, 12);
          const norm = accInfo(p.attributes.NORMAL, 12);
          const uv = accInfo(p.attributes.TEXCOORD_0, 8);
          const tan = accInfo(p.attributes.TANGENT, 16);
          const col = accInfo(p.attributes.COLOR_0, 0);
          const idx = accInfo(p.indices ?? -1, 0);
          const wmin = [1e9, 1e9, 1e9], wmax = [-1e9, -1e9, -1e9];
          for (let v = 0; v < pos[3]; v++) {
            const vo = pos[0] + v * pos[1];
            const lx = dv.getFloat32(vo, true), ly = dv.getFloat32(vo + 4, true), lz = dv.getFloat32(vo + 8, true);
            const wx = wMat[0]*lx + wMat[4]*ly + wMat[8]*lz + wMat[12];
            const wy = wMat[1]*lx + wMat[5]*ly + wMat[9]*lz + wMat[13];
            const wz = wMat[2]*lx + wMat[6]*ly + wMat[10]*lz + wMat[14];
            for (let k = 0; k < 3; k++) {
              const val = [wx, wy, wz][k];
              if (val < wmin[k]) wmin[k] = val;
              if (val > wmax[k]) wmax[k] = val;
              if (val < sMin[k]) sMin[k] = val;
              if (val > sMax[k]) sMax[k] = val;
            }
          }
          const tris = idx[3] > 0 ? (idx[3] / 3) | 0 : (pos[3] / 3) | 0;
          totalVertices += pos[3];
          totalTriangles += tris;
          const name = nd.name || mesh.name || ("Part " + parts.length);
          parts.push({
            index: parts.length, nodeIndex: ni, meshIndex: nd.mesh, name,
            category: classify(name), material: p.material ?? 0,
            vertexCount: pos[3], triangleCount: tris,
            indexCount: idx[3], indexType: idx[4], idxOff: idx[0],
            pos: [pos[0], pos[1]], norm: [norm[0], norm[1]], uv: [uv[0], uv[1]], tan: [tan[0], tan[1]],
            col: [col[4] === 5126 ? col[0] : -1, col[1], col[2]],
            center: [(wmin[0]+wmax[0])*0.5, (wmin[1]+wmax[1])*0.5, (wmin[2]+wmax[2])*0.5],
            _baseMat: wMat
          });
        }
      }
      for (let i = nd.children.length - 1; i >= 0; i--) stack.push({ ni: nd.children[i], mat: wMat });
    }
    const center = [(sMin[0]+sMax[0])*0.5, (sMin[1]+sMax[1])*0.5, (sMin[2]+sMax[2])*0.5];
    const radius = Math.hypot((sMax[0]-sMin[0])*0.5, (sMax[1]-sMin[1])*0.5, (sMax[2]-sMin[2])*0.5) || 0.11;
    let yaw = 0.24, pitch = 0.14, dist = radius * 2.65, explodeCur = 0, animTime = 0;
    const tx = center[0], ty = center[1], tz = center[2];
    const frameBuf = new ArrayBuffer(FRAME_HEADER_BYTES + parts.length * FRAME_PART_BYTES);
    const frameView = new DataView(frameBuf);

    return {
      mode: "js-fallback",
      loadMs: performance.now() - t0,
      initialHeapBytes: 0,
      heapBytes: () => 0,
      manifest: {
        glbBytes: glbBuffer.byteLength, jsonBytes: jsonLen, binOffset: binOff, binBytes: binLen,
        nodeCount: nodes.length, meshCount: (gltf.meshes || []).length, partCount: parts.length,
        materialCount: materials.length, imageCount: images.length,
        totalVertices, totalTriangles,
        bounds: { min: sMin, max: sMax, center, radius },
        images, materials, parts
      },
      step(cmd) {
        const s0 = performance.now();
        if (cmd.orbitDx || cmd.orbitDy) {
          yaw -= cmd.orbitDx * 0.0075;
          pitch = Math.max(-1.42, Math.min(1.42, pitch + cmd.orbitDy * 0.0075));
        } else if (!cmd.dragging && cmd.turntableSpeed) {
          yaw += cmd.turntableSpeed * cmd.dt;
        }
        if (cmd.zoomDelta) dist = Math.max(radius * 0.75, Math.min(radius * 8, dist * Math.exp(cmd.zoomDelta * 0.0014)));
        explodeCur += (cmd.explodeTarget - explodeCur) * (1 - Math.exp(-12 * Math.max(0.008, cmd.dt)));
        animTime += cmd.dt;

        const cp = Math.cos(pitch), sp = Math.sin(pitch), sy = Math.sin(yaw), cy = Math.cos(yaw);
        const bx = cp * sy, by = sp, bz = cp * cy;
        const rl = Math.hypot(bz, -bx) || 1;
        const rx = bz / rl, ry = 0, rz = -bx / rl;
        const ux = by * rz - bz * ry, uy = bz * rx - bx * rz, uz = bx * ry - by * rx;
        const ex = tx + bx * dist, ey = ty + by * dist, ez = tz + bz * dist;
        const view = new Float32Array([
          rx, ux, bx, 0, ry, uy, by, 0, rz, uz, bz, 0,
          -(rx*ex+ry*ey+rz*ez), -(ux*ex+uy*ey+uz*ez), -(bx*ex+by*ey+bz*ez), 1
        ]);
        const f = 1 / Math.tan(DEFAULT_FOV * 0.5), near = radius * 0.04, far = dist + radius * 8, nf = 1 / (near - far);
        const proj = new Float32Array([f / (cmd.aspect || 1.5),0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
        const vp = m4Mul(proj, view);

        frameView.setUint32(0, MAGIC_XUF1, true);
        frameView.setUint32(4, parts.length, true);
        for (let i = 0; i < 16; i++) {
          frameView.setFloat32(8 + i * 4, vp[i], true);
          frameView.setFloat32(72 + i * 4, view[i], true);
        }
        frameView.setFloat32(136, ex, true);
        frameView.setFloat32(140, ey, true);
        frameView.setFloat32(144, ez, true);
        frameView.setFloat32(148, 1 + 0.16 * Math.sin(animTime * 3.4), true);
        frameView.setFloat32(152, yaw, true);
        frameView.setFloat32(156, pitch, true);
        frameView.setFloat32(160, dist, true);
        frameView.setFloat32(164, explodeCur, true);
        let vv = 0, vt = 0;
        for (let i = 0; i < parts.length; i++) {
          const pt = parts[i];
          const hidden = ((cmd.hiddenCatMask >> pt.category) & 1) !== 0 || (i < 31 && ((cmd.hiddenPartMask >> i) & 1) !== 0);
          const pfo = FRAME_HEADER_BYTES + i * FRAME_PART_BYTES;
          frameView.setFloat32(pfo, hidden ? 0 : 1, true);
          frameView.setFloat32(pfo + 4, i === cmd.selectedPart ? 1 : (i === cmd.hoveredPart ? 0.45 : 0), true);
          if (!hidden) { vv += pt.vertexCount; vt += pt.triangleCount; }
          const bm = pt._baseMat;
          const dx = (pt.center[0] - center[0]) * 1.4 * explodeCur;
          const dy = (pt.center[1] - center[1]) * 1.4 * explodeCur;
          const dz = (pt.category === 0 ? 0.6 * radius : (pt.center[2] - center[2]) * 1.6) * explodeCur;
          for (let k = 0; k < 16; k++) frameView.setFloat32(pfo + 8 + k * 4, bm[k], true);
          frameView.setFloat32(pfo + 8 + 48, bm[12] + dx, true);
          frameView.setFloat32(pfo + 8 + 52, bm[13] + dy, true);
          frameView.setFloat32(pfo + 8 + 56, bm[14] + dz, true);
          const sInv = 1 / (Math.hypot(bm[0], bm[1], bm[2]) || 1);
          const n3 = [bm[0]*sInv,bm[1]*sInv,bm[2]*sInv, bm[4]*sInv,bm[5]*sInv,bm[6]*sInv, bm[8]*sInv,bm[9]*sInv,bm[10]*sInv];
          for (let k = 0; k < 9; k++) frameView.setFloat32(pfo + 72 + k * 4, n3[k], true);
          frameView.setFloat32(pfo + 108, Math.hypot(dx, dy, dz), true);
        }
        frameView.setUint32(168, vv, true);
        frameView.setUint32(172, vt, true);
        return { frameView, frameBytes: new Uint8Array(frameBuf), stepMs: performance.now() - s0 };
      },
      pick() { return 9999; }
    };
  }

  /* WebGL2 Shaders: PBR + Clearcoat + Specular + Tangent Normal Map + Vertex Color + Emissive LED + Skeletal Skinning */
  const VERT_SRC = `#version 300 es
precision highp float;
layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec3 a_norm;
layout(location = 2) in vec2 a_uv;
layout(location = 3) in vec4 a_tan;
layout(location = 4) in vec3 a_color;
layout(location = 5) in uvec4 a_joints;
layout(location = 6) in vec4 a_weights;

uniform mat4 u_viewProj;
uniform mat4 u_world;
uniform mat3 u_normalMat;
uniform mat4 u_joints[32];
uniform int u_skinned;

out vec3 v_worldPos;
out vec3 v_normal;
out vec3 v_tangent;
out float v_tanSign;
out vec2 v_uv;
out vec3 v_color;

void main() {
  vec4 localPos = vec4(a_pos, 1.0);
  vec3 localNorm = a_norm;
  vec3 localTan = a_tan.xyz;
  if (u_skinned != 0) {
    mat4 skinMat =
      a_weights.x * u_joints[a_joints.x] +
      a_weights.y * u_joints[a_joints.y] +
      a_weights.z * u_joints[a_joints.z] +
      a_weights.w * u_joints[a_joints.w];
    localPos = skinMat * localPos;
    mat3 skinRot = mat3(skinMat);
    localNorm = skinRot * localNorm;
    localTan = skinRot * localTan;
  }
  vec4 wp = u_world * localPos;
  v_worldPos = wp.xyz;
  v_normal = normalize(u_normalMat * localNorm);
  v_tangent = normalize(u_normalMat * localTan);
  v_tanSign = a_tan.w;
  v_uv = a_uv;
  v_color = a_color;
  gl_Position = u_viewProj * wp;
}
`;

  const FULL_FRAG_SRC = `#version 300 es
precision highp float;

in vec3 v_worldPos;
in vec3 v_normal;
in vec3 v_tangent;
in float v_tanSign;
in vec2 v_uv;
in vec3 v_color;

uniform vec3 u_cameraPos;
uniform vec4 u_baseColor;
uniform vec4 u_pbrParams;      // x=metallic, y=roughness, z=specular, w=normalScale
uniform vec4 u_clearcoat;      // x=clearcoat, y=clearcoatRoughness, z=emissiveStrength, w=highlight
uniform vec3 u_emissiveFactor;
uniform ivec4 u_texFlags;      // x=hasBaseTex, y=hasNormalTex, z=hasEmissiveTex, w=hasVertexColor
uniform int u_renderMode;      // 0=PBR, 1=Clay, 2=Normals, 3=Wireframe
uniform float u_ledPulse;
uniform float u_darkTheme;

uniform sampler2D u_baseTex;
uniform sampler2D u_normalTex;
uniform sampler2D u_emissiveTex;

out vec4 outColor;

const float PI = 3.14159265359;

float D_GGX(float NoH, float a) {
  float a2 = a * a;
  float f = (NoH * a2 - NoH) * NoH + 1.0;
  return a2 / max(PI * f * f, 1e-6);
}

float V_SmithGGX(float NoV, float NoL, float a) {
  float a2 = a * a;
  float gv = NoL * sqrt(NoV * NoV * (1.0 - a2) + a2);
  float gl = NoV * sqrt(NoL * NoL * (1.0 - a2) + a2);
  return 0.5 / max(gv + gl, 1e-5);
}

vec3 F_Schlick(float u, vec3 f0) {
  float f = pow(clamp(1.0 - u, 0.0, 1.0), 5.0);
  return f0 + (1.0 - f0) * f;
}

vec3 studioEnv(vec3 R, float rough) {
  float y = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 skyTop = mix(vec3(0.92, 0.94, 0.99), vec3(0.34, 0.37, 0.46), u_darkTheme * 0.55);
  vec3 horizon = mix(vec3(0.75, 0.77, 0.82), vec3(0.19, 0.20, 0.25), u_darkTheme * 0.55);
  vec3 ground = mix(vec3(0.38, 0.36, 0.39), vec3(0.07, 0.07, 0.09), u_darkTheme * 0.65);
  vec3 env = mix(ground, horizon, smoothstep(0.0, 0.48, y));
  env = mix(env, skyTop, smoothstep(0.48, 1.0, y));

  float softSharp = mix(46.0, 3.2, clamp(rough * 1.3, 0.0, 1.0));
  vec3 sb1 = normalize(vec3(0.52, 0.74, 0.42));
  vec3 sb2 = normalize(vec3(-0.66, 0.50, 0.55));
  vec3 sb3 = normalize(vec3(0.05, 0.38, -0.92));
  env += vec3(1.65, 1.58, 1.50) * pow(max(dot(R, sb1), 0.0), softSharp) * (1.0 - rough * 0.62);
  env += vec3(0.84, 0.92, 1.16) * pow(max(dot(R, sb2), 0.0), softSharp * 0.75) * (1.0 - rough * 0.62);
  env += vec3(1.05, 0.48, 0.58) * pow(max(dot(R, sb3), 0.0), softSharp * 0.60) * (1.0 - rough * 0.68);
  return env;
}

vec3 evalDirectLight(
  vec3 L, vec3 radiance, vec3 N, vec3 V, float NoV,
  vec3 diffuseColor, vec3 f0, float alpha, float cc, float ccAlpha
) {
  float NoL = max(dot(N, L), 0.0);
  if (NoL <= 0.0) return vec3(0.0);
  vec3 H = normalize(V + L);
  float NoH = max(dot(N, H), 0.0);
  float VoH = max(dot(V, H), 0.0);

  float D = D_GGX(NoH, alpha);
  float Vis = V_SmithGGX(NoV, NoL, alpha);
  vec3 F = F_Schlick(VoH, f0);
  vec3 spec = D * Vis * F;
  vec3 diff = (1.0 - F) * diffuseColor / PI;

  float ccSpec = 0.0;
  float ccF = 0.0;
  if (cc > 0.001) {
    float Dc = D_GGX(NoH, ccAlpha);
    float Vc = V_SmithGGX(NoV, NoL, ccAlpha);
    ccF = (0.04 + 0.96 * pow(clamp(1.0 - VoH, 0.0, 1.0), 5.0)) * cc;
    ccSpec = Dc * Vc * ccF;
  }

  return ((diff + spec) * (1.0 - ccF) + vec3(ccSpec)) * radiance * NoL;
}

vec3 acesToneMap(vec3 x) {
  const float a = 2.51;
  const float b = 0.03;
  const float c = 2.43;
  const float d = 0.59;
  const float e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
  if (u_renderMode == 3) {
    vec3 wf = mix(vec3(0.75, 0.10, 0.22), vec3(1.0, 0.36, 0.48), u_darkTheme);
    if (u_clearcoat.w > 0.2) wf = vec3(1.0, 0.74, 0.20);
    outColor = vec4(wf, 1.0);
    return;
  }

  vec3 N = normalize(v_normal);
  if (!gl_FrontFacing) N = -N;

  if (u_texFlags.y == 1 && u_renderMode != 1) {
    vec3 T = v_tangent - N * dot(N, v_tangent);
    float tLen = length(T);
    if (tLen > 1e-4) {
      T /= tLen;
      vec3 B = cross(N, T) * (abs(v_tanSign) < 0.1 ? 1.0 : sign(v_tanSign));
      vec3 mapN = texture(u_normalTex, v_uv).xyz * 2.0 - 1.0;
      mapN.xy *= u_pbrParams.w;
      N = normalize(T * mapN.x + B * mapN.y + N * mapN.z);
    }
  }

  if (u_renderMode == 2) {
    outColor = vec4(N * 0.5 + 0.5, 1.0);
    return;
  }

  vec3 baseCol = u_baseColor.rgb;
  float metallic = clamp(u_pbrParams.x, 0.0, 1.0);
  float roughness = clamp(u_pbrParams.y, 0.05, 1.0);
  float specWeight = clamp(u_pbrParams.z, 0.0, 1.0);
  float cc = clamp(u_clearcoat.x, 0.0, 1.0);
  float ccRough = clamp(u_clearcoat.y, 0.05, 1.0);

  if (u_renderMode == 1) {
    // Sculptor's matte clay turntable mode
    baseCol = vec3(0.84, 0.83, 0.81);
    metallic = 0.0;
    roughness = 0.54;
    specWeight = 0.38;
    cc = 0.0;
  } else {
    if (u_texFlags.x == 1) {
      baseCol *= texture(u_baseTex, v_uv).rgb;
    }
    if (u_texFlags.w == 1) {
      baseCol *= v_color;
    }
  }

  vec3 V = normalize(u_cameraPos - v_worldPos);
  float NoV = max(dot(N, V), 1e-4);
  vec3 R = reflect(-V, N);

  vec3 dielectricF0 = vec3(0.08 * specWeight);
  vec3 f0 = mix(dielectricF0, baseCol, metallic);
  vec3 diffuseColor = baseCol * (1.0 - metallic);
  float alpha = roughness * roughness;
  float ccAlpha = ccRough * ccRough;

  // 3-point studio lighting
  vec3 L1 = normalize(vec3(0.55, 0.72, 0.62));
  vec3 L2 = normalize(vec3(-0.72, 0.42, 0.54));
  vec3 L3 = normalize(vec3(0.08, 0.46, -0.88));

  vec3 color = vec3(0.0);
  color += evalDirectLight(L1, vec3(2.55, 2.48, 2.40), N, V, NoV, diffuseColor, f0, alpha, cc, ccAlpha);
  color += evalDirectLight(L2, vec3(1.18, 1.28, 1.50), N, V, NoV, diffuseColor, f0, alpha, cc, ccAlpha);
  color += evalDirectLight(L3, vec3(1.35, 0.92, 1.04), N, V, NoV, diffuseColor, f0, alpha, cc, ccAlpha);

  // Studio environment IBL (diffuse hemisphere + rough specular + clearcoat)
  float hemi = N.y * 0.5 + 0.5;
  vec3 ambIrr = mix(vec3(0.24, 0.22, 0.25), vec3(0.62, 0.65, 0.72), hemi);
  vec3 kS = F_Schlick(NoV, f0);
  vec3 kD = (1.0 - kS) * (1.0 - metallic);
  vec3 iblDiff = diffuseColor * ambIrr * kD * 0.58;
  vec3 iblSpec = studioEnv(R, roughness) * (kS * (1.0 - roughness * 0.42)) * 0.52;

  float ccEnvF = cc * (0.04 + 0.96 * pow(clamp(1.0 - NoV, 0.0, 1.0), 5.0));
  vec3 iblCc = studioEnv(R, ccRough) * ccEnvF * 0.72;
  color += (iblDiff + iblSpec) * (1.0 - ccEnvF) + iblCc;

  // Emissive >< LED chevrons & eye-patch neon spill driven by Xu WASM led_pulse
  if (u_renderMode == 0) {
    vec3 em = u_emissiveFactor;
    if (u_texFlags.z == 1) {
      vec3 texEm = texture(u_emissiveTex, v_uv).rgb;
      em = max(em, vec3(1.0)) * texEm;
    }
    color += em * u_clearcoat.z * u_ledPulse;
  }

  // Interactive part selection / hover Fresnel aura
  if (u_clearcoat.w > 0.01) {
    float rim = pow(clamp(1.0 - NoV, 0.0, 1.0), 2.6);
    vec3 hlCol = vec3(1.0, 0.26, 0.38);
    color += hlCol * rim * u_clearcoat.w * 1.15 + hlCol * u_clearcoat.w * 0.08;
  }

  vec3 mapped = acesToneMap(color);
  mapped = pow(mapped, vec3(1.0 / 2.2));
  outColor = vec4(mapped, u_baseColor.a);
}
`;

  const FLOOR_VERT = `#version 300 es
precision highp float;
layout(location = 0) in vec2 a_quad;
uniform mat4 u_viewProj;
uniform vec3 u_floorCenter;
uniform float u_floorRadius;
out vec2 v_local;
void main() {
  v_local = a_quad;
  vec3 wp = vec3(u_floorCenter.x + a_quad.x * u_floorRadius, u_floorCenter.y, u_floorCenter.z + a_quad.y * u_floorRadius);
  gl_Position = u_viewProj * vec4(wp, 1.0);
}
`;

  const FLOOR_FRAG = `#version 300 es
precision highp float;
in vec2 v_local;
uniform float u_darkTheme;
uniform float u_explode;
out vec4 outColor;
void main() {
  float r = length(v_local);
  if (r > 1.0) discard;
  float contact = exp(-r * r * 6.8) * mix(0.30, 0.56, u_darkTheme) * (1.0 - u_explode * 0.45);
  float ring = smoothstep(0.012, 0.0, abs(r - 0.72)) * mix(0.10, 0.20, u_darkTheme);
  float ring2 = smoothstep(0.008, 0.0, abs(r - 0.94)) * mix(0.06, 0.12, u_darkTheme);
  vec3 ringCol = mix(vec3(0.75, 0.10, 0.22), vec3(0.95, 0.26, 0.38), u_darkTheme);
  float alpha = clamp(contact + ring + ring2, 0.0, 0.72);
  vec3 col = mix(vec3(0.04, 0.04, 0.06), ringCol, clamp((ring + ring2) / max(alpha, 1e-4), 0.0, 1.0));
  outColor = vec4(col, alpha);
}
`;

  function compileProgram(gl, vsSrc, fsSrc) {
    function makeShader(type, src) {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        const log = gl.getShaderInfoLog(sh);
        gl.deleteShader(sh);
        throw new Error("GLSL compile error: " + log);
      }
      return sh;
    }
    const vs = makeShader(gl.VERTEX_SHADER, vsSrc);
    const fs = makeShader(gl.FRAGMENT_SHADER, fsSrc);
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      throw new Error("GLSL link error: " + gl.getProgramInfoLog(prog));
    }
    return prog;
  }

  async function decodeEmbeddedTextures(gl, glbBuffer, images, linearMask) {
    const anisoExt = gl.getExtension("EXT_texture_filter_anisotropic") ||
      gl.getExtension("WEBKIT_EXT_texture_filter_anisotropic");
    const maxAniso = anisoExt ? Math.min(8, gl.getParameter(anisoExt.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) : 1;

    // 1x1 neutral fallback texture
    const fallbackTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, fallbackTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255]));

    const decoded = await Promise.all(images.map(async (im, idx) => {
      if (!im || im.byteLength <= 0) return fallbackTex;
      const slice = new Uint8Array(glbBuffer, im.byteOffset, im.byteLength);
      const blob = new Blob([slice], { type: im.mimeType || "image/png" });
      let source = null;
      if (typeof createImageBitmap === "function") {
        try {
          source = await createImageBitmap(blob, {
            premultiplyAlpha: "none",
            colorSpaceConversion: "none"
          });
        } catch (_e) {
          source = await createImageBitmap(blob);
        }
      } else {
        source = await new Promise((resolve, reject) => {
          const url = URL.createObjectURL(blob);
          const img = new Image();
          img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
          img.onerror = (e) => { URL.revokeObjectURL(url); reject(e); };
          img.src = url;
        });
      }

      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      const isLinear = linearMask.has(idx);
      const internalFmt = isLinear ? gl.RGBA8 : gl.SRGB8_ALPHA8;
      gl.texImage2D(gl.TEXTURE_2D, 0, internalFmt, gl.RGBA, gl.UNSIGNED_BYTE, source);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
      if (anisoExt && maxAniso > 1) {
        gl.texParameterf(gl.TEXTURE_2D, anisoExt.TEXTURE_MAX_ANISOTROPY_EXT, maxAniso);
      }
      if (source && typeof source.close === "function") source.close();
      return tex;
    }));
    return { textures: decoded, fallbackTex };
  }

  function createGpuParts(gl, glbBuffer, manifest, skinBindings) {
    const rawU8 = new Uint8Array(glbBuffer);
    const dv = new DataView(glbBuffer);

    return manifest.parts.map((pt) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const buffers = [];

      function bindAttr(loc, spec, dim) {
        const [off, stride] = spec;
        if (off < 0) {
          gl.disableVertexAttribArray(loc);
          return false;
        }
        const byteSpan = (pt.vertexCount - 1) * stride + dim * 4;
        const vbo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, rawU8.subarray(off, off + byteSpan), gl.STATIC_DRAW);
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, dim, gl.FLOAT, false, stride, 0);
        buffers.push(vbo);
        return true;
      }

      bindAttr(0, pt.pos, 3);
      if (!bindAttr(1, pt.norm, 3)) gl.vertexAttrib3f(1, 0, 1, 0);
      if (!bindAttr(2, pt.uv, 2)) gl.vertexAttrib2f(2, 0, 0);
      if (!bindAttr(3, pt.tan, 4)) gl.vertexAttrib4f(3, 1, 0, 0, 1);

      let hasVertexColor = false;
      if (pt.col && pt.col[0] >= 0 && pt.col[2] >= 3) {
        hasVertexColor = bindAttr(4, [pt.col[0], pt.col[1]], 3);
      }
      if (!hasVertexColor) {
        gl.disableVertexAttribArray(4);
        gl.vertexAttrib3f(4, 1, 1, 1);
      }

      const sb = skinBindings ? skinBindings.get(pt.pos[0]) : null;
      let isSkinned = false;
      let jVbo = null, jGlType = gl.UNSIGNED_SHORT, jStride = 8;
      let wVbo = null, wGlType = gl.FLOAT, wNorm = false, wStride = 16;
      if (sb && sb.skinned) {
        const [jOff, jStr, jDim, _jc, jType] = sb.joints;
        const [wOff, wStr, wDim, _wc, wType] = sb.weights;
        if (jOff >= 0 && wOff >= 0) {
          const jBpe = jType === 5121 ? 1 : 2;
          jGlType = jType === 5121 ? gl.UNSIGNED_BYTE : gl.UNSIGNED_SHORT;
          jStride = jStr || jDim * jBpe;
          const jSpan = (pt.vertexCount - 1) * jStride + jDim * jBpe;
          jVbo = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, jVbo);
          gl.bufferData(gl.ARRAY_BUFFER, rawU8.subarray(jOff, jOff + jSpan), gl.STATIC_DRAW);
          gl.enableVertexAttribArray(5);
          gl.vertexAttribIPointer(5, 4, jGlType, jStride, 0);
          buffers.push(jVbo);

          const wBpe = wType === 5126 ? 4 : (wType === 5123 ? 2 : 1);
          wGlType = wType === 5126 ? gl.FLOAT : (wType === 5123 ? gl.UNSIGNED_SHORT : gl.UNSIGNED_BYTE);
          wNorm = wType !== 5126;
          wStride = wStr || wDim * wBpe;
          const wSpan = (pt.vertexCount - 1) * wStride + wDim * wBpe;
          wVbo = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, wVbo);
          gl.bufferData(gl.ARRAY_BUFFER, rawU8.subarray(wOff, wOff + wSpan), gl.STATIC_DRAW);
          gl.enableVertexAttribArray(6);
          gl.vertexAttribPointer(6, 4, wGlType, wNorm, wStride, 0);
          buffers.push(wVbo);
          isSkinned = true;
        }
      }
      if (!isSkinned) {
        gl.disableVertexAttribArray(5);
        gl.vertexAttribI4ui(5, 0, 0, 0, 0);
        gl.disableVertexAttribArray(6);
        gl.vertexAttrib4f(6, 1, 0, 0, 0);
      }

      let ebo = null;
      let glIndexType = gl.UNSIGNED_SHORT;
      let indexArray = null;
      if (pt.indexCount > 0 && pt.idxOff >= 0) {
        const bpe = pt.indexType === 5125 ? 4 : (pt.indexType === 5121 ? 1 : 2);
        glIndexType = pt.indexType === 5125 ? gl.UNSIGNED_INT : (pt.indexType === 5121 ? gl.UNSIGNED_BYTE : gl.UNSIGNED_SHORT);
        ebo = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebo);
        const sub = rawU8.subarray(pt.idxOff, pt.idxOff + pt.indexCount * bpe);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, sub, gl.STATIC_DRAW);
        buffers.push(ebo);
        indexArray = { off: pt.idxOff, count: pt.indexCount, type: pt.indexType };
      }
      gl.bindVertexArray(null);

      let wireVao = null;
      let wireCount = 0;

      function ensureWireVao() {
        if (wireVao) return;
        wireVao = gl.createVertexArray();
        gl.bindVertexArray(wireVao);
        // Reuse position VBO (buffers[0])
        gl.bindBuffer(gl.ARRAY_BUFFER, buffers[0]);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, pt.pos[1], 0);
        gl.disableVertexAttribArray(1);
        gl.vertexAttrib3f(1, 0, 1, 0);
        gl.disableVertexAttribArray(2);
        gl.disableVertexAttribArray(3);
        gl.disableVertexAttribArray(4);
        if (isSkinned) {
          gl.bindBuffer(gl.ARRAY_BUFFER, jVbo);
          gl.enableVertexAttribArray(5);
          gl.vertexAttribIPointer(5, 4, jGlType, jStride, 0);
          gl.bindBuffer(gl.ARRAY_BUFFER, wVbo);
          gl.enableVertexAttribArray(6);
          gl.vertexAttribPointer(6, 4, wGlType, wNorm, wStride, 0);
        } else {
          gl.disableVertexAttribArray(5);
          gl.vertexAttribI4ui(5, 0, 0, 0, 0);
          gl.disableVertexAttribArray(6);
          gl.vertexAttrib4f(6, 1, 0, 0, 0);
        }

        const triCount = pt.triangleCount;
        const lines = new Uint32Array(triCount * 6);
        let w = 0;
        if (indexArray) {
          for (let t = 0; t < triCount; t++) {
            let i0, i1, i2;
            const base = indexArray.off;
            if (indexArray.type === 5125) {
              i0 = dv.getUint32(base + (t * 3) * 4, true);
              i1 = dv.getUint32(base + (t * 3 + 1) * 4, true);
              i2 = dv.getUint32(base + (t * 3 + 2) * 4, true);
            } else if (indexArray.type === 5121) {
              i0 = dv.getUint8(base + t * 3);
              i1 = dv.getUint8(base + t * 3 + 1);
              i2 = dv.getUint8(base + t * 3 + 2);
            } else {
              i0 = dv.getUint16(base + (t * 3) * 2, true);
              i1 = dv.getUint16(base + (t * 3 + 1) * 2, true);
              i2 = dv.getUint16(base + (t * 3 + 2) * 2, true);
            }
            lines[w++] = i0; lines[w++] = i1;
            lines[w++] = i1; lines[w++] = i2;
            lines[w++] = i2; lines[w++] = i0;
          }
        } else {
          for (let t = 0; t < triCount; t++) {
            const b = t * 3;
            lines[w++] = b; lines[w++] = b + 1;
            lines[w++] = b + 1; lines[w++] = b + 2;
            lines[w++] = b + 2; lines[w++] = b;
          }
        }
        const webo = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, webo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, lines, gl.STATIC_DRAW);
        buffers.push(webo);
        wireCount = lines.length;
        gl.bindVertexArray(null);
      }

      return {
        meta: pt,
        vao,
        skinned: isSkinned,
        hasVertexColor,
        indexCount: pt.indexCount,
        glIndexType,
        ensureWireVao,
        getWireVao: () => wireVao,
        getWireCount: () => wireCount
      };
    });
  }

  function formatInt(n) {
    return Number(n || 0).toLocaleString();
  }

  async function bootMascotStudio(rootEl) {
    const canvas = rootEl.querySelector("[data-mascot-canvas]");
    const statusEl = rootEl.querySelector("[data-mascot-status]");
    const overlayEl = rootEl.querySelector("[data-mascot-overlay]");
    if (!canvas) return;

    const scriptEl = findScriptEl();
    const wasmAvailable = scriptEl?.dataset.mascotWasmAvailable !== "false";
    const wasmUrl = scriptEl?.dataset.mascotWasmSrc || rootEl.dataset.wasmSrc || "/xu-mascot-3d.wasm";
    const params = new URLSearchParams(window.location.search);
    const modelKey = params.get("model") === "run" ? "run" : "hug";
    const glbHugUrl = scriptEl?.dataset.mascotGlbSrc || rootEl.dataset.glbSrc || "/models/xu_panda_totem_cradle_hug_v9.glb";
    const glbRunUrl = scriptEl?.dataset.mascotGlbRunSrc || rootEl.dataset.glbRunSrc || "/models/xu_panda_cub_run_v8.glb";
    const glbUrl = modelKey === "run" ? glbRunUrl : glbHugUrl;

    rootEl.querySelectorAll("[data-mascot-model]").forEach((btn) => {
      const targetKey = btn.dataset.mascotModel === "run" ? "run" : "hug";
      const active = targetKey === modelKey;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
      btn.addEventListener("click", () => {
        if (targetKey === modelKey) return;
        const nextUrl = new URL(window.location.href);
        if (targetKey === "run") {
          nextUrl.searchParams.set("model", "run");
        } else {
          nextUrl.searchParams.delete("model");
        }
        window.location.assign(nextUrl.toString());
      });
    });

    const gl = canvas.getContext("webgl2", {
      alpha: true,
      antialias: true,
      depth: true,
      powerPreference: "high-performance",
      premultipliedAlpha: false
    });
    if (!gl) {
      if (statusEl) statusEl.textContent = rootEl.dataset.msgNoWebgl || "WebGL2 not supported";
      return;
    }

    try {
      const glbResp = await fetch(glbUrl, { credentials: "same-origin" });
      if (!glbResp.ok) throw new Error("GLB HTTP " + glbResp.status);
      const glbBuffer = await glbResp.arrayBuffer();
      const parsedGlb = parseGlbContainer(glbBuffer);
      const skinBindings = buildSkinBindingMap(parsedGlb.gltf, parsedGlb.binOff);
      const skinAnimator = createSkinAnimator(parsedGlb.gltf, parsedGlb.dv, parsedGlb.binOff);

      let runtime = null;
      if (wasmAvailable) {
        try {
          runtime = await createXuMascotWasmRuntime(wasmUrl, glbBuffer);
        } catch (wasmErr) {
          console.warn("[xu-mascot-3d] WASM runtime unavailable, falling back to WebGL2 preview:", wasmErr);
        }
      }
      if (!runtime) {
        runtime = createJsFallbackRuntime(glbBuffer, parsedGlb);
      }

      const manifest = runtime.manifest;
      const linearMask = new Set();
      for (const m of manifest.materials) {
        if (m.normalTex >= 0) linearMask.add(m.normalTex);
      }

      const [{ textures, fallbackTex }, pbrProg, floorProg] = await Promise.all([
        decodeEmbeddedTextures(gl, glbBuffer, manifest.images, linearMask),
        Promise.resolve(compileProgram(gl, VERT_SRC, FULL_FRAG_SRC)),
        Promise.resolve(compileProgram(gl, FLOOR_VERT, FLOOR_FRAG))
      ]);
      const gpuParts = createGpuParts(gl, glbBuffer, manifest, skinBindings);

      // Floor contact shadow quad
      const floorVao = gl.createVertexArray();
      gl.bindVertexArray(floorVao);
      const floorVbo = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, floorVbo);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 8, 0);
      gl.bindVertexArray(null);

      const u = {
        viewProj: gl.getUniformLocation(pbrProg, "u_viewProj"),
        world: gl.getUniformLocation(pbrProg, "u_world"),
        normalMat: gl.getUniformLocation(pbrProg, "u_normalMat"),
        joints: gl.getUniformLocation(pbrProg, "u_joints[0]") || gl.getUniformLocation(pbrProg, "u_joints"),
        skinned: gl.getUniformLocation(pbrProg, "u_skinned"),
        cameraPos: gl.getUniformLocation(pbrProg, "u_cameraPos"),
        baseColor: gl.getUniformLocation(pbrProg, "u_baseColor"),
        pbrParams: gl.getUniformLocation(pbrProg, "u_pbrParams"),
        clearcoat: gl.getUniformLocation(pbrProg, "u_clearcoat"),
        emissiveFactor: gl.getUniformLocation(pbrProg, "u_emissiveFactor"),
        texFlags: gl.getUniformLocation(pbrProg, "u_texFlags"),
        renderMode: gl.getUniformLocation(pbrProg, "u_renderMode"),
        ledPulse: gl.getUniformLocation(pbrProg, "u_ledPulse"),
        darkTheme: gl.getUniformLocation(pbrProg, "u_darkTheme"),
        baseTex: gl.getUniformLocation(pbrProg, "u_baseTex"),
        normalTex: gl.getUniformLocation(pbrProg, "u_normalTex"),
        emissiveTex: gl.getUniformLocation(pbrProg, "u_emissiveTex")
      };
      const fu = {
        viewProj: gl.getUniformLocation(floorProg, "u_viewProj"),
        floorCenter: gl.getUniformLocation(floorProg, "u_floorCenter"),
        floorRadius: gl.getUniformLocation(floorProg, "u_floorRadius"),
        darkTheme: gl.getUniformLocation(floorProg, "u_darkTheme"),
        explode: gl.getUniformLocation(floorProg, "u_explode")
      };

      // Interactive state fed into Xu WASM each frame
      const uiState = {
        orbitDx: 0,
        orbitDy: 0,
        panDx: 0,
        panDy: 0,
        zoomDelta: 0,
        explodeTarget: 0,
        turntableSpeed: 0.36,
        breathingAmp: 1.0,
        hiddenCatMask: 0,
        hiddenPartMask: 0,
        selectedPart: -1,
        hoveredPart: -1,
        presetCmd: 0,
        renderMode: 0,
        dragging: false,
        anim: skinAnimator && skinAnimator.clipNames.includes("Stand") ? "Stand" : "",
        animSpeed: 1.0
      };
      let animClock = 0;

      // Populate telemetry & part list UI
      const badgeEngine = rootEl.querySelector("[data-mascot-engine]");
      const statHeap = rootEl.querySelector("[data-mascot-heap]");
      const statStep = rootEl.querySelector("[data-mascot-step-ms]");
      const statFps = rootEl.querySelector("[data-mascot-fps]");
      const statMesh = rootEl.querySelector("[data-mascot-mesh-stats]");
      const explodeSlider = rootEl.querySelector("[data-mascot-explode]");
      const explodeVal = rootEl.querySelector("[data-mascot-explode-val]");
      const explodeBtn = rootEl.querySelector("[data-mascot-explode-toggle]");
      const turntableBtn = rootEl.querySelector("[data-mascot-turntable]");
      const breathingBtn = rootEl.querySelector("[data-mascot-breathing]");
      const partsListEl = rootEl.querySelector("[data-mascot-parts-list]");
      const inspectorEl = rootEl.querySelector("[data-mascot-inspector]");
      const pickedHudEl = rootEl.querySelector("[data-mascot-picked-hud]");

      if (badgeEngine) {
        badgeEngine.textContent = runtime.mode === "wasm"
          ? (rootEl.dataset.msgWasmActive || "Xu AOT WASM · wasm32-wasi · 0 GC")
          : (rootEl.dataset.msgJsFallback || "WebGL2 Preview");
        badgeEngine.dataset.engineMode = runtime.mode;
      }
      if (statMesh) {
        statMesh.textContent = `${formatInt(manifest.totalVertices)} V · ${formatInt(manifest.totalTriangles)} ▲`;
      }
      const modelCodeEl = rootEl.querySelector(".mascot-gesture-bar code");
      if (modelCodeEl && modelKey === "run") {
        modelCodeEl.textContent = `xu_panda_cub_run_v8.glb · ${formatInt(manifest.totalVertices)} V · ${formatInt(manifest.totalTriangles)} ▲`;
      }
      if (overlayEl) {
        overlayEl.hidden = true;
      }

      const catLabels = (rootEl.dataset.catLabels || "Cradle,Head & Body,LED Eyes,Paws & Pads,Details").split(",");

      function updateInspector() {
        if (!inspectorEl) return;
        const idx = uiState.selectedPart;
        if (idx < 0 || idx >= manifest.parts.length) {
          inspectorEl.innerHTML = `<div class="mascot-inspector-empty">${rootEl.dataset.msgClickHint || "Click any part on the 3D panda to inspect its GLB mesh & PBR material via Xu WASM."}</div>`;
          if (pickedHudEl) pickedHudEl.hidden = true;
          return;
        }
        const pt = manifest.parts[idx];
        const mt = manifest.materials[pt.material] || manifest.materials[0];
        const bc = mt.baseColor || [1, 1, 1, 1];
        const swatch = `rgb(${Math.round(Math.pow(bc[0], 1/2.2)*255)}, ${Math.round(Math.pow(bc[1], 1/2.2)*255)}, ${Math.round(Math.pow(bc[2], 1/2.2)*255)})`;
        const catName = catLabels[pt.category] || ("Group " + pt.category);
        if (pickedHudEl) {
          pickedHudEl.hidden = false;
          pickedHudEl.textContent = `#${pt.index} · ${pt.name}`;
        }
        inspectorEl.innerHTML = `
          <div class="mascot-insp-head">
            <span class="mascot-swatch" style="background:${swatch}"></span>
            <div>
              <strong class="mascot-insp-title">${pt.name}</strong>
              <span class="mascot-insp-sub">${catName} · Node #${pt.nodeIndex} · Mesh #${pt.meshIndex}</span>
            </div>
          </div>
          <div class="mascot-insp-grid">
            <div><span>Vertices</span><strong>${formatInt(pt.vertexCount)}</strong></div>
            <div><span>Triangles</span><strong>${formatInt(pt.triangleCount)}</strong></div>
            <div><span>Roughness</span><strong>${mt.roughness.toFixed(2)}</strong></div>
            <div><span>Clearcoat</span><strong>${mt.clearcoat.toFixed(2)}</strong></div>
            <div class="mascot-insp-wide"><span>PBR Material</span><strong>${mt.name}${mt.emissiveTex >= 0 ? " · LED Emissive (" + mt.emissiveStrength.toFixed(2) + "×)" : ""}${mt.normalTex >= 0 ? " · Tangent Normal" : ""}${pt.col[0] >= 0 ? " · COLOR_0" : ""}</strong></div>
          </div>
        `;
      }

      function renderPartsList() {
        if (!partsListEl) return;
        partsListEl.innerHTML = "";
        for (const pt of manifest.parts) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "mascot-part-row" + (uiState.selectedPart === pt.index ? " is-selected" : "");
          btn.dataset.partIndex = String(pt.index);
          const hidden = ((uiState.hiddenCatMask >> pt.category) & 1) !== 0 || (pt.index < 31 && ((uiState.hiddenPartMask >> pt.index) & 1) !== 0);
          if (hidden) btn.classList.add("is-hidden");
          btn.innerHTML = `<span class="mascot-part-idx">#${String(pt.index + 1).padStart(2, "0")}</span><span class="mascot-part-name">${pt.name}</span><span class="mascot-part-tris">${formatInt(pt.triangleCount)}▲</span>`;
          btn.addEventListener("click", () => {
            uiState.selectedPart = uiState.selectedPart === pt.index ? -1 : pt.index;
            syncSelectionClasses();
            updateInspector();
          });
          btn.addEventListener("pointerenter", () => { uiState.hoveredPart = pt.index; });
          btn.addEventListener("pointerleave", () => { if (uiState.hoveredPart === pt.index) uiState.hoveredPart = -1; });
          partsListEl.appendChild(btn);
        }
      }

      function syncSelectionClasses() {
        if (!partsListEl) return;
        for (const row of partsListEl.querySelectorAll(".mascot-part-row")) {
          const idx = Number(row.dataset.partIndex);
          row.classList.toggle("is-selected", idx === uiState.selectedPart);
          const pt = manifest.parts[idx];
          const hidden = pt && (((uiState.hiddenCatMask >> pt.category) & 1) !== 0 || (idx < 31 && ((uiState.hiddenPartMask >> idx) & 1) !== 0));
          row.classList.toggle("is-hidden", !!hidden);
        }
      }

      renderPartsList();
      updateInspector();

      // Wire UI Controls
      rootEl.querySelectorAll("[data-mascot-preset]").forEach((btn) => {
        btn.addEventListener("click", () => {
          uiState.presetCmd = Number(btn.dataset.mascotPreset) || 1;
          rootEl.querySelectorAll("[data-mascot-preset]").forEach((b) => b.classList.toggle("is-active", b === btn));
        });
      });

      rootEl.querySelectorAll("[data-mascot-mode]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const mode = Number(btn.dataset.mascotMode) || 0;
          if (mode === 3) {
            for (const gp of gpuParts) gp.ensureWireVao();
          }
          uiState.renderMode = mode;
          rootEl.querySelectorAll("[data-mascot-mode]").forEach((b) => b.classList.toggle("is-active", b === btn));
        });
      });

      function setExplode(val) {
        const clamped = Math.max(0, Math.min(100, val));
        uiState.explodeTarget = clamped / 100;
        if (explodeSlider) explodeSlider.value = String(clamped);
        if (explodeVal) explodeVal.textContent = Math.round(clamped) + "%";
        if (explodeBtn) explodeBtn.classList.toggle("is-active", clamped > 5);
      }

      if (explodeSlider) {
        explodeSlider.addEventListener("input", () => setExplode(Number(explodeSlider.value)));
      }
      if (explodeBtn) {
        explodeBtn.addEventListener("click", () => setExplode(uiState.explodeTarget > 0.15 ? 0 : 75));
      }
      if (turntableBtn) {
        turntableBtn.addEventListener("click", () => {
          uiState.turntableSpeed = uiState.turntableSpeed > 0 ? 0 : 0.36;
          turntableBtn.classList.toggle("is-active", uiState.turntableSpeed > 0);
          turntableBtn.setAttribute("aria-pressed", String(uiState.turntableSpeed > 0));
        });
      }
      if (breathingBtn) {
        breathingBtn.addEventListener("click", () => {
          uiState.breathingAmp = uiState.breathingAmp > 0 ? 0 : 1.0;
          breathingBtn.classList.toggle("is-active", uiState.breathingAmp > 0);
          breathingBtn.setAttribute("aria-pressed", String(uiState.breathingAmp > 0));
        });
      }

      const animRowEl = rootEl.querySelector("[data-mascot-anim-row]");
      const hasInPlaceAnim = !!(skinAnimator && skinAnimator.clipNames.includes("In Place"));
      if (animRowEl) {
        animRowEl.hidden = !hasInPlaceAnim;
      }

      const animBtns = rootEl.querySelectorAll("[data-mascot-anim]");
      animBtns.forEach((btn) => {
        const isCur = (btn.dataset.mascotAnim || "Stand") === uiState.anim;
        btn.classList.toggle("is-active", isCur);
        btn.setAttribute("aria-pressed", String(isCur));
        btn.addEventListener("click", () => {
          const nextAnim = btn.dataset.mascotAnim || "Stand";
          if (uiState.anim !== nextAnim) {
            uiState.anim = nextAnim;
            animClock = 0;
          }
          animBtns.forEach((b) => {
            const active = b === btn;
            b.classList.toggle("is-active", active);
            b.setAttribute("aria-pressed", String(active));
          });
        });
      });

      const slowmoBtn = rootEl.querySelector("[data-mascot-slowmo]");
      if (slowmoBtn) {
        slowmoBtn.addEventListener("click", () => {
          const isSlow = uiState.animSpeed < 0.5;
          uiState.animSpeed = isSlow ? 1.0 : 0.25;
          slowmoBtn.classList.toggle("is-active", !isSlow);
          slowmoBtn.setAttribute("aria-pressed", String(!isSlow));
        });
      }

      rootEl.querySelectorAll("[data-mascot-cat]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const cat = Number(btn.dataset.mascotCat);
          uiState.hiddenCatMask ^= (1 << cat);
          const visible = ((uiState.hiddenCatMask >> cat) & 1) === 0;
          btn.classList.toggle("is-active", visible);
          btn.setAttribute("aria-pressed", String(visible));
          syncSelectionClasses();
        });
      });

      // Pointer & Touch Orbit / Pan / Pinch-Zoom / 3D Ray-Picking
      const activePointers = new Map();
      let lastPinchDist = 0;
      let downPos = null;
      let movedDist = 0;

      canvas.addEventListener("contextmenu", (e) => e.preventDefault());
      canvas.addEventListener("pointerdown", (e) => {
        canvas.setPointerCapture(e.pointerId);
        activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY, button: e.button });
        uiState.dragging = true;
        if (activePointers.size === 1) {
          downPos = { x: e.clientX, y: e.clientY, button: e.button };
          movedDist = 0;
        } else if (activePointers.size === 2) {
          const pts = Array.from(activePointers.values());
          lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        }
      });

      canvas.addEventListener("pointermove", (e) => {
        const prev = activePointers.get(e.pointerId);
        if (!prev) {
          // Hover picking throttled when not dragging
          return;
        }
        const dx = e.clientX - prev.x;
        const dy = e.clientY - prev.y;
        prev.x = e.clientX;
        prev.y = e.clientY;
        movedDist += Math.hypot(dx, dy);

        if (activePointers.size === 1) {
          if (e.shiftKey || prev.button === 2 || prev.button === 1) {
            uiState.panDx += dx;
            uiState.panDy += dy;
          } else {
            uiState.orbitDx += dx;
            uiState.orbitDy += dy;
          }
        } else if (activePointers.size === 2) {
          const pts = Array.from(activePointers.values());
          const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
          if (lastPinchDist > 0) {
            uiState.zoomDelta += (lastPinchDist - dist) * 2.2;
          }
          lastPinchDist = dist;
          uiState.panDx += dx * 0.5;
          uiState.panDy += dy * 0.5;
        }
      });

      function endPointer(e) {
        const wasSingleClick = activePointers.size === 1 && downPos && downPos.button === 0 && movedDist < 5;
        activePointers.delete(e.pointerId);
        if (activePointers.size === 0) {
          uiState.dragging = false;
        }
        if (wasSingleClick) {
          const rect = canvas.getBoundingClientRect();
          if (rect.width > 0 && rect.height > 0) {
            const ndcX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            const ndcY = 1 - ((e.clientY - rect.top) / rect.height) * 2;
            const aspect = rect.width / rect.height;
            const activeBreathing = uiState.anim === "In Place" ? 0 : uiState.breathingAmp;
            const hit = runtime.pick(ndcX, ndcY, aspect, uiState.hiddenCatMask, uiState.hiddenPartMask, activeBreathing);
            uiState.selectedPart = (hit >= 0 && hit < manifest.parts.length && hit !== uiState.selectedPart) ? hit : -1;
            syncSelectionClasses();
            updateInspector();
            if (uiState.selectedPart >= 0 && partsListEl) {
              const row = partsListEl.querySelector(`[data-part-index="${uiState.selectedPart}"]`);
              if (row) row.scrollIntoView({ block: "nearest", behavior: "smooth" });
            }
          }
        }
      }

      canvas.addEventListener("pointerup", endPointer);
      canvas.addEventListener("pointercancel", endPointer);
      canvas.addEventListener("dblclick", () => {
        uiState.presetCmd = 1;
        setExplode(0);
      });
      canvas.addEventListener("wheel", (e) => {
        e.preventDefault();
        uiState.zoomDelta += e.deltaY;
      }, { passive: false });

      // Reusable typed arrays for zero-GC uniform uploads
      const vpMat = new Float32Array(16);
      const wMat = new Float32Array(16);
      const nMat = new Float32Array(9);
      const floorCenter = new Float32Array([
        manifest.bounds.center[0],
        manifest.bounds.min[1] - manifest.bounds.radius * 0.006,
        manifest.bounds.center[2]
      ]);
      const floorRadius = manifest.bounds.radius * 1.45;

      let lastTime = performance.now();
      let fpsFrames = 0;
      let fpsAccum = 0;
      let smoothStepMs = 0.18;

      function isDarkTheme() {
        const attr = document.documentElement.getAttribute("data-theme");
        if (attr === "dark") return true;
        if (attr === "light") return false;
        return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
      }

      function renderFrame(now) {
        const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
        lastTime = now;

        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const cw = Math.max(1, Math.floor(canvas.clientWidth * dpr));
        const ch = Math.max(1, Math.floor(canvas.clientHeight * dpr));
        if (canvas.width !== cw || canvas.height !== ch) {
          canvas.width = cw;
          canvas.height = ch;
        }
        const aspect = cw / ch;

        const activeBreathing = uiState.anim === "In Place" ? 0 : uiState.breathingAmp;
        animClock += dt * uiState.animSpeed;

        const { frameView, stepMs } = runtime.step({
          dt,
          aspect,
          orbitDx: uiState.orbitDx,
          orbitDy: uiState.orbitDy,
          panDx: uiState.panDx,
          panDy: uiState.panDy,
          zoomDelta: uiState.zoomDelta,
          explodeTarget: uiState.explodeTarget,
          turntableSpeed: uiState.turntableSpeed,
          breathingAmp: activeBreathing,
          hiddenCatMask: uiState.hiddenCatMask,
          hiddenPartMask: uiState.hiddenPartMask,
          selectedPart: uiState.selectedPart,
          hoveredPart: uiState.hoveredPart,
          presetCmd: uiState.presetCmd,
          dragging: uiState.dragging
        });

        // Clear one-shot input deltas
        uiState.orbitDx = 0;
        uiState.orbitDy = 0;
        uiState.panDx = 0;
        uiState.panDy = 0;
        uiState.zoomDelta = 0;
        uiState.presetCmd = 0;

        for (let i = 0; i < 16; i++) vpMat[i] = frameView.getFloat32(8 + i * 4, true);
        const eyeX = frameView.getFloat32(136, true);
        const eyeY = frameView.getFloat32(140, true);
        const eyeZ = frameView.getFloat32(144, true);
        const ledPulse = frameView.getFloat32(148, true);
        const explodeCur = frameView.getFloat32(164, true);
        const visVerts = frameView.getUint32(168, true);
        const visTris = frameView.getUint32(172, true);
        const dark = isDarkTheme() ? 1.0 : 0.0;

        gl.viewport(0, 0, cw, ch);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LEQUAL);

        // 1. Draw floor contact shadow & studio turntable ring
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(false);
        gl.useProgram(floorProg);
        gl.uniformMatrix4fv(fu.viewProj, false, vpMat);
        gl.uniform3fv(fu.floorCenter, floorCenter);
        gl.uniform1f(fu.floorRadius, floorRadius);
        gl.uniform1f(fu.darkTheme, dark);
        gl.uniform1f(fu.explode, explodeCur);
        gl.bindVertexArray(floorVao);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        gl.depthMask(true);
        gl.disable(gl.BLEND);

        // 2. Draw all visible 3D mascot parts using world & normal matrices computed by Xu WASM
        gl.useProgram(pbrProg);
        gl.uniformMatrix4fv(u.viewProj, false, vpMat);
        gl.uniform3f(u.cameraPos, eyeX, eyeY, eyeZ);
        gl.uniform1i(u.renderMode, uiState.renderMode);
        gl.uniform1f(u.ledPulse, ledPulse);
        gl.uniform1f(u.darkTheme, dark);
        gl.uniform1i(u.baseTex, 0);
        gl.uniform1i(u.normalTex, 1);
        gl.uniform1i(u.emissiveTex, 2);
        if (skinAnimator && u.joints) {
          gl.uniformMatrix4fv(u.joints, false, skinAnimator.sample(uiState.anim, animClock));
        }

        for (let i = 0; i < gpuParts.length; i++) {
          const pfo = FRAME_HEADER_BYTES + i * FRAME_PART_BYTES;
          const vis = frameView.getFloat32(pfo, true);
          if (vis < 0.5) continue;
          const hl = frameView.getFloat32(pfo + 4, true);
          for (let k = 0; k < 16; k++) wMat[k] = frameView.getFloat32(pfo + 8 + k * 4, true);
          for (let k = 0; k < 9; k++) nMat[k] = frameView.getFloat32(pfo + 72 + k * 4, true);

          const gp = gpuParts[i];
          const mt = manifest.materials[gp.meta.material] || manifest.materials[0];

          if (mt.doubleSided || uiState.renderMode === 3) {
            gl.disable(gl.CULL_FACE);
          } else {
            gl.enable(gl.CULL_FACE);
          }

          if (u.skinned) {
            gl.uniform1i(u.skinned, skinAnimator && gp.skinned ? 1 : 0);
          }
          gl.uniformMatrix4fv(u.world, false, wMat);
          gl.uniformMatrix3fv(u.normalMat, false, nMat);
          gl.uniform4f(u.baseColor, mt.baseColor[0], mt.baseColor[1], mt.baseColor[2], mt.baseColor[3]);
          gl.uniform4f(u.pbrParams, mt.metallic, mt.roughness, mt.specular, mt.normalScale);
          gl.uniform4f(u.clearcoat, mt.clearcoat, mt.clearcoatRoughness, mt.emissiveStrength, hl);
          gl.uniform3f(u.emissiveFactor, mt.emissive[0], mt.emissive[1], mt.emissive[2]);

          const hasBase = mt.baseTex >= 0 && mt.baseTex < textures.length ? 1 : 0;
          const hasNorm = mt.normalTex >= 0 && mt.normalTex < textures.length ? 1 : 0;
          const hasEm = mt.emissiveTex >= 0 && mt.emissiveTex < textures.length ? 1 : 0;
          gl.uniform4i(u.texFlags, hasBase, hasNorm, hasEm, gp.hasVertexColor ? 1 : 0);

          gl.activeTexture(gl.TEXTURE0);
          gl.bindTexture(gl.TEXTURE_2D, hasBase ? textures[mt.baseTex] : fallbackTex);
          gl.activeTexture(gl.TEXTURE1);
          gl.bindTexture(gl.TEXTURE_2D, hasNorm ? textures[mt.normalTex] : fallbackTex);
          gl.activeTexture(gl.TEXTURE2);
          gl.bindTexture(gl.TEXTURE_2D, hasEm ? textures[mt.emissiveTex] : fallbackTex);

          if (uiState.renderMode === 3) {
            gp.ensureWireVao();
            gl.bindVertexArray(gp.getWireVao());
            gl.drawElements(gl.LINES, gp.getWireCount(), gl.UNSIGNED_INT, 0);
          } else {
            gl.bindVertexArray(gp.vao);
            if (gp.indexCount > 0) {
              gl.drawElements(gl.TRIANGLES, gp.indexCount, gp.glIndexType, 0);
            } else {
              gl.drawArrays(gl.TRIANGLES, 0, gp.meta.vertexCount);
            }
          }
        }
        gl.bindVertexArray(null);

        // Telemetry updates (~4 Hz)
        if (!renderFrame._steadyHeap) {
          renderFrame._steadyHeap = runtime.heapBytes();
        }
        smoothStepMs = smoothStepMs * 0.9 + stepMs * 0.1;
        fpsFrames++;
        fpsAccum += dt;
        if (fpsAccum >= 0.25) {
          const fps = Math.round(fpsFrames / fpsAccum);
          fpsFrames = 0;
          fpsAccum = 0;
          if (statFps) statFps.textContent = fps + " FPS";
          if (statStep) statStep.textContent = smoothStepMs.toFixed(2) + " ms";
          if (statHeap) {
            const hb = runtime.heapBytes();
            const deltaKiB = Math.round((hb - renderFrame._steadyHeap) / 1024);
            statHeap.textContent = hb > 0
              ? `${Math.round(hb / 1024)} KiB (Δ${deltaKiB >= 0 ? "+" : ""}${deltaKiB})`
              : "JS Preview";
          }
          if (statMesh) {
            statMesh.textContent = `${formatInt(visVerts)} V · ${formatInt(visTris)} ▲`;
          }
        }

        requestAnimationFrame(renderFrame);
      }

      requestAnimationFrame(renderFrame);
    } catch (err) {
      console.error("[xu-mascot-3d] Failed to initialize 3D showcase:", err);
      if (statusEl) statusEl.textContent = "3D Load Error: " + (err && err.message ? err.message : String(err));
    }
  }

  function init() {
    document.querySelectorAll("[data-mascot-studio]").forEach((el) => {
      bootMascotStudio(el);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
