"""Literal failed run and independent transport records remain evidence, not a pass."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import host
from diagnostics import partial_records, observations, interpretation
from test_discovery import ROOT, CONTEXT, CAPTURED, observe, record

class EvidenceTests(unittest.TestCase):
    def test_literal_failure_retains_valid_records_without_claiming_completion(self):
        source=ROOT/CAPTURED['raw_path'];raw=source.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),CAPTURED['raw_sha256'])
        text=raw.replace(b'\r',b'').decode('ascii')
        rows,errors=partial_records(text)
        self.assertEqual(errors,[])
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[2]['data'],CAPTURED['mounts'])
        self.assertIn('D1_FAIL payload-source',text)
        with tempfile.TemporaryDirectory() as directory:
            job=Path(directory);(job/'evidence').mkdir()
            original=source.parent
            for name in ['qemu.log','qemu.result.json']:(job/'evidence'/name).write_bytes((original/name).read_bytes())
            (job/'state.json').write_bytes((original.parent/'state.json').read_bytes())
            with patch.object(host,'JOB',job):
                with self.assertRaises(AssertionError):host.collect_serial()
            result=json.loads((job/'evidence/discovery.json').read_text())
            self.assertEqual(len(result['records']),4)
            self.assertFalse(result['diagnostic_collection_complete'])
            self.assertFalse(result['product_acceptance'])
            self.assertFalse(result['forbidden_installed_boot_observed'])

    def test_unknown_flags_complete_transport_but_not_interpretation(self):
        text=observe().replace('payload-readonly=matched','payload-readonly=inconclusive')
        self.assertEqual(len(observations(text,CONTEXT)),24)
        state=interpretation(text)
        self.assertTrue(state['safety_invariants_verified'])
        self.assertFalse(state['mount_interpretation_complete'])
        for changed in [text.replace('payload-readonly=inconclusive','payload-readonly=unsafe'),
                        text.replace('D1_INSTALLED_SHAPE observed','D1_INSTALLED_SHAPE invented'),
                        text+'D1_REQUIRED payload-readonly=matched\n']:
            with self.assertRaises(ValueError):observations(changed,CONTEXT)

    def test_one_bad_record_does_not_discard_independent_valid_records(self):
        good=record('D1_MOUNT_TABLE','literal mount output')
        for bad in [record('D1_DEVICE','x').replace('bytes=1','bytes=5'),
                    record('D1_DEVICE','x')*2,record('D1_DEVICE','x'*1025),
                    'D1_DEVICE_BEGIN status=0 bytes=1\nx\n']:
            rows,errors=partial_records(bad+good)
            self.assertEqual([row['record'] for row in rows],['D1_MOUNT_TABLE_BEGIN'])
            self.assertTrue(errors)
        rows,errors=partial_records(record('D1_DEVICE','failure',status=1)+good)
        self.assertEqual([row['status'] for row in rows],[1,0])
        self.assertEqual(errors,[])

    def test_malformed_duplicate_unknown_and_orphan_frames_are_explicit(self):
        good=record('D1_DEVICE','x')
        malformed=good.replace('status=0','status=oops')
        rows,errors=partial_records(malformed+good+record('D1_MOUNT_COMMAND'))
        self.assertEqual([row['record'] for row in rows],['D1_MOUNT_COMMAND_BEGIN'])
        self.assertTrue(errors)
        for extra in ['D1_DEVICE_END\n',record('D1_UNKNOWN','x'),
                      record('D1_METADATA','x','path=/unknown')]:
            rows,errors=partial_records(good+extra)
            self.assertTrue(errors)
            self.assertEqual(rows[0]['record'],'D1_DEVICE_BEGIN')
            with self.assertRaises(ValueError):observations(observe()+extra,CONTEXT)

    def test_reserved_unknown_labels_and_nested_bodies_are_not_valid_records(self):
        good=record('D1_MOUNT_COMMAND')
        for marker in ['D1_FOO0','D1_lower','d1_lower']:
            extra=record(marker,'x')
            rows,errors=partial_records(good+extra)
            self.assertTrue(errors)
            self.assertEqual([row['record'] for row in rows],['D1_MOUNT_COMMAND_BEGIN'])
            with self.assertRaises(ValueError):observations(observe()+extra,CONTEXT)
        for body in ['text\n'+record('D1_OTHER','x'),
                     'text\nD1_MOUNT_TABLE_END',
                     'text\n'+record('D1_FOO0','x')]:
            rows,errors=partial_records(record('D1_DEVICE',body)+good)
            self.assertTrue(errors)
            self.assertEqual([row['record'] for row in rows],['D1_MOUNT_COMMAND_BEGIN'])

    def test_extra_wrong_or_malformed_observation_envelope_never_completes(self):
        for extra in ['D1_OBSERVATIONS_BEGIN '+('b'*64)+'\n',
                      'D1_OBSERVATIONS_BEGIN malformed\n',
                      'D1_OBSERVATIONS_END junk\n']:
            text=observe()+extra
            with self.assertRaises(ValueError):observations(text,CONTEXT)
            rows,errors=partial_records(text)
            self.assertEqual(len(rows),24)
            self.assertTrue(errors)

    def test_observation_order_and_phase_membership_are_context_bound(self):
        original=observe()
        start='D1_OBSERVATIONS_BEGIN '+CONTEXT+'\n'
        end='D1_OBSERVATIONS_END\n'
        block_text=record('D1_METADATA','public metadata','path=/mnt')
        complete='D1_COMPLETE '+CONTEXT+'\n'
        variants=[original.replace(start,'').replace(end,end+start),
                  original.replace(block_text,'')+block_text,
                  original.replace(complete,'').replace(start,complete+start),
                  original.replace(start,start+record('D1_DEVICE','x'))]
        for text in variants:
            with self.assertRaises(ValueError):observations(text,CONTEXT)
            rows,errors=partial_records(text)
            self.assertGreaterEqual(len(rows),24)
