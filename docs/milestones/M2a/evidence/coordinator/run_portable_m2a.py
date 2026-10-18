"""One bounded source-only regression process in a temporary Mac sandbox."""
from datetime import datetime, timezone
import hashlib
import json
import os
import resource
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

B=Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
SOURCE=B/'m2a-candidate'
ROOT=B/'portable-m2a'
GO=Path('/opt/homebrew/Cellar/go/1.27.0/libexec/bin/go')
mode=sys.argv[1]
assert mode in ['red','red-runtime-fix','green','review-fix','final']
ROOT.mkdir(exist_ok=True,mode=0o700)
job=ROOT/mode
assert not job.exists(), 'Inspect previous outcome; do not overwrite run evidence'
job.mkdir(mode=0o700)
run=job/'run'; run.mkdir(mode=0o700)
for d in ['home','tmp','cache','gopath','source']:(run/d).mkdir(mode=0o700)
# Freeze only the candidate's source; signed/remote authority never enters this job.
assert all(not p.is_symlink() for p in SOURCE.rglob('*'))
shutil.copytree(SOURCE,run/'source',dirs_exist_ok=True)
outside=job/'outside-canary'; outside.write_text('synthetic forbidden value')
profile=job/'profile.sb'
profile.write_text('''(version 1)
(deny default)
(allow process-fork)
(allow process-exec (subpath "/opt/homebrew/Cellar/go/1.27.0/libexec") (subpath "/usr/bin") (subpath "/bin") (subpath "'''+str(run)+'''") )
(allow sysctl-read)
(allow file-read* (subpath "/System") (subpath "/usr") (subpath "/bin") (subpath "/sbin") (subpath "/Library/Apple") (subpath "/private/var/db/dyld") (subpath "/private/var/db/timezone") (subpath "/opt/homebrew/Cellar/go/1.27.0/libexec") (subpath "'''+str(run)+'''") )
(allow file-read-metadata)
(allow file-test-existence)
(allow file-read* (literal "/"))
(allow file-map-executable (subpath "/System") (subpath "/usr") (subpath "/opt/homebrew/Cellar/go/1.27.0/libexec") (subpath "'''+str(run)+'''") )
(allow file-read* file-write* (literal "/dev/null"))
(allow file-read* (literal "/dev/random") (literal "/dev/urandom"))
(allow file-write* (subpath "'''+str(run/'home')+'''") (subpath "'''+str(run/'tmp')+'''") (subpath "'''+str(run/'cache')+'''") (subpath "'''+str(run/'gopath')+'''") )
''')
env={'PATH':str(GO.parent)+':/usr/bin:/bin','HOME':str(run/'home'),'TMPDIR':str(run/'tmp'),
     'GOCACHE':str(run/'cache'),'GOPATH':str(run/'gopath'),'GOROOT':str(GO.parent.parent),
     'GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOENV':'off','GOWORK':'off',
     'CGO_ENABLED':'0','GOMAXPROCS':'2','LC_ALL':'C','LANG':'C'}
record={'mode':mode,'started_at':datetime.now(timezone.utc).isoformat(),'go_sha256':hashlib.sha256(GO.read_bytes()).hexdigest(),
        'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'environment':env,'operations':[],
        'limits':{'wall_seconds':300,'gomaxprocs':2,'source_write':False,'network':False,'aggregate_output_abort_bytes':1073741824,'per_file_bytes':67108864,'per_process_cpu_seconds':120,'per_process_fds':256,'hard_memory_isolation':False},
        'scope':'Explicit source-only portable tests; no general hostile-worker or native qualification',
        'source_files':{str(p.relative_to(run/'source')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (run/'source').rglob('*') if p.is_file()}}
deadline=time.monotonic()+300
record['deadline_utc']=datetime.fromtimestamp(time.time()+300,timezone.utc).isoformat()
(job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
active=None
def stop(signum,frame):
    raise RuntimeError('Portable coordinator interrupted')
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)

def group_rows(pid):
    rows=subprocess.check_output(['/bin/ps','-axo','pid=,pgid=,lstart=,comm='],text=True)
    return [line.strip() for line in rows.splitlines() if int(line.split()[1])==pid]

def owned_cleanup(pid,birth):
    rows=group_rows(pid)
    leader=[r for r in rows if int(r.split()[0])==pid]
    if leader and ' '.join(leader[0].split()[2:7])!=birth:
        raise RuntimeError('Process birth changed; refusing signal')
    if rows:
        os.killpg(pid,signal.SIGTERM)
        end=time.monotonic()+3
        while group_rows(pid) and time.monotonic()<end:time.sleep(.1)
        if group_rows(pid):os.killpg(pid,signal.SIGKILL)
    if active is not None and active.pid==pid:
        try:active.wait(timeout=3)
        except subprocess.TimeoutExpired:raise RuntimeError('Owned process could not be reaped')
    end=time.monotonic()+3
    while group_rows(pid) and time.monotonic()<end:time.sleep(.1)
    remaining=group_rows(pid)
    if remaining:raise RuntimeError('Owned process group remains; quarantine')
    return {'pgid':pid,'observed_absent':True}

def output_bytes():
    size=0
    for p in job.rglob('*'):
        try:
            if p.is_file():size+=p.stat().st_size
        except FileNotFoundError:pass
    return size

def execute(argv,label,expected=0):
    global active
    log=job/(label+'.log')
    # A fresh session allows timeout cleanup of this job's exact descendants only.
    with log.open('wb') as out:
        def limits():
            # Go 1.27 internal/fuzz uses a 100 MiB shared-memory file per worker.
            file_limit=134217728 if label=='fuzz' else 67108864
            resource.setrlimit(resource.RLIMIT_FSIZE,(file_limit,file_limit))
            resource.setrlimit(resource.RLIMIT_CPU,(120,120))
            resource.setrlimit(resource.RLIMIT_NOFILE,(256,256))
        active=subprocess.Popen(['/usr/bin/sandbox-exec','-f',str(profile),*argv],cwd=run/'source',env=env,
                                stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                                close_fds=True,start_new_session=True,preexec_fn=limits)
        pid=active.pid
        birth=' '.join(subprocess.run(['/bin/ps','-p',str(pid),'-o','lstart='],capture_output=True,text=True).stdout.split())
        assert birth or not group_rows(pid), 'No birth identity for live process group'
        operation={'label':label,'argv':argv,'pid':pid,'birth':birth,'state':'launched','per_file_limit':134217728 if label=='fuzz' else 67108864}
        record['operations'].append(operation)
        (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
        exceeded=None
        try:
            while active.poll() is None:
                if time.monotonic()>deadline:exceeded='timeout';break
                if output_bytes()>1073741824:exceeded='output_abort';break
                time.sleep(.5)
            code=exceeded if exceeded else active.wait()
        finally:
            operation['cleanup']=owned_cleanup(pid,birth)
            operation['state']='reaped-and-group-absent'
            (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
    operation.update(exit_code=code,log_sha256=hashlib.file_digest(log.open('rb'),'sha256').hexdigest())
    (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
    print(label,code,flush=True)
    with log.open('rb') as stream:
        stream.seek(max(0,log.stat().st_size-8000));print(stream.read().decode(errors='replace'),flush=True)
    if code != expected: return False
    return True

# Canary source is coordinator-authored, separate from candidate tests.
canary=run/'source'/'boundary_canary.go'
canary.write_text('''package main
import("os";"net";"errors";"syscall";"fmt")
func denied(e error)bool{return errors.Is(e,syscall.EPERM)||errors.Is(e,syscall.EACCES)}
func main(){
 if _,e:=os.ReadFile("'''+str(outside)+'''");!denied(e){panic(fmt.Sprint("outside read: ",e))}
 if e:=os.WriteFile("'''+str(outside)+'''",[]byte("changed"),0600);!denied(e){panic(fmt.Sprint("outside write: ",e))}
 if e:=os.WriteFile("go.mod",[]byte("changed"),0600);!denied(e){panic(fmt.Sprint("source write: ",e))}
 c,e:=net.Dial("tcp","127.0.0.1:9");if c!=nil{c.Close()};if !denied(e){panic(fmt.Sprint("network: ",e))}
 fmt.Println("PASS synthetic outside-read/outside-write/source-write/network refusals")
}
''')
ok=False
try:
    ok=execute([str(GO),'run',str(canary)],'boundary')
    canary.unlink()
    if ok:
        expected=1 if mode.startswith('red') else 0
        ok=execute([str(GO),'test','-count=1','-timeout=60s','./...'],'test',expected)
        if not mode.startswith('red') and ok:ok=execute([str(GO),'vet','./...'],'vet')
        if not mode.startswith('red') and ok:ok=execute([str(GO),'test','-run=^$','-fuzz=FuzzCompile','-fuzztime=3s','-parallel=1','./internal/plan'],'fuzz')
        if not mode.startswith('red') and ok:ok=execute([str(GO.parent/'gofmt'),'-l','cmd','internal','tests'],'format') and not (job/'format.log').read_text().strip()
except BaseException as error:
    ok=False;record['error']=str(error)
finally:
    signal.signal(signal.SIGINT,signal.SIG_IGN);signal.signal(signal.SIGTERM,signal.SIG_IGN)
    remaining=[]
    for operation in record['operations']:
        try:operation['final_cleanup']=owned_cleanup(operation['pid'],operation['birth'])
        except BaseException as error:remaining.append(str(error))
    record.update(finished_at=datetime.now(timezone.utc).isoformat(),expected_checks_passed=ok,owned_groups_remaining=remaining)
    assert outside.read_text()=='synthetic forbidden value'
    if not remaining:
        shutil.rmtree(run);outside.unlink();record['owned_temp_removed']=not run.exists()
    else:record['quarantined']=True
    (job/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
raise SystemExit(0 if ok and not remaining else 1)
