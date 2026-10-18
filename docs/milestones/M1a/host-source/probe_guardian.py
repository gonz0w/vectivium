"""Trusted functional-fixture guardian; no claim of hostile-worker isolation."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

def observe(pid):
    result=subprocess.run(['/bin/ps','-p',str(pid),'-o','lstart=','-o','rss=','-o','command='],capture_output=True,text=True,timeout=5)
    return result.stdout.strip() if result.returncode==0 else ''

def owned(row, owner):
    return bool(row) and row.startswith(owner['birth']) and owner['marker'] in row

def terminate(owner, reason):
    row=observe(owner['pid'])
    if not row:
        return {'reason':reason,'already_exited':True,'signal_sent':False}
    if not owned(row,owner) or os.getpgid(owner['pid']) != owner['pid']:
        return {'reason':reason,'ownership_refused':True,'signal_sent':False}
    os.killpg(owner['pid'],signal.SIGTERM)
    end=time.monotonic()+10
    while time.monotonic()<end:
        row=observe(owner['pid'])
        if not row: break
        time.sleep(.2)
    if row and owned(row,owner):
        os.killpg(owner['pid'],signal.SIGKILL)
    return {'reason':reason,'signal_sent':True,'final_observation':observe(owner['pid'])}

def main():
    job=Path(sys.argv[1]).resolve()
    owner=json.loads((job/'run/owner.json').read_text())
    result={'guardian_pid':os.getpid(),'max_rss_kib':0,'hard_memory_isolation':False}
    while True:
        row=observe(owner['pid'])
        if not row:
            result.update(reason='owned_process_exited',observed_process_absent=True); break
        if not owned(row,owner):
            result.update(reason='ownership_changed',observed_process_absent=False); break
        fields=row.split()
        rss=int(fields[5]); result['max_rss_kib']=max(result['max_rss_kib'],rss)
        reason=None
        if time.monotonic()>=owner.get('deadline_monotonic',float('inf')) or time.time()>=owner['deadline_unix']: reason='deadline'
        elif not observe(owner['supervisor_pid']): reason='supervisor_disappeared'
        elif rss>owner.get('rss_limit_kib',4194304): reason='rss_abort_threshold'
        if reason:
            result.update(terminate(owner,reason))
            result['observed_process_absent']=not observe(owner['pid'])
            break
        time.sleep(.5)
    (job/'evidence/guardian.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__': main()
