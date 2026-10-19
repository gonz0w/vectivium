"""Run the real host serial/stop/finalizer path with every OS effect mocked."""
import io
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import host
from test_discovery import CONTEXT, frames
from test_host import Binding


class Pipe:
    def fileno(self):return 90
    def close(self):pass

class Input(io.BytesIO):
    def close(self):pass


class Child:
    def __init__(self,pid):
        self.pid=pid;self.returncode=None;self.stdout=Pipe();self.stdin=Input()
    def poll(self):return self.returncode
    def wait(self,timeout):
        if self.returncode is None:self.returncode=0
        return self.returncode
    def terminate(self):self.returncode=-15

class Select:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def register(self,stream,event):self.stream=stream
    def select(self,timeout):return [(SimpleNamespace(fileobj=self.stream),1)]


class StopTests(unittest.TestCase):
    def exercise(self,bad=False,late_boot=False,envelope_error=False):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ['control','evidence','work']:(root/name).mkdir()
            child,guard=Child(42),Child(43);children=iter([child,guard]);events=[]
            data=[x.encode() for x in frames()]
            if bad:data[-1]=b'D1_FAIL metadata-export\n'
            elif late_boot:data.extend([b'OpenBSD 7.9 (GEN',b'ERIC) #211:\n'])
            else:data.append(b'qemu: terminating on signal 15\n')
            data.append(b'');chunks=iter(data);original_put=host.put
            def put(path,value):
                original_put(path,value)
                if path.name=='qemu.json' and 'guardian_pid' in value:
                    original_put(path.with_suffix('.ready'), dict(pid=43,birth='birth',pgid=42,owner_pid=42,owner_birth='birth',session_id=7,term_ignored=True))
            def stop(owner,owned):
                events.append(('stop',owned.pid,len(child.stdin.getvalue().splitlines())))
                child.returncode=-15
                return dict(group_absent=True)
            row=dict(pid=42,birth='birth',pgid=42,rss=1,state='S',command='owned')
            state=dict(packet_manifest_sha256=CONTEXT,deadline_unix=9999999999,deadline_monotonic=9999999999)
            original_put(root/'state.json',state)
            with patch.object(host,'JOB',root),patch.object(host,'limits_ok'),\
                 patch.object(host.subprocess,'Popen',side_effect=lambda *a,**kw:next(children)),\
                 patch.object(host,'process',side_effect=lambda pid:{**row,'pid':pid}),patch.object(host,'put',side_effect=put),\
                 patch.object(host,'BornChild',Binding),patch.object(host.os,'getsid',return_value=7),\
                 patch.object(host.os,'getpgid',return_value=42),\
                 patch.object(host,'terminate',side_effect=stop),patch.object(host,'group',return_value=[]),\
                 patch.object(host.selectors,'DefaultSelector',Select),\
                 patch.object(host.os,'read',side_effect=lambda *a:next(chunks)),\
                 patch.object(host.sys,'stdout',SimpleNamespace(buffer=io.BytesIO())):
                if bad:
                    with self.assertRaises(Exception):host.command(state,'qemu',['never-executed'],interactive=True)
                else:self.assertEqual(host.command(state,'qemu',['never-executed'],interactive=True),-15)
            if envelope_error:
                receipt=host.load(root/'evidence/qemu.result.json')
                receipt['primary_error']={'type':'RuntimeError','error':'late command failure'}
                original_put(root/'evidence/qemu.result.json',receipt)
            with patch.object(host,'JOB',root):
                if bad or late_boot or envelope_error:
                    with self.assertRaises(AssertionError):host.collect_serial()
                else:host.collect_serial()
            self.last_discovery=host.load(root/'evidence/discovery.json')
            return host.load(root/'evidence/qemu.result.json'),events,child.stdin.getvalue(),(root/'evidence/qemu.log').read_bytes()

    def test_receipt_prompt_owned_stop_then_eof_drain(self):
        receipt,events,sent,log=self.exercise()
        self.assertTrue(receipt['discovery_receipt_observed']);self.assertTrue(receipt['group_absent'])
        self.assertEqual(receipt['post_stop_bytes'],len(b'qemu: terminating on signal 15\n'))
        self.assertIn(b'qemu: terminating on signal 15',log)
        self.assertEqual(events[0],('stop',42,25))
        self.assertFalse(any(line in [b'reboot',b'halt'] for line in sent.splitlines()))

    def test_missing_completion_still_cleans_and_retains_failure(self):
        receipt,events,sent,log=self.exercise(bad=True)
        self.assertFalse(receipt['discovery_receipt_observed']);self.assertIsNotNone(receipt['primary_error'])
        self.assertTrue(receipt['group_absent']);self.assertIn(b'D1_FAIL metadata-export',log)

    def test_split_late_installed_banner_cannot_be_complete(self):
        receipt,events,sent,log=self.exercise(late_boot=True)
        self.assertTrue(receipt['group_absent'])
        self.assertFalse(self.last_discovery['diagnostic_collection_complete'])
        self.assertTrue(self.last_discovery['forbidden_installed_boot_observed'])

    def test_full_observations_cannot_override_failed_command_envelope(self):
        receipt,events,sent,log=self.exercise(envelope_error=True)
        self.assertTrue(receipt['discovery_receipt_observed'])
        self.assertFalse(self.last_discovery['diagnostic_collection_complete'])
        self.assertFalse(self.last_discovery['command_envelope_ok'])
