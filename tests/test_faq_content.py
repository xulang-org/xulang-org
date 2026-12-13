"""Validate FAQ structure, category counts, and home-page count consistency across all 10 locales."""
from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LOCALES = ('en', 'zh', 'zh-tw', 'ja', 'ko', 'de', 'es', 'fr', 'pt-br', 'ru')


class _FaqSourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.cat_buttons = []
        self._in_item = False
        self._item_depth = 0
        self._in_summary = False
        self._in_h3 = False
        self._h3_inner_tag = False
        self._h3_text = []
        self._has_answer = False
        self._in_cat_btn = False
        self._cat_btn_key = None
        self._cat_btn_text = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        classes = attr_map.get('class', '').split()
        if tag == 'details' and 'faq-item' in classes:
            self._in_item = True
            self._item_depth = 1
            self._h3_text = []
            self._h3_inner_tag = False
            self._has_answer = False
            self.items.append({
                'id': attr_map.get('id', ''),
                'category': attr_map.get('data-category', ''),
                'question': '',
                'has_answer': False,
                'h3_inner_tag': False,
            })
        elif self._in_item:
            if tag == 'details':
                self._item_depth += 1
            elif tag == 'summary':
                self._in_summary = True
            elif self._in_summary and tag == 'h3':
                self._in_h3 = True
            elif self._in_h3:
                self._h3_inner_tag = True
            elif tag == 'div' and 'faq-answer' in classes:
                self._has_answer = True

        if tag == 'button' and 'faq-cat-btn' in classes:
            self._in_cat_btn = True
            self._cat_btn_key = attr_map.get('data-cat', '')
            self._cat_btn_text = []

    def handle_data(self, data):
        if self._in_h3:
            self._h3_text.append(data)
        if self._in_cat_btn:
            self._cat_btn_text.append(data)

    def handle_endtag(self, tag):
        if self._in_item:
            if tag == 'h3' and self._in_h3:
                self._in_h3 = False
            elif tag == 'summary' and self._in_summary:
                self._in_summary = False
            elif tag == 'details':
                self._item_depth -= 1
                if self._item_depth == 0:
                    self.items[-1]['question'] = ' '.join(''.join(self._h3_text).split())
                    self.items[-1]['has_answer'] = self._has_answer
                    self.items[-1]['h3_inner_tag'] = self._h3_inner_tag
                    self._in_item = False

        if tag == 'button' and self._in_cat_btn:
            self.cat_buttons.append((self._cat_btn_key, ' '.join(''.join(self._cat_btn_text).split())))
            self._in_cat_btn = False


class FaqContentTests(unittest.TestCase):
    def test_all_locales_match_english_faq_structure_and_counts(self):
        en_html = (ROOT / 'content' / 'en' / 'docs' / 'faq.html').read_text(encoding='utf-8')
        en_parser = _FaqSourceParser()
        en_parser.feed(en_html)
        en_sig = [(item['id'], item['category']) for item in en_parser.items]
        self.assertEqual(len(en_sig), 41)

        for loc in LOCALES:
            with self.subTest(locale=loc):
                faq_path = ROOT / 'content' / loc / 'docs' / 'faq.html'
                html = faq_path.read_text(encoding='utf-8')
                self.assertNotIn('&amp;mut', html)
                self.assertNotIn('&mut', html)

                parser = _FaqSourceParser()
                parser.feed(html)
                self.assertEqual(len(parser.items), 41)
                self.assertEqual([(item['id'], item['category']) for item in parser.items], en_sig)

                for item in parser.items:
                    self.assertTrue(item['id'])
                    self.assertTrue(item['category'])
                    self.assertTrue(item['question'], item['id'])
                    self.assertFalse(item['h3_inner_tag'], item['id'])
                    self.assertTrue(item['has_answer'], item['id'])

                cat_counts = Counter(item['category'] for item in parser.items)
                btn_counts = {}
                for key, label in parser.cat_buttons:
                    m = re.search(r'\((\d+)\)\s*$', label)
                    self.assertIsNotNone(m, (loc, key, label))
                    btn_counts[key] = int(m.group(1))

                self.assertEqual(btn_counts.get('all'), len(parser.items))
                for cat, count in cat_counts.items():
                    self.assertIn(cat, btn_counts, (loc, cat))
                    self.assertEqual(btn_counts[cat], count, (loc, cat))
                self.assertEqual(set(btn_counts.keys()) - {'all'}, set(cat_counts.keys()))

                home_html = (ROOT / 'content' / loc / 'home.html').read_text(encoding='utf-8')
                wrap = home_html.split('class="faq-more-wrap"', 1)[1].split('</div>', 1)[0]
                btn_match = re.search(r'<a[^>]*href="/docs/faq"[^>]*>(.*?)</a>', wrap, re.S)
                self.assertIsNotNone(btn_match, loc)
                num_match = re.search(r'(\d+)', re.sub(r'<[^>]+>', '', btn_match.group(1)))
                self.assertIsNotNone(num_match, loc)
                self.assertEqual(int(num_match.group(1)), len(parser.items), loc)


if __name__ == '__main__':
    unittest.main()
