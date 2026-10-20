"""Future finite B1 coordinator controller. Direct born PID signals only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import time

from common import load_context, put_receipt, read_json, sha_file
from runtime import BornPID, collect, finalize, process_rows, query, require_wait_support


def admission_ok(ctx, admission, action, now):
    if (admission['packet_manifest_sha256'] != ctx.digest
            or admission['human_approval_sha256'] != ctx.approval_sha
            or not admission['conclusion']['pass_admission']
            or admission['errors'] or not 0 <= now - admission['finished_unix'] < 30):
        raise ValueError('Fresh independent admission required')
    if admission['phase'] != {'prepare': 'baseline', 'run': 'prelaunch', 'finish': 'prefinish'}[action]:
        raise ValueError('Independent admission phase mismatch')
    if action == 'prepare':
        if ctx.job.exists() or ctx.job.is_symlink(): raise ValueError('Used job namespace')
    else:
        state = read_json(ctx.job / 'state.json')
        if state['packet_manifest_sha256'] != ctx.digest:
            raise ValueError('Job packet mismatch')
        if action == 'run' and (not state['prepared'] or state['launched']
                                or state['finished'] or (ctx.job / 'cancel.json').exists()):
            raise ValueError('Prepared unused uncancelled run required')
        if now >= state['deadline_unix'] - (900 if action == 'run' else 0):
            raise ValueError('Original work/cleanup deadline')


def observer_current(ctx, now):
    if (ctx.obs / 'observer-failed.json').exists() or (ctx.obs / 'admission-revoked.json').exists():
        raise ValueError('Independent observer withdrew admission')
    heartbeat = read_json(ctx.obs / 'heartbeat.json')
    if (heartbeat['packet_manifest_sha256'] != ctx.digest
            or heartbeat['human_approval_sha256'] != ctx.approval_sha
            or not 0 <= now - heartbeat['observed_at_unix'] <= 10):
        raise ValueError('Observer heartbeat unavailable/stale')
    baseline = read_json(ctx.obs / 'baseline.json')
    owner = baseline['observer_identity']
    raw, receipt = query(ctx, ctx.spec['observer_read_commands']['processes'], retain_raw=False)
    if receipt['exit_code'] != 0 or receipt['stderr_bytes']:
        raise ValueError('Observer process producer failed')
    current = process_rows(raw).get(owner['pid'])
    keys = ('pid', 'birth', 'actual_pgid', 'full_ps_command')
    if (current is None or any(current[k] != owner[k] for k in keys)
            or current['state'].startswith(('Z', 'T'))
            or any(heartbeat['observer_identity'][k] != owner[k] for k in keys)):
        raise ValueError('Observer incarnation/liveness changed')


def drive(ctx, action, admission):
    require_wait_support()
    if action not in ('prepare', 'run', 'finish'): raise ValueError('Exact action')
    started, mono = time.time(), time.monotonic()
    admission_ok(ctx, admission, action, started)
    if action != 'finish': observer_current(ctx, started)
    for name in ('controller-launch-' + action + '.json', 'controller-return-' + action + '.json',
                 action + '-gate.json'):
        path = ctx.obs / name
        if path.exists() or path.is_symlink(): raise ValueError('Used controller action namespace')
    argv = ctx.spec['commands'][action]
    expected = [ctx.spec['python'], '-E', '-s', '-B',
                str(ctx.packet / 'observer/gate.py'), action]
    if argv != expected: raise ValueError('Exact frozen gate argv required')
    # The original total clock starts before the first gate/controller work.
    deadline = min(mono + 3600, ctx.deadline_monotonic()) if action != 'prepare' else mono + 3600
    if deadline <= time.monotonic(): raise ValueError('Original controller deadline expired before spawn')
    proc = subprocess.Popen(argv, cwd=ctx.base, env=ctx.env, shell=False,
                            close_fds=True, pass_fds=(), start_new_session=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    born = BornPID(proc, proc.pid)
    primary, gate_hash, owner = None, None, None
    released = False
    release_attempted = False
    pre_release_cleanup_errors = []
    launch = {'action': action, 'pid': proc.pid, 'controller_pid': os.getpid(),
              'started_unix': started, 'packet_manifest_sha256': ctx.digest,
              'human_approval_sha256': ctx.approval_sha, 'argv': argv,
              'cwd': str(ctx.base), 'environment': ctx.env,
              'exact_environment_sha256': hashlib.sha256(json.dumps(
                  ctx.env, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}
    try:
        put_receipt(ctx, 'controller-launch-' + action + '.json', launch)
        gate_path = ctx.obs / (action + '-gate.json')
        while not gate_path.exists() and time.monotonic() < min(deadline, mono + 4.5):
            if born.exited(): raise ValueError('Gate exited before independent admission')
            if action != 'finish': observer_current(ctx, time.time())
            time.sleep(.01)
        gate = read_json(gate_path)
        framework = str(Path(argv[0]).parent.parent / 'Resources/Python.app/Contents/MacOS/Python')
        expected_commands = (' '.join(argv), ' '.join([framework, *argv[1:]]))
        if (gate['admission_pass'] is not True or gate['errors']
                or type(gate['pid']) is not int or gate['pid'] != proc.pid
                or type(gate['actual_pgid']) is not int or gate['actual_pgid'] != proc.pid
                or type(gate['birth']) is not str or not gate['birth'].strip()
                or gate['full_ps_command'] not in expected_commands
                or gate['packet_manifest_sha256'] != ctx.digest
                or gate['human_approval_sha256'] != ctx.approval_sha
                or not started <= gate['observed_at_unix'] <= time.time()
                or time.monotonic() >= min(deadline, mono + 4.5)):
            raise ValueError('Independent gate incarnation/time mismatch')
        if born.exited(): raise ValueError('Gate exited before release')
        gate_hash = sha_file(gate_path)
        owner = {k: gate[k] for k in ('pid', 'birth', 'actual_pgid')}
        release_attempted = True
        if proc.stdin.write(b'G') != 1: raise ValueError('Short one-byte gate write')
        proc.stdin.flush(); proc.stdin.close()
        released = True
    except BaseException as error:
        primary = error
        # Before a G attempt EOF denies dispatch. After an attempted write,
        # gate_release_uncertain prevents a false no-dispatch conclusion.
        try: proc.stdin.close()
        except BaseException as close_error:
            pre_release_cleanup_errors.append({'stage': 'pre_release_stdin',
                'type': type(close_error).__name__, 'error': str(close_error)[:1024]})
    last_observer = 0
    def tick():
        nonlocal last_observer
        if primary is not None: raise primary
        now = time.time()
        if now - last_observer >= 1 and action != 'finish':
            observer_current(ctx, now); last_observer = now
        if (ctx.job / 'state.json').exists():
            state = read_json(ctx.job / 'state.json')
            if state['packet_manifest_sha256'] != ctx.digest:
                raise ValueError('Active job packet mismatch')
            if now >= state['deadline_unix']:
                raise TimeoutError('Original total job deadline')
            if action != 'finish' and now >= state['deadline_unix'] - 900:
                raise TimeoutError('Original work cutoff; cancellation required')
    result = collect(born, deadline, 2097152, 2097152, tick=tick, combined_cap=2097152)
    stdout, stderr = result.pop('stdout'), result.pop('stderr')
    if len(stdout) + len(stderr) > 2097152:
        result['complete'] = False
        result['primary_error'] = result['primary_error'] or {'type': 'RuntimeError', 'error': 'Combined top-level output cap'}
    report = {**result, **launch, 'released_G': released, 'owner': owner,
              'gate_release_uncertain': release_attempted and not released,
              'pre_release_cleanup_errors': pre_release_cleanup_errors,
              'gate_sha256': gate_hash, 'finished_unix': time.time(),
              'elapsed_seconds': time.monotonic() - mono,
              'pre_release_error': None if primary is None else str(primary)[:1024],
              'streams': {name: {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                          for name, raw in [('stdout', stdout), ('stderr', stderr)]}}
    # Output bytes are retained as bounded base64 in the immutable return record.
    import base64
    report['streams']['stdout']['base64'] = base64.b64encode(stdout).decode()
    report['streams']['stderr']['base64'] = base64.b64encode(stderr).decode()
    published = finalize([('return_receipt', lambda: put_receipt(
        ctx, 'controller-return-' + action + '.json', report))])
    if published['errors']: report['publication_errors'] = published['errors']
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'run', 'finish'))
    args = parser.parse_args()
    ctx = load_context(recovery=args.action == 'finish')
    if Path.cwd() != ctx.base: raise ValueError('Exact controller cwd')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    admission = read_json(ctx.obs / {'prepare': 'baseline.json', 'run': 'prelaunch.json',
                                    'finish': 'prefinish.json'}[args.action])
    result = drive(ctx, args.action, admission)
    print(json.dumps({k: v for k, v in result.items() if k != 'streams'}, sort_keys=True), flush=True)
    return 0 if (result['complete'] and result['exit_code'] == 0
                 and result['released_G'] and not result.get('publication_errors')) else 1


if __name__ == '__main__':
    raise SystemExit(main())
