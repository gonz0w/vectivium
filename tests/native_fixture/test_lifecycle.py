"""Finite injected traces: no actual child, signal or host inventory."""
import signal
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import lifecycle
from lifecycle import BornChild, CustodyError, GroupKeeper, drain_group, recover_job, run_finalizers

OWNER = dict(pid=42, birth='epoch-A', marker='/owned/job')


def row(pid=42, birth='epoch-A', pgid=42, state='S', command='qemu /owned/job/disk'):
    return dict(pid=pid, birth=birth, pgid=pgid, state=state, command=command)


class World:
    def __init__(self, members):
        self.members, self.clock, self.events = members, 0, []
        self.on_signal = lambda sig: self.members.clear()
        self.self_pid, self.self_pgid, self.self_sid = lambda: 43, lambda: 42, lambda: 7
        self.kill_intent = lambda: self.events.append(('durable-kill-intent',))
    def process(self, pid):
        self.events.append(('process', pid))
        return next((r.copy() for r in self.members if r['pid'] == pid), None)
    def group(self, pgid):
        self.events.append(('group', pgid))
        return [r.copy() for r in self.members if r['pgid'] == pgid]
    def signal_group(self, pgid, sig):
        self.events.append(('signal', pgid, sig)); self.on_signal(sig)
    def now(self): return self.clock
    def sleep(self, seconds): self.clock += seconds
    def signals(self): return [e for e in self.events if e[0] == 'signal']


def born(pid=42): return BornChild(SimpleNamespace(pid=pid, returncode=None), pid)


class LifecycleTests(unittest.TestCase):
    def tearDown(self): lifecycle._UNRESOLVED.clear()

    def test_zombie_observation_never_reaps_or_claims_absence(self):
        w = World([row(state='Z', command='(defunct)')]); child = born()
        with patch.object(lifecycle.os, 'wait4') as wait:
            result = drain_group(OWNER, w, child); wait.assert_not_called()
        self.assertFalse(result['group_absent']); self.assertEqual(result['pending_reap'], [42])
        self.assertFalse(w.signals())

    def test_original_unreaped_leader_reserves_descendant_group(self):
        w = World([row(state='Z'), row(pid=44, birth='descendant')]); child = born()
        self.assertTrue(drain_group(OWNER, w, child)['group_absent'])
        self.assertEqual(w.signals(), [('signal', 42, signal.SIGTERM)])
        self.assertFalse(child.wait.consumed)

    def test_consumed_or_lost_wait_cannot_authorize_foreign_group(self):
        for flag in ('consumed', 'lost'):
            w = World([row(pid=44, birth='foreign')]); child = born()
            setattr(child.wait, flag, True)
            with self.assertRaises(CustodyError): drain_group(OWNER, w, child)
            self.assertFalse(w.events)

    def test_external_observer_never_signals(self):
        w = World([row()])
        with self.assertRaises(CustodyError): drain_group(OWNER, w, term_seconds=.2, kill_seconds=.2)
        self.assertFalse(w.signals()); self.assertLessEqual(w.clock, .5)

    def test_changed_identity_and_unknown_observation_refuse_signal(self):
        for changed in (row(birth='reused'), row(pgid=9), row(command='unrelated')):
            w = World([changed])
            with self.assertRaises(CustodyError): drain_group(OWNER, w, born())
            self.assertFalse(w.signals())
        w = World([row()])
        def unknown(pid): raise OSError('ps denied')
        w.process = unknown
        with self.assertRaises(OSError): drain_group(OWNER, w, born())
        self.assertFalse(w.signals())

    def test_term_then_kill_before_any_wait(self):
        w = World([row()]); child = born()
        w.on_signal = lambda sig: w.members.clear() if sig == signal.SIGKILL else None
        self.assertTrue(drain_group(OWNER, w, child)['group_absent'])
        self.assertEqual([e[2] for e in w.signals()], [signal.SIGTERM, signal.SIGKILL])
        self.assertTrue(child.wait.final_stop_attempted); self.assertFalse(child.wait.consumed)

    def test_reuse_after_term_never_receives_later_kill(self):
        w = World([row()]); child = born()
        def consumed(sig):
            child.wait.consumed = True; w.members[:] = [row(pid=44, birth='borrowed')]
        w.on_signal = consumed
        with self.assertRaises(CustodyError): drain_group(OWNER, w, child)
        self.assertEqual(w.signals(), [('signal', 42, signal.SIGTERM)])

    def test_actual_wait_latches_before_decode_and_forbids_late_signal(self):
        child = born(); w = World([]); child.stop_group(signal.SIGKILL, w)
        with patch.object(lifecycle.os, 'wait4', return_value=(42, 0, object())) as wait, \
             patch.object(lifecycle.os, 'waitstatus_to_exitcode', side_effect=ValueError('decode')):
            with self.assertRaises(ValueError): child.reap()
            self.assertTrue(child.wait.consumed); child.reap()
            with self.assertRaises(CustodyError): child.stop_group(signal.SIGKILL, w)
            wait.assert_called_once()
        self.assertEqual(len(w.signals()), 1)

    def test_nonreaping_completion_then_lost_wait_retains_handle(self):
        child = born()
        with patch.object(lifecycle.os, 'waitid', return_value=SimpleNamespace(si_pid=42)), \
             patch.object(lifecycle.os, 'wait4') as wait:
            self.assertTrue(child.exited()); self.assertFalse(child.wait.consumed); wait.assert_not_called()
        with patch.object(lifecycle.os, 'waitid', side_effect=ChildProcessError):
            with self.assertRaises(ChildProcessError): child.exited()
        self.assertTrue(child.wait.lost); self.assertIn(child, lifecycle._UNRESOLVED)

    def test_uncertain_actual_wait_forbids_second_exact_stop(self):
        child = born(43)
        with patch.object(lifecycle.os, 'kill') as stop, \
             patch.object(lifecycle.os, 'waitid', return_value=None), \
             patch.object(lifecycle.os, 'wait4', side_effect=OSError('uncertain wait')) as wait:
            with self.assertRaises(OSError): child.reap(exact_stop=True)
            self.assertTrue(child.wait.lost); self.assertIn(child, lifecycle._UNRESOLVED)
            with self.assertRaises(CustodyError): child.reap(exact_stop=True)
            stop.assert_called_once_with(43, signal.SIGKILL); wait.assert_called_once()

    def test_guardian_already_exited_is_observed_then_reaped_without_signal(self):
        child=born(43)
        with patch.object(lifecycle.os,'waitid',return_value=SimpleNamespace(si_pid=43)), \
             patch.object(lifecycle.os,'kill') as stop, \
             patch.object(lifecycle.os,'wait4',return_value=(43,9,object())) as wait:
            self.assertEqual(child.reap(exact_stop=True),-9)
            stop.assert_not_called();wait.assert_called_once();self.assertTrue(child.wait.consumed)

    def test_reap_requires_final_stop_and_born_pid_is_immutable(self):
        child = born(); child.process.pid = 99; self.assertEqual(child.pid, 42)
        with patch.object(lifecycle.os, 'wait4') as wait:
            with self.assertRaises(CustodyError): child.reap()
            wait.assert_not_called()
        with self.assertRaises(AttributeError): child.pid = 99

    def test_keeper_cannot_claim_absence_while_it_is_member(self):
        w = World([row(pid=43, birth='keeper')])
        self.assertFalse(drain_group(OWNER, w, GroupKeeper(43, 42, 7))['group_absent'])
        self.assertFalse(w.signals())

    def test_keeper_membership_loss_refuses_signal(self):
        w = World([row(), row(pid=43, birth='keeper')]); w.self_pgid = lambda: 99
        with self.assertRaises(CustodyError): drain_group(OWNER, w, GroupKeeper(43, 42, 7))
        self.assertFalse(w.signals())

    def test_keeper_kill_intent_precedes_self_kill_without_success(self):
        w = World([row(), row(pid=43, birth='keeper')]); w.on_signal = lambda sig: None
        with self.assertRaises(CustodyError): drain_group(OWNER, w, GroupKeeper(43, 42, 7), .1, .1)
        self.assertEqual(w.events[-2:], [('durable-kill-intent',), ('signal', 42, signal.SIGKILL)])

    def test_keeper_intent_write_failure_cannot_skip_owned_stop_or_repeat_it(self):
        w=World([row(),row(pid=43,birth='keeper')]);keeper=GroupKeeper(43,42,7)
        def fail():w.events.append(('intent-failed',));raise OSError('fsync')
        w.kill_intent=fail
        with self.assertRaises(OSError):keeper.stop_group(signal.SIGKILL,w)
        self.assertEqual(w.events,[('intent-failed',),('signal',42,signal.SIGKILL)])
        with self.assertRaises(CustodyError):keeper.stop_group(signal.SIGKILL,w)
        self.assertEqual(len(w.signals()),1)

    def test_membership_lost_during_intent_cannot_authorize_final_signal(self):
        w=World([row(),row(pid=43,birth='keeper')]);keeper=GroupKeeper(43,42,7)
        w.kill_intent=lambda:setattr(w,'self_pgid',lambda:99)
        with self.assertRaises(CustodyError):keeper.stop_group(signal.SIGKILL,w)
        self.assertFalse(w.signals())

    def test_no_implicit_popen_poll_wait_or_send_signal(self):
        class Poison:
            pid = 42
            def __getattr__(self, name): raise AssertionError('Implicit Popen operation: ' + name)
        child = BornChild(Poison(), 42); w = World([row(state='Z')])
        drain_group(OWNER, w, child); child.stop_group(signal.SIGKILL, w)
        with patch.object(lifecycle.os, 'wait4', return_value=(42, 0, object())):
            self.assertEqual(child.reap(), 0)

    def test_nondefault_sigchld_refuses_before_spawn(self):
        with patch.object(lifecycle.signal, 'getsignal', return_value=signal.SIG_IGN):
            with self.assertRaises(CustodyError): lifecycle.require_wait_support()

    def test_cancel_failure_still_quiesces_but_cannot_delete(self):
        seen = []
        def fail(): seen.append('cancel-failed'); raise OSError('fsync')
        with self.assertRaises(CustodyError):
            recover_job(fail, lambda: seen.append('quiesce'), lambda: seen.append('delete'))
        self.assertEqual(seen, ['cancel-failed', 'quiesce'])

    def test_all_finalizers_run_and_preserve_errors(self):
        seen = []
        def action(name):
            seen.append(name)
            if name in ('stop', 'selector-close'): raise RuntimeError(name)
        names = ['selector-close', 'stop', 'reap', 'guard', 'close', 'observe', 'receipt']
        result = run_finalizers([(n, lambda n=n: action(n)) for n in names])
        self.assertEqual(seen, names)
        self.assertEqual([x['step'] for x in result['errors']], ['selector-close', 'stop'])


if __name__ == '__main__': unittest.main()
