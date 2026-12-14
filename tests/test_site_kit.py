"""Tests for shared site-kit Markdown renderer, VI syntax highlighting, and manifest federation."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site-kit'))
sys.path.insert(0, str(ROOT / 'scripts'))

from md_render import render_markdown


def _load_sync():
    import importlib.util
    spec = importlib.util.spec_from_file_location('sync_ecosystem', ROOT / 'scripts/sync-ecosystem.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SiteKitTests(unittest.TestCase):
    def test_xu_import_hash_never_rendered_as_comment(self):
        md = '# Title\n\n## Usage\n\n```xu\n#net/http\n// comment\nfn main() int {\n    << 0\n}\n```\n'
        title, html, toc = render_markdown(md, {'OTHER.md': '/docs/other/'})
        self.assertEqual(title, 'Title')
        self.assertEqual(len(toc), 1)
        self.assertIn('<span class="syn-import"><span class="hash">#</span>net/http</span>', html)
        self.assertIn('<span class="syn-cmt">// comment</span>', html)
        self.assertIn('<span class="syn-flow">&lt;&lt;</span>', html)

    def test_table_and_relative_link_rewrite(self):
        md = 'See [spec](SPEC.md#rules).\n\n| A | B |\n|---|---|\n| 1 | 2 |\n'
        _, html, _ = render_markdown(md, {'SPEC.md': '/docs/spec/'})
        self.assertIn('href="/docs/spec/#rules"', html)
        self.assertIn('<div class="table-scroll"><table>', html)

    def test_validate_manifest(self):
        mod = _load_sync()
        good = {
            'schema': 'xulang.site-manifest/v1',
            'id': 'os',
            'name': 'XUOS',
            'domain': 'https://os.xulang.org',
            'repo': 'https://github.com/xulang-org/xuos',
            'version': '0.64.0',
            'locales': ['en', 'zh'],
            'tagline': {'en': 'OS', 'zh': 'OS'},
        }
        self.assertEqual(mod.validate_manifest(good, 'os')['id'], 'os')
        with self.assertRaises(ValueError):
            mod.validate_manifest({'schema': 'wrong'})


if __name__ == '__main__':
    unittest.main()
