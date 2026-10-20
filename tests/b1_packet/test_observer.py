"""O1 synthetic witnesses. All process/tool/publication interfaces are mocked.

These tests make no host queries, imports of native executors, archive extraction,
signals or candidate launches. Literal byte fixtures are independent of producers.
"""
import base64
import copy
import fnmatch
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import tarfile
import zlib
from unittest import mock

import common
import observer
import runtime
import terminal


BIRTH = 'Tue Oct 20 00:00:00 2026'


def row(pid=41, birth=BIRTH, pgid=None, command='/synthetic/worker', state='S'):
    return dict(pid=pid, birth=birth, actual_pgid=pid if pgid is None else pgid,
                rss_kib=128, state=state, full_ps_command=command)


def command(raw=b'', argv=None, code=0, stderr=b'', **changes):
    value = dict(argv=argv or ['synthetic-query'], exit_code=code, complete=True,
                 timeout=False, started_unix=1000, finished_unix=1001, raw_complete=True)
    for name, data in (('stdout', raw), ('stderr', stderr)):
        value.update({name + '_bytes': len(data),
                      name + '_sha256': hashlib.sha256(data).hexdigest(),
                      name + '_base64': base64.b64encode(data).decode()})
    value.update(changes)
    return value


class MemoryPath:
    """Only the finite path operations used for atomic record discovery."""
    def __init__(self, value, nodes):
        self.value, self.nodes = str(value), nodes

    def __truediv__(self, name):
        return MemoryPath(self.value + '/' + name, self.nodes)

    def __str__(self):
        return self.value

    @property
    def suffix(self):
        return Path(self.value).suffix

    def with_suffix(self, suffix):
        return MemoryPath(Path(self.value).with_suffix(suffix), self.nodes)

    def relative_to(self, other):
        return Path(self.value).relative_to(str(other))

    def exists(self):
        return self.value in self.nodes

    def is_file(self):
        return self.exists() and self.nodes[self.value] is not None

    def is_symlink(self):
        return False

    def glob(self, pattern):
        prefix = self.value + '/'
        return [MemoryPath(name, self.nodes) for name in self.nodes
                if name.startswith(prefix) and '/' not in name[len(prefix):]
                and fnmatch.fnmatchcase(name[len(prefix):], pattern)]

    def __lt__(self, other):
        return self.value < str(other)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.nodes, self.published = {}, {}
        path = lambda name: MemoryPath('/synthetic/' + name, self.nodes)
        self.ctx = SimpleNamespace(base=path('base'), job=path('job'), obs=path('obs'),
            packet=path('packet'), approval_path=path('approval.json'),
            digest='1' * 64, approval_sha='2' * 64, env={'LANG': 'C'},
            manifest={'source_commit': '3' * 40, 'source_tree': '4' * 40,
                      'source_clone': '/synthetic/source'})
        self.ctx.spec = {'python': '/synthetic/python', 'commands': {}, 'controller_argv': {},
                         'coordinator_after_gate_argv': {}}
        for action in observer.ACTIONS:
            self.ctx.spec['commands'][action] = ['/synthetic/python', '-E', '-s', '-B',
                                                '/synthetic/gate.py', action]
            self.ctx.spec['controller_argv'][action] = ['/synthetic/python', '-E', '-s', '-B',
                                                       '/synthetic/controller.py', action]
            self.ctx.spec['coordinator_after_gate_argv'][action] = ['/synthetic/host.py', action]
        self.nodes[str(self.ctx.packet / 'COMMANDS.json')] = self.ctx.spec
        patches = [mock.patch.object(common, 'read_json', side_effect=self.read),
            mock.patch.object(common, 'read_regular', side_effect=self.raw),
            mock.patch.object(common, 'sha_file', side_effect=lambda p: observer.digest(self.raw(p))),
            mock.patch.object(common, 'put_receipt', side_effect=self.publish),
            mock.patch.object(common, 'append_journal'),
            mock.patch.object(runtime, 'query', side_effect=AssertionError('Actual query forbidden')),
            mock.patch.object(runtime.subprocess, 'Popen', side_effect=AssertionError('Actual child forbidden')),
            mock.patch.object(observer.time, 'time', return_value=1002),
            mock.patch.object(observer.time, 'monotonic', return_value=20)]
        for patch in patches:
            patch.start(); self.addCleanup(patch.stop)

    def read(self, path):
        value = self.nodes[str(path)]
        return json.loads(value) if isinstance(value, bytes) else copy.deepcopy(value)

    def raw(self, path, cap=33554432):
        value = self.nodes[str(path)]
        return value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()

    def publish(self, ctx, name, value, emergency=False):
        self.assertNotIn(name, self.published)
        self.published[name] = copy.deepcopy(value)
        return observer.digest(json.dumps(value, sort_keys=True).encode())


class LedgerTests(Fixture):
    def test_late_alias_inherits_exact_historical_observation_after_exit(self):
        ledger = observer.ProcessLedger()
        ledger.ingest('worker.json', {'pid': 41, 'birth': BIRTH, 'pgid': 41}, 'a', {41: row()})
        ledger.observe({41: row()})
        ledger.ingest('completion.json', {'owner_pid': 41}, 'b', {})
        ledger.observe({})
        final = ledger.snapshot({})
        self.assertTrue(final['roles']['completion.json:owner_pid']['positively_observed'])
        self.assertTrue(final['identity_ledger_complete'])
        self.assertFalse(final['observation_grants_signal_rights'])

    def test_actual_guardian_group_is_preserved_and_role_rebinding_refuses(self):
        ledger = observer.ProcessLedger()
        ledger.ingest('worker', {'pid': 41, 'birth': BIRTH, 'pgid': 41,
                                'guardian_pid': 42, 'guardian_birth': BIRTH},
                      'a', {41: row(), 42: row(42, pgid=41)})
        ledger.observe({41: row(), 42: row(42, pgid=41)})
        self.assertEqual(ledger.snapshot({})['roles']['worker:guardian_pid']['identity']['actual_pgid'], 41)
        with self.assertRaisesRegex(ValueError, 'Role cannot change'):
            ledger.ingest('worker', {'pid': 43, 'birth': BIRTH, 'pgid': 43}, 'b', {43: row(43)})

    def test_unknown_alias_and_reused_pid_do_not_create_history(self):
        ledger = observer.ProcessLedger()
        ledger.ingest('late', {'pid': 41}, 'a', {})
        ledger.observe({41: row(birth='different birth')})
        self.assertFalse(ledger.snapshot({})['identity_ledger_complete'])
        ledger = observer.ProcessLedger()
        ledger.declare('worker', 41, BIRTH, 41); ledger.observe({41: row()})
        reused = {41: row(birth='different birth', pgid=99)}
        ledger.observe(reused)
        final = ledger.snapshot(reused)
        self.assertTrue(final['identity_ledger_complete'])
        self.assertEqual(len(final['reused_pid_witnesses']), 1)
        self.assertFalse(final['reused_pid_witnesses'][0]['observer_signal_authority'])
        changed = ledger.snapshot({41: row(pgid=99)})
        self.assertIn('worker:actual-group-changed', changed['errors'])

    def test_new_record_has_one_complete_snapshot_grace_only(self):
        ledger = observer.ProcessLedger(); ledger.sample_started = 1001
        ledger.ingest('late', {'pid': 41, 'birth': BIRTH, 'pgid': 41}, 'a', {})
        self.assertEqual(ledger.snapshot({})['awaiting_next_complete_snapshot'], ['late:pid'])
        ledger.sample_started = 1003; ledger.observe({})
        self.assertTrue(ledger.snapshot({})['errors'])

    def test_ready_file_consumed_with_owner_guardian_and_term_bindings(self):
        self.nodes[str(self.ctx.job)] = None
        owner = dict(pid=41, birth=BIRTH, pgid=41, guardian_pid=42,
                     guardian_birth=BIRTH, session_id='synthetic-session')
        ready = dict(pid=42, birth=BIRTH, pgid=41, owner_pid=41,
                     owner_birth=BIRTH, session_id='synthetic-session', term_ignored=True)
        self.nodes[str(self.ctx.job / 'control/worker.json')] = owner
        self.nodes[str(self.ctx.job / 'control/worker.ready')] = ready
        ledger = observer.ProcessLedger(); rows = {41: row(), 42: row(42, pgid=41)}
        changes = observer.collect_records(self.ctx, ledger, rows)
        self.assertIn('control/worker.ready', changes)
        self.assertTrue(ledger.snapshot(rows)['identity_ledger_complete'])
        for field, bad in [('term_ignored', False), ('session_id', 'other'),
                           ('owner_birth', 'other'), ('pgid', 42)]:
            self.nodes[str(self.ctx.job / 'control/worker.ready')] = {**ready, field: bad}
            with self.subTest(field=field), self.assertRaises(ValueError):
                observer.collect_records(self.ctx, observer.ProcessLedger(), rows)

    def test_state_coordinator_can_change_only_to_separately_witnessed_action(self):
        self.nodes[str(self.ctx.job)] = None
        state_path = str(self.ctx.job / 'state.json')
        ledger = observer.ProcessLedger()
        for action, pid in [('prepare', 41), ('run', 43)]:
            ledger.coordinator(action, row(pid))
            self.nodes[state_path] = dict(coordinator_pid=pid, coordinator_birth=BIRTH)
            observer.collect_records(self.ctx, ledger, {pid: row(pid)})
        self.assertTrue(ledger.snapshot({})['identity_ledger_complete'])
        self.nodes[state_path]['coordinator_pid'] = 49
        with self.assertRaisesRegex(ValueError, 'independent action gate'):
            observer.collect_records(self.ctx, ledger, {49: row(49)})

    def test_plain_jobwatch_ready_binds_exact_state_new_session_and_full_command(self):
        self.nodes[str(self.ctx.job)] = None
        self.nodes[str(self.ctx.job / 'state.json')] = dict(job_guardian_pid=44,
                                                          job_guardian_birth=BIRTH)
        ready_path = str(self.ctx.job / 'control/jobwatch.ready')
        self.nodes[ready_path] = b'ready\n'
        guardian = row(44, command='/synthetic/python /synthetic/packet/executor/host.py'
                       ' _jobwatch /synthetic/job')
        ledger = observer.ProcessLedger()
        changes = observer.collect_records(self.ctx, ledger, {44: guardian})
        self.assertIn('control/jobwatch.ready', changes)
        self.assertTrue(ledger.snapshot({44: guardian})['identity_ledger_complete'])
        # Retained readiness refers to positive history after the guardian exits.
        observer.collect_records(self.ctx, ledger, {})
        self.assertTrue(ledger.snapshot({})['identity_ledger_complete'])
        for field, bad in [('actual_pgid', 99), ('full_ps_command', '/unrelated')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                observer.collect_records(self.ctx, observer.ProcessLedger(),
                                         {44: {**guardian, field: bad}})
        for bad in (b'ready', b'ready\nextra\n', b'{}', b''):
            self.nodes[ready_path] = bad
            with self.subTest(raw=bad), self.assertRaisesRegex(ValueError, 'literal'):
                observer.collect_records(self.ctx, observer.ProcessLedger(), {44: guardian})
        del self.nodes[ready_path]
        self.nodes[str(self.ctx.job / 'control/unknown.ready')] = b'ready\n'
        with self.assertRaises(ValueError):
            observer.collect_records(self.ctx, observer.ProcessLedger(), {44: guardian})

    def test_jobwatch_publication_grace_needs_following_complete_snapshot(self):
        self.nodes[str(self.ctx.job)] = None
        self.nodes[str(self.ctx.job / 'state.json')] = {}
        self.nodes[str(self.ctx.job / 'control/jobwatch.ready')] = b'ready\n'
        ledger = observer.ProcessLedger(); ledger.sample_started = 1001
        observer.collect_records(self.ctx, ledger, {})
        self.assertIn('control/jobwatch.ready:guardian',
                      ledger.snapshot({})['awaiting_next_complete_snapshot'])
        ledger.sample_started = 1003
        observer.collect_records(self.ctx, ledger, {})
        self.assertTrue(ledger.snapshot({})['errors'])


class ProducerTests(Fixture):
    def test_process_parser_literal_complete_unique_snapshot(self):
        raw = b'41 Tue Oct 20 00:00:00 2026 17 128 S /synthetic/worker --arg\n'
        self.assertEqual(observer.parse_processes(raw)[41]['actual_pgid'], 17)
        for bad in (b'', raw[:-1], raw + raw, raw.replace(b'128', b'-1'),
                    raw.replace(b'--arg', b'--ar\tg'), b'41 incomplete\n'):
            with self.subTest(raw=bad), self.assertRaises(ValueError):
                observer.parse_processes(bad)

    def test_readonly_producer_status_stderr_timeout_and_bytes_are_binding(self):
        for changes in ({'exit_code': 1}, {'stderr_bytes': 1}, {'complete': False},
                        {'timeout': True}, {'stdout_bytes': 7}, {'stdout_sha256': 'wrong'}):
            with self.subTest(changes=changes), mock.patch.object(runtime, 'query',
                    return_value=(b'x', command(b'x', **changes))), self.assertRaises(ValueError):
                observer.checked_query(self.ctx, ['synthetic'])

    def test_process_queries_never_persist_global_raw_argv(self):
        raw = b'41 Tue Oct 20 00:00:00 2026 41 128 S /synthetic/worker\n'
        with mock.patch.object(runtime, 'query', return_value=(raw, command(raw))) as query:
            observer.processes(self.ctx)
        self.assertIs(query.call_args.kwargs['retain_raw'], False)

    def test_typed_handles_preserve_empty_names_and_incarnation_uncertainty(self):
        rows = {41: row()}
        for name, after, uncertain in [('/unrelated/file', rows, False), ('', rows, True),
                                     ('/unrelated/file', {41: row(birth='reused')}, True)]:
            raw = ('p41\nf3\ntREG\nD0x1\ni7\nn' + name + '\n').encode()
            argv = ['/usr/sbin/lsof', '-nP', '-F', 'pftDin']
            with self.subTest(name=name, uncertain=uncertain), mock.patch.object(
                    runtime, 'query', return_value=(raw, command(raw, argv))):
                value, _ = observer.observe_handles(self.ctx, rows, after)
            self.assertEqual(value['visibility_uncertain'], uncertain)
            self.assertFalse(value['global_coverage_claimed'])
            self.assertFalse(value['available_no_match'])
            self.assertEqual(zlib.decompress(base64.b64decode(value['stdout_zlib_base64'])), raw)

    def test_handle_matches_include_deleted_paths_and_nonzero_is_not_absence(self):
        raw = b'p41\nf3\ntREG\nD0x1\ni7\nn/synthetic/job/work/a (deleted)\n'
        argv = ['/usr/sbin/lsof', '-nP', '-F', 'pftDin']
        with mock.patch.object(runtime, 'query', return_value=(raw, command(raw, argv))):
            value, _ = observer.observe_handles(self.ctx, {41: row()}, {41: row()})
        self.assertEqual(len(value['matching_disposable_handles']), 1)
        with mock.patch.object(runtime, 'query', return_value=(b'', command(b'', argv, code=1))), \
                self.assertRaisesRegex(ValueError, 'typed handle'):
            observer.observe_handles(self.ctx, {41: row()}, {41: row()})

    def test_complete_global_raw_above_subtree_cap_is_lossless_and_bounded(self):
        raw = b''.join(('p%d\nf3\ntREG\nD0x1\ni7\nn/unrelated/' % pid).encode()
                       + b'x' * 150000 + b'\n' for pid in range(100, 120))
        rows = {pid: row(pid) for pid in range(100, 120)}
        producer = command(raw, ['/usr/sbin/lsof', '-nP', '-F', 'pftDin'],
                           raw_complete=False, stdout_base64=None, stderr_base64=None)
        value = observer.global_handles(raw, producer, rows, rows, self.ctx.job)
        self.assertGreater(len(raw), 2968163)
        self.assertEqual(zlib.decompress(base64.b64decode(value['stdout_zlib_base64'])), raw)
        self.assertTrue(value['raw_complete'])
        self.assertFalse(value['global_coverage_claimed'])
        self.assertEqual(value['descriptors'], [])
        self.assertEqual(value['descriptor_count'], 20)
        self.assertLess(len(json.dumps(value)), 1572864)
        self.assertEqual(observer.decode_global_raw(value), raw)

    def test_global_counts_and_examples_remain_bounded_without_reclassifying_types(self):
        raw = b'p41\n' + b''.join(('f%d\ntPIPE\nn\n' % fd).encode() for fd in range(1200))
        value = observer.global_handles(raw, command(raw), {41: row()}, {41: row()}, self.ctx.job)
        self.assertEqual(value['unnamed_or_incomplete_descriptors'], 1200)
        self.assertEqual(value['missing_name_count'], 1200)
        self.assertEqual(len(value['descriptors']), 16)
        self.assertTrue(value['visibility_uncertain'])
        self.assertFalse(value['global_coverage_claimed'])
        self.assertEqual(observer.decode_global_raw(value), raw)

    def test_baseline_withholds_before_prepare_for_PIPE_and_unobserved_scanner_incarnation(self):
        cases = [
            (b'p41\nf3\ntPIPE\nD0x1\ni7\nn->0x123\n', {41: row()}, {41: row()}),
            (b'p42\nf3\ntREG\nD0x1\ni7\nn/unrelated/scanner\n', {41: row()}, {41: row()}),
            (b'p42\nf3\ntREG\nD0x1\ni7\nn/unrelated/new-process\n',
             {41: row()}, {41: row(), 42: row(42)}),
        ]
        for raw, before, after in cases:
            with self.subTest(raw=raw):
                self.published.clear()
                handles = observer.global_handles(raw, command(raw), before, after, self.ctx.job)
                self.assertTrue(handles['visibility_uncertain'])
                with mock.patch.object(observer, 'verify_source_tools', return_value=([], 1)), \
                        mock.patch.object(observer, 'processes', return_value=(before, command())), \
                        mock.patch.object(observer.os, 'getpid', return_value=41), \
                        mock.patch.object(observer, 'observe_handles', return_value=(handles, command())), \
                        mock.patch.object(observer, 'capacity') as capacity, \
                        mock.patch.object(observer, 'heartbeat') as heartbeat:
                    with self.assertRaisesRegex(ValueError, 'admission withheld'):
                        observer.baseline(self.ctx)
                capacity.assert_not_called()
                heartbeat.assert_not_called()
                rejected = self.published['baseline.json']
                self.assertFalse(rejected['admission_pass'])
                self.assertFalse(rejected['conclusion']['pass_admission'])
                self.assertTrue(rejected['conclusion']['native_attempt_not_started'])
                self.assertEqual(observer.decode_global_raw(rejected['handle_observation']), raw)
                self.assertFalse(self.ctx.job.exists())

    def test_compressed_witness_reader_rejects_truncation_trailing_and_zipbomb(self):
        raw = b'p41\nf3\ntREG\nD0x1\ni7\nn/unrelated\n'
        value = observer.global_handles(raw, command(raw), {41: row()}, {41: row()}, self.ctx.job)
        compressed = base64.b64decode(value['stdout_zlib_base64'])
        for altered in (compressed[:-1], compressed + b'trailing', compressed + compressed):
            receipt = {**value, 'stdout_zlib_base64': base64.b64encode(altered).decode(),
                       'compressed_stdout_bytes': len(altered),
                       'compressed_stdout_sha256': observer.digest(altered)}
            with self.subTest(length=len(altered)), self.assertRaises((ValueError, zlib.error)):
                observer.decode_global_raw(receipt)
        compressed = zlib.compress(b'x' * 100)
        receipt = {**value, 'stdout_bytes': 8, 'stdout_zlib_base64': base64.b64encode(compressed).decode(),
                   'compressed_stdout_bytes': len(compressed),
                   'compressed_stdout_sha256': observer.digest(compressed)}
        with mock.patch.object(observer, 'GLOBAL_RAW_CAP', 8), self.assertRaisesRegex(ValueError, 'oversized'):
            observer.decode_global_raw(receipt)

    def test_global_unknown_truncated_duplicate_and_per_process_overflow_refuse(self):
        good = b'p41\nf3\ntREG\nD0x1\ni7\nn/unrelated\n'
        for bad in (good[:-1], good + good, good.replace(b'tREG', b'qUNKNOWN'),
                    b'p41\nf3\ntREG\nD0x1\ni7\nn/' + b'x' * 262144 + b'\n'):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                observer.global_handles(bad, command(bad), {41: row()}, {41: row()}, self.ctx.job)
        with mock.patch.object(observer.zlib, 'compress', return_value=b'x' * 786433), \
                self.assertRaisesRegex(ValueError, 'witness budget'):
            observer.global_handles(good, command(good), {41: row()}, {41: row()}, self.ctx.job)


class GateTests(Fixture):
    def setUp(self):
        super().setUp()
        self.launch = dict(action='prepare', pid=41, controller_pid=42, started_unix=1000,
            packet_manifest_sha256=self.ctx.digest, human_approval_sha256=self.ctx.approval_sha,
            argv=self.ctx.spec['commands']['prepare'], cwd=str(self.ctx.base),
            environment=self.ctx.env, exact_environment_sha256=observer.environment_hash(self.ctx.env))
        self.nodes[str(self.ctx.obs / 'controller-launch-prepare.json')] = self.launch
        self.rows = {41: row(command=' '.join(self.ctx.spec['commands']['prepare'])),
                     42: row(42, command=' '.join(self.ctx.spec['controller_argv']['prepare']))}
        self.window = mock.patch.object(observer, 'check_window'); self.window.start()
        self.addCleanup(self.window.stop)
        self.admission = mock.patch.object(observer, 'fresh_admission'); self.admission.start()
        self.addCleanup(self.admission.stop)

    def test_actual_gate_and_controller_full_identity_precede_release(self):
        value = observer.capture_gate(self.ctx, 'prepare', self.rows, command())
        self.assertEqual(value['controller_identity'], self.rows[42])
        self.assertEqual(value['actual_pgid'], 41)
        self.assertEqual(value['exact_expected_exec_argv'], ['/synthetic/host.py', 'prepare'])
        self.assertFalse(value['observation_grants_signal_rights'])
        self.assertIn('prepare-gate.json', self.published)

    def test_gate_group_argv_status_and_launch_binding_refuse(self):
        for who, field, bad in [(41, 'actual_pgid', 99), (42, 'actual_pgid', 41),
                                (41, 'full_ps_command', '/unexpected'), (42, 'state', 'T')]:
            rows = copy.deepcopy(self.rows); rows[who][field] = bad
            with self.subTest(who=who, field=field), self.assertRaises(ValueError):
                observer.capture_gate(self.ctx, 'prepare', rows, command())
        for field, bad in [('human_approval_sha256', 'wrong'), ('environment', {}),
                           ('started_unix', 990), ('argv', ['unexpected'])]:
            self.nodes[str(self.ctx.obs / 'controller-launch-prepare.json')] = {**self.launch, field: bad}
            with self.subTest(field=field), self.assertRaises(ValueError):
                observer.capture_gate(self.ctx, 'prepare', self.rows, command())

    def test_snapshot_before_launch_and_missing_controller_refuse(self):
        with self.assertRaisesRegex(ValueError, 'predates'):
            observer.capture_gate(self.ctx, 'prepare', self.rows, command(finished_unix=999))
        with self.assertRaisesRegex(ValueError, 'positively present'):
            observer.capture_gate(self.ctx, 'prepare', {41: self.rows[41]}, command())

    def test_finished_run_does_not_accept_older_prepare_return(self):
        ledger = observer.ProcessLedger(); ledger.coordinator('run', row(43))
        self.nodes[str(self.ctx.obs / 'controller-return-prepare.json')] = self.launch
        state = dict(finished=True, coordinator_pid=43, coordinator_birth=BIRTH)
        self.assertFalse(observer.terminal_return(self.ctx, ledger, state))
        value = dict(action='run', pid=43, packet_manifest_sha256=self.ctx.digest,
                     human_approval_sha256=self.ctx.approval_sha, wait_consumed=True, wait_lost=False)
        self.nodes[str(self.ctx.obs / 'controller-return-run.json')] = value
        self.assertTrue(observer.terminal_return(self.ctx, ledger, state))
        self.nodes[str(self.ctx.obs / 'controller-return-run.json')]['wait_lost'] = True
        with self.assertRaises(ValueError):
            observer.terminal_return(self.ctx, ledger, state)


class PrelaunchTests(Fixture):
    def setUp(self):
        super().setUp()
        binary = bytearray(64); binary[:6] = b'\x7fELF\x02\x01'; binary[7] = 12
        binary[18:20] = (183).to_bytes(2, 'little')
        self.binary = bytes(binary)
        item = lambda raw, mode=0o644: dict(kind='file', mode=mode, bytes=len(raw),
                                            sha256=observer.digest(raw))
        directory = dict(kind='directory', mode=0o755)
        self.payload = {'.': directory, 'vectivium': item(self.binary, 0o755)}
        self.inventory = {'.': directory, 'payload': directory,
                          'payload/vectivium': item(self.binary, 0o755)}
        for name in ('install79.iso', 'payload.iso', 'edk2-aarch64-code.fd', 'edk2-arm-vars.fd'):
            self.inventory[name] = item(name.encode())
            self.nodes[str(self.ctx.job / 'inputs' / name)] = name.encode()
        self.state = dict(prepared=True, launched=False, finished=False, phase='prepared',
            packet_manifest_sha256=self.ctx.digest, source_commit=self.ctx.manifest['source_commit'],
            deadline_unix=5000, deadline_monotonic=4000, job_guardian_pid=44, job_guardian_birth=BIRTH,
            input_hashes={name: value['sha256'] for name, value in self.inventory.items()
                          if value['kind'] == 'file'})
        self.nodes[str(self.ctx.job / 'state.json')] = self.state
        self.nodes[str(self.ctx.job / 'inputs/payload/vectivium')] = self.binary
        self.build = dict(binary_sha256=observer.digest(self.binary), bytes=64,
                          OSABI=12, source_commit=self.ctx.manifest['source_commit'])
        self.nodes[str(self.ctx.job / 'evidence/build.json')] = self.build
        self.pins = dict(objects=[dict(url='https://invalid.example/install79.iso',
            bytes=len(b'install79.iso'), sha256=observer.digest(b'install79.iso'))], tools={
            'go': {'path': '/synthetic/go'},
            **{name: {'sha256': observer.digest(name.encode())}
               for name in ('edk2-aarch64-code.fd', 'edk2-arm-vars.fd')}})
        self.nodes[str(self.ctx.packet / 'inputs.json')] = self.pins
        self.cross = dict(argv=['/usr/bin/sandbox-exec', '-f', str(self.ctx.job / 'work/build.sb'),
            '/synthetic/go', 'build', '-p=1', '-trimpath', '-buildvcs=false', '-ldflags=-buildid=',
            '-o', str(self.ctx.job / 'work/build/output/vectivium'), './cmd/vectivium'])
        self.nodes[str(self.ctx.job / 'control/cross-build.json')] = self.cross
        self.ctx.spec['observer_read_commands'] = dict(build_metadata=['synthetic-metadata'],
                                                       iso_to_pax_stdout=['synthetic-pax'])
        self.metadata = (str(self.ctx.job / 'inputs/payload/vectivium') + ': go1.27.0\n'
            '\tbuild GOOS=openbsd\n\tbuild GOARCH=arm64\n\tbuild CGO_ENABLED=0\n'
            '\tbuild -trimpath=true\n\tbuild -buildmode=exe\n\tbuild -compiler=gc\n'
            '\tbuild GOARM64=v8.0\n\tbuild -ldflags=-buildid=\n').encode()
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode='w', format=tarfile.PAX_FORMAT) as archive:
            member = tarfile.TarInfo('vectivium'); member.mode = 0o755; member.size = 64
            archive.addfile(member, io.BytesIO(self.binary))
        self.archive = out.getvalue()
        def query(ctx, argv, **kwargs):
            raw = self.metadata if argv == ['synthetic-metadata'] else self.archive
            return raw, command(raw, argv)
        def walk(path):
            return {str(self.ctx.job / 'inputs'): self.inventory,
                    str(self.ctx.job / 'inputs/payload'): self.payload,
                    str(self.ctx.job / 'work'): {'.': directory},
                    str(self.ctx.packet): {'.': directory}}[str(path)]
        guardian = row(44, command=str(self.ctx.packet / 'executor/host.py')
                        + ' _jobwatch ' + str(self.ctx.job))
        patches = [mock.patch.object(observer, 'verify_source_tools', return_value=([], 3)),
            mock.patch.object(observer, 'processes', return_value=({44: guardian}, command())),
            mock.patch.object(observer, 'walk', side_effect=walk),
            mock.patch.object(observer, 'expected_payload', return_value=self.payload),
            mock.patch.object(observer, 'checked_query', side_effect=query),
            mock.patch.object(observer, 'capacity', return_value=({'synthetic': True}, []))]
        for patch in patches:
            patch.start(); self.addCleanup(patch.stop)

    def test_independent_staging_elf_metadata_and_pax_accept_exact_bytes(self):
        value = observer.prelaunch(self.ctx)
        self.assertTrue(value['admission_pass'])
        self.assertEqual(value['elf_header_hex'], self.binary.hex())
        self.assertFalse(value['media']['extraction_performed'])
        self.assertEqual(value['media']['inventory'], self.payload)
        self.assertIn('prelaunch.json', self.published)

    def test_non_openbsd_wrong_machine_and_cross_build_recipe_refuse(self):
        for offset, byte in ((7, 9), (18, 62)):
            altered = bytearray(self.binary); altered[offset] = byte
            self.nodes[str(self.ctx.job / 'inputs/payload/vectivium')] = bytes(altered)
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, 'ELF'):
                observer.prelaunch(self.ctx)
        self.nodes[str(self.ctx.job / 'inputs/payload/vectivium')] = self.binary
        self.cross['argv'].append('-unexpected')
        with self.assertRaisesRegex(ValueError, 'cross-build recipe'):
            observer.prelaunch(self.ctx)

    def test_metadata_pin_firmware_and_original_cutoff_refuse(self):
        original = self.metadata
        for wrong in (original.replace(b'GOOS=openbsd', b'GOOS=freebsd'),
                      original + b'\tbuild vcs.revision=unapproved\n',
                      original.replace(b'go1.27.0', b'go1.26.0')):
            self.metadata = wrong
            with self.subTest(metadata=wrong), self.assertRaises(ValueError):
                observer.prelaunch(self.ctx)
        self.metadata = original
        self.pins['tools']['edk2-arm-vars.fd']['sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'Firmware'):
            observer.prelaunch(self.ctx)
        self.pins['tools']['edk2-arm-vars.fd']['sha256'] = observer.digest(b'edk2-arm-vars.fd')
        self.state['deadline_unix'] = 1900
        with self.assertRaisesRegex(ValueError, 'work cutoff'):
            observer.prelaunch(self.ctx)

    def test_extra_input_staging_hash_and_media_refuse(self):
        self.inventory['unreviewed'] = dict(kind='file', mode=0o644, bytes=0,
                                            sha256=observer.digest(b''))
        self.state['input_hashes']['unreviewed'] = observer.digest(b'')
        with self.assertRaisesRegex(ValueError, 'Missing/extra input'):
            observer.prelaunch(self.ctx)
        del self.inventory['unreviewed']; del self.state['input_hashes']['unreviewed']
        self.archive = self.archive[:-1] + b'X'
        with self.assertRaises(ValueError):
            observer.prelaunch(self.ctx)


class TerminalTests(Fixture):
    def complete_terminal(self):
        machine = row(90, command='/synthetic/qemu-system-aarch64 /unrelated/vm')
        self.terminal_rows = {90: machine, 91: row(91, command='/unrelated/private-command')}
        self.terminal_handles = dict(matching_disposable_handles=[], visibility_uncertain=False)
        self.nodes[str(self.ctx.job / 'state.json')] = dict(finished=True, phase='finished',
            packet_manifest_sha256=self.ctx.digest, source_commit=self.ctx.manifest['source_commit'])
        self.nodes[str(self.ctx.job / 'evidence/cleanup.json')] = dict(
            observed_absent=True, deadline_met=True, global_handle_absence_claimed=False,
            available_subtree_no_match_before_removal=True,
            removed_paths=[str(self.ctx.job / name) for name in ('inputs', 'work', 'run')])
        self.nodes[str(self.ctx.job / 'cancel.json')] = dict(reason='fixture-finished')
        self.nodes[str(self.ctx.obs / 'baseline.json')] = dict(packet_manifest_sha256=self.ctx.digest,
            human_approval_sha256=self.ctx.approval_sha, unrelated_vm_identities=[copy.deepcopy(machine)])
        self.nodes[str(self.ctx.obs / 'continuous-final.json')] = dict(
            packet_manifest_sha256=self.ctx.digest, human_approval_sha256=self.ctx.approval_sha,
            errors=[], conclusion={'identity_ledger_complete': True},
            observed_owned_identities=[{**row(), 'kind': 'job-producer'}])
        self.nodes[str(self.ctx.obs / 'continuous.jsonl')] = b'{"phase":"synthetic-only"}\n'
        gate_path = self.ctx.obs / 'prepare-gate.json'
        self.nodes[str(gate_path)] = dict(pid=41, birth=BIRTH, actual_pgid=41)
        self.nodes[str(self.ctx.obs / 'controller-launch-prepare.json')] = dict(pid=41, controller_pid=42)
        self.nodes[str(self.ctx.obs / 'controller-return-prepare.json')] = dict(
            pid=41, controller_pid=42, packet_manifest_sha256=self.ctx.digest,
            human_approval_sha256=self.ctx.approval_sha, wait_consumed=True, wait_lost=False,
            cleanup={'errors': []}, released_G=True, gate_sha256=observer.digest(self.raw(gate_path)),
            exit_code=1)  # A failed product case can still have honest scoped cleanup.
        patches = [mock.patch.object(observer, 'check_window'),
            mock.patch.object(observer, 'processes', side_effect=lambda ctx:
                              (copy.deepcopy(self.terminal_rows), command(raw_complete=False,
                               stdout_base64=None, stderr_base64=None))),
            mock.patch.object(observer, 'observe_handles', side_effect=lambda ctx, before:
                              (copy.deepcopy(self.terminal_handles), None)),
            mock.patch.object(terminal, 'absent_paths', return_value=[dict(lstat='ENOENT') for _ in range(3)]),
            mock.patch.object(terminal, 'cleanup_witness', return_value={'available_subtree_no_match': True})]
        for patch in patches:
            patch.start(); self.addCleanup(patch.stop)

    def test_complete_terminal_pass_is_scoped_and_sanitizes_global_process_rows(self):
        self.complete_terminal()
        result = terminal.check(self.ctx)
        self.assertEqual(result['errors'], [])
        self.assertTrue(result['conclusion']['cleanup_confirmed'])
        self.assertFalse(result['conclusion']['global_handle_absence_claimed'])
        self.assertTrue(result['conclusion']['product_qualification_not_claimed'])
        for name in ('processes_before', 'processes_after'):
            snapshot = result['observations'][name]
            self.assertEqual(snapshot['complete_row_count'], 2)
            self.assertEqual([item['pid'] for item in snapshot['relevant_rows']], [90])
            self.assertFalse(snapshot['command']['raw_complete'])
        self.assertNotIn('/unrelated/private-command', json.dumps(self.published))

    def test_terminal_missing_name_group_vm_and_record_change_block_cleanup(self):
        self.complete_terminal()
        for change in ('missing-name', 'group', 'vm', 'record'):
            self.terminal_handles['visibility_uncertain'] = change == 'missing-name'
            self.terminal_rows.pop(92, None)
            self.terminal_rows[90]['birth'] = BIRTH
            self.published.clear()
            if change == 'group': self.terminal_rows[92] = row(92, pgid=41)
            if change == 'vm': self.terminal_rows[90]['birth'] = 'reused VM PID'
            original_read = self.read
            calls = [0]
            def changed_read(path):
                value = original_read(path)
                if str(path) == str(self.ctx.job / 'state.json'):
                    calls[0] += 1
                    if change == 'record' and calls[0] > 1: value['phase'] = 'changed'
                return value
            with self.subTest(change=change), mock.patch.object(common, 'read_json', side_effect=changed_read):
                result = terminal.check(self.ctx)
            self.assertFalse(result['conclusion']['cleanup_confirmed'])
            self.assertTrue(result['errors'])
            self.assertFalse(result['conclusion']['global_handle_absence_claimed'])

    def test_actual_remaining_group_and_reused_numeric_group_are_not_absence(self):
        ledger = dict(observed_owned_identities=[{**row(), 'kind': 'job-producer'}])
        self.assertTrue(terminal.process_disposition(ledger, {})['groups_and_identities_absent'])
        for rows in ({41: row()}, {90: row(90, pgid=41)}, {41: row(birth='reused', pgid=41)}):
            with self.subTest(rows=rows):
                self.assertFalse(terminal.process_disposition(ledger, rows)['groups_and_identities_absent'])
        value = terminal.process_disposition(ledger, {41: row(birth='reused', pgid=90)})
        self.assertTrue(value['groups_and_identities_absent'])
        self.assertFalse(value['reused_pid_witnesses'][0]['signals_sent'])
        ledger['observed_owned_identities'][0]['kind'] = 'external-role'
        self.assertFalse(terminal.process_disposition(ledger, {41: row()})['groups_and_identities_absent'])

    def test_prior_external_controller_and_observer_must_return_with_groups_absent(self):
        ledger = dict(observed_owned_identities=[
            {**row(41, command='/synthetic/controller'), 'kind': 'external-role'},
            {**row(42, command='/synthetic/observer'), 'kind': 'external-role'}])
        for rows in ({41: row()}, {42: row(42)}, {90: row(90, pgid=41)},
                     {41: row(birth='reused')}, {42: row(42, birth='reused')}):
            with self.subTest(rows=rows):
                value = terminal.process_disposition(ledger, rows)
                self.assertFalse(value['groups_and_identities_absent'])
        value = terminal.process_disposition(ledger, {41: row(birth='reused', pgid=90)})
        self.assertTrue(value['groups_and_identities_absent'])
        self.assertFalse(value['reused_pid_witnesses'][0]['signals_sent'])

    def witness(self):
        ps = b'41 Tue Oct 20 00:00:00 2026 41\n'
        before = command(ps, ['/bin/ps', '-axo', 'pid=,lstart=,pgid='])
        selectors = [command(b'', ['/usr/sbin/lsof', '-nP', '-F', 'pftDin', '+D',
                                  str(self.ctx.job / name)], code=1)
                     for name in ('inputs', 'work', 'run')]
        value = dict(errors=[], global_coverage_claimed=False, selectors=selectors,
                     queries=[before, *copy.deepcopy(selectors), before])
        self.nodes[str(self.ctx.job / 'evidence/typed.json')] = value
        return value

    def test_exact_empty_available_subtree_witness_replayed_without_global_claim(self):
        self.witness()
        result = terminal.cleanup_witness(self.ctx, {'handle_receipt': 'typed.json'})
        self.assertTrue(result['available_subtree_no_match'])
        self.assertFalse(result['global_handle_absence_claimed'])

    def test_missing_named_selector_truncated_or_stderr_never_cleanup_success(self):
        for change in ('missing', 'selector', 'truncated', 'stderr', 'exit'):
            value = self.witness()
            if change == 'missing': value['queries'].pop()
            if change == 'selector': value['selectors'][0]['argv'][-1] = '/unrelated'
            if change == 'truncated': value['selectors'][0]['raw_complete'] = False
            if change == 'stderr': value['selectors'][0] = command(b'', value['selectors'][0]['argv'],
                                                                   code=1, stderr=b'denied\n')
            if change == 'exit': value['selectors'][0]['exit_code'] = 0
            with self.subTest(change=change), self.assertRaises(ValueError):
                terminal.cleanup_witness(self.ctx, {'handle_receipt': 'typed.json'})

    def test_independent_terminal_observations_attempted_after_first_query_error(self):
        with mock.patch.object(observer, 'processes', side_effect=ValueError('injected')) as processes, \
                mock.patch.object(terminal, 'absent_paths', return_value=[]) as paths:
            result = terminal.check(self.ctx)
        self.assertEqual(processes.call_count, 2)
        paths.assert_called_once_with(self.ctx)
        self.assertFalse(result['conclusion']['cleanup_confirmed'])
        self.assertFalse(result['conclusion']['global_handle_absence_claimed'])
        self.assertIn('terminal.json', self.published)
        self.assertIn('processes_before', [item['stage'] for item in result['errors']])
        self.assertIn('processes_after', [item['stage'] for item in result['errors']])


if __name__ == '__main__':
    unittest.main()
