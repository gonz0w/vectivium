"""Exercise real coordinator functions with all OS/process effects replaced."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import host
from lifecycle import CustodyError


class Child:
    def __init__(self,pid):self.pid,self.returncode=pid,None
    def poll(self):return self.returncode
    def wait(self,timeout):self.returncode=0;return 0
    def terminate(self):self.returncode=0


class HostTests(unittest.TestCase):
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
                if path.name=='cmd.json':path.with_suffix('.ready').write_text('ready\n')
                original_put(path,data)
            def stop(owner,child):events.append('stop');raise CustodyError('injected stop failure')
            def limits(state):
                events.append('limits')
                if len(events)>1:raise RuntimeError('primary work failure')
            original_put=host.put
            row=dict(pid=42,birth='birth',pgid=42,rss=1,state='S',command='owned')
            with patch.object(host,'JOB',root),patch.object(host,'limits_ok',side_effect=limits),\
                 patch.object(host.subprocess,'Popen',side_effect=popen),\
                 patch.object(host,'process',return_value=row),patch.object(host,'put',side_effect=put),\
                 patch.object(host,'terminate',side_effect=stop),patch.object(host,'group',return_value=[]):
                with self.assertRaisesRegex(RuntimeError,'primary work failure'):
                    host.command(dict(deadline_unix=9999999999,deadline_monotonic=9999999999),'cmd',['never-executed'])
            receipt=host.load(root/'evidence/cmd.result.json')
            self.assertEqual(receipt['primary_error']['error'],'primary work failure')
            self.assertEqual([e['step'] for e in receipt['cleanup']['errors']],['stop'])
            self.assertEqual(set(receipt['cleanup']['results']),{'reap','guard','close','group','log_hash','log_bytes','guard_group'})
            self.assertFalse(receipt['group_absent'])
            self.assertFalse(host.load(root/'control/cmd.json').get('completed',False))

    def test_real_job_guardian_cancels_before_quiescence_and_handle_cleanup(self):
        for fail_cancel in [False,True]:
            with self.subTest(fail_cancel=fail_cancel),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);(root/'control').mkdir();(root/'evidence').mkdir()
                events=[]
                state=dict(finished=False,phase='running',coordinator_pid=99,coordinator_birth='old')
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
