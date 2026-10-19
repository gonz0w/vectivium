"""Exercise real coordinator functions with all OS/process effects replaced."""
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
import host
from lifecycle import CustodyError


class Child:
    def __init__(self,pid):self.pid,self.returncode=pid,None;self.stdin=self.stdout=None
    def poll(self):return self.returncode
    def wait(self,timeout):self.returncode=0;return 0
    def terminate(self):self.returncode=0


class Binding:
    """Inject every kernel wait/signal while testing real host finalizers."""
    def __init__(self, child, pid): self.process, self.pid = child, pid
    def exited(self): return self.process.returncode is not None
    def stop_group(self, sig, ops):
        if self.process.returncode is None: self.process.returncode = -sig
    def reap(self, seconds=5, exact_stop=False): return self.process.wait(seconds)
    def retain_unresolved(self): pass


class HostTests(unittest.TestCase):
    def test_handle_receipt_precedes_scoped_removal_and_keeps_identity_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('control','evidence','inputs','work','run'):(root/name).mkdir()
            state=dict(finished=False,deadline_unix=time.time()+60,deadline_monotonic=time.monotonic()+60)
            host.put(root/'state.json',state)
            def query(argv,**kwargs):
                self.assertIn('pftDin',argv) if argv[0].endswith('lsof') else None
                raw=b'42 Mon Oct 19 12:00:00 2026 42\n' if argv[0]=='/bin/ps' else b''
                return subprocess.CompletedProcess(argv,0 if raw else 1,raw,b'')
            with patch.object(host,'JOB',root),patch.object(host,'request_cancel'), \
                 patch.object(host,'process',return_value=dict(birth='A')), \
                 patch.object(host.subprocess,'run',side_effect=query):
                host.finish_locked('injected-only')
            receipt=host.load(root/'evidence/handles-0.json')
            self.assertEqual(len(receipt['queries']),5)
            self.assertTrue(all(item['raw_complete'] for item in receipt['queries']))
            self.assertTrue(receipt['available_subtree_no_match'])
            self.assertFalse(receipt['global_coverage_claimed'])
            cleanup=host.load(root/'evidence/cleanup.json')
            self.assertFalse(cleanup['global_handle_absence_claimed'])
            self.assertTrue(all(not (root/name).exists() for name in ('inputs','work','run')))

    def test_handle_query_timeout_retains_partial_fields_and_cannot_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('control','evidence','inputs','work','run'):(root/name).mkdir()
            state=dict(finished=False,deadline_unix=time.time()+60,deadline_monotonic=time.monotonic()+60)
            host.put(root/'state.json',state)
            def query(argv,**kwargs):
                if argv[0]=='/bin/ps':return subprocess.CompletedProcess(argv,0,b'42 Mon Oct 19 12:00:00 2026 42\n',b'')
                raise subprocess.TimeoutExpired(argv,1,output=b'p42\nf3\ntREG\nD0x1\ni99\nn')
            with patch.object(host,'JOB',root),patch.object(host,'request_cancel'), \
                 patch.object(host,'process',return_value=dict(birth='A')), \
                 patch.object(host.subprocess,'run',side_effect=query):
                with self.assertRaises(CustodyError):host.finish_locked('injected-only')
            receipt=host.load(root/'evidence/handles-0.json')
            self.assertTrue(receipt['queries'][-1]['timed_out'])
            self.assertFalse(receipt['available_subtree_no_match'])
            self.assertTrue(all((root/name).exists() for name in ('inputs','work','run')))

    def test_guardian_readiness_follows_actual_membership_and_term_ignore(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'control').mkdir()
            path=root/'control/worker.json'
            owner=dict(pid=42,birth='W',guardian_pid=43,guardian_birth='G',session_id=7)
            host.put(path,owner); events=[]; original_put=host.put
            def put(path,data): events.append(path.suffix); original_put(path,data)
            def process(pid):
                return dict(pid=pid,birth='G' if pid==43 else 'W',pgid=42,
                            state='S' if pid==43 else 'Z',rss=1,command='owned')
            with patch.object(host.os,'getpid',return_value=43), \
                 patch.object(host.os,'getpgrp',return_value=42),patch.object(host.os,'getsid',return_value=7), \
                 patch.object(host.ProcessOps,'self_pid',return_value=43), \
                 patch.object(host.ProcessOps,'self_pgid',return_value=42), \
                 patch.object(host.ProcessOps,'self_sid',return_value=7), \
                 patch.object(host.signal,'signal',side_effect=lambda *a:events.append('ignore-term')), \
                 patch.object(host,'process',side_effect=process),patch.object(host,'put',side_effect=put), \
                 patch.object(host,'drain_group',return_value=dict(group_absent=False,pending_reap=[42])):
                host.watchdog(path)
            self.assertLess(events.index('ignore-term'),events.index('.ready'))
            ready=host.load(path.with_suffix('.ready'))
            self.assertEqual((ready['pid'],ready['owner_birth'],ready['pgid']),(43,'W',42))
            self.assertFalse(host.load(path.with_suffix('.watch.json'))['group_absent'])

    def test_external_jobwatch_cannot_signal_matching_live_coordinator(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'control').mkdir();(root/'evidence').mkdir()
            state=dict(finished=False,phase='running',coordinator_pid=99,
                       coordinator_birth='old',deadline_monotonic=0)
            with patch.object(host,'JOB',root),patch.object(host,'load',return_value=state), \
                 patch.object(host,'process',return_value=dict(birth='old',state='S')), \
                 patch.object(host,'limits_ok',side_effect=RuntimeError('cancel')), \
                 patch.object(host,'request_cancel'),patch.object(host.os,'kill') as kill, \
                 patch.object(host.os,'killpg') as killpg,patch.object(host,'finish') as finish:
                host.jobwatch();kill.assert_not_called();killpg.assert_not_called();finish.assert_not_called()
            self.assertTrue((root/'evidence/jobwatch-quarantine.json').exists())

    def test_guardian_drain_observation_failure_still_attempts_one_owned_stop(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'control').mkdir();path=root/'control/worker.json'
            owner=dict(pid=42,birth='W',guardian_pid=43,guardian_birth='G',session_id=7)
            host.put(path,owner);events=[];original_put=host.put
            def put(path,data):events.append(('write',path.suffix));original_put(path,data)
            def process(pid):return dict(pid=pid,birth='G' if pid==43 else 'W',pgid=42,
                state='S' if pid==43 else 'Z',rss=1,command='owned')
            with patch.object(host.os,'getpid',return_value=43),patch.object(host.os,'getpgrp',return_value=42), \
                 patch.object(host.os,'getsid',return_value=7),patch.object(host.signal,'signal'), \
                 patch.object(host.ProcessOps,'self_pid',return_value=43), \
                 patch.object(host.ProcessOps,'self_pgid',return_value=42), \
                 patch.object(host.ProcessOps,'self_sid',return_value=7), \
                 patch.object(host.ProcessOps,'signal_group',side_effect=lambda pid,sig:events.append(('signal',pid,sig))), \
                 patch.object(host,'process',side_effect=process),patch.object(host,'put',side_effect=put), \
                 patch.object(host,'drain_group',side_effect=OSError('PS unavailable')):
                host.watchdog(path)
            signals=[event for event in events if event[0]=='signal']
            self.assertEqual(signals,[('signal',42,host.signal.SIGKILL)])
            self.assertLess(events.index(('write','.json')),events.index(signals[0]))
            receipt=host.load(path.with_suffix('.watch.json'))
            self.assertFalse(receipt['group_absent']);self.assertTrue(receipt['cleanup']['errors'])
            self.assertTrue(receipt['fallback']['errors'])

    def test_public_payload_modes_are_explicit_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'payload';root.mkdir(mode=0o700)
            (root/'metadata').mkdir(mode=0o700)
            (root/'metadata/public.txt').write_bytes(b'public synthetic metadata')
            (root/'discover.sh').write_bytes(b'not executed')
            host.public_payload_modes(root)
            self.assertEqual(root.stat().st_mode & 0o777,0o755)
            self.assertEqual((root/'metadata').stat().st_mode & 0o777,0o755)
            self.assertEqual((root/'metadata/public.txt').stat().st_mode & 0o777,0o644)
            self.assertEqual((root/'discover.sh').stat().st_mode & 0o777,0o644)
            (root/'alias').symlink_to(root/'metadata/public.txt')
            with self.assertRaises(AssertionError):host.public_payload_modes(root)

    def test_ps_absence_distinct_from_failure(self):
        for code,out,err,absent in [(1,'','',True),(2,'','denied',False),(0,'','',False),(1,'','denied',False)]:
            with self.subTest(code=code,err=err):
                with patch.object(host.subprocess,'run',return_value=subprocess.CompletedProcess([],code,out,err)):
                    if absent:self.assertIsNone(host.process(42))
                    else:
                        with self.assertRaises(CustodyError):host.process(42)

    def test_actual_command_finally_retains_primary_and_all_cleanup_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['control','evidence','work']:(root/name).mkdir()
            events=[];children=iter([Child(42),Child(43)])
            def popen(*args,**kwargs):return next(children)
            def put(path,data):
                original_put(path,data)
                if path.name=='cmd.json' and 'guardian_pid' in data:
                    original_put(path.with_suffix('.ready'), dict(pid=43,birth='birth',pgid=42,owner_pid=42,owner_birth='birth',session_id=7,term_ignored=True))
            def stop(owner,child):events.append('stop');raise CustodyError('injected stop failure')
            def limits(state):
                events.append('limits')
                if len(events)>1:raise RuntimeError('primary work failure')
            original_put=host.put
            row=dict(pid=42,birth='birth',pgid=42,rss=1,state='S',command='owned')
            with patch.object(host,'JOB',root),patch.object(host,'limits_ok',side_effect=limits),\
                 patch.object(host.subprocess,'Popen',side_effect=popen),\
                 patch.object(host,'process',side_effect=lambda pid:{**row,'pid':pid}),patch.object(host,'put',side_effect=put),\
                 patch.object(host,'BornChild',Binding),patch.object(host.os,'getsid',return_value=7),\
                 patch.object(host.os,'getpgid',return_value=42),\
                 patch.object(host,'terminate',side_effect=stop),patch.object(host,'group',return_value=[]):
                with self.assertRaisesRegex(RuntimeError,'primary work failure'):
                    host.command(dict(deadline_unix=9999999999,deadline_monotonic=9999999999),'cmd',['never-executed'])
            receipt=host.load(root/'evidence/cmd.result.json')
            self.assertEqual(receipt['primary_error']['error'],'primary work failure')
            self.assertEqual([e['step'] for e in receipt['cleanup']['errors']],['stop'])
            self.assertEqual(set(receipt['cleanup']['results']),{'final_stop','reap','guard','stdin_close','stdout_close','close','group','log_hash','log_bytes'})
            self.assertFalse(receipt['group_absent'])
            self.assertFalse(host.load(root/'control/cmd.json').get('completed',False))

    def test_unexpected_worker_status_is_durable_primary_not_guardian_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('control','evidence','work'):(root/name).mkdir()
            worker,guardian=Child(42),Child(43);worker.returncode=17
            children=iter([worker,guardian]);original_put=host.put
            def put(path,data):
                original_put(path,data)
                if path.name=='cmd.json' and 'guardian_pid' in data:
                    original_put(path.with_suffix('.ready'),dict(pid=43,birth='birth',pgid=42,
                        owner_pid=42,owner_birth='birth',session_id=7,term_ignored=True))
            row=dict(birth='birth',pgid=42,rss=1,state='S',command='owned')
            class StatusBinding(Binding):
                def reap(self,seconds=5,exact_stop=False):
                    return 17 if self.pid==42 else -9
            with patch.object(host,'JOB',root),patch.object(host,'limits_ok'), \
                 patch.object(host.subprocess,'Popen',side_effect=lambda *a,**kw:next(children)), \
                 patch.object(host,'process',side_effect=lambda pid:{**row,'pid':pid}), \
                 patch.object(host,'put',side_effect=put),patch.object(host,'BornChild',StatusBinding), \
                 patch.object(host.os,'getsid',return_value=7),patch.object(host.os,'getpgid',return_value=42), \
                 patch.object(host,'terminate',return_value=dict(group_absent=True)),patch.object(host,'group',return_value=[]):
                with self.assertRaises(AssertionError):
                    host.command(dict(deadline_unix=9999999999,deadline_monotonic=9999999999),'cmd',['never-executed'])
            receipt=host.load(root/'evidence/cmd.result.json')
            self.assertEqual(receipt['exit_code'],17);self.assertEqual(receipt['cleanup']['results']['guard'],-9)
            self.assertFalse(receipt['expectation_met']);self.assertEqual(receipt['expected_status'],0)
            self.assertEqual(receipt['primary_error']['type'],'AssertionError')

    def test_real_job_guardian_cancels_before_quiescence_and_handle_cleanup(self):
        for fail_cancel in [False,True]:
            with self.subTest(fail_cancel=fail_cancel),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);(root/'control').mkdir();(root/'evidence').mkdir()
                events=[]
                state=dict(finished=False,phase='running',coordinator_pid=99,coordinator_birth='old',deadline_monotonic=9999999999)
                def cancel(reason):
                    events.append('cancel')
                    if fail_cancel:raise OSError('cancel fsync')
                def proc(pid):events.append('observe-coordinator');return None
                with patch.object(host,'JOB',root),patch.object(host,'load',return_value=state),\
                     patch.object(host,'process',side_effect=proc),patch.object(host,'request_cancel',side_effect=cancel),\
                     patch.object(host,'finish',side_effect=lambda reason:events.append('handle-observe-delete')):
                    host.jobwatch()
                self.assertLess(events.index('cancel'),len(events)-1)
                if fail_cancel:
                    self.assertNotIn('handle-observe-delete',events)
                    self.assertTrue((root/'evidence/jobwatch-quarantine.json').exists())
                else:
                    self.assertEqual(events[-3:],['cancel','observe-coordinator','handle-observe-delete'])

    def test_cleanup_lock_failure_cannot_delete_or_mutate_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'control').mkdir();(root/'inputs').mkdir()
            with patch.object(host,'JOB',root),patch.object(host.fcntl,'flock',side_effect=OSError('lock denied')),\
                 patch.object(host,'finish_locked') as locked:
                with self.assertRaises(OSError):host.finish()
                locked.assert_not_called()
            self.assertTrue((root/'inputs').exists())

    def test_open_handles_or_state_write_failure_preserve_disposable_paths(self):
        for scenario in ['handles','state-write']:
            with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                for name in ['control','evidence','inputs','work','run']:(root/name).mkdir()
                original_put=host.put
                original_put(root/'state.json',dict(finished=False))
                events=[]
                def put(path,data):
                    if scenario=='state-write' and path.name=='state.json':
                        events.append('state-write-failed');raise OSError('stale state')
                    original_put(path,data)
                with patch.object(host,'JOB',root),patch.object(host,'put',side_effect=put),\
                     patch.object(host,'request_cancel',side_effect=lambda reason:events.append('durable-cancel')),\
                     patch.object(host,'process',return_value=dict(birth='same')),\
                     patch.object(host.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'open handle','')),\
                     patch.object(host.time,'sleep'):
                    with self.assertRaises((AssertionError,CustodyError)):
                        host.finish_locked('mock-recovery')
                self.assertEqual(events[0],'durable-cancel')
                for name in ['inputs','work','run']:self.assertTrue((root/name).exists())
                self.assertFalse((root/'evidence/cleanup.json').exists())


if __name__ == '__main__':unittest.main()
