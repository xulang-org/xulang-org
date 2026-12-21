"""Coverage and comparability contracts for the generated benchmark UI."""
from copy import deepcopy
from html import unescape
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from benchmark_groups import platform_groups
spec = importlib.util.spec_from_file_location('benchmarks', ROOT / 'scripts/gen-benchmarks.py')
benchmarks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmarks)


class BarAttributes(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.rows = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'div' and 'bench-bar-fill' in classes:
            self.rows.append(attrs)


def bars(platforms, metric='wall_ms', language='go', en=False, workload='startup'):
    source = benchmarks.render_workload_bars_matrix(workload, platforms, en)
    rows = BarAttributes(source).rows
    n_langs = len(rows) // len(benchmarks.BENCH_BAR_METRICS_CONFIG)
    panel = next(i for i, cfg in enumerate(benchmarks.BENCH_BAR_METRICS_CONFIG) if cfg['key'] == metric)
    selected = rows[panel * n_langs:(panel + 1) * n_langs]
    return next(row for row in selected if 'fill-' + language in row['class'].split())


def median_cell(platforms, metric='wall_ms', language='go', en=False, workload='startup'):
    cfg = next(cfg for cfg in benchmarks.BENCH_METRICS_CONFIG if cfg['key'] == metric)
    source = benchmarks.render_workload_metric_table(workload, platforms, cfg, en)
    row = next(row for row in re.findall(r'<tr[^>]*>.*?</tr>', source, re.S)
               if 'bench-bar-lang ' + language + '"' in row)
    return re.search(r'<td[^>]*bench-cell-median[^>]*>.*?</td>', row, re.S)[0]


class BenchmarkRankingTests(unittest.TestCase):
    def test_comparison_failures_show_localized_escaped_diagnostics(self):
        data = self.fixture()
        self.assertEqual(benchmarks.render_peer_failures(data, True), '')
        row = data['windows-x64']['benches'][0]
        row['implementations']['go build'] = dict(status='run_failed', error='socket <unavailable> & retry')
        row['implementations']['Xu'] = dict(status='run_failed', error='separate Xu outcome')
        for en, title in ((True, 'Comparison measurements: 1 failed'), (False, '比较程序测量：1 项失败')):
            with self.subTest(en=en):
                source = benchmarks.render_peer_failures(data, en)
                self.assertIn(title, source)
                self.assertIn(title + ' (go build)</strong>', source)
                self.assertIn('data-peer-failed-count="1"', source)
                self.assertIn('startup · go build', source)
                self.assertIn('socket &lt;unavailable&gt; &amp; retry', source)
                self.assertNotIn('socket <unavailable>', source)
                self.assertNotIn('separate Xu outcome', source)

    def test_overview_coverage_is_derived_from_valid_results(self):
        data = self.fixture()
        source = benchmarks.render_coverage_overview_section(data, True)
        self.assertIn('data-language="Xu" data-metric="wall_ms">6/6', source)
        data['macos-arm64']['benches'][0]['implementations']['Xu']['status'] = 'run_failed'
        source = benchmarks.render_coverage_overview_section(data, True)
        self.assertIn('data-language="Xu" data-metric="wall_ms">5/6', source)
        self.assertNotIn('<polygon', source)
        del data['windows-arm64']
        source = benchmarks.render_coverage_overview_section(data, False)
        self.assertIn('data-language="Xu" data-metric="wall_ms">4/6', source)

    def fixture(self):
        platforms = {}
        for cfg in benchmarks.PLATFORMS_CONFIG:
            impls = {name: {'wall_ms': val, 'compile_ms': val * 10, 'cpu_ms': val, 'rss_mib': val, 'bytes': val * 1024}
                     for name, val in [('Xu', 5), ('clang -O3', 7), ('rustc -O3', 8),
                                       ('go build', 1)]}
            platforms[cfg['id']] = {'benches': [{'name': 'startup', 'implementations': impls}]}
        return platforms

    def test_reported_partial_peer_cannot_win_all_architectures(self):
        # Even when averaged over passed platforms, incomplete coverage (4/6)
        # must never claim the "best" badge across all architectures.
        data = self.fixture()
        for pid, wall in [('macos-arm64', 2.9), ('linux-arm64', 2.3),
                          ('macos-x64', 3.1), ('linux-x64', 2.5)]:
            data[pid]['benches'][0]['implementations']['go build']['wall_ms'] = wall
        for pid in ('windows-arm64', 'windows-x64'):
            data[pid]['benches'][0]['implementations'].pop('go build')
        row = bars(data)
        self.assertNotEqual(row['data-pct-all'], '0.0')
        self.assertIn('4/6', row['data-txt-all'])
        self.assertNotIn('bench-bar-badge-best', row['data-txt-all'])
        cell = median_cell(data)
        self.assertIn('4/6', cell)
        self.assertNotIn('bench-cell-best', cell)
        self.assertIn('2.70ms', cell)
        self.assertIn('2.90 ms', row['data-txt-macos-arm64'])
        self.assertEqual(row['data-txt-windows-arm64'], '—')

    def test_missing_platform_cannot_shrink_the_required_cohort(self):
        data = self.fixture()
        del data['windows-arm64']
        self.assertIn('5/6', bars(data, language='xu')['data-txt-all'])
        self.assertNotIn('bench-cell-best', median_cell(data, language='xu'))

    def test_all_missing_results_have_no_bar_or_winner(self):
        data = self.fixture()
        for p in data.values():
            p['benches'][0]['implementations'].pop('go build')
        row = bars(data)
        self.assertEqual(row['data-pct-all'], '0.0')
        self.assertIn('0/6', row['data-txt-all'])
        self.assertNotIn('badge-best', row['data-txt-all'])

    def test_complete_fastest_language_still_wins_both_views(self):
        data = self.fixture()
        self.assertIn('bench-bar-badge-best', bars(data)['data-txt-all'])
        self.assertIn('bench-cell-best', median_cell(data))
        self.assertIn('1.00', bars(data)['data-txt-all'])

    def test_zero_timing_is_displayed_without_a_bar_ratio_or_best_badge(self):
        data = self.fixture()
        for p in data.values():
            for name, impl in p['benches'][0]['implementations'].items():
                if name != 'go build':
                    impl['wall_ms'] = 0
                    impl['cpu_ms'] = 0
        row = bars(data, 'wall_ms', 'xu')
        self.assertEqual(row['data-pct-windows-arm64'], '0.0')
        self.assertIn('0.00', row['data-txt-windows-arm64'])
        self.assertNotIn('×', row['data-txt-windows-arm64'])
        self.assertNotIn('badge-best', row['data-txt-windows-arm64'])
        self.assertNotIn('badge-best', bars(data, 'wall_ms', 'go')['data-txt-windows-arm64'])
        self.assertNotIn('bench-cell-best', median_cell(data, 'wall_ms', 'go'))
        wall_table = benchmarks.render_workload_metric_table(
            'startup', data, next(c for c in benchmarks.BENCH_METRICS_CONFIG if c['key'] == 'wall_ms'), False
        )
        self.assertIn('0.00 ms*', wall_table)

    def test_invalid_metrics_are_missing_and_never_ranked(self):
        for invalid in (None, -1, float('nan'), float('inf'), '1.2', True):
            with self.subTest(invalid=invalid):
                b = {'implementations': {'Xu': {'wall_ms': invalid}}}
                self.assertIsNone(benchmarks.get_bench_impl_metric(b, 'Xu', 'wall_ms'))

    def test_selected_c_and_rust_artifacts_match_the_fastest_wall_time(self):
        for lang, prefix in [('c', 'clang'), ('cpp', 'clang++'), ('rust', 'rustc')]:
            with self.subTest(lang=lang):
                b = {'implementations': {
                    prefix + ' -O1': {'wall_ms': 2, 'compile_ms': 20, 'rss_mib': 11},
                    prefix + ' -O2': {'wall_ms': 1, 'compile_ms': 30, 'rss_mib': 13},
                    prefix + ' -O3': {'wall_ms': 3, 'compile_ms': 40, 'rss_mib': 7},
                }}
                self.assertEqual(benchmarks.get_bench_impl_metric(b, lang, 'wall_ms'), 1)
                self.assertEqual(benchmarks.get_bench_impl_metric(b, lang, 'compile_ms'), 30)
                self.assertEqual(benchmarks.get_bench_impl_metric(b, lang, 'rss_mib'), 13)

    def test_incomplete_results_are_excluded_for_each_metric_and_locale(self):
        data = self.fixture()
        del data['windows-x64']['benches'][0]['implementations']['go build']
        for cfg in benchmarks.BENCH_BAR_METRICS_CONFIG:
            for en in (False, True):
                with self.subTest(bar_metric=cfg['key'], en=en):
                    row = bars(data, cfg['key'], en=en)
                    self.assertNotEqual(row['data-pct-all'], '0.0')
                    self.assertIn('5/6', row['data-txt-all'])
                    self.assertNotIn('badge-best', row['data-txt-all'])
        for cfg in benchmarks.BENCH_METRICS_CONFIG:
            for en in (False, True):
                with self.subTest(table_metric=cfg['key'], en=en):
                    self.assertIn('5/6', median_cell(data, cfg['key'], en=en))

    def test_domain_card_excludes_incomplete_rust_and_falls_back_to_complete_go(self):
        data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
        platforms = data['platforms']
        groups = platform_groups(platforms)
        conc_cat = next(c for c in benchmarks.CATEGORIES_CONFIG if c['key'] == 'concurrency')
        for en in (True, False):
            rendered_full = benchmarks.render_category_directory([conc_cat], groups, en, platforms)
            self.assertIn('vs Rust', rendered_full)
            self.assertIn('vs C++', rendered_full)
            self.assertNotIn('vs C ', rendered_full)
            self.assertIn('7/7', rendered_full)

        # Removing Rust and C++ from one concurrency workload makes them 6/7 (<100%),
        # so the directory card must omit them and fall back to complete Go (7/7).
        partial_rust = deepcopy(platforms)
        for cfg in benchmarks.PLATFORMS_CONFIG:
            row = next(w for w in partial_rust[cfg['id']]['benches'] if w['name'] == 'chan_ping')
            row['ratio_vs_rust'] = None
            row['ratio_vs_cpp'] = None
        partial_groups = platform_groups(partial_rust)
        for en in (True, False):
            rendered = benchmarks.render_category_directory([conc_cat], partial_groups, en, partial_rust)
            self.assertNotIn('vs Rust', rendered)
            self.assertNotIn('vs C++', rendered)
            self.assertNotIn('vs C', rendered)
            self.assertIn('vs Go', rendered)
            self.assertIn('7/7', rendered)
            match = re.search(r'data-geos="([^"]+)"', rendered)
            self.assertIsNotNone(match)
            payload = json.loads(unescape(match.group(1)))
            self.assertIn('all', payload)
            for cfg in benchmarks.PLATFORMS_CONFIG:
                pid = cfg['id']
                self.assertIn(pid, payload)
                texts = [entry['text'] for entry in payload[pid]]
                self.assertTrue(any(t.startswith('vs Go ') for t in texts))
                self.assertFalse(any(t.startswith('vs Rust ') or t.startswith('vs C++ ') or t.startswith('vs C ') for t in texts))
            self.assertGreater(len({payload[cfg['id']][0]['text'] for cfg in benchmarks.PLATFORMS_CONFIG}), 1)

    def test_domain_card_aligns_workloads_to_group_category_and_omits_on_failure(self):
        data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
        platforms = deepcopy(data['platforms'])
        groups = platform_groups(platforms)
        ctrl_cat = next(c for c in benchmarks.CATEGORIES_CONFIG if c['key'] == 'control')
        ctrl_variants = [v['bench']['name'] for g in groups if g['category'] == 'control' for v in g['variants']]
        self.assertIn('osprey_fib', ctrl_variants)
        self.assertIn('osprey_nestedloop', ctrl_variants)
        self.assertEqual(len(ctrl_variants), 17)

        # Verify control card computes geomean across all 16 grouped variants (not just raw category=='control').
        rendered_ok = benchmarks.render_category_directory([ctrl_cat], groups, True, platforms)
        payload_ok = json.loads(unescape(re.search(r'data-geos="([^"]+)"', rendered_ok).group(1)))
        by_name_mac = {w['name']: w for w in platforms['macos-arm64']['benches']}
        expected_13_rust = benchmarks._geomean([by_name_mac[n]['ratio_vs_rust'] for n in ctrl_variants])
        self.assertIn(f'vs Rust {expected_13_rust:.2f}×', [e['text'] for e in payload_ok['macos-arm64']])

        # Case 1: if Xu fails on a grouped control variant (osprey_fib) on linux-x64,
        # no peer has 16/16 coverage on linux-x64 or across 'all'.
        failed_platforms = deepcopy(platforms)
        target_row = next(w for w in failed_platforms['linux-x64']['benches'] if w['name'] == 'osprey_fib')
        target_row['xu_status'] = 'run_failed'
        target_row['xu_wall_ms'] = None
        for k in ('ratio_vs_c', 'ratio_vs_cpp', 'ratio_vs_rust', 'ratio_vs_go'):
            target_row[k] = None
        rendered_fail = benchmarks.render_category_directory([ctrl_cat], groups, True, failed_platforms)
        payload_fail = json.loads(unescape(re.search(r'data-geos="([^"]+)"', rendered_fail).group(1)))
        self.assertEqual(payload_fail['linux-x64'], [])
        self.assertEqual(payload_fail['all'], [])
        self.assertTrue(any(e['text'].startswith('vs Rust ') for e in payload_fail['macos-arm64']))

        # Case 2: if only C/C++/Rust lack osprey_fib on linux-x64 while Xu and Go succeed,
        # linux-x64 and 'all' omit C/C++/Rust and fall back to Go (16/16).
        peer_missing = deepcopy(platforms)
        target_row2 = next(w for w in peer_missing['linux-x64']['benches'] if w['name'] == 'osprey_fib')
        target_row2['ratio_vs_c'] = None
        target_row2['ratio_vs_cpp'] = None
        target_row2['ratio_vs_rust'] = None
        rendered_fb = benchmarks.render_category_directory([ctrl_cat], groups, True, peer_missing)
        payload_fb = json.loads(unescape(re.search(r'data-geos="([^"]+)"', rendered_fb).group(1)))
        self.assertEqual([e['text'].split()[1] for e in payload_fb['linux-x64']], ['Go'])
        self.assertEqual([e['text'].split()[1] for e in payload_fb['all']], ['Go'])

    def test_workload_ratio_label_matches_available_peers(self):
        data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
        platforms = data['platforms']
        groups = platform_groups(platforms)
        by_name = {v['bench']['name']: (v['bench'], g['category']) for g in groups for v in g['variants']}
        cats = {c['key']: c for c in benchmarks.CATEGORIES_CONFIG}

        cp_bench, cp_cat = by_name['chan_ping']
        for en, expected_lbl in ((True, 'vs C++/Rust:'), (False, '对 C++/Rust:')):
            block = benchmarks.render_workload_block('chan_ping', cp_bench, platforms, cats[cp_cat], en)
            self.assertIn(expected_lbl, block)
            self.assertNotIn('vs C/', block)
            self.assertNotIn('对 C/', block)

        for name in ('thread_ring', 'startup'):
            w_bench, w_cat = by_name[name]
            for en, expected_lbl in ((True, 'vs C/C++/Rust:'), (False, '对 C/C++/Rust:')):
                block = benchmarks.render_workload_block(name, w_bench, platforms, cats[w_cat], en)
                self.assertIn(expected_lbl, block)

    def test_bars_matrix_uses_three_distinct_dimensions_and_raw_table_keeps_cpu_time(self):
        data = self.fixture()
        bars_html = benchmarks.render_workload_bars_matrix('startup', data, False)
        self.assertIn('data-metric="wall_ms"', bars_html)
        self.assertIn('data-metric="compile_ms"', bars_html)
        self.assertIn('data-metric="rss_mib"', bars_html)
        self.assertIn('data-metric="bytes"', bars_html)
        self.assertIn('has-4-metrics', bars_html)
        self.assertNotIn('data-metric="cpu_ms"', bars_html)

        cat_cfg = benchmarks.CATEGORIES_CONFIG[0]
        block = benchmarks.render_workload_block('startup', data['macos-arm64']['benches'][0], data, cat_cfg, False, label='startup')
        self.assertIn('data-metric="wall_ms"', block)
        self.assertIn('data-metric="compile_ms"', block)
        self.assertIn('data-metric="rss_mib"', block)
        self.assertIn('data-metric="bytes"', block)
        self.assertNotIn('data-metric="cpu_ms"', block)
        self.assertIn('6 平台完整原始数据表（运行耗时 / 编译耗时 / 常驻内存 / 产物体积）', block)
        self.assertNotIn('核时', block)
        self.assertNotIn('展开 6 平台', block)

    def test_compile_time_section_renders_all_six_platforms_and_peers(self):
        real_data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
        for en in (False, True):
            section = benchmarks.render_compile_time_section(real_data['platforms'], en)
            self.assertIn('id="bench-compile-section"', section)
            for label in ('macOS', 'Linux', 'Windows', 'ARM64', 'x86_64', 'Xu', 'C', 'C++', 'Rust', 'Go'):
                self.assertIn(label, section)
            self.assertRegex(section, r'<span class="bench-xu-val">\d+\.\d+ ms</span>')
            tc_html = benchmarks.render_toolchain_versions(real_data['platforms'], real_data['metadata']['xu_version'], en)
            self.assertIn('<th>Clang++</th>', tc_html)
            table_html = benchmarks.render_workload_metric_table(
                'startup', real_data['platforms'], benchmarks.BENCH_METRICS_CONFIG[0], en
            )
            self.assertIn('C++ <small>best O1–O3</small>', table_html)
        zh_page = benchmarks.render_page(real_data, 'zh')
        self.assertNotIn('核时', zh_page)
        self.assertNotIn('展开 6 平台', zh_page)

    def test_scorecard_marks_unavailable_platform_peers_and_paired_os_order(self):
        real_data = json.loads((ROOT / 'www/benchmarks.json').read_text(encoding='utf-8'))
        zh_sc = benchmarks.render_platform_scorecard(real_data['platforms'], False, fairness_version=2)
        en_sc = benchmarks.render_platform_scorecard(real_data['platforms'], True, fairness_version=2)
        expected_peers = 4 if benchmarks.dataset_has_cpp(real_data['platforms']) else 3
        for html_out in (zh_sc, en_sc):
            self.assertIn(f'bench-scorecard-metrics has-{expected_peers}-peers', html_out)
            if expected_peers == 4:
                self.assertIn('data-sc-peer="cpp"', html_out)
            self.assertNotIn('data-sc-peer="zig"', html_out)
            self.assertNotIn('data-sc-peer="swift"', html_out)
        # Paired OS ordering: macOS ARM64 followed by macOS x86_64
        self.assertLess(zh_sc.index('data-pid="macos-arm64"'), zh_sc.index('data-pid="macos-x64"'))
        self.assertLess(zh_sc.index('data-pid="macos-x64"'), zh_sc.index('data-pid="linux-arm64"'))

        missing_peer = deepcopy(real_data['platforms'])
        for row in missing_peer['windows-x64']['benches']:
            row['ratio_vs_go'] = None
        for html_out, unavail in (
            (benchmarks.render_platform_scorecard(missing_peer, False, fairness_version=2), '未测'),
            (benchmarks.render_platform_scorecard(missing_peer, True, fairness_version=2), 'N/A'),
        ):
            self.assertIn('bench-sc-cell is-unavailable', html_out)
            self.assertIn(f'<small>{unavail}</small>', html_out)


if __name__ == '__main__':
    unittest.main()
