"""Trusted finite entry scrubber; no native executor action before checked helpers.

It replaces inherited environment and closes descriptors before execing the
exact pinned controller/observer. The receiving helper rechecks the full packet,
human receipt and its runtime environment before any query or gate spawn.
"""
import json
import errno
import os
from pathlib import Path
import resource
import sys

BASE = Path('/Users/cam/Documents/Codex/2026-10-19/task-2')
PACKET = BASE / 'native-packet-b1-v4'
ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(BASE),
       'TMPDIR': str(BASE), 'LANG': 'C', 'LC_ALL': 'C',
       'OPENSSL_CONF': '/dev/null', 'PYTHONDONTWRITEBYTECODE': '1',
       'PYTHONNOUSERSITE': '1'}


def close_inherited_fds(listdir=os.listdir, close=os.close, fstat=os.fstat):
    """Close complete own fd inventory, including fds above a lowered hard limit.

    This finite single-threaded entry creates no descriptors between inventory
    and verification. /dev/fd's transient enumerator is already closed by listdir.
    """
    def inventory():
        names = listdir('/dev/fd')
        if len(names) > 65536: raise ValueError('Inherited fd inventory bound')
        if any(not name.isascii() or not name.isdigit() or str(int(name)) != name
               or not 0 <= int(name) <= 2147483647 for name in names):
            raise ValueError('Malformed own fd inventory')
        return sorted({int(name) for name in names if int(name) >= 3})
    for fd in inventory():
        try: close(fd)
        except OSError as error:
            if error.errno != errno.EBADF: raise
    for fd in inventory():
        try: fstat(fd)
        except OSError as error:
            if error.errno != errno.EBADF: raise
        else: raise ValueError('Inherited descriptor remained open')


def main():
    choices = {'observer': 3, 'terminal': 2, 'controller': 3}
    if (sys.flags.optimize or len(sys.argv) < 2 or sys.argv[1] not in choices
            or len(sys.argv) != choices[sys.argv[1]] or Path.cwd() != BASE):
        raise ValueError('Exact finite helper/cwd required')
    role = sys.argv[1]
    if Path(__file__).resolve() != PACKET / 'observer/launch.py':
        raise ValueError('Exact frozen entry path required')
    if role == 'controller' and sys.argv[2] not in ('prepare', 'run', 'finish'):
        raise ValueError('Exact controller action required')
    if role == 'observer' and sys.argv[2] not in ('observe', 'baseline', 'prelaunch', 'prefinish'):
        raise ValueError('Exact read-only observer action required')
    # Only public pin data are read here, no inherited environment values.
    pin = json.loads((PACKET / 'inputs.json').read_text())['tools']['python']['path']
    if str(Path(sys.executable).resolve()) != pin:
        raise ValueError('Pinned entry interpreter required')
    argv = [pin, '-E', '-s', '-B', str(PACKET / 'observer' / (role + '.py')),
            *sys.argv[2:]]
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.getsid(0) != os.getpid(): os.setsid()
    if os.getpgrp() != os.getpid(): raise ValueError('Exact independent helper session required')
    close_inherited_fds()
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    os.execve(pin, argv, ENV)


if __name__ == '__main__':
    main()
