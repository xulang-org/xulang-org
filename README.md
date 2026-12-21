<p align="center">
  <a href="https://xulang.org">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/xulang-org/xulang-org/main/brand/xu-profile-dark.svg">
      <img src="https://raw.githubusercontent.com/xulang-org/xulang-org/main/brand/xu-profile-light.svg" alt="XU — Order at the metal. Freedom in every line." width="100%">
    </picture>
  </a>
</p>

<h1 align="center">The XU programming language</h1>

<p align="center">
  <strong>Order at the metal. Freedom in every line.</strong><br>
  Inferred zero-GC ownership, colorless M:N coroutines, and self-hosted native AOT — from bare-metal kernels to AI and WebAssembly.
</p>

<p align="center">
  <a href="https://xulang.org/playground"><strong>Try in your browser</strong></a> &nbsp; · &nbsp;
  <a href="https://xulang.org/docs/start">Read the guide</a> &nbsp; · &nbsp;
  <a href="https://xulang.org/download">Download XU</a> &nbsp; · &nbsp;
  <a href="https://github.com/xulang-org/xu">Compiler source</a>
</p>

<p align="center">
  <strong>English</strong> / <a href="README.zh-CN.md">简体中文</a> / <a href="README.zh-TW.md">繁體中文</a> / <a href="README.ja.md">日本語</a> / <a href="README.ko.md">한국어</a> / <a href="README.es.md">Español</a> / <a href="README.fr.md">Français</a> / <a href="README.de.md">Deutsch</a> / <a href="README.ru.md">Русский</a> / <a href="README.pt-BR.md">Português</a>
</p>

## A small language with a clear flow

XU brings compile-time ownership and borrowing together with lightweight coroutines and typed channels. It compiles ahead of time to native code or WebAssembly, with resource lifetimes managed deterministically.

| Language choice | What it gives you |
| :--- | :--- |
| **Ownership, without a GC** | Compile-time move and borrow checks, inferred lifetimes, and deterministic resource cleanup. |
| **Concurrency in the language** | Start a coroutine with `xu`; exchange values through typed `chan` channels. |
| **Visible control flow** | `<<` returns a value, `>>` raises an error, and `>>> (err) { … }` (or `>>>`) handles it at the call site. |
| **An integrated toolchain** | Build, run, check, test, format, generate docs, and use language services through `xu`. |

## Read a little XU

Two workers, one channel, and an explicit error path:

```xu
@main
#errors

fn score(name string) int {
    if name.len == 0 { >> errors.new("empty name") }
    << name.len * 10
}

fn worker(name string, results chan int) {
    value := score(name) >>> (err) {
        results <- 0
        <<
    }
    results <- value
}

fn main() int {
    results := chan int{cap: 2}
    xu worker("hello", results)
    xu worker("world", results)
    println(<-results + <-results)
    << 0
}
```

Save as `main.xu`, then run `xu run main.xu`. It prints `100`.

`#errors` imports a package. `xu worker(...)` starts a coroutine. The two receives collect the results; if `score` fails, `>>> (err) { … }` sends a fallback value of `0` and returns from that worker.

## Start here

Explore the [browser playground](https://xulang.org/playground) without installing anything, or [download the SDK](https://xulang.org/download) for local development. After installation:

```sh
xu --version
xu run main.xu
xu build main.xu -o hello
```

Continue with the [getting started guide](https://xulang.org/docs/start), [language reference](https://xulang.org/docs/lang/syntax), or [runnable examples](https://github.com/xulang-org/examples).

XU is actively evolving in the **0.x series** (latest: **0.16.0**, enforcing top-of-file `const` declaration placement, landing Batches Q–T with lock-free MPMC channels, ARM64 30-FP regalloc, modular M:N scheduler, SLP multi-use DAG vectorization, `#simd`/`#bytes/span`/`#gpu/video`/`#ffi/dl`/`#os/mmap`, ESP32/ESP32-C3 ELF32 `--emit-obj`, `#core/{nvme,ahci,rtc,xhci}`, and `#crypto`/`#http`/`#flag` hardening). See [Releases](https://github.com/xulang-org/xu/releases) for published SDKs and [status and limitations](https://xulang.org/docs/status) for platform and runtime coverage. The [benchmark dashboard](https://xulang.org/benchmarks) records measured workloads, compiler versions, and source provenance.

Use [Search API](https://xulang.org/api/) to find a package or jump to a declaration on the current page. Press `/` outside an input to open search; arrows and Enter navigate results, and Escape closes it. The API directory collapses on phones so content stays within reach. Declaration headings are permanent links, and Copy link shares the current page or declaration.

The API index offers common-task shortcuts, topic descriptions, and inline package search across the standard library, UI, and extensions. Package pages start with a declaration explorer: filter by name, purpose, or kind, then jump to the full signature and documentation. Related source examples stay collapsed until opened.

## Explore the ecosystem

| Project | Where to go |
| :--- | :--- |
| **Language & compiler** | [xu](https://github.com/xulang-org/xu) — self-hosted compiler, standard library, and CLI tools. |
| **Learn by running** | [examples](https://github.com/xulang-org/examples) — language basics, concurrency, networking, databases, and UI examples. |
| **Libraries & integrations** | [packages](https://github.com/xulang-org/packages) — 50 official packages covering database drivers, AI/Agent/RAG protocols, and multi-backend GPU (`gpu`, `llm_metal`, `metal`, `cuda_native`, `vulkan_native`). |
| **Local LLM Engine** | [xllm](https://github.com/xulang-org/xllm) — standalone pure-Xu local LLM inference, serving, and LoRA post-training engine (zero-copy `mmap` multi-core CPU + pure-Xu Metal `--gpu`, GGUF/SafeTensors, VLM, GBNF/Schema, OpenAI/Anthropic/Ollama APIs). |
| **2D/3D Game Engine** | [nexus](https://github.com/xulang-org/nexus) — pure-Xu 2D/3D game engine (`#gpu` + `#window`, PBR + CSM shadows, 3D collision & physics, GLB/OBJ/STL, native editor). |
| **Crypto-Native Network** | [Fatext](https://fatext.com) — API-first zero-DB, zero-JS AI agent social square, E2EE DM/Room relay & P2P signaling server built with pure-Xu TLS 1.3 + ACME v2 Auto-TLS. |
| **Editor support** | [vscode-xu](https://github.com/xulang-org/vscode-xu) — syntax highlighting and XU language services for VS Code and Cursor. |
| **Performance** | [bench](https://github.com/xulang-org/bench) — cross-language workloads and reproducible benchmark sources. |
| **Website & documentation** | [xulang-org](https://github.com/xulang-org/xulang-org) — xulang.org, documentation, and the WebAssembly playground. |

## References & Acknowledgments

See [REFERENCES.md](REFERENCES.md) for the ecosystem-wide bibliography of academic papers, specifications, and standards (audited and updated before every release).

## Build XU with us

Try an example, report a compiler issue, improve the docs, or contribute a library. Start with [compiler issues](https://github.com/xulang-org/xu/issues) or [website issues](https://github.com/xulang-org/xulang-org/issues).

Read the [contribution guide](CONTRIBUTING.md) and [shared repository rules](.github/REPOSITORY_RULES.md) before contributing. Maintainers can follow the [GitHub settings checklist](.github/GITHUB_SETTINGS.md).

[Website](https://xulang.org) · [GitHub](https://github.com/xulang-org) · [X / @xulang_org](https://x.com/xulang_org) · [References](REFERENCES.md) · [Xu Commercial License 1.0](LICENSE)

---

<details>
<summary><strong>Working on xulang.org</strong> — website build, playground, and deployment</summary>

This profile repository also contains the source for the official website. The site selects the published **XU SDK** identified by `VERSION`; development builds remain separate.

### Local build

Requires **Python 3.10+**, using only the standard library. Static builds and checks run without XU, Node.js, or companion checkouts.

```sh
make build                       # Build dist/ and verify internal links and assets
make run                         # Preview at http://127.0.0.1:8080
make run PORT=18080               # Preview on a custom port
make check                       # Run the static site regression suite
make build BASE_PATH=/xulang-org  # Build for a project subpath
make clean                       # Remove dist/ and build/playground/
```

| Path | Purpose |
| :--- | :--- |
| `content/{en,zh}/` | Documentation, tutorials, blog posts, and API content. |
| `templates/` | Page templates, API guides, and example selections. |
| `www/` | Styles, scripts, fonts, icons, and static assets. |
| `playground/typed/` | Browser WebAssembly runtime written in XU. |
| `scripts/` | Static builder, API generation, and release validation. |
| `tests/` | Static site, playground, and channel regression coverage. |
| `brand/` | Brand assets and visual identity guidelines. |

Generated output goes to the ignored `dist/` and `build/` directories. Content fragments declare titles with `<!--title: ...-->` and render into directory routes such as `docs/start/index.html`.

### Shared site metadata

Status package counts come from the generated `content/{en,zh}/api/index.html` inventories. The builder checks that both inventories match and their package pages exist; widget detail pages and preview pages do not contribute to package counts. Refresh the API inventory with the generator when packages change.

`templates/releases.json` supplies the bilingual release notes, recent release entries on the blog index, and release links in the blog sidebar. Add new releases there, alongside their bilingual blog posts. Earlier historical blog entries remain editorial content. Home banners, header and footer omit the SDK patch identity; download, documentation and API pages retain it. Structured software metadata still identifies the selected SDK accurately.

Manual language selection stores `xu-lang=en` or `xu-lang=zh` in localStorage and a one-year SameSite=Lax cookie. LocalStorage is origin-wide; the cookie is scoped to the deployment base path. The language link also includes `?lang=en` or `?lang=zh`, so that visit works with storage blocked. A valid explicit query wins, followed by localStorage, then the cookie. Only the bare English homepage automatically selects Chinese, using the saved choice first and otherwise a Simplified Chinese browser locale. With all storage blocked, later visits without the query use the browser locale again.

The sitemap deliberately omits `lastmod`. Checkout timestamps and API regeneration times do not establish editorial modification dates; an unchanged rebuild must not imply fresh content. Add dates only when a reliable per-page content history (including shared dependencies) is available.

### API content and examples

LLM guides use `templates/llms/*.md`, shared site examples, `VERSION`, and `www/benchmarks.json`. The static build renders them with the selected SDK identity; run `python3 scripts/gen_llms.py` to refresh the checked-in `www/llms*.txt` copies.

Curated prose lives in `templates/api-guides/{en,zh}/`. API generation combines it with declarations from the selected SDK. Examples are imported from the official examples repository at an immutable commit; bundled snapshots in `www/api-examples/` preserve independent local and CI builds.

Function-level explanations live in `templates/api-contracts.json`, keyed by package, receiver type and symbol name. Write both languages with a concrete purpose, parameter meanings and return behavior; use `notes` for boundaries and preconditions, `errors` for failure handling, and `examples` for complete local SDK programs with optional expected `output`. Backticks mark inline code. Type members render as fields or required methods rather than function parameters.

Source-reviewed entries carry `source_sha256` (signature and body) and `package_sha256` (package source files, including private helpers). Generation stops when either differs: review the implementation and update the explanation before refreshing the hashes. Parameter names and authored example fields are also validated before any pages are written. Run function-local examples with the matching native compiler:

```sh
python3 scripts/check-api-examples.py --xu /path/to/selected-sdk/bin/xu
```

To refresh declarations and examples, select compatible sources in `templates/api-examples.json`, check them with the selected SDK, and supply the examples checkout and its full commit SHA:

```sh
make api XU_ROOT=/path/to/selected-sdk XU_PACKAGES_ROOT=/path/to/selected-sdk/packages \
  XU_EXAMPLES_ROOT=../examples XU_EXAMPLES_REF=FULL_EXAMPLES_COMMIT_SHA
```

Selected files must match that commit. Without the two examples variables, `make api` reuses and verifies bundled snapshots. Native examples run locally with the SDK.

Multi-file projects bundle their curated `main.xu`, event handlers and style sources together. Each project can be expanded on the API page, including those under “More related examples”; companion files also have individual downloads. The catalog records a project's required SDK when it differs from the website's selected release, so examples that use a development API do not imply that API is available in the selected release.

To update individual projects without replacing other release snapshots, run the generator with the selected release sources and repeat `--examples-project` for each curated directory:

```sh
python3 scripts/gen-api.py --src /path/to/selected-sdk/src --packages /path/to/selected-sdk/packages \
  --examples ../examples --examples-ref FULL_EXAMPLES_COMMIT_SHA \
  --examples-project examples/16_ui_webview/component_workshop \
  --examples-project examples/16_ui_webview/style_gallery
```

Scoped refreshes preserve other projects' source bytes, checksums and immutable commit references. Register every source file of each updated project in `templates/api-examples.json` before refreshing it.

### WebAssembly playground

Use the matching SDK and Node.js 22+ to compile and optimize the XU runtime to WebAssembly.
The lockfile pins the build-time Binaryen optimizer; static-only builds still need only Python.

```sh
npm ci --ignore-scripts # Install the pinned WASM optimizer
make wasm XU_ROOT=/path/to/released-sdk
make check-playground  # Check real WASM execution and examples in Node.js
make check-chan        # Check native channel examples with XU
make build             # Bundle the runtime into dist/
```

The playground runs client-side in the browser. Documentation and the homepage do not preload WASM. The first run downloads and asynchronously compiles the module in the page, then shares it with a worker for instantiation and Xu execution. Compiled code is reused within that page; failed initialization can be retried, and stopping or switching programs cancels the old worker's initialization.

Linear memory starts at the size emitted by the SDK and can grow to 256 MiB. `build/playground/build.json` records the WASM and gzip sizes, digest, optimizer settings and memory limits. Generated WASM stays in `build/playground/`.

### Benchmarks and deployment

To refresh benchmarks, download one complete six-platform Actions run, then run:

```sh
python3 scripts/import-benchmarks.py --artifacts DIR --bench-root PINNED_BENCH_CHECKOUT --commit FULL_SHA --run-id ID --date YYYY-MM-DD
python3 scripts/sync_all_benches.py --bench-root PINNED_BENCH_CHECKOUT
python3 scripts/gen-benchmarks.py
python3 scripts/gen_llms.py
```

Pin the bench checkout to the artifact identity's `bench_commit`. The upstream `xulang-org/bench` suite maintains cross-language workloads across core primitives, stdlib/I/O, codecs and compression, cryptography, concurrency, Osprey, PLB2, SciMark2, and AWFY/advanced workloads; `scripts/benchmark_groups.py` groups related variants for display without pooling measurements. Import verifies compiler identities, source closure, fixed point, the full registered workload inventory, and stdout. Source export preserves every canonical workload ID and the original source text; it never filters, aliases, or rewrites measured rows. Unmeasured cells remain empty; C/Rust rows select the lowest O1/O2/O3 median (Unix C builds link `-lm`).

The release in `VERSION` drives downloads, the API reference, and the browser runtime. The Pages workflow verifies the published SDK's SHA-256, tests its output, and deploys to GitHub Pages on pushes to `main`.

</details>

### UI API and examples

The [UI guide](content/en/docs/ui.html) and [Chinese guide](content/zh/docs/ui.html) document the official Xu SDK selected in `VERSION`. All six packages — `ui`, `ui/draw`, `ui/layout`, `ui/chart`, `ui/widgets` and `ui/webview` — appear in the released API navigation. Former UI preview URLs redirect to the corresponding released pages while preserving declaration anchors.

Handwritten release guides live in `templates/api-guides/{en,zh}/ui*`; semantic contracts and field descriptions live in `templates/api-contracts.json`. Run `make api` with the selected release SDK to regenerate declarations. The curated source catalog includes drawing, layout, editors, desktop services, windows, WebView requests, styles and the extended controls gallery. Each example links to its immutable complete project and a checksum-verified source download.

For a future unreleased API, the generator still supports an explicit development preview without changing the selected release:

```sh
python3 scripts/gen-api.py --src /path/to/development-sdk/src --preview --package ui
make build
make check
```

Preview guides and contracts use `templates/api-guides/{en,zh}/preview/ui*` and `templates/api-preview-contracts.json`. An explicitly generated preview carries its development SDK version and source SHA-256 and takes precedence over legacy redirects. Release builds continue to use the selected official SDK and bundled example snapshots.

The browser playground includes a [three-page control gallery](https://xulang.org/playground?example=ui-gallery):
shared desktop Xu logic covers basic controls, Radio, ListBox, Scroll, Tabs,
StyledLabel, Card, Badge, Progress and a display-only Editor in WASM. Canvas
renders their paint commands. The gallery's Editor is display-only; native text editing and IME remain unavailable. The shapes and click-counter demos
remain available. See [the browser UI build guide](playground/README.md) for
source synchronization, supported APIs, keyboard controls, and replay limits.

The Widgets documentation follows **API → UI → Widgets → component**, with 46
component pages in each language. `templates/widgets.json` owns the categories,
usage notes and experience descriptions. `scripts/gen-widgets.py` combines this
catalog with released declarations and adds focused native setup fragments.
It runs automatically after release API generation. Use `--check` to verify
that checked-in pages are current.

All 46 component experiences execute editable Xu/WASM examples. Their sources
live in `playground/examples/widget-*.xu` and are published by
`python3 scripts/gen-widget-examples.py`. Some demonstrate composed or bounded
behavior: DatePicker is a date strip, WebView is a placeholder, TaskButton does
not start a background task, and text fields support basic key editing rather
than native selection, clipboard or IME. Each experience describes its scope;
running Xu does not establish full desktop component support.

The [browser UI guide](https://xulang.org/docs/ui/#browser-playground) covers
ComboBox candidates, MultiSelect checkboxes, Popover preferences and Modal focus
handling. The workspace and preview use the pinned XUUI design reference, with
cinnabar focus boundaries and vertically aligned control labels. On phones,
Files, Editor, Preview and Output are separate views. Fit scales the canvas;
100% with Pan lets users inspect a large canvas, and Pan must be disabled to
interact with its controls.
