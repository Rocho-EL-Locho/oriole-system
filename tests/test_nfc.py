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
        c = m.content({"Type": "URI", "URI": "https://a.example/\n\u202eb"})
        self.assertEqual((c[1], c[3][1]), ("https://a.example/b",) * 2)

    def test_where_a_link_goes(self):
        for uri, name in (("https://a.example/" + "x" * 400, "a.example"), ("https://A.example:8080/", "a.example"), ("http://[::1]/", "::1"),
                          ("https://b\u00fccher.example/", "xn--bcher-kva.example"), ("https://\u0430pple.example/", "xn--pple-43d.example"),
                          ("https://bank.example@evil.example/", None), ("https://bank.example%40evil.example@x.example", None),
                          ("https://evil.example\\@bank.example/", None), ("https:///path", None), ("https:x", None), ("http://[x/", None),
                          ("http://a.example:port/", None), ("https://stra\u00dfe.example/", "strasse.example"), ("https://a%2eexample/", None),
                          ("https://a.example%2f.b.example/", None), ("https://a b.example/", None), ("https://..example/", None), ("https://" + "a." * 80 + "example/", None)):
            c = m.content({"Type": "URI", "URI": uri})
            self.assertEqual(c[0], "Link on the tag: " + name if name else c[0], uri)
            self.assertEqual(bool(c[3]), bool(name), uri)
            if name:            # what is shown is what opens
                self.assertEqual(c[1], c[3][1])
                self.assertEqual(m.urlsplit(c[1]).hostname, name)
                self.assertTrue(c[1].split("/")[2].isascii(), uri)

    def test_address_stays(self):
        for uri in ("https://a.example:8443/x/y?z=1&b=%20#c", "http://a.example", "https://a.example/\u00fc?\u00e4", "http://[2001:db8::1]:80/x"):
            self.assertEqual(m.content({"Type": "URI", "URI": uri})[3], ("open", uri))
        self.assertEqual(m.content({"Type": "URI", "URI": "https://b\u00fccher.example:81/x"})[3][1], "https://xn--bcher-kva.example:81/x")

    def test_others(self):
        self.assertEqual(m.content({"Type": "Text", "Representation": "x\n\u202ey\0"}), ("Text on the tag", "x\ny", None, None))
        self.assertIsNone(m.content({"Type": "MIME", "MIME": "a/b"}))
        self.assertIsNone(m.content({}))

    def test_wifi(self):
        def f(kind, data):
            return kind.to_bytes(2, "big") + len(data).to_bytes(2, "big") + data

        def tag(name=b"net", key=b"secret12", cut=0):
            d = f(0x100e, f(0x1026, b"\1") + f(0x1045, name) + f(0x1003, b"\0\x20") + f(0x1027, key) + f(0x1020, b"\xff" * 6))
            return m.content({"Type": "MIME", "MIME": "application/vnd.wfa.wsc", "MIMEPayload": list(d[:len(d) - cut])})
        self.assertEqual(tag()[1:], ("net", "Connect", ("wifi", "net", "secret12")))
        self.assertNotIn("secret12", tag()[0] + tag()[1])
        self.assertEqual(tag(key=b"")[1:], ("net (open, without encryption)", "Connect", ("wifi", "net", "")))
        for bad in (dict(name=b""), dict(name=b"n" * 33), dict(name=b"\xff"), dict(name=b"a\nb"), dict(key=b"short"), dict(key=b"\xc3\xbc" * 5),
                    dict(cut=3), dict(cut=40)):
            self.assertIsNone(tag(**bad), bad)
        self.assertIsNone(m.content({"Type": "MIME", "MIME": "application/vnd.wfa.wsc"}))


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

    def call(self, method, args, done, path=None, interface=None):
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

    def test_off_with_a_card_in_the_case(self):
        self.s.want(True)
        self.c.run()
        self.c.tags.add("t")
        self.s.polling = False
        self.s.want(False)
        self.c.run()
        self.assertEqual(self.c.did[2:], ["Deactivate", "off"])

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
