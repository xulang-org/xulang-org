/* Xu Mascot 3D Showcase — WebGL2 PBR + Clearcoat Renderer driven by Pure-Nexus Xu WebAssembly (wasm32-wasi) */
(function () {
  "use strict";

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
  const DEFAULT_FOV = 0.68;

  const V9_PART_NAMES = [
    "Continuous gloss cradle frame",
    "Ivory head and sculpted tufts",
    "Left charcoal eye patch",
    "Left concave ear",
    "Left gripping forepaw",
    "Left hind paw",
    "Left inlaid LED chevron",
    "Left main sole pad",
    "Left toe pad 1",
    "Left toe pad 2",
    "Left toe pad 3",
    "Nose philtrum",
    "Recessed smile cavity",
    "Right charcoal eye patch",
    "Right concave ear",
    "Right gripping forepaw",
    "Right hind paw",
    "Right inlaid LED chevron",
    "Right main sole pad",
    "Right toe pad 1",
    "Right toe pad 2",
    "Right toe pad 3",
    "Rounded lip rim",
    "Rounded tail",
    "Sculpted upper smile",
    "Soft triangular nose",
    "Twin-lobed tongue",
    "Left front palm pad",
    "Left front toe pad 1",
    "Left front toe pad 2",
    "Left front toe pad 3",
    "Right front palm pad",
    "Right front toe pad 1",
    "Right front toe pad 2",
    "Right front toe pad 3"
  ];

  const V9_MATERIALS = [
    { index: 0, name: "Pink vermilion amber lacquer", metallic: 0.0, roughness: 0.16, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 0.96, clearcoatRoughness: 0.045, specular: 0.82, flags: 33, swatch: "#f0223c" },
    { index: 1, name: "Ivory vinyl with airbrushed cheeks", metallic: 0.0, roughness: 0.54, normalScale: 0.025, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.40, specular: 0.28, flags: 35, swatch: "#faf3ea" },
    { index: 2, name: "Left velvet eye patch and inlay glow", metallic: 0.0, roughness: 0.88, normalScale: 0.0, emissiveStrength: 0.72, clearcoat: 0.0, clearcoatRoughness: 0.20, specular: 0.05, flags: 41, swatch: "#211b1b" },
    { index: 3, name: "Sculpted ear finish", metallic: 0.0, roughness: 0.56, normalScale: 0.025, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.34, specular: 0.34, flags: 35, swatch: "#392c2b" },
    { index: 4, name: "Soft charcoal vinyl", metallic: 0.0, roughness: 0.56, normalScale: 0.025, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.34, specular: 0.34, flags: 35, swatch: "#392c2b" },
    { index: 5, name: "Rose amber rose emissive inlay", metallic: 0.0, roughness: 0.20, normalScale: 0.0, emissiveStrength: 1.08, clearcoat: 0.18, clearcoatRoughness: 0.14, specular: 0.50, flags: 37, swatch: "#ff5c38" },
    { index: 6, name: "Rose silicone paw pads", metallic: 0.0, roughness: 0.46, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 0.06, clearcoatRoughness: 0.26, specular: 0.32, flags: 33, swatch: "#f18384" },
    { index: 7, name: "Espresso mouth edge", metallic: 0.0, roughness: 0.40, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.18, specular: 0.74, flags: 33, swatch: "#2c1618" },
    { index: 8, name: "Burgundy smile interior", metallic: 0.0, roughness: 0.55, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.18, specular: 0.74, flags: 33, swatch: "#5a1820" },
    { index: 9, name: "Right velvet eye patch and inlay glow", metallic: 0.0, roughness: 0.88, normalScale: 0.0, emissiveStrength: 0.72, clearcoat: 0.0, clearcoatRoughness: 0.20, specular: 0.05, flags: 49, swatch: "#211b1b" },
    { index: 10, name: "Red to amber emissive inlay", metallic: 0.0, roughness: 0.20, normalScale: 0.0, emissiveStrength: 1.08, clearcoat: 0.18, clearcoatRoughness: 0.14, specular: 0.50, flags: 37, swatch: "#ff6a2b" },
    { index: 11, name: "Polished charcoal nose", metallic: 0.0, roughness: 0.08, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 1.0, clearcoatRoughness: 0.03, specular: 0.92, flags: 33, swatch: "#140f10" },
    { index: 12, name: "Pink silicone tongue", metallic: 0.0, roughness: 0.32, normalScale: 0.0, emissiveStrength: 1.0, clearcoat: 0.28, clearcoatRoughness: 0.14, specular: 0.60, flags: 33, swatch: "#f47a80" },
    { index: 13, name: "Ivory vinyl tail", metallic: 0.0, roughness: 0.54, normalScale: 0.025, emissiveStrength: 1.0, clearcoat: 0.0, clearcoatRoughness: 0.40, specular: 0.28, flags: 35, swatch: "#faf3ea" }
  ];

  const XU_SEAL_SVG_PATH = "M270 98L277 98Q287 103 290 108L290 112Q286 120 269 123L264 123L261 125L256 125Q237 120 237 115L237 111Q237 108 249 107Q257 103 270 98ZM284 129L286 129L300 135Q302 138 302 140L302 144Q291 154 270 161L252 172Q241 176 236 186L229 205L229 210Q229 211 231 213L232 213Q245 207 263 194Q273 188 280 186Q292 180 297 177L303 177Q313 182 313 193Q312 198 297 214L291 222L291 224Q299 240 299 241L306 241Q309 238 319 238L337 238L340 236L347 236Q363 242 369 252L369 257Q369 262 349 267Q349 269 337 271Q337 273 327 276L323 276Q322 276 319 271Q325 264 327 264Q327 262 329 260L329 259Q329 258 326 256L314 256Q313 258 297 260Q287 263 287 266Q294 287 294 293L294 300Q294 302 296 302Q297 324 297 335L297 348L298 351L298 363Q298 369 299 375L298 380Q299 394 299 404Q296 414 288 414L279 414Q274 414 258 400Q252 399 245 391L245 386Q245 384 247 383L255 383L268 391L270 391Q272 391 276 384L276 377L274 374Q276 374 278 357Q279 357 279 356L277 353Q279 353 279 351L279 340L277 340L277 312Q277 301 276 279Q271 275 271 273L264 273Q228 293 203 299Q191 301 181 310Q158 342 146 342Q146 343 145 343L143 340L143 336Q154 325 154 323Q155 323 155 320Q155 318 152 313L152 309Q159 298 176 289Q188 273 201 237Q205 231 215 197L212 193L203 194L194 194Q188 194 184 186L184 184Q184 179 200 176L253 145Q273 133 284 129ZM236 225Q228 224 226 224Q223 224 219 240Q218 240 208 266Q207 266 203 271L203 275L208 276Q211 276 250 258Q264 254 264 242Q265 242 265 241L256 234L256 231Q258 226 270 220Q279 212 282 205L280 201Q249 218 244 223Q244 225 236 225Z";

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

  async function createXuMascotWasmRuntime(wasmUrl) {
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
    let stdoutBuf = new Uint8Array(131072);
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

    let simLen = 0;
    let frameLen = 0;
    let simState = null;
    let stepInput = null;
    let stepCmdView = null;
    let pickInput = null;
    let pickCmdView = null;

    function buildScene(variant) {
      stdinBuf = null;
      stdinLen = 0;
      stdinOff = 0;
      stdoutLen = 0;
      stderrText = "";

      const t0 = performance.now();
      const rc = callWasmInt(api.mascot_build_scene, variant | 0);
      const buildMs = performance.now() - t0;
      if (rc !== 0 || stdoutLen < 16 + META_HEADER_BYTES) {
        throw new Error(stderrText.trim() || "mascot_build_scene failed");
      }

      const dv = new DataView(stdoutBuf.buffer, stdoutBuf.byteOffset, stdoutLen);
      if (dv.getUint32(0, true) !== MAGIC_XUN1) {
        throw new Error("Invalid XUN1 header from Nexus WASM");
      }
      const metaLen = dv.getUint32(4, true);
      const pktSimLen = dv.getUint32(8, true);
      const geomLen = dv.getUint32(12, true);
      if (16 + metaLen + pktSimLen + geomLen !== stdoutLen) {
        throw new Error("XUN1 packet section length mismatch");
      }

      const mo = 16;
      const outVar = dv.getUint32(mo, true);
      const partCount = dv.getUint32(mo + 4, true);
      const materialCount = dv.getUint32(mo + 8, true);
      const totalVertices = dv.getUint32(mo + 12, true);
      const totalTriangles = dv.getUint32(mo + 16, true);
      if (metaLen !== META_HEADER_BYTES + partCount * META_PART_BYTES) {
        throw new Error("SceneMeta byte length mismatch");
      }

      const bounds = {
        min: [dv.getFloat32(mo + 20, true), dv.getFloat32(mo + 24, true), dv.getFloat32(mo + 28, true)],
        max: [dv.getFloat32(mo + 32, true), dv.getFloat32(mo + 36, true), dv.getFloat32(mo + 40, true)],
        center: [dv.getFloat32(mo + 44, true), dv.getFloat32(mo + 48, true), dv.getFloat32(mo + 52, true)],
        radius: dv.getFloat32(mo + 56, true)
      };

      const parts = [];
      for (let i = 0; i < partCount; i++) {
        const pmo = mo + META_HEADER_BYTES + i * META_PART_BYTES;
        const vertexCount = dv.getUint32(pmo + 12, true);
        const indexCount = dv.getUint32(pmo + 16, true);
        parts.push({
          index: i,
          name: V9_PART_NAMES[i] || ("Part #" + i),
          category: dv.getUint32(pmo, true),
          material: dv.getUint32(pmo + 4, true),
          joint: dv.getUint32(pmo + 8, true),
          vertexCount,
          triangleCount: (indexCount / 3) | 0,
          indexCount,
          vtxOffset: dv.getUint32(pmo + 20, true),
          idxOffset: dv.getUint32(pmo + 24, true),
          center: [dv.getFloat32(pmo + 28, true), dv.getFloat32(pmo + 32, true), dv.getFloat32(pmo + 36, true)]
        });
      }

      const so = 16 + metaLen;
      const go = so + pktSimLen;
      if (dv.getUint32(so, true) !== MAGIC_XUS1) {
        throw new Error("Invalid XUS1 header from Nexus WASM");
      }
      if (dv.getUint32(go, true) !== MAGIC_XUG1) {
        throw new Error("Invalid XUG1 header from Nexus WASM");
      }

      simLen = SIM_HEADER_BYTES + partCount * SIM_PART_BYTES;
      frameLen = FRAME_HEADER_BYTES + partCount * FRAME_PART_BYTES + FRAME_JOINTS_BYTES;
      if (pktSimLen !== simLen) {
        throw new Error("SimState byte length mismatch");
      }

      // Reusable zero-GC buffers for 60 FPS stepping & picking
      simState = new Uint8Array(simLen);
      simState.set(stdoutBuf.subarray(so, so + simLen), 0);
      stepInput = new Uint8Array(simLen + STEP_CMD_BYTES);
      stepCmdView = new DataView(stepInput.buffer, simLen, STEP_CMD_BYTES);
      pickInput = new Uint8Array(simLen + PICK_CMD_BYTES);
      pickCmdView = new DataView(pickInput.buffer, simLen, PICK_CMD_BYTES);

      const geomBytes = new Uint8Array(geomLen);
      geomBytes.set(stdoutBuf.subarray(go, go + geomLen), 0);

      const manifest = {
        engine: "Nexus Engine",
        variant: outVar,
        partCount,
        materialCount,
        totalVertices,
        totalTriangles,
        hasRunAnim: outVar === 1,
        bounds,
        materials: V9_MATERIALS,
        parts
      };
      return { manifest, geomBytes, buildMs };
    }

    return {
      mode: "wasm",
      buildScene,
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
        stepCmdView.setUint32(64, cmd.animMode >>> 0, true);
        stepCmdView.setFloat32(68, cmd.animSpeed, true);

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
          stepMs
        };
      },
      pick(ndcX, ndcY, aspect, hiddenCatMask, hiddenPartMask, breathingAmp, animMode) {
        pickInput.set(simState, 0);
        pickCmdView.setFloat32(0, ndcX, true);
        pickCmdView.setFloat32(4, ndcY, true);
        pickCmdView.setFloat32(8, aspect, true);
        pickCmdView.setUint32(12, hiddenCatMask >>> 0, true);
        pickCmdView.setUint32(16, hiddenPartMask >>> 0, true);
        pickCmdView.setFloat32(20, breathingAmp, true);
        pickCmdView.setUint32(24, animMode >>> 0, true);
        pickCmdView.setUint32(28, 0, true);

        stdinBuf = pickInput;
        stdinLen = pickInput.byteLength;
        stdinOff = 0;
        stderrText = "";
        return callWasmInt(api.mascot_pick, pickInput.byteLength);
      }
    };
  }

  /* WebGL2 Shaders: PBR + Clearcoat + Specular + Procedural Vinyl Micro-Grain + Vertex Color + LED Spill */
  const VERT_SRC = `#version 300 es
precision highp float;
layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec3 a_norm;
layout(location = 2) in vec2 a_uv;
layout(location = 3) in vec4 a_color;
layout(location = 4) in uvec4 a_joints;
layout(location = 5) in vec4 a_weights;

uniform mat4 u_viewProj;
uniform mat4 u_world;
uniform mat3 u_normalMat;
uniform mat4 u_joints[29];
uniform int u_skinned;

out vec3 v_worldPos;
out vec3 v_normal;
out vec2 v_uv;
out vec3 v_color;
out vec3 v_modelPos;
out float v_poseBlend;

void main() {
  vec4 localPos = vec4(a_pos, 1.0);
  vec3 localNorm = a_norm;
  if (u_skinned != 0) {
    mat4 skinMat =
      a_weights.x * u_joints[a_joints.x] +
      a_weights.y * u_joints[a_joints.y] +
      a_weights.z * u_joints[a_joints.z] +
      a_weights.w * u_joints[a_joints.w];
    localPos = skinMat * localPos;
    localNorm = transpose(inverse(mat3(skinMat))) * localNorm;
  }
  vec4 wp = u_world * localPos;
  v_worldPos = wp.xyz;
  v_normal = normalize(u_normalMat * localNorm);
  v_uv = a_uv;
  v_color = a_color.rgb;
  v_modelPos = a_pos;
  v_poseBlend = clamp((u_joints[0][0][0] - 1.0) / 0.32, 0.0, 1.0);
  gl_Position = u_viewProj * wp;
}
`;

  const FULL_FRAG_SRC = `#version 300 es
precision highp float;

in vec3 v_worldPos;
in vec3 v_normal;
in vec2 v_uv;
in vec3 v_color;
in vec3 v_modelPos;
in float v_poseBlend;

uniform vec3 u_cameraPos;
uniform vec4 u_baseColor;
uniform vec4 u_pbrParams;      // x=metallic, y=roughness, z=specular, w=normalScale
uniform vec4 u_clearcoat;      // x=clearcoat, y=clearcoatRoughness, z=emissiveStrength, w=highlight
uniform ivec4 u_texFlags;      // x=hugAoMode (0..5), y=hasVinylNormal, z=emissiveMode (0=none,1=LED,2=spillL,3=spillR), w=hasVertexColor
uniform int u_renderMode;      // 0=PBR, 1=Clay, 2=Normals, 3=Wireframe
uniform float u_ledPulse;
uniform float u_darkTheme;

uniform sampler2D u_normalTex;
uniform sampler2D u_sealTex;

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

vec3 perturbVinylNormal(vec3 N, vec3 pos, vec2 uv, float scale) {
  vec2 tiledUv = uv * 10.0;
  vec3 dp1 = dFdx(pos);
  vec3 dp2 = dFdy(pos);
  vec2 duv1 = dFdx(tiledUv);
  vec2 duv2 = dFdy(tiledUv);
  vec3 dp2perp = cross(dp2, N);
  vec3 dp1perp = cross(N, dp1);
  vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
  vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
  float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-4);
  vec3 mapN = texture(u_normalTex, tiledUv).xyz * 2.0 - 1.0;
  mapN.xy *= scale;
  return normalize(T * (mapN.x * invmax) + B * (mapN.y * invmax) + N * mapN.z);
}

vec3 studioEnv(vec3 R, float rough) {
  float y = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  float themeAtt = mix(1.0, 0.82, u_darkTheme);
  vec3 skyTop = mix(vec3(0.16, 0.145, 0.14), vec3(0.12, 0.13, 0.16), u_darkTheme);
  vec3 horizon = mix(vec3(0.055, 0.05, 0.05), vec3(0.04, 0.045, 0.06), u_darkTheme);
  vec3 ground = mix(vec3(0.03, 0.025, 0.025), vec3(0.015, 0.015, 0.02), u_darkTheme);
  vec3 env = mix(ground, horizon, smoothstep(0.0, 0.48, y));
  env = mix(env, skyTop, smoothstep(0.48, 1.0, y));

  float blur = 0.05 + rough * 0.55;
  float glossGate = 1.0 - smoothstep(0.08, 0.30, rough);
  float att = themeAtt * glossGate / (1.0 + rough * 2.2);

  // 1. Overhead studio canopy strip (glossy nose oval, U-caps, V-ridge, satin ear/paw domes)
  float ohY = exp(-pow((R.y - 0.78) / (0.15 + rough * 0.42), 2.0));
  float ohX = 1.0 - smoothstep(0.45, 0.85 + blur * 0.25, abs(R.x));
  env += vec3(11.0, 10.5, 10.0) * (ohY * ohX) * att;

  // 2. Front & rear vertical strip softboxes aimed at U-cradle chamfer bevels
  float sx = exp(-pow((abs(R.x) - 0.64) / (0.105 + rough * 0.34), 2.0));
  float sy = smoothstep(-0.55 - blur, -0.25, R.y) * (1.0 - smoothstep(0.55, 0.85 + blur, R.y));
  float szF = smoothstep(0.44 - blur * 0.3, 0.68, R.z);
  float szB = smoothstep(0.44 - blur * 0.3, 0.68, -R.z);
  env += vec3(9.5, 9.1, 8.8) * (sx * sy * szF) * att;
  env += vec3(6.2, 6.0, 5.8) * (sx * sy * szB) * att;

  // 3. Broad warm powdery dome bounce ONLY for soft-touch vinyl ears/paws/tail (rough >= 0.35)
  float upDome = pow(max(R.y, 0.0), 1.6) * (0.45 + 0.55 * abs(R.z));
  env += vec3(2.55, 2.18, 2.04) * upDome * smoothstep(0.28, 0.52, rough) * themeAtt;
  return env;
}

vec3 evalDirectLight(
  vec3 L, vec3 radiance, vec3 N, vec3 V, float NoV,
  vec3 diffuseColor, vec3 f0, float roughness, float alpha, float cc, float ccAlpha, float wrapScale
) {
  float wrap = wrapScale * roughness;
  float nlRaw = dot(N, L);
  float diffNoL = clamp((nlRaw + wrap) / (1.0 + wrap), 0.0, 1.0);
  if (diffNoL <= 0.0) return vec3(0.0);
  float NoL = max(nlRaw, 0.0);
  vec3 H = normalize(V + L);
  float NoH = max(dot(N, H), 0.0);
  float VoH = max(dot(V, H), 0.0);

  vec3 F = F_Schlick(VoH, f0);
  float sssBand = smoothstep(0.0, 0.45, diffNoL) * (1.0 - smoothstep(0.15, 0.72, NoL)) * roughness;
  vec3 sssTint = vec3(1.0, 0.84, 0.74);
  vec3 diff = (1.0 - F) * diffuseColor / PI * mix(vec3(diffNoL), sssTint * diffNoL, 0.22 * sssBand);
  vec3 spec = vec3(0.0);
  float ccSpec = 0.0;
  float ccF = 0.0;
  if (NoL > 0.0) {
    float D = D_GGX(NoH, alpha);
    float Vis = V_SmithGGX(NoV, NoL, alpha);
    spec = D * Vis * F;
    if (cc > 0.001) {
      float Dc = D_GGX(NoH, ccAlpha);
      float Vc = V_SmithGGX(NoV, NoL, ccAlpha);
      ccF = (0.04 + 0.96 * pow(clamp(1.0 - VoH, 0.0, 1.0), 5.0)) * cc;
      ccSpec = Dc * Vc * ccF;
    }
  }

  return ((diff + spec * NoL) * (1.0 - ccF) + vec3(ccSpec * NoL)) * radiance;
}

vec3 pbrNeutralToneMap(vec3 color) {
  const float startCompression = 0.76;
  const float desaturation = 0.15;
  float x = min(color.r, min(color.g, color.b));
  float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
  color = max(color - offset, vec3(0.0));
  float peak = max(color.r, max(color.g, color.b));
  if (peak < startCompression) return clamp(color, 0.0, 1.0);
  const float d = 1.0 - startCompression;
  float newPeak = 1.0 - d * d / (peak + d - startCompression);
  color *= newPeak / peak;
  float g = 1.0 - 1.0 / (desaturation * (peak - newPeak) + 1.0);
  return clamp(mix(color, vec3(newPeak), g), 0.0, 1.0);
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
    N = perturbVinylNormal(N, v_worldPos, v_uv, u_pbrParams.w);
  }

  if (u_renderMode == 2) {
    outColor = vec4(N * 0.5 + 0.5, 1.0);
    return;
  }

  vec3 linVCol = pow(clamp(v_color.rgb, 0.0, 1.0), vec3(2.2));
  vec3 baseCol = u_baseColor.rgb;
  float metallic = clamp(u_pbrParams.x, 0.0, 1.0);
  float roughness = clamp(u_pbrParams.y, 0.05, 1.0);
  float specWeight = clamp(u_pbrParams.z, 0.0, 1.0);
  float cc = clamp(u_clearcoat.x, 0.0, 1.0);
  float ccRough = clamp(u_clearcoat.y, 0.05, 1.0);

  if (u_renderMode == 1) {
    baseCol = vec3(0.84, 0.83, 0.81);
    metallic = 0.0;
    roughness = 0.54;
    specWeight = 0.38;
    cc = 0.0;
  } else if (u_texFlags.w == 1) {
    baseCol *= linVCol;
  }

  float sealR = 0.0168;
  float sealRx = sealR * mix(1.0, 1.08, v_poseBlend);
  float sealRy = sealR / mix(1.0, 1.30, v_poseBlend);
  vec2 sealUv = vec2(0.5 - v_modelPos.x / (2.0 * sealRx), 0.5 - (v_modelPos.y - 0.0462) / (2.0 * sealRy));
  vec2 sealDx = dFdx(sealUv);
  vec2 sealDy = dFdy(sealUv);

  if (u_renderMode == 0 && u_texFlags.x != 0) {
    float hugContact = 1.0 - v_poseBlend;
    if (u_texFlags.x == 1) {
      float chinAo = 1.0 - 0.28 * smoothstep(0.002, 0.028, v_modelPos.z) * smoothstep(0.046, 0.058, v_modelPos.y) * (1.0 - smoothstep(0.058, 0.072, v_modelPos.y));
      float occAo = 1.0 - 0.16 * smoothstep(-0.010, -0.032, v_modelPos.z) * smoothstep(0.056, 0.063, v_modelPos.y) * (1.0 - smoothstep(0.063, 0.072, v_modelPos.y));
      float cradAo = 1.0 - 0.32 * hugContact * smoothstep(0.010, 0.024, v_modelPos.z) * (1.0 - smoothstep(0.005, 0.015, abs(v_modelPos.y - (0.0205 + abs(v_modelPos.x) * 0.435))));
      float botAo = 0.80 + 0.20 * smoothstep(0.000, 0.014, v_modelPos.y);
      vec3 earD = vec3(abs(v_modelPos.x) - 0.0338, v_modelPos.y - 0.1195, v_modelPos.z + 0.0045);
      float earAo = 1.0 - 0.20 * exp(-dot(earD, earD) / (2.0 * 0.014 * 0.014));
      float ao = chinAo * occAo * cradAo * botAo * earAo;
      baseCol *= mix(vec3(0.62, 0.50, 0.46), vec3(1.0), ao);
      float darkBand = 1.0 - smoothstep(0.04, 0.16, dot(linVCol, vec3(0.3, 0.6, 0.1)));
      roughness = mix(roughness, 0.56, darkBand);
      specWeight = mix(specWeight, 0.34, darkBand);
      cc = mix(cc, 0.0, darkBand);
      if (v_modelPos.z < -0.020 && length(sealUv - vec2(0.5)) < 0.482) {
        vec4 sCol = textureGrad(u_sealTex, sealUv, sealDx, sealDy);
        if (sCol.a > 0.01) {
          baseCol = mix(baseCol, pow(sCol.rgb, vec3(2.2)), sCol.a);
          roughness = mix(roughness, 0.44, sCol.a);
          specWeight = mix(specWeight, 0.25, sCol.a);
          cc = mix(cc, 0.04, sCol.a);
        }
      }
    } else if (u_texFlags.x == 2) {
      float pawX = smoothstep(0.016, 0.024, abs(v_modelPos.x)) * (1.0 - smoothstep(0.042, 0.050, abs(v_modelPos.x)));
      float pawY = smoothstep(0.028, 0.036, v_modelPos.y) * (1.0 - smoothstep(0.048, 0.056, v_modelPos.y));
      float pawAo = 1.0 - 0.42 * hugContact * pawX * pawY * smoothstep(0.018, 0.028, v_modelPos.z);
      baseCol *= mix(vec3(0.45, 0.12, 0.12), vec3(1.0), pawAo);
    } else if (u_texFlags.x == 3) {
      float fg = smoothstep(0.026, 0.034, v_modelPos.z) * (1.0 - smoothstep(0.048, 0.055, v_modelPos.y));
      float ax = abs(v_modelPos.x);
      float g1 = exp(-pow((ax - 0.0374) / 0.0020, 2.0));
      float g2 = exp(-pow((ax - 0.0289) / 0.0020, 2.0));
      float grip = (1.0 - smoothstep(0.033, 0.041, v_modelPos.y)) * hugContact;
      baseCol *= (1.0 - clamp(fg * max(g1, g2) * 0.65 + grip * 0.42, 0.0, 0.78));
    } else if (u_texFlags.x == 4) {
      float bot = 1.0 - smoothstep(0.000, 0.007, v_modelPos.y);
      float top = smoothstep(0.024, 0.034, v_modelPos.y) * smoothstep(0.010, 0.025, v_modelPos.z);
      baseCol *= (1.0 - clamp((bot * 0.45 + top * 0.30) * hugContact, 0.0, 0.65));
    } else if (u_texFlags.x == 5) {
      baseCol *= mix(0.55, 1.0, mix(1.0, 1.0 - smoothstep(-0.034, -0.026, v_modelPos.z), hugContact));
    }
  }

  vec3 V = normalize(u_cameraPos - v_worldPos);
  float NoV = max(dot(N, V), 1e-4);
  vec3 R = reflect(-V, N);

  if (u_renderMode == 0 && cc > 0.85 && roughness > 0.12) {
    float edgeDepth = (1.0 - NoV) * 0.65 + (1.0 - clamp(N.y * 0.5 + 0.5, 0.0, 1.0)) * 0.55;
    baseCol = pow(max(baseCol, vec3(1e-4)), vec3(1.0 + 0.16 * edgeDepth)) * (1.0 - 0.34 * edgeDepth);
  }

  vec3 dielectricF0 = vec3(0.08 * specWeight);
  vec3 f0 = mix(dielectricF0, baseCol, metallic);
  vec3 diffuseColor = baseCol * (1.0 - metallic);
  float alpha = roughness * roughness;
  float ccAlpha = ccRough * ccRough;

  vec3 L1 = normalize(vec3(0.22, 0.76, 0.61));
  vec3 L2 = normalize(vec3(-0.68, 0.34, 0.65));
  vec3 L3 = normalize(vec3(-0.14, 0.64, -0.75));

  vec3 color = vec3(0.0);
  color += evalDirectLight(L1, vec3(2.76, 2.64, 2.52), N, V, NoV, diffuseColor, f0, roughness, alpha, cc, ccAlpha, 0.28);
  color += evalDirectLight(L2, vec3(0.96, 0.94, 0.98), N, V, NoV, diffuseColor, f0, roughness, alpha, cc, ccAlpha, 0.28);
  color += evalDirectLight(L3, vec3(2.36, 2.24, 2.14), N, V, NoV, diffuseColor, f0, roughness, alpha, cc, ccAlpha, 0.06);

  float hemi = N.y * 0.5 + 0.5;
  vec3 ambLo = mix(vec3(0.50, 0.40, 0.36), vec3(0.18, 0.16, 0.18), u_darkTheme);
  vec3 ambHi = mix(vec3(0.98, 0.93, 0.87), vec3(0.52, 0.52, 0.58), u_darkTheme);
  vec3 ambIrr = mix(ambLo, ambHi, hemi);
  vec3 kS = F_Schlick(NoV, f0);
  vec3 kD = (1.0 - kS) * (1.0 - metallic);
  vec3 iblDiff = diffuseColor * ambIrr * kD * 0.52;
  vec3 iblSpec = studioEnv(R, roughness) * (kS * (1.0 - roughness * 0.35)) * 0.88;

  float ccEnvF = cc * (0.04 + 0.96 * pow(clamp(1.0 - NoV, 0.0, 1.0), 5.0));
  vec3 iblCc = studioEnv(R, ccRough) * ccEnvF * 0.96;
  color += (iblDiff + iblSpec) * (1.0 - ccEnvF) + iblCc;
  color += (baseCol + vec3(0.006)) * pow(1.0 - NoV, 3.0) * smoothstep(0.35, 0.75, roughness) * 0.12 * (0.35 + 0.65 * hemi);

  if (u_renderMode == 0 && u_texFlags.z != 0) {
    vec3 em = vec3(0.0);
    if (u_texFlags.z == 1) {
      em = linVCol;
    } else if (u_texFlags.z == 2) {
      float mid = 1.0 - abs(clamp(v_uv.y, 0.0, 1.0) * 2.0 - 1.0);
      vec3 spillCol = mix(vec3(0.96, 0.015, 0.075), vec3(1.0, 0.34, 0.005), smoothstep(0.15, 0.85, mid));
      em = spillCol * clamp(v_uv.x, 0.0, 1.0) * 0.34;
    } else if (u_texFlags.z == 3) {
      float vy = clamp(v_uv.y, 0.0, 1.0);
      vec3 warmCoral = mix(vec3(1.0, 0.38, 0.004), vec3(1.0, 0.11, 0.03), smoothstep(0.0, 0.55, vy));
      vec3 spillCol = mix(warmCoral, vec3(0.96, 0.012, 0.07), smoothstep(0.55, 1.0, vy));
      em = spillCol * clamp(v_uv.x, 0.0, 1.0) * 0.34;
    }
    color += em * u_clearcoat.z * u_ledPulse;
  }

  if (u_clearcoat.w > 0.01) {
    float rim = pow(clamp(1.0 - NoV, 0.0, 1.0), 2.6);
    vec3 hlCol = vec3(1.0, 0.26, 0.38);
    color += hlCol * rim * u_clearcoat.w * 1.15 + hlCol * u_clearcoat.w * 0.08;
  }

  vec3 mapped = pbrNeutralToneMap(color * 1.12);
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

  function createProceduralVinylNormalTexture(gl) {
    const size = 128;
    const height = new Float32Array(size * size);
    function hash2(x, y) {
      const n = Math.sin(((x + size) % size) * 127.1 + ((y + size) % size) * 311.7) * 43758.5453123;
      return n - Math.floor(n);
    }
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const h1 = hash2(x, y);
        const h2 = 0.25 * (hash2(x + 1, y) + hash2(x - 1, y) + hash2(x, y + 1) + hash2(x, y - 1));
        height[y * size + x] = h1 * 0.6 + h2 * 0.4;
      }
    }

    const rgba = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const xm = (x + size - 1) % size, xp = (x + 1) % size;
        const ym = (y + size - 1) % size, yp = (y + 1) % size;
        const tl = height[ym * size + xm], tc = height[ym * size + x], tr = height[ym * size + xp];
        const ml = height[y * size + xm], mr = height[y * size + xp];
        const bl = height[yp * size + xm], bc = height[yp * size + x], br = height[yp * size + xp];
        const dx = (tr + 2 * mr + br) - (tl + 2 * ml + bl);
        const dy = (bl + 2 * bc + br) - (tl + 2 * tc + tr);
        const nx = -dx * 0.85;
        const ny = -dy * 0.85;
        const nz = 1.0;
        const inv = 1.0 / Math.hypot(nx, ny, nz);
        const o = (y * size + x) * 4;
        rgba[o] = Math.round((nx * inv * 0.5 + 0.5) * 255);
        rgba[o + 1] = Math.round((ny * inv * 0.5 + 0.5) * 255);
        rgba[o + 2] = Math.round((nz * inv * 0.5 + 0.5) * 255);
        rgba[o + 3] = 255;
      }
    }

    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, size, size, 0, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    return tex;
  }

  function createBackSealTexture(gl) {
    const size = 512;
    const cv = document.createElement("canvas");
    cv.width = size;
    cv.height = size;
    const ctx = cv.getContext("2d");
    ctx.clearRect(0, 0, size, size);
    ctx.beginPath();
    ctx.arc(256, 256, 238, 0, Math.PI * 2);
    ctx.fillStyle = "#e1103f";
    ctx.fill();
    ctx.fillStyle = "#171215";
    ctx.fill(new Path2D(XU_SEAL_SVG_PATH));

    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, cv);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return tex;
  }

  function createGpuParts(gl, geomBytes, manifest) {
    const dv = new DataView(geomBytes.buffer, geomBytes.byteOffset, geomBytes.byteLength);

    return manifest.parts.map((pt) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);

      const vbo = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(
        gl.ARRAY_BUFFER,
        geomBytes.subarray(pt.vtxOffset, pt.vtxOffset + pt.vertexCount * VERTEX_STRIDE),
        gl.STATIC_DRAW
      );
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, VERTEX_STRIDE, 0);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, VERTEX_STRIDE, 12);
      gl.enableVertexAttribArray(2);
      gl.vertexAttribPointer(2, 2, gl.FLOAT, false, VERTEX_STRIDE, 24);
      gl.enableVertexAttribArray(3);
      gl.vertexAttribPointer(3, 4, gl.UNSIGNED_BYTE, true, VERTEX_STRIDE, 32);
      gl.enableVertexAttribArray(4);
      gl.vertexAttribIPointer(4, 4, gl.UNSIGNED_BYTE, VERTEX_STRIDE, 36);
      gl.enableVertexAttribArray(5);
      gl.vertexAttribPointer(5, 4, gl.UNSIGNED_BYTE, true, VERTEX_STRIDE, 40);

      const ebo = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebo);
      gl.bufferData(
        gl.ELEMENT_ARRAY_BUFFER,
        geomBytes.subarray(pt.idxOffset, pt.idxOffset + pt.indexCount * 2),
        gl.STATIC_DRAW
      );
      gl.bindVertexArray(null);

      let wireVao = null;
      let wireEbo = null;
      let wireCount = 0;

      function ensureWireVao() {
        if (wireVao) return;
        wireVao = gl.createVertexArray();
        gl.bindVertexArray(wireVao);
        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, VERTEX_STRIDE, 0);
        gl.disableVertexAttribArray(1);
        gl.vertexAttrib3f(1, 0, 1, 0);
        gl.disableVertexAttribArray(2);
        gl.disableVertexAttribArray(3);
        gl.enableVertexAttribArray(4);
        gl.vertexAttribIPointer(4, 4, gl.UNSIGNED_BYTE, VERTEX_STRIDE, 36);
        gl.enableVertexAttribArray(5);
        gl.vertexAttribPointer(5, 4, gl.UNSIGNED_BYTE, true, VERTEX_STRIDE, 40);

        const triCount = pt.triangleCount;
        const lines = new Uint32Array(triCount * 6);
        let w = 0;
        const base = pt.idxOffset;
        for (let t = 0; t < triCount; t++) {
          const i0 = dv.getUint16(base + (t * 3) * 2, true);
          const i1 = dv.getUint16(base + (t * 3 + 1) * 2, true);
          const i2 = dv.getUint16(base + (t * 3 + 2) * 2, true);
          lines[w++] = i0; lines[w++] = i1;
          lines[w++] = i1; lines[w++] = i2;
          lines[w++] = i2; lines[w++] = i0;
        }
        wireEbo = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, wireEbo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, lines, gl.STATIC_DRAW);
        wireCount = lines.length;
        gl.bindVertexArray(null);
      }

      return {
        meta: pt,
        vao,
        indexCount: pt.indexCount,
        ensureWireVao,
        getWireVao: () => wireVao,
        getWireCount: () => wireCount,
        dispose() {
          gl.deleteVertexArray(vao);
          gl.deleteBuffer(vbo);
          gl.deleteBuffer(ebo);
          if (wireVao) gl.deleteVertexArray(wireVao);
          if (wireEbo) gl.deleteBuffer(wireEbo);
        }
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
    let currentVariant = params.get("model") === "run" ? 1 : 0;

    if (!wasmAvailable) {
      if (statusEl) {
        statusEl.textContent = rootEl.dataset.msgJsFallback || "Nexus WASM runtime not built";
      }
      return;
    }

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
      const runtime = await createXuMascotWasmRuntime(wasmUrl);
      let scene = runtime.buildScene(currentVariant);
      let manifest = scene.manifest;

      const pbrProg = compileProgram(gl, VERT_SRC, FULL_FRAG_SRC);
      const floorProg = compileProgram(gl, FLOOR_VERT, FLOOR_FRAG);
      const vinylNormalTex = createProceduralVinylNormalTexture(gl);
      const backSealTex = createBackSealTexture(gl);
      let gpuParts = createGpuParts(gl, scene.geomBytes, manifest);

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
        joints: gl.getUniformLocation(pbrProg, "u_joints"),
        skinned: gl.getUniformLocation(pbrProg, "u_skinned"),
        cameraPos: gl.getUniformLocation(pbrProg, "u_cameraPos"),
        baseColor: gl.getUniformLocation(pbrProg, "u_baseColor"),
        pbrParams: gl.getUniformLocation(pbrProg, "u_pbrParams"),
        clearcoat: gl.getUniformLocation(pbrProg, "u_clearcoat"),
        texFlags: gl.getUniformLocation(pbrProg, "u_texFlags"),
        renderMode: gl.getUniformLocation(pbrProg, "u_renderMode"),
        ledPulse: gl.getUniformLocation(pbrProg, "u_ledPulse"),
        darkTheme: gl.getUniformLocation(pbrProg, "u_darkTheme"),
        normalTex: gl.getUniformLocation(pbrProg, "u_normalTex"),
        sealTex: gl.getUniformLocation(pbrProg, "u_sealTex")
      };
      const fu = {
        viewProj: gl.getUniformLocation(floorProg, "u_viewProj"),
        floorCenter: gl.getUniformLocation(floorProg, "u_floorCenter"),
        floorRadius: gl.getUniformLocation(floorProg, "u_floorRadius"),
        darkTheme: gl.getUniformLocation(floorProg, "u_darkTheme"),
        explode: gl.getUniformLocation(floorProg, "u_explode")
      };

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
        animMode: currentVariant === 1 ? 3 : 2,
        animSpeed: 1.0
      };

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
      const animRowEl = rootEl.querySelector("[data-mascot-anim-row]");
      const modelCodeEl = rootEl.querySelector(".mascot-gesture-bar code");
      const modelBtns = rootEl.querySelectorAll("[data-mascot-model]");
      const animBtns = rootEl.querySelectorAll("[data-mascot-anim]");
      const catLabels = (rootEl.dataset.catLabels || "U-Cradle Frame,Vinyl Head & Body,>< LED Eyes,Paws & Pads,Ears · Nose · Tail").split(",");

      if (badgeEngine) {
        badgeEngine.textContent = rootEl.dataset.msgWasmActive || "Xu AOT WASM · Nexus 3D · 0 GC";
        badgeEngine.dataset.engineMode = runtime.mode;
      }
      if (overlayEl) {
        overlayEl.hidden = true;
      }

      const floorCenter = new Float32Array(3);
      let floorRadius = 0.16;

      function syncFloorBounds() {
        floorCenter[0] = manifest.bounds.center[0];
        floorCenter[1] = manifest.bounds.min[1] - manifest.bounds.radius * 0.006;
        floorCenter[2] = manifest.bounds.center[2];
        floorRadius = manifest.bounds.radius * 1.45;
      }

      function syncModelMetaUi() {
        if (statMesh) {
          statMesh.textContent = `${formatInt(manifest.totalVertices)} V · ${formatInt(manifest.totalTriangles)} ▲`;
        }
        if (modelCodeEl) {
          const tag = currentVariant === 1 ? "Nexus Unified Rig · Quadruped" : "Nexus Unified Rig · Hug";
          modelCodeEl.textContent = `${tag} · 0 GLB · ${formatInt(manifest.totalVertices)} V · ${formatInt(manifest.totalTriangles)} ▲`;
        }
        modelBtns.forEach((btn) => {
          const v = btn.dataset.mascotModel === "run" ? 1 : 0;
          const active = v === currentVariant;
          btn.classList.toggle("is-active", active);
          btn.setAttribute("aria-pressed", String(active));
        });
        if (animRowEl) {
          animRowEl.hidden = currentVariant !== 1;
        }
        animBtns.forEach((btn) => {
          const mode = (btn.dataset.mascotAnim || "Stand") === "In Place" ? 1 : 3;
          const active = mode === uiState.animMode;
          btn.classList.toggle("is-active", active);
          btn.setAttribute("aria-pressed", String(active));
        });
      }

      function updateInspector() {
        if (!inspectorEl) return;
        const idx = uiState.selectedPart;
        if (idx < 0 || idx >= manifest.parts.length) {
          inspectorEl.innerHTML = `<div class="mascot-inspector-empty">${rootEl.dataset.msgClickHint || "Click any part on the 3D panda to inspect its Nexus mesh & clearcoat PBR material via Xu WASM."}</div>`;
          if (pickedHudEl) pickedHudEl.hidden = true;
          return;
        }
        const pt = manifest.parts[idx];
        const mt = manifest.materials[pt.material] || manifest.materials[0];
        const catName = catLabels[pt.category] || ("Group " + pt.category);
        if (pickedHudEl) {
          pickedHudEl.hidden = false;
          pickedHudEl.textContent = `#${pt.index + 1} · ${pt.name}`;
        }
        const badges = [];
        if ((mt.flags & 2) !== 0) badges.push("Procedural Vinyl Normal");
        if ((mt.flags & 4) !== 0) badges.push(`LED Emissive (${mt.emissiveStrength.toFixed(2)}×)`);
        if ((mt.flags & 24) !== 0) badges.push("Eye-Patch Spill");
        if ((mt.flags & 1) !== 0) badges.push("COLOR_0");

        inspectorEl.innerHTML = `
          <div class="mascot-insp-head">
            <span class="mascot-swatch" style="background:${mt.swatch}"></span>
            <div>
              <strong class="mascot-insp-title">${pt.name}</strong>
              <span class="mascot-insp-sub">${catName} · Part #${pt.index} · Joint #${pt.joint} · Nexus MeshData3D</span>
            </div>
          </div>
          <div class="mascot-insp-grid">
            <div><span>Vertices</span><strong>${formatInt(pt.vertexCount)}</strong></div>
            <div><span>Triangles</span><strong>${formatInt(pt.triangleCount)}</strong></div>
            <div><span>Roughness</span><strong>${mt.roughness.toFixed(2)}</strong></div>
            <div><span>Clearcoat</span><strong>${mt.clearcoat.toFixed(2)}</strong></div>
            <div class="mascot-insp-wide"><span>PBR Material</span><strong>${mt.name}${badges.length ? " · " + badges.join(" · ") : ""}</strong></div>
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

      syncFloorBounds();
      syncModelMetaUi();
      renderPartsList();
      updateInspector();

      // Smooth in-place Hug <-> Quadruped pose transition on the unified 29-joint mesh
      let steadyHeapBaseline = 0;
      modelBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
          const nextVariant = btn.dataset.mascotModel === "run" ? 1 : 0;
          if (nextVariant === currentVariant) return;
          currentVariant = nextVariant;
          uiState.animMode = currentVariant === 1 ? 3 : 2;
          syncModelMetaUi();

          const nextUrl = new URL(window.location.href);
          if (currentVariant === 1) nextUrl.searchParams.set("model", "run");
          else nextUrl.searchParams.delete("model");
          window.history.replaceState(null, "", nextUrl.toString());
        });
      });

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

      if (explodeSlider) explodeSlider.addEventListener("input", () => setExplode(Number(explodeSlider.value)));
      if (explodeBtn) explodeBtn.addEventListener("click", () => setExplode(uiState.explodeTarget > 0.15 ? 0 : 75));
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

      animBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
          uiState.animMode = (btn.dataset.mascotAnim || "Stand") === "In Place" ? 1 : 3;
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
        if (!prev) return;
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
        if (activePointers.size === 0) uiState.dragging = false;
        if (wasSingleClick) {
          const rect = canvas.getBoundingClientRect();
          if (rect.width > 0 && rect.height > 0) {
            const ndcX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            const ndcY = 1 - ((e.clientY - rect.top) / rect.height) * 2;
            const aspect = rect.width / rect.height;
            const activeBreathing = (currentVariant === 1 && uiState.animMode === 1) ? 0 : uiState.breathingAmp;
            const hit = runtime.pick(ndcX, ndcY, aspect, uiState.hiddenCatMask, uiState.hiddenPartMask, activeBreathing, uiState.animMode);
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

      const vpMat = new Float32Array(16);
      const wMat = new Float32Array(16);
      const nMat = new Float32Array(9);
      const jointMats = new Float32Array(JOINT_COUNT * 16);

      let lastTime = performance.now();
      let fpsFrames = 0;
      let fpsAccum = 0;
      let smoothStepMs = 0.14;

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
        const activeBreathing = (currentVariant === 1 && uiState.animMode === 1) ? 0 : uiState.breathingAmp;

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
          dragging: uiState.dragging,
          animMode: uiState.animMode,
          animSpeed: uiState.animSpeed
        });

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
        gl.clearDepth(1.0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LEQUAL);

        // 1. Floor contact shadow & studio turntable ring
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

        // 2. Render all visible procedural Nexus parts
        gl.useProgram(pbrProg);
        gl.uniformMatrix4fv(u.viewProj, false, vpMat);
        const jBase = FRAME_HEADER_BYTES + gpuParts.length * FRAME_PART_BYTES;
        for (let k = 0; k < JOINT_COUNT * 16; k++) jointMats[k] = frameView.getFloat32(jBase + k * 4, true);
        gl.uniformMatrix4fv(u.joints, false, jointMats);
        gl.uniform3f(u.cameraPos, eyeX, eyeY, eyeZ);
        gl.uniform1i(u.renderMode, uiState.renderMode);
        gl.uniform1f(u.ledPulse, ledPulse);
        gl.uniform1f(u.darkTheme, dark);
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, vinylNormalTex);
        gl.uniform1i(u.normalTex, 0);
        gl.activeTexture(gl.TEXTURE1);
        gl.bindTexture(gl.TEXTURE_2D, backSealTex);
        gl.uniform1i(u.sealTex, 1);

        for (let i = 0; i < gpuParts.length; i++) {
          const pfo = FRAME_HEADER_BYTES + i * FRAME_PART_BYTES;
          const vis = frameView.getFloat32(pfo, true);
          if (vis < 0.5) continue;
          const hl = frameView.getFloat32(pfo + 4, true);
          for (let k = 0; k < 16; k++) wMat[k] = frameView.getFloat32(pfo + 8 + k * 4, true);
          for (let k = 0; k < 9; k++) nMat[k] = frameView.getFloat32(pfo + 72 + k * 4, true);

          const gp = gpuParts[i];
          const mt = manifest.materials[gp.meta.material] || manifest.materials[0];

          if ((mt.flags & 32) !== 0 || uiState.renderMode === 3) gl.disable(gl.CULL_FACE);
          else gl.enable(gl.CULL_FACE);

          gl.uniformMatrix4fv(u.world, false, wMat);
          gl.uniformMatrix3fv(u.normalMat, false, nMat);
          gl.uniform1i(u.skinned, 1);
          gl.uniform4f(u.baseColor, 1.0, 1.0, 1.0, 1.0);
          gl.uniform4f(u.pbrParams, mt.metallic, mt.roughness, mt.specular, mt.normalScale);
          gl.uniform4f(u.clearcoat, mt.clearcoat, mt.clearcoatRoughness, mt.emissiveStrength, hl);

          const hasVinyl = (mt.flags & 2) !== 0 ? 1 : 0;
          let emMode = 0;
          if ((mt.flags & 4) !== 0) emMode = 1;
          else if ((mt.flags & 8) !== 0) emMode = 2;
          else if ((mt.flags & 16) !== 0) emMode = 3;
          const hasVCol = (mt.flags & 1) !== 0 ? 1 : 0;
          let hugAoMode = 0;
          const pIdx = gp.meta.index;
          if (pIdx === 1) hugAoMode = 1;
          else if (pIdx === 0) hugAoMode = 2;
          else if (pIdx === 4 || pIdx === 15) hugAoMode = 3;
          else if (pIdx === 5 || pIdx === 16) hugAoMode = 4;
          else if (pIdx === 23) hugAoMode = 5;
          gl.uniform4i(u.texFlags, hugAoMode, hasVinyl, emMode, hasVCol);

          if (uiState.renderMode === 3) {
            gp.ensureWireVao();
            gl.bindVertexArray(gp.getWireVao());
            gl.drawElements(gl.LINES, gp.getWireCount(), gl.UNSIGNED_INT, 0);
          } else {
            gl.bindVertexArray(gp.vao);
            gl.drawElements(gl.TRIANGLES, gp.indexCount, gl.UNSIGNED_SHORT, 0);
          }
        }
        gl.bindVertexArray(null);

        if (!steadyHeapBaseline) {
          steadyHeapBaseline = runtime.heapBytes();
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
            const deltaKiB = Math.round((hb - steadyHeapBaseline) / 1024);
            statHeap.textContent = hb > 0
              ? `${Math.round(hb / 1024)} KiB (Δ${deltaKiB >= 0 ? "+" : ""}${deltaKiB})`
              : "—";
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
