#!/usr/bin/env python3
"""Report API-contract drift between two Xu source trees.

Loads the documented declarations from an old and a new source root, then for
every entry in templates/api-contracts.json prints:
  - whether the declaration body/signature changed (source_sha256)
  - the unified diff of the old and new declaration text
  - the new package digest (package_sha256)

Nothing is written. Review the output, then apply the hashes with
--apply, which rewrites templates/api-contracts.json in place.

--new-root must be a Git checkout whose src/ tree is byte-identical to the
one the site build uses. The Pages workflow generates the API from the
published SDK archive, so the recorded hashes have to match that archive;
pointing --new-root at a different checkout silently records a digest the
build then rejects.
"""
from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_api_module():
    spec = importlib.util.spec_from_file_location('genapi', ROOT / 'scripts/gen-api.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules['genapi'] = module
    spec.loader.exec_module(module)
    return module


def export_tree(repo: Path, ref: str, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    archive = subprocess.run(['git', '-C', str(repo), 'archive', ref, 'src', 'VERSION'],
                              check=True, capture_output=True)
    import io
    import tarfile
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(destination)
    return destination / 'src'


def declaration_text(item) -> str:
    return (item.sig.strip() + '\n' + item.body.strip())


def collect(api, src: Path):
    packages = [api.load_package(str(src), name) for name in api.list_packages(str(src))]
    by_key = {}
    for package in packages:
        for item in package.items:
            receiver, _ = api.borrow_type(item.recv_type)
            by_key[(package.path, receiver, item.name)] = item
    digests = {package.path: package.source_sha256 for package in packages}
    return by_key, digests


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old-ref', required=True, help='git ref of the previously published tree')
    parser.add_argument('--new-root', default=str(ROOT.parent / 'xu'), help='checkout of the new tree')
    parser.add_argument('--apply', action='store_true', help='rewrite the contract hashes in place')
    parser.add_argument('--only-changed', action='store_true', help='print only declarations whose text changed')
    args = parser.parse_args()

    api = load_api_module()
    new_root = Path(args.new_root).resolve()
    contracts_path = ROOT / 'templates/api-contracts.json'
    contracts = json.loads(contracts_path.read_text(encoding='utf-8'))

    temporary = Path(tempfile.mkdtemp(prefix='contract-review-'))
    try:
        old_src = export_tree(Path(args.new_root), args.old_ref, temporary)
        old_by_key, _ = collect(api, old_src)
        new_by_key, new_digests = collect(api, new_root / 'src')

        changed_text = []
        stale_source = []
        stale_package = []
        missing = []
        for entry in contracts:
            receiver, _ = api.borrow_type(entry.get('receiver', ''))
            key = (entry['package'], receiver, entry['name'])
            label = '.'.join(part for part in key if part)
            old_item = old_by_key.get(key)
            new_item = new_by_key.get(key)
            if new_item is None:
                missing.append(label)
                continue
            if old_item is None:
                changed_text.append((label, '(new declaration)', declaration_text(new_item)))
                continue
            old_text = declaration_text(old_item)
            new_text = declaration_text(new_item)
            if old_text != new_text:
                changed_text.append((label, old_text, new_text))
            if 'source_sha256' in entry and entry['source_sha256'] != api.source_digest(new_item):
                stale_source.append(label)
            if 'package_sha256' in entry and entry['package_sha256'] != new_digests.get(entry['package']):
                stale_package.append(label)

        print(f'contracts            : {len(contracts)}')
        print(f'declarations changed : {len(changed_text)}')
        print(f'stale source_sha256  : {len(stale_source)}')
        print(f'stale package_sha256 : {len(stale_package)}')
        if missing:
            print(f'MISSING in new tree  : {len(missing)}')
            for label in missing:
                print('   ', label)

        if changed_text and (args.only_changed or not args.apply):
            print('\n=== declaration text changes (review these) ===')
            for label, old_text, new_text in changed_text:
                print(f'\n--- {label}')
                diff = difflib.unified_diff(old_text.splitlines(), new_text.splitlines(),
                                           fromfile='v-old', tofile='v-new', lineterm='')
                for line in diff:
                    print('   ', line)

        if args.apply:
            for entry in contracts:
                receiver, _ = api.borrow_type(entry.get('receiver', ''))
                key = (entry['package'], receiver, entry['name'])
                item = new_by_key.get(key)
                if item is None:
                    continue
                if 'source_sha256' in entry:
                    entry['source_sha256'] = api.source_digest(item)
                if 'package_sha256' in entry:
                    entry['package_sha256'] = new_digests.get(entry['package'])
            contracts_path.write_text(json.dumps(contracts, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
            print('\napplied new hashes to templates/api-contracts.json')
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
