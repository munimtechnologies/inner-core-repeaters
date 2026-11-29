# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Standard-library tests for xfer44.py (pre-registration 44)."""

import csv
import json
import math
import os
import tempfile
import unittest

import xfer44 as X


def row(label, q, graded=True, arr="YKA", multiplet="F"):
    r = dict(a="a", b="b", sep_days=1000.0, multiplet=multiplet, graded=graded, source="N",
             q=list(q), label_YKA="not measured", label_ILAR="not measured", D_YKA=None, D_ILAR=None)
    r["label_" + arr] = label
    return r


class TestPairs(unittest.TestCase):
    def test_counts(self):
        ps = X.long_pairs()
        by = {}
        for p in ps:
            by[p["multiplet"]] = by.get(p["multiplet"], 0) + 1
        self.assertEqual(by, {"A": 10, "C": 10, "F": 6, "J": 3, "O": 3, "I": 5})
        self.assertEqual(sum(1 for p in ps if p["graded"]), 32)
        self.assertEqual(len(ps), 37)

    def test_rules(self):
        for p in X.long_pairs():
            self.assertGreaterEqual(p["sep_days"], 730.0)
            self.assertFalse(p["a"] in X.OLD8 and p["b"] in X.OLD8)
            self.assertLess(p["date_a"], p["date_b"])
        keys = [(p["wang_a"], p["wang_b"]) for p in X.long_pairs()]
        self.assertNotIn((854, 859), keys)   # 222 days
        self.assertNotIn((853, 861), keys)   # 342 days
        self.assertIn((848, 859), keys)      # 826 days

    def test_events(self):
        ev_all, ev_new = X.pair_events(X.long_pairs())
        self.assertEqual(len(ev_all), 26)
        self.assertEqual(len(ev_new), 21)
        self.assertTrue(all(e[0] not in X.OLD8 for e in ev_new))
        self.assertEqual(len(set(e[0] for e in ev_all)), 26)


class TestStats(unittest.TestCase):
    def test_fisher(self):
        self.assertAlmostEqual(X.fisher_greater(3, 3, 0, 3), 1.0 / 20.0)
        self.assertAlmostEqual(X.fisher_greater(0, 3, 3, 3), 1.0)
        # 6/6 changed vs 1/10: P(X>=6) = C(7,6)C(9,0)/C(16,6)
        self.assertAlmostEqual(X.fisher_greater(6, 6, 1, 10), 7.0 / math.comb(16, 6))
        self.assertIsNone(X.fisher_greater(0, 0, 1, 10))

    def test_in_class(self):
        self.assertTrue(X.in_class(row("same", [0.1, 0.2, 0.3, 0.49]), 0.5))
        self.assertFalse(X.in_class(row("same", [0.1, 0.2, 0.3, 0.5]), 0.5))
        self.assertFalse(X.in_class(row("same", [0.1, 0.2, 0.3]), 0.5))

    def test_parse_q(self):
        self.assertEqual(X.parse_q("[0.1, 0.25]"), [0.1, 0.25])
        self.assertEqual(X.parse_q(""), [])
        self.assertEqual(X.parse_q(None), [])
        self.assertEqual(X.parse_q("[0.1, null]"), [0.1])


class TestGrades(unittest.TestCase):
    def short(self, n_same_low, n_changed_low, n_changed_mid):
        """low-q pairs (all q 0.05) and mid-q pairs (max q 0.45)."""
        return ([row("same", [0.05] * 4) for _ in range(n_same_low)] +
                [row("changed", [0.05] * 4) for _ in range(n_changed_low)] +
                [row("changed", [0.05, 0.05, 0.05, 0.45]) for _ in range(n_changed_mid)])

    def test_calibration_picks_loosest_usable(self):
        s = self.short(9, 1, 10)          # c=0.5: 20 pairs, 11 changed; c<=0.4: 10 pairs, 1 changed
        cal = X.calibrate(s, "YKA")
        self.assertEqual(cal["status"], "calibrated")
        self.assertEqual(cal["c_star"], 0.4)

    def test_no_calibrated_level(self):
        s = self.short(2, 8, 0)
        cal = X.calibrate(s, "YKA")
        self.assertEqual(cal["status"], "no calibrated level")
        g = X.transfer([], s, "YKA")
        self.assertEqual(g["grade"], "no calibrated level")

    def test_calibration_untestable(self):
        s = self.short(3, 0, 0)
        self.assertEqual(X.calibrate(s, "YKA")["status"], "calibration untestable")

    def test_transfer_grades(self):
        s = self.short(9, 1, 0)           # R_S = 0.1 at c = 0.5
        L = [row("changed", [0.05] * 4) for _ in range(6)]
        self.assertEqual(X.transfer(L, s, "YKA")["grade"], "change beyond the short-baseline level")
        L = [row("same", [0.05] * 4) for _ in range(6)]
        self.assertEqual(X.transfer(L, s, "YKA")["grade"], "no excess change")
        L = [row("same", [0.05] * 4) for _ in range(4)] + [row("changed", [0.05] * 4)] * 2
        self.assertEqual(X.transfer(L, s, "YKA")["grade"], "inconclusive")
        L = [row("changed", [0.05] * 4) for _ in range(5)]
        self.assertEqual(X.transfer(L, s, "YKA")["grade"], "untestable")
        # report-only pairs never count
        L = [row("changed", [0.05] * 4, graded=False) for _ in range(9)]
        self.assertEqual(X.transfer(L, s, "YKA")["grade"], "untestable")
        # pairs outside the class never count
        L = [row("changed", [0.05, 0.05, 0.05, 0.95]) for _ in range(9)]
        self.assertEqual(X.transfer(L, s, "YKA")["n_long"], 0)


class TestGradeFiles(unittest.TestCase):
    def write(self, path, rows):
        keys = list(rows[0].keys())
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow(r)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            sd, ld = os.path.join(d, "s"), os.path.join(d, "l")
            os.makedirs(sd)
            os.makedirs(ld)
            g, dec = [], []
            for i in range(10):
                a, b = "s%02da" % i, "s%02db" % i
                g.append(dict(a=a, b=b, sep_days=30, label_YKA="changed" if i == 0 else "same",
                              D_YKA=0.1, label_ILAR="nd", D_ILAR="", source="N", median_q=0.1))
                dec.append(dict(a=b, b=a, decision="N", n_stations=4, q=json.dumps([0.1] * 4)))
            self.write(os.path.join(sd, "sb43_graded_pairs.csv"), g)
            self.write(os.path.join(sd, "sb43_source_decisions.csv"), dec)
            g, dec = [], []
            for i in range(7):
                a, b = "l%02da" % i, "l%02db" % i
                g.append(dict(a=a, b=b, sep_days=3000, multiplet="F", graded=True,
                              label_YKA="changed", D_YKA=0.5, label_ILAR="not measured", D_ILAR="",
                              source="N", median_q=0.1))
                dec.append(dict(a=a, b=b, decision="N", n_stations=4, q=json.dumps([0.2] * 4)))
            self.write(os.path.join(ld, "xfer44_graded_pairs.csv"), g)
            self.write(os.path.join(ld, "xfer44_source_decisions.csv"), dec)
            res = X.grade(sd, ld)
            self.assertEqual(res["YKA"]["calibration"]["c_star"], 0.5)
            self.assertEqual(res["YKA"]["n_short"], 10)
            self.assertEqual(res["YKA"]["n_long"], 7)
            self.assertEqual(res["primary"]["grade"], "change beyond the short-baseline level")
            self.assertEqual(res["ILAR"]["grade"], "calibration untestable")
            self.assertEqual(res["unconditional"]["YKA"]["n_long"], 7)
            json.dumps(res)


if __name__ == "__main__":
    unittest.main()
