#!/usr/bin/env python3
"""Aggregate sub-site manifests and federated search indexes into xulang-org."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

LOCAL_DIST_DIRS = {
    'os': 'xuos/site/dist',
    'xum': 'xum/site/dist',
    'nexus': 'nexus/site/dist',
    'horizon': 'horizon/site/dist',
    'xun': 'xun/site/dist',
    'ui': 'xu-ui-design/dist',
}

REQUIRED_MANIFEST_KEYS = {'schema', 'id', 'name', 'domain', 'repo', 'version', 'locales', 'tagline'}


def validate_manifest(data: object, expected_id: str | None = None) -> dict:
    if not isinstance(data, dict):
        raise ValueError('Manifest must be a JSON object')
    if data.get('schema') != 'xulang.site-manifest/v1':
        raise ValueError(f"Unsupported manifest schema: {data.get('schema')!r}")
    missing = REQUIRED_MANIFEST_KEYS - set(data.keys())
    if missing:
        raise ValueError(f"Manifest missing keys: {sorted(missing)}")
    if expected_id and data.get('id') != expected_id:
        raise ValueError(f"Manifest id {data.get('id')!r} does not match expected {expected_id!r}")
    return data


def _fetch_json(url: str, timeout: float = 5.0) -> object | None:
    req = urllib.request.Request(url, headers={'User-Agent': 'xulang-org-sync/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def _read_json(path: Path) -> object | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return None


def _normalize_search_rows(rows: object, site: dict) -> list[dict[str, str]]:
    if not isinstance(rows, list):
        return []
    domain = site['domain'].rstrip('/')
    site_name = site.get('name', site['id'].upper())
    out: list[dict[str, str]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        href = str(row.get('href', '')).strip()
        title = str(row.get('title', '')).strip()
        if not href or not title:
            continue
        if href.startswith('/'):
            href = domain + href
        elif not href.startswith(('http://', 'https://')):
            href = domain + '/' + href.lstrip('/')
        out.append({
            'title': title,
            'category': 'ecosystem',
            'site': site_name,
            'desc': f"{site_name} · {row.get('desc', '')}".strip(' ·'),
            'href': href,
        })
    return out


def sync(root: Path, local_root: Path | None, fetch_live: bool, write_snapshot: bool) -> dict:
    eco_path = root / 'templates/ecosystem.json'
    ecosystem = json.loads(eco_path.read_text(encoding='utf-8'))

    # Keep hub xu version aligned with root VERSION/xu.xun when available.
    version_file = root / 'VERSION'
    xu_xun = root / 'xu.xun'
    hub_xu_ver = None
    if xu_xun.is_file():
        for line in xu_xun.read_text(encoding='utf-8').splitlines():
            if line.startswith('xu:'):
                hub_xu_ver = line.split()[-1].strip()
                break
    if not hub_xu_ver and version_file.is_file():
        hub_xu_ver = version_file.read_text(encoding='utf-8').strip()

    existing_search: dict[str, list[dict[str, str]]] = {}
    for lang in ('en', 'zh'):
        raw_existing = _read_json(root / f'templates/ecosystem-search-{lang}.json')
        existing_search[lang] = raw_existing if isinstance(raw_existing, list) else []

    search_by_lang: dict[str, list[dict[str, str]]] = {'en': [], 'zh': []}
    updated_sites = 0

    for site in ecosystem.get('sites', []):
        sid = site['id']
        if sid == 'xu':
            if hub_xu_ver:
                site['version'] = hub_xu_ver
                site['xu_sdk'] = hub_xu_ver
            continue

        manifest = None
        if local_root is not None:
            rel_dist = LOCAL_DIST_DIRS.get(sid)
            if rel_dist:
                dist_dir = local_root / rel_dist
                raw_manifest = _read_json(dist_dir / 'manifest.json')
                if raw_manifest is not None:
                    manifest = validate_manifest(raw_manifest, sid)
                    for lang in ('en', 'zh'):
                        rows = _read_json(dist_dir / f'search-index-{lang}.json')
                        search_by_lang[lang].extend(_normalize_search_rows(rows, site))
        elif fetch_live:
            domain = site['domain'].rstrip('/')
            raw_manifest = _fetch_json(f'{domain}/manifest.json')
            if raw_manifest is not None:
                try:
                    manifest = validate_manifest(raw_manifest, sid)
                except ValueError:
                    manifest = None
            if manifest is not None:
                for lang in ('en', 'zh'):
                    rows = _fetch_json(f'{domain}/search-index-{lang}.json')
                    search_by_lang[lang].extend(_normalize_search_rows(rows, site))

        if manifest is None:
            domain_prefix = site['domain'].rstrip('/') + '/'
            domain_exact = site['domain'].rstrip('/')
            for lang in ('en', 'zh'):
                preserved = [
                    row for row in existing_search[lang]
                    if isinstance(row, dict) and (
                        str(row.get('href', '')).startswith(domain_prefix)
                        or str(row.get('href', '')).rstrip('/') == domain_exact
                    )
                ]
                search_by_lang[lang].extend(preserved)

        if manifest is not None:
            updated_sites += 1
            for field in ('version', 'xu_sdk', 'status', 'tagline', 'metrics', 'sitemap', 'llms_txt'):
                if field in manifest and manifest[field] is not None:
                    site[field] = manifest[field]

        # Ensure at least one hub entry exists per site in search index even when dist wasn't fetched.
        has_site_entries = any(
            row['href'].rstrip('/') == site['domain'].rstrip('/') for row in search_by_lang['en']
        )
        if not has_site_entries:
            for lang in ('en', 'zh'):
                tagline = site.get('tagline', {}).get(lang, site.get('tagline', {}).get('en', ''))
                href = site['domain'].rstrip('/') + ('/zh/' if lang == 'zh' else '/')
                search_by_lang[lang].append({
                    'title': site.get('label', {}).get(lang, site['name']),
                    'category': 'ecosystem',
                    'site': site['name'],
                    'desc': f"{site['name']} · {tagline}",
                    'href': href,
                })

    if write_snapshot:
        eco_path.write_text(json.dumps(ecosystem, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        for lang in ('en', 'zh'):
            out_path = root / f'templates/ecosystem-search-{lang}.json'
            out_path.write_text(
                json.dumps(search_by_lang[lang], ensure_ascii=False, separators=(',', ':')),
                encoding='utf-8',
            )

    return {
        'updated_sites': updated_sites,
        'search_en': len(search_by_lang['en']),
        'search_zh': len(search_by_lang['zh']),
        'ecosystem': ecosystem,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--local-root', type=Path, help='Workspace parent directory containing sibling repos')
    parser.add_argument('--fetch-live', action='store_true', help='Fetch live manifests from https://*.xulang.org')
    parser.add_argument('--write-snapshot', action='store_true', help='Update templates/ecosystem.json and templates/ecosystem-search-*.json')
    args = parser.parse_args()
    summary = sync(args.root, args.local_root, args.fetch_live, args.write_snapshot)
    print(
        f"Synced {summary['updated_sites']} sub-site manifests; "
        f"federated search rows: en={summary['search_en']}, zh={summary['search_zh']}"
    )


if __name__ == '__main__':
    main()
