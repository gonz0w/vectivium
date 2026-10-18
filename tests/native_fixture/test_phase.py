import json
import hashlib
from pathlib import Path
import unittest
from phase_audit import audit_script

ROOT=Path(__file__).resolve().parents[2]
AUDIT=ROOT/'docs/milestones/M2a/N2/audit'


class PhaseTests(unittest.TestCase):
    def setUp(self):
        self.inventory=json.loads((AUDIT/'actual-inventory.json').read_text())
        self.builtins=json.loads((AUDIT/'actual-builtins.json').read_text())
        self.script=(ROOT/'tools/native_fixture/ramdisk.sh').read_text()
        self.shared=(ROOT/'tools/native_fixture/bootstrap_checks.sh').read_text()

    def test_finite_audit_is_bound_to_all_executor_sources(self):
        record=json.loads((ROOT/'docs/milestones/M2a/N3/audit/reviewed-sources.json').read_text())
        for item in record['files']:
            raw=(ROOT/item['path']).read_bytes()
            self.assertEqual(len(raw),item['bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),item['sha256'])

    def test_actual_small_shell_and_script_closure(self):
        self.assertNotIn('printf',self.builtins['builtin_names'])
        self.assertNotIn('/usr/bin/printf',[r['path'] for r in self.inventory['executables']])
        self.assertNotIn('/dev/cd1c',[r['path'] for r in self.inventory['entries']])
        audit_script(self.script,self.inventory,self.builtins,self.shared)

    def test_host_builtin_does_not_hide_unsupported_guest_utility(self):
        for word in ['printf','/usr/bin/printf','if printf','"printf"','$COMMAND','cmp','wc','sort','ps','awk','tr','uname','id']:
            with self.subTest(command=word),self.assertRaises(ValueError):
                audit_script(self.script+'\n'+word+' ignored\n',self.inventory,self.builtins,self.shared)

    def test_removed_utility_is_blocker(self):
        inventory=dict(self.inventory,executables=[r for r in self.inventory['executables'] if r['path']!='/bin/sha256'])
        with self.assertRaises(ValueError):audit_script(self.script,inventory,self.builtins,self.shared)

    def test_shared_source_changes_invalidate_command_closure(self):
        with self.assertRaises(ValueError):audit_script(self.script,self.inventory,self.builtins,self.shared+'\nprintf x\n')

    def test_reachable_shell_builtins_cannot_be_missing(self):
        for name in [':', 'continue', 'cd', '[', 'echo']:
            builtins=dict(self.builtins,builtin_names=[x for x in self.builtins['builtin_names'] if x!=name])
            with self.subTest(builtin=name),self.assertRaises(ValueError):
                audit_script(self.script,self.inventory,builtins,self.shared)


if __name__ == '__main__':unittest.main()
