"""Fixed future B1-v4 packet bindings and bounded external receipts. No import effects."""
from dataclasses import dataclass
import hashlib
import json
import math
import os
import re
from pathlib import Path
import stat
import sys
import tempfile
import time

from environment_policy import frozen_launch_environment

BASE = Path('/Users/cam/Documents/Codex/2026-10-19/task-2')
PACKET = BASE / 'native-packet-b1-v4'
JOB = BASE / 'probe-arm64-b1-v4'
OBS = BASE / 'b1-independent-observation-v4'
APPROVAL = BASE / 'b1-human-approval-b1-v4.json'
SOURCE = BASE / 'vectivium-b1-v4-final-source'
ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'HOME': str(BASE),
       'TMPDIR': str(BASE), 'LANG': 'C', 'LC_ALL': 'C',
       'OPENSSL_CONF': '/dev/null', 'PYTHONDONTWRITEBYTECODE': '1',
       'PYTHONNOUSERSITE': '1'}


def read_regular(path, cap=33554432):
    path = Path(path)
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise ValueError('Symlink ancestry')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size > cap:
            raise ValueError('Regular bounded file required')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            data = stream.read(cap + 1)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                or len(data) != before.st_size):
            raise ValueError('Changed/incomplete regular file')
        return data
    finally:
        os.close(fd)


def read_json(path):
    def unique(items):
        value = {}
        for key, item in items:
            if key in value: raise ValueError('Duplicate JSON field')
            value[key] = item
        return value
    return json.loads(read_regular(path), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def sha_file(path):
    # Large pinned media/tools are streamed, never loaded without a bound.
    path = Path(path)
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise ValueError('Symlink hash source')
    with path.open('rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > 1073741824:
            raise ValueError('Pinned-file size/type')
        digest = hashlib.sha256()
        for part in iter(lambda: stream.read(1048576), b''):
            digest.update(part)
        after = os.fstat(stream.fileno())
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('Changed hash source')
    return digest.hexdigest()


def evidence_size(ctx):
    total, job_bytes = 0, 0
    for root in (ctx.obs, ctx.job / 'evidence'):
        if any(p.is_symlink() for p in [root, *root.parents]):
            raise ValueError('Evidence ancestry')
        for p in root.rglob('*'):
            mode = p.lstat().st_mode
            if stat.S_ISREG(mode):
                if root == ctx.obs: total += p.stat().st_size
                else: job_bytes += p.stat().st_size
            elif not stat.S_ISDIR(mode):
                raise ValueError('Unexpected evidence node')
    return total, job_bytes


def put_receipt(ctx, name, value, emergency=False):
    if Path(name).name != name or name in ('', '.', '..'):
        raise ValueError('Exact external receipt name required')
    if any(p.is_symlink() for p in [ctx.obs, *ctx.obs.parents]):
        raise ValueError('Receipt ancestry')
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    if emergency and len(raw) > 16384:
        raise ValueError('Emergency item cap')
    total, job_bytes = evidence_size(ctx)
    if (total + len(raw) > 4194304 - (0 if emergency else 32768)
            or total + job_bytes + len(raw) > 67108864):
        raise ValueError('Observer/combined evidence quota')
    target = ctx.obs / name
    # link() gives an atomic no-overwrite publication; temporary removed only
    # after the same new receipt inode is published, never historical cleanup.
    fd, temporary = tempfile.mkstemp(prefix=name + '.', suffix='.new', dir=ctx.obs)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.link(temporary, target, follow_symlinks=False)
    finally:
        os.unlink(temporary)
    fd = os.open(ctx.obs, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return hashlib.sha256(raw).hexdigest()


def append_journal(ctx, name, value):
    if Path(name).name != name or name in ('', '.', '..'):
        raise ValueError('Exact journal name required')
    raw = (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()
    if len(raw) > 65536: raise ValueError('Journal event cap')
    total, job_bytes = evidence_size(ctx)
    if total + len(raw) > 4194304 - 32768 or total + job_bytes + len(raw) > 67108864:
        raise ValueError('Journal evidence quota')
    fd = os.open(ctx.obs / name, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise ValueError('Journal type')
        if os.write(fd, raw) != len(raw): raise ValueError('Partial journal write')
        os.fsync(fd)
    finally:
        os.close(fd)
    return hashlib.sha256(raw).hexdigest()


@dataclass
class Context:
    base: Path
    packet: Path
    job: Path
    obs: Path
    approval_path: Path
    manifest: dict
    approval: dict
    digest: str
    approval_sha: str
    env: dict
    spec: dict

    @property
    def source_path(self):
        return Path(self.manifest['source_clone'])

    def deadline_monotonic(self):
        if (self.job / 'state.json').exists():
            state = read_json(self.job / 'state.json')
            return min(state['deadline_monotonic'],
                       time.monotonic() + max(0, state['deadline_unix'] - time.time()))
        return time.monotonic() + 30  # Pre-admission metadata only, no runtime renewal.

    def allow_query(self, argv):
        fixed = self.spec['observer_read_commands'].values()
        if argv in fixed:
            return
        for name in ('inputs', 'work', 'run'):
            if argv == ['/usr/sbin/lsof', '-nP', '-F', 'pftDin', '+D', str(self.job / name)]:
                return
        if argv in [['/usr/bin/git', '--no-optional-locks', '-C', str(self.source_path),
                     'rev-parse', target] for target in ('HEAD', 'HEAD^{tree}')]:
            return
        if argv == ['/usr/bin/git', '--no-optional-locks', '-C', str(self.source_path),
                    'status', '--porcelain=v1']:
            return
        raise ValueError('Query outside frozen read-only argv recipes')


def load_context(recovery=False):
    """A trusted human receipt is checked, never generated/authenticated here."""
    if sys.flags.optimize:
        raise ValueError('Nonoptimized interpreter required')
    if (Path(__file__).resolve().parent != PACKET / 'observer'
            or Path(sys.argv[0]).resolve().parent != PACKET / 'observer'):
        raise ValueError('Only frozen packet helper entry is eligible')
    manifest, spec, approval = (read_json(PACKET / 'MANIFEST.json'),
                                read_json(PACKET / 'COMMANDS.json'), read_json(APPROVAL))
    digest, approval_sha = sha_file(PACKET / 'MANIFEST.json'), sha_file(APPROVAL)
    if read_regular(PACKET / 'FREEZE.sha256') != (digest + '  MANIFEST.json\n').encode():
        raise ValueError('Packet freeze digest mismatch')
    start, end = approval.get('approved_at_unix'), approval.get('launch_not_after_unix')
    if (type(start) not in (int, float) or type(end) not in (int, float)
            or not math.isfinite(start) or not math.isfinite(end)
            or not re.fullmatch('[a-f0-9]{40}', manifest['source_commit'])
            or not re.fullmatch('[a-f0-9]{40}', manifest['source_tree'])):
        raise ValueError('Exact finite approval timestamps/source identities required')
    if not (approval.get('approved') is True and approval.get('single_use') is True
            and type(approval.get('attempts_authorized')) is int
            and approval['attempts_authorized'] == 1
            and approval['packet_manifest_sha256'] == digest
            and approval['source_commit'] == manifest['source_commit']
            and approval['source_tree'] == manifest['source_tree']
            and approval['job_path'] == str(JOB)
            and approval['authorization_reference'].strip()
            and 0 <= approval['approved_at_unix'] <= time.time()
            and 0 < approval['launch_not_after_unix'] - approval['approved_at_unix'] <= 604800
            and manifest['source_clone'] == str(SOURCE) and spec['environment'] == ENV):
        raise ValueError('Exact fresh human receipt/source/job/window required')
    if not recovery and time.time() >= approval['launch_not_after_unix']:
        raise ValueError('Expired launch window; no new work')
    env, _ = frozen_launch_environment(ENV, dict(os.environ))
    ctx = Context(BASE, PACKET, JOB, OBS, APPROVAL, manifest, approval,
                  digest, approval_sha, env, spec)
    expected = {'MANIFEST.json', 'FREEZE.sha256'}
    for row in manifest['files']:
        relative = Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts or str(relative) in expected:
            raise ValueError('Invalid/duplicate manifest member')
        expected.add(str(relative))
        f = PACKET / relative
        if f.stat().st_size != row['bytes'] or sha_file(f) != row['sha256']:
            raise ValueError('Packet bytes changed')
    actual = set()
    aliases = set()
    directories = {str(parent) for name in expected for parent in Path(name).parents
                   if str(parent) != '.'}
    for f in PACKET.rglob('*'):
        if f.is_symlink(): raise ValueError('Packet symlink')
        key = str(f.relative_to(PACKET)).casefold()
        if key in aliases: raise ValueError('Packet alias')
        aliases.add(key)
        if f.is_file():
            if f.stat().st_nlink != 1: raise ValueError('Packet file alias')
            actual.add(str(f.relative_to(PACKET)))
        elif not f.is_dir() or str(f.relative_to(PACKET)) not in directories:
            raise ValueError('Extra/special packet node')
    if actual != expected:
        raise ValueError('Packet inventory changed')
    python = read_json(PACKET / 'inputs.json')['tools']['python']
    if str(Path(sys.executable).resolve()) != python['path'] or sha_file(python['path']) != python['sha256']:
        raise ValueError('Pinned interpreter required')
    return ctx
