# SPDX-License-Identifier: LicenseRef-All-Rights-Reserved
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("consumer_profile", ROOT / "packaging/bootweave/profile.py")
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


class ProfileTests(unittest.TestCase):
    def test_exact_stopped_setup_uses_shared_package(self):
        result = profile.site_configuration("amd64", "vectivium-0.0.0.tgz", "a"*64)
        self.assertEqual(result, {"architecture": "amd64", "root_package": "vectivium-0.0.0.tgz",
            "setup": {"package": "vectivium-0.0.0.tgz", "path": "/usr/local/libexec/vectivium-supervisor",
                      "sha256": "a"*64, "arguments": ["prepare-appliance"]}})
        self.assertEqual(profile.site_configuration("arm64", "vectivium-0.0.0.tgz", "b"*64)["architecture"], "arm64")

    def test_invalid_source_selection_refuses(self):
        for args in (("other", "vectivium-0.0.0.tgz", "a"*64),
                     ("amd64", "../vectivium-1.tgz", "a"*64),
                     ("amd64", "other-1.tgz", "a"*64),
                     ("amd64", "vectivium-1.tgz", "not a digest")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                profile.site_configuration(*args)
