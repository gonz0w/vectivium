"""Additional review oracles; synthetic clock/child/streams only."""
from pathlib import PurePosixPath
import signal
from types import SimpleNamespace
import unittest
from unittest import mock

import runtime
from test_runtime import Clock, Ops, PID, Reader, Selector, child


class FailurePathTests(unittest.TestCase):
    def fixture(self):
        self.trace, self.clock = [], Clock()
        self.proc = child(self.trace)
        self.ops = Ops(self.clock, self.trace, exited=False)
        self.born = runtime.BornPID(self.proc, PID, self.ops)

    def setUp(self):
        self.fixture()
        patch = mock.patch.object(runtime, '_UNRESOLVED', [])
        patch.start(); self.addCleanup(patch.stop)

    def test_live_read_selector_and_cap_failures_preserve_TERM_grace_then_PID_KILL(self):
        for case in ('read', 'selector', 'cap'):
            with self.subTest(case=case):
                self.fixture()
                selector = Selector(self.clock, self.trace, [('stdout',)])
                def unavailable(): raise OSError('injected selector setup')
                result = runtime.collect(self.born, 20, 3, 3,
                    selector_factory=unavailable if case == 'selector' else lambda: selector,
                    read=Reader([OSError('injected read') if case == 'read' else b'1234']))
                self.assertFalse(result['complete'])
                self.assertEqual([x for x in self.trace if x[0] == 'signal'],
                    [('signal', PID, signal.SIGTERM), ('signal', PID, signal.SIGKILL)])
                self.assertGreaterEqual(self.clock.value, 10)
                self.assertLessEqual(self.clock.value, 20)
                self.assertTrue(result['wait_consumed'])

    def test_short_bound_truncates_grace_and_TERM_failure_cannot_skip_KILL(self):
        self.ops.signal_errors[signal.SIGTERM] = PermissionError('injected refusal')
        result = runtime.collect(self.born, 1, 3, 3,
            selector_factory=lambda: Selector(self.clock, self.trace, [('stdout',)]),
            read=Reader([OSError('primary stream error')]))
        self.assertLessEqual(self.clock.value, 1)
        self.assertEqual([x for x in self.trace if x[0] == 'signal'],
            [('signal', PID, signal.SIGTERM), ('signal', PID, signal.SIGKILL)])
        self.assertIn('primary stream', result['primary_error']['error'])
        self.assertIn('term', [x['stage'] for x in result['cleanup']['errors']])
        self.assertTrue(result['wait_consumed'])

    def test_query_cap_failure_does_not_label_prefix_as_complete_raw(self):
        ctx = SimpleNamespace(allow_query=lambda argv: None, base='/synthetic',
            packet=PurePosixPath('/synthetic/packet'), env={'PATH': '/synthetic'},
            spec={'python': '/synthetic/python'}, deadline_monotonic=lambda: 20)
        original_collect, original_born = runtime.collect, runtime.BornPID
        def bounded(born, deadline, *caps):
            return original_collect(born, deadline, *caps,
                selector_factory=lambda: Selector(self.clock, self.trace, [('stdout',)]),
                read=Reader([b'1234']))
        with mock.patch.object(runtime, 'require_wait_support'), \
                mock.patch.object(runtime.subprocess, 'Popen', return_value=self.proc), \
                mock.patch.object(runtime, 'BornPID', side_effect=lambda proc, pid:
                    original_born(proc, pid, self.ops)), \
                mock.patch.object(runtime, 'collect', side_effect=bounded), \
                mock.patch.object(runtime.time, 'monotonic', side_effect=self.clock.now), \
                mock.patch.object(runtime.time, 'time', side_effect=lambda: 1000 + self.clock.value):
            with self.assertRaises(runtime.QueryError) as caught:
                runtime.query(ctx, ['synthetic'], stdout_cap=3)
        self.assertFalse(caught.exception.receipt['raw_complete'])
        self.assertFalse(caught.exception.receipt['complete'])
        self.assertEqual(caught.exception.receipt['stdout_bytes'], 3)

    def test_known_expired_query_refuses_before_any_new_child(self):
        for boundary in (0, 1):
            with self.subTest(boundary=boundary):
                ctx = SimpleNamespace(allow_query=lambda argv: None, base='/synthetic',
                                      packet=PurePosixPath('/synthetic/packet'),
                                      spec={'python': '/synthetic/python'},
                                      deadline_monotonic=lambda: boundary)
                with mock.patch.object(runtime, 'require_wait_support'), \
                        mock.patch.object(runtime.subprocess, 'Popen') as spawn, \
                        mock.patch.object(runtime.time, 'monotonic', return_value=1), \
                        mock.patch.object(runtime.time, 'time', return_value=1000):
                    with self.assertRaises(runtime.QueryError) as caught:
                        runtime.query(ctx, ['synthetic'])
                spawn.assert_not_called()
                self.assertTrue(caught.exception.receipt['not_started'])
                self.assertTrue(caught.exception.receipt['timeout'])
                self.assertIsNone(caught.exception.receipt['pid'])

    def test_context_resolution_cannot_start_child_after_deadline(self):
        def original_deadline():
            self.clock.value = 2
            return 1
        ctx = SimpleNamespace(allow_query=lambda argv: None, base='/synthetic',
            packet=PurePosixPath('/synthetic/packet'), spec={'python': '/synthetic/python'},
            deadline_monotonic=original_deadline)
        with mock.patch.object(runtime, 'require_wait_support'), \
                mock.patch.object(runtime.subprocess, 'Popen') as spawn, \
                mock.patch.object(runtime.time, 'monotonic', side_effect=self.clock.now), \
                mock.patch.object(runtime.time, 'time', return_value=1000):
            with self.assertRaises(runtime.QueryError) as caught:
                runtime.query(ctx, ['synthetic'])
        spawn.assert_not_called()
        self.assertTrue(caught.exception.receipt['not_started'])
        self.assertTrue(caught.exception.receipt['timeout'])
        self.assertIsNone(caught.exception.receipt['pid'])


if __name__ == '__main__':
    unittest.main()
