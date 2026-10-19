"""Pure observer bookkeeping. Historical observation grants no signal rights."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    pid: int
    birth: str
    pgid: int

    def __post_init__(self):
        if (type(self.pid) is not int or self.pid <= 0 or type(self.pgid) is not int
                or self.pgid <= 0 or type(self.birth) is not str or not self.birth.strip()):
            raise ValueError('Explicit PID, birth and actual PGID required')


class ObservationLedger:
    """Attach role aliases to an already observed incarnation, not fresh false.

    Explicit declarations and complete producer observations are separate inputs.
    A bare PID alias resolves only when its declared birth is unique. Positive
    history is shared only by exact PID/birth/actual-PGID identity. An alias that
    becomes ambiguous loses resolution; absent rows never invent positive history.
    This ledger cannot prove present absence, file identity or kernel custody.
    """
    def __init__(self):
        self.explicit = set()
        self.roles = {}
        self.observed = set()

    def declare(self, role, pid, birth=None, pgid=None):
        if (type(role) is not str or not role or type(pid) is not int or pid <= 0
                or (pgid is not None and (type(pgid) is not int or pgid <= 0))):
            raise ValueError('Malformed role declaration')
        declaration = (pid, birth, pgid)
        if role in self.roles and self.roles[role] != declaration:
            raise ValueError('Role cannot change incarnation')
        if birth is not None:
            if pgid is None: raise ValueError('Explicit birth needs actual PGID')
            self.explicit.add(Identity(pid, birth, pgid))
        self.roles[role] = declaration

    def observe(self, rows):
        # Caller must establish successful, complete producer output first.
        identities = [Identity(r['pid'], r['birth'], r['pgid']) for r in rows]
        if len({item.pid for item in identities}) != len(identities):
            raise ValueError('Ambiguous process snapshot')
        self.observed.update(item for item in identities if item in self.explicit)

    def role(self, name):
        pid, birth, pgid = self.roles[name]
        matches = [item for item in self.explicit if item.pid == pid
                   and (birth is None or item.birth == birth)
                   and (pgid is None or item.pgid == pgid)]
        identity = matches[0] if len(matches) == 1 else None
        return {'identity': identity, 'positively_observed': identity in self.observed
                if identity is not None else False,
                'uncertainty': 'ambiguous-or-undeclared-incarnation' if identity is None
                else None if identity in self.observed else 'not-positively-observed'}


def validate_ready(owner, ready, observed_rows):
    """Real coordinator consumer: bind later receipt aliases to born observations."""
    ledger = ObservationLedger()
    ledger.declare('worker', owner['pid'], owner['birth'], owner['pid'])
    ledger.declare('guardian', owner['guardian_pid'], owner['guardian_birth'], owner['pid'])
    ledger.observe(observed_rows)
    if (ready['owner_pid'] != owner['pid'] or ready['owner_birth'] != owner['birth']
            or ready['pid'] != owner['guardian_pid'] or ready['birth'] != owner['guardian_birth']
            or ready['pgid'] != owner['pid']):
        raise ValueError('Guardian receipt incarnation mismatch')
    ledger.declare('ready-owner', ready['owner_pid'])
    ledger.declare('ready-guardian', ready['pid'])
    if not all(ledger.role(name)['positively_observed'] for name in ('ready-owner', 'ready-guardian')):
        raise ValueError('Guardian receipt lacks positive born observation')
