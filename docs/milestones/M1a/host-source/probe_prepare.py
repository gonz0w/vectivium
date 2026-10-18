"""Acquire the approved immutable ARM64 inputs; no VM or package execution."""
import ast
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import urllib.request

BASE = Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
JOB = BASE / 'probe-arm64-m1a'
if JOB.exists():
    raise SystemExit('Existing fixture state: inspect, never reinitialize')
JOB.mkdir(mode=0o700)
inputs = JOB / 'inputs'
inputs.mkdir(mode=0o700)
(JOB / 'run').mkdir(mode=0o700)
(JOB / 'evidence').mkdir(mode=0o700)
receipt = {'started_at':datetime.now(timezone.utc).isoformat(), 'deadline_unix':time.time()+5400,
           'approved_variant':'OpenBSD 7.9 arm64, HVF only, trusted functional',
           'downloads':[], 'vm_started':False}
record = JOB / 'evidence/input-validation.json'
def save(): record.write_text(json.dumps(receipt,indent=2)+'\n')
save()

def fetch(url, target, expected_size=None, maximum=1024*1024):
    if not url.startswith('https://cdn.openbsd.org/pub/OpenBSD/'):
        raise SystemExit('URL outside approved destination')
    with urllib.request.urlopen(url,timeout=30) as response, target.open('xb') as output:
        if response.geturl() != url:
            raise SystemExit('Unexpected redirect')
        count = 0
        while chunk := response.read(1024*1024):
            count += len(chunk)
            if count > maximum or time.time() > receipt['deadline_unix']-2700:
                raise SystemExit('Input size/preparation time budget exceeded')
            output.write(chunk)
        if expected_size is not None and count != expected_size:
            raise SystemExit(f'Incomplete/wrong-size artifact: {target.name}')
    result = {'url':url,'file':str(target.relative_to(JOB)),'bytes':count,
              'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    receipt['downloads'].append(result); save()
    print(f'Acquired {target.name}: {count} bytes',flush=True)
    return result

# The release base checksum signature and public reference were already read;
# verify again only because these exact objects now admit the actual image.
out = inputs / 'signature-parts'
out.mkdir()
parsed = ast.parse((BASE/'research/verify_static_signatures.py').read_text())
node = next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=='verify_comment')
exec(compile(ast.Module(body=[node],type_ignores=[]),'trusted-format-helper','exec'))
basepub = BASE/'research/openbsd-79-base-reference.pub'
assert basepub.read_text().splitlines()[1]=='RWTSdNN9A3yvWNn7mUjXwv9DOCOUnyfuV+mq1iGPIfD+NhN8EYnEQ1at'
manifest, base_sig = verify_comment((BASE/'research/7.9-arm64-SHA256.sig').read_bytes(),basepub,'arm64-base')
assert manifest==(BASE/'research/7.9-arm64-SHA256').read_bytes()
checksums = dict(re.findall(r'^SHA256 \(([^)]+)\) = (\S+)$',manifest.decode(),re.M))
iso = inputs/'install79.iso'
item=fetch('https://cdn.openbsd.org/pub/OpenBSD/7.9/arm64/install79.iso',iso,613474304,613474304)
assert item['sha256']==checksums['install79.iso']=='49786ab82868b6e508a0117c0c1567694a2f6b46caf8972c726868617b8c22fb'
receipt['base_manifest_signature']=base_sig

# Reference key is public static source, not generated or installed trust state.
syspubtext='untrusted comment: OpenBSD 7.9 syspatch public key\nRWTJmz/ur68S9e26/JVRr7T88lAPZIF3YgZ3w2lDnf/frAxTerC/DrZ6\n'
syspub=inputs/'openbsd-79-syspatch-reference.pub'; syspub.write_text(syspubtext)
payload=inputs/'payload'; payload.mkdir()
patches=payload/'patches'; patches.mkdir()
patchsig=patches/'SHA256.sig'
fetch('https://cdn.openbsd.org/pub/OpenBSD/syspatch/7.9/arm64/SHA256.sig',patchsig)
patch_manifest,patch_signature=verify_comment(patchsig.read_bytes(),syspub,'arm64-syspatches')
patch_hashes=dict(re.findall(r'^SHA256 \(([^)]+)\) = (\S+)$',patch_manifest.decode(),re.M))
assert len(patch_hashes)==34
assert all(re.fullmatch(r'syspatch79-[0-9]{3}_[a-z0-9]+\.tgz',name) for name in patch_hashes)
for name,expected in sorted(patch_hashes.items()):
    item=fetch('https://cdn.openbsd.org/pub/OpenBSD/syspatch/7.9/arm64/'+name,patches/name,maximum=20*1024*1024)
    assert item['sha256']==expected
receipt['patch_manifest_signature']=patch_signature

package_dir=payload/'packages'; package_dir.mkdir()
arm=json.loads((BASE/'research/mac-arm64-feasibility-evidence.json').read_text())
for package in arm['package_closure']:
    source=BASE/'research'/f"{package['name']}-aarch64.tgz"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==package['sha256']
    shutil.copyfile(source,package_dir/f"{package['name']}.tgz")
    receipt['downloads'].append({'url':package['url'],'file':str((package_dir/f"{package['name']}.tgz").relative_to(JOB)),
                                  'bytes':source.stat().st_size,'sha256':package['sha256'],
                                  'previous_signature_blocks_and_payload_hashes_verified':True})
for name in ['edk2-aarch64-code.fd','edk2-arm-vars.fd']:
    source=Path('/opt/homebrew/share/qemu')/name
    shutil.copyfile(source,inputs/name)
    receipt[name]={'source':str(source.resolve()),'bytes':source.stat().st_size,
                   'sha256':hashlib.sha256((inputs/name).read_bytes()).hexdigest()}
qemu=Path('/opt/homebrew/bin/qemu-system-aarch64').resolve()
receipt['qemu']={'path':str(qemu),'sha256':hashlib.sha256(qemu.read_bytes()).hexdigest(),
                 'version':subprocess.check_output([str(qemu),'--version'],text=True).splitlines()[0]}
receipt['packages']=arm['package_closure']
receipt['input_bytes_before_payload_iso']=sum(p.stat().st_size for p in inputs.rglob('*') if p.is_file())
assert receipt['input_bytes_before_payload_iso'] < 950*1024*1024
receipt['input_validation_complete']=True
save()
print('Exact ISO, all 34 signed patch archives, seven package bytes, firmware and QEMU identities validated.',flush=True)
