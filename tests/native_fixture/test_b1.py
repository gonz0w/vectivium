"""B1 offline invariants: real source functions, all native interfaces mocked."""
import json
import importlib.util
import hashlib
import re
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import host
import test_bootstrap_checks as mount_cases
PRINT=mount_cases.PRINT

ROOT=Path(__file__).resolve().parents[2]

class B1Tests(unittest.TestCase):
    def test_full_literal_d1v2_transport_and_corrupt_controls(self):
        path=ROOT/'tools/ramdisk_discovery/diagnostics.py'
        spec=importlib.util.spec_from_file_location('d1_diagnostics',path);diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)
        raw=(ROOT/'docs/milestones/M2a/B1/evidence/d1-v2-console.txt').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'27b27a5b082d013bda289e613a45bc6ae96ae5c6a3d4ba6f67d0df5ebc3b4a6e')
        text=raw.replace(b'\r',b'').decode('ascii');context=re.search(r'^D1_OBSERVATIONS_BEGIN ([a-f0-9]+)$',text,re.M)[1]
        self.assertEqual(len(diag.preflight(text,'device')+diag.preflight(text,'media')+diag.observations(text,context)),27)
        self.assertEqual(diag.framing_errors(text),[])
        for bad in [text.replace('D1_OBSERVATIONS_BEGIN','MISSING_BEGIN'),text.replace('D1_COMPLETE '+context,'D1_COMPLETE '+'f'*64),text+'D1_OBSERVATIONS_END\n',text[:text.index('D1_OBSERVATIONS_END')]]:
            with self.assertRaises(ValueError):diag.observations(bad,context)

    def test_no_listener_observation_refuses_failed_producer(self):
        shared='. "'+str(ROOT/'tools/native_fixture/guest_lifecycle.sh')+'"\nP=$TMPDIR\n'
        for data,status,ok in [('tcp 0 0 127.0.0.1.8443 *.* LISTEN',0,False),('no listener',0,True),('no listener',1,False)]:
            r=self.shell(shared+'netstat() { echo "'+data+'"; return '+str(status)+'; }; vx_listeners_absent\n')
            self.assertEqual(r.returncode==0,ok)

    def test_approval_window_single_use_and_exact_job(self):
        good=dict(approved_at_unix=100,launch_not_after_unix=604900,single_use=True,attempts_authorized=1,job_path=str(host.JOB))
        host.approval_window(good,100);host.approval_window(good,604899)
        for update,now in [({},99),({},604900),({'launch_not_after_unix':604901},101),({'approved_at_unix':True},101),({'single_use':False},101),({'attempts_authorized':2},101),({'job_path':'/other'},101)]:
            with self.subTest(update=update,now=now),self.assertRaises(AssertionError):host.approval_window({**good,**update},now)

    def test_literal_d1v2_mount_and_hostile_variants(self):
        record=json.loads((ROOT/'docs/milestones/M2a/B1/evidence/d1-v2-discovery.json').read_text())
        raw=next(r['data'] for r in record['records'] if r['record']=='D1_MOUNT_TABLE_BEGIN')+'\n'
        helper=mount_cases.MountTests()
        self.assertEqual(helper.run_check(raw).returncode,0)
        for bad in [raw.replace('local, read-only, norrip','local, norrip'),raw.replace('norrip','norrip, rw'),raw.replace('norrip','norrip, unknown'),raw+raw.splitlines()[-1]+'\n']:
            self.assertNotEqual(helper.run_check(bad).returncode,0)
        self.assertNotEqual(helper.run_check('/dev/sd0a on /mnt type ffs (local, norrip)\n','/dev/sd0a','/mnt','ffs','rw').returncode,0)

    def shell(self,text,env=None):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);p=root/'test.sh';p.write_text(text)
            return subprocess.run(['/bin/sh',str(p)],env={'PATH':'/usr/bin:/bin','HOME':str(root),'TMPDIR':str(root),'LC_ALL':'C',**(env or {})},capture_output=True,timeout=8)

    def test_syspatch_gate_uses_fixed_consumer_and_preserves_failure(self):
        for status,path in [(0,'/mnt/probe'),(1,'/mnt/probe'),(0,'/other')]:
            s=PRINT+'. "'+str(ROOT/'tools/native_fixture/installed_checks.sh')+'"\nsu() { printf "%s\\n" "$*"; return '+str(status)+'; }\nvx_syspatch_access '+path+'\n'
            r=self.shell(s);self.assertEqual(r.returncode==0,status==0 and path=='/mnt/probe')
            if path=='/other':self.assertEqual(r.stdout,b'')
            else:self.assertIn(b'_syspatch -c',r.stdout)

    def test_budget_and_absence_fail_on_producer_unknown_or_surviving_daemon(self):
        shared='. "'+str(ROOT/'tools/native_fixture/guest_lifecycle.sh')+'"\n'
        for size,count,status,ok in [(131072,16,0,True),(131073,1,0,False),(1,17,0,False),(1,1,1,False)]:
            s=shared+'du() { echo "'+str(size)+' /probe"; }; ps() { '+"printf 'httpd\\n'; "*count+'return '+str(status)+'; }; vx_guest_budget /probe\n'
            self.assertEqual(self.shell(s).returncode==0,ok)
        for body,ok in [('echo ksh',True),('echo httpd',False),('echo \"    httpd    \"',False),('echo /usr/local/sbin/haproxy',False),('echo ksh; return 1',False)]:
            self.assertEqual(self.shell(shared+'ps() { '+body+'; }; vx_daemons_absent\n').returncode==0,ok)

    def test_readiness_requires_actual_listener_and_live_owner(self):
        shared='. "'+str(ROOT/'tools/native_fixture/guest_lifecycle.sh')+'"\n'
        for row,status,alive,ok in [('tcp 0 0 127.0.0.1.8443 *.* LISTEN',0,0,True),('tcp 0 0 0.0.0.0.8443 *.* LISTEN',0,0,False),('tcp 0 0 127.0.0.1.8443 *.* LISTEN',1,0,False),('tcp 0 0 127.0.0.1.8443 *.* LISTEN',0,1,False)]:
            s=shared+'sleep() { :; }; kill() { return '+str(alive)+'; }; netstat() { echo "'+row+'"; return '+str(status)+'; }; vx_proxy_ready 123\n'
            self.assertEqual(self.shell(s).returncode==0,ok)

    def test_each_platform_producer_failure_stops_readback(self):
        shared='. "'+str(ROOT/'tools/native_fixture/guest_lifecycle.sh')+'"\n'
        values={'uname':'OpenBSD fixture 7.9 GENERIC#16 arm64','syspatch':'001_test','pkg_info':'haproxy-3.2.15','haproxy':'Feature list : +OPENSSL +PCRE2','curl':'curl8.19.0','ldd':'libssl.so.1 libcrypto.so.1','ifconfig':'lo0:'}
        for failed in ['',*values]:
            script=shared
            for name,value in values.items():script+=name+'() { echo "'+value+'"; return '+('1' if failed==name else '0')+'; };\n'
            script+='ps() { echo ksh; }; vx_native_readback\n'
            # Force all file output into owned mock TMPDIR, never repository cwd.
            script='cd "$TMPDIR"\n'+script
            self.assertEqual(self.shell(script).returncode==0,not failed)

    def test_origin_negative_window_needs_sentinel_and_refuses_forwarding(self):
        for forwarded,sentinel,ok in [(False,True,True),(True,True,False),(False,False,False),('grep-error',True,False)]:
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory);(root/'origin').write_text('');(root/'cases').mkdir()
                s='. "'+str(ROOT/'tests/native/probe_oracles.sh')+'"\nP=/unused\nVX_CONTEXT=ctx\nVX_EVIDENCE="'+str(root/'cases')+'"\nVX_ORIGIN_LOG="'+str(root/'origin')+'"\n'
                s+='vx_negative() { mkdir "$VX_EVIDENCE/$1"; '+('echo "GET /index.txt?n1=ctx-wrong HTTP/1.1" >> "$VX_ORIGIN_LOG"; ' if forwarded is True else '')+'return 0; }\n'
                s+=('grep() { case "$*" in *"ctx-wrong HTTP/"*) echo B1_GREP_ERROR >&2; return 2;; *) /usr/bin/grep "$@";; esac; };\n' if forwarded=='grep-error' else '')
                s+='vx_positive() { '+('echo "GET /index.txt?n1=ctx-wrong-sentinel HTTP/1.1" >> "$VX_ORIGIN_LOG"; ' if sentinel else '')+'return 0; }; sleep() { :; }; vx_negative_origin wrong ignored ignored\n'
                r=self.shell(s);self.assertEqual(r.returncode==0,ok,r.stderr)
                if forwarded=='grep-error':self.assertIn(b'B1_GREP_ERROR',r.stderr)
