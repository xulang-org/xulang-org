#!/usr/bin/env python3
"""End-to-end audit across all 7 built static sites in the xulang.org ecosystem."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

SITES = {
    'xu': 'xulang-org/dist',
    'os': 'xuos/site/dist',
    'xum': 'xum/site/dist',
    'nexus': 'nexus/site/dist',
    'horizon': 'horizon/site/dist',
    'xun': 'xun/site/dist',
    'ui': 'xu-ui-design/dist',
}


def audit(workspace: Path) -> None:
    eco_file = workspace / 'xulang-org/dist/ecosystem.json'
    if not eco_file.is_file():
        raise AssertionError(f'Missing {eco_file}')
    eco = json.loads(eco_file.read_text(encoding='utf-8'))
    eco_versions = {s['id']: s['version'] for s in eco.get('sites', [])}

    for sid, rel_dist in SITES.items():
        dist = workspace / rel_dist
        assert dist.is_dir(), f'Missing dist dir for {sid}: {dist}'
        for required in ('index.html', 'zh/index.html', 'manifest.json', 'search-index-en.json',
                         'search-index-zh.json', 'sitemap.xml', 'robots.txt', 'llms.txt', '_headers', '_redirects'):
            assert (dist / required).is_file(), f'{sid}: missing {required}'

        manifest = json.loads((dist / 'manifest.json').read_text(encoding='utf-8'))
        assert manifest.get('schema') == 'xulang.site-manifest/v1', f'{sid}: bad manifest schema'
        assert manifest.get('id') == sid, f'{sid}: manifest id mismatch'
        if sid in eco_versions:
            assert manifest.get('version') == eco_versions[sid], (
                f'{sid}: version mismatch manifest={manifest.get("version")} ecosystem.json={eco_versions[sid]}'
            )

        if sid != 'xu':
            og_png = dist / 'assets/og-card.png'
            assert og_png.is_file() and og_png.read_bytes()[:8] == b'\x89PNG\r\n\x1a\n', f'{sid}: invalid og-card.png'
            home_html = (dist / 'index.html').read_text(encoding='utf-8')
            assert 'https://xu.xulang.org' not in home_html, f'{sid}: retired xu.xulang.org link still present'
            assert 'https://xulang.org/' in home_html, f'{sid}: missing link back to xulang.org'

    # Check federated search on xulang.org covers all 6 subdomains
    en_search = json.dumps(json.loads((workspace / 'xulang-org/dist/search-index-en.json').read_text(encoding='utf-8')))
    zh_search = json.dumps(json.loads((workspace / 'xulang-org/dist/search-index-zh.json').read_text(encoding='utf-8')))
    for domain in ('os.xulang.org', 'xum.xulang.org', 'nexus.xulang.org', 'horizon.xulang.org', 'xun.xulang.org', 'ui.xulang.org'):
        assert domain in en_search, f'xulang.org EN search missing {domain}'
        assert domain in zh_search, f'xulang.org ZH search missing {domain}'

    # Check retired xu/docs/index.html
    xu_stub = (workspace / 'xu/docs/index.html').read_text(encoding='utf-8')
    assert 'noindex' in xu_stub and 'https://xulang.org/' in xu_stub, 'xu/docs/index.html must redirect cleanly'

    print(f'ECOSYSTEM AUDIT PASSED: {len(SITES)} sites verified, versions synced, federated search & Cloudflare Pages artifacts complete.')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    audit(args.workspace)


if __name__ == '__main__':
    main()
