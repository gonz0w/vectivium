"""Closed RAMDISK command check, distinct from Mac shell execution evidence."""
import re
from pathlib import PurePosixPath

SCRIPT_SHA256 = '17090bb6334dbc422a4e3ee86e6a417971b18fe25b30522307e39a0ce0d3f084'
SHARED_SHA256 = '1bb976d5f11e699970a67f61d31ac60caca96bc1b0025e1cb9c0ca664c3cddd2'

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
