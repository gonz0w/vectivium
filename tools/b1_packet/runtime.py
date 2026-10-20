"""Finite future B1 helper I/O. Direct-child PID custody, never group signals.

Importing this module performs no query or process action. Tests inject clocks,
waits, signals and streams; native packet entry remains separately approved.
"""
import base64
from dataclasses import dataclass, field
import hashlib
import json
import os
import selectors
import signal
import subprocess
import time


class CustodyError(RuntimeError):
    pass


class QueryError(RuntimeError):
    def __init__(self, message, receipt):
        super().__init__(message)
        self.receipt = receipt


def process_rows(raw):
    rows = {}
    if not raw or not raw.endswith(b'\n'):
        raise ValueError('Complete process snapshot required')
    for line in raw[:-1].split(b'\n'):
        if not line or any(byte < 32 or byte >= 127 for byte in line):
            raise ValueError('Nonliteral process producer bytes')
        fields = line.decode('ascii').split(None, 9)
        if len(fields) != 10: raise ValueError('Malformed process row')
        pid, pgid = int(fields[0]), int(fields[6])
        if pid <= 0 or pgid <= 0 or pid in rows:
            raise ValueError('Ambiguous process snapshot')
        rows[pid] = {'pid': pid, 'birth': ' '.join(fields[1:6]),
                     'actual_pgid': pgid, 'rss_kib': int(fields[7]),
                     'state': fields[8], 'full_ps_command': fields[9]}
    return rows


_UNRESOLVED = []


def require_wait_support():
    if (signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL
            or not hasattr(os, 'waitid') or not hasattr(os, 'WNOWAIT')):
        raise CustodyError('Default SIGCHLD and nonreaping wait required before spawn')


class ProcessOps:
    waitid = staticmethod(os.waitid)
    wait4 = staticmethod(os.wait4)
    signal_pid = staticmethod(os.kill)
    decode = staticmethod(os.waitstatus_to_exitcode)
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)


@dataclass
class WaitState:
    consumed: bool = False
    lost: bool = False
    sealed: bool = False
    final_stop_attempted: bool = False
    status: object = None
    usage: object = None


@dataclass(frozen=True)
class BornPID:
    """Retain the actual born direct child until the last permitted PID signal.

    No group authority is created. Sealing retires all signal rights before
    wait4; a consumed or lost binding can never be revived from a ps row.
    """
    process: object
    pid: int
    ops: object = field(default_factory=ProcessOps)
    state: WaitState = field(default_factory=WaitState)

    def __post_init__(self):
        if (type(self.pid) is not int or self.pid <= 0
                or type(self.process.pid) is not int or self.process.pid != self.pid
                or self.process.returncode is not None):
            raise CustodyError('Exact positive born direct-child PID required')

    def retain(self):
        if (not self.state.consumed or self.process.returncode is None) and not any(
                x is self for x in _UNRESOLVED):
            _UNRESOLVED.append(self)

    def exited(self):
        if self.state.lost:
            raise CustodyError('Born wait custody lost')
        if self.state.consumed:
            return True
        try:
            row = self.ops.waitid(os.P_PID, self.pid,
                                  os.WEXITED | os.WNOHANG | os.WNOWAIT)
            if row is None or row.si_pid == 0:
                return False
            if row.si_pid != self.pid:
                raise CustodyError('Unexpected wait incarnation')
            return True
        except InterruptedError:
            return False
        except BaseException:
            self.state.lost = True
            self.retain()
            raise

    def stop(self, sig):
        if self.state.consumed or self.state.lost or self.state.sealed:
            raise CustodyError('No remaining born PID signal authority')
        if sig not in (signal.SIGTERM, signal.SIGKILL):
            raise CustodyError('Only bounded direct-PID TERM/KILL allowed')
        if self.state.final_stop_attempted:
            raise CustodyError('Final direct-PID stop already attempted')
        if sig == signal.SIGKILL:
            self.state.final_stop_attempted = True
        try:
            self.ops.signal_pid(self.pid, sig)
        except ProcessLookupError:
            pass
        except PermissionError:
            # A still-owned zombie reserves its PID. No group-quiescence claim.
            if not self.exited():
                raise

    def reap(self, deadline):
        if self.state.consumed:
            return self.state.status
        if self.state.lost:
            raise CustodyError('Cannot consume lost wait custody')
        self.state.sealed = True  # Retire signals before the fallible wait.
        try:
            while self.ops.now() < deadline:
                try:
                    pid, status, usage = self.ops.wait4(self.pid, os.WNOHANG)
                except InterruptedError:
                    continue
                if pid:
                    # Actual consumption is irreversible, even if decoding fails.
                    self.state.consumed = True
                    self.state.usage = usage
                    if pid != self.pid:
                        raise CustodyError('Unexpected consuming wait identity')
                    self.state.status = self.ops.decode(status)
                    self.process.returncode = self.state.status
                    return self.state.status
                self.ops.sleep(min(.02, max(0, deadline - self.ops.now())))
            raise CustodyError('Direct child reap deadline; quarantine')
        except BaseException:
            if not self.state.consumed:
                self.state.lost = True
            self.retain()
            raise


def finalize(actions):
    """Every finalizer is attempted; primary failure is recorded separately."""
    results, errors = {}, []
    for name, action in actions:
        try:
            results[name] = action()
        except BaseException as error:
            errors.append({'stage': name, 'type': type(error).__name__,
                           'error': str(error)[:1024]})
    return {'results': results, 'errors': errors}


def collect(born, deadline, stdout_cap, stderr_cap, *, tick=None,
            selector_factory=selectors.DefaultSelector, read=os.read,
            combined_cap=None):
    """Bound pipes independently of leader state, retaining born custody.

    A deadline or stream error closes pipes without claiming descendants absent.
    Only the exact born child is signalled. No descendant or group signal is
    inferred from a still-open inherited pipe.
    """
    proc, ops = born.process, born.ops
    parts = {'stdout': bytearray(), 'stderr': bytearray()}
    selector = None
    primary = None
    term_at = None
    failed_at = None
    exited_at = None
    complete = False
    cleanup = {'results': {}, 'errors': []}
    # Finalization consumes this same deadline, never a later timeout.
    drain_deadline = deadline - min(2, max(0, deadline - ops.now()) / 4)
    try:
        selector = selector_factory()
        for name in parts:
            selector.register(getattr(proc, name), selectors.EVENT_READ, name)
        while selector.get_map():
            now = ops.now()
            if now >= drain_deadline:
                raise TimeoutError('Original bounded drain deadline')
            if failed_at is not None and now >= min(drain_deadline, failed_at + 15):
                raise TimeoutError('Bounded failure drain; descendant custody not claimed')
            if exited_at is not None and now >= min(drain_deadline, exited_at + 5):
                raise TimeoutError('Exited leader retained open pipes; quarantine')
            # The callback and deadline run even after the child has exited.
            if tick is not None:
                try:
                    tick()
                except BaseException as error:
                    primary = primary or error
                    if failed_at is None: failed_at = now
            if primary is not None and not born.exited():
                if term_at is None:
                    term_at = now
                    born.stop(signal.SIGTERM)
                elif now >= term_at + 10 and not born.state.final_stop_attempted:
                    born.stop(signal.SIGKILL)
            for key, _ in selector.select(min(.1, max(0, drain_deadline - now))):
                raw = read(key.fileobj.fileno(), 65536)
                if not raw:
                    selector.unregister(key.fileobj)
                    continue
                cap = stdout_cap if key.data == 'stdout' else stderr_cap
                left = cap - len(parts[key.data])
                if combined_cap is not None:
                    left = min(left, combined_cap - sum(map(len, parts.values())))
                parts[key.data].extend(raw[:max(0, left)])
                if len(raw) > left:
                    raise RuntimeError('Bounded ' + key.data + ' output cap')
            # Completion is observation only. It never consumes the wait.
            if born.exited() and exited_at is None:
                exited_at = ops.now()
        complete = True
    except BaseException as error:
        primary = primary or error
    finally:
        # At most the remaining original bound is available; no hidden extension.
        def term_if_live():
            nonlocal term_at
            if born.state.lost or born.state.consumed or born.state.sealed:
                return 'no-authority'
            if born.exited() or born.state.final_stop_attempted:
                return 'no-live-child-needing-TERM'
            if term_at is None:
                term_at = ops.now()  # latch before a refused/fallible signal
                born.stop(signal.SIGTERM)
            return 'direct-PID-TERM-attempted'
        def wait_grace():
            if (term_at is None or born.state.lost or born.state.consumed
                    or born.state.sealed or born.state.final_stop_attempted):
                return 'no-grace-available'
            remaining = max(0, deadline - ops.now())
            end = min(term_at + 10, deadline - min(1, remaining / 2))
            while ops.now() < end and not born.exited():
                ops.sleep(min(.02, max(0, end - ops.now())))
            return 'original-deadline-bounded-TERM-grace'
        def stop_if_live():
            if born.state.lost or born.state.consumed or born.state.sealed:
                return 'no-authority'
            if born.exited():
                return 'already-exited-held'
            if not born.state.final_stop_attempted:
                born.stop(signal.SIGKILL)
            return 'direct-PID-final-stop'
        cleanup = finalize([
            ('term', term_if_live),
            ('grace', wait_grace),
            ('direct_stop', stop_if_live),
            ('selector', lambda: selector.close() if selector is not None else None),
            ('stdin', lambda: proc.stdin.close() if proc.stdin is not None
             and not proc.stdin.closed else None),
            ('stdout', lambda: proc.stdout.close()),
            ('stderr', lambda: proc.stderr.close()),
            ('reap', lambda: born.reap(deadline)),
        ])
        born.retain()
    return {'stdout': bytes(parts['stdout']), 'stderr': bytes(parts['stderr']),
            'complete': complete and primary is None and not cleanup['errors'],
            'timeout': isinstance(primary, TimeoutError),
            'primary_error': None if primary is None else {
                'type': type(primary).__name__, 'error': str(primary)[:1024]},
            'cleanup': cleanup, 'exit_code': born.state.status,
            'wait_consumed': born.state.consumed, 'wait_lost': born.state.lost,
            'direct_pid_signals_only': True}


def query(ctx, argv, timeout=5, stdout_cap=1048576, stderr_cap=65536,
          retain_raw=True):
    """Future read-only helper query; callers classify successful nonzero status.

    The exact allowed recipes are checked by Context. Test contexts inject that
    check and Popen; no native adapter is needed by portable tests.
    """
    ctx.allow_query(argv)
    require_wait_support()
    started, mono = time.time(), time.monotonic()
    deadline = min(mono + timeout, ctx.deadline_monotonic())
    wrapped = [ctx.spec['python'], '-E', '-s', '-B',
               str(ctx.packet / 'observer/query_gate.py'), json.dumps(argv)]
    if deadline <= time.monotonic():
        raise QueryError('Original query deadline expired before spawn', {
            'argv': argv, 'cwd': str(ctx.base), 'started_unix': started,
            'finished_unix': time.time(), 'exit_code': None, 'pid': None,
            'complete': False, 'timeout': True, 'raw_complete': False,
            'not_started': True, 'stdout_bytes': 0, 'stderr_bytes': 0,
            'stdout_sha256': hashlib.sha256(b'').hexdigest(),
            'stderr_sha256': hashlib.sha256(b'').hexdigest(),
            'stdout_base64': '', 'stderr_base64': ''})
    try:
        proc = subprocess.Popen(wrapped, cwd=ctx.base, env=ctx.env, shell=False,
                                close_fds=True, pass_fds=(), start_new_session=True,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    except OSError as error:
        raise QueryError('Read-only query could not start', {
            'argv': argv, 'cwd': str(ctx.base), 'started_unix': started,
            'finished_unix': time.time(), 'exit_code': None, 'pid': None,
            'complete': False, 'timeout': False, 'raw_complete': False,
            'stdout_bytes': 0, 'stderr_bytes': 0,
            'stdout_sha256': hashlib.sha256(b'').hexdigest(),
            'stderr_sha256': hashlib.sha256(b'').hexdigest(),
            'stdout_base64': '', 'stderr_base64': '',
            'launch_error': {'type': type(error).__name__, 'errno': error.errno}}) from error
    born = BornPID(proc, proc.pid)
    result = collect(born, deadline, stdout_cap, stderr_cap)
    raw, err = result.pop('stdout'), result.pop('stderr')
    receipt = {**result, 'argv': argv, 'cwd': str(ctx.base),
               'exact_environment_sha256': hashlib.sha256(
                   json.dumps(ctx.env, sort_keys=True,
                              separators=(',', ':')).encode()).hexdigest(),
               'started_unix': started, 'finished_unix': time.time(),
               'elapsed_seconds': time.monotonic() - mono, 'pid': proc.pid,
               'stdout_bytes': len(raw), 'stderr_bytes': len(err),
               'stdout_sha256': hashlib.sha256(raw).hexdigest(),
               'stderr_sha256': hashlib.sha256(err).hexdigest(),
               'raw_complete': retain_raw and result['complete'],
               'stdout_base64': base64.b64encode(raw).decode() if retain_raw else None,
               'stderr_base64': base64.b64encode(err).decode() if retain_raw else None}
    if not receipt['complete']:
        raise QueryError('Read-only helper transport/custody incomplete', receipt)
    return raw, receipt
