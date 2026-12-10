#!/usr/bin/env python3
"""Read-only source-reference audit. No game files or network requests are read."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

REFERENCES = (
    ('Tombi-Decomp', 'https://github.com/afsenovilla/Tombi-Decomp', 'MIT; third-party notices apply'),
    ('psx_tomba', 'https://github.com/hansbonini/psx_tomba', 'README claims MIT; no tracked LICENSE/COPYING found'),
    ('TombaRecomp', 'https://github.com/mstan/TombaRecomp', 'PolyForm Noncommercial 1.0.0; submodules separate'),
)


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True)


def audit(base):
    rows = []
    for name, url, license_note in REFERENCES:
        root = base / name
        row = dict(name=name, url=url, status='unbekannt', commit=None)
        if not (root / '.git').exists():
            row['limitation'] = 'Local checkout absent'
            rows.append(row)
            continue
        files = git(root, 'ls-tree', '-r', '--name-only', 'HEAD').splitlines()
        groups = {}
        for path in files:
            groups.setdefault(path.casefold(), []).append(path)
        license_files = [f for f in files if Path(f).name.lower().split('.')[0] in ('license', 'licenses', 'copying', 'notice', 'third_party_notices')]
        row.update(
            status='gemessen', commit=git(root, 'rev-parse', 'HEAD').strip(),
            commit_date=git(root, 'show', '-s', '--format=%cI', 'HEAD').strip(),
            tracked_files=len(files), c_files=sum(f.endswith('.c') for f in files),
            submodules=git(root, 'ls-tree', '-r', 'HEAD').count('160000 commit '),
            license_note=license_note, license_files=license_files,
            case_collisions=[v for v in groups.values() if len(v) > 1],
            dirty=bool(git(root, 'status', '--porcelain').strip()),
            limitation='Source inventory only; no independent matching build or full-game playthrough',
        )
        rows.append(row)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', type=Path, default=Path('reference'))
    p.add_argument('--output', type=Path, default=Path('reports'))
    a = p.parse_args()
    rows = audit(a.reference)
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / 'sources.json').write_text(json.dumps({'schema_version': 1, 'references': rows}, indent=2) + '\n')
    fields = ['name', 'url', 'status', 'commit', 'commit_date', 'tracked_files', 'c_files', 'submodules', 'license_note', 'dirty', 'limitation']
    with (a.output / 'sources.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps([{k: r.get(k) for k in ('name', 'commit', 'tracked_files', 'c_files')} for r in rows], indent=2))


if __name__ == '__main__':
    main()
