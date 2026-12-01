#!/usr/bin/env python3
"""Remap curated example anchors after the companion repository flattening.

The example anchor is derived from the example path, so dropping the
legacy "examples/" prefix changes every anchor. This rewrites the old
anchors to the new ones in the curated guides, the widget generator and the
hand-written UI pages.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def anchor(path: str) -> str:
    return 'example-' + hashlib.sha256(path.encode()).hexdigest()[:12]


def main() -> int:
    paths = json.loads((ROOT / 'templates/api-examples.json').read_text(encoding='utf-8'))
    mapping = {}
    for rel in paths:
        legacy = 'examples/' + rel
        old, new = anchor(legacy), anchor(rel)
        if old != new:
            mapping[old] = new
    if not mapping:
        print('no anchor changes needed')
        return 0

    targets = [
        ROOT / 'templates/api-guides',
        ROOT / 'scripts/gen-widgets.py',
    ]
    targets += sorted((ROOT / 'content').glob('*/docs/ui.html'))

    changed = 0
    replaced = 0
    for target in targets:
        files = [target] if target.is_file() else [p for p in target.rglob('*.html')]
        for path in files:
            text = path.read_text(encoding='utf-8')
            updated = text
            for old, new in mapping.items():
                if old in updated:
                    updated = updated.replace(old, new)
                    replaced += updated.count(new) - text.count(new)
            if updated != text:
                path.write_text(updated, encoding='utf-8')
                changed += 1
    print(f'mapped {len(mapping)} anchors; updated {changed} files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
