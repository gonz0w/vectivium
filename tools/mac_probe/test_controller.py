"""Offline, injected tests. Only run in an admitted private retained test root."""
import hashlib
import os
import secrets
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from .controller import Boot, Child, drive
from .limits import CAPS, Evidence, Held, check, limit_child
from .launch import Diskless, Reading, Window, recipe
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
        self.sequence = 0

    def sample(self, phase, pid):
        peaks = dict.fromkeys(CAPS, 0)
        if pid is not None:
            peaks.update(processes=1, memory=4096, descriptors=4)
        if phase == 'terminal':
            peaks.update(serial=4096, evidence=32768, observer=4096)
        self.sequence += 1
        return Evidence(self.plan, phase, pid, self.io.now(), f'{self.sequence:064x}',
                        dict(CAPS), peaks, self.sequence)

    def prepare(self):
        st = os.fstat(self.parent)
        self.window = Window(self.plan, st.st_dev, st.st_ino, 100, 3700, 'operator')
        self.spec = recipe(self.plan)
        self.observer = Mock()
        self.observer.measure.side_effect = self.reading
        self.paused = {
            'status': {'running': False, 'status': 'prelaunch'},
            'cpus': [{'cpu-index': 0, 'target': 'x86_64'}],
            'memory': {'base-memory': 2**30, 'plugged-memory': 0},
            'blocks': [{'device': 'bootcd', 'inserted': {
                'ro': True, 'drv': 'raw', 'file': self.spec.cd}}],
        }
        self.io.inspect_paused.return_value = self.paused

    def reading(self, phase, pid):
        return Reading(self.window, self.spec, self.sample(phase, pid),
                       4, 8*1024**3, 0, 0, True)

    def guarded(self):
        adapter = Diskless(self.window, self.parent, self.io, self.observer)
        return adapter.run(self.plan)

    def test_fixed_launch_and_history(self):
        self.prepare()
        result = self.guarded()
        self.io.start_paused.assert_called_once_with(self.spec)
        self.io.inspect_paused.assert_called_once_with(43)
        self.io.resume.assert_called_once()
        self.io.quit.assert_called_once()
        self.ops.kill.assert_not_called()
        args = self.spec.argv
        self.assertIn('-S', args)
        self.assertEqual(args[args.index('-accel')+1], 'tcg,thread=single')
        self.assertEqual(args[args.index('-nic')+1], 'none')
        self.assertEqual(args.count('-drive'), 1)
        self.assertIn('readonly=on,file=' + self.spec.cd, args[args.index('-drive')+1])
        chain = bytes(32)
        for n in range(1, 7):
            chain = hashlib.sha256(chain + n.to_bytes(32, 'big')).digest()
        self.assertEqual((result['observations'], result['history']), (6, chain.hex()))
        with self.assertRaises(Held):
            recipe(replace(self.plan, run_id='../../other,discard=on'))

    def test_wrong_parent_or_window(self):
        self.prepare()
        w = self.window
        for other in (replace(w, inode=w.inode+1), replace(w, start=101),
                      replace(w, end=3699), replace(w, owner=' '),
                      replace(w, plan=replace(self.plan, boot='0'*64))):
            self.window = other
            with self.subTest(window=other), self.assertRaises(Held):
                self.guarded()
        self.io.start_paused.assert_not_called()

    def test_unverified_or_busy_host(self):
        self.prepare()
        r = self.reading('baseline', None)
        for change in (dict(slots=3), dict(memory=8*1024**3-1), dict(competing=1),
                       dict(writers=None), dict(controls=1), dict(competing=False),
                       dict(window=replace(self.window, owner='other')),
                       dict(spec=replace(self.spec, executable_hash='0'*64)),
                       dict(spec=replace(self.spec, cd_hash='0'*64))):
            self.observer.measure.side_effect = [replace(r, **change)]
            with self.subTest(change=change), self.assertRaises(Held):
                self.guarded()
        self.io.start_paused.assert_not_called()

    def test_competition_after_admission(self):
        self.prepare()
        self.observer.measure.side_effect = [
            self.reading('baseline', None),
            replace(self.reading('launch', None), competing=1)]
        with self.assertRaises(Held):
            self.guarded()
        self.io.start_paused.assert_not_called()

    def test_changed_paused_device(self):
        self.prepare()
        self.paused['blocks'][0]['inserted']['ro'] = False
        with self.assertRaises(Held):
            self.guarded()
        self.io.resume.assert_not_called()
        self.ops.kill.assert_called_once()
        self.ops.wait4.assert_called_once()

    def test_paused_shape(self):
        self.prepare()
        for change in (dict(status={'running': True, 'status': 'running'}),
                       dict(cpus=self.paused['cpus']*2), dict(memory={'base-memory': 1}),
                       dict(blocks=self.paused['blocks']*2), dict(blocks=[])):
            self.io.inspect_paused.return_value = dict(self.paused, **change)
            adapter = Diskless(self.window, self.parent, self.io, self.observer)
            with self.subTest(change=change), self.assertRaises(Held):
                adapter.observe('paused', 43)
        self.io.resume.assert_not_called()

    def test_cancel_during_handshake(self):
        self.prepare()
        def cancel(pid):
            self.cancel()
            return self.paused
        self.io.inspect_paused.side_effect = cancel
        with self.assertRaises(Held):
            self.guarded()
        self.io.resume.assert_not_called()
        self.ops.wait4.assert_called_once()

    def test_paused_evidence_expires_during_wait(self):
        self.prepare()
        def wait(*args):
            self.io.now.return_value = 107
            return self.ops.waitid.return_value
        self.ops.waitid.side_effect = wait
        with self.assertRaises(Held):
            self.guarded()
        self.io.resume.assert_not_called()
        self.ops.wait4.assert_called_once()

    def test_repeated_running_observation(self):
        self.prepare()
        def replay(phase, pid):
            r = self.reading(phase, pid)
            if self.sequence == 5:
                return replace(r, evidence=replace(r.evidence, sequence=4))
            return r
        self.observer.measure.side_effect = replay
        with self.assertRaises(Held):
            self.guarded()
        self.io.quit.assert_not_called()
        self.ops.kill.assert_called_once()
        self.ops.wait4.assert_called_once()

    def test_regressed_time_and_reused_proof(self):
        for change in (dict(at=100), dict(proof=f'{1:064x}')):
            self.sequence = 0
            self.plan = replace(self.plan, run_id=secrets.token_hex(16))
            self.io.observe.side_effect = [self.sample('baseline', None),
                                           replace(self.sample('launch', None), **change)]
            with self.subTest(change=change), self.assertRaises(Held):
                self.run_once()
        self.io.start_paused.assert_not_called()

    def test_contention_during_work(self):
        self.prepare()
        def busy(phase, pid):
            r = self.reading(phase, pid)
            return replace(r, competing=1) if phase == 'running' else r
        self.observer.measure.side_effect = busy
        with self.assertRaises(Held):
            self.guarded()
        self.io.resume.assert_called_once()
        self.io.quit.assert_not_called()
        self.ops.kill.assert_called_once()
        self.ops.wait4.assert_called_once()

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
        # A fresh sequence lets this retry reach the occupied directory.
        self.sequence = 0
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
                                       self.sample('launch', None),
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
