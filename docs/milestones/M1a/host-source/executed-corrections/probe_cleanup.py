"""Observe this completed fixture, then unlink only its approved disposable data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

BASE = Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
JOB = BASE / 'probe-arm64-m1a'
E = JOB / 'evidence'
owner = json.loads((JOB / 'run/owner.json').read_text())
launch = json.loads((E / 'launch.json').read_text())
guardian = json.loads((E / 'guardian.json').read_text())
assert launch['exit_code'] == 0 and launch['process_absent'] is True
assert guardian['observed_process_absent'] is True

def command(argv):
    r = subprocess.run(argv, capture_output=True, text=True, timeout=15)
    return {'exit_code': r.returncode, 'stdout': r.stdout.strip(), 'stderr': r.stderr.strip()}

rows = command(['/bin/ps', '-axo', 'pid=,pgid=,comm='])
assert rows['exit_code'] == 0
parsed = [line.split(None, 2) for line in rows['stdout'].splitlines()]
owned_rows = [r for r in parsed if int(r[0]) in [owner['pid'], owner['supervisor_pid'], guardian['guardian_pid']] or int(r[1]) == owner['pid']]
assert not owned_rows, owned_rows
unrelated = [r for r in parsed if int(r[0]) in [25341, 44720, 44722, 55197, 88355]]
assert len(unrelated) == 5 and all('qemu-system-' in r[2] for r in unrelated)
handles = command(['/usr/sbin/lsof', '-nP', '+D', str(JOB)])
assert handles['exit_code'] == 1 and not handles['stdout'] and not handles['stderr'], handles
raw = (E / 'console-redacted.log').read_bytes()
assert b'-----BEGIN ' not in raw and b'VectiviumProbeOnly' not in raw
assert sum(p.stat().st_size for p in E.rglob('*') if p.is_file()) < 64 * 1024**2
shutil.copy2(JOB / 'run/owner.json', E / 'owner-final.json')
targets = [JOB / 'inputs', JOB / 'run']
removed = []
for target in targets:
    assert target.parent == JOB and target.is_dir() and not target.is_symlink()
    files = [p for p in target.rglob('*') if p.is_file()]
    removed.append({'path': str(target), 'file_count': len(files), 'logical_bytes': sum(p.stat().st_size for p in files)})
    shutil.rmtree(target)
assert all(not p.exists() for p in targets)
handles_after = command(['/usr/sbin/lsof', '-nP', '+D', str(JOB)])
assert handles_after['exit_code'] == 1 and not handles_after['stdout'] and not handles_after['stderr']
receipt = {
    'observed_at_unix': time.time(), 'completed_before_original_deadline': time.time() < owner['deadline_unix'],
    'observer': 'fresh host process; no independent human review asserted',
    'owned_pid_supervisor_guardian_and_process_group_absent': True,
    'unrelated_qemu_pid_command_rows_still_present': unrelated,
    'unrelated_identity_limit': 'Initial snapshot retained PID/command, not birth times; no stronger birth-identity claim.',
    'open_fixture_handles_before': handles, 'open_fixture_handles_after': handles_after,
    'removed_only_owned_disposable_directories': removed,
    'removed_paths_observed_absent': True,
    'guest_keys': 'Unlinked with owned guest disk; no secure-erasure claim.',
    'hypervisor_registration': 'None created: direct QEMU command only.',
    'host_mounts': 'None created for the guest.',
    'manual_admission': 'Closed after observed teardown; no shared scheduler lease existed.',
    'console_sha256': hashlib.sha256(raw).hexdigest(), 'console_private_material_scan_passed': True,
    'capacity_quarantined': False,
}
(E / 'cleanup.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
