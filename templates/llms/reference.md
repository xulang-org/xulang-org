## Additional syntax examples

Each block is a complete independent program from the site's playground examples or ownership tutorial. Save one at a time as `main.xu`.

### Bindings and mutability

{{example:bindings}}

### Structs and methods

{{example:structs}}

### Borrowing

`&T` denotes a shared borrow; `$&T` denotes an exclusive mutable borrow. Follow compiler diagnostics for inferred ownership and borrow lifetimes.

{{example:ownership}}

### Loops and control flow

`<-` breaks a loop and `->` continues it. `<<` returns from a function; `<<<` exits the process.

{{example:loop_control}}

## Project manifest and dependency workflow

Place the project beside the extracted SDK directory named `xu-v{{xu_version}}`, or adjust the local path below to the installed SDK's packages directory:

```xun
module: myapp
version: !ver 0.1.0
xu: !ver {{xu_version}}
require:
  "github.com/xulang-org/packages": file:../xu-v{{xu_version}}/packages
```

From the project root, run:

```sh
xu install
xu check main.xu --offline
xu build main.xu --frozen -o app
```

Commit the application manifest and lockfile for reproducibility. For fetching the SDK's exact source commit instead of using a local bundle, follow https://xulang.org/docs/packages/. Native bridge artifacts may require separate preparation; installing Xu source dependencies does not build those artifacts.

## Tests

Save this as `test.example.xu`:

```xu
@main

fn test_add() {
    assert(1 + 1 == 2)
}
```

Run `xu test test.example.xu -v`. Benchmark functions follow the same filename and signature restrictions, use the `bench_` prefix, and are selected with `-bench REGEXP`.

## Native container metadata

The product `xu native pack` writes top-level `abi`, `format`, `module`, and `slices` metadata. Export signatures are stored in each slice's XUOBJ metadata. The source-tree Python helper `scripts/xunative.py` also retains fields copied from its input manifest, including `exports`; consumers must not assume every product-generated container has top-level `exports`.

Packing multiple target slices and linking a native executable are separate capabilities. The one-step macOS link path needs the macOS C toolchain. For other targets, emit XUOBJ with `--emit-obj`, convert to a platform object, and use the target's external linker. See https://xulang.org/docs/native/ for platform scope.

## Local AI inference and numerical APIs

These features are available in Xu 0.16.0+ using the matching compiler and standard library (built-in Mach-O ad-hoc signing requires no manual `codesign` on Apple Silicon). The standalone `xllm` engine (spun out from `examples/llm_engine`) lives at https://github.com/xulang-org/xllm:

```sh
git clone https://github.com/xulang-org/xllm.git && cd xllm
make build
# builds build/xllm with --tensor-fusion --tensor-fast-math (or make build-strict for strict IEEE rounding)
```

```sh
./build/xllm generate ./model.gguf 'ids:1,7,42' 16 0 40 --threads 4 --ctx 128 --kv-dtype f16 --top-p 900 --min-p 50 --repeat-penalty 1100 --presence-penalty 100 --frequency-penalty 50 --seed 42
./build/xllm generate ./model.gguf 'ids:1,7,42' 16 0 40 --gpu
./build/xllm serve ./model.gguf 127.0.0.1:8080 --threads 4 --kv-dtype bf16 --max-slots 4 --api-key secret
```

The `#tensor` module provides `F16`, `BF16`, four `FP8` variants (`Fp8E4M3Fn`, `Fp8E5M2`, `Fp8E4M3Fnuz`, `Fp8E5M2Fnuz`), `dequant_f16_to_f32`, `dequant_bf16_to_f32`, `TensorView` (`reshape`, `permute`, `read_f32_bytes`, `write_f32_bytes`), `Q4Block`/`Q5Block`/`Q8Block`/`Q4KBlock`/`Q5KBlock`/`Q6KBlock` (`read_q4_k`, `read_q5_k`, `read_q6_k`, `Q8_K_BYTES`, `dot_*_bytes_f32`, `dot_*_row_f32`, `quantize_q5_0_row`, `quantize_q8_k_row`, `dot_q4_k_q8_k_row_f32`, `dot_q5_k_q8_k_row_f32`, `dot_q6_k_q8_k_row_f32`), and 47 pure-Xu primitives (`dot_f32`, `axpy_f32`, `vadd_f32`, `vsub_f32`, `vmul_f32`, `vscale_f32`, `silu_f32`, `gelu_f32`, `rmsnorm_f32`, `add_rmsnorm_f32`, `layernorm_f32`, `l2_normalize_f32`, `cosine_similarity_f32`, `topk_cosine_f32`, `softmax_f32`, `log_softmax_f32`, `swiglu_f32`, `geglu_f32`, `moe_router_f32`, `conv1d_causal_step_f32`, `ssm_scan_step_f32`, `linear_attn_step_f32`, `conv2d_patch_embed_f32`, `mha_sdpa_f32`, `avg_pool2d_f32`, `rope_f32`, `rope_interleaved_f32`, `rope_yarn_f32`, `matvec_f32`, `matmul_f32`, `argmax_f32`, `topk_f32`, `quantize_q8_0`, `quantize_q4_0_row`, `cross_entropy_grad_f32`, `adamw_step_f32`, `lora_add_f32`, `lora_backward_f32`, `rmsnorm_backward_f32`, `layernorm_backward_f32`, `swiglu_backward_f32`, `softmax_backward_f32`, `grad_clip_norm_f32`, `kl_div_grad_f32`, `dpo_loss_grad_f32`, `ppo_clip_grad_f32`, `grpo_advantages_f32`). In standalone `xllm` (`main.xu` + pure-stdlib `mt`/`gpu_metal`/`models`/`vision`/`gbnf`/`quantize` subpackages), the engine provides zero-copy `mmap` `--threads N` multi-threaded CPU inference and pure-Xu Apple Silicon Metal GPU offload (`--gpu` / `-ngl N` via stdlib `#gpu`), `inspect`, local `models list|rm|pull` (`hf://org/repo/file`, `--models-dir`), native Multimodal VLM (`--mmproj` supporting both `mmproj.gguf` F32/F16/BF16 and SafeTensors ViT+MLP, PNG/JPEG/PPM/BMP/base64/`rgb:`, bilinear resize, configurable `image_mean`/`image_std`, `http(s)://` `image_url`, inline `<image>` interleaving), offline HF-sharded/single SafeTensors & GGUF `quantize` (`--type q4_0|q8_0|q4_k|q5_k|q6_k|q4_k_m|q5_k_m`), loads HuggingFace model directories (`config.json`, single or sharded `model.safetensors.index.json`, `tokenizer.json`, `tokenizer_config.json`, F32/F16/BF16/FP8), single-file Safetensors, `VocabIndex` Trie + `GbnfMaskCache` GBNF & JSON Schema grammar constrained decoding (CLI `--grammar`/`--json-schema`/`--gbnf-max-branches` supporting `$ref`/`$defs`/`allOf`/`pattern` & HTTP `grammar`/`response_format`/`text.format`), PEFT SafeTensors LoRA adapters (`--lora`, `--lora-scale`, offline `merge-lora`), sliding-window `perplexity` (`--stride`), pure-Xu SFT `train-lora`/`train-dpo`/`train-grpo`/`train-rlvr`/`train-distill`, lossless `--draft` speculative decoding, Mamba SSM & Hybrid Attention+SSM GGUF, GGUF v2/v3 (`F32`/`F16`/`BF16`/`FP8`/`Q4_0`/`Q4_1`/`Q5_0`/`Q5_1`/`Q8_0`/`Q2_K`–`Q8_K` + `--q8k-act`, Gemma-4, DeepSeek MLA, MoE + shared experts, YaRN RoPE), paged KV caches (`--kv-dtype`), SentencePiece + GPT-2 BPE merges, $O(L)$ sampling, and a continuous-batching HTTP server serving OpenAI (`/v1/completions`, `/v1/chat/completions`, stateful `POST /v1/responses`, `/v1/embeddings`), Anthropic (`/v1/messages`), Ollama (`/api/tags`, `/api/generate`, `/api/chat` sync & `application/x-ndjson`), and Prometheus `GET /metrics`.

`--tensor-fusion` / `XU_TENSOR_FUSION=1` enables pattern matching for eligible Xu loops on optimized native ARM64 (NEON/SDOT) and x64 (SSE2/SSSE3) targets including K-quant SIMD kernels, `__xu_tensor_vsub_f32`, `__xu_tensor_vmul_f32`, `gemm4x8_q8_0_p4k4`, and paged attention across `head_dim % 4 == 0`. `--tensor-fast-math` / `XU_TENSOR_FAST_MATH=1` permits floating-point reassociation or fused multiply-add in eligible kernels. `github.com/xulang-org/packages` (55 packages) provides multi-backend GPU packages (`gpu` unified facade `BACKEND_METAL`/`CUDA`/`VULKAN`/`CPU`, `llm_metal` Apple Silicon GPU Transformer inference & `MetalLoRA` training, `metal`/`metal_native` 176 symbols + Metal K-quant SIMD GEMV, pure-Xu `dlopen` `cuda_native`, pure-Xu `dlopen` + SPIR-V 1.0 `vulkan_native`), alongside `synth`, `openai` (11 presets), `cohere`, `gateway` (`ProviderPassthrough` + Redis distributed state `set_redis_pool`/`set_redis_url`/`set_cache_ttl`), `prompt`, `anthropic`, `gemini`, `mcp` (`2025-03-26`), `a2a` (`set_api_key`/`set_auth_hook` + `set_sqlite_store` + SSE `tasks/sendSubscribe`), `agent` (4-runtime parity, cross-provider `AgentSwarm` `add_anthropic_member`/`add_gemini_member`/`add_responses_member`, pluggable `set_token_counter`, SQLite memory/session/graph checkpoints, `SKILL.md` skills, parallel HITL `StateGraph`, OTLP/Prometheus), `guardrails` (`strict_policy`, `normalize_for_detection`, `check_input_strict`), `eval` (`evaluate_json_schema_raw`, `pass_at_k`, Ragas triad, LLM judges), `rag` (`PgVectorPool` pooled pgvector, `PgVectorClient`, cached `SqliteVectorStore`, `QdrantVectorStore`, GraphRAG `KnowledgeGraph`), `postgres`, `sqlite` (`sqlite_native` pure-Xu `dlopen`), `qdrant`, `milvus`, and `chroma`.

Known AI boundaries and caveats:
- Standalone `xllm` runs zero-copy `mmap` multi-threaded CPU (`--threads N`) and Apple Silicon Metal GPU (`--gpu` / `-ngl N` via stdlib `#gpu`); use `packages/gpu` (`metal` / `cuda_native` / `vulkan_native` / CPU fallback) for NVIDIA CUDA / Vulkan GPU ops or `packages/llm_metal` for library-level Apple Silicon GPU inference.
- GGUF supports K-quants (`Q2_K`–`Q8_K`) and `Q4_1`/`Q5_1`, while imatrix `IQ1`–`IQ4` remain unsupported; image decoding covers PNG/JPEG/PPM/24-bit BMP; training targets single-node `f32` LoRA fine-tuning.
- Since `Xu 0.14.3`, `xu build` embeds Mach-O `LC_CODE_SIGNATURE` ad-hoc signatures automatically (no manual `codesign` required on Apple Silicon).
- In `packages`: `PgVectorPool` adds pooled pgvector queries while `PgVectorClient` retains single-conn compatibility; `rag.SqliteVectorStore` scans loaded rows in memory ($O(N)$ exact search, best under ~10k chunks; use `PgVectorPool` or `QdrantVectorStore` at scale); `gateway` SSE failover applies before the first chunk arrives; terminate TLS/RBAC in front of `a2a`; and pair `guardrails.strict_policy` with `check_safety_openai` against obfuscated evasion.

- With `#math`, `math.float16_to_f32(h int) f32` converts the IEEE 754 binary16 bit pattern in the low 16 bits of `h`. The pattern `0x3e00` converts to `1.5`. See https://xulang.org/api/math/#preview-float16_to_f32.
- `slice.reserve(n int)` is a built-in method on a mutable dynamic slice. It reserves capacity for at least `n` elements and preserves length and values. Pass a nonnegative element count. See https://xulang.org/api/slices/#reserve.
- `slice.resize_zero(n int)` is a built-in method on a mutable dynamic slice of integers, floats, or booleans. It preserves the prefix, zero-initializes the added elements when growing, and retains capacity when shrinking. See https://xulang.org/api/slices/#resize_zero.

## Xu 0.19.2, 0.19.1, 0.19.0, 0.18.8, 0.18.7, 0.18.6, 0.18.5, 0.18.4, 0.18.3, 0.18.2, 0.18.1, 0.17.2, 0.17.1 & 0.17.0 compiler, diagnostics, and target additions

- **Nim-inspired compiler evolution, Three-Pillar formal verification, `@pcc` supersonic stdlib, R55–R64, 3-axis slimming & `opt_const_stack_arr` hotfix (`0.19.1` / `0.19.2`)**: Adds binary user-package AST cache (`.xuast`/`.xub`, XUPA v6), deterministic parallel multi-file package parsing, typed public interface summaries (`.xui`, XUIF v1) with early cutoff, generalized `--ic`/`--fast` user-package function caching (`XUFC v7`), `strictNotNil` 4-state path-fact tracking (`XL009`/`XL010`), struct `@tag("...")`/`field_tag` and enum `@variants(E)`/`variant_*` reflection, deterministic Typed IR JSON export (`xu introspect --typed-ir`, JSONL `typed_ir`), repeatable `--plugin <path>` / `XU_PLUGIN` with second-pass re-verification and cache isolation, and explicit `=sink` in-place overwrite reuse (`dst = ~src`, `dst = src[lo:hi]`); adds in-compiler MIR pass translation validation (`opt_pass_tv.xu`, GVN/BCE) + Z3 `QF_ABV` verification, ARM64/x86-64/Wasm32+SIMD128 machine-code byte diff verifier (`mc_diff_verify.py`), and unified 6-suite `verify_formal_pillars.py`; ships `@pcc`-certified supersonic `compress/lz4`, `compress/zlib`/`flate` (with restored `push_u32_be` and `zlib.copy_stream` interop regression), 4/8-way AES-GCM with 4-block Karatsuba GHASH, and 4-way NEON/2-way SSE2 `crypto/chacha20poly1305`/XChaCha20; lands optimizer rounds `R55`–`R64` (`opt_jtab`, `opt_bit_algebra`, `opt_const_stack_arr`, ARM64 `cmp`/`cmn`/`tst` & `stp`/`ldp` pairing) and 3-axis slimming (`-1,914` net lines in `src/xu/`, `-82 KB` on `bin/xu`, `--size-aggressive` `hello` `__text` `-54.1%`); and in `0.19.2` fixes `csa_fold_and_cleanup` liveness and 16-iter `t_derived_ok` fixpoint convergence in `opt_const_stack_arr.xu` for read-only stack arrays with mixed constant + dynamic reads (`jpeg_dct_rle`, guarded in `test_opt_guards.py`).

- **Portable SIMD, `XUSCRIPT-2`, `@grad`/`@pcc`/`@kernel`, Optimizer R43–R53 & Code Deduplication Audit (`0.19.0`)**: Adds first-class portable 128-bit SIMD types and WebAssembly SIMD128 backend lowering alongside stdlib kernels, `const` generics, `@layout` deterministic memory views with view BCE, interface/guarded devirtualization (GDV), read-only wide-parameter elision, cross-target `comptime` queries, `xu size`, and Wasm `--strip` symbol redaction; adds reverse-mode autodiff MIR (`@grad`/`@custom_vjp`), proof-carrying code certificates (`@pcc`), MSL/SPIR-V GPU emitters (`@kernel`), `#gpu/ukernel`, and `#xacp`; upgrades the embedded scripting container/runtime to `XUSCRIPT-2` (single-pass StackMap verification, safepoint/IC/tiered AOT deoptimization, COW forking, deterministic replay, 4D fuel sandboxing, hot-swap rollback); ships 3-tier elastic coroutine stacks with physical shrinking and Windows lazy-commit TEB/`chkstk` probing, zero-copy host GPU buffers, and `core/sync` `WaitQueue` Abort Gate / $O(1)$ bulk detach; adds stdlib primitives (`ByteSet`/`SearchValues`, `FrozenMap`/`FrozenSet`, `BytePipe`, `RefSpan`, comptime JSON/HTTP codec + static router, `IoStep`, `IndexedHeap`) and `xulang-org/xllm` integration; lands optimizer rounds `R43`–`R53` (`16B sret reg2`, page-convex LICM, IPA RO promotion/borrow elision, POD slice reuse, XOR tree factoring, histogram slice narrowing, `BIN_V32_SHUFFLE` SLP, `VF=16` `BIN_V16B_EQ`, Z3 dead-trap probes); and consolidates duplicates across 22 commits (net `-5,611` lines; 20-line clones `2.70%` -> `1.77%`).

- **DX & LSP evolution, R32–R42 optimizations & size modes (`0.18.8`)**: Separates hard correctness (`xu check`) from quality/anti-pattern lints (`xu lint`, `XL001`–`XL008`), adds `xu debug --test [-run PATTERN]` with `--cfg`/`--offline`/`--frozen` and unifies `xu-lsp` incrementally over a resident `xu introspect --jsonl` process (Stage-3 semantic inlay hints, rich hover, borrow timeline, `match` quick-fixes); adds `??` coalescing, `@no_send`/`@no_sync`, and declarative `#ui/layout` while removing legacy `.xin` suffix logic; lands optimizer rounds `R32`–`R42` (`--timings`, prefix-path mutable receivers, narrow DSE/LICM, ping-pong slice reuse, loop fusion, Group-4 4x32 SIMD, geometric/dyadic affine VRP, NTT/FFT butterfly FMA SLP, outer counted-push slice len tracking, RO slice desc invariance), `--size`/`--opt-size` native & P2 deep WASM size optimizations, and redesigned `xu-setup` GUI installer.

- **Compiler speed overhaul, pure-Xu native backends & soundness (`0.18.6` / `0.18.7`)**: Adds `.xuast` v3 + `.xub` lazy stdlib function-body container, worklist-driven lazy checking & sparse lowering, prebuilt read-only AST/fn caches (`warm-prebuilt-cache`), compile-tag platform isolation (WASI, XuOS, Windows, 32-bit softfloat) with dead target-branch folding, on-demand `runtime/core_crypto` / `runtime/core_doc` sharding, and pure-Xu native `gpu`/`window`/`audio` backends replacing SDL3 across macOS, Linux, Windows, and XuOS; paired with 0.18.6 M1–M4 soundness gates, NLL exiting-arm borrow liveness, compact hash-table `bstmt` borrow context, ARM64 32-bit `ldp`/`stp` pairing + Z-flag countdown fusion, and 4 KiB static-PIE offset alignment.

- **Stdlib upgrades, MIR R18–R31, backend phases 20–31 & optimizer/WASM fixes (`0.18.3` / `0.18.4` / `0.18.5`)**: Adds `database/sqlite` (`options.xu`, `recovery.xu`), `encoding/protobuf`, `log/trace`, `net/dns`, `net/oauth2`, `os/atomic`, `time/cron`, `net/pool` TTL eviction, `net/smtp` MIME encoding, and `encoding/json` arena encoding; upgrades `runtime/core/map` SwissTable to 16-slot NEON/SSE2 SIMD + 128-bit folded hashing, `strings` search to rare-byte-pair SIMD + Two-Way $O(n)$, `sort` to branchless BlockQuicksort (`pdqsort`), and `index/suffixarray` to $O(n)$ SA-IS; lands MIR rounds R18–R31 (`opt_byte_gather`, `QF_BV` `opt_jump_thread`, cold `>>> (err)` out-of-lining, `TKIND_SWITCH` `opt_ra_split`), backend phases 20–31, PE heapsort, ELF open-addressing symbol table, page-aligned Mach-O BSS / static-PIE `PT_LOAD`, and XuOS v0.50–v0.57 + NIST/RFC crypto; and resolves `.s1cell` single-element slice escape (`R16`), callee-saved affine rematerialization (`R17`), unroll-and-jam loop-header IV remap + dominance soundness (`R18`), native `wasm32` `MI_SELECT` (`0.18.3`) and `MI_NOP` CFG-folding codegen (`0.18.5`), and Windows `Poller` WSAPoll wake handling.

- **`${name}` interpolation, borrow precision, concurrency, comptime, fast dev & runtime slot isolation (`0.18.0` / `0.18.1` / `0.18.2`)**: Strings use `${identifier}` interpolation while preserving bare `$` literally (`\$` escapes); 64-ary path-sensitive disjoint struct field borrows, `Opt#&T` ref enums, and loop fixed-point borrow analysis expand safe patterns without annotations; `--fast` / `XU_FAST_DEV=1` delivers single-pass linear regalloc dev builds; `split_mut` (`[$]T`), `xu.scope { ... }`, `sync.Shared#T` (`#sync`), slice drop reuse (`opt_drop_reuse`), comptime `if const`/`for const`/`@fields(T)`, `@acquire`/`@release` FFI contracts, offline Z3 MIR verification (`scripts/tools/mir_smt_verify.py`), jump-table & `f64x2` / 4x32 SIMD passes (`0.17.2`), `audio/stream` (`0.17.2`), `block_dom`/`licm_dom` entry-block dominance soundness (`0.18.1`), and `G_MEDIUM_BYTES` slot `166` isolation from `G_FFI_CACHE = 13` (`0.18.2`) ship together.

- **Dense IR, Priority Regalloc, Auto-Vectorization & MIR Phases 1–8 (`0.17.1`)**: `CodeBuffer`/`mc`/`obj`/driver builders use dense `[]u8` (`72B` `MInstr`) with adaptive parallel codegen (`-j <= 4`) and 2-register error-union returns (`opt_err_reg2`); priority-driven greedy regalloc preserves ARM64 indexed load/store fusion; ARM64 NEON `fmla.2d`/`VF=4`/`VF=8` auto-vectorization and critical-path FMA scheduling pair with MIR Phases 1–8 (unroll-and-jam, guarded inner-loop unrolling, binary-heap/lookahead BCE, `divc` magic multiplication, interprocedural `[]u8` narrowing, and slice-base clone elision); runtime/stdlib add `O(1)` `size_class_of`, `#container/arena`, `#container/soa` (compile-time field reflection), zero-alloc `#strings` views/SWAR ops, vectorized `#simd`, and ESP32-P4 target support.

- **Layered DAG compiler & parallel codegen**: The compiler enforces explicit DAG module layers and adds parallel per-function codegen via `xu build -j N` or `XU_JOBS=N`.
- **Linear contracts, static aspects, recurrence folding, and JSON specialization (P0–P3)**: `@obligation` enforces explicit consumption across all branches (`XU024`); `@tap(enter, exit)` emits zero-overhead static entry/exit hooks; guarded recurrence folding optimizes integer recurrences; `encoding/json` uses layout-specialized marshaling; on-demand vec/atomic/symtab stub pruning pairs with an 8-backend target constraint matrix.
- **Diagnostics & introspection**: `xu check --diag-format=json` emits registered diagnostic codes (`XU001`–`XU099` errors, `XUW01`–`XUW99` warnings); bottom-up call-graph purity and top-down single-thread concurrency analysis inform checks and `xu introspect` (`--hover`, `--def`, `--complete`, resident `--jsonl`), powering `xu-lsp 0.2.0`.
- **Safety, debugging, and XuOS targets**: `XU_DEBUG_FREE=1|reuse` tests freed-memory poison and immediate slab reuse hazards; module `@prototype` blocks release builds unless `--debug-build` is set; `--target=xuos-x64` and `xuos-arm64` emit SHA-256-verified `.xex` executables.
- **Codegen & `#net/http` performance**: ARM64 and x64 allocate `f32` values directly in FP registers; `net/http.ServeMux` precompiles routes into a segment prefix decision tree.

## Standard library and integrations

The API catalog at https://xulang.org/api/ is generated from the selected released SDK. It covers formatting, errors, collections, text and encodings, files and processes, networking, cryptography, SQL, and the `ui`, `ui/draw`, `ui/layout`, `ui/widgets`, and `ui/webview` packages. Consult each package's documented target limits.

### Standard library package directory

- `#fmt`: Formatted I/O, string formatting, `println`, `sprint`
- `#strings`: UTF-8 string manipulation, splitting, trimming, and searching
- `#bytes`: Byte buffer operations, slice manipulations, and dynamic buffers
- `#strconv`: String conversion to int, float, bool, and numeric formatting
- `#unicode`: Unicode UTF-8 and UTF-16 character classifications and conversions
- `#regexp`: Regular expressions parsing and pattern matching
- `#net`: TCP, UDP, raw IP socket networking, `listen_on`, `dial`, `listen_packet`
- `#net/http`: High-concurrency multi-worker HTTP server and client, HTTP/2 HPACK decoding
- `#io`: Stream primitives, Reader/Writer interfaces, and filesystem abstractions
- `#os`: System calls, process spawning, signals, environment variables
- `#sync`: Mutex, WaitGroup, Once, atomic primitives, and immutable atomic reference-counted handles (`sync.Shared#T`)
- `#sync/pool`: M:N scheduler concurrency (`set_max_procs`, `max_procs`, `new_thread_pool`)
- `#tensor`: Low-precision scalar types, strided `TensorView`, GGML blocks, and 47 pure-Xu AI primitives
- `#core/*`: Freestanding kernel, driver & UEFI substrate (`arch`, `sync`, `task`, `virtio`, `uefi`, `acpi`, `pci`, `fdt`, `elf`, `mmio`, `mem`, `alloc`, `mmu`, `backtrace`, `net`, `disk`, `crc`, `uart`, `ahci`, `nvme`, `rtc`, `xhci`)
- `#simd`, `#bytes/span`, `#bytes/aligned`, `#ffi/dl`, `#os/mmap`, `#gpu/video`: NEON/SSE2 vectors, zero-copy spans, aligned bytes, dynamic loading, memory mapping, and video/headless GPU pipelines
- `#time`: Wall-clock time, monotonic duration, timers, tickers, and sleep
- `#runtime`: Compiler runtime statistics, allocator inspection, coroutine scheduling
- `#database/sql`: SQL driver interfaces and connection pooling
- `#crypto/sm4`, `#crypto/sm2`, `#crypto/sm3`, `#crypto/sm9`, `#crypto/zuc`: ShangMi national standard algorithms
- `#crypto/aes`, `#crypto/rsa`, `#crypto/sha256`, `#crypto/tls`: International cryptographic algorithms and TLS
- `#ui`, `#ui/widgets`, `#ui/draw`, `#ui/layout`, `#ui/webview`: Declarative retained-mode UI and GPU canvas

### Networking patterns (TCP / UDP)

```xu
@main
#net

fn run_tcp_server() {
    ln := net.listen_on("tcp", "127.0.0.1:8080") >>> (err) { << }
    c := ln.accept() >>> (err) { << }
    buf := c.read(4096) >>> (err) { << }
    c.write(&buf) >>> (err) { << }
}
```

Official service integrations live in the independent https://github.com/xulang-org/packages repository. The website documents the SDK's pinned package snapshot, which can differ from that repository's current branch. Read the relevant API and example before assuming a protocol feature or native target is supported.
