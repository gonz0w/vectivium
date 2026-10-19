"""Bounded ownership/reaping policy; effects are injected for offline replay."""
from dataclasses import dataclass, field
import os
import signal
import sys
import time


class CustodyError(RuntimeError):
    pass


_UNRESOLVED = []


def require_wait_support():
    if (not hasattr(os, 'waitid') or not hasattr(os, 'WNOWAIT')
            or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL):
        raise CustodyError('Non-reaping wait and default SIGCHLD required before spawn')


@dataclass
class WaitState:
    consumed: bool = False
    lost: bool = False
    final_stop_attempted: bool = False
    status: object = None
    usage: object = None
    stop_errno: object = None
    quiescent_after_permission_error: bool = False


@dataclass(frozen=True)
class BornChild:
    """Strong immutable born binding. Never call Popen poll/wait/send_signal."""
    process: object
    pid: int
    wait: WaitState = field(default_factory=WaitState)

    def retain_unresolved(self):
        if not self.wait.consumed and not any(item is self for item in _UNRESOLVED):
            _UNRESOLVED.append(self)

    def authorize(self, pgid, ops):
        if self.pid != pgid or self.wait.consumed or self.wait.lost:
            raise CustodyError('Born leader wait reservation unavailable; no group signal')

    def exited(self):
        if self.wait.lost:
            raise CustodyError('Wait ownership lost')
        if self.wait.consumed:
            return True
        try:
            result = os.waitid(os.P_PID, self.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except InterruptedError:
            return False
        except BaseException:
            self.wait.lost = True
            self.retain_unresolved()
            raise
        if result is None or result.si_pid == 0:
            return False
        if result.si_pid != self.pid:
            self.wait.lost = True
            raise CustodyError('Unexpected wait identity')
        return True

    def stop_group(self, sig, ops):
        self.authorize(self.pid, ops)
        if sig == signal.SIGKILL:
            if self.wait.final_stop_attempted:
                return
            self.wait.final_stop_attempted = True
        elif self.wait.final_stop_attempted:
            raise CustodyError('Final stop already attempted')
        try:
            ops.signal_group(self.pid, sig)
        except ProcessLookupError:
            pass
        except PermissionError as error:
            self.wait.stop_errno = error.errno
            leader, rows = ops.process(self.pid), ops.group(self.pid)
            leaders = [r for r in rows if r['pid'] == self.pid]
            if (sys.platform != 'darwin' or error.errno != 1 or leader is None
                    or leader['pgid'] != self.pid or not leader['state'].startswith('Z')
                    or len(leaders) != 1 or leaders[0]['pgid'] != self.pid
                    or not leaders[0]['state'].startswith('Z')
                    or any(r['pgid'] != self.pid or not r['state'].startswith('Z') for r in rows)):
                raise
            self.wait.quiescent_after_permission_error = True

    def reap(self, seconds=5, exact_stop=False):
        if self.wait.consumed:
            return self.wait.status
        if self.wait.lost:
            self.retain_unresolved()
            raise CustodyError('Wait ownership lost; quarantine')
        if not exact_stop and not self.wait.final_stop_attempted:
            self.retain_unresolved()
            raise CustodyError('Final group stop must precede consuming wait')
        # The guardian is also our child, but is not a group leader. Its exact
        # born PID may be stopped before its sole consuming wait.
        if exact_stop and not self.exited():
            try:
                os.kill(self.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        end = time.monotonic() + seconds
        try:
            while True:
                if time.monotonic() >= end:
                    raise CustodyError('Owned child wait deadline; quarantine')
                try:
                    pid, status, usage = os.wait4(self.pid, os.WNOHANG)
                except InterruptedError:
                    continue
                except BaseException:
                    self.wait.lost = True
                    self.retain_unresolved()
                    raise
                if pid:
                    self.wait.consumed = True  # before any fallible conversion
                    if pid != self.pid:
                        self.wait.lost = True
                        raise CustodyError('Unexpected consuming wait')
                    self.wait.usage = usage
                    self.wait.status = os.waitstatus_to_exitcode(status)
                    self.process.returncode = self.wait.status
                    return self.wait.status
                if time.monotonic() >= end:
                    raise CustodyError('Owned child wait deadline; quarantine')
                time.sleep(.05)
        except ChildProcessError:
            self.wait.lost = True
            raise
        finally:
            self.retain_unresolved()


@dataclass
class KeeperState:
    final_stop_attempted: bool = False


@dataclass(frozen=True)
class GroupKeeper:
    """The running guardian's own kernel group membership reserves the PGID."""
    pid: int
    pgid: int
    sid: int
    terminal: KeeperState = field(default_factory=KeeperState)

    def authorize(self, pgid, ops):
        if (ops.self_pid() != self.pid or ops.self_pgid() != self.pgid
                or ops.self_sid() != self.sid or pgid != self.pgid):
            raise CustodyError('Actual guardian membership lost; no signal')

    def stop_group(self, sig, ops):
        self.authorize(self.pgid, ops)
        if self.terminal.final_stop_attempted:
            raise CustodyError('Keeper final stop already attempted; no further signal')
        if sig == signal.SIGKILL:
            # This kills the keeper too: durable intent, never a later success.
            self.terminal.final_stop_attempted = True
            try:
                ops.kill_intent()
            finally:
                # Persistence failure cannot suppress an independently owned
                # stop. A callback can never renew changed actual membership.
                self.authorize(self.pgid, ops)
                ops.signal_group(self.pgid, sig)
            raise CustodyError('Self-inclusive KILL returned; terminal proof unavailable')
        ops.signal_group(self.pgid, sig)


def known(owner, row):
    """A zombie loses argv; birth/PGID still identify that exited leader."""
    return bool(row and row['pid'] == owner['pid'] and row['birth'] == owner['birth']
                and row['pgid'] == owner['pid']
                and (row['state'].startswith('Z') or owner['marker'] in row['command']))


def drain_group(owner, ops, child=None, term_seconds=2, kill_seconds=2):
    """Signal only with an unreaped born leader or actual self membership.

    Birth/argv/ps are observation, never renewable authority. External callers
    without a reservation only wait for the owning parent/keeper, then quarantine.
    No consuming wait occurs here. Detached sessions are outside this claim.
    """
    if child is not None and child.pid != owner['pid']:
        if not isinstance(child, GroupKeeper) or child.pgid != owner['pid']:
            raise CustodyError('Not the recorded born leader/actual keeper')

    def observe():
        if child is not None:
            child.authorize(owner['pid'], ops)
        leader = ops.process(owner['pid'])
        if leader is not None and not known(owner, leader):
            raise CustodyError('Changed process identity; refusing signal')
        rows = ops.group(owner['pid'])
        if any(r['pgid'] != owner['pid'] for r in rows):
            raise CustodyError('Incoherent group observation')
        for row in rows:
            if row['pid'] == owner['pid'] and not known(owner, row):
                raise CustodyError('Changed leader in group observation')
        return rows

    def result(rows):
        return {'group_absent': not rows,
                'live_members_absent': all(r['state'].startswith('Z') for r in rows),
                'pending_reap': sorted(r['pid'] for r in rows if r['state'].startswith('Z'))}

    def others(rows):
        return [r for r in rows if not (isinstance(child, GroupKeeper) and r['pid'] == child.pid)]

    rows = observe()
    for sig, seconds in [(signal.SIGTERM, term_seconds), (signal.SIGKILL, kill_seconds)]:
        if not rows:
            return result(rows)
        if not any(not r['state'].startswith('Z') for r in others(rows)):
            return result(rows)
        if child is not None:
            rows = observe()  # revalidate immediately before each scoped signal
            if any(not r['state'].startswith('Z') for r in others(rows)):
                try:
                    child.stop_group(sig, ops)
                except ProcessLookupError:
                    if observe():
                        raise CustodyError('Signal absence disagrees with fresh observation')
        end = ops.now() + seconds
        while rows and ops.now() < end:
            ops.sleep(min(.1, max(0, end-ops.now())))
            rows = observe()
        rows = observe()
    if any(not r['state'].startswith('Z') for r in others(rows)):
        raise CustodyError('Live owned group remains; quarantine')
    return result(rows)


def run_finalizers(actions):
    """A failure must not suppress later reaping, closing or failed receipts."""
    results, errors = {}, []
    for name, action in actions:
        try:
            results[name] = action()
        except BaseException as error:
            errors.append({'step': name, 'type': type(error).__name__, 'error': str(error)})
    return {'results': results, 'errors': errors}


def recover_job(cancel, quiesce, cleanup):
    """Durable cancellation precedes quiescence; both must pass before deletion."""
    result = run_finalizers([('cancel', cancel), ('quiesce', quiesce)])
    if result['errors']:
        raise CustodyError('Recovery quarantined: ' + repr(result['errors']))
    return cleanup()
