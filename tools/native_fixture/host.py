"""Fixed Vectivium B1 preparation/serial/cleanup coordinator. AUTHORIZATION REQUIRED.

Not a general worker, installer, publisher or privileged product helper.
The approval file is a trusted coordinator receipt, not an authorization mechanism.
"""
import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import selectors
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.dont_write_bytecode = True
from verify_inputs import checksum_manifest, package, sha, signed_message
from lifecycle import (BornChild, CustodyError, GroupKeeper, drain_group, known,
                       recover_job, require_wait_support, run_finalizers)
from serial_driver import ConsoleFilter, Driver
from observation import validate_ready
from handles import handle_receipt, process_identities, raw_record

PACKET = Path(__file__).resolve().parent.parent
BASE = Path('/Users/cam/Documents/Codex/2026-10-19/task-2')
JOB = BASE / 'probe-arm64-b1-v1'
SOURCE_REPO = BASE / 'vectivium-qualification'
LAUNCH_WINDOW_SECONDS = 604800
CAP = 1073741824
CANCEL = False


def put(path, data):
    path = Path(path)
    descriptor,name=tempfile.mkstemp(prefix=path.name+'.',suffix='.new',dir=path.parent)
    temporary=Path(name)
    try:
        with os.fdopen(descriptor,'w') as stream:
            json.dump(data, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary.exists():temporary.unlink()
    descriptor=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(descriptor)
    finally:os.close(descriptor)


def load(path):
    return json.loads(Path(path).read_text())


def environment(home):
    return {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(home), 'TMPDIR': str(home),
            'LANG': 'C', 'LC_ALL': 'C', 'OPENSSL_CONF': '/dev/null', 'PYTHONDONTWRITEBYTECODE':'1'}


def parse_process(text):
    fields = text.split(None, 9)
    if len(fields) != 10:
        raise CustodyError('Malformed ps row; unknown is not absence')
    return {'pid': int(fields[0]), 'birth': ' '.join(fields[1:6]),
            'pgid': int(fields[6]), 'rss': int(fields[7]),
            'state': fields[8], 'command': fields[9].strip()}


def process(pid):
    r = subprocess.run(['/bin/ps', '-p', str(pid), '-o',
                        'pid=,lstart=,pgid=,rss=,stat=,command='],
                       capture_output=True, text=True, timeout=5, start_new_session=True)
    if r.returncode == 1 and not r.stdout and not r.stderr:
        return None
    if r.returncode != 0 or r.stderr or len(r.stdout.splitlines()) != 1:
        raise CustodyError('ps failed/ambiguous; refusing absence claim')
    row = parse_process(r.stdout)
    if row['pid'] != pid:
        raise CustodyError('Wrong ps identity')
    return row


def group(pid):
    r = subprocess.run(['/bin/ps', '-axo', 'pid=,lstart=,pgid=,rss=,stat=,command='],
                       capture_output=True, text=True, timeout=5, start_new_session=True)
    if r.returncode or r.stderr or not r.stdout.strip():
        raise CustodyError('Group observation unavailable')
    return [row for row in map(parse_process, r.stdout.splitlines()) if row['pgid'] == pid]


def same(owner, row):
    return known(owner, row)


class ProcessOps:
    process = staticmethod(process)
    group = staticmethod(group)
    signal_group = staticmethod(os.killpg)
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)
    self_pid = staticmethod(os.getpid)
    self_pgid = staticmethod(os.getpgrp)
    self_sid = staticmethod(lambda: os.getsid(0))


def terminate(owner, child=None):
    return drain_group(owner, ProcessOps(), child, term_seconds=10, kill_seconds=5)


def bytes_in(paths):
    total = 0
    for root in paths:
        if not root.exists():
            continue
        for p in root.rglob('*'):
            if p.is_symlink():
                raise RuntimeError('Unexpected staging symlink')
            try:
                if p.is_file():
                    total += p.stat().st_size
            except FileNotFoundError:
                pass
    return total


def limits_ok(state, test_work=True):
    assert not CANCEL, 'Cancelled'
    assert not (JOB/'cancel.json').exists(), 'Durably cancelled'
    current = load(JOB/'state.json')
    assert not current['finished'], 'Already finished'
    boundary = state['deadline_monotonic'] - (900 if test_work else 0)
    assert time.monotonic() < boundary and time.time() < state['deadline_unix'] - (900 if test_work else 0), 'Original deadline'
    assert bytes_in([PACKET, JOB/'inputs', JOB/'work']) <= CAP, 'Staging/build/download bound'
    assert bytes_in([JOB/'evidence']) <= 67108864, 'Evidence bound'
    disk = JOB/'run/guest.raw'
    assert not disk.exists() or disk.stat().st_size == 8589934592, 'Raw disk bound'


def approval_window(approval, now):
    # A trusted human receipt is input, not authentication or an approval grant.
    # Both endpoints are explicit; future/expired/expanded windows fail closed.
    start, end = approval.get('approved_at_unix'), approval.get('launch_not_after_unix')
    assert type(start) in (int, float) and type(end) in (int, float)
    assert 0 <= start <= now < end and 0 < end-start <= LAUNCH_WINDOW_SECONDS, 'Approval launch window'
    assert approval.get('single_use') is True and type(approval.get('attempts_authorized')) is int and approval['attempts_authorized'] == 1
    assert approval.get('job_path') == str(JOB), 'Exact fresh job'


def verify_packet(approval, dispatch=True):
    if dispatch: approval_window(approval, time.time())
    manifest = PACKET / 'MANIFEST.json'
    digest = sha(manifest)
    assert approval['approved'] is True and approval['packet_manifest_sha256'] == digest
    assert approval['authorization_reference'].strip(), 'Explicit human authorization reference required'
    assert approval['source_commit'] == load(manifest)['source_commit']
    assert re.fullmatch('[a-f0-9]{40}', approval['source_commit'])
    assert approval['source_tree'] == load(manifest)['source_tree']
    assert re.fullmatch('[a-f0-9]{40}', approval['source_tree'])
    python=load(PACKET/'inputs.json')['tools']['python']
    assert Path(sys.executable).resolve()==Path(python['path']) and sha(sys.executable)==python['sha256']
    for item in load(manifest)['files']:
        relative = Path(item['path'])
        assert not relative.is_absolute() and '..' not in relative.parts
        p = PACKET/relative
        assert p.resolve().is_relative_to(PACKET.resolve()) and not p.is_symlink() and p.is_file()
        assert all(not parent.is_symlink() for parent in p.parents if parent.is_relative_to(PACKET))
        assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256']
    assert subprocess.check_output(['git', '-C', str(SOURCE_REPO), 'rev-parse', 'HEAD'], text=True, timeout=5).strip() == approval['source_commit']
    assert not subprocess.check_output(['git', '-C', str(SOURCE_REPO), 'status', '--porcelain=v1'], text=True, timeout=5).strip()
    assert subprocess.check_output(['git', '-C', str(SOURCE_REPO), 'rev-parse', 'HEAD^{tree}'], text=True, timeout=5).strip() == approval['source_tree']
    return digest


def cancel(signum, frame):
    global CANCEL
    CANCEL = True


def worker(owner_path):
    # No tool starts until its owner record and separate watchdog are ready.
    owner_path = Path(owner_path)
    gate = owner_path.with_suffix('.gate')
    end = time.monotonic() + 10
    while not gate.exists() and time.monotonic() < end:
        time.sleep(.05)
    if not gate.exists():
        raise SystemExit(2)
    owner = load(owner_path)
    assert os.getpid() == owner['pid'] and os.getpgrp() == owner['pid']
    assert os.getsid(0) == owner['session_id']
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    if owner_path.stem != 'qemu': resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    bound = 8589934592 if owner_path.stem == 'qemu' else 134217728
    resource.setrlimit(resource.RLIMIT_FSIZE, (bound, bound))
    os.chdir(owner['cwd'])
    os.execve(owner['argv'][0], owner['argv'], owner['environment'])


def watchdog(owner_path):
    owner_path = Path(owner_path)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    owner = load(owner_path)
    keeper = GroupKeeper(os.getpid(), os.getpgrp(), os.getsid(0))
    keeper.authorize(owner['pid'], ProcessOps())
    assert keeper.sid == owner['session_id'], 'Guardian session changed'
    end = time.monotonic() + 5
    while owner.get('guardian_pid') != os.getpid() and time.monotonic() < end:
        time.sleep(.05); owner = load(owner_path)
    assert owner['guardian_pid'] == os.getpid(), 'Guardian born binding missing'
    own_row = process(os.getpid())
    assert own_row and own_row['birth'] == owner['guardian_birth']
    result = {'pid': os.getpid(), 'birth': own_row['birth'], 'pgid': keeper.pgid,
              'owner_pid': owner['pid'], 'owner_birth': owner['birth'],
              'session_id': keeper.sid, 'max_rss_kib': 0}
    put(owner_path.with_suffix('.ready'), {**result, 'term_ignored': True})
    reason = 'worker-exit'
    try:
        while True:
            row = process(owner['pid'])
            if not row: break
            if not same(owner, row):
                reason = 'ownership-changed'; break
            if row['state'].startswith('Z'):
                reason = 'worker-exited-awaiting-parent-reap'; break
            result['max_rss_kib'] = max(result['max_rss_kib'], row['rss'])
            parent = process(owner['supervisor_pid'])
            if not parent or parent['birth'] != owner['supervisor_birth'] or parent['state'].startswith('Z'):
                reason = 'supervisor-lost'; break
            if time.monotonic() >= owner['stop_monotonic'] or time.time() >= owner['stop_unix']:
                reason = 'deadline'; break
            if row['rss'] > 4194304:
                reason = 'rss-watchdog'; break
            try: limits_ok(load(JOB/'state.json'))
            except BaseException:
                reason = 'resource-or-deadline'; break
            time.sleep(.25)
    except BaseException as error:
        reason = 'observation-failed'
        result['observation_error'] = {'type': type(error).__name__, 'error': str(error)}
    result.update(reason=reason, group_absent=False,
                  terminal_proof='pending-parent-or-external-observation')
    ops = ProcessOps()
    ops.kill_intent = lambda: put(owner_path.with_suffix('.watch.json'),
        {**result, 'self_inclusive_kill_intent': True})
    observed = run_finalizers([('drain', lambda: drain_group(owner, ops, keeper, 10, 5))])
    result['cleanup'] = observed
    if observed['errors'] and not keeper.terminal.final_stop_attempted:
        result['fallback'] = run_finalizers([
            ('final_owned_stop', lambda: keeper.stop_group(signal.SIGKILL, ops))])
    result['final_stop_attempted'] = keeper.terminal.final_stop_attempted
    # A live keeper cannot observe its own group's absence. Self-inclusive KILL
    # cannot emit any success receipt after the signal. The parent audits later.
    put(owner_path.with_suffix('.watch.json'), result)


def command(state, label, argv, env=None, cwd=None, expected=0, interactive=False):
    limits_ok(state)
    owner_path = JOB/'control'/(label+'.json')
    assert not owner_path.exists(), 'No command retries/reinitialization'
    env, cwd = env or environment(JOB/'work'), cwd or JOB/'work'
    log_path = JOB/'evidence'/(label+'.log')
    log = log_path.open('xb')
    child = guard = owner = born = guard_born = None
    code = None
    primary = None
    cleanup = {'results': {}, 'errors': []}
    try:
        require_wait_support()
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '_worker', str(owner_path)],
            stdin=subprocess.PIPE if interactive else subprocess.DEVNULL,
            stdout=subprocess.PIPE if interactive else log, stderr=subprocess.STDOUT,
            env=environment(BASE), close_fds=True, process_group=0, cwd=BASE)
        born = BornChild(child, child.pid)
        row = process(child.pid)
        assert row and row['pgid'] == child.pid
        owner = {'pid': child.pid, 'birth': row['birth'], 'session_id': os.getsid(0),
                 'supervisor_pid': os.getpid(),
                 'supervisor_birth': process(os.getpid())['birth'], 'argv': argv, 'environment': env,
                 'cwd': str(cwd), 'marker': str(JOB), 'stop_unix': state['deadline_unix']-900,
                 'stop_monotonic': state['deadline_monotonic']-900}
        put(owner_path, owner)
        guard = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '_watch', str(owner_path)],
            env=environment(BASE), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, close_fds=True, process_group=child.pid, cwd=BASE)
        guard_born = BornChild(guard, guard.pid)
        guard_row = process(guard.pid)
        assert guard_row and guard_row['pgid'] == child.pid
        owner.update(guardian_pid=guard.pid, guardian_birth=guard_row['birth'])
        put(owner_path, owner)
        end = time.monotonic()+5
        while not owner_path.with_suffix('.ready').exists() and time.monotonic()<end:
            time.sleep(.05)
        assert owner_path.with_suffix('.ready').exists() and not guard_born.exited()
        ready = load(owner_path.with_suffix('.ready'))
        validate_ready(owner, ready, [row, guard_row])
        assert (ready['pid'] == guard.pid and ready['birth'] == owner['guardian_birth']
                and ready['pgid'] == child.pid and ready['session_id'] == owner['session_id']
                and ready['term_ignored'] is True), 'Guardian readiness identity'
        assert os.getpgid(guard.pid) == child.pid and os.getsid(guard.pid) == owner['session_id']
        owner_path.with_suffix('.gate').write_text('start\n')
        if interactive:
            driver = Driver(state['packet_manifest_sha256'], time.monotonic, outer_verified=True)
            console = ConsoleFilter()
            with selectors.DefaultSelector() as sel:
                sel.register(child.stdout, selectors.EVENT_READ)
                total, pending, secret = 0, b'', b'VectiviumN1Only'
                exited_at, output_open = None, True
                while output_open:
                    limits_ok(state); driver.check()
                    if born.exited():
                        if exited_at is None: exited_at=time.monotonic()
                        assert time.monotonic()-exited_at < 5, 'Serial pipe did not reach EOF'
                    for key, mask in sel.select(.25):
                        data = os.read(key.fileobj.fileno(),65536)
                        if not data:
                            output_open=False; console.eof(); driver.eof(); continue
                        data = console.feed(data)
                        pending += data
                        pending = pending.replace(secret,b'[REDACTED_SYNTHETIC_PASSWORD]')
                        hold=max([n for n in range(1,len(secret)) if pending.endswith(secret[:n])] or [0])
                        ready=pending[:-hold] if hold else pending
                        pending=pending[-hold:] if hold else b''
                        total += len(ready); assert total <= 8388608, 'Serial bound'
                        log.write(ready); log.flush(); sys.stdout.buffer.write(ready); sys.stdout.buffer.flush()
                        response = driver.feed(data.decode('ascii'))
                        if response is not None:
                            assert not born.exited()
                            child.stdin.write(response); child.stdin.flush()
                if pending: raise RuntimeError('Truncated serial redaction boundary')
        else:
            while not born.exited():
                limits_ok(state)
                assert log_path.stat().st_size <= 2097152, 'Tool log bound'
                time.sleep(.25)
    except BaseException as error:
        primary = error
    finally:
        def stop_child():
            if born is None: return None
            if owner is not None: return terminate(owner, born)
            return {'setup_incomplete': True}
        def final_stop():
            if born is not None: born.stop_group(signal.SIGKILL, ProcessOps())
        def reap_child():
            return None if born is None else born.reap(seconds=5)
        def reap_guard():
            return None if guard_born is None else guard_born.reap(seconds=5, exact_stop=True)
        cleanup = run_finalizers([('stop', stop_child), ('final_stop', final_stop),
                                  ('reap', reap_child), ('guard', reap_guard),
                                  ('stdin_close', lambda: child.stdin.close() if child is not None and child.stdin is not None else None),
                                  ('stdout_close', lambda: child.stdout.close() if child is not None and child.stdout is not None else None),
                                  ('close', log.close),
                                  ('group', lambda: [] if child is None else group(child.pid)),
                                  ('log_hash', lambda: sha(log_path)),
                                  ('log_bytes', lambda: log_path.stat().st_size)])
        for binding in (born, guard_born):
            if binding is not None: binding.retain_unresolved()
        code = cleanup['results'].get('reap')
        clean = (not cleanup['errors'] and cleanup['results'].get('group') == [])
        expectation_met = code is not None and (code != 0 if expected == 'nonzero' else code == expected)
        expected_status = expected
        if primary is None and not expectation_met:
            primary = AssertionError('Tool/guest failure; no retry')
        receipt = {'exit_code': code, 'expected_status': expected_status, 'expectation_met': expectation_met, 'owner': owner, 'group_absent': clean,
                   'primary_error': None if primary is None else {'type':type(primary).__name__,'error':str(primary)},
                   'cleanup': cleanup, 'log_sha256': cleanup['results'].get('log_hash'),
                   'log_bound_met': cleanup['results'].get('log_bytes', 8388609) <= (8388608 if interactive else 2097152)}
        # Receipt is attempted even if stop/reap/guard/close/group failed.
        persisted = run_finalizers([('receipt', lambda: put(JOB/'evidence'/(label+'.result.json'), receipt))])
        cleanup['errors'].extend(persisted['errors'])
        if owner is not None and clean and not persisted['errors']:
            owner['completed']=True
            owner['expectation_met']=expectation_met
            persisted = run_finalizers([('owner_completed', lambda: put(owner_path,owner))])
            cleanup['errors'].extend(persisted['errors'])
        clean = clean and not cleanup['errors']
    if primary is not None:
        if cleanup['errors']: primary.add_note('Cleanup/persistence errors: '+repr(cleanup['errors']))
        raise primary
    if not clean or not receipt['log_bound_met']:
        raise CustodyError('Command cleanup incomplete: '+repr(cleanup['errors'])+'; inspect failed receipt')
    return code


def capacity():
    cpus=int(subprocess.check_output(['/usr/sbin/sysctl','-n','hw.ncpu'],text=True,timeout=5))
    load=os.getloadavg()
    vm=subprocess.check_output(['/usr/bin/vm_stat'],text=True,timeout=5)
    page=int(re.search(r'page size of (\d+) bytes',vm).group(1))
    counts={name:int(value) for name,value in re.findall(r'^([^:]+):\s+(\d+)\.',vm,re.M)}
    available=page*sum(counts.get(k,0) for k in ['Pages free','Pages inactive','Pages speculative'])
    disk=shutil.disk_usage(BASE).free
    rows=subprocess.check_output(['/bin/ps','-axo','pid=,comm='],text=True,timeout=5)
    unrelated=[]
    for line in rows.splitlines():
        parts=line.split(None,1)
        if len(parts)==2 and 'qemu-system-' in parts[1]:
            row=process(int(parts[0]));assert row
            unrelated.append({'pid':int(parts[0]),'birth':row['birth'],'comm':parts[1]})
    assert cpus>=4 and load[0]<cpus-2 and available>=8*1024**3 and disk>=12*1024**3,'Insufficient foreground headroom'
    return {'observed_at':time.time(),'cpus':cpus,'load':load,'available_bytes':available,'disk_free':disk,
            'unrelated_vms':unrelated,'kind':'manual trusted foreground admission; no shared scheduler lease or worker qualification'}


def sandbox_profile(build, source, goroot):
    # Same scoped portable profile as reviewed M2a, with private paths substituted.
    return f'''(version 1)
(deny default)
(allow process-fork)
(allow process-exec (subpath "{goroot}") (subpath "/usr/bin") (subpath "/bin") (subpath "{build}"))
(allow sysctl-read)
(allow file-read-metadata file-test-existence)
(allow file-read* (literal "/") (subpath "/System") (subpath "/usr") (subpath "/bin") (subpath "/sbin") (subpath "/Library/Apple") (subpath "/private/var/db/dyld") (subpath "/private/var/db/timezone") (subpath "{goroot}") (subpath "{build}"))
(allow file-map-executable (subpath "/System") (subpath "/usr") (subpath "{goroot}") (subpath "{build}"))
(allow file-read* file-write* (literal "/dev/null"))
(allow file-read* (literal "/dev/random") (literal "/dev/urandom"))
(allow file-write* (subpath "{build}/home") (subpath "{build}/tmp") (subpath "{build}/cache") (subpath "{build}/gopath") (subpath "{build}/output"))
'''


def public_payload_modes(payload):
    """Public signed media only: deterministic traversal/readability before ISO.

    This never repairs guest permissions or includes private keys. Actual ISO
    modes and the unprivileged syspatch consumer remain native discovery gates.
    """
    paths = [payload] + sorted(payload.rglob('*'))
    for path in paths:
        assert not path.is_symlink(), 'Unexpected public payload symlink'
        assert path.is_dir() or path.is_file(), 'Unexpected payload node'
    for path in paths:
        path.chmod(0o755 if path.is_dir() or path == payload/'vectivium' else 0o644)


def prepare(approval, started):
    digest=verify_packet(approval)
    assert not JOB.exists() and not JOB.is_symlink(),'Existing job; inspect, never reinitialize'
    JOB.mkdir(mode=0o700)
    for name in ['control','inputs','work','run','evidence']:(JOB/name).mkdir(mode=0o700)
    now,mono=started
    state={'packet_manifest_sha256':digest,'authorization_reference':approval['authorization_reference'],
           'source_commit':approval['source_commit'],'started_at':now,'deadline_unix':now+3600,
           'deadline_monotonic':mono+3600,'prepared':False,'launched':False,'finished':False,
           'phase':'preparing','coordinator_pid':os.getpid(),'coordinator_birth':process(os.getpid())['birth']}
    put(JOB/'state.json',state)
    sentinel=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'_jobwatch',str(JOB)],
                              env=environment(BASE),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,cwd=BASE)
    state['job_guardian_pid']=sentinel.pid;state['job_guardian_birth']=process(sentinel.pid)['birth'];put(JOB/'state.json',state)
    end=time.monotonic()+5
    while not (JOB/'control/jobwatch.ready').exists() and time.monotonic()<end:time.sleep(.05)
    assert (JOB/'control/jobwatch.ready').exists() and sentinel.poll() is None
    put(JOB/'evidence/capacity-initial.json',capacity())
    pins=load(PACKET/'inputs.json');verification=load(PACKET/'verification.json')
    tools=pins['tools'];openssl=Path(verification['existing_host_primitive']['path'])
    assert sha(openssl)==verification['existing_host_primitive']['sha256']
    for x in tools.values():
        path=Path(x.get('path',x.get('source')))
        assert sha(path)==x['sha256']
    # Preparation runs no product binary. Only the trusted existing toolchain
    # executes, inside the reviewed deny-network/credential-free build boundary.
    build=JOB/'work/build';build.mkdir();source=build/'source';source.mkdir()
    for name in ['go.mod','cmd/vectivium/main.go','internal/plan/plan.go']:
        dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKET/'source'/name,dest)
    for name in ['home','tmp','cache','gopath','output']:(build/name).mkdir()
    goroot=Path(tools['go']['path']).parent.parent
    profile=JOB/'work/build.sb';profile.write_text(sandbox_profile(build,source,goroot))
    env=environment(build/'home')
    env.update(PATH=str(goroot/'bin')+':/usr/bin:/bin',GOROOT=str(goroot),GOTOOLCHAIN='local',GOPROXY='off',GOSUMDB='off',GOENV='off',GOWORK='off',CGO_ENABLED='0',GOMAXPROCS='1',GOCACHE=str(build/'cache'),GOPATH=str(build/'gopath'),TMPDIR=str(build/'tmp'))
    # Coordinator-authored refusal witness, never product code; fresh epoch paths.
    forbidden=JOB/'control/canary';forbidden.write_text('synthetic boundary witness')
    canary=source/'boundary.go'
    canary.write_text('package main\nimport("os";"net";"errors";"syscall")\nfunc denied(e error)bool{return errors.Is(e,syscall.EPERM)||errors.Is(e,syscall.EACCES)}\nfunc main(){if _,e:=os.ReadFile("'+str(forbidden)+'");!denied(e){panic("outside read")};if e:=os.WriteFile("go.mod",[]byte("x"),0600);!denied(e){panic("source write")};c,e:=net.Dial("tcp","127.0.0.1:9");if c!=nil{c.Close()};if !denied(e){panic("network")}}\n')
    command(state,'build-boundary',['/usr/bin/sandbox-exec','-f',str(profile),str(goroot/'bin/go'),'run',str(canary)],env,source)
    assert forbidden.read_text()=='synthetic boundary witness';canary.unlink();forbidden.unlink()
    env.update(GOOS='openbsd',GOARCH='arm64')
    binary=build/'output/vectivium'
    command(state,'cross-build',['/usr/bin/sandbox-exec','-f',str(profile),str(goroot/'bin/go'),'build','-p=1','-trimpath','-buildvcs=false','-ldflags=-buildid=','-o',str(binary),'./cmd/vectivium'],env,source)
    header=binary.read_bytes()[:64]
    assert header[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',header,18)[0]==183
    command(state,'build-metadata',['/usr/bin/sandbox-exec','-f',str(profile),str(goroot/'bin/go'),'version','-m',str(binary)],env,source)
    metadata=(JOB/'evidence/build-metadata.log').read_text()
    assert 'GOOS=openbsd' in metadata and 'GOARCH=arm64' in metadata
    build_info={'source_commit':state['source_commit'],'toolchain_sha256':tools['go']['sha256'],'binary_sha256':sha(binary),'bytes':binary.stat().st_size,'ELF_machine':183,'OSABI':header[7],'host_product_execution':False}
    put(JOB/'evidence/build.json',build_info)
    payload=JOB/'inputs/payload';payload.mkdir()
    shutil.copyfile(binary,payload/'vectivium');(payload/'vectivium').chmod(0o700)
    (payload/'binary.sha256').write_text(build_info['binary_sha256']+'\n')
    shutil.rmtree(build);profile.unlink() # build caches removed before media download
    verification_dir=JOB/'work/verification';verification_dir.mkdir()
    callback=lambda label,argv,expected=0:command(state,label,argv,expected=expected)
    base=signed_message((PACKET/'verification/7.9-arm64-SHA256.sig').read_bytes(),PACKET/'verification/openbsd-79-base-reference.pub',verification_dir,'base',openssl,callback)
    assert base==(PACKET/'verification/7.9-arm64-SHA256').read_bytes()
    base_sums=checksum_manifest(base)
    package_dir=payload/'packages';package_dir.mkdir()
    patches=payload/'syspatch/7.9/arm64';patches.mkdir(parents=True)
    for item in pins['objects']:
        limits_ok(state)
        name=item['url'].rsplit('/',1)[1]
        if 'packet_path' in item:
            dest=package_dir/name;shutil.copyfile(PACKET/item['packet_path'],dest)
        else:
            dest=JOB/'inputs/install79.iso' if name=='install79.iso' else patches/name
            request=urllib.request.Request(item['url'],headers={'User-Agent':'Vectivium-approved-fixture/1'})
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self,*args,**kwargs):return None
            assert item['url'].startswith('https://cdn.openbsd.org/pub/OpenBSD/')
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with opener.open(request,timeout=20) as response,dest.open('xb') as output:
                assert response.geturl()==item['url'],'Unexpected redirect'
                count=0
                while data:=response.read(1048576):
                    limits_ok(state);count+=len(data);assert count<=item['bytes'];output.write(data)
        assert dest.stat().st_size==item['bytes'] and sha(dest)==item['sha256']
    assert base_sums['install79.iso']==sha(JOB/'inputs/install79.iso')
    signed=signed_message((patches/'SHA256.sig').read_bytes(),PACKET/'verification/openbsd-79-syspatch-reference.pub',verification_dir,'patches',openssl,callback)
    sums=checksum_manifest(signed);assert len(sums)==34
    for name,digest in sums.items():
        assert re.fullmatch(r'syspatch79-[0-9]{3}_[a-z0-9]+\.tgz',name)
        assert sha(patches/name)==digest
    for p in sorted(package_dir.iterdir()):
        package(p,PACKET/'verification/openbsd-79-pkg-reference.pub',verification_dir,openssl,callback)
    for name in ['edk2-aarch64-code.fd','edk2-arm-vars.fd']:
        shutil.copyfile(tools[name]['source'],JOB/'inputs'/name)
    for name in ['openbsd-79-base-reference.pub','openbsd-79-pkg-reference.pub','openbsd-79-syspatch-reference.pub']:
        shutil.copyfile(PACKET/'verification'/name,payload/name)
    for name in ['probe_oracles.sh','protocol_tls_cases.sh']:
        shutil.copyfile(PACKET/'source/tests/native'/name,payload/name)
    for name in ['guest.sh','ramdisk.sh','guest_lifecycle.sh','bootstrap_checks.sh','installed_checks.sh']:
        shutil.copyfile(PACKET/'executor'/name,payload/name)
    shutil.copyfile(PACKET/'models/native-model.json',payload/'model.json')
    for name in ['generated.cfg','instrumented.cfg','mtls.cfg']:
        shutil.copyfile(PACKET/'expected'/name,payload/('expected-'+name))
    expected_patches=sorted(re.match(r'syspatch79-(.*)\.tgz$', x['url'].rsplit('/',1)[1])[1]
                            for x in pins['objects'] if '/syspatch79-' in x['url']
                            and not re.search(r'syspatch79-(001|020|032)_',x['url']))
    expected_packages=sorted(Path(x['packet_path']).stem for x in pins['objects'] if 'packet_path' in x)
    assert len(expected_patches)==31 and len(expected_packages)==7
    (payload/'expected-patches.txt').write_text('\n'.join(expected_patches)+'\n')
    (payload/'expected-packages.txt').write_text('\n'.join(expected_packages)+'\n')
    (payload/'context.txt').write_text(state['packet_manifest_sha256']+'\n')
    shutil.rmtree(verification_dir)
    public_payload_modes(payload)
    command(state,'payload-media',['/usr/bin/hdiutil','makehybrid','-iso','-joliet','-o',str(JOB/'inputs/payload.iso'),str(payload)])
    limits_ok(state)
    files={str(p.relative_to(JOB/'inputs')):sha(p) for p in (JOB/'inputs').rglob('*') if p.is_file()}
    state.update(prepared=True,phase='prepared',input_hashes=files,staging_bytes=bytes_in([PACKET,JOB/'inputs',JOB/'work']))
    put(JOB/'state.json',state);put(JOB/'evidence/prepared.json',state)
    print('Prepared and verified; no VM launched. Continue run using the SAME approval and deadline.',flush=True)


def jobwatch():
    (JOB/'control/jobwatch.ready').write_text('ready\n')
    reason=None
    try:
        while True:
            state=load(JOB/'state.json')
            if state['finished']:return
            parent=process(state['coordinator_pid'])
            if state['phase']=='cleaning' and parent and parent['birth']==state['coordinator_birth']:
                if time.time()<state['deadline_unix'] and time.monotonic()<state['deadline_monotonic']:
                    time.sleep(.25);continue
                reason='cleanup-deadline';break
            if state['phase']!='prepared' and (not parent or parent['birth']!=state['coordinator_birth']):
                reason='coordinator-lost';break
            try:limits_ok(state)
            except BaseException:reason='deadline-or-resource';break
            time.sleep(.25)
    except BaseException:
        reason='job-observation-failed'
    def quiesce():
        state = load(JOB/'state.json'); pid = state['coordinator_pid']
        end = min(time.monotonic() + 15, state['deadline_monotonic'])
        while True:
            row = process(pid)
            if row is None: return
            if row['birth'] != state['coordinator_birth']:
                raise CustodyError('Coordinator identity changed; quarantine')
            if time.monotonic() >= end:
                raise CustodyError('Coordinator not absent; no born signal authority; quarantine')
            # Durable cancellation wakes the coordinator and in-group guardian.
            # A sampled birth/argv match does not authorize os.kill/killpg.
            time.sleep(.1)
    try:
        recover_job(lambda: request_cancel(reason), quiesce, lambda: finish(reason))
    except BaseException as error:
        put(JOB/'evidence/jobwatch-quarantine.json',{'reason':reason,'error':str(error),'cleanup_confirmed':False})


def collect_serial():
    path=JOB/'evidence/qemu.log'
    assert path.exists(),'Missing serial evidence; no native success'
    text=path.read_bytes().replace(b'\r',b'').decode('ascii',errors='strict')
    files=[];seen=set()
    pattern=r'^N1_FILE_BEGIN ([a-zA-Z0-9_./-]+) ([0-9]+) ([a-f0-9]{64})\n([A-Za-z0-9+/=\n]*)N1_FILE_END\n'
    for match in re.finditer(pattern,text,re.M):
        relative=Path(match[1]);size=int(match[2]);digest=match[3]
        assert not relative.is_absolute() and '..' not in relative.parts and size<=65536
        allowed=(re.fullmatch(r'cases/(pristine|baseline|mtls)/[a-zA-Z0-9_]+/(exit\.code|stderr|metrics|headers|body|class|context|target|arguments|expected\.[a-z]+|alpn\.headers|origin\.(before|after|delta)|nonce\.txt)',str(relative)) or
                 str(relative) in ['generated.cfg','instrumented.cfg','mtls.cfg','model.json','readback.txt','status.txt','httpd.log','generated.log','instrumented.log','mtls.log','check.stdout','check.stderr','render.stderr','validate-generated.cfg.log','validate-instrumented.cfg.log','validate-mtls.cfg.log','httpd-check.log','uname.log','patches.log','packages.log','haproxy-build.log','curl-build.log','linkage.log','interfaces.log','final-sockets.log'])
        assert allowed,'Unexpected extraction path'
        raw=base64.b64decode(match[4].replace('\n',''),validate=True)
        assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
        assert b'PRIVATE KEY' not in raw and b'VectiviumN1Only' not in raw
        dest=JOB/'evidence/guest'/relative;dest.parent.mkdir(parents=True,exist_ok=True)
        assert not dest.exists(),'Duplicate custody artifact';dest.write_bytes(raw)
        files.append({'path':str(relative),'bytes':size,'sha256':digest})
        seen.add(str(relative))
    complete=(text.count('N1_NATIVE_CASES_COMPLETE\n')==1 and text.count('N1_SCRIPT_EXIT=0\n')==1
              and 'N1_NATIVE_CASES_FAILED_OR_INCONCLUSIVE' not in text
              and len(files)==len(re.findall(r'^N1_FILE_BEGIN ',text,re.M)))
    required={'generated.cfg','instrumented.cfg','mtls.cfg','model.json','readback.txt','status.txt',
              'check.stdout','check.stderr','render.stderr','validate-generated.cfg.log',
              'validate-instrumented.cfg.log','validate-mtls.cfg.log','httpd-check.log','uname.log','patches.log','packages.log','haproxy-build.log','curl-build.log','linkage.log','interfaces.log','final-sockets.log'}
    cases={'pristine':['pristine_h11','pristine_h2','default_deny','deny_sentinel'],
           'baseline':['http11_route','http2_route','wrong_trust','wrong_identity','wrong_trust_sentinel','wrong_identity_sentinel'],
           'mtls':['valid_client','missing_client','wrong_client','missing_client_sentinel','wrong_client_sentinel']}
    for phase,names in cases.items():
        for name in names:
            for artifact in ['exit.code','stderr','metrics','headers','body','context','target','arguments','class']:
                required.add(f'cases/{phase}/{name}/{artifact}')
    for name in ['pristine_h11','pristine_h2']:
        required.add(f'cases/pristine/{name}/origin.delta')
    for artifact in ['origin.before','origin.after','origin.delta','nonce.txt']:
        required.add('cases/pristine/default_deny/'+artifact)
    for phase,names in [('baseline',['wrong_trust','wrong_identity']),('mtls',['missing_client','wrong_client'])]:
        for name in names:
            for artifact in ['origin.before','origin.after','origin.delta','nonce.txt']:
                required.add(f'cases/{phase}/{name}/{artifact}')
    complete=complete and required<=seen
    status=JOB/'evidence/guest/status.txt'
    complete=bool(complete and status.exists() and status.read_text()==
                  'native_cases=passed; product_gates=not-run; beta_pledged=false\nscript_exit=0\n')
    put(JOB/'evidence/guest-custody.json',{'files':files,'complete_marker':complete,
        'missing_artifacts':sorted(required-seen),'not_acceptance':True,'console_sha256':sha(path)})
    assert complete,'Native run failed/inconclusive or custody incomplete; VM exit is not case success'


def run_guest(approval):
    digest=verify_packet(approval);state=load(JOB/'state.json')
    assert state['packet_manifest_sha256']==digest and state['prepared'] and not state['launched']
    limits_ok(state)
    state.update(phase='admitting',coordinator_pid=os.getpid(),coordinator_birth=process(os.getpid())['birth'])
    put(JOB/'state.json',state)
    lock=(JOB/'control/one-guest.lock').open('x');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for name,digest in state['input_hashes'].items():assert sha(JOB/'inputs'/name)==digest
    pins=load(PACKET/'inputs.json');qemu=pins['tools']['qemu'];assert sha(qemu['path'])==qemu['sha256']
    put(JOB/'evidence/capacity-launch.json',capacity())
    state.update(launched=True,phase='running',coordinator_pid=os.getpid(),coordinator_birth=process(os.getpid())['birth']);put(JOB/'state.json',state)
    disk=JOB/'run/guest.raw'
    with disk.open('xb') as stream:stream.truncate(8589934592)
    argv=[qemu['path'],'-name','vectivium-b1-v1','-machine','virt-11.1','-accel','hvf','-cpu','host','-smp','1','-m','1024',
          '-nodefaults','-no-user-config','-nic','none','-display','none','-monitor','none','-serial','stdio',
          '-drive',f'if=pflash,format=raw,readonly=on,file={JOB}/inputs/edk2-aarch64-code.fd',
          '-drive',f'if=pflash,format=raw,file={JOB}/inputs/edk2-arm-vars.fd',
          '-drive',f'if=none,id=os,format=raw,file={disk}','-device','virtio-blk-pci,drive=os',
          '-device','virtio-scsi-pci,id=scsi',
          '-drive',f'if=none,id=install,format=raw,media=cdrom,readonly=on,file={JOB}/inputs/install79.iso','-device','scsi-cd,drive=install,bus=scsi.0',
          '-drive',f'if=none,id=payload,format=raw,media=cdrom,readonly=on,file={JOB}/inputs/payload.iso','-device','scsi-cd,drive=payload,bus=scsi.0']
    observed = run_finalizers([('command', lambda: command(state,'qemu',argv,interactive=True)),
                               ('custody', collect_serial)])
    put(JOB/'evidence/native-finalizers.json',observed)
    if observed['errors']: raise CustodyError('Native attempt failed: '+repr(observed['errors']))


def request_cancel(reason):
    try:
        with (JOB/'cancel.json').open('x') as stream:
            json.dump({'reason':reason,'at':time.time()},stream);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    except FileExistsError:
        assert load(JOB/'cancel.json')['reason'], 'Invalid prior cancellation'
    descriptor=os.open(JOB,os.O_RDONLY)
    try: os.fsync(descriptor)
    finally: os.close(descriptor)


def owns_active_job():
    # A failed prepare collision or rejected approval never cleans another job.
    try:
        state=load(JOB/'state.json');row=process(os.getpid())
        return state['coordinator_pid']==os.getpid() and row and state['coordinator_birth']==row['birth']
    except (OSError,ValueError,KeyError):return False


def finish(reason='operator-finish'):
    if not JOB.exists():return
    with (JOB/'control/cleanup.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        finish_locked(reason)


def observe_handles(state, iteration):
    """Retain finite raw selector/identity evidence before any logical removal."""
    receipt = {'iteration': iteration, 'queries': [], 'selectors': [],
               'errors': [], 'global_coverage_claimed': False}
    def query(argv):
        remaining = min(state['deadline_monotonic'] - time.monotonic(),
                        state['deadline_unix'] - time.time(), 10)
        if remaining <= 0: raise CustodyError('Original cleanup deadline')
        started = time.time()
        try:
            result = subprocess.run(argv, capture_output=True, timeout=remaining,
                env=environment(BASE), close_fds=True, start_new_session=True)
        except subprocess.TimeoutExpired as error:
            from types import SimpleNamespace
            result = SimpleNamespace(returncode=None, stdout=error.stdout or b'', stderr=error.stderr or b'')
            receipt['queries'].append({**raw_record(result, argv), 'started_unix': started,
                'finished_unix': time.time(), 'timed_out': True})
            raise CustodyError('Handle observer query timed out') from error
        except OSError as error:
            receipt['queries'].append({'argv': argv, 'started_unix': started,
                'finished_unix': time.time(), 'exit_code': None, 'raw_complete': False,
                'launch_error': {'type': type(error).__name__, 'errno': error.errno}})
            raise CustodyError('Handle observer query failed') from error
        receipt['queries'].append({**raw_record(result, argv), 'started_unix': started,
            'finished_unix': time.time(), 'timed_out': False})
        return result
    try:
        argv = ['/bin/ps', '-axo', 'pid=,lstart=,pgid=']
        before_result = query(argv)
        if before_result.returncode or before_result.stderr: raise CustodyError('Pre-handle identity query failed')
        before = process_identities(before_result.stdout)
        pending = []
        for name in ('inputs', 'work', 'run'):
            target = JOB/name
            if not target.exists(): continue
            assert target.parent == JOB and not target.is_symlink()
            argv = ['/usr/sbin/lsof', '-nP', '-F', 'pftDin', '+D', str(target)]
            pending.append((query(argv), argv))
        after_result = query(['/bin/ps', '-axo', 'pid=,lstart=,pgid='])
        if after_result.returncode or after_result.stderr: raise CustodyError('Post-handle identity query failed')
        after = process_identities(after_result.stdout)
        receipt['selectors'] = [handle_receipt(result, argv, before, after) for result, argv in pending]
        receipt['available_subtree_no_match'] = bool(pending) and all(
            item['available_no_match'] for item in receipt['selectors'])
    except BaseException as error:
        receipt['errors'].append({'type': type(error).__name__, 'error': str(error)})
        receipt['available_subtree_no_match'] = False
    # Persistence is a gate: failure leaves all disposable paths quarantined.
    put(JOB/'evidence'/('handles-'+str(iteration)+'.json'), receipt)
    if receipt['errors']: raise CustodyError('Handle evidence incomplete; quarantine')
    return receipt['available_subtree_no_match']


def finish_locked(reason):
    state=load(JOB/'state.json')
    if state['finished']:return
    request_cancel(reason)
    state.update(phase='cleaning',coordinator_pid=os.getpid(),coordinator_birth=process(os.getpid())['birth'])
    records=[]
    def stop_record(path):
        owner=load(path)
        if 'argv' not in owner or owner.get('completed'):return
        terminate(owner)
        end=time.monotonic()+10
        while group(owner['pid']) and time.monotonic()<end:time.sleep(.1)
        if group(owner['pid']):raise CustodyError('Worker group remains; quarantine')
        records.append({'pid':owner['pid'],'observed_group_absent':True})
    actions=[('phase_record',lambda:put(JOB/'state.json',state))]
    actions.extend((p.name,lambda path=p:stop_record(path)) for p in (JOB/'control').glob('*.json'))
    observed=run_finalizers(actions)
    put(JOB/'evidence/cleanup-attempt.json',observed)
    if observed['errors']:raise CustodyError('Cleanup observation failed: '+repr(observed['errors']))
    # Do not touch unrelated processes. Observe current ownership and handles independently.
    unrelated=[]
    initial=JOB/'evidence/capacity-initial.json'
    if initial.exists():
        for old in load(initial)['unrelated_vms']:
            row=process(old['pid'])
            unrelated.append({**old,'same_birth_present':bool(row and row['birth']==old['birth'])})
    handles=False
    for iteration in range(20):
        handles=observe_handles(state, iteration)
        if handles:break
        time.sleep(.1)
    assert handles,'Open disposable handles or incomplete observation; quarantine'
    # The caller has closed its streams; guardian observers run from the packet,
    # keep no job file open, and exit when this durable finished state appears.
    removed=[]
    for name in ['inputs','work','run']:
        target=JOB/name
        assert target.parent==JOB and not target.is_symlink()
        if target.exists():shutil.rmtree(target)
        assert not target.exists();removed.append(str(target))
    state.update(finished=True,phase='finished',finished_at=time.time());put(JOB/'state.json',state)
    put(JOB/'evidence/cleanup.json',{'reason':reason,'workers':records,'available_subtree_no_match_before_removal':True,
        'global_handle_absence_claimed':False,'handle_receipt':'handles-'+str(iteration)+'.json',
        'removed_paths':removed,'observed_absent':True,'guest_keys':'Unlinked with owned guest disk; no secure-erasure claim',
        'unrelated_vms':unrelated,'deadline_met':time.time()<state['deadline_unix'],
        'observer':'Fresh host checks within trusted coordinator/job guardian; no independent human attestation',
        'remaining_guardian':'Job guardian observes finished and exits; caller must observe its absence after return'})


def main():
    if sys.flags.optimize:raise RuntimeError('Python optimization disables validation; forbidden')
    if len(sys.argv)>1 and sys.argv[1]=='_worker':worker(sys.argv[2]);return
    if len(sys.argv)>1 and sys.argv[1]=='_watch':watchdog(sys.argv[2]);return
    if len(sys.argv)>1 and sys.argv[1]=='_jobwatch':jobwatch();return
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','run','finish']);parser.add_argument('--approval',required=True,type=Path)
    args=parser.parse_args();started=(time.time(),time.monotonic());approval=load(args.approval)
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cancel)
    try:
        if args.action=='prepare':prepare(approval,started)
        elif args.action=='run':run_guest(approval)
        else:verify_packet(approval, dispatch=False);finish()
    except BaseException:
        # Cleanup remains necessary on ordinary errors/cancellation. On SIGKILL,
        # in-group guardians can stop their reserved group; external recovery quarantines uncertainty.
        for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,signal.SIG_IGN)
        try:
            if owns_active_job():finish('coordinator-error')
        except BaseException as error:
            if (JOB/'evidence').exists():put(JOB/'evidence/quarantine.json',{'error':str(error),'cleanup_confirmed':False})
        raise
    finally:
        if args.action=='run' and owns_active_job():
            for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,signal.SIG_IGN)
            finish('run-completed-or-stopped')


if __name__=='__main__':main()
