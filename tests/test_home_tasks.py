"""Keep the homepage proof, bilingual task paths and integration limits aligned."""
from __future__ import annotations

from html import unescape
import json
from pathlib import Path
import re
import unittest
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def source(lang, route):
    return (ROOT / 'content' / lang / route).read_text()


class HomeTaskTests(unittest.TestCase):
    def test_research_guides_sit_between_hero_and_feature_modules(self):
        for page in sorted((ROOT / 'content').glob('*/home.html')):
            lang = page.parent.name
            with self.subTest(lang=lang):
                home = page.read_text()
                research = home.split('id="research"', 1)[1].split('</section>', 1)[0]
                prefix = '/zh' if lang == 'zh-tw' else ''
                self.assertEqual(re.findall(r'class="research-link" href="([^"]+)"', research),
                                 [prefix + '/docs/os', prefix + '/docs/ai'])
                for capability in ('x64-none', 'arm64-none', 'riscv64-none', 'GGUF', 'Safetensors'):
                    self.assertIn(f'<code>{capability}</code>', research)
                self.assertLess(home.index('class="hero-install"'), home.index('id="research"'))
                self.assertLess(home.index('id="research"'), home.index('class="pillars"'))
                self.assertLess(home.index('class="pillars"'), home.index('id="capabilities-atlas"'))
                self.assertEqual(home.count('class="pillar"'), 11)
                self.assertEqual(home.count('class="pillar-link"'), 11)
                self.assertEqual(len(re.findall(r'class="atlas-filter(?:\s|")', home)), 7)
                self.assertEqual(home.count('class="atlas-group"'), 6)
                self.assertEqual(home.count('class="atlas-group-link"'), 6)
                self.assertEqual(home.count('class="atlas-item"'), 36)

    def test_ecosystem_cards_include_xum_across_all_locales(self):
        for page in sorted((ROOT / 'content').glob('*/home.html')):
            lang = page.parent.name
            with self.subTest(lang=lang):
                home = page.read_text()
                ecosystem = home.split('id="ecosystem"', 1)[1].split('</section>', 1)[0]
                for card in (
                    'ecosystem-card-nexus', 'ecosystem-card-xum', 'ecosystem-card-horizon',
                    'ecosystem-card-xuos', 'ecosystem-card-xuui', 'ecosystem-card-xun',
                    'ecosystem-card-fatext', 'ecosystem-card-xllm', 'ecosystem-card-packages',
                ):
                    self.assertIn(card, ecosystem)
                for url in (
                    'https://nexus.xulang.org', 'https://xum.xulang.org',
                    'https://horizon.xulang.org', 'https://os.xulang.org',
                    'https://ui.xulang.org', 'https://xun.xulang.org',
                    'https://fatext.com', 'https://github.com/xulang-org/xllm',
                ):
                    self.assertIn(f'href="{url}"', ecosystem)
                self.assertIn('3.84', ecosystem)
                self.assertNotRegex(ecosystem, r'\bv\d+\.\d+(?:\.\d+)?\b')

    def assert_links_resolve(self, markup, lang):
        for href in re.findall(r'href="([^"]+)"', markup):
            url = urlsplit(unescape(href))
            if url.scheme or not url.path.startswith('/'):
                continue
            route = re.sub(r'^/(en|zh)(?=/)', '', url.path).strip('/')
            target = ROOT / 'content' / lang / (route + '.html')
            if not target.is_file():
                target = ROOT / 'content' / lang / route / 'index.html'
            self.assertTrue(target.is_file(), (lang, href))
            if url.fragment:
                self.assertRegex(target.read_text(), rf'id=[\'"]{re.escape(url.fragment)}[\'"]', href)

    def test_oneclick_install_stays_in_both_home_heroes(self):
        commands = {
            'unix': 'curl -fsSL https://xulang.org/install.sh | bash -s -- --online --version {{xu_version}} --yes',
            'win': '& ([scriptblock]::Create((irm https://xulang.org/install.ps1))) -Online -Version "{{xu_version}}"',
        }
        for lang in ('en', 'zh'):
            with self.subTest(lang=lang):
                home = source(lang, 'home.html')
                hero = home.split('<section', 1)[0]
                self.assertEqual(home.count('class="hero-install"'), 1)
                self.assertIn('class="hero-install"', hero)
                self.assertIn('class="hero-install-tabs" role="tablist"', hero)
                tabs = re.findall(r'<button\b([^>]*\bclass="hero-install-tab\b[^>]*)>(.*?)</button>', hero, re.S)
                self.assertEqual(len(tabs), 2)
                for (attrs, label), platform in zip(tabs, commands):
                    self.assertIn(f'data-tab="{platform}"', attrs)
                    self.assertIn('role="tab"', attrs)
                    self.assertIn('type="button"', attrs)
                    active = platform == 'unix'
                    self.assertIn(f'aria-selected="{str(active).lower()}"', attrs)
                    self.assertEqual('is-active' in attrs, active)
                    self.assertIn('macOS / Linux' if active else 'Windows (PowerShell)', label)
                panes = re.findall(r'<div class="hero-install-pane([^\"]*)" data-pane="([^"]+)">\s*<pre><code[^>]*>(.*?)</code></pre>\s*</div>', hero, re.S)
                self.assertEqual(len(panes), 2)
                for (classes, platform, command), expected in zip(panes, commands):
                    self.assertEqual(platform, expected)
                    self.assertEqual('is-active' in classes, platform == 'unix')
                    self.assertEqual(unescape(command), commands[platform])
                meta = re.search(r'<div class="hero-install-meta">(.*?)</div>', hero, re.S)
                self.assertIsNotNone(meta)
                self.assertEqual(meta[1].count('<span>'), 3)
                self.assertIn('PATH', meta[1])
                self.assertIn('SDK', meta[1])

    def test_home_embedded_playground_has_controls_and_options(self):
        for lang in ('en', 'zh'):
            with self.subTest(lang=lang):
                home = source(lang, 'home.html')
                self.assertIn('class="xu-play code-block-wrapper"', home)
                self.assertIn('id="xu-play-src"', home)
                self.assertIn('id="xu-play-run"', home)
                self.assertIn('id="xu-play-out"', home)
                self.assertIn('id="xu-play-ex"', home)
                self.assertIn('id="xu-play-ui"', home)
                self.assertIn('id="xu-play-canvas"', home)
                self.assertIn('id="xu-play-ui-status"', home)
                for option in ('hello', 'bindings', 'control', 'ints', 'coroutine', 'ui-counter', 'ui-widgets', 'ui-text-selection'):
                    self.assertIn(f'value="{option}"', home)
                self.assert_links_resolve(home, lang)

    def test_home_showcase_code_window_and_proof_section(self):
        for page in sorted((ROOT / 'content').glob('*/home.html')):
            lang = page.parent.name
            with self.subTest(lang=lang):
                home = page.read_text(encoding='utf-8')
                self.assertIn('class="code-window"', home)
                self.assertIn('id="proof"', home)
                proof = home.split('id="proof"', 1)[1].split('</section>', 1)[0]
                title_match = re.search(r'<h2\b[^>]*\bid="proof-title"[^>]*>(.*?)</h2>', proof, re.S)
                self.assertIsNotNone(title_match)
                self.assertTrue(
                    'C++' in title_match[1] or '{{bench_peers_en}}' in title_match[1] or '{{bench_peers_zh}}' in title_match[1],
                    (lang, title_match[1]),
                )
                speed_block = proof.split('class="proof-card proof-speed"', 1)[1].split('</article>', 1)[0]
                size_block = proof.split('class="proof-card proof-size"', 1)[1].split('</article>', 1)[0]
                self.assertEqual(re.findall(r'data-peer="([^"]+)"', speed_block), ['c', 'cpp', 'rust', 'go'])
                self.assertEqual(re.findall(r'data-peer="([^"]+)"', size_block), ['xu', 'c', 'cpp', 'rust', 'go'])
                expected_speed_label = 'C++' if lang in ('ko', 'ru') else 'vs C++'
                self.assertIn(expected_speed_label, speed_block)
                self.assertIn('{{bench_geo_cpp}}', speed_block)
                self.assertIn('{{bench_geo_cpp_pct}}', speed_block)
                self.assertIn('{{bench_size_cpp}}', size_block)
                self.assertIn('{{bench_size_cpp_pct}}', size_block)
                match = re.search(r'<a\b[^>]*\bclass="code-window-run"[^>]*\bhref="([^"]+)"', home)
                self.assertIsNotNone(match)
                query = parse_qs(urlsplit(unescape(match[1])).query)
                code_match = re.search(r'<pre class="code-window-src"><code>(.*?)</code></pre>', home, re.S)
                self.assertIsNotNone(code_match)
                self.assertIn('<span class="syn-import"><span class="hash">#</span>errors</span>', code_match[1])
                rendered_code = unescape(re.sub(r'<[^>]+>', '', code_match[1]))
                self.assertEqual(query['code'][0], rendered_code)
                self.assertIn('@main', rendered_code)
                self.assertIn('#errors', rendered_code)
                self.assertIn('$&int', rendered_code)
                self.assertIn('>>> (err)', rendered_code)
                self.assertIn('chan int', rendered_code)
                self.assertIn('xu square(', rendered_code)

    def test_matrix_covers_all_integrations_and_transport_with_explicit_unknowns(self):
        expected = {p.stem for p in (ROOT / 'content/en/api/packages').glob('*.html')}
        unknowns = {}
        for lang in ('en', 'zh'):
            page = source(lang, 'docs/packages.html')
            table = re.search(r'<table id="integration-matrix".*?</table>', page, re.S)[0]
            self.assertEqual(table.count('<th>'), 9)
            rows = re.findall(r'<tr data-package="([^"]+)">(.*?)</tr>', table, re.S)
            self.assertEqual(len(rows), len(expected))
            self.assertEqual({name for name, _ in rows}, expected)
            unknown = 'unknown' if lang == 'en' else '未知'
            unknowns[lang] = {}
            for name, row in rows:
                cells = re.findall(r'<td>(.*?)</td>', row, re.S)
                self.assertEqual(len(cells), 9, (lang, name))
                self.assertTrue(all(cell.strip() for cell in cells), (lang, name))
                self.assertIn(unknown, cells[-1], (lang, name))
                unknowns[lang][name] = [unknown in cell for cell in cells[5:]]
            self.assertIn('tls_connect_config', page)
            self.assertNotRegex(page, r'packages\s+v?\d+\.\d+|SDK\s+(?:module version|内模块版本)\s+\d+\.\d+')
            self.assert_links_resolve(table, lang)
        self.assertEqual(unknowns['en'], unknowns['zh'])

    def test_home_expresses_chinese_name_and_meaning_across_all_locales(self):
        meanings = {
            'zh': ('程序', '秩序', '开始'),
            'zh-tw': ('程序', '秩序', '開始'),
            'ja': ('プログラム', '秩序', '始まり'),
            'ko': ('프로그램', '질서', '시작'),
            'en': ('program', 'order', 'start'),
            'de': ('Programm', 'Ordnung', 'Anfang'),
            'es': ('programa', 'orden', 'comienzo'),
            'fr': ('programme', 'ordre', 'début'),
            'pt-br': ('programa', 'ordem', 'início'),
            'ru': ('программу', 'порядок', 'начало'),
        }
        for page in sorted((ROOT / 'content').glob('*/home.html')):
            lang = page.parent.name
            with self.subTest(lang=lang):
                home = page.read_text(encoding='utf-8')
                hero = home.split('<section', 1)[0]
                self.assertIn('class="hero-name-note"', hero)
                self.assertLess(hero.index('class="hero-name-note"'), hero.index('class="ctas"'))
                note = hero.split('class="hero-name-note"', 1)[1].split('</p>', 1)[0]
                self.assertIn('class="hero-name-glyph"', note)
                self.assertIn('>序<', note)
                self.assertIn('<code>xu</code>', note)
                expected_name = '序語言' if lang == 'zh-tw' else '序语言'
                self.assertIn(expected_name, note)
                for term in meanings[lang]:
                    self.assertIn(term, note)

    def test_download_and_ui_explain_browser_and_native_platform_boundaries(self):
        for lang in ('en', 'zh'):
            for route in ('download.html', 'docs/ui.html'):
                page = source(lang, route)
                self.assertIn('id="platform-boundaries"', page)
                self.assertIn('WASM', page)
                self.assertIn('WebView', page)
                self.assertIn('unverified' if lang == 'en' else '待验', page)
                self.assertIn('href="/playground', page)


if __name__ == '__main__':
    unittest.main()
