"""Offline foundation consistency only; never product/native acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--standards-dir', type=Path)
args = parser.parse_args()

def require(condition, message):
    if not condition:
        raise SystemExit(message)

require((root / 'README.md').read_text().startswith('# Vectivium\n'), 'wrong current product identity')

json_files = sorted(root.rglob('*.json'))
for path in json_files:
    json.loads(path.read_text())
for path in root.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if '://' in target or target.startswith('#'):
            continue
        dest = (path.parent / unquote(target.split('#', 1)[0])).resolve()
        require(dest.is_relative_to(root) and dest.exists(),
                f'{path.relative_to(root)}: missing/escaping link {target}')

adoption = json.loads((root / 'standards/adoption.json').read_text())
require(re.fullmatch(r'[0-9a-f]{40}', adoption['revision']), 'nonimmutable standards pin')
require(adoption['mode'] == 'advisory', 'unexpected standards mode')
require(adoption['standards_repository'] == 'gonz0w/suite-standards', 'wrong standards origin')
token = next(x for x in adoption['files'] if x['path'] == 'design/bsd-classic-v1.json')
require(hashlib.sha256((root / token['path']).read_bytes()).hexdigest() == token['sha256'],
        'retained token hash mismatch')

gates = json.loads((root / 'docs/acceptance.json').read_text())
expected = {f'G{i:02}' for i in range(1, 13)}
require({g['id'] for g in gates['gates']} == expected and len(gates['gates']) == 12,
        'gate IDs must be unique and complete')
require(gates['status'] == 'foundation-only' and gates['beta_pledged'] is False,
        'foundation status changed: update verifier at an authorized milestone')
require(all(g['status'] == 'not-run' and g['evidence'] == [] for g in gates['gates']),
        'foundation cannot assert product evidence')
optional = gates['optional_gates']
require(gates['required_protocols'] == ['HTTP/1.1', 'HTTP/2'] and gates['http3_default'] == 'disabled',
        'required baseline/HTTP3 default changed without verifier review')
require(len(optional) == 1 and optional[0]['id'] == 'O01' and
        optional[0]['requirements'] == ['RP-04'] and optional[0]['status'] == 'not-run' and
        optional[0]['evidence'] == [] and optional[0]['default_enabled'] is False and
        optional[0]['beta_blocker'] is False, 'optional HTTP3 cannot become a beta blocker')
require(all('RP-04' not in g['requirements'] for g in gates['gates']),
        'optional HTTP3 leaked into required gates')
prd = (root / 'docs/PRD.md').read_text()
matrix = (root / 'docs/ACCEPTANCE.md').read_text()
rows = {row.split('|')[1].strip(): row for row in matrix.splitlines()
        if row.startswith(('| G', '| O'))}
for gate in gates['gates'] + optional:
    require(gate['id'] in rows, f"missing matrix gate {gate['id']}")
    for requirement in gate['requirements']:
        require(requirement in prd and requirement in rows[gate['id']],
                f"unmapped requirement {requirement} for {gate['id']}")
for number in range(1, 11):
    req = f'RP-{number:02}'
    require(any(req in g['requirements'] for g in gates['gates'] + optional), f'uncovered {req}')
for source in json.loads((root / 'docs/source-pins.json').read_text()):
    require(re.fullmatch(r'[0-9a-f]{40}', source['revision']), 'nonimmutable source')
    require(re.fullmatch(r'[0-9a-f]{64}', source['sha256']), 'invalid source hash')
    require(source['revision'] in source['url'], 'source URL does not bind revision')

if args.standards_dir:
    for record in adoption['files']:
        relative = Path(record['path'])
        require(not relative.is_absolute() and '..' not in relative.parts, 'unsafe standards path')
        result = subprocess.run(['git', '-C', str(args.standards_dir), 'show',
                                 f"{adoption['revision']}:{relative.as_posix()}"],
                                check=True, capture_output=True, timeout=10)
        require(hashlib.sha256(result.stdout).hexdigest() == record['sha256'],
                f'standards mismatch: {relative}')
    print(f"PASS offline standards hashes: {len(adoption['files'])} immutable blobs")
print(f'PASS foundation consistency: {len(json_files)} JSON files, local links, 12 required + 1 optional not-run gates')
print('No product/native/security acceptance asserted.')
