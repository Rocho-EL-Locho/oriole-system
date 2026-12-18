#!/usr/bin/env python3
"""Tests for the plan parsing of oriole-upgrade: python3 tests/test_oriole_upgrade.py"""
import importlib.machinery
import importlib.util
import os
import unittest

_path = os.path.join(os.path.dirname(__file__), "..", "src", "oriole-upgrade")
_spec = importlib.util.spec_from_loader("ou", importlib.machinery.SourceFileLoader("ou", _path))
ou = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ou)

PLAN = """fetch https://dl-cdn.alpinelinux.org/alpine/edge/main/aarch64/APKINDEX.tar.gz
( 1/6) Upgrading systemd (263_rc2-r0 -> 263-r0)
( 2/6) Upgrading postmarketos-base-mesa (82-r0 -> 83-r0)
( 3/6) Replacing firmware-google-oriole-bt@oriole (0395-r1 -> 0395-r1)
( 4/6) Purging old-thing (1.0-r0)
( 5/6) Installing slurp (1.5.0-r0)
( 6/6) Downgrading foo (2.0-r1 -> 1.9-r0)
OK: 3590.7 MiB in 1626 packages
"""


class Plan(unittest.TestCase):
    def test_parse(self):
        plan = ou.parse_plan(PLAN)
        self.assertEqual(len(plan), 6)
        self.assertEqual(plan[2], ("Replacing", "firmware-google-oriole-bt", "0395-r1 -> 0395-r1"))
        self.assertEqual(plan[3], ("Purging", "old-thing", "1.0-r0"))

    def test_classify(self):
        boot, removals, kernel = ou.classify(ou.parse_plan(PLAN))
        self.assertEqual([p[1] for p in boot], ["systemd", "postmarketos-base-mesa", "firmware-google-oriole-bt"])
        self.assertEqual([p[1] for p in removals], ["old-thing", "foo"])
        self.assertEqual(kernel, [])

    def test_kernel(self):
        _, _, kernel = ou.classify([("Upgrading", "linux-postmarketos-gs101", "7.3.9-r324 -> 7.3.9-r325")])
        self.assertEqual(len(kernel), 1)

    def test_summary(self):
        plan = ou.parse_plan(PLAN)
        boot, removals, _ = ou.classify(plan)
        self.assertTrue(ou.summary(plan, boot, removals).startswith("6 changes:"))


if __name__ == "__main__":
    unittest.main()
