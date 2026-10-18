"""One fixed, approved offline ARM64/HVF guest with bounded console custody."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import termios
import time
from probe_guardian import observe, terminate

BASE=Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
JOB=BASE/'probe-arm64-m1a'
meta=json.loads((JOB/'evidence/input-validation.json').read_text())
assert meta['input_validation_complete'] is True
assert time.time()<meta['deadline_unix']-900
assert (JOB/'evidence/capacity-admission.json').is_file()
repair='--preboot-repair' in sys.argv
if repair:
    previous=json.loads((JOB/'evidence/launch.json').read_text())
    oldowner=json.loads((JOB/'run/owner.json').read_text())
    assert previous['exit_code']==1 and previous['process_absent'] is True
    assert b'no function defined to set boot device list for this architecture' in (JOB/'evidence/console-redacted.log').read_bytes()
    assert not observe(oldowner['pid']) and (JOB/'run/guest.raw').stat().st_blocks==0
    assert not (JOB/'evidence/launch-attempt1.json').exists(), 'Only one classified preboot correction'
    for source,destination in [('evidence/launch.json','evidence/launch-attempt1.json'),
                               ('evidence/guardian.json','evidence/guardian-attempt1.json'),
                               ('evidence/console-redacted.log','evidence/console-attempt1.log'),
                               ('run/owner.json','evidence/owner-attempt1.json')]:
        (JOB/source).rename(JOB/destination)
    lock=(JOB/'run/one-fixture.lock').open('r+')
else:
    assert not (JOB/'run/owner.json').exists(), 'No duplicate/reinitialized fixture'
    lock=(JOB/'run/one-fixture.lock').open('x')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
qemu=Path(meta['qemu']['path'])
assert hashlib.sha256(qemu.read_bytes()).hexdigest()==meta['qemu']['sha256']
for name in ['edk2-aarch64-code.fd','edk2-arm-vars.fd']:
    assert hashlib.sha256((JOB/'inputs'/name).read_bytes()).hexdigest()==meta[name]['sha256']
assert sum(p.stat().st_size for p in (JOB/'inputs').rglob('*') if p.is_file())<=1073741824
disk=JOB/'run/guest.raw'
if not repair:
    with disk.open('xb') as f: f.truncate(8*1024**3)
argv=[str(qemu),'-name','vectivium-approved-m1a','-machine','virt-11.1','-accel','hvf',
      '-cpu','host','-smp','1','-m','1024','-nodefaults','-no-user-config','-nic','none',
      '-display','none','-monitor','none','-serial','stdio',
      '-drive',f'if=pflash,format=raw,readonly=on,file={JOB}/inputs/edk2-aarch64-code.fd',
      '-drive',f'if=pflash,format=raw,file={JOB}/inputs/edk2-arm-vars.fd',
      '-drive',f'if=none,id=os,format=raw,file={disk}', '-device','virtio-blk-pci,drive=os',
      '-device','virtio-scsi-pci,id=scsi',
      '-drive',f'if=none,id=install,format=raw,media=cdrom,readonly=on,file={JOB}/inputs/install79.iso',
      '-device','scsi-cd,drive=install,bus=scsi.0',
      '-drive',f'if=none,id=payload,format=raw,media=cdrom,readonly=on,file={JOB}/inputs/payload.iso',
      '-device','scsi-cd,drive=payload,bus=scsi.0']
env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':str(JOB/'run'),'TMPDIR':str(JOB/'run'),
     'LANG':'C','LC_ALL':'C'}
receipt={'argv':argv,'environment':env,'started_at':time.time(),'trusted_functional_only':True,
         'untrusted_worker_qualified':False,'performance_qualified':False,
         'classified_preboot_correction':repair,
         'supervisor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(JOB/'evidence/launch.json').write_text(json.dumps(receipt,indent=2)+'\n')
process=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         env=env,close_fds=True,start_new_session=True)
birth=subprocess.check_output(['/bin/ps','-p',str(process.pid),'-o','lstart='],text=True).strip()
owner={'pid':process.pid,'birth':birth,'marker':str(JOB),'supervisor_pid':os.getpid(),
       'deadline_unix':meta['deadline_unix'],
       'deadline_monotonic':time.monotonic()+max(0,meta['deadline_unix']-time.time()),
       'rss_limit_kib':4194304}
(JOB/'run/owner.json').write_text(json.dumps(owner,indent=2)+'\n')
guardian=subprocess.Popen([sys.executable,str(BASE/'probe_guardian.py'),str(JOB)],env=env,
                          stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                          close_fds=True,start_new_session=True)
stopping=False
def stop(signum,frame):
    global stopping
    stopping=True
signal.signal(signal.SIGINT,stop); signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGHUP,stop)
selector=selectors.DefaultSelector()
selector.register(process.stdout,selectors.EVENT_READ,'guest')
selector.register(sys.stdin,selectors.EVENT_READ,'input')
settings=None
if os.isatty(sys.stdin.fileno()):
    settings=termios.tcgetattr(sys.stdin.fileno())
    changed=list(settings); changed[3] &= ~(termios.ECHO|termios.ICANON)
    termios.tcsetattr(sys.stdin.fileno(),termios.TCSANOW,changed)
total=0
log=(JOB/'evidence/console-redacted.log').open('wb')
reason='guest_exit'
try:
    while process.poll() is None:
        if stopping or time.time()>meta['deadline_unix']-900:
            reason='cancel_or_test_deadline'; break
        for key,mask in selector.select(.25):
            chunk=os.read(key.fileobj.fileno(),65536)
            if not chunk:
                if key.data=='input': selector.unregister(key.fileobj)
                continue
            if key.data=='input':
                process.stdin.write(chunk); process.stdin.flush()
            else:
                chunk=re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]',b'',chunk)
                chunk=bytes(c for c in chunk if c in [9,10,13] or 32<=c<127)
                chunk=chunk.replace(b'VectiviumProbeOnly',b'[REDACTED_SYNTHETIC_PASSWORD]')
                total+=len(chunk)
                if total>8*1024**2: reason='console_limit'; stopping=True; break
                log.write(chunk); log.flush()
                sys.stdout.buffer.write(chunk); sys.stdout.buffer.flush()
        if stopping: break
finally:
    if settings is not None: termios.tcsetattr(sys.stdin.fileno(),termios.TCSANOW,settings)
    if process.poll() is None: receipt['termination']=terminate(owner,reason)
    try: receipt['exit_code']=process.wait(timeout=15)
    except subprocess.TimeoutExpired: receipt['exit_code']='still-running'
    try: guardian.wait(timeout=5)
    except subprocess.TimeoutExpired:
        guardian.terminate(); guardian.wait(timeout=5)
    log.close()
    receipt.update(finished_at=time.time(),reason=reason,console_bytes=total,
                   process_absent=not observe(process.pid))
    (JOB/'evidence/launch.json').write_text(json.dumps(receipt,indent=2)+'\n')
