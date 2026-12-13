"""Offline, injected tests. Only run in an admitted private retained test root."""
import os
import secrets
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from .controller import Boot, Child, drive
from .limits import CAPS, Evidence, Held, check, limit_child
from .records import Records


class Probe(unittest.TestCase):
    def setUp(self):
        # A coordinator supplies a fresh private parent. Never fall back to cwd/tmp.
        self.parent = os.open(os.environ['PROBE_TEST_ROOT'],
                              os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.addCleanup(os.close, self.parent)
        self.plan = Boot(secrets.token_hex(16), 'b'*64, 'c'*64, 'd'*64,
                         100, 3700, b'OpenBSD 8.0 (RAMDISK_CD) amd64', b'(I)nstall')
        self.io = Mock()
        self.io.now.return_value = 101
        self.io.cancelled.return_value = False
        self.io.observe.side_effect = self.sample
        self.ops = Mock()
        self.child = Child(43, self.ops)
        self.io.start_paused.return_value = self.child
        self.ops.waitid.return_value = None
        self.ops.wait4.return_value = (43, 0, None)
        self.io.read.side_effect = [(b'OpenBSD 8.0 (RAM', None),
                                    (b'DISK_CD) amd64\n(I)nstall', b''), (b'', None)]
        self.io.quit.side_effect = self.exit
        self.ops.kill.side_effect = lambda *_: self.exit()

    def sample(self, phase, pid):
        peaks = dict.fromkeys(CAPS, 0)
        if pid is not None:
            peaks.update(processes=1, memory=4096, descriptors=4)
        if phase == 'terminal':
            peaks.update(serial=4096, evidence=32768, observer=4096)
        return Evidence(self.plan, phase, pid, self.io.now(), 'a'*64,
                        dict(CAPS), peaks)

    def exit(self):
        self.ops.waitid.return_value = Mock(si_pid=43)

    def run_once(self):
        return drive(self.plan, self.plan, self.parent, self.io)

    def test_split_prompt_and_replay(self):
        def wait(pid, flags):
            self.assertFalse(self.child.may_signal)
            return pid, 0, None
        self.ops.wait4.side_effect = wait
        result = self.run_once()
        self.assertTrue(result['prompt'])
        self.assertEqual(result['exit'], 0)
        self.ops.kill.assert_not_called()
        self.ops.wait4.assert_called_once()
        with self.assertRaises(FileExistsError):
            self.run_once()
        self.io.start_paused.assert_called_once()

    def test_wrong_or_expired_grant(self):
        with self.assertRaises(Held):
            drive(self.plan, replace(self.plan, fence='0'*64), self.parent, self.io)
        self.io.now.return_value = 2800
        with self.assertRaises(Held):
            self.run_once()
        self.io.start_paused.assert_not_called()

    def test_unapplied_child_limit(self):
        api = Mock()
        api.getrlimit.return_value = (5000, 5000)
        with self.assertRaises(Held):
            limit_child(api)
        api.setrlimit.assert_called_once()

    def test_late_or_hung_quit(self):
        self.io.quit.side_effect = None
        def read(timeout):
            self.io.now.return_value += 1
            if self.ops.kill.called:
                return b'', b''
            if self.io.quit.called:
                return None, None
            return self.plan.banner + self.plan.prompt, None
        self.io.read.side_effect = read
        with self.assertRaises(Held):
            self.run_once()
        self.ops.kill.assert_called_once()
        self.ops.wait4.assert_called_once()
        self.assertLess(self.io.now(), 120)

    def test_child_exits_at_work_deadline(self):
        def late_exit():
            self.io.now.return_value = 2800
            self.exit()
        self.io.quit.side_effect = late_exit
        with self.assertRaises(Held):
            self.run_once()
        self.ops.kill.assert_not_called()
        self.ops.wait4.assert_called_once()

    def test_invalid_measurements(self):
        s = self.sample('baseline', None)
        for invalid in [replace(s, at=80), replace(s, pid=43), replace(s, proof=''),
                        replace(s, limits={}), replace(s, peaks={}),
                        replace(s, peaks=dict(s.peaks, work=True)),
                        replace(s, peaks=dict(s.peaks, memory=2**32+1))]:
            with self.subTest(invalid=invalid), self.assertRaises(Held):
                check(invalid, self.plan, 'baseline', None, 101, {})
        with self.assertRaises(Held):
            check(s, self.plan, 'baseline', None, 101, {'work': 1})

    def test_bad_paused_witness_never_resumes(self):
        self.io.observe.side_effect = [self.sample('baseline', None),
                                       self.sample('paused', 44)]
        with self.assertRaises(Held):
            self.run_once()
        self.io.resume.assert_not_called()
        self.ops.kill.assert_called_once()
        self.ops.wait4.assert_called_once()

    def test_lost_custody_never_signals(self):
        self.ops.waitid.side_effect = ChildProcessError
        with self.assertRaises(Held):
            self.run_once()
        self.ops.kill.assert_not_called()
        self.ops.wait4.assert_not_called()

    def test_cancel_after_launch(self):
        self.io.start_paused.side_effect = lambda _: self.cancel()
        with self.assertRaises(Held):
            self.run_once()
        self.io.resume.assert_not_called()
        self.ops.kill.assert_called_once()

    def cancel(self):
        self.io.cancelled.return_value = True
        return self.child

    def test_exit_with_pipe_open(self):
        def read(timeout):
            self.io.now.return_value += 1
            return (None, None) if self.io.quit.called else (
                self.plan.banner + self.plan.prompt, None)
        self.io.read.side_effect = read
        with self.assertRaises(Held):
            self.run_once()
        self.ops.wait4.assert_called_once()
        self.assertLess(self.io.now(), 130)

    def test_reversed_order(self):
        self.io.read.side_effect = [(self.plan.prompt + self.plan.banner, b''), (b'', None)]
        with self.assertRaises(Held):
            self.run_once()
        self.io.quit.assert_not_called()

    def test_uncertain_terminal_blocks_success(self):
        def observe(phase, pid):
            if phase == 'terminal':
                raise Held('unknown writer')
            return self.sample(phase, pid)
        self.io.observe.side_effect = observe
        with self.assertRaises(Held):
            self.run_once()
        self.ops.wait4.assert_called_once()
        self.ops.kill.assert_not_called()

    def test_existing_receipt_and_limit(self):
        with Records(self.parent, self.plan.run_id) as records:
            records.put('admission', {'first': 1})
            with self.assertRaises(FileExistsError):
                records.put('admission', {'first': 2})
            with self.assertRaises(Held):
                records.put('terminal', {})
        with Records(self.parent, secrets.token_hex(16)) as records:
            with self.assertRaises(Held):
                records.capture('serial', b'x' * (8*1024*1024+1))
        with self.assertRaises(Held):
            Records(self.parent, '../outside')

    def test_partial_write_disables_further_publication(self):
        with Records(self.parent, self.plan.run_id) as records:
            write = os.write
            def broken_write(fd, data):
                write(fd, data[:1])
                raise OSError('interrupted after one byte')
            with patch.object(os, 'write', broken_write), self.assertRaises(OSError):
                records.put('admission', {'phase': 'start'})
            with self.assertRaises(Held):
                records.capture('serial', b'untrusted')
            with self.assertRaises(Held):
                records.put('terminal', {})
            self.assertEqual(os.stat('admission.json', dir_fd=records.root).st_size, 1)

    def test_sync_failure_disables_publication(self):
        with Records(self.parent, self.plan.run_id) as records:
            with patch.object(os, 'fsync', side_effect=OSError), self.assertRaises(OSError):
                records.put('launch', {'pid': 43})
            with self.assertRaises(Held):
                records.put('terminal', {})

    def test_uncertain_close_finishes_other_stream_and_blocks_receipt(self):
        with Records(self.parent, self.plan.run_id) as records:
            close = os.close
            closed = []
            def uncertain_close(fd):
                close(fd)
                closed.append(fd)
                if len(closed) == 1:
                    raise OSError('uncertain close')
            with patch.object(os, 'close', uncertain_close), self.assertRaises(Held):
                records.seal_streams()
            self.assertEqual(len(set(closed)), 2)
            with self.assertRaises(Held):
                records.put('terminal', {})
