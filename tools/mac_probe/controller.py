"""One retained boot. Trusted platform launch/observer adapters are intentionally absent."""
from dataclasses import dataclass
import hashlib
import os
import signal

from .limits import Held, check, digest
from .records import Records


@dataclass(frozen=True)
class Boot:
    run_id: str
    packet: str
    boot: str
    fence: str
    start: int
    expiry: int
    banner: bytes
    prompt: bytes

    def validate(self, grant):
        if (type(grant) is not Boot or self != grant
                or type(grant.start) is not int or type(grant.expiry) is not int
                or not all(digest(d) for d in (self.packet, self.boot, self.fence))
                or any(type(t) is not int for t in (self.start, self.expiry))
                or self.start < 0 or not 900 < self.expiry - self.start <= 3600
                or any(type(m) is not bytes or not 1 <= len(m) <= 256
                       for m in (self.banner, self.prompt))):
            raise Held('unbound boot plan')


class Child:
    """Only the exclusive launcher may construct this from a direct birth."""
    def __init__(self, pid, ops):
        if type(pid) is not int or pid <= 1:
            raise Held('bad child identity')
        self._pid = pid
        self.ops = ops
        self.may_signal = True
        self.exited = self.lost = self.waited = False

    @property
    def pid(self):
        return self._pid

    def done(self):
        if self.lost:
            raise Held('lost child')
        if not self.exited:
            try:
                row = self.ops.waitid(os.P_PID, self.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                if row is not None and row.si_pid != 0:
                    if row.si_pid != self.pid:
                        raise Held('wrong child')
                    self.exited = True
                    self.may_signal = False
            except BaseException:
                self.lost = True
                self.may_signal = False
                raise
        return self.exited

    def stop(self):
        if self.may_signal and not self.done():
            self.may_signal = False
            self.ops.kill(self.pid, signal.SIGKILL)

    def consume(self):
        if self.waited or not self.done():
            raise Held('no consuming wait')
        self.may_signal = False
        self.waited = True
        pid, status, _ = self.ops.wait4(self.pid, os.WNOHANG)
        if pid != self.pid:
            raise Held('uncertain wait')
        return os.waitstatus_to_exitcode(status)


class Trial:
    def __init__(self, plan, io):
        self.plan, self.io = plan, io
        self.last = plan.start
        self.work = plan.expiry - 900
        self.peaks = {}
        self.proofs = {}
        self.seen = set()
        self.history = bytes(32)
        self.measured = plan.start
        self.eof = set()
        self.prompt = False

    def now(self):
        t = self.io.now()
        if type(t) is not int or not self.last <= t < self.plan.expiry:
            raise Held('clock or expiry')
        self.last = t
        return t

    def ready(self):
        if self.io.cancelled() is not False or self.now() >= self.work:
            raise Held('cancelled or work window closed')

    def observe(self, phase, pid=None):
        sample = self.io.observe(phase, pid)
        peaks = check(sample, self.plan, phase, pid, self.now(), self.peaks)
        if (type(sample.sequence) is not int or sample.sequence != len(self.seen) + 1
                or sample.at < self.measured or sample.proof in self.seen
                or len(self.seen) >= 32768):
            raise Held('observation history')
        self.measured = sample.at
        self.peaks = peaks
        self.seen.add(sample.proof)
        self.history = hashlib.sha256(self.history + bytes.fromhex(sample.proof)).digest()
        self.proofs[phase] = sample.proof

    def fresh(self):
        self.ready()
        if self.last - self.measured > 5:
            raise Held('observation expired before action')

    def drain(self):
        # One bounded, fair read per channel. None means idle, empty bytes mean EOF.
        serial, stderr = self.io.read(0.1)
        for name, chunk in (('serial', serial), ('stderr', stderr)):
            if chunk is None:
                continue
            if type(chunk) is not bytes or len(chunk) > 65536 or name in self.eof:
                raise Held('invalid stream event')
            if chunk:
                self.records.capture(name, chunk)
            else:
                self.eof.add(name)
        return serial

    def watch(self, child):
        self.observe('paused', child.pid)
        self.ready()
        if child.done():
            raise Held('exit before resume')
        self.fresh()
        self.io.resume()
        tail = b''
        banner = False
        while not self.prompt:
            self.observe('running', child.pid)
            self.ready()
            if child.done():
                raise Held('exit before quit')
            chunk = self.drain()
            if chunk == b'':
                raise Held('missing prompt')
            tail += chunk or b''
            if not banner and self.plan.banner in tail:
                tail = tail.split(self.plan.banner, 1)[1]
                banner = True
            self.prompt = banner and self.plan.prompt in tail
            tail = tail[-256:]
        self.ready()
        self.io.quit()
        until = min(self.work, self.now() + 5)
        while not child.done():
            self.observe('quitting', child.pid)
            self.ready()
            if self.now() >= until:
                raise Held('quit timeout')
            self.drain()
        self.ready()
        if self.now() >= until:
            raise Held('late quit')

    def finish(self, child, errors):
        def attempt(name, action):
            try:
                return action()
            except BaseException:
                errors.append(name)
                return None

        def await_exit():
            until = min(self.plan.expiry, self.now() + 15)
            while not child.done():
                if self.now() >= until:
                    raise Held('unresolved child')
                self.io.pause(0.05)

        def drain_tail():
            until = min(self.plan.expiry, self.now() + 5)
            while len(self.eof) < 2:
                if self.now() >= until:
                    raise Held('open capture')
                self.drain()

        def stop():
            self.now()
            child.stop()

        attempt('stop', stop)
        child.may_signal = False
        attempt('exit', await_exit)
        status = attempt('wait', child.consume)
        attempt('drain', drain_tail)
        attempt('channels', self.io.close)
        attempt('capture', self.records.seal_streams)
        attempt('witness', lambda: self.observe('terminal', child.pid))
        if status != 0 or not self.prompt:
            errors.append('boot')
        if any(self.peaks.get(k, 0) < n for k, n in self.records.counts.items()):
            errors.append('unaccounted capture')
        result = dict(packet=self.plan.packet, pid=child.pid, prompt=self.prompt,
                      lost=child.lost, signals_retired=not child.may_signal,
                      exit=status, eof=sorted(self.eof), peaks=self.peaks,
                      proofs=self.proofs, observations=len(self.seen),
                      history=self.history.hex(), errors=errors)
        self.records.put('terminal', result)
        if errors:
            raise Held(', '.join(errors))
        return result


def drive(plan, grant, parent_fd, io):
    """One call from a future trusted coordinator. No CLI, implicit authority or retries."""
    plan.validate(grant)
    trial = Trial(plan, io)
    trial.ready()
    trial.observe('baseline')
    trial.ready()
    with Records(parent_fd, plan.run_id) as records:
        trial.records = records
        records.put('admission', dict(run=plan.run_id, packet=plan.packet, boot=plan.boot,
                                      fence=plan.fence, expiry=plan.expiry, proofs=trial.proofs))
        trial.ready()
        trial.observe('launch')
        trial.fresh()
        child = io.start_paused(plan)
        errors = []
        try:
            records.put('launch', dict(pid=child.pid, packet=plan.packet))
            trial.watch(child)
        except BaseException:
            errors.append('work')
        result = trial.finish(child, errors)
    trial.now()
    return result
