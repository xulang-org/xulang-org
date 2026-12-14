#!/usr/bin/env python3
"""Build the official website using Python's standard library only."""

from __future__ import annotations

import argparse
import json
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import math
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit

from site_layout import DOC_GROUPS, api_pages, api_sections, render, shared_content, widget_catalog
from gen_llms import render_corpora
from sync_all_benches import validate_dataset
from benchmark_groups import platform_groups
from benchmark_fairness import compute_scope_metrics, dataset_fairness_version

ROOT = Path(__file__).resolve().parents[1]
RELEASES_URL = 'https://github.com/xulang-org/xu/releases'
URL_ATTR = re.compile(r'''(\s(?:href|src|action|poster)\s*=\s*)(["'])(.*?)\2''', re.IGNORECASE | re.DOTALL)
TITLE = re.compile(r'\A<!--title:\s*(.*?)-->\s*', re.DOTALL)


def write_redirect(output: Path, route: str, destination: str, lang: str) -> None:
    target = output / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    href = escape(destination, quote=True)
    label = 'Continue to the official page' if lang == 'en' else '前往正式页面'
    target.write_text(
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f'<meta http-equiv="refresh" content="0;url={href}">'
        f'<link rel="canonical" href="{href}">'
        '<meta name="robots" content="noindex"><title>Page moved · Xu</title>'
        f'<script>location.replace({json.dumps(destination)} + location.search + location.hash);</script>'
        f'</head><body><a href="{href}">{label}</a></body></html>', encoding='utf-8')


def playground_options(root: Path, body: str, lang: str) -> str:
    if 'id="xu-play-ex"' not in body:
        return body
    catalog = json.loads((root / 'www/xu-play-examples.json').read_text(encoding='utf-8'))
    examples = catalog['projects']
    groups = catalog['groups']
    group_ids = {group['id'] for group in groups}
    for key, example in examples.items():
        files = example['files']
        if example['group'] not in group_ids or example['entry'] != 'main.xu' or 'main.xu' not in files:
            raise ValueError(f'Invalid playground project: {key}')
        for path, source in files.items():
            if (not re.fullmatch(r'[A-Za-z0-9_./-]{1,160}', path)
                    or any(part in ('', '.', '..') for part in path.split('/'))
                    or not isinstance(source, str)):
                raise ValueError(f'Invalid playground project file: {key}/{path}')
    options = []
    for group in groups:
        group_label = group['title'].get(lang, group['title'].get('en', ''))
        options.append('<optgroup label="' + escape(group_label) + '">')
        for key, example in examples.items():
            if example['group'] == group['id']:
                selected = ' selected' if key == 'hello' else ''
                ex_title = example["title"].get(lang, example["title"].get('en', ''))
                options.append(f'<option value="{escape(key)}"{selected}>{escape(ex_title)}</option>')
        options.append('</optgroup>')
    return re.sub(r'(<select\b[^>]*\bid="xu-play-ex"[^>]*>).*?(</select>)',
                  lambda match: match[1] + ''.join(options) + match[2], body, flags=re.DOTALL)


def normalize_base(value: str) -> str:
    if value in ('', '/'):
        return ''
    if not re.fullmatch(r'/?[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*/?', value):
        raise ValueError('base path must be a URL path such as /xulang-org')
    return '/' + value.strip('/')


def content_route(relative: Path, lang: str) -> str:
    name = relative.with_suffix('').as_posix()
    if name == 'home':
        name = ''
    elif name.endswith('/index'):
        name = name[:-6]
    prefix = '' if lang == 'en' else f'/{lang}'
    return prefix + ('/' + name if name else '') or '/'


class RewriteHTML(HTMLParser):
    """Rewrite real URL attributes without altering examples or inline scripts."""

    def __init__(self, base: str, routes: set[str], playground: bool, asset_key: str = "", content_lang: str = "", mascot_wasm: bool = False):
        super().__init__(convert_charrefs=False)
        self.base, self.routes, self.playground = base, routes, playground
        self.asset_key = asset_key
        self.content_lang = content_lang
        self.mascot_wasm = mascot_wasm
        self.parts: list[str] = []

    def rewrite_url(self, raw: str, localized: bool = True) -> str:
        value = unescape(raw)
        if not value.startswith('/') or value.startswith('//'):
            return raw
        url = urlsplit(value)
        if url.path.startswith('/releases/'):
            return RELEASES_URL
        path = url.path
        # Older English fragments use /en; Chinese fragments use bare routes.
        # Keep shared assets at the root, and respect explicit hreflang links.
        if path == '/en' or path.startswith('/en/'):
            path = path[3:] or '/'
        elif localized and self.content_lang and self.content_lang != 'en':
            localized_path = f'/{self.content_lang}' + path.rstrip('/')
            if localized_path in self.routes:
                path = localized_path
        if path.rstrip('/') in self.routes or path == '/':
            path = path.rstrip('/') + '/'
        result = self.base + path
        if url.query:
            result += '?' + url.query
        if url.fragment:
            result += '#' + url.fragment
        return escape(result, quote=True)

    def start_tag(self, tag: str, attrs, closed: bool = False) -> None:
        raw = self.get_starttag_text()
        localized = not any(name == 'hreflang' for name, _ in attrs)
        raw = URL_ATTR.sub(lambda m: m[1] + m[2] + self.rewrite_url(m[3], localized) + m[2], raw)
        if tag == 'link' and re.search(r'''href\s*=\s*["'][^"']*/xu-play\.wasm["']''', raw):
            if not self.playground:
                return
            if self.asset_key:
                raw = raw.replace("xu-play.wasm", "xu-play.wasm?v=" + self.asset_key)
        if tag == 'script' and re.search(r'''src\s*=\s*["'][^"']*/xu-play-webgl\.js["']''', raw) and self.asset_key:
            raw = raw.replace("xu-play-webgl.js", "xu-play-webgl.js?v=" + self.asset_key)
        if tag == 'script' and re.search(r'''src\s*=\s*["'][^"']*/xu-play-canvas\.js["']''', raw) and self.asset_key:
            raw = raw.replace("xu-play-canvas.js", "xu-play-canvas.js?v=" + self.asset_key)
        if tag == 'script' and re.search(r'''src\s*=\s*["'][^"']*/xu-play\.js["']''', raw):
            if self.asset_key:
                raw = raw.replace("xu-play.js", "xu-play.js?v=" + self.asset_key)
            end = '/>' if closed else '>'
            raw = raw[:-len(end)] + f' data-wasm-available="{str(self.playground).lower()}"' + end
        if tag == 'script' and re.search(r'''src\s*=\s*["'][^"']*/xu-mascot-3d\.js["']''', raw):
            if self.asset_key:
                raw = raw.replace("xu-mascot-3d.js", "xu-mascot-3d.js?v=" + self.asset_key)
            end = '/>' if closed else '>'
            wasm_attr = (
                f' data-mascot-wasm-src="{escape(self.base + "/xu-mascot-3d.wasm" + ("?v=" + self.asset_key if self.asset_key else ""), quote=True)}"'
                if self.mascot_wasm else ''
            )
            glb_attr = f' data-mascot-glb-src="{escape(self.base + "/models/xu_panda_totem_cradle_hug_v9.glb", quote=True)}"'
            glb_run_attr = f' data-mascot-glb-run-src="{escape(self.base + "/models/xu_panda_cub_run_v8.glb", quote=True)}"'
            raw = raw[:-len(end)] + f' data-mascot-wasm-available="{str(self.mascot_wasm).lower()}"' + wasm_attr + glb_attr + glb_run_attr + end
        if self.asset_key and tag in ('script', 'link'):
            for asset in ('site.css', 'theme.js', 'xu-play-workspace.js', 'xu-play-library.js', 'xu-play-preview.js', 'playground.css',
                          'widget-experience.js', 'widgets.css', 'playground-design.css'):
                raw = re.sub(r'(/' + re.escape(asset) + r')(["\'])',
                             lambda m: m[1] + '?v=' + self.asset_key + m[2], raw)
        self.parts.append(raw)

    def handle_starttag(self, tag, attrs):
        self.start_tag(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self.start_tag(tag, attrs, True)

    def handle_endtag(self, tag):
        self.parts.append(f'</{tag}>')

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')

    def handle_comment(self, data):
        self.parts.append('<!--' + data + '-->')

    def handle_decl(self, decl):
        self.parts.append('<!' + decl + '>')


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for name, value in attrs if name in ('href', 'src', 'poster') and value)


def check_links(output: Path, base: str) -> None:
    errors = []
    for page in sorted(output.rglob('*.html')):
        parser = LocalLinks()
        parser.feed(page.read_text(encoding='utf-8'))
        for value in parser.links:
            url = urlsplit(value)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            if path.startswith('/'):
                if base and not path.startswith(base + '/'):
                    errors.append(f'{page.relative_to(output)}: URL escapes base path: {value}')
                    continue
                target = output / path[len(base):].lstrip('/')
            else:
                target = page.parent / path
            if target.is_dir():
                target = target / 'index.html'
            if not target.is_file() or not target.resolve().is_relative_to(output.resolve()):
                errors.append(f'{page.relative_to(output)}: missing {value}')
    if errors:
        raise ValueError('Broken local links:\n' + '\n'.join(sorted(set(errors))))


def playground_asset_key(root: Path, wasm: Path) -> str:
    digest = hashlib.sha256()
    for name in ('site.css', 'theme.js', 'xu-play.js', 'xu-play-webgl.js', 'xu-play-canvas.js', 'xu-play-workspace.js', 'xu-play-library.js', 'xu-play-preview.js', 'playground.css', 'widget-experience.js', 'widgets.css', 'playground-design.css', 'widgets.json', 'xu-play-worker.js', 'xu-play-runtime.mjs', 'xu-play-examples.json', 'xu-play.wasm'):
        asset = wasm if name == 'xu-play.wasm' else root / 'www' / name
        if asset.exists():
            digest.update(name.encode())
            digest.update(asset.read_bytes())
    return digest.hexdigest()[:16]


def _platform_proof_metrics(platform: dict, fallback_date: str, fairness_version: int = 1) -> dict:
    """Compute core single-threaded geometric mean speedups, startup metrics, and binary size ranges for one platform."""
    benches = platform.get('benches')
    if not isinstance(benches, list):
        raise ValueError('Benchmark platform is missing benches list')

    core_scope = compute_scope_metrics(benches, 'core', fairness_version=fairness_version)
    all_scope = compute_scope_metrics(benches, 'all', fairness_version=fairness_version)
    active_scope = core_scope if core_scope['count'] > 0 and any(
        core_scope['peers'][p]['geo'] is not None for p in ('c', 'rust', 'go', 'swift', 'zig')
    ) else all_scope

    geos: dict[str, float] = {}
    peer_stats: dict[str, dict] = {}
    all_speed: dict[str, dict] = {}
    for peer in ('c', 'rust', 'go', 'swift', 'zig'):
        c_stat = active_scope['peers'][peer]
        geo = c_stat['geo']
        if geo is not None:
            geos[peer] = geo
            peer_stats[peer] = {
                'ratio': geo,
                'label': f'{geo:.2f}×',
                'wins': c_stat['wins'],
                'compared': c_stat['compared'],
            }
        else:
            peer_stats[peer] = {'ratio': None, 'label': '—', 'wins': 0, 'compared': 0}

        a_stat = all_scope['peers'][peer]
        a_geo = a_stat['geo']
        all_speed[peer] = {
            'ratio': a_geo,
            'label': f'{a_geo:.2f}×' if a_geo is not None else '—',
            'wins': a_stat['wins'],
            'compared': a_stat['compared'],
        }

    if not geos:
        raise ValueError('Platform has no positive cross-language ratio comparisons')
    scale = max(1.0, *geos.values()) * 1.15
    for peer, stats in peer_stats.items():
        ratio = stats['ratio']
        stats['pct'] = round((ratio / scale * 100.0) if ratio is not None else 0.0, 1)

    startup = next((b for b in benches if isinstance(b, dict) and b.get('name') == 'startup'), None)
    if startup is None:
        raise ValueError('Missing startup benchmark')
    xu_bytes = startup.get('xu_bytes')
    xu_wall_ms = startup.get('xu_wall_ms')
    if (
        not isinstance(xu_bytes, (int, float)) or isinstance(xu_bytes, bool) or not math.isfinite(xu_bytes) or xu_bytes <= 0
        or not isinstance(xu_wall_ms, (int, float)) or isinstance(xu_wall_ms, bool) or not math.isfinite(xu_wall_ms) or xu_wall_ms <= 0
    ):
        raise ValueError('Invalid startup benchmark metrics')

    footprint_map = {
        'Xu': 'xu',
        'Clang -O3': 'c',
        'rustc -O3': 'rust',
        'Swift -O': 'swift',
        'Go build': 'go',
        'Zig -OReleaseFast': 'zig',
        'Zig -OReleaseSafe': 'zig',
    }
    raw_footprint = platform.get('footprint')
    if not isinstance(raw_footprint, list):
        raise ValueError('Missing footprint data')
    by_impl = {
        item.get('impl'): item.get('size')
        for item in raw_footprint
        if isinstance(item, dict)
    }
    parsed_sizes: dict[str, tuple[float, float]] = {}
    for impl, key in footprint_map.items():
        if key in parsed_sizes:
            continue
        size_str = by_impl.get(impl)
        if size_str is None:
            continue
        if not isinstance(size_str, str) or '–' not in size_str:
            raise ValueError(f'Missing or malformed footprint entry for {impl}')
        parts = [part.strip() for part in size_str.split('–')]
        if len(parts) != 2:
            raise ValueError(f'Malformed footprint range for {impl}: {size_str}')
        try:
            lo = float(parts[0])
            hi = float(parts[1])
        except ValueError as exc:
            raise ValueError(f'Non-numeric footprint range for {impl}: {size_str}') from exc
        if not (math.isfinite(lo) and math.isfinite(hi) and lo > 0 and hi >= lo):
            raise ValueError(f'Invalid footprint bounds for {impl}: {size_str}')
        parsed_sizes[key] = (lo, hi)

    max_hi = max(hi for _, hi in parsed_sizes.values())
    if max_hi <= 1:
        raise ValueError('Footprint max_hi must be greater than 1')
    log_max = math.log10(max_hi)
    size_stats: dict[str, dict] = {}
    for key in ('xu', 'c', 'rust', 'swift', 'go', 'zig'):
        if key in parsed_sizes:
            lo, hi = parsed_sizes[key]
            size_stats[key] = {
                'label': f'{lo:.0f}–{hi:.0f}',
                'pct': round(math.log10(hi) / log_max * 100.0, 1),
            }
        else:
            size_stats[key] = {'label': '—', 'pct': 0.0}

    total = len(benches)
    failed = int(platform.get('xu_failed_benches', 0) or 0)
    return {
        'platformName': str(platform['platform_name']),
        'date': str(platform.get('date') or fallback_date),
        'total': total,
        'coreCount': active_scope['count'],
        'passed': max(0, total - failed),
        'parityPct': round(100.0 / scale, 1),
        'speed': peer_stats,
        'allSpeed': all_speed,
        'size': size_stats,
        'startup': {
            'kib': f'{xu_bytes / 1024:.1f}',
            'ms': f'{xu_wall_ms:.1f}',
        },
    }


def home_benchmark_values(benchmark: dict) -> dict[str, str]:
    """Derive homepage proof-section metrics from the default benchmark platform."""
    default_platform = benchmark.get('default_platform')
    platforms = benchmark.get('platforms')
    if not isinstance(platforms, dict) or default_platform not in platforms:
        raise ValueError(f'Missing default benchmark platform: {default_platform}')
    fairness_version = dataset_fairness_version(benchmark)
    metrics = _platform_proof_metrics(
        platforms[default_platform],
        str(benchmark['metadata']['date']),
        fairness_version=fairness_version,
    )
    for peer in ('c', 'rust', 'go', 'swift'):
        if metrics['speed'][peer]['ratio'] is None:
            raise ValueError(f'Missing positive ratio_vs_{peer} values for {default_platform}')
    for key in ('xu', 'c', 'rust', 'swift', 'go'):
        if metrics['size'][key]['label'] == '—':
            raise ValueError(f'Missing footprint size entry for {key} on {default_platform}')

    values: dict[str, str] = {
        'bench_parity_pct': f"{metrics['parityPct']:.1f}",
        'bench_platform_name': metrics['platformName'],
        'bench_date': str(benchmark['metadata']['date']),
        'bench_core_count': str(metrics['coreCount']),
        'bench_startup_kib': metrics['startup']['kib'],
        'bench_startup_ms': metrics['startup']['ms'],
    }
    for peer, stats in metrics['speed'].items():
        values[f'bench_geo_{peer}'] = f"{stats['ratio']:.2f}" if stats['ratio'] is not None else '—'
        values[f'bench_geo_{peer}_pct'] = f"{stats['pct']:.1f}"
    for key, stats in metrics['size'].items():
        values[f'bench_size_{key}'] = stats['label']
        values[f'bench_size_{key}_pct'] = f"{stats['pct']:.1f}"
    has_zig = metrics['speed'].get('zig', {}).get('ratio') is not None
    values['bench_peers_en'] = 'C, Rust, Go, Swift and Zig' if has_zig else 'C, Rust, Go and Swift'
    values['bench_peers_zh'] = 'C、Rust、Go、Swift、Zig' if has_zig else 'C、Rust、Go、Swift'
    if has_zig:
        z_spd = metrics['speed']['zig']
        values['bench_zig_speed_row'] = (
            '        <div class="proof-row" data-peer="zig">\n'
            '          <span class="proof-label">vs Zig</span>\n'
            f'          <span class="proof-bar" style="--w:{z_spd["pct"]:.1f}%;--parity:{metrics["parityPct"]:.1f}%"><span class="proof-fill"></span></span>\n'
            f'          <strong class="proof-value">{z_spd["ratio"]:.2f}×</strong>\n'
            '        </div>\n'
        )
    else:
        values['bench_zig_speed_row'] = ''
    z_sz = metrics['size'].get('zig', {})
    if has_zig and z_sz.get('label') and z_sz['label'] != '—':
        values['bench_zig_size_row'] = (
            '        <div class="proof-row" data-peer="zig">\n'
            '          <span class="proof-label">Zig</span>\n'
            f'          <span class="proof-bar" style="--w:{z_sz["pct"]:.1f}%"><span class="proof-fill"></span></span>\n'
            f'          <strong class="proof-value">{z_sz["label"]}</strong>\n'
            '        </div>\n'
        )
    else:
        values['bench_zig_size_row'] = ''
    return values


def home_proof_payload(benchmark: dict) -> dict:
    """Build the interactive multi-platform dataset embedded in the homepage #proof section."""
    short_labels = {
        'macos-arm64': 'macOS ARM64',
        'linux-arm64': 'Linux ARM64',
        'windows-arm64': 'Win ARM64',
        'macos-x64': 'macOS x64',
        'linux-x64': 'Linux x64',
        'windows-x64': 'Win x64',
    }
    meta = benchmark['metadata']
    platforms = benchmark['platforms']
    ordered_ids = [pid for pid in short_labels if pid in platforms] + [
        pid for pid in platforms if pid not in short_labels
    ]
    fairness_version = dataset_fairness_version(benchmark)
    entries = []
    for pid in ordered_ids:
        metrics = _platform_proof_metrics(platforms[pid], str(meta['date']), fairness_version=fairness_version)
        entries.append({
            'id': pid,
            'shortLabel': short_labels.get(pid, pid),
            **metrics,
        })
    return {
        'defaultPlatform': benchmark.get('default_platform') or (ordered_ids[0] if ordered_ids else ''),
        'xuVersion': str(meta['xu_version']),
        'totalBenches': int(meta['total_benches']),
        'fairnessVersion': fairness_version,
        'platforms': entries,
    }


def build(root: Path, output: Path, base: str = '', require_playground: bool = False, xu_version: str | None = None) -> int:
    base = normalize_base(base)
    if output.is_symlink():
        raise ValueError('output must not be a symbolic link')
    root, output = root.resolve(), output.resolve()
    # Only the dedicated build directory may be replaced; never delete source.
    if output == root or root.is_relative_to(output) or (output.is_relative_to(root) and output != root / 'dist'):
        raise ValueError('output must be dist/ or a directory outside the source tree')
    if output.exists() and any(output.iterdir()) and not (output / '.xu-static-build').is_file():
        raise ValueError('refusing to replace a nonempty directory without a .xu-static-build marker')
    wasm = root / 'build/playground/xu-play.wasm'
    if require_playground and not wasm.is_file():
        raise ValueError('Xu playground WASM is required; run make wasm before publishing')
    if wasm.is_file() and wasm.read_bytes()[:8] != b'\x00asm\x01\x00\x00\x00':
        raise ValueError('invalid Xu playground WASM file')
    pages = {}
    langs = sorted([d.name for d in (root / 'content').iterdir() if d.is_dir() and not d.name.startswith('.')])
    for lang in langs:
        directory = root / 'content' / lang
        for source in sorted(directory.rglob('*.html')):
            route = content_route(source.relative_to(directory), lang)
            if route in pages:
                raise ValueError(f'duplicate route: {route}')
            pages[route] = source
    if '/' not in pages or '/zh' not in pages:
        raise ValueError('both Chinese and English home pages are required')
    match = re.search(r'^xu:\s*!ver\s+(\d+\.\d+\.\d+)\s*$', (root / 'xu.xun').read_text(encoding='utf-8'), re.MULTILINE)
    if not match:
        raise ValueError('missing Xu version in xu.xun')
    xu_version = xu_version or match[1]
    if not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', xu_version):
        raise ValueError('invalid Xu release version: only official releases (x.y.z) are supported')
    if wasm.is_file():
        record = wasm.parent / 'build.json'
        if not record.is_file():
            raise ValueError('WASM build version is missing; run make wasm')
        built = json.loads(record.read_text(encoding='utf-8'))
        if built.get('xu_version') != xu_version or built.get('dev_build'):
            raise ValueError(f'WASM version does not match the released Xu {xu_version} SDK')
        if built.get('target') != 'wasm32-wasi':
            raise ValueError('WASM target does not match the playground worker')
        if built.get('wasm_sha256') != hashlib.sha256(wasm.read_bytes()).hexdigest():
            raise ValueError('WASM build checksum does not match; run make wasm')
    for source in pages.values():
        if 'api' in source.relative_to(root / 'content').parts:
            text = source.read_text(encoding='utf-8')
            recorded = re.search(r'<!--xu-api-version:\s*(.*?)-->', text)
            relative = source.relative_to(root / 'content')
            if relative.parts[1:3] == ('api', 'preview'):
                if (not recorded or not re.fullmatch(r'\d+\.\d+\.\d+-(?:dev|rc)\.\d+', recorded[1].strip())
                        or '<!--xu-api-channel: preview-->' not in text
                        or not re.search(r'<!--xu-api-source-sha256: [0-9a-f]{64}-->', text)):
                    raise ValueError('preview API must identify its prerelease SDK and source digest')
                continue
            if not recorded or recorded[1].strip() != xu_version:
                raise ValueError(f'API version does not match Xu {xu_version}; regenerate API from the matching SDK')
    benchmark = json.loads((root / 'www/benchmarks.json').read_text(encoding='utf-8'))
    sources = json.loads((root / 'www/bench_sources.json').read_text(encoding='utf-8'))
    validate_dataset(benchmark, tuple(sources))
    measured = benchmark['metadata']['xu_version']
    if not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', measured):
        raise ValueError('Benchmark version must be an official release')
    if tuple(map(int, measured.split('.'))) > tuple(map(int, xu_version.split('.'))):
        raise ValueError(f'Benchmark version {measured} is newer than Xu {xu_version}')
    # Published measurements keep their actual compiler identity when the
    # SDK advances. Both visible measurement banners must match the data.
    bench_langs = [d.name for d in (root / 'content').iterdir() if (d / 'benchmarks.html').is_file()]
    for lang in sorted(bench_langs):
        source = root / 'content' / lang / 'benchmarks.html'
        labels = re.findall(r'(?:Measured|实测) Xu v(\d+\.\d+\.\d+)', source.read_text(encoding='utf-8'))
        if labels != [measured]:
            raise ValueError(f'Benchmark measurement label does not match {measured}: {lang}')
    asset_key = playground_asset_key(root, wasm)
    shared = shared_content(root)
    bench_values = home_benchmark_values(benchmark)
    proof_payload_json = json.dumps(home_proof_payload(benchmark), ensure_ascii=False).replace('</', '<\\/')
    for values in shared.values():
        values['benchmark_count'] = str(benchmark['metadata']['total_benches'])
        values['benchmark_group_count'] = str(len(platform_groups(benchmark['platforms'])))
        values.update(bench_values)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    (output / '.xu-static-build').touch()
    for source in sorted((root / 'www').rglob('*')):
        relative = source.relative_to(root / 'www')
        if not source.is_file() or 'releases' in relative.parts or source.name.startswith('.') or source.name in ('xu-play.wasm', 'xu-mascot-3d.wasm'):
            continue
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for name, source in render_corpora(root, xu_version).items():
        (output / name).write_text(source, encoding='utf-8')
    if wasm.is_file():
        shutil.copyfile(wasm, output / 'xu-play.wasm')
    mascot_wasm_src = root / 'build/mascot/xu-mascot-3d.wasm'
    if mascot_wasm_src.is_file():
        if mascot_wasm_src.read_bytes()[:8] != b'\x00asm\x01\x00\x00\x00':
            raise ValueError('invalid Xu mascot 3D WASM file')
        shutil.copyfile(mascot_wasm_src, output / 'xu-mascot-3d.wasm')
    playground = (output / 'xu-play.wasm').is_file()
    mascot_wasm = (output / 'xu-mascot-3d.wasm').is_file()
    for route, source in pages.items():
        lang = source.relative_to(root / 'content').parts[0]
        raw = (source.read_text(encoding='utf-8').replace('{{xu_version}}', xu_version)
               .replace('{{playground_version}}', xu_version))
        for key, value in shared[lang].items():
            raw = raw.replace('{{' + key + '}}', value)
        if 'id="proof"' in raw and 'id="home-proof-data"' not in raw:
            raw = re.sub(
                r'(<section\b[^>]*\bid="proof"[\s\S]*?)(</section>)',
                lambda m: f'{m[1]}<script type="application/json" id="home-proof-data">{proof_payload_json}</script>\n{m[2]}',
                raw,
                count=1,
            )
        title = TITLE.match(raw)
        body = raw[title.end():] if title else raw
        body = playground_options(root, body, lang)
        html = render(root, title[1].strip() if title else 'Xu', route, body, xu_version)
        parser = RewriteHTML(base, set(pages), playground, asset_key, lang, mascot_wasm)
        parser.feed(html)
        target = output / route.strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(''.join(parser.parts), encoding='utf-8')
        if lang == 'en':
            # Preserve bookmarks to the former English prefix, including hashes
            # and query strings when JavaScript is enabled.
            destination = base + route.rstrip('/') + '/'
            write_redirect(output, '/en' + route, destination, 'en')
    # UI graduated into the released SDK in 0.10.1. Preserve old bookmarks,
    # including declaration anchors, without indexing the superseded snapshot.
    # An explicitly generated future preview takes precedence over the alias.
    for prefix, lang in (('', 'en'), ('/zh', 'zh-CN')):
        for suffix in ('', '/ui', '/ui/draw', '/ui/layout', '/ui/widgets', '/ui/webview'):
            route = prefix + '/api/preview' + suffix
            destination = prefix + '/api' + suffix
            if route not in pages and destination in pages:
                write_redirect(output, route, base + destination + '/', lang)
                if not prefix:
                    write_redirect(output, '/en' + route, base + destination + '/', lang)
    body = '<h1>Page not found / 没有这一页</h1><p><a href="/">Home</a> · <a href="/zh">中文首页</a></p>'
    parser = RewriteHTML(base, set(pages), playground, asset_key)
    parser.feed(render(root, '404 · Xu', '/404', body, xu_version))
    (output / '404.html').write_text(''.join(parser.parts), encoding='utf-8')
    generate_sitemap(output, pages, base)
    generate_search_indexes(root, output)
    (output / '.nojekyll').touch()
    emit_ecosystem_and_cf_artifacts(root, output, xu_version)
    check_links(output, base)
    return len(pages)


def emit_ecosystem_and_cf_artifacts(root: Path, output: Path, xu_version: str) -> None:
    """Write ecosystem.json, hub manifest.json, and Cloudflare Pages _headers/_redirects."""
    eco_src = root / 'templates/ecosystem.json'
    if eco_src.is_file():
        eco_data = json.loads(eco_src.read_text(encoding='utf-8'))
        for site in eco_data.get('sites', []):
            if site.get('id') == 'xu':
                site['version'] = xu_version
                site['xu_sdk'] = xu_version
        (output / 'ecosystem.json').write_text(
            json.dumps(eco_data, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8',
        )

    manifest = {
        'schema': 'xulang.site-manifest/v1',
        'id': 'xu',
        'name': 'XU',
        'domain': 'https://xulang.org',
        'repo': 'https://github.com/xulang-org/xu',
        'site_repo': 'https://github.com/xulang-org/xulang-org',
        'version': xu_version,
        'xu_sdk': xu_version,
        'status': 'active',
        'category': 'core',
        'locales': ['en', 'zh', 'zh-tw', 'ja', 'ko', 'es', 'fr', 'de', 'ru', 'pt-br'],
        'tagline': {
            'en': 'Compile-time memory-safe systems language, stdlib & WASM playground',
            'zh': '编译期内存安全的系统编程语言、标准库与 WASM 演练场',
        },
        'sitemap': 'https://xulang.org/sitemap.xml',
        'llms_txt': 'https://xulang.org/llms.txt',
        'search_index': {
            'en': 'https://xulang.org/search-index-en.json',
            'zh': 'https://xulang.org/search-index-zh.json',
        },
    }
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    (output / '_headers').write_text(
        '/*\n'
        '  X-Content-Type-Options: nosniff\n'
        '  Referrer-Policy: strict-origin-when-cross-origin\n'
        '  X-Frame-Options: SAMEORIGIN\n\n'
        '/site.css\n'
        '  Cache-Control: public, max-age=300, must-revalidate\n\n'
        '/theme.js\n'
        '  Cache-Control: public, max-age=300, must-revalidate\n\n'
        '/shell/*\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=3600\n\n'
        '/ecosystem.json\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=300\n\n'
        '/manifest.json\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=300\n\n'
        '/search-index-*.json\n'
        '  Access-Control-Allow-Origin: *\n'
        '  Cache-Control: public, max-age=300\n',
        encoding='utf-8',
    )
    (output / '_redirects').write_text(
        '/en / 301\n'
        '/en/* /:splat 301\n'
        '/api/preview /api/ 301\n'
        '/api/preview/* /api/:splat 301\n'
        '/zh/api/preview /zh/api/ 301\n'
        '/zh/api/preview/* /zh/api/:splat 301\n'
        '/docs/hello /docs/tutorial/01/ 301\n'
        '/zh/docs/hello /zh/docs/tutorial/01/ 301\n',
        encoding='utf-8',
    )


def generate_search_indexes(root: Path, output: Path) -> None:
    """Emit compact EN/ZH search indexes covering all docs, API packages, widgets and tools."""
    tree = api_sections(api_pages(root), root)
    widgets = {
        'ui/widgets/' + c['slug']: c['name']
        for c in widget_catalog(root).get('components', [])
    }
    tools_by_lang = {
        'en': [
            ('Playground', 'In-browser WebAssembly compiler sandbox', '/playground/'),
            ('Benchmarks', 'Six-platform cross-language verified benchmarks', '/benchmarks/'),
            ('Download SDK', 'Official toolchain archives and install commands', '/download/'),
            ('API Catalog', 'Standard library, UI and extension packages directory', '/api/'),
            ('Ecosystem Directory', 'XUOS, xum, Nexus, Horizon, XUN, XUUI and packages', '/ecosystem/'),
            ('Brand & VI Kit', 'Official logos, color system, and syntax palette', '/brand/'),
            ('Blog', 'Release notes and engineering deep dives', '/blog/'),
        ],
        'zh': [
            ('在线演练场', '纯浏览器 WebAssembly 客户端沙盒，免安装即时运行代码', '/zh/playground/'),
            ('性能实测横测', '六大操作系统与架构跨语言实测性能对比图表', '/zh/benchmarks/'),
            ('下载编译器 SDK', '官方 Xu 编译器 SDK 与跨平台二进制压缩包', '/zh/download/'),
            ('API 索引总览', '标准库、UI 与扩展包完整目录与主题索引', '/zh/api/'),
            ('全生态目录', 'XUOS、xum、Nexus、Horizon、XUN、XUUI 与扩展生态', '/zh/ecosystem/'),
            ('品牌规范与 VI', '官方矢量 Logo、双模色板与语法高亮专色', '/zh/brand/'),
            ('技术博客与发布动态', '版本发布说明与核心架构演进技术文章', '/zh/blog/'),
        ],
    }
    for lang in ('en', 'zh'):
        is_en = lang == 'en'
        prefix = '' if is_en else '/zh'
        entries: list[dict[str, str]] = [{
            'title': 'Documentation Overview' if is_en else '文档总览',
            'category': 'doc',
            'desc': 'Start · /docs' if is_en else '起步 · /docs',
            'href': f'{prefix}/docs/',
        }]
        seen: set[str] = {f'{prefix}/docs/'}
        for _icon, group_zh, group_en, items in DOC_GROUPS:
            group_title = group_en if is_en else group_zh
            for slug, label_zh, label_en in items:
                href = f'{prefix}/docs/{slug}/'
                if href in seen:
                    continue
                seen.add(href)
                cat = 'tutorial' if slug.startswith('tutorial/') else 'doc'
                title = label_en if is_en else label_zh
                entries.append({
                    'title': title,
                    'category': cat,
                    'desc': f'{group_title} · /docs/{slug}',
                    'href': href,
                })
        for _key, _icon, bucket_zh, bucket_en, topics in tree:
            bucket_label = bucket_en if is_en else bucket_zh
            for _ticon, topic_zh, topic_en, members in topics:
                topic_label = topic_en if is_en else topic_zh
                for pkg in members:
                    href = f'{prefix}/api/{pkg}/'
                    if href in seen:
                        continue
                    seen.add(href)
                    if pkg.startswith('ui/widgets/'):
                        title = widgets.get(pkg, pkg.rsplit('/', 1)[1])
                        desc = f'{bucket_label} · {topic_label} · #{pkg}'
                    else:
                        title = '#' + pkg.removeprefix('packages/')
                        desc = f'{bucket_label} · {topic_label}'
                        if pkg.startswith('packages/'):
                            desc += f' · {pkg}'
                    entries.append({
                        'title': title,
                        'category': 'pkg',
                        'desc': desc,
                        'href': href,
                    })
        for title, desc, href in tools_by_lang[lang]:
            if href not in seen:
                seen.add(href)
                entries.append({'title': title, 'category': 'tool', 'desc': desc, 'href': href})
        eco_search_file = root / f'templates/ecosystem-search-{lang}.json'
        if eco_search_file.is_file():
            for row in json.loads(eco_search_file.read_text(encoding='utf-8')):
                href = row.get('href', '')
                if href and href not in seen:
                    seen.add(href)
                    entries.append(row)
        (output / f'search-index-{lang}.json').write_text(
            json.dumps(entries, ensure_ascii=False, separators=(',', ':')),
            encoding='utf-8',
        )


def generate_sitemap(output: Path, pages: dict[str, Path], base: str = '') -> None:
    origin = "https://xulang.org"
    entries = []

    hreflangs = [
        ('en', 'en'),
        ('zh', 'zh-CN'),
        ('zh-tw', 'zh-TW'),
        ('ja', 'ja'),
        ('ko', 'ko'),
        ('es', 'es'),
        ('fr', 'fr'),
        ('de', 'de'),
        ('ru', 'ru'),
        ('pt-br', 'pt-BR'),
    ]
    prefix_langs = sorted([l for l, _ in hreflangs if l != 'en'], key=len, reverse=True)
    home_routes = {'/'} | {f'/{l}' for l, _ in hreflangs if l != 'en'}

    # Omit lastmod: checkout mtimes and API regeneration are not editorial dates.
    for route in sorted(pages.keys()):
        en_route = route
        for l in prefix_langs:
            if route == f'/{l}' or route.startswith(f'/{l}/'):
                en_route = route[len(l) + 1:] or '/'
                break

        # Skip meta-refresh redirect stubs marked noindex.
        if en_route == '/docs/hello':
            continue

        path = base + (route.rstrip('/') + '/' if route != '/' else '/')
        en_path = base + (en_route.rstrip('/') + '/' if en_route != '/' else '/')

        loc = f"{origin}{path}"
        en_url = f"{origin}{en_path}"

        if route in home_routes:
            priority = "1.0"
            changefreq = "daily"
        elif en_route in ('/docs', '/docs/start', '/api', '/blog', '/download', '/playground', '/benchmarks'):
            priority = "0.9"
            changefreq = "weekly"
        elif en_route.startswith('/docs/') or en_route.startswith('/blog/'):
            priority = "0.8"
            changefreq = "weekly"
        elif en_route.startswith('/api/'):
            priority = "0.7"
            changefreq = "monthly"
        else:
            priority = "0.6"
            changefreq = "monthly"

        alt_links = []
        for l, hreflang in hreflangs:
            if l == 'en':
                target_route = en_route
            else:
                target_route = f'/{l}' if en_route == '/' else f'/{l}' + en_route
            if target_route in pages or (target_route == '/' or target_route in home_routes):
                target_path = base + (target_route.rstrip('/') + '/' if target_route != '/' else '/')
                target_url = f"{origin}{target_path}"
                alt_links.append(f'    <xhtml:link rel="alternate" hreflang="{hreflang}" href="{target_url}"/>')

        if en_route in pages:
            alt_links.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{en_url}"/>')

        entries.append(
            '  <url>\n'
            f'    <loc>{loc}</loc>\n'
            f'    <changefreq>{changefreq}</changefreq>\n'
            f'    <priority>{priority}</priority>\n'
            + '\n'.join(alt_links) + '\n'
            '  </url>'
        )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + '\n'.join(entries) + '\n'
        '</urlset>\n'
    )
    (output / 'sitemap.xml').write_text(sitemap_xml, encoding='utf-8')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--base-path', default='')
    parser.add_argument('--require-playground', action='store_true', help='fail rather than publish a disabled playground')
    parser.add_argument('--xu-version', help='version from the final SDK matching Xu main (default: xu.xun)')
    args = parser.parse_args()
    try:
        count = build(ROOT, args.output, args.base_path, args.require_playground, args.xu_version)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(f'Built {count} pages → {args.output} (base path: {normalize_base(args.base_path) or "/"})')


if __name__ == '__main__':
    main()
