"""Future exact read-only argv handoff with inherited-FD/resource limits."""
import json
import os
from pathlib import Path
import resource
import sys

from common import load_context


def main():
    if len(sys.argv) != 2: raise ValueError('One exact query argv required')
    ctx = load_context(recovery=True)
    argv = json.loads(sys.argv[1])
    ctx.allow_query(argv)
    if Path.cwd() != ctx.base: raise ValueError('Exact query cwd required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    resource.setrlimit(resource.RLIMIT_CPU, (90, 90))
    resource.setrlimit(resource.RLIMIT_FSIZE, (134217728, 134217728))
    os.execve(argv[0], argv, ctx.env)


if __name__ == '__main__':
    main()
