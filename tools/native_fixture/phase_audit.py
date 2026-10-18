"""Closed RAMDISK command check, distinct from Mac shell execution evidence."""
import re
from pathlib import PurePosixPath

SCRIPT_SHA256 = '50799f090c087d77e6d15c987bc8a3b781ba0e07e214613c82d7e9f61504d0ba'
SHARED_SHA256 = '2426dc121b24fdeb8713246f745c146f401d2f1f3af898ad3a6ad81893b14548'

# Includes the reachable controller cd/MAKEDEV cd1 path, not unrelated dodisk().
BUILTIN_REQUIRED = {'set','umask','export','print','exit','test','case','.','read','return','break',':','continue','cd','[','echo'}
EXTERNAL_REQUIRED = {'sha256','mount','cat','mkdir','mv','sync','dd','sed'}
MAKEDEV_EXTERNAL = {'sysctl','rm','mknod','chgrp','sh','ls','mount_cd9660'}
RESERVED = {'case','in','esac','if','then','fi','else','do','done','for','while'}


def audit_script(text, inventory, builtins, shared):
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
    if hashlib.sha256(shared.encode()).hexdigest() != SHARED_SHA256:
        raise ValueError('Unaudited shared bootstrap source; closure invalidated')
    return sorted((BUILTIN_REQUIRED-RESERVED) | EXTERNAL_REQUIRED | MAKEDEV_EXTERNAL)
