// The guest reads two virtual files and writes to bounded streams.
const encoder = new TextEncoder();
const decoder = new TextDecoder();
const INPUT = 'program.xu';
const EVENTS = 'events.bin';
const ROOT_FD = 3;
const INPUT_FD = 4;
const EVENTS_FD = 7;
const MAX_SOURCE = 128 * 1024;
const MAX_OUTPUT = 256 * 1024;
export const MAX_UI_EVENTS = 100000;
const EVENT_BYTES = 80;
const MAX_CACHED_GROWTH = 64 * 1024 * 1024;
const BEGIN_BYTES = encoder.encode('begin\n');
const CANCEL_BYTES = encoder.encode('cancel\n');
const PRESENT_BYTES = encoder.encode('present\n');
// The SDK's wasm32-wasi backend reserves the space between its globals at
// 4096 and static data at 131072. Linked entry points share the MIR
// descriptor and suspended interpreter state in this reserved space.
const MIR_ADDRESS = 65536n;
const STATE_ADDRESS = 65792n;
const OUTPUT_FDS = [1, 2, 5, 6];
const BAD_FD = 8;
const INVALID = 28;
const NOT_FOUND = 44;
const NO_SPACE = 51;
const NOT_SUPPORTED = 52;

class GuestExit {
  constructor(status) { this.status = status; }
}

function joinText(parts) {
  const bytes = new Uint8Array(parts.reduce((length, part) => length + part.length, 0));
  let offset = 0;
  for (const part of parts) {
    bytes.set(part, offset);
    offset += part.length;
  }
  return decoder.decode(bytes);
}

function bytesEqual(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) return false;
  }
  return true;
}

function cloneDrawState(ds) {
  return {
    committed: ds.committed.slice(),
    committedBytes: ds.committedBytes,
    pending: ds.pending.slice(),
    pendingBytes: ds.pendingBytes,
    inFrame: ds.inFrame,
    partial: ds.partial ? ds.partial.slice() : null,
  };
}

function validateEvent(event) {
  if (!event || !Number.isInteger(event.x ?? 0) || !Number.isInteger(event.y ?? 0) ||
      Math.abs(event.x ?? 0) > 100000 || Math.abs(event.y ?? 0) > 100000 ||
      (event.kind === undefined && (!Number.isInteger(event.x) || !Number.isInteger(event.y) ||
        event.x < 0 || event.x >= 640 || event.y < 0 || event.y >= 360))) {
    throw new Error('Invalid UI click coordinates');
  }
  if (event.kind !== undefined && (!Number.isInteger(event.kind) || event.kind < 72 || event.kind > 80)) {
    throw new Error('Invalid UI event kind');
  }
  for (const field of ['dx', 'dy']) {
    if (!Number.isFinite(event[field] ?? 0) || Math.abs(event[field] ?? 0) > 100000) {
      throw new Error('Invalid UI scroll delta');
    }
  }
  if (!Number.isInteger(event.key ?? 0) || (event.key ?? 0) < 0 || (event.key ?? 0) > 1114111) {
    throw new Error('Invalid UI event field');
  }
  for (const field of ['modifiers', 'repeat', 'button', 'buttons', 'click_count']) {
    if (!Number.isInteger(event[field] ?? 0) || (event[field] ?? 0) < 0 || (event[field] ?? 0) > 65535) {
      throw new Error('Invalid UI event field');
    }
  }
}

function eventSlot5(event) {
  return (event.kind === 72 || event.kind === 73) ? (event.click_count ?? event.repeat ?? 0) : (event.repeat ?? 0);
}

function encodeEvent(event, view, offset) {
  const words = [
    event.kind ?? 0, event.x ?? 0, event.y ?? 0, event.key ?? 0,
    event.modifiers ?? 0, eventSlot5(event), event.button ?? 0, event.buttons ?? 0,
  ];
  for (let slot = 0; slot < 8; slot++) {
    const value = words[slot];
    view.setInt32(offset + slot * 8, value, true);
    view.setInt32(offset + slot * 8 + 4, value < 0 ? -1 : 0, true);
  }
  view.setFloat64(offset + 64, event.dx ?? 0, true);
  view.setFloat64(offset + 72, event.dy ?? 0, true);
}

function fillEventFields(events, start, fields) {
  for (let i = start; i < events.length; i++) {
    const event = events[i];
    const base = i * 10;
    fields[base] = event.kind ?? 0;
    fields[base + 1] = event.x ?? 0;
    fields[base + 2] = event.y ?? 0;
    fields[base + 3] = event.key ?? 0;
    fields[base + 4] = event.modifiers ?? 0;
    fields[base + 5] = eventSlot5(event);
    fields[base + 6] = event.button ?? 0;
    fields[base + 7] = event.buttons ?? 0;
    fields[base + 8] = event.dx ?? 0;
    fields[base + 9] = event.dy ?? 0;
  }
}

export async function createRuntime(bytesOrModule, {cache = true, checkpoints = true} = {}) {
  const module = bytesOrModule instanceof WebAssembly.Module
    ? bytesOrModule
    : await WebAssembly.compile(bytesOrModule);
  const imports = WebAssembly.Module.imports(module);
  if (imports.some(({module, kind}) => module !== 'wasi_snapshot_preview1' || kind !== 'function')) {
    throw new Error('Unexpected typed playground host imports');
  }
  const exports = WebAssembly.Module.exports(module);
  if (!['playground_prepare', 'playground_execute', 'playground_drive', 'playground_checkpoint', 'playground_preview'].every(entry =>
        exports.some(({name, kind}) => name === entry && kind === 'function')) ||
      !exports.some(({name, kind}) => name === 'memory' && kind === 'memory') ||
      WebAssembly.Module.customSections(module, 'xu.source').length !== 1) {
    throw new Error('Missing typed playground exports or build provenance');
  }
  let prepared;

  return {
    run(source, {events = [], profile = false} = {}) {
      const started = performance.now();
      const cached = cache && prepared?.source === source ? prepared : undefined;
      const input = encoder.encode(source);
      if (input.length > MAX_SOURCE) throw new Error('Source exceeds 128 KiB');
      if (!Array.isArray(events) || events.length > MAX_UI_EVENTS) throw new Error('UI event limit exceeded');
      for (let i = 0; i < events.length; i++) validateEvent(events[i]);
      const checkpoint = checkpoints ? cached?.checkpoint : undefined;
      const prefixLen = checkpoint ? checkpoint.eventFields.length / 10 : 0;
      let resume = !!checkpoint && prefixLen <= events.length;
      if (resume) {
        const fields = checkpoint.eventFields;
        for (let i = 0; i < prefixLen; i++) {
          const event = events[i];
          const base = i * 10;
          if (fields[base] !== (event.kind ?? 0) ||
              fields[base + 1] !== (event.x ?? 0) ||
              fields[base + 2] !== (event.y ?? 0) ||
              fields[base + 3] !== (event.key ?? 0) ||
              fields[base + 4] !== (event.modifiers ?? 0) ||
              fields[base + 5] !== eventSlot5(event) ||
              fields[base + 6] !== (event.button ?? 0) ||
              fields[base + 7] !== (event.buttons ?? 0) ||
              !Object.is(fields[base + 8], event.dx ?? 0) ||
              !Object.is(fields[base + 9], event.dy ?? 0)) {
            resume = false;
            break;
          }
        }
      }
      const encodeStart = resume ? prefixLen : 0;
      const replayedCount = events.length - encodeStart;
      const replayed = new Uint8Array(replayedCount * EVENT_BYTES);
      const replayedView = new DataView(replayed.buffer);
      for (let i = 0; i < replayedCount; i++) {
        encodeEvent(events[encodeStart + i], replayedView, i * EVENT_BYTES);
      }
      const argv = ['xu-playground', '/' + INPUT, '/' + EVENTS].map(value => encoder.encode(value + '\0'));
      const env = [encoder.encode('PWD=/\0')];
      const streams = OUTPUT_FDS.map(() => []);
      const streamSizes = OUTPUT_FDS.map(() => 0);
      const drawState = {
        committed: [],
        committedBytes: 0,
        pending: [],
        pendingBytes: 0,
        inFrame: false,
        partial: null,
      };
      const pushDrawLine = lineBytes => {
        if (bytesEqual(lineBytes, BEGIN_BYTES)) {
          drawState.pending = [lineBytes];
          drawState.pendingBytes = lineBytes.length;
          drawState.inFrame = true;
          return true;
        }
        if (bytesEqual(lineBytes, CANCEL_BYTES)) {
          drawState.pending = [];
          drawState.pendingBytes = 0;
          drawState.inFrame = false;
          return true;
        }
        if (bytesEqual(lineBytes, PRESENT_BYTES) && drawState.inFrame) {
          if (drawState.pendingBytes + lineBytes.length > MAX_OUTPUT) return false;
          drawState.pending.push(lineBytes);
          drawState.pendingBytes += lineBytes.length;
          drawState.committed = drawState.pending;
          drawState.committedBytes = drawState.pendingBytes;
          drawState.pending = [];
          drawState.pendingBytes = 0;
          drawState.inFrame = false;
          return true;
        }
        if (drawState.inFrame) {
          if (drawState.pendingBytes + lineBytes.length > MAX_OUTPUT) return false;
          drawState.pending.push(lineBytes);
          drawState.pendingBytes += lineBytes.length;
          return true;
        }
        if (drawState.committedBytes + lineBytes.length > MAX_OUTPUT) return false;
        drawState.committed.push(lineBytes);
        drawState.committedBytes += lineBytes.length;
        return true;
      };
      const files = new Map([
        [INPUT_FD, {name: INPUT, data: input, position: 0, open: false}],
        [EVENTS_FD, {name: EVENTS, data: replayed, position: 0, open: false}],
      ]);
      const descriptors = new Map([...files].map(([fd, file]) => [file.name, fd]));
      let instance;
      const view = () => new DataView(instance.exports.memory.buffer);
      const bytes = (ptr, size) => new Uint8Array(instance.exports.memory.buffer, ptr >>> 0, size >>> 0);
      const u32 = (ptr, value) => view().setUint32(ptr >>> 0, value, true);
      const u64 = (ptr, value) => view().setBigUint64(ptr >>> 0, BigInt(value), true);
      const fileName = (ptr, size) => decoder.decode(bytes(ptr, size));
      const vectorSizes = (items, countPtr, bytesPtr) => {
        u32(countPtr, items.length);
        u32(bytesPtr, items.reduce((size, item) => size + item.length, 0));
        return 0;
      };
      const writeVector = (items, pointers, payload) => {
        for (const item of items) {
          u32(pointers, payload);
          bytes(payload, item.length).set(item);
          pointers += 4;
          payload += item.length;
        }
        return 0;
      };
      const fileStat = (type, size, out) => {
        bytes(out, 64).fill(0);
        view().setUint8(out + 16, type);
        u64(out + 24, 1);
        u64(out + 32, size);
        return 0;
      };

      const wasi = {
        args_sizes_get: (count, size) => vectorSizes(argv, count, size),
        args_get: (pointers, payload) => writeVector(argv, pointers, payload),
        environ_sizes_get: (count, size) => vectorSizes(env, count, size),
        environ_get: (pointers, payload) => writeVector(env, pointers, payload),
        proc_exit: status => { throw new GuestExit(status); },
        fd_prestat_get(fd, out) {
          if (fd !== ROOT_FD) return BAD_FD;
          u32(out, 0);
          u32(out + 4, 1);
          return 0;
        },
        fd_prestat_dir_name(fd, out, size) {
          if (fd !== ROOT_FD || size < 1) return BAD_FD;
          bytes(out, 1)[0] = 47;
          return 0;
        },
        path_filestat_get(fd, _flags, path, size, out) {
          if (fd !== ROOT_FD) return BAD_FD;
          const name = fileName(path, size);
          if (name === '.') return fileStat(3, 0, out);
          const file = files.get(descriptors.get(name));
          return file ? fileStat(4, file.data.length, out) : NOT_FOUND;
        },
        path_open(fd, _lookup, path, size, oflags, _base, _inherited, fdflags, out) {
          if (fd !== ROOT_FD) return BAD_FD;
          const fileFd = descriptors.get(fileName(path, size));
          if (fileFd === undefined) return NOT_FOUND;
          if (oflags || fdflags) return INVALID;
          const file = files.get(fileFd);
          file.position = 0;
          file.open = true;
          u32(out, fileFd);
          return 0;
        },
        fd_filestat_get(fd, out) {
          if (fd === ROOT_FD) return fileStat(3, 0, out);
          const file = files.get(fd);
          return file?.open ? fileStat(4, file.data.length, out) : BAD_FD;
        },
        fd_fdstat_get(fd, out) {
          const type = fd === ROOT_FD ? 3 : files.get(fd)?.open ? 4 : OUTPUT_FDS.includes(fd) ? 2 : 0;
          if (!type) return BAD_FD;
          bytes(out, 24).fill(0);
          view().setUint8(out, type);
          return 0;
        },
        fd_close(fd) {
          const file = files.get(fd);
          if (!file?.open) return BAD_FD;
          file.open = false;
          return 0;
        },
        fd_seek(fd, offset, whence, out) {
          const file = files.get(fd);
          if (!file?.open) return BAD_FD;
          const position = whence === 0 ? 0 : whence === 1 ? file.position : whence === 2 ? file.data.length : -1;
          const next = BigInt(position) + offset;
          if (position < 0 || next < 0n || next > BigInt(file.data.length)) return INVALID;
          file.position = Number(next);
          u64(out, next);
          return 0;
        },
        fd_read(fd, iovs, count, out) {
          const file = files.get(fd);
          if (!file?.open) return BAD_FD;
          let total = 0;
          for (let i = 0; i < count; i++) {
            const pointer = view().getUint32(iovs + i * 8, true);
            const size = Math.min(view().getUint32(iovs + i * 8 + 4, true), file.data.length - file.position);
            bytes(pointer, size).set(file.data.subarray(file.position, file.position + size));
            total += size;
            file.position += size;
            if (file.position === file.data.length) break;
          }
          u32(out, total);
          return 0;
        },
        fd_write(fd, iovs, count, out) {
          const stream = OUTPUT_FDS.indexOf(fd);
          if (stream < 0) return BAD_FD;
          let total = 0;
          for (let i = 0; i < count; i++) {
            const pointer = view().getUint32(iovs + i * 8, true);
            const size = view().getUint32(iovs + i * 8 + 4, true);
            if (stream === 2) {
              if (size > 0) {
                const chunk = bytes(pointer, size);
                if (!drawState.partial && chunk[chunk.length - 1] === 10 && chunk.indexOf(10) === chunk.length - 1) {
                  if (!pushDrawLine(chunk.slice())) {
                    u32(out, total);
                    return total ? 0 : NO_SPACE;
                  }
                } else {
                  let pos = 0;
                  while (pos < chunk.length) {
                    const nl = chunk.indexOf(10, pos);
                    if (nl < 0) {
                      const tail = chunk.subarray(pos);
                      const partialLen = (drawState.partial ? drawState.partial.length : 0) + tail.length;
                      const activeBytes = drawState.inFrame ? drawState.pendingBytes : drawState.committedBytes;
                      if (activeBytes + partialLen > MAX_OUTPUT) {
                        u32(out, total);
                        return total ? 0 : NO_SPACE;
                      }
                      if (drawState.partial) {
                        const merged = new Uint8Array(partialLen);
                        merged.set(drawState.partial, 0);
                        merged.set(tail, drawState.partial.length);
                        drawState.partial = merged;
                      } else {
                        drawState.partial = tail.slice();
                      }
                      pos = chunk.length;
                    } else {
                      let line;
                      if (drawState.partial) {
                        const part = chunk.subarray(pos, nl + 1);
                        line = new Uint8Array(drawState.partial.length + part.length);
                        line.set(drawState.partial, 0);
                        line.set(part, drawState.partial.length);
                        drawState.partial = null;
                      } else {
                        line = chunk.slice(pos, nl + 1);
                      }
                      if (!pushDrawLine(line)) {
                        u32(out, total);
                        return total ? 0 : NO_SPACE;
                      }
                      pos = nl + 1;
                    }
                  }
                }
              }
              total += size;
              continue;
            }
            const written = Math.min(size, MAX_OUTPUT - streamSizes[stream]);
            if (stream >= 2 && written < size) {
              u32(out, total);
              return total ? 0 : NO_SPACE;
            }
            if (written > 0) streams[stream].push(bytes(pointer, written).slice());
            streamSizes[stream] += written;
            total += size;
          }
          u32(out, total);
          return 0;
        },
        clock_time_get(id, _precision, out) {
          const time = id === 0 ? Date.now() : performance.now();
          u64(out, BigInt(Math.floor(time * 1e6)));
          return 0;
        },
      };
      const timings = {cacheHit: !!cached, compileMs: 0, resumeHit: !!resume,
        replayedEvents: replayed.length / EVENT_BYTES, checkpointBytes: 0};
      const instanceStart = performance.now();
      const instanceHost = cached?.host ?? {wasi};
      if (cached) instance = cached.instance;
      else {
        const host = Object.fromEntries(imports.map(({name}) => [name,
          (...args) => instanceHost.wasi[name]?.(...args) ?? NOT_SUPPORTED]));
        instance = new WebAssembly.Instance(module, {wasi_snapshot_preview1: host});
      }
      instanceHost.wasi = wasi;
      const exp = instance.exports;
      const memory = exp.memory;
      const prepareStart = performance.now();
      let exit = 0;
      let guestExit = false;
      let diagnostic = '';
      try {
        prepared = cached;
        if (cached) {
          const prefix = resume ? checkpoint : cached;
          for (let stream = 0; stream < prefix.output.length; stream++) {
            for (const part of prefix.output[stream]) streams[stream].push(part);
            streamSizes[stream] = prefix.sizes[stream];
          }
          if (resume) {
            Object.assign(drawState, cloneDrawState(checkpoint.drawState));
          }
        } else {
          exit = Number(exp.playground_prepare(MIR_ADDRESS));
          timings.compileMs = performance.now() - prepareStart;
          if (cache && exit === 0) {
            prepared = {
              source, instance, host: instanceHost, bytes: memory.buffer.byteLength,
              output: streams.slice(0, 2).map(parts => parts.slice()),
              sizes: streamSizes.slice(0, 2),
            };
          }
        }
        const executeStart = performance.now();
        if (exit === 0 && prepared && checkpoints) {
          prepared.checkpoint = undefined;
          exit = Number(exp.playground_drive(MIR_ADDRESS, STATE_ADDRESS, resume ? 1n : 0n));
          const size = exit === 0 ? Number(exp.playground_checkpoint(STATE_ADDRESS)) : 0;
          if (size > 0) {
            // A preview may print, paint, or mutate the running program.
            // Retain only the streams and state from before the empty read.
            let nextEvents;
            let nextFields;
            if (resume && replayedCount === 0) {
              nextEvents = checkpoint.events;
              nextFields = checkpoint.eventFields;
            } else if (resume) {
              nextEvents = new Uint8Array(events.length * EVENT_BYTES);
              nextEvents.set(checkpoint.events, 0);
              nextEvents.set(replayed, checkpoint.events.length);
              nextFields = new Float64Array(events.length * 10);
              nextFields.set(checkpoint.eventFields, 0);
              fillEventFields(events, prefixLen, nextFields);
            } else {
              nextEvents = replayed;
              nextFields = new Float64Array(events.length * 10);
              fillEventFields(events, 0, nextFields);
            }
            prepared.checkpoint = {
              events: nextEvents,
              eventFields: nextFields,
              output: streams.map(parts => parts.slice()),
              sizes: streamSizes.slice(),
              drawState: cloneDrawState(drawState),
            };
            timings.checkpointBytes = size;
            exit = Number(exp.playground_preview(MIR_ADDRESS, STATE_ADDRESS));
          }
        } else if (exit === 0) {
          exit = Number(exp.playground_execute(MIR_ADDRESS));
        }
        timings.executeMs = performance.now() - executeStart;
        if (prepared && exit !== 0) prepared.checkpoint = undefined;
        if (prepared && memory.buffer.byteLength > prepared.bytes + MAX_CACHED_GROWTH) prepared = undefined;
      } catch (error) {
        prepared = undefined;
        if (error instanceof GuestExit) {
          exit = error.status;
          guestExit = true;
        }
        else if (error instanceof WebAssembly.RuntimeError || error instanceof RangeError) {
          exit = 1;
          diagnostic = 'error: typed playground runtime trapped\n';
        } else throw error;
      }
      instanceHost.wasi = {};
      timings.instanceMs = cached ? 0 : prepareStart - instanceStart;
      timings.arenaEnd = memory.buffer.byteLength;
      timings.memoryBytes = memory.buffer.byteLength;
      timings.preparedBytes = prepared?.bytes ?? 0;
      if (!prepared?.checkpoint) timings.checkpointBytes = 0;
      const decodeStart = performance.now();
      const stdout = joinText(streams[0]);
      let stderr = joinText(streams[1]) + diagnostic;
      const drawParts = drawState.committed.length ? drawState.committed : drawState.pending;
      const commands = joinText(drawState.partial && !drawState.committed.length ? [...drawParts, drawState.partial] : drawParts);
      const modes = joinText(streams[3]);
      if (guestExit && exit === 2 && stderr.includes('fatal error: out of memory')) {
        exit = 1;
        stderr += 'Xu playground memory limit exceeded\n';
      }
      timings.outputDecodeMs = performance.now() - decodeStart;
      timings.totalMs = performance.now() - started;
      return {exit, stdout, stderr,
        ui: exit === 0 && commands ? {commands, interactive: !!modes, input: modes.includes('input\n')} : null,
        truncated: streamSizes[0] === MAX_OUTPUT || streamSizes[1] === MAX_OUTPUT,
        ...(profile ? {timings} : {})};
    },
  };
}
