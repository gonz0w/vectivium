"""Behavioral host guard checks with tiny owned dummy processes, never a VM."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from probe_guardian import observe, owned, terminate

results=[]
with tempfile.TemporaryDirectory(prefix='vectivium-guard-',dir='/tmp') as root:
    child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(15)',root],start_new_session=True)
    other=subprocess.Popen([sys.executable,'-c','import time;time.sleep(15)','unrelated-positive-control'],start_new_session=True)
    try:
        birth=subprocess.check_output(['/bin/ps','-p',str(child.pid),'-o','lstart='],text=True).strip()
        owner={'pid':child.pid,'birth':birth,'marker':root}
        assert owned(observe(child.pid),owner)
        refused=terminate({**owner,'marker':root+'/wrong'},'negative-owner-control')
        assert refused['ownership_refused'] and child.poll() is None and other.poll() is None
        result=terminate(owner,'owned-cleanup-test')
        child.wait(timeout=2)
        assert child.poll() is not None and other.poll() is None
        results.append({'case':'wrong owner refused; exact owned child terminated; unrelated child preserved','passed':True})
    finally:
        for p in [child,other]:
            if p.poll() is None: p.terminate()
            p.wait(timeout=2)
print(json.dumps({'lifecycle_checks':results,'no_vm_started':True},indent=2))

for case,limit,seconds in [('deadline',4194304,1),('rss_abort_threshold',1,30)]:
    with tempfile.TemporaryDirectory(prefix='vectivium-bound-',dir='/tmp') as root:
        job=Path(root); (job/'run').mkdir(); (job/'evidence').mkdir()
        child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)',root],start_new_session=True)
        birth=subprocess.check_output(['/bin/ps','-p',str(child.pid),'-o','lstart='],text=True).strip()
        owner={'pid':child.pid,'birth':birth,'marker':root,'supervisor_pid':os.getpid(),
               'deadline_unix':time.time()+seconds,'deadline_monotonic':time.monotonic()+seconds,
               'rss_limit_kib':limit}
        (job/'run/owner.json').write_text(json.dumps(owner))
        guard=subprocess.Popen([sys.executable,'probe_guardian.py',root])
        try:
            child.wait(timeout=5)
            guard.wait(timeout=5)
            result=json.loads((job/'evidence/guardian.json').read_text())
            assert result['reason']==case and result['observed_process_absent'] is True
            print(json.dumps({'case':case,'passed':True,'bounded_cleanup_observed':True}))
        finally:
            for p in [child,guard]:
                if p.poll() is None: p.terminate()
                p.wait(timeout=3)
