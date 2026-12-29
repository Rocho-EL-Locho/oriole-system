#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for oriole-nfc without a chip. The whole way with neard and a simulated tag was tried in a virtual machine."""
import importlib.machinery
import importlib.util
import os
import sys
import unittest

sys.dont_write_bytecode = True
os.environ["LC_ALL"] = "C"
loader = importlib.machinery.SourceFileLoader("nfc", os.path.dirname(os.path.abspath(__file__)) + "/../src/oriole-nfc")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(m)
m.log = lambda *_: None


class Content(unittest.TestCase):
    def test_links(self):
        for uri, action in (("https://a.example/x?y=1", True), ("HTTP://a.example", True), ("mailto:a@b.example", True), ("geo:50,8", True),
                            ("javascript:alert(1)", False), ("file:///etc/passwd", False), ("tel:123", False), ("example.org", False),
                            ("intent://x", False), ("", False)):
            c = m.content({"Type": "URI", "URI": uri})
            self.assertEqual(bool(c and c[3]), action, uri)
        self.assertEqual(m.content({"Type": "URI", "URI": "https://a.example/\n\u202eb"})[1], "https://a.example/b")

    def test_others(self):
        self.assertEqual(m.content({"Type": "Text", "Representation": "x"}), ("Text on the tag", "x", None, None))
        self.assertEqual(m.content({"Type": "MIME", "SSID": "net", "Passphrase": "secret"})[1:], ("net", "Connect", ("wifi", "net", "secret")))
        self.assertNotIn("secret", m.content({"Type": "MIME", "SSID": "net", "Passphrase": "secret"})[1])
        self.assertIsNone(m.content({"Type": "MIME", "MIME": "a/b"}))
        self.assertIsNone(m.content({}))


class Chip:
    """neard as the search sees it"""

    def __init__(self):
        self.adapter, self.tags, self.did, self.real, self.errors, self.open = "/nfc0", set(), [], {"Powered": False, "Polling": False}, [], []

    def answer(self, name, done, **new):
        self.did.append(name)
        error = self.errors.pop(0) if self.errors else None
        if not error:
            self.real.update(new)
        self.open.append(lambda: done(error))

    def power(self, on, done):
        self.answer("on" if on else "off", done, Powered=on, Polling=False)

    def call(self, method, args, done):
        self.answer(method, done, Polling=method == "StartPollLoop")

    def state(self, done):
        self.open.append(lambda: done(dict(self.real)))

    def run(self):
        while self.open:
            self.open.pop(0)()


class Search(unittest.TestCase):
    def setUp(self):
        self.c, self.later = Chip(), []
        self.s = m.Search(self.c, lambda ms, f: self.later.append((ms, f)))

    def test_on_and_off(self):
        self.s.want(True)
        self.c.run()
        self.s.want(True)
        self.c.run()
        self.s.want(False)
        self.c.run()
        self.assertEqual(self.c.did, ["on", "StartPollLoop", "StopPollLoop", "off"])

    def test_changed_while_busy(self):
        self.s.want(True)
        self.s.want(False)
        self.s.want(True)
        self.s.want(False)
        self.assertEqual(self.c.did, ["on"])        # one step at a time
        self.c.run()
        self.assertEqual(self.c.did, ["on", "off"])

    def test_tag(self):
        self.s.want(True)
        self.c.run()
        self.c.tags.add("t")
        self.s.step()
        self.assertEqual(self.c.did[2:], [])
        self.c.tags.clear()
        self.s.tag_gone()
        self.c.run()
        self.assertEqual(self.c.did[2:], ["StartPollLoop"])

    def test_chip_does_not_answer(self):
        self.c.errors = ["Failed"] * 100
        self.s.want(True)
        for _ in range(20):
            self.c.run()
            self.assertEqual(len(self.later), 1)
            self.later.pop()[1]()
        self.assertLessEqual(len(self.c.did), 42)
        self.c.errors = []
        self.c.run()
        self.assertTrue(self.c.real["Polling"] or self.later)

    def test_pauses_grow(self):
        self.c.errors = ["Failed"] * 100
        self.s.want(True)
        pauses = []
        for _ in range(12):
            self.c.run()
            pauses.append(self.later[0][0])
            self.later.pop()[1]()
        self.assertEqual(pauses, sorted(pauses))
        self.assertEqual((pauses[0], pauses[-1]), (1000, 60000))

    def test_already_on(self):
        """neard was started again and does not know that the chip is on"""
        self.c.errors = ["already enabled"]
        self.s.want(True)
        self.c.run()
        self.later.pop()[1]()
        self.c.run()
        self.assertEqual(self.c.did, ["on", "off", "on", "StartPollLoop"])

    def test_without_chip(self):
        self.c.adapter = None
        self.s.want(True)
        self.assertEqual(self.c.did, [])


if __name__ == "__main__":
    unittest.main()
