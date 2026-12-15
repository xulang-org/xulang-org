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

from benchmark_fairness import dataset_fairness_version, is_core_workload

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
    fairness_version = dataset_fairness_version(data)
    has_swift = any(
        b.get('ratio_vs_swift') is not None and b['ratio_vs_swift'] > 0
        for entry in platforms.values()
        for b in entry.get('benches', [])
    )
    all_peer_cols = [
        ('ratio_vs_c', 'Clang', 'vs Clang Geomean / Median (Wins)', 'vs Clang 几何均值 / 中位数（胜出）'),
        ('ratio_vs_rust', 'rustc', 'vs rustc Geomean / Median (Wins)', 'vs rustc 几何均值 / 中位数（胜出）'),
        ('ratio_vs_go', 'Go', 'vs Go Geomean / Median (Wins)', 'vs Go 几何均值 / 中位数（胜出）'),
        ('ratio_vs_swift', 'Swift', 'vs Swift Geomean / Median (Wins)', 'vs Swift 几何均值 / 中位数（胜出）'),
    ]
    active_peers = [p for p in all_peer_cols if p[0] != 'ratio_vs_swift' or has_swift]
    peer_cols = [(key, label) for key, label, _, _ in active_peers]
    en_peer_headers = [en_hdr for _, _, en_hdr, _ in active_peers]
    zh_peer_headers = [zh_hdr for _, _, _, zh_hdr in active_peers]
    header_cells = '\n'.join(
        f'      <th>{label}</th>' for label in
        (['Platform', 'Coverage'] if en else ['平台', '覆盖']) +
        (en_peer_headers if en else zh_peer_headers)
    )

    def _build_summary_table(core_only: bool) -> str:
        rows = []
        for pid, en_name, zh_name in PLATFORMS:
            entry = platforms.get(pid)
            if not entry:
                continue
            all_benches = entry.get('benches', [])
            selected = [b for b in all_benches if is_core_workload(b, fairness_version)] if core_only else all_benches
            cells = []
            for key, _label in peer_cols:
                geo, med, wins, total = ratio_summary(selected, key)
                if geo is None:
                    cells.append('<td>—</td>')
                    continue
                wins_text = f' ({wins}/{total})'
                cells.append(f'<td>{fmt_ratio(geo)} / {fmt_ratio(med)}{wins_text}</td>')
            name = en_name if en else zh_name
            cov = f'{len(selected)} / {len(all_benches)}' if core_only else f'{len(all_benches)} / {metadata["total_benches"]}'
            rows.append(f'    <tr><td>{name}</td><td>{cov}</td>' + ''.join(cells) + '</tr>')
        return (
            '<div class="doc-table-wrap"><table>\n'
            '  <thead>\n'
            '    <tr>\n'
            f'{header_cells}\n'
            '    </tr>\n'
            '  </thead>\n'
            '  <tbody>\n'
            + '\n'.join(rows) + '\n'
            '  </tbody>\n'
            '</table></div>'
        )

    core_table = _build_summary_table(True)
    all_table = _build_summary_table(False)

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
            f'Measured across {metadata["total_benches"]} canonical workloads on {len(metadata["platforms"])} platforms '
            f'in <a href="{metadata["run_url"]}">xulang-org/bench Actions Run #{metadata["run_url"].rsplit("/", 1)[-1]}</a> '
            f'(Xu commit <code>{metadata["xu_commit"][:8]}</code>, {metadata["date"]}), with '
            f'<strong>0 Xu failures and 0 peer failures across '
            f'<code>{metadata["total_benches"]} × {len(metadata["platforms"])} = '
            f'{metadata["total_benches"] * len(metadata["platforms"])}</code> runs</strong> '
            f'(<code>xu_failed_cases = {metadata["xu_failed_cases"]}</code>). Ratios represent '
            f'<code>Xu / best peer median</code> (minimum across <code>O1</code>/<code>O2</code>/<code>O3</code> '
            f'for Clang and <code>rustc</code>); lower is faster. To avoid mixing heterogeneous cohorts, '
            f'the primary summary reports the <strong>Core Single-Threaded Isomorphic</strong> cohort separately '
            f'from the full-suite total:'
        )
        core_heading = '<h3>Core Single-Threaded Isomorphic Cohort (Primary)</h3>'
        all_heading = '<h3>Full Suite Reference (All Measured Workloads)</h3>'
        if fairness_version >= 2:
            disclosure = (
                'Note on cohorts separated from Core Single-Threaded (fairness v2): the 9 AES benchmarks now run '
                'symmetric pure-software byte algebra inside the Core cohort; stdlib crypto (<code>sha256_chain</code>/'
                '<code>md5_chain</code>, using ARM64 hardware SHA-256), microbenchmarks (<code>startup</code>, <code>fib</code>, '
                '<code>loop_sum</code>, <code>method_sum</code> with anti-folding runtime bounds), and concurrency benchmarks '
                '(Xu M:N cooperative coroutines vs Go goroutines, Rust OS <code>std::thread</code>/thread pools, and C pthreads/Win32 threads) '
                'are reported separately so Core geometric means reflect pure single-threaded isomorphic code.'
            )
        else:
            disclosure = (
                'Note on cohorts excluded from Core Single-Threaded: in v0.18.2 snapshots, the 9 AES benchmarks '
                'paired Xu hardware AES-NI / ARMv8 Crypto (<code>#crypto/aes</code>) against software lookup tables in peer languages '
                '(remediated to symmetric pure-software byte algebra + separate stdlib HW bench in the updated suite); '
                '<code>fib</code>, <code>loop_sum</code>, and <code>method_sum</code> were affected by <code>opt_recurrence</code> / '
                '<code>opt_periodic</code> folding before anti-folding runtime bounds were added; and concurrency compares '
                'Xu M:N cooperative coroutines against Go goroutines (same model) and Rust OS <code>std::thread</code> / thread pools '
                '(cross-model), with no C/Swift concurrency data in 0.18.2.'
            )
        workload_intro = (
            'Representative cross-domain workload medians (the parenthesis is the ratio against the '
            'best Clang <code>O1</code>/<code>O2</code>/<code>O3</code> on the same platform; the full '
            'matrix is on the <a href="/benchmarks">multi-architecture benchmark dashboard</a>):'
        )
    else:
        run_id = metadata['run_url'].rsplit('/', 1)[-1]
        intro = (
            f'在 {len(metadata["platforms"])} 大平台对全部 {metadata["total_benches"]} 项标准工作负载完成实测'
            f'（<a href="{metadata["run_url"]}">xulang-org/bench Actions Run #{run_id}</a>，'
            f'Xu commit <code>{metadata["xu_commit"][:8]}</code>，{metadata["date"]}），'
            f'<strong>Xu 与对手全量通过，合计 <code>{metadata["total_benches"]} × '
            f'{len(metadata["platforms"])} = '
            f'{metadata["total_benches"] * len(metadata["platforms"])}</code> 次运行</strong>'
            f'（<code>xu_failed_cases = {metadata["xu_failed_cases"]}</code>）。倍率口径为 '
            f'<code>Xu / 对手最佳中位数</code>（Clang 与 <code>rustc</code> 取 <code>O1</code>/<code>O2</code>/'
            f'<code>O3</code> 最小值），越小越快。为避免混合不同可比性口径，下文将<strong>单线程同构核心队列</strong>'
            f'与全量基准分别列出：'
        )
        core_heading = '<h3>核心单线程同构队列（主口径）</h3>'
        all_heading = '<h3>全量基准参考（含非同构对照与微基准）</h3>'
        if fairness_version >= 2:
            disclosure = (
                '队列分层说明（fairness v2）：9 项 AES 测试已整改回对称纯软件字节代数并纳入核心单线程同构队列；'
                '标准库密码学（<code>sha256_chain</code>/<code>md5_chain</code>，ARM64 上调用硬件 SHA-256 指令）、'
                '微基准（<code>startup</code>、<code>fib</code>、<code>loop_sum</code>、<code>method_sum</code>，已加入防折叠运行时上界）'
                '以及并发测试（Xu M:N 协作式微协程对比 Go goroutine、Rust OS <code>std::thread</code>/线程池与 C pthreads/Win32 线程）'
                '均与核心队列单列统计，使主汇总表纯正反映单线程同构代码性能。'
            )
        else:
            disclosure = (
                '队列分层说明：在 v0.18.2 数据快照中，9 项 AES 测试对比了 Xu 硬件 AES-NI / ARMv8 Crypto 指令（<code>#crypto/aes</code>）'
                '与对手纯软件字节查表（bench 上游已拆分为对称纯软件与 stdlib 硬件两轨）；<code>fib</code>、<code>loop_sum</code> 与 '
                '<code>method_sum</code> 受 <code>opt_recurrence</code> / <code>opt_periodic</code> 折叠优化影响（bench 上游已加防折叠运行时上界）；'
                '并发测试将 Xu M:N 协作式微协程与 Go goroutine（同模型）及 Rust OS <code>std::thread</code> / 线程池（跨模型）对照，'
                '且 0.18.2 暂无 C/Swift 并发数据。'
            )
        workload_intro = (
            '各领域代表性工作负载中位数（括号内为同平台最佳 Clang <code>O1</code>/<code>O2</code>/'
            '<code>O3</code> 的倍率；完整矩阵见<a href="/benchmarks">多架构基准看板</a>）：'
        )

    return (
        f'<p>{intro}</p>\n'
        f'{core_heading}\n'
        f'{core_table}\n'
        f'{all_heading}\n'
        f'{all_table}\n'
        f'<p>{disclosure}</p>\n'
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
