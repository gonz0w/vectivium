"""Closed RAMDISK command check, distinct from Mac shell execution evidence."""
import re
from pathlib import PurePosixPath

SCRIPT_SHA256 = 'a38395fa7a474a243ad67e689dc9d80938db701ea8666de885df848a627714ef'

BUILTIN_REQUIRED = {'set','umask','export','print','exit','test','case'}
EXTERNAL_REQUIRED = {'sha256','mount','grep','cat','mkdir','mv','sync'}
MAKEDEV_EXTERNAL = {'sysctl','rm','mknod','chgrp','sh'}
RESERVED = {'case','in','esac','if','then','fi','else','do','done','for','while'}


def audit_script(text, inventory, builtins):
    available = {PurePosixPath(r['path']).name for r in inventory['executables']
                 if PurePosixPath(r['path']).parent.as_posix() in ['/bin','/sbin','/usr/bin','/usr/sbin']}
    builtin = set(builtins['builtin_names'])
    missing = (BUILTIN_REQUIRED-RESERVED)-builtin | (EXTERNAL_REQUIRED|MAKEDEV_EXTERNAL)-available
    if missing: raise ValueError('Missing actual RAMDISK commands: '+repr(sorted(missing)))
    # Deliberately finite: this exact script was read against the inventory.
    # Unknown source/grammar requires review, not a permissive shell recognizer.
    import hashlib
    if hashlib.sha256(text.encode()).hexdigest() != SCRIPT_SHA256:
        raise ValueError('Unaudited RAMDISK source; command closure invalidated')
    return sorted((BUILTIN_REQUIRED-RESERVED) | EXTERNAL_REQUIRED | MAKEDEV_EXTERNAL)
