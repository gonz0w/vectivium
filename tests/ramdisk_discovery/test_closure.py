"""Availability regressions against retained actual-image evidence, no execution."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
AUDIT=ROOT/'docs/milestones/M2a/D1/correction'
CLOSURE=json.loads((AUDIT/'command-closure.json').read_text())
IMAGE=json.loads((ROOT/'docs/milestones/M2a/N2/audit/actual-inventory.json').read_text())
BUILTINS=json.loads((ROOT/'docs/milestones/M2a/N2/audit/actual-builtins.json').read_text())


def missing(paths,builtins):
    return set(CLOSURE['external_availability'].values())-set(paths),set(CLOSURE['required_builtins'])-set(builtins)


class ClosureTests(unittest.TestCase):
    def test_source_bound_reachable_commands_available_in_actual_image(self):
        self.assertEqual(hashlib.sha256((AUDIT/'command-closure.json').read_bytes()).hexdigest(),
            '2a3a87cccbd43af53420b15ab54afeef2e2f06ce2e4b37e75e35064787909a34')
        review=json.loads((ROOT/'docs/milestones/M2a/lifecycle-custody-sources.json').read_text())
        current={item['path']:item for item in review['files']}
        self.assertEqual(review['superseded_discovery_bindings'],['host.py','lifecycle.py'])
        paths={row['path'] for row in IMAGE['entries']}
        names=set(BUILTINS['builtin_names'])
        self.assertEqual(missing(paths,names),(set(),set()))
        self.assertEqual(set(CLOSURE['required_externals']),set(CLOSURE['external_availability']))
        for name,digest in CLOSURE['source_bindings'].items():
            actual=hashlib.sha256((ROOT/'tools/ramdisk_discovery'/name).read_bytes()).hexdigest()
            item=current['tools/ramdisk_discovery/'+name]
            self.assertEqual(item['historical_discovery_sha256'],digest,name)
            if name in ('host.py','lifecycle.py'):
                # Host lifecycle changed; historical guest command availability
                # remains pinned. Current source review supplies no native proof.
                self.assertEqual(item['discovery_lineage'],'superseding-current-source',name)
                self.assertEqual(actual,item['sha256'],name)
                self.assertNotEqual(actual,digest,name)
            else:
                self.assertEqual(item['discovery_lineage'],'unchanged-historical-source',name)
                self.assertEqual(actual,digest,name)

    def test_each_required_command_and_builtin_removal_is_detected(self):
        paths={row['path'] for row in IMAGE['entries']};names=set(BUILTINS['builtin_names'])
        for path in CLOSURE['external_availability'].values():
            with self.subTest(path=path):self.assertEqual(missing(paths-{path},names),({path},set()))
        for name in CLOSURE['required_builtins']:
            with self.subTest(name=name):self.assertEqual(missing(paths,names-{name}),(set(),{name}))
        self.assertNotIn('printf',names)
        self.assertFalse({'/usr/bin/cmp','/usr/bin/wc','/usr/bin/sort'}&paths)
