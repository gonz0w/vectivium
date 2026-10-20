"""Independent C1 controller oracles: in-memory paths, no native imports/runs.

The real controller and pipe collector are composed with fake children, clocks,
signals, waits, selectors and reads. No actual query or file publication occurs.
"""
import copy
import hashlib
import signal
from types import SimpleNamespace
import unittest
from unittest import mock

import controller
import runtime
from test_runtime import Clock, Ops, PID, Pipe, Reader, Selector, child


class MemoryPath:
    def __init__(self, value, nodes, aliases):
        self.value, self.nodes, self.aliases = value, nodes, aliases

    def __truediv__(self, name):
        return MemoryPath(self.value + '/' + name, self.nodes, self.aliases)

    def __str__(self):
        return self.value

    def exists(self):
        return self.value in self.nodes

    def is_symlink(self):
        return self.value in self.aliases


class InputPipe(Pipe):
    def write(self, raw):
        self.trace.append(('write', raw))
        return getattr(self, 'write_result', len(raw))

    def flush(self):
        self.trace.append(('flush',))
        if getattr(self, 'flush_fail', False):
            raise OSError('injected release flush failure')


class ControllerFixture(unittest.TestCase):
    def setUp(self):
        self.clock, self.trace, self.nodes, self.aliases = Clock(), [], {}, set()
        path = lambda value: MemoryPath(value, self.nodes, self.aliases)
        self.ctx = SimpleNamespace(base=path('/synthetic'), packet=path('/synthetic/packet'),
            obs=path('/synthetic/observer'), job=path('/synthetic/job'),
            digest='1' * 64, approval_sha='2' * 64,
            env={'PATH': '/synthetic/tools', 'LANG': 'C'},
            deadline_monotonic=lambda: 30)
        self.ctx.spec = {'python': '/synthetic/python', 'commands': {
            action: ['/synthetic/python', '-E', '-s', '-B',
                     '/synthetic/packet/observer/gate.py', action]
            for action in ('prepare', 'run', 'finish')}}
        self.ctx.spec['observer_read_commands'] = {'processes': ['synthetic-process-query']}
        self.ctx.allow_query = mock.Mock()
        self.admission = {'packet_manifest_sha256': self.ctx.digest,
                          'human_approval_sha256': self.ctx.approval_sha,
                          'finished_unix': 1000,
                          'conclusion': {'pass_admission': True}, 'errors': [],
                          'phase': 'prelaunch'}
        self.state = {'packet_manifest_sha256': self.ctx.digest,
                      'prepared': True, 'launched': False, 'finished': False,
                      'deadline_unix': 4600}
        self.nodes[str(self.ctx.job / 'state.json')] = self.state
        self.nodes[str(self.ctx.obs / 'heartbeat.json')] = {
            'packet_manifest_sha256': self.ctx.digest,
            'human_approval_sha256': self.ctx.approval_sha,
            'observed_at_unix': 1000}
        self.observer = {'pid': 72017, 'birth': 'Tue Oct 20 00:00:00 2026',
                         'actual_pgid': 72017,
                         'full_ps_command': '/synthetic/python -E -s -B /synthetic/observer.py run'}
        self.nodes[str(self.ctx.obs / 'baseline.json')] = {'observer_identity': self.observer}
        self.nodes[str(self.ctx.obs / 'heartbeat.json')]['observer_identity'] = self.observer
        self.process_snapshot = (b'72017 Tue Oct 20 00:00:00 2026 72017 1024 S '
                                 b'/synthetic/python -E -s -B /synthetic/observer.py run\n')
        self.query = mock.Mock(return_value=(self.process_snapshot,
                                            {'exit_code': 0, 'stderr_bytes': 0}))
        self.gate = {'admission_pass': True, 'errors': [], 'pid': PID,
                     'actual_pgid': PID, 'birth': 'Tue Oct 20 00:00:00 2026',
                     'full_ps_command': '/synthetic/python -E -s -B /synthetic/packet/observer/gate.py run',
                     'packet_manifest_sha256': self.ctx.digest,
                     'human_approval_sha256': self.ctx.approval_sha,
                     'observed_at_unix': 1000}
        self.pending_gates = {str(self.ctx.obs / (action + '-gate.json')): self.gate
                              for action in ('prepare', 'run', 'finish')}
        for action in ('prepare', 'finish'):
            self.pending_gates[str(self.ctx.obs / (action + '-gate.json'))] = {
                **self.gate, 'full_ps_command': ' '.join([
                    '/synthetic/python', '-E', '-s', '-B',
                    '/synthetic/packet/observer/gate.py', action])}
        self.proc = child(self.trace)
        self.proc.stdin = InputPipe('stdin', 12, self.trace)
        self.ops = Ops(self.clock, self.trace)
        self.ops.observations.append(False)  # Gate is alive before the G byte.
        self.ops.decode = lambda status: 0
        self.ready, self.reader = [('stdout', 'stderr')], Reader([b''], [b''])
        self.publications, self.publication_errors = [], {}
        self.before_read = None
        self.collected_deadlines = []
        self.collect_started = []
        self.spawn = mock.Mock(return_value=self.proc)
        patches = [
            mock.patch.object(controller, 'require_wait_support'),
            mock.patch.object(controller.subprocess, 'Popen', self.spawn),
            mock.patch.object(controller, 'BornPID', side_effect=self.born),
            mock.patch.object(controller, 'collect', side_effect=self.collect),
            mock.patch.object(controller, 'query', self.query),
            mock.patch.object(controller.os, 'getpid', return_value=PID + 100),
            mock.patch.object(controller, 'read_json', side_effect=self.read_json),
            mock.patch.object(controller, 'put_receipt', side_effect=self.publish),
            mock.patch.object(controller, 'sha_file', return_value='a' * 64),
            mock.patch.object(controller.time, 'time', side_effect=lambda: 1000 + self.clock.value),
            mock.patch.object(controller.time, 'monotonic', side_effect=self.clock.now),
            mock.patch.object(controller.time, 'sleep', side_effect=self.clock.sleep),
            mock.patch.object(runtime, '_UNRESOLVED', []),
        ]
        for name in ('waitid', 'wait4', 'signal_pid'):
            patches.append(mock.patch.object(runtime.ProcessOps, name,
                side_effect=AssertionError('Real process operation forbidden in fixture')))
        for name in ('kill', 'killpg'):
            patches.append(mock.patch.object(runtime.os, name,
                side_effect=AssertionError('Real signal forbidden in fixture')))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def born(self, proc, pid):
        self.owner = runtime.BornPID(proc, pid, self.ops)
        return self.owner

    def collect(self, born, deadline, stdout_cap, stderr_cap, **kwargs):
        self.collect_started.append(self.clock.value)
        self.collected_deadlines.append(deadline)
        self.selector = Selector(self.clock, self.trace, self.ready)
        return runtime.collect(born, deadline, stdout_cap, stderr_cap,
            selector_factory=lambda: self.selector, read=self.reader, **kwargs)

    def read_json(self, path):
        name = str(path)
        if self.before_read:
            self.before_read(name)
        if name not in self.nodes:
            raise ValueError('Synthetic missing record ' + name)
        return copy.deepcopy(self.nodes[name])

    def publish(self, ctx, name, value):
        self.publications.append((name, copy.deepcopy(value)))
        if name in self.publication_errors:
            raise self.publication_errors[name]
        self.nodes[str(self.ctx.obs / name)] = copy.deepcopy(value)
        if name.startswith('controller-launch-'):
            action = name[len('controller-launch-'):-len('.json')]
            gate_path = str(self.ctx.obs / (action + '-gate.json'))
            if gate_path in self.pending_gates:
                self.nodes[gate_path] = copy.deepcopy(self.pending_gates[gate_path])
        return 'b' * 64

    def reset_synthetic_run_namespace(self):
        # Each subtest is a distinct constructed fixture, never a real retry or
        # a request to clear historical files. All paths here are dictionary keys.
        for name in ('controller-launch-run.json', 'controller-return-run.json', 'run-gate.json'):
            self.nodes.pop(str(self.ctx.obs / name), None)

    def drive(self, action='run'):
        admission = copy.deepcopy(self.admission)
        admission['phase'] = {'prepare': 'baseline', 'run': 'prelaunch', 'finish': 'prefinish'}[action]
        return controller.drive(self.ctx, action, admission)

    def writes(self):
        return [x for x in self.trace if x[0] == 'write']

    def assert_closed_and_consumed(self, report):
        self.assertTrue(report['wait_consumed'])
        self.assertFalse(report['wait_lost'])
        self.assertTrue(all(getattr(self.proc, n).closed for n in ('stdin', 'stdout', 'stderr')))
        self.assertTrue(any(n == 'controller-return-' + report['action'] + '.json'
                            for n, _ in self.publications))


class ControllerTests(ControllerFixture):
    def test_exact_gate_release_uses_only_frozen_argv_and_environment(self):
        result = self.drive()
        self.assertTrue(result['complete'])
        self.assertTrue(result['released_G'])
        self.assertEqual(result['owner'], {'pid': PID,
                         'birth': 'Tue Oct 20 00:00:00 2026', 'actual_pgid': PID})
        self.assertEqual(self.writes(), [('write', b'G')])
        self.assertEqual(self.collected_deadlines, [30])
        args, kwargs = self.spawn.call_args
        self.assertEqual(args[0], self.ctx.spec['commands']['run'])
        self.assertEqual(kwargs['env'], self.ctx.env)
        self.assertEqual(kwargs['cwd'], self.ctx.base)
        self.assertFalse(kwargs['shell'])
        self.assertTrue(kwargs['close_fds'])
        self.assertEqual(kwargs['pass_fds'], ())
        self.assertTrue(kwargs['start_new_session'])
        self.assertEqual([n for n, _ in self.publications],
                         ['controller-launch-run.json', 'controller-return-run.json'])
        self.assert_closed_and_consumed(result)

    def test_stale_or_mismatched_independent_admission_never_spawns(self):
        variants = [('finished_unix', 970), ('finished_unix', 1001),
                    ('packet_manifest_sha256', 'foreign'),
                    ('human_approval_sha256', 'foreign'), ('errors', ['failed']),
                    ('conclusion', {'pass_admission': False}), ('phase', 'baseline')]
        for key, value in variants:
            with self.subTest(key=key, value=value):
                data = copy.deepcopy(self.admission)
                data[key] = value
                with self.assertRaises(ValueError):
                    controller.drive(self.ctx, 'run', data)
        self.spawn.assert_not_called()
        self.assertEqual(self.publications, [])

    def test_nondefault_wait_support_failure_is_before_spawn_and_publication(self):
        with mock.patch.object(controller, 'require_wait_support',
                               side_effect=runtime.CustodyError('SIGCHLD')):
            with self.assertRaises(runtime.CustodyError):
                self.drive()
        self.spawn.assert_not_called()
        self.assertEqual(self.publications, [])

    def test_used_prepare_or_unprepared_reused_cancelled_run_never_spawns(self):
        self.nodes[str(self.ctx.job)] = {}
        with self.assertRaises(ValueError):
            self.drive('prepare')
        self.nodes.pop(str(self.ctx.job))
        for key, value in [('prepared', False), ('launched', True), ('finished', True)]:
            with self.subTest(key=key):
                previous = self.state[key]
                self.state[key] = value
                with self.assertRaises(ValueError):
                    self.drive()
                self.state[key] = previous
        self.nodes[str(self.ctx.job / 'cancel.json')] = {}
        with self.assertRaises(ValueError):
            self.drive()
        self.spawn.assert_not_called()

    def test_stale_observer_and_wrong_frozen_gate_command_refuse_before_spawn(self):
        heartbeat = self.nodes[str(self.ctx.obs / 'heartbeat.json')]
        heartbeat['observed_at_unix'] = 989
        with self.assertRaises(ValueError):
            self.drive()
        heartbeat['observed_at_unix'] = 1000
        self.ctx.spec['commands']['run'][-1] = 'other-action'
        with self.assertRaises(ValueError):
            self.drive()
        self.spawn.assert_not_called()

    def test_fresh_heartbeat_cannot_replace_full_observer_incarnation_and_liveness(self):
        variants = [self.process_snapshot.replace(b'00:00:00', b'00:00:01'),
                    self.process_snapshot.replace(b'2026 72017', b'2026 72018'),
                    self.process_snapshot.replace(b'1024 S ', b'1024 Z '),
                    self.process_snapshot.replace(b'1024 S ', b'1024 T '),
                    self.process_snapshot.replace(b'observer.py run', b'other.py run'),
                    self.process_snapshot.replace(b'72017 Tue', b'72018 Tue')]
        for raw in variants:
            with self.subTest(raw=raw):
                self.query.return_value = (raw, {'exit_code': 0, 'stderr_bytes': 0})
                with self.assertRaises(ValueError):
                    self.drive()
        self.spawn.assert_not_called()

    def test_failed_observer_process_producer_cannot_admit_gate(self):
        for receipt in ({'exit_code': 1, 'stderr_bytes': 0},
                        {'exit_code': 0, 'stderr_bytes': 1}):
            with self.subTest(receipt=receipt):
                self.query.return_value = (self.process_snapshot, receipt)
                with self.assertRaises(ValueError):
                    self.drive()
        self.spawn.assert_not_called()

    def test_observer_heartbeat_keeps_incarnation_when_RSS_and_live_state_change(self):
        self.nodes[str(self.ctx.obs / 'baseline.json')]['observer_identity'] = {
            **self.observer, 'rss_kib': 1024, 'state': 'S'}
        heartbeat = self.nodes[str(self.ctx.obs / 'heartbeat.json')]
        for state, rss in (('R', 2048), ('S', 3072)):
            with self.subTest(state=state):
                heartbeat['observer_identity'] = {
                    **self.observer, 'rss_kib': rss, 'state': state}
                self.query.return_value = (self.process_snapshot.replace(
                    b'1024 S ', (str(rss) + ' ' + state + ' ').encode()),
                    {'exit_code': 0, 'stderr_bytes': 0})
                controller.observer_current(self.ctx, 1000)
        for key, value in (('pid', 72018), ('birth', 'Tue Oct 20 00:00:01 2026'),
                           ('actual_pgid', 72018), ('full_ps_command', '/foreign')):
            with self.subTest(key=key):
                heartbeat['observer_identity'] = {
                    **self.observer, 'rss_kib': 2048, 'state': 'R', key: value}
                with self.assertRaises(ValueError):
                    controller.observer_current(self.ctx, 1000)
        self.spawn.assert_not_called()

    def test_gate_wrong_incarnation_binding_or_admission_denies_G_and_finalizes(self):
        # Fresh independent records must bind the actually born gate, not a
        # foreign pid/group or a prior packet/approval/timestamp.
        cases = [('pid', PID + 1), ('actual_pgid', PID + 1),
                 ('pid', True), ('actual_pgid', True), ('birth', []),
                 ('birth', [100, 200]), ('birth', True),
                 ('full_ps_command', 'synthetic wrong gate command'),
                 ('full_ps_command', None),
                 ('packet_manifest_sha256', 'foreign'),
                 ('human_approval_sha256', 'foreign'), ('observed_at_unix', 999),
                 ('admission_pass', False), ('errors', ['independent refusal'])]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.clock.value = 0
                self.trace.clear()
                self.reader = Reader([b''], [b''])
                self.reset_synthetic_run_namespace()
                data = copy.deepcopy(self.gate)
                if key == 'full_ps_command' and value is None:
                    data.pop(key)
                else:
                    data[key] = value
                self.pending_gates[str(self.ctx.obs / 'run-gate.json')] = data
                # A separate synthetic process lifecycle per attempt.
                self.proc = child(self.trace)
                self.proc.stdin = InputPipe('stdin', 12, self.trace)
                self.spawn.return_value = self.proc
                self.ops.observations.clear()
                self.ops.default_exited = True
                result = self.drive()
                self.assertFalse(result['released_G'])
                self.assertFalse(result['complete'])
                self.assertIsNotNone(result['pre_release_error'])
                self.assert_closed_and_consumed(result)
        self.assertEqual(self.writes(), [])

    def test_launch_receipt_failure_denies_release_but_return_receipt_still_attempted(self):
        self.publication_errors['controller-launch-run.json'] = OSError('launch publication failed')
        result = self.drive()
        self.assertFalse(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertIn('launch publication failed', result['pre_release_error'])
        self.assertEqual(self.writes(), [])
        self.assert_closed_and_consumed(result)

    def test_incomplete_G_write_never_reports_confirmed_release(self):
        for count in (0, None, 2):
            with self.subTest(count=count):
                self.clock.value = 0
                self.trace.clear()
                self.reset_synthetic_run_namespace()
                self.proc = child(self.trace)
                self.proc.stdin = InputPipe('stdin', 12, self.trace)
                self.proc.stdin.write_result = count
                self.spawn.return_value = self.proc
                self.ops.observations.clear()
                self.ops.observations.append(False)
                self.reader = Reader([b''], [b''])
                result = self.drive()
                self.assertFalse(result['released_G'])
                self.assertFalse(result['complete'])
                self.assertIsNotNone(result['pre_release_error'])
                self.assertTrue(result['gate_release_uncertain'])
                self.assert_closed_and_consumed(result)

    def test_release_flush_error_is_failure_with_owned_cleanup_and_return_record(self):
        self.proc.stdin.flush_fail = True
        result = self.drive()
        self.assertFalse(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertIn('flush failure', result['pre_release_error'])
        self.assertTrue(result['gate_release_uncertain'])
        self.assertEqual(self.writes(), [('write', b'G')])
        # A failed flush after attempting G cannot prove no dispatch; only an
        # incomplete result and independent owned cleanup are asserted here.
        self.assert_closed_and_consumed(result)

    def test_missing_gate_has_no_release_and_original_4point5_second_wait(self):
        self.pending_gates.pop(str(self.ctx.obs / 'run-gate.json'))
        self.ops.default_exited = False
        result = self.drive()
        self.assertFalse(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertEqual(self.writes(), [])
        self.assertEqual(len(self.collect_started), 1)
        self.assertGreaterEqual(self.collect_started[0], 4.5)
        self.assertLessEqual(self.collect_started[0], 4.8)
        self.assertGreaterEqual(self.clock.value, self.collect_started[0] + 10)
        self.assertLessEqual(self.clock.value, 14.8)
        self.assertEqual([x for x in self.trace if x[0] == 'signal'],
                         [('signal', PID, signal.SIGTERM), ('signal', PID, signal.SIGKILL)])
        self.assertEqual(self.collected_deadlines, [30])
        self.assert_closed_and_consumed(result)

    def test_same_old_bad_path_exited_leader_descendant_pipe_cannot_hang(self):
        self.ready, self.reader = [], Reader()
        result = self.drive()
        self.assertTrue(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertTrue(result['timeout'])
        self.assertLessEqual(self.clock.value, 5.3)
        self.assertEqual(self.collected_deadlines, [30])
        self.assertFalse(any(x[0] == 'signal' for x in self.trace))
        self.assert_closed_and_consumed(result)

    def test_observer_withdraws_after_G_even_when_leader_has_already_exited(self):
        self.ready, self.reader = [], Reader()
        reads = []
        def withdraw(name):
            if name.endswith('/heartbeat.json'):
                reads.append(name)
                if len(reads) == 2:
                    self.nodes[str(self.ctx.obs / 'observer-failed.json')] = {}
                    raise ValueError('observer withdrew admission')
        self.before_read = withdraw
        result = self.drive()
        self.assertTrue(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertIn('withdrew', result['primary_error']['error'])
        self.assertLessEqual(self.clock.value, 5.3)
        self.assertEqual(self.writes(), [('write', b'G')])
        self.assert_closed_and_consumed(result)

    def test_observer_becomes_stale_before_gate_admission_no_G_but_all_finalizers(self):
        self.pending_gates.pop(str(self.ctx.obs / 'run-gate.json'))
        self.ops.default_exited = False
        reads = []
        def stale(name):
            if name.endswith('/heartbeat.json'):
                reads.append(name)
                if len(reads) == 2:
                    raise ValueError('stale independent observer before release')
        self.before_read = stale
        result = self.drive()
        self.assertFalse(result['released_G'])
        self.assertFalse(result['complete'])
        self.assertIn('stale independent observer', result['pre_release_error'])
        self.assertEqual(self.writes(), [])
        self.assert_closed_and_consumed(result)

    def test_closed_stream_and_wait_failures_do_not_skip_return_publication(self):
        self.gate['admission_pass'] = False
        self.proc.stdout.fail = self.proc.stderr.fail = True
        self.ops.waits.append(ChildProcessError('lost after denial'))
        self.publication_errors['controller-return-run.json'] = OSError('return publication failed')
        result = self.drive()
        self.assertFalse(result['complete'])
        self.assertFalse(result['released_G'])
        self.assertTrue(result['wait_lost'])
        self.assertEqual({x['stage'] for x in result['cleanup']['errors']},
                         {'stdout', 'stderr', 'reap'})
        self.assertEqual(result['publication_errors'][0]['stage'], 'return_receipt')
        self.assertEqual(self.writes(), [])
        self.assertTrue(all(('close', n) in self.trace for n in ('stdin', 'stdout', 'stderr')))

    def test_output_return_record_retains_bounded_bytes_hashes_and_nonzero_status(self):
        self.ready = [('stdout', 'stderr'), ('stdout', 'stderr')]
        self.reader = Reader([b'fixture-output', b''], [b'warning', b''])
        self.ops.decode = lambda status: 7
        result = self.drive()
        self.assertTrue(result['complete'])  # Transport completeness, not gate success.
        self.assertEqual(result['exit_code'], 7)
        self.assertEqual(result['streams']['stdout']['bytes'], 14)
        self.assertEqual(result['streams']['stdout']['sha256'], hashlib.sha256(b'fixture-output').hexdigest())
        self.assertEqual(result['streams']['stderr']['bytes'], 7)
        self.assert_closed_and_consumed(result)

    def test_finish_keeps_original_total_deadline_and_does_not_require_live_observer(self):
        self.nodes[str(self.ctx.obs / 'observer-failed.json')] = {}
        self.nodes.pop(str(self.ctx.obs / 'heartbeat.json'))
        self.state['prepared'] = False
        self.state['finished'] = True
        result = self.drive('finish')
        self.assertTrue(result['released_G'])
        self.assertEqual(self.collected_deadlines, [30])
        self.assert_closed_and_consumed(result)

    def test_original_run_work_cutoff_never_becomes_a_new_runtime_budget(self):
        self.state['deadline_unix'] = 1900  # Work allowance ends exactly now.
        with self.assertRaises(ValueError):
            self.drive()
        self.spawn.assert_not_called()

    def test_any_used_or_symlinked_controller_gate_namespace_refuses_before_spawn(self):
        names = ('controller-launch-run.json', 'controller-return-run.json', 'run-gate.json')
        for name in names:
            for symlink in (False, True):
                with self.subTest(name=name, symlink=symlink):
                    path = str(self.ctx.obs / name)
                    if symlink:
                        self.aliases.add(path)
                    else:
                        self.nodes[path] = {'old': True}
                    with self.assertRaises(ValueError):
                        self.drive()
                    self.nodes.pop(path, None)
                    self.aliases.discard(path)
        self.spawn.assert_not_called()
        self.assertEqual(self.publications, [])


if __name__ == '__main__':
    unittest.main()
