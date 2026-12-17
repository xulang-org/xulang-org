#!/usr/bin/env python3
"""Compile the pure-Nexus procedural 3D mascot runtime to wasm32-wasi."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    ROOT / "playground/mascot/main.xu",
    ROOT / "playground/mascot/panda_geom.xu",
)
WASM_HEADER = b"\x00asm\x01\x00\x00\x00"
MAX_MEMORY_PAGES = 1024
EXPORTS = ("mascot_build_scene", "mascot_step", "mascot_pick")


OPTIMIZER_VERSION = "132.0.0"
OPTIMIZER_FLAGS = [
    "-Oz",
    "--converge",
    "--strip-debug",
    "--enable-bulk-memory",
    "--enable-bulk-memory-opt",
    "--enable-nontrapping-float-to-int",
]


def optimize_wasm(wasm: Path) -> int:
    """Run pinned Binaryen wasm-opt -Oz on the mascot WASM module."""
    package = ROOT / "node_modules/binaryen"
    metadata = package / "package.json"
    node = shutil.which("node")
    if not node or not metadata.is_file():
        raise RuntimeError("WASM optimization requires Node.js 22+ and npm ci")
    if json.loads(metadata.read_text(encoding="utf-8"))["version"] != OPTIMIZER_VERSION:
        raise RuntimeError("WASM optimizer version does not match package-lock.json; run npm ci")
    before = wasm.stat().st_size
    output = wasm.with_suffix(".optimized.wasm")
    opt_env = os.environ.copy()
    opt_env["BINARYEN_CORES"] = "1"
    subprocess.run(
        [node, str(package / "bin/wasm-opt"), str(wasm), *OPTIMIZER_FLAGS, "-o", str(output)],
        env=opt_env,
        check=True,
    )
    output.replace(wasm)
    print(f"Mascot WASM optimized: {before} -> {wasm.stat().st_size} bytes (Binaryen {OPTIMIZER_VERSION} -Oz)")
    return before


def resolve_nexus(explicit: Path | None = None) -> Path:
    """Resolve the local or staged Nexus Engine checkout containing xu.xun."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(explicit)
    env_nexus = os.environ.get("NEXUS_ROOT", "").strip()
    if env_nexus:
        candidates.append(Path(env_nexus))
    candidates.extend([ROOT / "build/nexus", ROOT.parent / "nexus"])
    for cand in candidates:
        resolved = cand.resolve()
        if (resolved / "xu.xun").is_file():
            return resolved
    raise FileNotFoundError(
        "Unable to locate Nexus Engine checkout (xu.xun). Pass --nexus or set NEXUS_ROOT."
    )


def finalize_module(module: bytes, version: str) -> bytes:
    """Export mascot_* WASI entrypoints from the custom name section and cap memory pages."""
    if not module.startswith(WASM_HEADER):
        raise ValueError("Invalid WebAssembly output")
    wasm = runpy.run_path(str(ROOT / "scripts/link-playground-float.py"))
    uleb, read_u, read_name, sections = (wasm[name] for name in ("uleb", "read_u", "read_name", "sections"))
    parts = list(sections(module))
    exports: dict[str, int] = {}
    existing_exports: set[str] = set()
    for tag, payload in parts:
        if tag == 7:
            count, cursor = read_u(payload, 0)
            for _ in range(count):
                ename, cursor = read_name(payload, cursor)
                _kind = payload[cursor]
                _idx, cursor = read_u(payload, cursor + 1)
                existing_exports.add(ename)
        elif tag == 0:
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
                        if label.startswith("_xu_main_") and label[9:] in EXPORTS:
                            exports[label[9:]] = index
                pos = start + size
    missing = set(EXPORTS) - (exports.keys() | existing_exports)
    if missing:
        raise ValueError(f"Missing mascot WASM entrypoints: {sorted(missing)}")

    output = bytearray(WASM_HEADER)
    for tag, payload in parts:
        if tag == 5:
            count, pos = read_u(payload, 0)
            flags, pos = read_u(payload, pos)
            minimum, pos = read_u(payload, pos)
            if count == 1 and flags == 0 and pos == len(payload) and minimum <= MAX_MEMORY_PAGES:
                payload = b"\x01\x01" + uleb(minimum) + uleb(MAX_MEMORY_PAGES)
        elif tag == 7:
            to_add = [fn for fn in EXPORTS if fn not in existing_exports]
            if to_add:
                count, pos = read_u(payload, 0)
                payload = uleb(count + len(to_add)) + payload[pos:]
                for fn in to_add:
                    encoded = fn.encode("utf-8")
                    payload += uleb(len(encoded)) + encoded + b"\x00" + uleb(exports[fn])
        output.extend(bytes([tag]) + uleb(len(payload)) + payload)

    src_digest = hashlib.sha256()
    for sf in SOURCE_FILES:
        src_digest.update(hashlib.sha256(sf.read_text(encoding="utf-8").encode("utf-8")).digest())
    identity = json.dumps(
        {"xu_version": version, "target": "wasm32-wasi", "sources_sha256": src_digest.hexdigest()}
    ).encode("utf-8")
    sec_name = b"xu.source"
    sec_payload = uleb(len(sec_name)) + sec_name + identity
    output.extend(b"\x00" + uleb(len(sec_payload)) + sec_payload)
    return bytes(output)


def build(sdk: Path, output: Path, compiler: Path | None = None, nexus: Path | None = None) -> None:
    sdk = sdk.resolve()
    nexus_root = resolve_nexus(nexus)
    output = output.resolve()
    compiler = compiler.resolve() if compiler else sdk / "bin" / ("xu.exe" if os.name == "nt" else "xu")
    banner = subprocess.check_output([str(compiler), "--version"], encoding="utf-8")
    identity = re.search(r"Xu Compiler Toolchain v(\S+)", banner)
    if not identity:
        raise ValueError("Unable to identify Xu compiler version")
    xu_version = identity[1]

    env = os.environ.copy()
    env.update(XU_ROOT=str(sdk), XU_STDLIB_ROOT=str(sdk / "src"), XUPATH="")
    for key in ("XUOS", "XUARCH", "XU_BOOT_EXTRA", "XU_SEED", "XU_ALLOW_ORACLE_SEED"):
        env.pop(key, None)

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xu-mascot-wasm-") as tmp:
        tmp_path = Path(tmp)
        env["XU_CACHE"] = str(tmp_path / "cache")
        stage_dir = tmp_path / "src"
        stage_dir.mkdir()
        for sf in SOURCE_FILES:
            shutil.copyfile(sf, stage_dir / sf.name)
        (stage_dir / "xu.xun").write_text(
            f'module: xu/site/mascot\n'
            f'version: !ver 0.2.0\n'
            f'xu: !ver {xu_version}\n'
            f'require:\n'
            f'  "github.com/xulang-org/nexus": file:{nexus_root}\n',
            encoding="utf-8",
        )
        compiled = tmp_path / "xu-mascot-3d.wasm"
        help_out = subprocess.check_output([str(compiler), "build", "--help"], encoding="utf-8", errors="ignore")
        export_flags: list[str] = []
        if "--wasm-export" in help_out:
            for fn in EXPORTS:
                export_flags.extend(["--wasm-export", fn])
        subprocess.run(
            [
                str(compiler),
                "build",
                str(stage_dir),
                "--target",
                "wasm32-wasi",
                *export_flags,
                "-o",
                str(compiled),
            ],
            cwd=stage_dir,
            env=env,
            check=True,
        )
        raw = finalize_module(compiled.read_bytes(), xu_version)
        compiled.write_bytes(raw)
        unoptimized_bytes = len(raw)

        # Run pinned binaryen wasm-opt -Oz if Node.js 22+ & node_modules/binaryen are available.
        opt_used = None
        if (ROOT / "node_modules/binaryen/package.json").is_file():
            try:
                unoptimized_bytes = optimize_wasm(compiled)
                raw = compiled.read_bytes()
                opt_used = {"name": "binaryen", "version": OPTIMIZER_VERSION, "flags": OPTIMIZER_FLAGS}
            except Exception as exc:
                print(f"Note: skipping binaryen wasm-opt ({exc})")

        src_hash = hashlib.sha256()
        for sf in SOURCE_FILES:
            src_hash.update(hashlib.sha256(sf.read_bytes()).digest())
        output.write_bytes(raw)
        (output.parent / "build.json").write_text(
            json.dumps(
                {
                    "xu_version": xu_version,
                    "engine": "nexus",
                    "model_format": "nexus-procedural",
                    "target": "wasm32-wasi",
                    "exports": list(EXPORTS),
                    **({"optimizer": opt_used} if opt_used else {}),
                    "unoptimized_bytes": unoptimized_bytes,
                    "wasm_bytes": len(raw),
                    "gzip_bytes": len(gzip.compress(raw, compresslevel=9, mtime=0)),
                    "wasm_sha256": hashlib.sha256(raw).hexdigest(),
                    "source_sha256": src_hash.hexdigest(),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    print(f"Xu {xu_version} Nexus mascot 3D WASM built: {output} ({len(raw)} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, default=ROOT.parent / "xu")
    parser.add_argument("--compiler", type=Path)
    parser.add_argument("--nexus", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "build/mascot/xu-mascot-3d.wasm")
    args = parser.parse_args()
    build(args.sdk, args.out, args.compiler, args.nexus)


if __name__ == "__main__":
    main()
