"""Future five-second one-byte independent coordinator admission gate."""
import json
import os
from pathlib import Path
import resource
import select
import sys

from common import load_context


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('prepare', 'run', 'finish'):
        raise ValueError('Exact gate action required')
    action = sys.argv[1]
    ctx = load_context(recovery=action == 'finish')
    if Path.cwd() != ctx.base: raise ValueError('Exact gate cwd required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    if not select.select([0], [], [], 5)[0] or os.read(0, 2) != b'G':
        raise ValueError('Independent admission absent or malformed')
    fd = os.open('/dev/null', os.O_RDONLY)
    try: os.dup2(fd, 0)
    finally:
        if fd != 0: os.close(fd)
    argv = ctx.spec['coordinator_after_gate_argv'][action]
    expected = [ctx.spec['python'], '-E', '-s', '-B',
                str(ctx.packet / 'executor/host.py'), action,
                '--approval', str(ctx.approval_path)]
    if argv != expected: raise ValueError('Unexpected frozen executor argv')
    os.execve(argv[0], argv, ctx.env)


if __name__ == '__main__':
    main()
