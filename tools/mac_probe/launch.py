"""Proposed diskless launch contract. Only injected, independently trusted I/O."""
from dataclasses import dataclass
import re

from .controller import Boot, drive
from .limits import Evidence, Held, MiB
from .records import private


@dataclass(frozen=True)
class Recipe:
    argv: tuple[str, ...]
    executable_hash: str
    cd: str
    cd_size: int
    cd_hash: str


def recipe(plan):
    if type(plan.run_id) is not str or not re.fullmatch('[0-9a-f]{32}', plan.run_id):
        raise Held('invalid media directory')
    cd = '/private/tmp/vectivium-' + plan.run_id + '/inputs/cd80.iso'
    argv = ('/opt/homebrew/Cellar/qemu/11.1.1/bin/qemu-system-x86_64',
            '-S', '-no-user-config', '-nodefaults', '-machine', 'pc-q35-11.1',
            '-accel', 'tcg,thread=single', '-cpu', 'max', '-smp', '1', '-m', '1024',
            '-display', 'none', '-nic', 'none', '-no-reboot',
            '-chardev', 'socket,id=control,fd=3,server=off',
            '-mon', 'chardev=control,mode=control', '-serial', 'stdio',
            '-drive', 'if=none,id=bootcd,media=cdrom,format=raw,readonly=on,file=' + cd,
            '-device', 'ide-cd,drive=bootcd,bus=ide.0,bootindex=1')
    return Recipe(argv, '25afcb2986e4a0f2c567de17273f55de3c99792b78a07c99e923bb62024c088f',
                  cd, 12034048, 'f52aac4a19d1bb4a12712b4f169d0cfc41408a03f3a444d2e0e89886d2a2af51')


@dataclass(frozen=True)
class Window:
    plan: Boot
    device: int
    inode: int
    start: int
    end: int
    owner: str

    def validate(self, parent):
        info = private(parent, True)
        if (type(self.plan) is not Boot
                or any(type(n) is not int for n in (self.start, self.end,
                                                    self.device, self.inode))
                or (self.device, self.inode) != (info.st_dev, info.st_ino)
                or type(self.owner) is not str or not self.owner.strip()
                or not self.start <= self.plan.start < self.plan.expiry <= self.end):
            raise Held('unbound quiet window')


@dataclass(frozen=True)
class Reading:
    # Authenticated together by the external observer, including evidence.proof.
    window: Window
    spec: Recipe
    evidence: Evidence
    slots: int
    memory: int
    competing: int
    writers: int
    controls: bool


def check_paused(state, cd):
    # The private channel supplies decoded replies after QMP negotiation.
    try:
        status = state['status']
        cpu, = state['cpus']
        mem = state['memory']
        block, = state['blocks']
        disk = block['inserted']
        plugged = mem.get('plugged-memory', 0)
        if (status['running'] is False and status['status'] == 'prelaunch'
                and type(cpu['cpu-index']) is int and cpu['cpu-index'] == 0
                and cpu['target'] == 'x86_64'
                and type(mem['base-memory']) is int and mem['base-memory'] == 1024*MiB
                and type(plugged) is int and plugged == 0
                and block['device'] == 'bootcd' and disk['ro'] is True
                and disk['drv'] == 'raw' and disk['file'] == cd):
            return
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    raise Held('unexpected paused guest')


class Diskless:
    def __init__(self, window, parent, host, observer):
        if type(window) is not Window:
            raise Held('unbound quiet window')
        window.validate(parent)
        self.window, self.parent = window, parent
        self.spec = recipe(window.plan)
        self.host, self.observer = host, observer
        self.now, self.cancelled, self.pause = host.now, host.cancelled, host.pause
        self.read, self.close = host.read, host.close
        self.resume, self.quit = host.resume, host.quit

    def run(self, grant):
        return drive(self.window.plan, grant, self.parent, self)

    def observe(self, phase, pid):
        if phase == 'paused':
            check_paused(self.host.inspect_paused(pid), self.spec.cd)
        r = self.observer.measure(phase, pid)
        if (type(r) is not Reading or r.window != self.window or r.spec != self.spec
                or r.controls is not True
                or any(type(n) is not int for n in (r.slots, r.memory, r.competing, r.writers))
                or r.slots != 4 or r.memory != 8192*MiB or r.competing or r.writers):
            raise Held('unverified reservation or containment')
        r.window.validate(self.parent)
        return r.evidence

    def start_paused(self, plan):
        if plan != self.window.plan:
            raise Held('changed launch plan')
        return self.host.start_paused(self.spec)
