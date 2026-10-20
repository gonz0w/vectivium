"""Independent synthetic PAX acceptance/refusal oracles; no external tools."""
import hashlib
import io
import tarfile
import unittest

import media


BODY = b'PUBLIC_FIXTURE\n'
EXPECTED = {'.': dict(kind='directory', mode=0o755),
            'model.json': dict(kind='file', mode=0o644, bytes=len(BODY),
                               sha256=hashlib.sha256(BODY).hexdigest())}


def archive(entries=None, global_pax=None):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w', format=tarfile.PAX_FORMAT,
                      pax_headers=global_pax) as tar:
        for name, kind, body, mode, pax in entries or [
                ('model.json', tarfile.REGTYPE, BODY, 0o644, {})]:
            member = tarfile.TarInfo(name)
            member.type, member.mode, member.pax_headers = kind, mode, pax
            member.size = len(body) if kind == tarfile.REGTYPE else 0
            if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
                member.linkname = 'model.json'
            tar.addfile(member, io.BytesIO(body) if member.size else None)
    return out.getvalue()


def checksum(raw):
    raw = bytearray(raw)
    raw[148:156] = b'        '
    raw[148:156] = ('%06o\0 ' % sum(raw[:512])).encode()
    return bytes(raw)


class MediaTests(unittest.TestCase):
    def test_exact_public_inventory_and_implicit_root_pass(self):
        result = media.validate_archive(archive(), EXPECTED)
        self.assertEqual(result['inventory'], EXPECTED)
        self.assertFalse(result['extraction_performed'])

    def test_explicit_root_and_same_canonical_pax_path_pass(self):
        raw = archive([('.', tarfile.DIRTYPE, b'', 0o755, {}),
                       ('./model.json', tarfile.REGTYPE, BODY, 0o644,
                        {'path': './model.json', 'mtime': '0'})])
        self.assertEqual(media.validate_archive(raw, EXPECTED)['inventory'], EXPECTED)

    def test_missing_extra_wrong_bytes_size_and_mode_refuse(self):
        for entries in [
            [('other', tarfile.REGTYPE, BODY, 0o644, {})],
            [('model.json', tarfile.REGTYPE, b'wrong', 0o644, {})],
            [('model.json', tarfile.REGTYPE, BODY, 0o600, {})],
            [('model.json', tarfile.REGTYPE, BODY, 0o644, {}),
             ('extra', tarfile.REGTYPE, b'', 0o644, {})],
        ]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                media.validate_archive(archive(entries), EXPECTED)

    def test_duplicate_and_casefold_alias_refuse(self):
        for second in ('model.json', './model.json', 'MODEL.JSON'):
            raw = archive([('model.json', tarfile.REGTYPE, BODY, 0o644, {}),
                           (second, tarfile.REGTYPE, BODY, 0o644, {})])
            with self.subTest(second=second), self.assertRaises(ValueError):
                media.validate_archive(raw, EXPECTED)

    def test_paths_links_special_and_sparse_types_refuse(self):
        for name in ('../x', '/x', 'a//b', 'a/./b', 'x\\y', 'x\ny', 'é'):
            with self.subTest(name=name), self.assertRaises((ValueError, UnicodeError)):
                media.validate_archive(archive([(name, tarfile.REGTYPE, BODY, 0o644, {})]), EXPECTED)
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE,
                     tarfile.CHRTYPE, tarfile.BLKTYPE, tarfile.GNUTYPE_SPARSE):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                media.validate_archive(archive([('model.json', kind, b'', 0o644, {})]), EXPECTED)

    def test_unknown_consequential_and_global_pax_refuse(self):
        for pax in ({'path': 'renamed'}, {'size': str(len(BODY) + 1)},
                    {'SCHILY.xattr.user.unreviewed': 'x'}, {'GNU.sparse.map': '0,1'}):
            with self.subTest(pax=pax), self.assertRaises((ValueError, tarfile.TarError)):
                media.validate_archive(archive([('model.json', tarfile.REGTYPE,
                                                BODY, 0o644, pax)]), EXPECTED)
        with self.assertRaises(ValueError):
            media.validate_archive(archive(global_pax={'path': 'model.json'}), EXPECTED)

    def test_checksum_padding_truncation_and_trailing_data_refuse(self):
        raw = archive()
        altered = bytearray(raw); altered[0] ^= 1
        padding = bytearray(raw); padding[512 + len(BODY)] = 1
        for bad in (bytes(altered), bytes(padding), raw[:512], raw[:1536], raw + b'X'):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                media.validate_archive(bad, EXPECTED)

    def test_hidden_path_bytes_and_base256_size_refuse(self):
        raw = bytearray(archive()); raw[20] = ord('x')
        with self.assertRaises(ValueError):
            media.validate_archive(checksum(raw), EXPECTED)
        raw = bytearray(archive()); raw[124] = 128
        with self.assertRaises(ValueError):
            media.validate_archive(checksum(raw), EXPECTED)


if __name__ == '__main__':
    unittest.main()
