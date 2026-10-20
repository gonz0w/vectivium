"""Synthetic receipt/recipe boundaries; no process, native input or real identity."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import common
from environment_policy import frozen_launch_environment


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        base = Path(self.temporary.name)
        self.ctx = SimpleNamespace(obs=base / 'observer', job=base / 'job')
        self.ctx.obs.mkdir()
        (self.ctx.job / 'evidence').mkdir(parents=True)

    def test_atomic_receipt_cannot_overwrite_prior_evidence(self):
        first = common.put_receipt(self.ctx, 'baseline.json', {'pass': False})
        with self.assertRaises(FileExistsError):
            common.put_receipt(self.ctx, 'baseline.json', {'pass': True})
        self.assertEqual(common.read_json(self.ctx.obs / 'baseline.json'), {'pass': False})
        self.assertEqual(common.sha_file(self.ctx.obs / 'baseline.json'), first)
        self.assertEqual([p.name for p in self.ctx.obs.iterdir()], ['baseline.json'])

    def test_receipt_path_alias_and_special_nodes_are_refused(self):
        for name in ('../outside', '.', '', 'nested/file'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                common.put_receipt(self.ctx, name, {})
        (self.ctx.obs / 'alias').symlink_to(self.ctx.job)
        with self.assertRaises(ValueError):
            common.put_receipt(self.ctx, 'next.json', {})

    def test_duplicate_nonfinite_and_changed_file_evidence_cannot_be_read(self):
        f = self.ctx.obs / 'malformed.json'
        for raw in ('{"approved":false,"approved":true}', '{"time":NaN}'):
            f.write_text(raw)
            with self.assertRaises(ValueError): common.read_json(f)
        f.write_text('{}')
        alias = self.ctx.obs / 'link.json'; alias.symlink_to(f)
        with self.assertRaises(ValueError): common.read_regular(alias)
        with self.assertRaises(ValueError): common.sha_file(alias)
        with self.assertRaises(ValueError): common.read_regular(f, cap=1)

    def test_observer_and_combined_quotas_leave_emergency_reserve(self):
        with mock.patch.object(common, 'evidence_size', return_value=(4194304 - 32768, 0)):
            with self.assertRaises(ValueError): common.put_receipt(self.ctx, 'full.json', {})
            common.put_receipt(self.ctx, 'failure.json', {'error': 'bounded'}, emergency=True)
        with mock.patch.object(common, 'evidence_size', return_value=(0, 67108864)):
            with self.assertRaises(ValueError): common.put_receipt(self.ctx, 'excess.json', {}, emergency=True)
        with self.assertRaises(ValueError):
            common.put_receipt(self.ctx, 'large.json', {'error': 'x' * 16384}, emergency=True)

    def test_journal_appends_bounded_complete_lines_without_replacing_history(self):
        common.append_journal(self.ctx, 'continuous.jsonl', {'sequence': 1})
        common.append_journal(self.ctx, 'continuous.jsonl', {'sequence': 2})
        rows = [json.loads(x) for x in (self.ctx.obs / 'continuous.jsonl').read_text().splitlines()]
        self.assertEqual(rows, [{'sequence': 1}, {'sequence': 2}])
        with self.assertRaises(ValueError):
            common.append_journal(self.ctx, 'continuous.jsonl', {'large': 'x' * 65536})


class EnvironmentAndRecipeTests(unittest.TestCase):
    def test_source_checkout_entry_cannot_read_a_frozen_packet_approval(self):
        with mock.patch.object(common, 'read_json') as read:
            with self.assertRaisesRegex(ValueError, 'Only frozen packet helper entry'):
                common.load_context()
        read.assert_not_called()

    def test_runtime_metadata_is_not_forwarded_and_unknown_credentials_refuse(self):
        expected = {'PATH': '/usr/bin:/bin', 'HOME': '/synthetic/home'}
        observed = {**expected, '__CF_USER_TEXT_ENCODING': '0x1F5:0x0:0x0'}
        launch, record = frozen_launch_environment(expected, observed)
        self.assertEqual(launch, expected)
        self.assertEqual(observed['__CF_USER_TEXT_ENCODING'], '0x1F5:0x0:0x0')
        self.assertFalse(record['runtime_additions_forwarded_to_queries'])
        for addition in ({'SSH_AUTH_SOCK': '/synthetic/agent'}, {'https_proxy': 'synthetic'},
                         {'__CF_USER_TEXT_ENCODING': 'changed'}):
            with self.assertRaises(AssertionError):
                frozen_launch_environment(expected, {**expected, **addition})

    def test_only_exact_readonly_recipe_or_existing_subtree_selector_is_allowed(self):
        ctx = common.Context(Path('/synthetic'), Path('/synthetic/packet'), Path('/synthetic/job'),
                             Path('/synthetic/obs'), Path('/synthetic/approval'),
                             {'source_clone': '/synthetic/source'}, {}, 'digest', 'approval', {},
                             {'observer_read_commands': {'processes': ['/bin/ps', '-ww', '-axo', 'fixed']}})
        ctx.allow_query(['/bin/ps', '-ww', '-axo', 'fixed'])
        ctx.allow_query(['/usr/sbin/lsof', '-nP', '-F', 'pftDin', '+D', '/synthetic/job/inputs'])
        for argv in (['/bin/sh', '-c', 'anything'], ['/usr/sbin/lsof', '+D', '/outside'],
                     ['/usr/bin/git', '-C', '/synthetic/source', 'reset', '--hard']):
            with self.subTest(argv=argv), self.assertRaises(ValueError): ctx.allow_query(argv)


if __name__ == '__main__':
    unittest.main()
