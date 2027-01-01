"""Resource contract for the diskless TCG probe. No import-time operations."""
from dataclasses import dataclass
import re
import resource
from types import MappingProxyType


class Held(RuntimeError):
    """Evidence absent, uncertain or outside the one approved trial."""


MiB = 1024**2
CAPS = MappingProxyType(dict(cpu_seconds=2400, descriptors=64, memory=4096*MiB,
                             processes=1, work=1024*MiB, evidence=64*MiB,
                             serial=8*MiB, observer=4*MiB, stderr=MiB))


def limit_child(api=resource):
    """Only inside a future isolated exec gate. Memory and process proof is separate."""
    for key, cap in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0),
                     (resource.RLIMIT_NOFILE, CAPS['descriptors']),
                     (resource.RLIMIT_CPU, CAPS['cpu_seconds'])):
        if any(n != resource.RLIM_INFINITY and n < cap for n in api.getrlimit(key)):
            raise Held('never raise an existing limit')
        api.setrlimit(key, (cap, cap))
        if api.getrlimit(key) != (cap, cap):
            raise Held('child limit readback')


@dataclass(frozen=True)
class Evidence:
    # The external verifier supplies already authenticated observations.
    plan: object
    phase: str
    pid: int | None
    at: int
    proof: str
    limits: dict
    peaks: dict
    sequence: int


def digest(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def check(sample, plan, phase, pid, now, previous):
    if (type(sample) is not Evidence or sample.plan != plan or sample.phase != phase
            or type(sample.pid) is not type(pid) or sample.pid != pid
            or type(sample.at) is not int or not plan.start <= sample.at <= now
            or now - sample.at > 5 or not digest(sample.proof)):
        raise Held('missing or stale bound observation')
    if any(type(d) is not dict or d.keys() != CAPS.keys()
           for d in (sample.limits, sample.peaks)):
        raise Held('incomplete resource coverage')
    for name, cap in CAPS.items():
        limit, peak = sample.limits[name], sample.peaks[name]
        if type(limit) is not int or limit != cap or type(peak) is not int:
            raise Held('wrong resource contract')
        if not previous.get(name, 0) <= peak <= cap:
            raise Held('resource exceeded or lost peak')
    if pid is not None and not all(sample.peaks[k] for k in ('processes', 'memory', 'descriptors')):
        raise Held('missing child usage')
    if sample.peaks['evidence'] < sum(sample.peaks[n] for n in ('serial', 'observer', 'stderr')):
        raise Held('unaccounted capture')
    return sample.peaks.copy()
