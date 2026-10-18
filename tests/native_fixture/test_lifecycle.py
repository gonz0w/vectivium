import signal
import unittest

from lifecycle import CustodyError, drain_group, recover_job, run_finalizers

OWNER = {'pid': 42, 'birth': 'epoch-A', 'marker': '/owned/job'}


def row(pid=42, birth='epoch-A', pgid=42, state='S', command='qemu /owned/job/disk'):
    return dict(pid=pid, birth=birth, pgid=pgid, state=state, command=command)


class World:
    def __init__(self, members):
        self.members = members
        self.clock = 0
        self.events = []
        self.on_signal = lambda sig: self.members.clear()

    def process(self, pid):
        return next((r.copy() for r in self.members if r['pid'] == pid), None)

    def group(self, pgid):
        return [r.copy() for r in self.members if r['pgid'] == pgid]

    def signal_group(self, pgid, sig):
        self.events.append(('signal', pgid, sig))
        self.on_signal(sig)

    def now(self):
        return self.clock

    def sleep(self, interval):
        self.clock += interval


class Child:
    def __init__(self, world):
        self.world = world
        self.pid = 42
        self.returncode = None

    def poll(self):
        self.world.events.append(('poll-own-child',))
        r = self.world.process(42)
        if not r or r['state'].startswith('Z'):
            self.world.members[:] = [x for x in self.world.members if x['pid'] != 42]
            self.returncode = 0
        return self.returncode


class LifecycleTests(unittest.TestCase):
    def test_parent_reaps_zombie_before_mutable_command_check(self):
        w = World([row(state='Z', command='(qemu-system-aarch64)')])
        result = drain_group(OWNER, w, Child(w))
        self.assertTrue(result['group_absent'])
        self.assertEqual(w.events[0], ('poll-own-child',))
        self.assertFalse(any(e[0] == 'signal' for e in w.events))

    def test_exited_leader_does_not_skip_descendants(self):
        w = World([row(pid=43, birth='child', command='owned descendant')])
        self.assertTrue(drain_group(OWNER, w, Child(w))['group_absent'])
        self.assertIn(('signal', 42, signal.SIGTERM), w.events)

    def test_watcher_zombie_is_not_live_mismatch_or_cleanup_success(self):
        w = World([row(state='Z', command='(defunct)')])
        result = drain_group(OWNER, w)
        self.assertFalse(result['group_absent'])
        self.assertTrue(result['live_members_absent'])
        self.assertEqual(result['pending_reap'], [42])
        self.assertFalse(w.events)

    def test_changed_live_identity_refuses_all_signals(self):
        for changed in [row(birth='reused'), row(pgid=9), row(command='unrelated')]:
            with self.subTest(changed=changed):
                w = World([changed])
                with self.assertRaises(CustodyError):
                    drain_group(OWNER, w)
                self.assertFalse(w.events)

    def test_term_then_kill_and_fresh_absence(self):
        w = World([row()])
        w.on_signal = lambda sig: w.members.clear() if sig == signal.SIGKILL else None
        self.assertTrue(drain_group(OWNER, w)['group_absent'])
        self.assertEqual([x[2] for x in w.events], [signal.SIGTERM, signal.SIGKILL])

    def test_unknown_observation_refuses_signal(self):
        w = World([row()])
        def unknown(pid):
            raise OSError('ps denied')
        w.process = unknown
        with self.assertRaises(OSError):
            drain_group(OWNER, w)
        self.assertFalse(w.events)

    def test_exit_between_observation_and_signal_is_reconciled(self):
        w = World([row()])
        def vanished(sig):
            w.members.clear()
            raise ProcessLookupError('concurrent exit')
        w.on_signal = vanished
        self.assertTrue(drain_group(OWNER,w)['group_absent'])

    def test_reused_leader_after_term_never_receives_kill(self):
        w=World([row()])
        w.on_signal=lambda sig:w.members.__setitem__(0,row(birth='reused'))
        with self.assertRaises(CustodyError):drain_group(OWNER,w)
        self.assertEqual(w.events,[('signal',42,signal.SIGTERM)])

    def test_wrong_child_handle_and_live_survivor_quarantine(self):
        w=World([row()]);child=Child(w);child.pid=99
        with self.assertRaises(CustodyError):drain_group(OWNER,w,child)
        self.assertFalse(w.events)
        w.on_signal=lambda sig:None
        with self.assertRaises(CustodyError):drain_group(OWNER,w)
        self.assertEqual([e[2] for e in w.events],[signal.SIGTERM,signal.SIGKILL])

    def test_cancel_persistence_failure_still_quiesces_but_never_deletes(self):
        seen=[]
        def fail():
            seen.append('cancel-write-failed');raise OSError('fsync')
        with self.assertRaises(CustodyError):
            recover_job(fail,lambda:seen.append('quiesce'),lambda:seen.append('delete'))
        self.assertEqual(seen,['cancel-write-failed','quiesce'])

    def test_all_finalizers_run_and_errors_remain(self):
        seen = []
        def action(name, fail=False):
            def run():
                seen.append(name)
                if fail:
                    raise RuntimeError(name)
                return name
            return run
        result = run_finalizers([(n, action(n, n in ['stop', 'guard']))
                                 for n in ['stop', 'reap', 'guard', 'close', 'observe', 'receipt']])
        self.assertEqual(seen, ['stop', 'reap', 'guard', 'close', 'observe', 'receipt'])
        self.assertEqual([x['step'] for x in result['errors']], ['stop', 'guard'])

    def test_guardian_order_and_no_delete_after_quiescence_failure(self):
        seen = []
        def callback(name):
            return lambda: seen.append(name)
        recover_job(callback('durable-cancel'), callback('coordinator-absent'), callback('observe-delete'))
        self.assertEqual(seen, ['durable-cancel', 'coordinator-absent', 'observe-delete'])
        seen.clear()
        def unknown():
            seen.append('ambiguous-owner')
            raise CustodyError('no quiescence')
        with self.assertRaises(CustodyError):
            recover_job(callback('durable-cancel'), unknown, callback('delete'))
        self.assertEqual(seen, ['durable-cancel', 'ambiguous-owner'])


if __name__ == '__main__':
    unittest.main()
