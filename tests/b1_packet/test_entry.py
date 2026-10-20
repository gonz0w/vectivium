"""Literal producer and complete own-FD boundaries, using injected metadata only."""
import errno
import unittest

import launch
import runtime


class EntryTests(unittest.TestCase):
    def test_high_inherited_descriptor_is_closed_even_if_hardlimit_was_lowered(self):
        inventories = iter([['0', '1', '2', '3', '10000'], ['0', '1', '2', '3']])
        closed = []
        def gone(fd): raise OSError(errno.EBADF, 'enumerator already closed')
        launch.close_inherited_fds(lambda path: next(inventories), closed.append, gone)
        self.assertEqual(closed, [3, 10000])

    def test_inventory_errors_and_still_open_descriptors_refuse_exec_boundary(self):
        for names in (['unexpected'], ['03'], ['-1'], ['2147483648'], ['3'] * 65537):
            with self.subTest(names=names[:2]), self.assertRaises(ValueError):
                launch.close_inherited_fds(lambda path: names, lambda fd: None, lambda fd: None)
        with self.assertRaises(ValueError):
            launch.close_inherited_fds(lambda path: ['0', '1', '2', '10000'],
                                       lambda fd: None, lambda fd: object())
        def denied(fd): raise OSError(errno.EPERM, 'injected close failure')
        with self.assertRaises(OSError):
            launch.close_inherited_fds(lambda path: ['3'], denied, lambda fd: None)

    def test_process_rows_reject_controls_instead_of_normalizing_identity(self):
        good = b'17 Tue Oct 20 00:00:00 2026 17 64 S /synthetic/python\n'
        self.assertEqual(runtime.process_rows(good)[17]['actual_pgid'], 17)
        for bad in (good.replace(b'\n', b'\r\n'), good.replace(b'Tue ', b'Tue\r'),
                    good.replace(b' S ', b'\vS '), good.replace(b' S ', b'\fS '),
                    good.replace(b'/synthetic', b'\x00/synthetic'), good + b'\n',
                    good + good, good[:-1], good.replace(b'python', 'pýt'.encode())):
            with self.subTest(raw=bad), self.assertRaises(ValueError): runtime.process_rows(bad)


if __name__ == '__main__':
    unittest.main()
