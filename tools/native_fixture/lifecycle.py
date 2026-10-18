"""Bounded ownership/reaping policy; effects are injected for offline replay."""
import signal


class CustodyError(RuntimeError):
    pass


def known(owner, row):
    """A zombie loses argv; birth/PGID still identify that exited leader."""
    return bool(row and row['pid'] == owner['pid'] and row['birth'] == owner['birth']
                and row['pgid'] == owner['pid']
                and (row['state'].startswith('Z') or owner['marker'] in row['command']))


def drain_group(owner, ops, child=None, term_seconds=2, kill_seconds=2):
    """Reap our child first, then reconcile the exclusively created PGID.

    An observer cannot reap a zombie. Such a group remains pending, never clean.
    Exclusive PGID custody is an entry prerequisite; time expiry grants no custody.
    """
    if child is not None and child.pid != owner['pid']:
        raise CustodyError('Not the recorded Popen child')

    def observe():
        if child is not None:
            child.poll()  # waitpid(WNOHANG) before any mutable argv observation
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

    rows = observe()
    for sig, seconds in [(signal.SIGTERM, term_seconds), (signal.SIGKILL, kill_seconds)]:
        if not rows:
            return result(rows)
        if any(not r['state'].startswith('Z') for r in rows):
            rows = observe()  # revalidate immediately before each scoped signal
            if any(not r['state'].startswith('Z') for r in rows):
                try:
                    ops.signal_group(owner['pid'], sig)
                except ProcessLookupError:
                    if observe():
                        raise CustodyError('Signal absence disagrees with fresh observation')
        end = ops.now() + seconds
        while rows and ops.now() < end:
            ops.sleep(min(.1, max(0, end-ops.now())))
            rows = observe()
        rows = observe()
    if any(not r['state'].startswith('Z') for r in rows):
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
