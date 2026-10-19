"""Pure replay of short-lived declarations and subsequent role aliases."""
import unittest
from observation import ObservationLedger


class ObservationTests(unittest.TestCase):
    def test_completed_alias_inherits_previously_observed_exact_incarnation(self):
        ledger = ObservationLedger()
        ledger.declare('born', 42, 'A', 42)
        ledger.observe([dict(pid=42, birth='A', pgid=42)])
        ledger.observe([])  # exited before completion/watch receipt appeared
        ledger.declare('completion-owner', 42)
        self.assertTrue(ledger.role('completion-owner')['positively_observed'])
        self.assertIsNone(ledger.role('completion-owner')['uncertainty'])

    def test_actual_guardian_pgid_is_preserved_for_alias(self):
        ledger = ObservationLedger(); ledger.declare('guardian', 43, 'G', 42)
        ledger.observe([dict(pid=43, birth='G', pgid=42)])
        ledger.declare('watch-pid', 43)
        self.assertEqual(ledger.role('watch-pid')['identity'].pgid, 42)
        self.assertTrue(ledger.role('watch-pid')['positively_observed'])

    def test_reused_pid_or_different_actual_group_cannot_inherit_positive(self):
        ledger = ObservationLedger(); ledger.declare('old', 42, 'A', 42)
        ledger.observe([dict(pid=42, birth='A', pgid=42)])
        ledger.declare('new', 42, 'B', 42); ledger.declare('bare', 42)
        self.assertFalse(ledger.role('new')['positively_observed'])
        self.assertFalse(ledger.role('bare')['positively_observed'])
        ledger.declare('wrong-group', 42, 'A', 99)
        self.assertFalse(ledger.role('wrong-group')['positively_observed'])

    def test_unknown_alias_does_not_become_observed_from_absence(self):
        ledger = ObservationLedger(); ledger.declare('unknown', 42); ledger.observe([])
        self.assertFalse(ledger.role('unknown')['positively_observed'])

    def test_malformed_duplicate_snapshot_and_rebound_role_refuse(self):
        ledger = ObservationLedger(); ledger.declare('born', 42, 'A', 42)
        with self.assertRaises(ValueError): ledger.declare('born', 42, 'B', 42)
        with self.assertRaises(ValueError):
            ledger.observe([dict(pid=42, birth='A', pgid=42)] * 2)
        self.assertFalse(ledger.role('born')['positively_observed'])


if __name__ == '__main__': unittest.main()
