"""Independent C1 custody/pipe oracles. Every external operation is a fake.

No host process, descriptor, clock, query or native fixture is used by these
tests. Simulated time and a finite selector-call ceiling bound regressions too.
"""
from collections import deque
from pathlib import PurePosixPath
from types import SimpleNamespace
import signal
import unittest
from unittest import mock

import runtime


PID = 41017


class Clock:
    def __init__(self):
        self.value = 0.0

    def now(self):
        return self.value

    def sleep(self, seconds):
        if not 0 <= seconds <= 1:
            raise AssertionError('Unbounded fake sleep')
        self.value += seconds


class Pipe:
    def __init__(self, name, fd, trace, fail=False):
        self.name, self.fd, self.trace = name, fd, trace
        self.closed, self.fail = False, fail

    def fileno(self):
        return self.fd  # Synthetic integer; never passed to the OS.

    def close(self):
        self.trace.append(('close', self.name))
        self.closed = True
        if self.fail:
            raise OSError('injected close ' + self.name)


class Ops:
    def __init__(self, clock, trace, exited=True):
        self.clock, self.trace, self.default_exited = clock, trace, exited
        self.observations, self.waits = deque(), deque()
        self.signal_errors = {}
        self.pending_wait, self.decode_error = False, None
        self.on_wait, self.on_decode = None, None

    now = lambda self: self.clock.now()
    sleep = lambda self, seconds: self.clock.sleep(seconds)

    def waitid(self, kind, pid, flags):
        self.trace.append(('waitid', kind, pid, flags))
        value = self.observations.popleft() if self.observations else self.default_exited
        if isinstance(value, BaseException):
            raise value
        if value is True:
            return SimpleNamespace(si_pid=PID)
        if value is False:
            return None
        return value

    def wait4(self, pid, flags):
        self.trace.append(('wait4', pid, flags))
        if self.on_wait:
            self.on_wait()
        value = self.waits.popleft() if self.waits else (
            (0, None, None) if self.pending_wait else (PID, 'raw-status', 'usage'))
        if isinstance(value, BaseException):
            raise value
        return value

    def signal_pid(self, pid, sig):
        self.trace.append(('signal', pid, sig))
        if sig in self.signal_errors:
            raise self.signal_errors[sig]

    def decode(self, status):
        self.trace.append(('decode', status))
        if self.on_decode:
            self.on_decode()
        if self.decode_error:
            raise self.decode_error
        return 23


class Selector:
    def __init__(self, clock, trace, ready=(), fail_close=False):
        self.clock, self.trace, self.ready = clock, trace, deque(ready)
        self.mapping, self.calls, self.fail_close = {}, 0, fail_close

    def register(self, pipe, events, name):
        self.mapping[name] = SimpleNamespace(fileobj=pipe, data=name)

    def unregister(self, pipe):
        self.mapping.pop(pipe.name)

    def get_map(self):
        return self.mapping

    def select(self, timeout):
        self.calls += 1
        if self.calls > 500:
            raise AssertionError('Selector bound lost: exited leader/open pipe regression')
        if not 0 <= timeout <= .1:
            raise AssertionError('Selector timeout escaped original finite bound')
        self.clock.sleep(timeout)
        names = self.ready.popleft() if self.ready else ()
        return [(self.mapping[name], 1) for name in names]

    def close(self):
        self.trace.append(('selector-close',))
        if self.fail_close:
            raise OSError('injected selector close')


class Reader:
    def __init__(self, stdout=(), stderr=()):
        self.parts = {10: deque(stdout), 11: deque(stderr)}

    def __call__(self, fd, cap):
        if fd not in self.parts or cap != 65536:
            raise AssertionError('Unexpected synthetic read')
        value = self.parts[fd].popleft()
        if isinstance(value, BaseException):
            raise value
        return value


def child(trace):
    return SimpleNamespace(pid=PID, returncode=None,
                           stdin=Pipe('stdin', 12, trace),
                           stdout=Pipe('stdout', 10, trace),
                           stderr=Pipe('stderr', 11, trace))


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        for name in ('waitid', 'wait4', 'signal_pid'):
            patch = mock.patch.object(runtime.ProcessOps, name,
                side_effect=AssertionError('Real process operation forbidden in fixture'))
            patch.start()
            self.addCleanup(patch.stop)
        for name in ('kill', 'killpg'):
            patch = mock.patch.object(runtime.os, name,
                side_effect=AssertionError('Real signal forbidden in fixture'))
            patch.start()
            self.addCleanup(patch.stop)
        self.trace, self.clock = [], Clock()
        self.proc = child(self.trace)
        self.ops = Ops(self.clock, self.trace)
        self.born = runtime.BornPID(self.proc, PID, self.ops)
        self.patch = mock.patch.object(runtime, '_UNRESOLVED', [])
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def collect(self, *, deadline=10, ready=(), read=None, tick=None,
                cap=32, combined=None, fail_selector=False):
        self.selector = Selector(self.clock, self.trace, ready, fail_selector)
        return runtime.collect(self.born, deadline, cap, cap, tick=tick,
                               selector_factory=lambda: self.selector,
                               read=read or Reader(), combined_cap=combined)

    def signals(self):
        return [x for x in self.trace if x[0] == 'signal']

    def test_constructor_refuses_broad_foreign_and_already_reaped_identity(self):
        for pid, process_pid, code in ((0, 0, None), (-1, -1, None),
                (True, True, None), (PID, PID + 1, None), (PID, PID, 0)):
            with self.subTest(pid=pid, process_pid=process_pid, code=code):
                proc = SimpleNamespace(pid=process_pid, returncode=code)
                with self.assertRaises(runtime.CustodyError):
                    runtime.BornPID(proc, pid, self.ops)
        self.assertEqual(self.trace, [])

    def test_exit_observation_is_nonreaping_and_does_not_transfer_authority(self):
        self.assertTrue(self.born.exited())
        self.assertFalse(self.born.state.consumed)
        self.assertIsNone(self.proc.returncode)
        self.assertEqual(self.trace, [('waitid', runtime.os.P_PID, PID,
            runtime.os.WEXITED | runtime.os.WNOHANG | runtime.os.WNOWAIT)])
        self.born.stop(signal.SIGKILL)
        self.assertEqual(self.signals(), [('signal', PID, signal.SIGKILL)])

    def test_interrupted_observation_preserves_wait_but_foreign_or_lost_does_not(self):
        self.ops.observations.extend([InterruptedError(), True])
        self.assertFalse(self.born.exited())
        self.assertFalse(self.born.state.lost)
        self.assertTrue(self.born.exited())
        for failure in (ChildProcessError('lost'), OSError('observer'),
                        SimpleNamespace(si_pid=PID + 1)):
            with self.subTest(failure=failure):
                born = runtime.BornPID(child(self.trace), PID, self.ops)
                self.ops.observations.append(failure)
                with self.assertRaises((OSError, runtime.CustodyError)):
                    born.exited()
                self.assertTrue(born.state.lost)
                before = list(self.trace)
                with self.assertRaises(runtime.CustodyError):
                    born.stop(signal.SIGKILL)
                with self.assertRaises(runtime.CustodyError):
                    born.reap(10)
                with self.assertRaises(runtime.CustodyError):
                    born.exited()
                self.assertEqual(self.trace, before)

    def test_only_direct_TERM_then_one_final_KILL_are_permitted(self):
        with self.assertRaises(runtime.CustodyError):
            self.born.stop(signal.SIGINT)
        self.born.stop(signal.SIGTERM)
        self.born.stop(signal.SIGKILL)
        for sig in (signal.SIGKILL, signal.SIGTERM):
            with self.assertRaises(runtime.CustodyError):
                self.born.stop(sig)
        self.assertEqual(self.signals(), [('signal', PID, signal.SIGTERM),
                                         ('signal', PID, signal.SIGKILL)])

    def test_permission_stop_refusal_requires_exact_still_owned_zombie(self):
        self.ops.signal_errors[signal.SIGKILL] = PermissionError('denied')
        self.born.stop(signal.SIGKILL)
        self.assertFalse(self.born.state.consumed)
        with self.assertRaises(runtime.CustodyError):
            self.born.stop(signal.SIGKILL)
        self.assertEqual(len(self.signals()), 1)
        self.ops.default_exited = False
        other = runtime.BornPID(child(self.trace), PID, self.ops)
        with self.assertRaises(PermissionError):
            other.stop(signal.SIGKILL)
        self.assertTrue(other.state.final_stop_attempted)

    def test_reap_seals_before_wait_and_latches_consumption_before_decode(self):
        self.ops.waits.extend([InterruptedError(), (PID, 'opaque', 'kept-usage')])
        self.ops.on_wait = lambda: self.assertTrue(self.born.state.sealed)
        self.ops.on_decode = lambda: self.assertTrue(self.born.state.consumed)
        self.assertEqual(self.born.reap(10), 23)
        self.assertEqual(self.born.state.usage, 'kept-usage')
        self.assertEqual(self.proc.returncode, 23)
        before = list(self.trace)
        self.assertEqual(self.born.reap(10), 23)
        with self.assertRaises(runtime.CustodyError):
            self.born.stop(signal.SIGKILL)
        self.assertEqual(self.trace, before)

    def test_decode_or_consumed_identity_failure_never_restores_signal_rights(self):
        for foreign in (False, True):
            with self.subTest(foreign=foreign):
                ops = Ops(self.clock, self.trace)
                born = runtime.BornPID(child(self.trace), PID, ops)
                if foreign:
                    ops.waits.append((PID + 1, 'opaque', 'usage'))
                else:
                    ops.decode_error = ValueError('decode after consumption')
                with self.assertRaises((ValueError, runtime.CustodyError)):
                    born.reap(10)
                self.assertTrue(born.state.consumed)
                self.assertTrue(born.state.sealed)
                self.assertTrue(any(x is born for x in runtime._UNRESOLVED))
                before = list(self.trace)
                with self.assertRaises(runtime.CustodyError):
                    born.stop(signal.SIGKILL)
                self.assertIsNone(born.reap(10))
                self.assertEqual(self.trace, before)

    def test_actual_wait_loss_or_deadline_is_irrevocable_and_quarantined(self):
        for failed_wait in (True, False):
            with self.subTest(failed_wait=failed_wait):
                clock, trace = Clock(), []
                ops = Ops(clock, trace)
                born = runtime.BornPID(child(trace), PID, ops)
                if failed_wait:
                    ops.waits.append(ChildProcessError('wait lost'))
                else:
                    ops.pending_wait = True
                with self.assertRaises((ChildProcessError, runtime.CustodyError)):
                    born.reap(.1)
                self.assertTrue(born.state.sealed)
                self.assertTrue(born.state.lost)
                self.assertFalse(born.state.consumed)
                self.assertLessEqual(clock.value, .1)
                self.assertTrue(any(x is born for x in runtime._UNRESOLVED))
                before = list(trace)
                with self.assertRaises(runtime.CustodyError):
                    born.stop(signal.SIGKILL)
                with self.assertRaises(runtime.CustodyError):
                    born.exited()
                self.assertEqual(trace, before)

    def test_successful_separate_streams_close_and_actual_wait_are_retained(self):
        result = self.collect(ready=[('stdout', 'stderr'), ('stdout', 'stderr')],
                              read=Reader([b'out', b''], [b'err', b'']))
        self.assertTrue(result['complete'])
        self.assertEqual((result['stdout'], result['stderr']), (b'out', b'err'))
        self.assertTrue(result['wait_consumed'])
        self.assertFalse(result['wait_lost'])
        self.assertEqual(result['exit_code'], 23)
        self.assertEqual(result['cleanup']['errors'], [])
        self.assertEqual(self.signals(), [])
        self.assertTrue(all(getattr(self.proc, n).closed for n in ('stdin', 'stdout', 'stderr')))

    def test_exited_leader_with_descendant_held_pipe_has_finite_same_deadline(self):
        ticks = []
        result = self.collect(deadline=40, tick=lambda: ticks.append(self.clock.value))
        self.assertFalse(result['complete'])
        self.assertTrue(result['timeout'])
        self.assertTrue(result['wait_consumed'])
        self.assertLessEqual(self.clock.value, 5.3)
        self.assertGreater(len(ticks), 1)
        self.assertEqual(self.signals(), [])
        self.assertTrue(result['direct_pid_signals_only'])
        # A one-second original budget is never renewed to a five-second drain.
        self.clock.value = 0
        self.proc = child(self.trace)
        self.born = runtime.BornPID(self.proc, PID, self.ops)
        result = self.collect(deadline=1)
        self.assertFalse(result['complete'])
        self.assertLessEqual(self.clock.value, 1)

    def test_callback_withdrawal_after_exit_is_checked_and_cannot_claim_success(self):
        calls = []
        def revoked():
            calls.append(self.clock.value)
            raise ValueError('independent observer withdrew admission')
        result = self.collect(deadline=40, tick=revoked)
        self.assertFalse(result['complete'])
        self.assertEqual(result['primary_error']['type'], 'ValueError')
        self.assertIn('withdrew', result['primary_error']['error'])
        self.assertGreater(len(calls), 1)
        self.assertLessEqual(self.clock.value, 5.3)
        self.assertTrue(result['wait_consumed'])
        self.assertEqual(self.signals(), [])

    def test_callback_failure_live_child_gets_no_group_stop_or_unbounded_drain(self):
        self.ops.default_exited = False
        def failed():
            raise ValueError('stale observer')
        result = self.collect(deadline=40, tick=failed)
        self.assertFalse(result['complete'])
        self.assertLessEqual(self.clock.value, 15.3)
        self.assertEqual(self.signals(), [('signal', PID, signal.SIGTERM),
                                         ('signal', PID, signal.SIGKILL)])
        self.assertTrue(result['wait_consumed'])

    def test_stream_error_individual_and_combined_caps_preserve_partial_bytes(self):
        cases = ((Reader([OSError('read failed')]), [('stdout',)], None, b'', b''),
                 (Reader([b'ABCDE']), [('stdout',)], None, b'ABC', b''),
                 (Reader([b'AB'], [b'CD']), [('stdout', 'stderr')], 3, b'AB', b'C'))
        for reader, ready, combined, out, err in cases:
            with self.subTest(combined=combined, out=out):
                self.proc = child(self.trace)
                self.born = runtime.BornPID(self.proc, PID, self.ops)
                result = self.collect(ready=ready, read=reader, cap=3, combined=combined)
                self.assertFalse(result['complete'])
                self.assertEqual((result['stdout'], result['stderr']), (out, err))
                self.assertTrue(result['wait_consumed'])
                self.assertIsNotNone(result['primary_error'])

    def test_observer_failure_does_not_skip_independent_close_and_reap_finalizers(self):
        self.ops.observations.append(OSError('before-release observation unavailable'))
        self.proc.stdin.fail = self.proc.stdout.fail = self.proc.stderr.fail = True
        result = self.collect(fail_selector=True)
        self.assertFalse(result['complete'])
        self.assertIn('observation unavailable', result['primary_error']['error'])
        self.assertTrue(result['wait_lost'])
        self.assertEqual(self.signals(), [])
        self.assertTrue(all(('close', n) in self.trace for n in ('stdin', 'stdout', 'stderr')))
        self.assertIn(('selector-close',), self.trace)
        self.assertEqual({x['stage'] for x in result['cleanup']['errors']},
                         {'selector', 'stdin', 'stdout', 'stderr', 'reap'})

    def test_decode_failure_is_reported_consumed_and_never_followed_by_signal(self):
        self.ops.decode_error = ValueError('injected decoder')
        result = self.collect(ready=[('stdout', 'stderr')], read=Reader([b''], [b'']))
        self.assertFalse(result['complete'])
        self.assertTrue(result['wait_consumed'])
        self.assertFalse(result['wait_lost'])
        self.assertEqual(result['cleanup']['errors'][0]['stage'], 'reap')
        before = list(self.trace)
        with self.assertRaises(runtime.CustodyError):
            self.born.stop(signal.SIGKILL)
        self.assertEqual(self.trace, before)

    def test_selector_creation_failure_still_closes_each_stream_and_consumes_wait(self):
        def unavailable():
            raise OSError('selector unavailable')
        result = runtime.collect(self.born, 10, 32, 32,
                                 selector_factory=unavailable, read=Reader())
        self.assertFalse(result['complete'])
        self.assertIn('selector unavailable', result['primary_error']['error'])
        self.assertTrue(result['wait_consumed'])
        self.assertTrue(all(('close', n) in self.trace for n in ('stdin', 'stdout', 'stderr')))

    def test_every_finalizer_runs_even_after_baseexception(self):
        calls = []
        def action(name, fail=False):
            def run():
                calls.append(name)
                if fail:
                    raise KeyboardInterrupt('injected finalizer')
                return name
            return run
        result = runtime.finalize([(n, action(n, n == 'first')) for n in ('first', 'second', 'last')])
        self.assertEqual(calls, ['first', 'second', 'last'])
        self.assertEqual(result['results'], {'second': 'second', 'last': 'last'})
        self.assertEqual(result['errors'][0]['type'], 'KeyboardInterrupt')

    def test_nondefault_SIGCHLD_or_missing_WNOWAIT_refuses_before_spawn(self):
        ctx = SimpleNamespace(allow_query=mock.Mock())
        with mock.patch.object(runtime.subprocess, 'Popen') as spawn:
            with mock.patch.object(runtime.signal, 'getsignal', return_value=signal.SIG_IGN):
                with self.assertRaises(runtime.CustodyError):
                    runtime.query(ctx, ['synthetic'])
            with mock.patch.object(runtime.signal, 'getsignal', return_value=signal.SIG_DFL), \
                    mock.patch.object(runtime, 'os', SimpleNamespace(waitid=object())):
                with self.assertRaises(runtime.CustodyError):
                    runtime.query(ctx, ['synthetic'])
            spawn.assert_not_called()

    def test_query_recipe_rejection_occurs_before_any_spawn(self):
        ctx = SimpleNamespace(allow_query=mock.Mock(side_effect=ValueError('unreviewed argv')))
        with mock.patch.object(runtime.subprocess, 'Popen') as spawn:
            with self.assertRaises(ValueError):
                runtime.query(ctx, ['synthetic-unreviewed'])
            spawn.assert_not_called()

    def test_query_uses_fixed_wrapper_and_keeps_original_deadline_after_child_exit(self):
        ctx = SimpleNamespace(allow_query=mock.Mock(), base='/synthetic',
            packet=PurePosixPath('/synthetic/packet'), env={'PATH': '/synthetic/bin'},
            spec={'python': '/synthetic/python'}, deadline_monotonic=lambda: 1)
        original_born, original_collect = runtime.BornPID, runtime.collect
        selector = Selector(self.clock, self.trace)
        def make_born(proc, pid):
            return original_born(proc, pid, self.ops)
        deadlines = []
        def finite_collect(born, deadline, *caps):
            deadlines.append(deadline)
            return original_collect(born, deadline, *caps,
                                    selector_factory=lambda: selector, read=Reader())
        with mock.patch.object(runtime, 'require_wait_support'), \
                mock.patch.object(runtime.subprocess, 'Popen', return_value=self.proc) as spawn, \
                mock.patch.object(runtime, 'BornPID', side_effect=make_born), \
                mock.patch.object(runtime, 'collect', side_effect=finite_collect), \
                mock.patch.object(runtime.time, 'monotonic', side_effect=self.clock.now), \
                mock.patch.object(runtime.time, 'time', side_effect=lambda: 1000 + self.clock.value):
            with self.assertRaises(runtime.QueryError) as failed:
                runtime.query(ctx, ['synthetic-read-only'], timeout=20)
        receipt = failed.exception.receipt
        self.assertFalse(receipt['complete'])
        self.assertTrue(receipt['timeout'])
        self.assertTrue(receipt['wait_consumed'])
        self.assertEqual(deadlines, [1])
        self.assertLessEqual(self.clock.value, 1)
        self.assertEqual(spawn.call_args.args[0][:5], ['/synthetic/python', '-E', '-s', '-B',
                         '/synthetic/packet/observer/query_gate.py'])
        self.assertEqual(receipt['argv'], ['synthetic-read-only'])
        self.assertEqual(self.signals(), [])


if __name__ == '__main__':
    unittest.main()
