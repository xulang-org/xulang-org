#!/usr/bin/env python3
"""Build the browser playground with the site's released Xu SDK."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "playground" / "typed"
WASM_HEADER = b"\x00asm\x01\x00\x00\x00"
MAX_MEMORY_PAGES = 4096
PLAYGROUND_EXPORTS = (
    "playground_prepare", "playground_execute", "playground_drive",
    "playground_checkpoint", "playground_preview",
)
UI_SOURCES = (
    "draw", "browser", "desktop_ui", "design", "text_input", "frame",
    "desktop_draw_types", "desktop_math", "desktop_time", "clock",
    "desktop_layout", "desktop_utf8", "desktop_codec", "webgl",
)


OMIT_CORE_FILES = frozenset({
    "base64.xu", "md5.xu", "host_iface.xu", "host_fs.xu", "host_ui.xu",
    "host_net.xu", "host_wasi.xu", "host_wasi_stub.xu",
    "host_win.xu", "host_win_shared.xu", "host_win_stub.xu",
    "host_xuos.xu", "host_xuos_shared.xu", "host_xuos_os_stub.xu",
    "host_xuos_fs.xu", "host_xuos_crypto.xu", "host_xuos_crypto_consts.xu",
    "host_xuos_net.xu", "host_xuos_ipc.xu", "host_xuos_naked_x64.xu",
    "host_xuos_naked_stub.xu", "host_xuos_naked_stub_xuos.xu",
    "host_crypto_sw.xu", "intrin_event_win.xu", "intrin_event_win_stub.xu",
    "sched_netpoll.xu", "sched_netpoll_ops.xu",
    "intrin_event.xu", "ffi.xu", "host_xacp.xu",
})

SANDBOX_CORE_STUBS = """@runtime/core

const ES_MAX = 64
const MD5_HEX = "0123456789abcdef"
const XUOS_EXEC_PID_BASE = 4096
const WF_GENERATE_CONSOLE_CTRL_EVENT = 24
const WF_OPEN_PROCESS = 25
const W_CLOSE_HANDLE = 10
const W_EXIT_PROCESS = 0
const W_GET_CURRENT_PROCESS_ID = 26
const W_GET_PROC_ADDRESS = 41
const W_LOAD_LIBRARY = 40
const W_SLEEP = 25
const W_TERMINATE_PROCESS = 34
const W_VIRTUAL_ALLOC = 4
const W_VIRTUAL_FREE = 5
const W_WAIT_FOR_SINGLE_OBJECT = 32

pub fn ffi_call(fp int, block int) {}
pub fn ffi_flush() {}
fn ffi_loader(i int) int { << 0 }

// host_fs.xu is omitted from the sandbox, but host_proc.xu (which stays) uses
// the integer result type and the error formatter it declares.
pub struct HostIntRes {
    pub val int
    pub err string
}
fn host_err_string(op string, path int, e int) string { << "" }

fn host_fd_timeo_clear(fd int) {}
fn host_wasi() bool { << false }
fn host_win() bool { << false }
fn host_xuos() bool { << false }
fn wasi_argc_fast() int { << 0 }
fn win_argc_fast() int { << 0 }

fn netpoll_blocking_wid(s int) int { << -1 }
fn netpoll_fd_close(fd int) {}
fn netpoll_has_io_waiters(s int) bool { << false }
fn netpoll_has_mt_sources(s int) bool { << false }
fn netpoll_has_waiters(s int) bool { << false }
fn netpoll_is_polling(s int, mt int) bool { << false }
fn netpoll_park_waiter_mt(s int, mt int, wid int, t int) {}
fn netpoll_poll_mt(s int, mt int, wid int, blocking bool) bool { << false }
fn netpoll_poll_st(s int, blocking bool) {}
fn netpoll_timer_count(s int) int { << 0 }
fn netpoll_waiter_count(s int) int { << 0 }
fn netpoll_wake(s int) {}
pub fn task_poll_wait(fd int, events int, timeout_ms int) int { << -38 }
fn task_wait_timer_mt(done int, deadline int) {}

fn win_call(slot int, a int, b int, c int, d int, e int, f int) int { << 0 }
fn win_callp(f int, a int, b int, c int, d int, e int, g int) int { << 0 }
fn win_close(fd int) int { << 0 }
fn win_cwd(out int) {}
fn win_exec(app int, cmd int, dir int, out_fd int, in_fd int, err_fd int, file int, both bool, cancel_ptr int, has_deadline bool, deadline int) int { << 0 }
fn win_fn(slot int, dll string, name string) int { << 0 }
fn win_host_name(out int) {}
fn win_init_args() {}
fn win_kill_proc(hp int, sig int) string { << "" }
fn win_lseek(fd int, off int, whence int) int { << 0 }
fn win_now_ns() int { << 0 }
fn win_now_wall() int { << 0 }
fn win_num_cpu() int { << 1 }
fn win_open(path int, flags int) int { << 0 }
fn win_poll(fd int, events int, timeout_ms int) int { << 0 }
fn win_poll_batch_fds(pfd int, tasks int, count int, timeout_ms int) int { << 0 }
fn win_random(buf int, n int) int { << 0 }
fn win_read(fd int, p int, n int) int { << 0 }
fn win_set_env_var(name int, val int, unset bool) {}
fn win_signal_configure(interest int) {}
fn win_signal_pending(wait_ms int) int { << 0 }
fn win_sleep(ns int) {}
fn win_spawn_proc(path_d int, args_d int, dir_d int, env_d int, has_env bool, in_fd int, out_fd int, err_fd int) HostIntRes { << HostIntRes{val: -1, err: "os/exec: unsupported in the playground"} }
fn win_wait_proc(hp int, nohang bool) HostIntRes { << HostIntRes{val: -1, err: "os/exec: unsupported in the playground"} }
fn win_write(fd int, p int, n int) int { << 0 }
fn win_write_file(fd int, p int, n int) int { << 0 }
fn xacp_output_append(fd int, buf int, size int) {}
fn xuos_avx2_enabled() bool { << false }
fn xuos_is_tcp_vfd(fd int) bool { << false }
fn xuos_now_ns() int { << 0 }
fn xuos_num_cpu() int { << 1 }
fn xuos_pid() int { << 0 }
fn xuos_tcp_close(fd int) int { << 0 }
fn xuos_wall_ns() int { << 0 }
pub fn xuos_dup2_fd(oldfd int, newfd int) int { << -1 }
fn xuos_exec_kill_raw(pid int, sig int) int { << -1 }
pub fn xuos_is_pipe_vfd(fd int) bool { << false }
pub fn xuos_is_vfs_vfd(fd int) bool { << false }
fn xuos_spawn_proc_fast(path &string, args &[]string, dir &string, env &[]string, has_env bool, in_fd int, out_fd int, err_fd int) HostIntRes { << HostIntRes{val: -1, err: "os/exec: unsupported in the playground"} }
fn xuos_system_fast(cmd_desc int) int { << -1 }
fn xuos_vfd_poll_ms(fd int, events int, timeout_ms int) int { << 0 }
pub fn xuos_vfs_close_any(fd int) int { << -1 }
fn xuos_wait_proc_fast(pid int, nohang bool) HostIntRes { << HostIntRes{val: -1, err: "os/exec: unsupported in the playground"} }
fn xuos_consume_prewarm_heap(min_bytes int, out_end $&int) int { << 0 }
fn xuos_consume_prewarm_stack(is_tiny bool, min_bytes int, out_end $&int) int { << 0 }
pub fn xuos_sha512_can_hw() bool { << false }
pub fn xuos_sha512_compress_arr(st8 $&[8]int, s &string, off int, blocks int, k80 &[80]int) bool { << false }
fn xuos_vmar_arena_alloc(size int) int { << 0 }
pub fn xuos_is_unix_vfd(fd int) bool { << false }
fn xuos_sleep_ns_fast(ns int) bool { << false }
fn xuos_unix_close(fd int) int { << -1 }
fn xuos_unix_poll_ms(fd int, events int, timeout_ms int) int { << 0 }
fn xuos_tcp_poll_ms(fd int, events int, timeout_ms int) int { << 0 }
fn xuos_mem_copy_avx2_raw(dst int, src int, n int) {}
fn xuos_mem_zero_avx2_raw(dst int, n int) {}
pub fn p25_view_find_byte_raw(s &string, off int, n int, c int) int {
    p := str_ptr(s) + off
    want := c & 255
    $i := 0
    while i < n {
        if rt_load(p + i, 1) == want { << i }
        i += 1
    }
    << -1
}
pub fn xuos_simd_find_byte_ptr(p int, n int, b int) int {
    want := b & 255
    $i := 0
    while i < n {
        if rt_load(p + i, 1) == want { << i }
        i += 1
    }
    << -1
}
pub fn xuos_simd_find_any3(s &string, b0 int, b1 int, b2 int, from int) int {
    p := str_ptr(s)
    $i := from
    while i < s.len {
        c := rt_load(p + i, 1)
        if c == b0 || c == b1 || c == b2 { << i }
        i += 1
    }
    << -1
}
pub fn lzw_grow_buf(buf &string, used int, need int, limit int) string { << "" }
fn p28_xun_utf8_step_ptr(p int, n int, i int, b int) int { << i + 1 }
pub fn p26_json_scan_number_raw(src &string, start int, err_kind $&int) int { << start }
fn wasi_resolve(p int) int { << -1 }
pub fn xuos_avx2_active() bool { << false }
pub fn xuos_json_scan_plain_ptr(p int, n int) int { << 0 }
pub fn xuos_json_scan_plain(s &string, from int) int { << from }
pub fn xuos_adler32_update(d int, data &string) int { << d }
fn md5_hex_word(v int) int { << 0 }
fn md5_store_hex_bytes(dst int, hex int, v int) {}
pub fn md5_can_reuse_owned32(s &string) bool { << false }
pub fn aes_clone_table256(tbl &[256]int) []int { << []int{} }
fn p28_sym_hash_ptr(p int, n int) int { << 0 }
fn p28_sym_bucket_raw(h int, mask int) int { << 0 }
pub fn p28_sym_grow_raw(bytes &string, starts &[]int, lens &[]int, table $&[]int, count int, cap_p $&int) {}
fn p25_reverse_words8_raw(ap int, n int) {
    $i := 0
    $j := n - 1
    while i < j {
        io := i << 3
        jo := j << 3
        vi := rt_load(ap + io, 8)
        rt_store(ap + io, 8, rt_load(ap + jo, 8))
        rt_store(ap + jo, 8, vi)
        i += 1
        j -= 1
    }
}
"""


def embed_sources(src: Path, out: Path) -> None:
    core_files = [
        *(p for p in (src / "runtime/core").glob("*.xu") if p.name not in OMIT_CORE_FILES),
        *(src / "errors").glob("*.xu"),
        src / "runtime/str_algo.xu",
        src / "runtime/map_algo.xu",
    ]
    ext_files = [
        *(src / "math/bits").glob("*.xu"),
    ]
    lines = ["@main", "#xu/ast"]
    lines.append("fn add_core(p $&ast.Program) {")
    for path in sorted(core_files):
        if path.name.startswith(("test.", "test_")):
            continue
        name = path.relative_to(src).as_posix()
        text = path.read_text(encoding="utf-8")
        if name == "runtime/core/intrin.xu" and "bits.trailing_zeros(hits)" in text:
            text = text.replace("#math/bits\n", "")
            helper = (
                "fn intrin_trailing_zeros(x int) int {\n"
                "    if x == 0 { << 64 }\n"
                "    $n := 0\n"
                "    $v := x\n"
                "    if (v & 0xffffffff) == 0 {\n"
                "        n = n + 32\n"
                "        v = v >> 32\n"
                "    }\n"
                "    if (v & 0xffff) == 0 {\n"
                "        n = n + 16\n"
                "        v = v >> 16\n"
                "    }\n"
                "    if (v & 0xff) == 0 {\n"
                "        n = n + 8\n"
                "        v = v >> 8\n"
                "    }\n"
                "    if (v & 0xf) == 0 {\n"
                "        n = n + 4\n"
                "        v = v >> 4\n"
                "    }\n"
                "    if (v & 0x3) == 0 {\n"
                "        n = n + 2\n"
                "        v = v >> 2\n"
                "    }\n"
                "    if (v & 0x1) == 0 {\n"
                "        n = n + 1\n"
                "    }\n"
                "    << n\n"
                "}\n"
            )
            text = text.replace("bits.trailing_zeros(hits)", "intrin_trailing_zeros(hits)") + "\n" + helper
        literal = json.dumps(text, ensure_ascii=False).replace("$", "\\$")
        lines.append(f'    add_source(p, {literal}, "{name}")')
    stub_lit = json.dumps(SANDBOX_CORE_STUBS, ensure_ascii=False).replace("$", "\\$")
    lines.append(f'    add_source(p, {stub_lit}, "runtime/core/sandbox_stubs.xu")')
    lines.append("}")
    lines.append("fn add_extended_core(p $&ast.Program) {")
    for path in sorted(ext_files):
        if path.name.startswith(("test.", "test_")):
            continue
        name = path.relative_to(src).as_posix()
        literal = json.dumps(path.read_text(encoding="utf-8"), ensure_ascii=False).replace("$", "\\$")
        lines.append(f'    add_source(p, {literal}, "{name}")')
    lines.append("}")
    lines.append("fn add_browser_ui(p $&ast.Program, full bool) {")
    for name in UI_SOURCES[:3]:
        lines.append(f'    add_source(p, playground_std_{name}(), "{name}.xu")')
    lines.append("    if !full { << }")
    for name in UI_SOURCES[3:]:
        if name == "webgl":
            continue
        lines.append(f'    add_source(p, playground_std_{name}(), "{name}.xu")')
    lines.append("}")
    lines.append("fn add_webgl_ui(p $&ast.Program) {")
    lines.append('    add_source(p, playground_std_webgl(), "webgl.xu")')
    lines.append("}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def finalize_module(module: bytes, version: str, sources: list[Path]) -> tuple[bytes, int]:
    if not module.startswith(WASM_HEADER):
        raise ValueError("Invalid WebAssembly output")
    wasm = runpy.run_path(str(ROOT / "scripts/link-playground-float.py"))
    uleb, read_u, read_name, sections = (wasm[name] for name in ("uleb", "read_u", "read_name", "sections"))
    parts = list(sections(module))
    exports = {}
    for tag, payload in parts:
        if tag != 0:
            continue
        name, pos = read_name(payload, 0)
        if name != "name":
            continue
        while pos < len(payload):
            sub = payload[pos]
            size, start = read_u(payload, pos + 1)
            if sub == 1:
                count, cursor = read_u(payload, start)
                for _ in range(count):
                    index, cursor = read_u(payload, cursor)
                    label, cursor = read_name(payload, cursor)
                    if label.startswith("_xu_main_") and label[9:] in PLAYGROUND_EXPORTS:
                        exports[label[9:]] = index
            pos = start + size
    if exports.keys() != set(PLAYGROUND_EXPORTS):
        raise ValueError("Missing typed playground entry points")
    output = bytearray(WASM_HEADER)
    minimum_pages = None
    for tag, payload in parts:
        if tag == 5:
            count, pos = read_u(payload, 0)
            flags, pos = read_u(payload, pos)
            minimum, pos = read_u(payload, pos)
            if count != 1 or flags != 0 or pos != len(payload) or minimum > MAX_MEMORY_PAGES:
                raise ValueError("Unexpected Xu WebAssembly memory declaration")
            payload = b"\x01\x01" + uleb(minimum) + uleb(MAX_MEMORY_PAGES)
            minimum_pages = minimum
        if tag == 7:
            count, pos = read_u(payload, 0)
            payload = uleb(count + len(exports)) + payload[pos:]
            for name in PLAYGROUND_EXPORTS:
                encoded = name.encode("utf-8")
                payload += uleb(len(encoded)) + encoded + b"\x00" + uleb(exports[name])
        output.extend(bytes([tag]) + uleb(len(payload)) + payload)
    if minimum_pages is None:
        raise ValueError("Missing Xu WebAssembly memory declaration")
    digest = hashlib.sha256()
    for source in sources:
        digest.update(hashlib.sha256(source.read_text(encoding="utf-8").encode("utf-8")).digest())
    identity = json.dumps({"xu_version": version, "target": "wasm32-wasi",
                           "sources_sha256": digest.hexdigest()}).encode("utf-8")
    name = b"xu.source"
    payload = uleb(len(name)) + name + identity
    output.extend(b"\x00" + uleb(len(payload)) + payload)
    return bytes(output), minimum_pages


def build(sdk: Path, output: Path, compiler: Path | None = None) -> None:
    sdk = sdk.resolve()
    output = output.resolve()
    src = sdk / "src"
    version = (sdk / "VERSION").read_text(encoding="utf-8").strip()
    allow_dev = os.environ.get("XU_ALLOW_DEV") == "1"
    version_pattern = r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    if allow_dev:
        expected = os.environ.get("XU_RELEASE_VERSION", version)
        prerelease = r"(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)"
        version_pattern += rf"(?:-{prerelease}(?:\.{prerelease})*)?"
    else:
        expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if version != expected or not re.fullmatch(version_pattern, version):
        raise ValueError(f"Expected Xu SDK {expected}, got {version}")
    compiler = compiler.resolve() if compiler else sdk / "bin" / ("xu.exe" if os.name == "nt" else "xu")
    banner = subprocess.check_output([str(compiler), "--version"], encoding="utf-8")
    identity = re.search(r"Xu Compiler Toolchain v(\S+)", banner)
    if not identity or identity[1] != version:
        raise ValueError(f"Compiler version must match the SDK version {version}")
    if allow_dev:
        print("WARNING: XU_ALLOW_DEV=1 creates a local development build.", file=sys.stderr)

    env = os.environ.copy()
    env.update(XU_ROOT=str(sdk), XU_STDLIB_ROOT=str(src), XUPATH="")
    for key in ("XUOS", "XUARCH", "XU_ALLOW_DEV", "XU_BOOT_EXTRA", "XU_SEED", "XU_ALLOW_ORACLE_SEED"):
        env.pop(key, None)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xu-playground-typed-") as tmp:
        tmp = Path(tmp)
        stdlib_root = src
        checker_path = src / "xu/checker/checker.xu"
        if checker_path.exists():
            checker_text = checker_path.read_text(encoding="utf-8")
            if 'c.borrow_check_fn(p, c.env.fndecl[i])' in checker_text and 'mod_id == "main"' not in checker_text:
                import shutil
                patched_src = tmp / "src"
                shutil.copytree(src, patched_src)
                patched_checker = patched_src / "xu/checker/checker.xu"
                patched_text = checker_text.replace(
                    "        if c.env.error_count == err0 {\n            c.borrow_check_fn(p, c.env.fndecl[i])\n        }",
                    '        if c.env.error_count == err0 {\n            if c.env.fns[i].mod_id == "main" || c.env.fns[i].mod_id.len == 0 {\n                c.borrow_check_fn(p, c.env.fndecl[i])\n            }\n        }'
                )
                patched_checker.write_text(patched_text, encoding="utf-8")
                stdlib_root = patched_src

        embedded = tmp / "embedded_core.xu"
        embed_sources(src, embedded)
        stdlib = tmp / "embedded_ui.xu"
        tools = runpy.run_path(str(ROOT / "scripts/build-xu-playground.py"))
        stdlib.write_text(tools["embedded_stdlib"](ROOT, sdk, merge="add_source", include_maps=False),
                          encoding="utf-8")
        env["XU_CACHE"] = str(tmp / "cache")
        env["XU_STDLIB_ROOT"] = str(stdlib_root)
        sources = [RUNTIME / "main.xu", RUNTIME / "machine.xu", RUNTIME / "floats.xu", embedded, stdlib]
        compiled = tmp / "xu-play.wasm"
        subprocess.run([str(compiler), "build", *map(str, sources), "--target", "wasm32-wasi",
                        "-o", str(compiled)], cwd=sdk, env=env, check=True)
        module, initial_pages = finalize_module(compiled.read_bytes(), version, sources)
        compiled.write_bytes(module)
        unoptimized_bytes = tools["optimize"](ROOT, compiled)
        if (sdk / "VERSION").read_text(encoding="utf-8").strip() != version:
            raise ValueError("Xu SDK version changed during the playground build")
        module = compiled.read_bytes()
        output.write_bytes(module)
        (output.parent / "build.json").write_text(json.dumps({
            "xu_version": version,
            "target": "wasm32-wasi",
            "initial_memory_bytes": initial_pages * 65536,
            "memory_limit_bytes": MAX_MEMORY_PAGES * 65536,
            "optimizer": {"name": "binaryen", "version": tools["OPTIMIZER_VERSION"],
                          "flags": tools["OPTIMIZER_FLAGS"]},
            "unoptimized_bytes": unoptimized_bytes,
            "wasm_bytes": len(module),
            "gzip_bytes": len(gzip.compress(module, compresslevel=9, mtime=0)),
            "wasm_sha256": hashlib.sha256(module).hexdigest(),
            "widget_sources_sha256": hashlib.sha256(
                (ROOT / "playground/stdlib/desktop-sources.json").read_bytes()
            ).hexdigest(),
            **({"dev_build": True} if allow_dev else {}),
        }, indent=2) + "\n", encoding="utf-8")
    print(f"Xu {version} playground built: {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--compiler", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "build/playground/xu-play.wasm")
    args = parser.parse_args()
    build(args.sdk, args.out, args.compiler)


if __name__ == "__main__":
    main()
