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
        record=json.loads((ROOT/'docs/milestones/M2a/lifecycle-custody-sources.json').read_text())
        self.assertEqual(record['scope'],'source-only review; no native packet or authority')
        self.assertEqual(record['base_commit'],'434e60ab3f1c05b0de26bf6ef98052c949da5e71')
        historical=record['historical_review']
        self.assertEqual(historical['path'],'docs/milestones/M2a/B1/reviewed-sources.json')
        self.assertEqual(historical['sha256'],'356e562df0d14a3479015461e65abbf36d281e165dd74db43ab46de93fce8868')
        raw=(ROOT/historical['path']).read_bytes()
        self.assertEqual(len(raw),historical['bytes'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),historical['sha256'])
        discovery=record['historical_discovery_review']
        self.assertEqual(discovery['path'],'docs/milestones/M2a/D1/correction/command-closure.json')
        self.assertEqual(discovery['sha256'],'2a3a87cccbd43af53420b15ab54afeef2e2f06ce2e4b37e75e35064787909a34')
        discovery_raw=(ROOT/discovery['path']).read_bytes()
        self.assertEqual(len(discovery_raw),discovery['bytes'])
        self.assertEqual(hashlib.sha256(discovery_raw).hexdigest(),discovery['sha256'])
        previous=json.loads(raw)
        expected={item['path'] for item in previous['files']}
        for name in ['tools/native_fixture','tools/ramdisk_discovery',
                     'tests/native_fixture','tests/ramdisk_discovery']:
            for path in (ROOT/name).rglob('*'):
                self.assertFalse(path.is_symlink())
                if path.is_file() and '__pycache__' not in path.parts:
                    expected.add(str(path.relative_to(ROOT)))
        expected.update(['TESTING.md','docs/milestones/M2a/lifecycle-custody.md',discovery['path']])
        self.assertEqual({item['path'] for item in record['files']},expected)
        self.assertEqual(len(record['files']),len(expected))
        prior={item['path']:item for item in previous['files']}
        superseded=[]
        for item in record['files']:
            relative=Path(item['path'])
            self.assertFalse(relative.is_absolute())
            self.assertNotIn('..',relative.parts)
            self.assertEqual(str(relative),item['path'])
            component=ROOT
            for part in relative.parts:
                component=component/part
                self.assertFalse(component.is_symlink())
            raw=(ROOT/item['path']).read_bytes()
            self.assertEqual(len(raw),item['bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),item['sha256'])
            old=prior.get(item['path'])
            if old is None:
                self.assertEqual(item['lineage'],'newly-covered-current-source')
            elif (item['bytes'],item['sha256'])==(old['bytes'],old['sha256']):
                self.assertEqual(item['lineage'],'unchanged-historical-source')
            else:
                self.assertEqual(item['lineage'],'superseding-current-source')
                superseded.append(item['path'])
        self.assertEqual(superseded,record['superseded_historical_sources'])
        self.assertEqual(set(superseded),{
            'tests/native_fixture/test_host.py','tests/native_fixture/test_lifecycle.py',
            'tests/native_fixture/test_phase.py','tools/native_fixture/host.py',
            'tools/native_fixture/lifecycle.py'})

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
