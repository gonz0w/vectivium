"""Exclusive retained output below a trusted, externally pinned private directory."""
import json
import os
import re
import stat

from .limits import CAPS, Held


def private(fd, directory):
    info = os.fstat(fd)
    expected = (stat.S_IFDIR | 0o700) if directory else (stat.S_IFREG | 0o600)
    if info.st_mode != expected or info.st_uid != os.geteuid():
        raise Held('unexpected object or owner')
    if not directory and info.st_nlink != 1:
        raise Held('aliased evidence')
    return info


def write_all(fd, data):
    remaining = memoryview(data)
    while remaining:
        n = os.write(fd, remaining)
        if n <= 0:
            raise Held('short evidence write')
        remaining = remaining[n:]


class Records:
    def __init__(self, parent, run_id):
        if type(run_id) is not str or not re.fullmatch('[0-9a-f]{32}', run_id):
            raise Held('invalid run id')
        private(parent, True)
        os.mkdir(run_id, 0o700, dir_fd=parent)
        os.fsync(parent)
        self.root = os.open(run_id, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=parent)
        self.streams = {}
        self.counts = {'serial': 0, 'stderr': 0}
        self.writable = True
        try:
            private(self.root, True)
            for name in self.counts:
                self.streams[name] = self._create(name + '.bin')
            os.fsync(self.root)
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def _create(self, name):
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=self.root)
        try:
            private(fd, False)
        except BaseException:
            os.close(fd)
            raise
        return fd

    def _begin(self):
        if not self.writable:
            raise Held('retained outputs closed or uncertain')
        # Only the normal return path permits another write.
        self.writable = False

    def put(self, name, record):
        self._begin()
        if name not in ('admission', 'launch', 'terminal'):
            raise Held('unknown receipt')
        data = json.dumps(record, sort_keys=True, allow_nan=False).encode() + b'\n'
        if len(data) > 65536:
            raise Held('receipt too large')
        fd = self._create(name + '.json')
        try:
            write_all(fd, data)
            os.fsync(fd)
            if private(fd, False).st_size != len(data):
                raise Held('receipt length')
        finally:
            os.close(fd)
        os.fsync(self.root)
        self.writable = name != 'terminal'

    def capture(self, name, data):
        self._begin()
        if type(data) is not bytes or self.counts[name] + len(data) > CAPS[name]:
            raise Held('capture limit')
        self.counts[name] += len(data)
        write_all(self.streams[name], data)
        self.writable = True

    def seal_streams(self):
        writable, self.writable = self.writable, False
        failed = []
        while self.streams:
            name, fd = self.streams.popitem()
            try:
                try:
                    os.fsync(fd)
                    if private(fd, False).st_size != self.counts[name]:
                        raise Held('incomplete capture')
                finally:
                    os.close(fd)
            except BaseException:
                failed.append(name)
        if failed:
            raise Held('capture close failed: ' + ', '.join(failed))
        self.writable = writable

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.writable = False
        root, self.root = self.root, None
        if root is None:
            raise Held('record directory already closed')
        try:
            self.seal_streams()
        finally:
            os.close(root)
