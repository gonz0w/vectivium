import base64
from types import SimpleNamespace
import unittest
from handles import RAW_CAP, handle_receipt, parse_fields, process_identities


class HandleTests(unittest.TestCase):
    def test_raw_fields_and_incarnation_retained_without_global_claim(self):
        raw=b'p42\nf3\ntREG\nD0x123\ni999\nn/owned/file\nf4\ntPIPE\nn\n'
        identities={42:dict(pid=42,birth='A',pgid=42)}
        receipt=handle_receipt(SimpleNamespace(stdout=raw,stderr=b'',returncode=0),['lsof'],identities,identities)
        self.assertEqual(base64.b64decode(receipt['stdout_base64']),raw)
        self.assertEqual(receipt['descriptors'][0]['D'],'0x123')
        self.assertEqual(receipt['descriptors'][0]['i'],'999')
        self.assertEqual(receipt['descriptors'][1]['n'],'')
        self.assertEqual(receipt['unnamed_or_incomplete_descriptors'],1)
        self.assertFalse(receipt['available_no_match']);self.assertFalse(receipt['global_coverage_claimed'])

    def test_successful_empty_selector_is_only_available_no_match(self):
        for code,out,err,expected in [(1,b'',b'',True),(0,b'',b'',False),(1,b'',b'denied',False)]:
            receipt=handle_receipt(SimpleNamespace(stdout=out,stderr=err,returncode=code),['lsof'],{}, {})
            self.assertEqual(receipt['available_no_match'],expected)
            self.assertFalse(receipt['historical_object_custody_claimed'])

    def test_reused_pid_missing_identity_or_malformed_data_never_no_match(self):
        raw=b'p42\nf3\ntREG\nD0x123\ni999\nn/owned/file\n'
        receipt=handle_receipt(SimpleNamespace(stdout=raw,stderr=b'',returncode=0),['lsof'],
            {42:dict(pid=42,birth='A',pgid=42)},{42:dict(pid=42,birth='B',pgid=42)})
        self.assertFalse(receipt['descriptors'][0]['same_process_incarnation'])
        self.assertEqual(receipt['unnamed_or_incomplete_descriptors'],1)
        for malformed in (b'nunbound\n',b'p42\nf3\nxunknown\n',b'p42\nf3\nnx\nny\n'):
            with self.assertRaises(ValueError):parse_fields(malformed)

    def test_process_snapshot_requires_complete_unique_identities(self):
        row=b'42 Mon Oct 19 12:00:00 2026 42\n'
        self.assertEqual(process_identities(row)[42]['birth'],'Mon Oct 19 12:00:00 2026')
        for malformed in (b'',row+row,b'42 incomplete\n'):
            with self.assertRaises(ValueError):process_identities(malformed)

    def test_truncated_raw_output_is_retained_but_never_no_match(self):
        raw=b'p42\nf3\nn'+b'x'*RAW_CAP
        receipt=handle_receipt(SimpleNamespace(stdout=raw,stderr=b'',returncode=1),['lsof'],{}, {})
        self.assertFalse(receipt['raw_complete']);self.assertFalse(receipt['available_no_match'])
        self.assertEqual(len(base64.b64decode(receipt['stdout_base64'])),RAW_CAP)
        self.assertIn('parse_error',receipt)

    def test_control_bytes_and_missing_final_lf_are_refused_not_normalized(self):
        for raw in (b'p42\nf3\nn/owned/file\r\n',b'p42\nf3\nn/owned/file',
                    b'p42\nf3\nn/owned/\x0bfile\n',b'p42\nf3\nn/owned/\tfile\n'):
            with self.assertRaises(ValueError):parse_fields(raw)
        row=b'42 Mon Oct 19 12:00:00 2026 42\n'
        for raw in (row.replace(b'\n',b'\r\n'),row[:-1],row.replace(b'Mon',b'Mo\x0bn')):
            with self.assertRaises(ValueError):process_identities(raw)
