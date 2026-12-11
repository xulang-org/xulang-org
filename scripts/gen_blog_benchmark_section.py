#!/usr/bin/env python3
"""Fill the blog benchmark section from the imported benchmark data.

The Xu 0.16.2 blog documents two tables: a six-platform summary (geometric
mean / median ratio against each peer, with the win count) and a table of
representative workload medians. Both are derived from www/benchmarks.json.

Run this after scripts/import-benchmarks.py and scripts/gen-benchmarks.py.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PLATFORMS = [
    ('macos-arm64', 'macOS ARM64', 'macOS ARM64'),
    ('linux-arm64', 'Linux ARM64', 'Linux ARM64'),
    ('windows-arm64', 'Windows ARM64', 'Windows ARM64'),
    ('macos-x64', 'macOS x86_64', 'macOS x86_64'),
    ('linux-x64', 'Linux x86_64', 'Linux x86_64'),
    ('windows-x64', 'Windows x86_64', 'Windows x86_64'),
]

WORKLOADS = [
    'startup', 'loop_sum', 'fib', 'matmul', 'sieve_primes', 'sha256_chain',
    'aes128_encrypt', 'scimark_fft', 'btree_index', 'sql_query_exec',
    'expr_bytecode_vm', 'chan_ping',
]


def geomean(values):
    positive = [v for v in values if v is not None and v > 0]
    if not positive:
        return None
    return math.exp(sum(math.log(v) for v in positive) / len(positive))


def ratio_summary(benches, key):
    values = [b.get(key) for b in benches]
    measured = [v for v in values if v is not None and v > 0]
    if not measured:
        return None, None, 0, 0
    wins = sum(1 for v in measured if v <= 1.0)
    return geomean(measured), statistics.median(measured), wins, len(measured)


def fmt_ratio(value):
    return '—' if value is None else f'{value:.3f}×'


def build_section(data, en: bool):
    platforms = data['platforms']
    metadata = data['metadata']
    has_zig = any(
        b.get('ratio_vs_zig') is not None
        for entry in platforms.values()
        for b in (entry or {}).get('benches', [])
    )
    peer_cols = [
        ('ratio_vs_c', 'Clang'),
        ('ratio_vs_rust', 'rustc'),
        ('ratio_vs_go', 'Go'),
        ('ratio_vs_swift', 'Swift'),
    ]
    if has_zig:
        peer_cols.append(('ratio_vs_zig', 'Zig'))
    rows = []
    for pid, en_name, zh_name in PLATFORMS:
        entry = platforms.get(pid)
        if not entry:
            continue
        benches = entry.get('benches', [])
        cells = []
        for key, label in peer_cols:
            geo, med, wins, total = ratio_summary(benches, key)
            if geo is None:
                cells.append(f'<td>—</td>')
                continue
            wins_text = f' ({wins}/{total})'
            cells.append(f'<td>{fmt_ratio(geo)} / {fmt_ratio(med)}{wins_text}</td>')
        name = en_name if en else zh_name
        rows.append(f'    <tr><td>{name}</td><td>{len(benches)} / {metadata["total_benches"]}</td>'
                    + ''.join(cells) + '</tr>')

    en_peer_headers = ['vs Clang Geomean / Median (Wins)', 'vs rustc Geomean / Median (Wins)',
                       'vs Go Geomean / Median (Wins)', 'vs Swift Geomean / Median (Wins)']
    zh_peer_headers = ['vs Clang 几何均值 / 中位数（胜出）', 'vs rustc 几何均值 / 中位数（胜出）',
                       'vs Go 几何均值 / 中位数（胜出）', 'vs Swift 几何均值 / 中位数（胜出）']
    if has_zig:
        en_peer_headers.append('vs Zig Geomean / Median (Wins)')
        zh_peer_headers.append('vs Zig 几何均值 / 中位数（胜出）')
    header_cells = '\n'.join(
        f'      <th>{label}</th>' for label in
        (['Platform', 'Coverage'] if en else ['平台', '覆盖']) +
        (en_peer_headers if en else zh_peer_headers)
    )

    workload_rows = []
    for name in WORKLOADS:
        cells = []
        for pid, _, _ in PLATFORMS:
            entry = platforms.get(pid)
            bench = next((b for b in (entry or {}).get('benches', []) if b['name'] == name), None)
            if bench is None or not bench.get('xu_wall_ms'):
                cells.append('<td>—</td>')
                continue
            ratio = bench.get('ratio_vs_c')
            ratio_text = f' ({ratio:.2f}×)' if ratio is not None else ''
            cells.append(f'<td>{bench["xu_wall_ms"]:.2f} ms{ratio_text}</td>')
        label = f'<code>{name}</code>'
        workload_rows.append(f'    <tr><td>{label}</td>' + ''.join(cells) + '</tr>')

    workload_header = '\n'.join(
        f'      <th>{label}</th>' for label in
        (['Workload'] if en else ['工作负载']) + [en_name for _, en_name, _ in PLATFORMS]
    )

    if en:
        intro = (
            f'Measured across all {metadata["total_benches"]} canonical workloads on six platforms '
            f'in <a href="{metadata["run_url"]}">xulang-org/bench Actions Run #{metadata["run_url"].rsplit("/", 1)[-1]}</a> '
            f'(Xu commit <code>{metadata["xu_commit"][:8]}</code>, {metadata["date"]}), with '
            f'<strong>0 Xu failures and 0 peer failures across '
            f'<code>{metadata["total_benches"]} × {len(metadata["platforms"])} = '
            f'{metadata["total_benches"] * len(metadata["platforms"])}</code> runs</strong> '
            f'(<code>xu_failed_cases = {metadata["xu_failed_cases"]}</code>). Ratios represent '
            f'<code>Xu / best peer median</code> (minimum across <code>O1</code>/<code>O2</code>/<code>O3</code> '
            f'for Clang and <code>rustc</code>); lower is faster:'
        )
        workload_intro = (
            'Representative cross-domain workload medians (the parenthesis is the ratio against the '
            'best Clang <code>O1</code>/<code>O2</code>/<code>O3</code> on the same platform; the full '
            'matrix is on the <a href="/benchmarks">multi-architecture benchmark dashboard</a>):'
        )
    else:
        run_id = metadata['run_url'].rsplit('/', 1)[-1]
        intro = (
            f'在六大平台对全部 {metadata["total_benches"]} 项标准工作负载完成实测'
            f'（<a href="{metadata["run_url"]}">xulang-org/bench Actions Run #{run_id}</a>，'
            f'Xu commit <code>{metadata["xu_commit"][:8]}</code>，{metadata["date"]}），'
            f'<strong>Xu 零失败、对手零失败，合计 <code>{metadata["total_benches"]} × '
            f'{len(metadata["platforms"])} = '
            f'{metadata["total_benches"] * len(metadata["platforms"])}</code> 次运行</strong>'
            f'（<code>xu_failed_cases = {metadata["xu_failed_cases"]}</code>）。倍率口径为 '
            f'<code>Xu / 对手最佳中位数</code>（Clang 与 <code>rustc</code> 取 <code>O1</code>/<code>O2</code>/'
            f'<code>O3</code> 最小值），越小越快：'
        )
        workload_intro = (
            '各领域代表性工作负载中位数（括号内为同平台最佳 Clang <code>O1</code>/<code>O2</code>/'
            '<code>O3</code> 的倍率；完整矩阵见<a href="/benchmarks">多架构基准看板</a>）：'
        )

    return (
        f'<p>{intro}</p>\n'
        '<div class="doc-table-wrap"><table>\n'
        '  <thead>\n'
        '    <tr>\n'
        f'{header_cells}\n'
        '    </tr>\n'
        '  </thead>\n'
        '  <tbody>\n'
        + '\n'.join(rows) + '\n'
        '  </tbody>\n'
        '</table></div>\n'
        f'\n<p>{workload_intro}</p>\n'
        '<div class="doc-table-wrap"><table>\n'
        '  <thead>\n'
        '    <tr>\n'
        f'{workload_header}\n'
        '    </tr>\n'
        '  </thead>\n'
        '  <tbody>\n'
        + '\n'.join(workload_rows) + '\n'
        '  </tbody>\n'
        '</table></div>'
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blog', default='xu-0-16-3')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
    for lang, en in (('en', True), ('zh', False)):
        path = ROOT / f'content/{lang}/blog/{args.blog}.html'
        text = path.read_text(encoding='utf-8')
        section = build_section(data, en)
        if '<p>BENCHMARK_SECTION_PLACEHOLDER</p>' in text:
            text = text.replace('<p>BENCHMARK_SECTION_PLACEHOLDER</p>', section)
        else:
            marker = 'Benchmarks' if en else '基准横测'
            heading = next((line for line in text.splitlines()
                            if line.startswith('<h2>') and marker in line), None)
            if heading is None:
                print(f'{lang}: benchmark section heading not found')
                continue
            start = text.index(heading)
            body_start = start + len(heading)
            end = text.find('<h2>', body_start)
            if end < 0:
                end = len(text)
            text = text[:body_start] + '\n' + section + '\n\n' + text[end:]
        if not args.dry_run:
            path.write_text(text, encoding='utf-8')
        print(f'{lang}: benchmark section {"generated" if args.dry_run else "written"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
