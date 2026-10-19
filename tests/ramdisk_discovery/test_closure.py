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
        paths={row['path'] for row in IMAGE['entries']}
        names=set(BUILTINS['builtin_names'])
        self.assertEqual(missing(paths,names),(set(),set()))
        self.assertEqual(set(CLOSURE['required_externals']),set(CLOSURE['external_availability']))
        for name,digest in CLOSURE['source_bindings'].items():
            self.assertEqual(hashlib.sha256((ROOT/'tools/ramdisk_discovery'/name).read_bytes()).hexdigest(),digest,name)

    def test_each_required_command_and_builtin_removal_is_detected(self):
        paths={row['path'] for row in IMAGE['entries']};names=set(BUILTINS['builtin_names'])
        for path in CLOSURE['external_availability'].values():
            with self.subTest(path=path):self.assertEqual(missing(paths-{path},names),({path},set()))
        for name in CLOSURE['required_builtins']:
            with self.subTest(name=name):self.assertEqual(missing(paths,names-{name}),(set(),{name}))
        self.assertNotIn('printf',names)
        self.assertFalse({'/usr/bin/cmp','/usr/bin/wc','/usr/bin/sort'}&paths)
