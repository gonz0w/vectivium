"""Trusted bounded source-only mock-test envelope. No VM or product execution."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import sys
import time
import stat

BASE=Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
SOURCE=BASE/'d1-correction-candidate'
PYTHON=Path(sys.executable).resolve()
APP=PYTHON.parent.parent/'Resources/Python.app/Contents/MacOS/Python'
assert APP.is_file()
mode=sys.argv[1]
assert mode in ['first','review1','final','final2','final3','docs']
job=BASE/'d1-correction-offline'/mode
job.mkdir(parents=True,mode=0o700,exist_ok=False)
run=job/'run';run.mkdir(mode=0o700)
for name in ['home','tmp']:(run/name).mkdir(mode=0o700)
assert all(not p.is_symlink() for p in SOURCE.rglob('*'))
shutil.copytree(SOURCE,run/'source',ignore=shutil.ignore_patterns('.git'))
outside=job/'outside-canary';outside.write_text('synthetic forbidden value')
profile=job/'profile.sb'
profile.write_text('''(version 1)
(deny default)
(allow process-fork)
(allow process-exec (literal "/bin/sh") (literal "/bin/bash") (literal "/usr/bin/grep") (literal "/bin/cat") (literal "/bin/dd") (literal "/usr/bin/sed") (literal "/usr/bin/sort") (literal "/usr/bin/cmp") (literal "'''+str(PYTHON)+'''") (literal "'''+str(APP)+'''") (subpath "'''+str(run/'tmp')+'''") )
(allow sysctl-read)
(allow file-read* (subpath "/System") (subpath "/usr") (subpath "/bin") (subpath "/sbin") (subpath "/Library/Apple") (subpath "/private/var/db/dyld") (subpath "/private/var/db/timezone") (subpath "'''+str(PYTHON.parent.parent)+'''") (subpath "'''+str(run)+'''") )
(allow file-read-metadata)
(allow file-test-existence)
(allow file-read* (literal "/"))
(allow file-map-executable (subpath "/System") (subpath "/usr") (subpath "'''+str(PYTHON.parent.parent)+'''") )
(allow file-read* file-write* (literal "/dev/null"))
(allow file-read* (literal "/dev/random") (literal "/dev/urandom"))
(allow file-write* (subpath "'''+str(run/'tmp')+'''") (subpath "'''+str(run/'home')+'''") )
''')
worker=run/'worker.py'
worker.write_text('''import ast,os,resource,runpy,socket,subprocess,sys,unittest
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(90,90))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608))
for path in ['''+repr(str(outside))+''','/Users/cam/.ssh/bsdcloud_signing.pub','/Users/cam/DEV/Vectivium/README.md']:
    try:Path(path).read_bytes()
    except PermissionError:pass
    else:raise RuntimeError('File-read refusal canary failed: '+path)
for path in [Path(__file__).parent/'source/tools/ramdisk_discovery/host.py',Path('''+repr(str(outside))+''')]:
    try:path.open('ab').close()
    except PermissionError:pass
    else:raise RuntimeError('File-write refusal canary failed')
with socket.socket() as probe:
    try:probe.connect(('127.0.0.1',9))
    except PermissionError:pass
    else:raise RuntimeError('Network-connect refusal canary failed')
source=Path(__file__).parent/'source'
for path in list((source/'tools/ramdisk_discovery').glob('*.py'))+list((source/'tests/ramdisk_discovery').glob('*.py')):
    ast.parse(path.read_text(),filename=str(path))
for path in (source/'tools/ramdisk_discovery').glob('*.sh'):
    subprocess.run(['/bin/sh','-n',str(path)],check=True,timeout=5)
runpy.run_path(str(source/'tools/verify.py'),run_name='__main__')
sys.path.insert(0,str(source/'tools/ramdisk_discovery'))
suite=unittest.defaultTestLoader.discover(str(source/'tests/ramdisk_discovery'))
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
''')
env={'PATH':'/usr/bin:/bin','HOME':str(run/'home'),'TMPDIR':str(run/'tmp'),
     'LC_ALL':'C','LANG':'C','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'}
record={'started_at':datetime.now(timezone.utc).isoformat(),'mode':mode,'environment':env,
        'python':str(PYTHON),'python_sha256':hashlib.sha256(PYTHON.read_bytes()).hexdigest(),
        'python_app':str(APP),'python_app_sha256':hashlib.sha256(APP.read_bytes()).hexdigest(),
        'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),
        'source_files':{str(p.relative_to(run/'source')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (run/'source').rglob('*') if p.is_file()},
        'wall_seconds':300,'cpu_seconds_per_process':90,'fd_limit':64,'file_limit_bytes':8388608,
        'network':False,'native_or_product_execution':False,'hard_memory_isolation':False}
(job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
started=time.monotonic();child=None;birth=None
failure=None;cleanup_errors=[]
def interrupt(signum,frame):raise RuntimeError('Offline envelope interrupted')
for sig in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(sig,interrupt)
def rows():
    output=subprocess.run(['/bin/ps','-axo','pid=,pgid=,lstart=,stat=,comm='],capture_output=True,text=True,timeout=5)
    if output.returncode or output.stderr:raise RuntimeError('Unknown process observation')
    result=[]
    for line in output.stdout.splitlines():
        fields=line.split(None,8)
        if len(fields)!=9:raise RuntimeError('Malformed process observation')
        if int(fields[1])==child.pid:result.append(dict(pid=int(fields[0]),pgid=int(fields[1]),birth=' '.join(fields[2:7]),state=fields[7]))
    return result
def observe():
    child.poll()  # reap own exited child before reconciling the group
    current=rows()
    leader=next((r for r in current if r['pid']==child.pid),None)
    if leader and (birth is None or leader['birth']!=birth):raise RuntimeError('Reused group leader; quarantine')
    return current
def temporary_bytes():
    # TemporaryDirectory teardown may remove an entry between enumeration and
    # lstat. Count existing regular files from one observation; only absence is
    # tolerated. This sampled aggregate watchdog is not a filesystem quota.
    total=0
    for path in run.rglob('*'):
        try:info=path.lstat()
        except FileNotFoundError:continue
        # A negative fixture deliberately creates a symlink. Count its bytes
        # without following it; the worker's file boundary remains unchanged.
        if stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):total+=info.st_size
    return total
try:
    with (job/'tests.log').open('xb') as log:
        child=subprocess.Popen(['/usr/bin/sandbox-exec','-f',str(profile),str(PYTHON),'-I','-B',str(worker)],
            cwd=run,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        current=rows();leader=next((r for r in current if r['pid']==child.pid),None)
        birth=None if leader is None else leader['birth']
        record.update(worker_pid=child.pid,worker_birth=birth)
        (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
        while child.poll() is None:
            if time.monotonic()-started>=240:raise RuntimeError('Offline work deadline')
            if temporary_bytes()>67108864:raise RuntimeError('Aggregate temp bound')
            if (job/'tests.log').stat().st_size>8388608:raise RuntimeError('Log bound')
            time.sleep(.1)
        record['exit_code']=child.wait(timeout=2)
except BaseException as error:
    failure=error;record['failure']={'type':type(error).__name__,'error':str(error)}
finally:
    for sig in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]:signal.signal(sig,signal.SIG_IGN)
    if child is not None:
        try:
            for sig in [signal.SIGTERM,signal.SIGKILL]:
                current=observe()
                if not current:break
                if any(not r['state'].startswith('Z') for r in current):
                    try:os.killpg(child.pid,sig)
                    except ProcessLookupError:
                        if observe():raise RuntimeError('Signal observation disagreed')
                end=time.monotonic()+5
                while observe() and time.monotonic()<end:time.sleep(.1)
            record['remaining_group']=observe()
            if record['remaining_group']:raise RuntimeError('Owned group remains')
            child.wait(timeout=2)
        except BaseException as error:cleanup_errors.append(str(error))
    record['cleanup_errors']=cleanup_errors
    record['elapsed_seconds']=time.monotonic()-started
    record['log_sha256']=hashlib.sha256((job/'tests.log').read_bytes()).hexdigest()
    if not cleanup_errors:
        try:shutil.rmtree(run)
        except BaseException as error:cleanup_errors.append(str(error))
    record['cleanup_confirmed']=not cleanup_errors
    record['run_path_absent']=not run.exists()
    (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record.get(k) for k in ['mode','exit_code','failure','elapsed_seconds','cleanup_confirmed','run_path_absent']}))
print((job/'tests.log').read_text()[-14000:])
if failure is not None:raise failure
if cleanup_errors:raise RuntimeError('Offline cleanup quarantined: '+repr(cleanup_errors))
raise SystemExit(record.get('exit_code',1))
