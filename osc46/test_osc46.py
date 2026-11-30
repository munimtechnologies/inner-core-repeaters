# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0.
# Made with AI agents working in MV2's name.
"""Unit tests for osc46 (pre-registration 46). Needs m2core.py (0.1.0) next to osc46.py."""
import itertools
import math
import os
import random
import shutil
import tempfile
import unittest

import osc46
import m2core

HEADER = ["array", "mult", "ev1", "ev2", "t1", "t2", "D", "ok", "snr_group1", "snr_group2", "snr_ref1",
          "snr_ref2", "snr_df1", "snr_df2", "D_direct", "D_c13"]

# Synthetic YKA multiplets whose states follow the sign of cos(2 pi (t - 2000) / 6):
# '+' near peaks (t - 2000 = 0 mod 6), '-' near troughs (3 mod 6). All dates avoid YKA's timing-error eras.
SYN = {
    "X": [("x1", 2000.1, 0), ("x2", 2003.1, 1), ("x3", 2006.1, 0), ("x4", 2009.1, 1), ("x5", 2012.1, 0)],
    "Y": [("y1", 1997.05, 1), ("y2", 2000.05, 0), ("y3", 2003.05, 1), ("y4", 2012.05, 0)],
    "Z": [("z1", 1994.15, 0), ("z2", 2006.15, 0), ("z3", 2009.15, 1), ("z4", 2012.15, 0)],
}


def write_syn(path):
    with open(path, "w") as f:
        f.write(",".join(HEADER) + "\n")
        for m, evs in sorted(SYN.items()):
            for (e1, t1, s1), (e2, t2, s2) in itertools.combinations(evs, 2):
                d = 0.02 if s1 == s2 else 0.4
                row = ["YKA", m, e1, e2, repr(t1), repr(t2), repr(d), "True"] + ["nan"] * 6 + ["", ""]
                f.write(",".join(row) + "\n")


class TestClocks(unittest.TestCase):
    def test_position_patch(self):
        self.assertAlmostEqual(m2core.position(2005.0, ("S", 10.0, 2005.0)), 1.0)
        self.assertAlmostEqual(m2core.position(2010.0, ("S", 10.0, 2005.0)), -1.0)
        self.assertEqual(m2core.position(2010.0, (2008.0, 2.0)), 2007.0)
        self.assertEqual(m2core.position(2005.0, None), 2005.0)
        self.assertEqual(m2core.position(2005.0, (2008.0, 2.0)), 2005.0)

    def test_grids(self):
        self.assertEqual(len(osc46.PERIODS), 72)
        self.assertEqual(osc46.PERIODS[0], 3.0)
        self.assertTrue(95.0 < osc46.PERIODS[-1] < 96.0)
        for P in osc46.PERIODS:
            ph = osc46.phases(P, osc46.FINE_STEP)
            self.assertEqual(ph[0], 2000.0)
            self.assertTrue(ph[-1] < 2000.0 + P / 2.0)
            n = len(ph)
            self.assertTrue((P / 2.0) / n <= osc46.FINE_STEP + 1e-9)
        self.assertEqual(len(set(osc46.FINE_CLOCKS)), len(osc46.FINE_CLOCKS))
        self.assertTrue(set(osc46.TEST_CLOCKS) <= set(osc46.FINE_CLOCKS))
        self.assertTrue(1500 < len(osc46.TEST_CLOCKS) < 2500)
        self.assertTrue(18000 < len(osc46.FINE_CLOCKS) < 24000)

    def test_bands(self):
        def n(b):
            return sum(1 for P in osc46.PERIODS if osc46.BANDS[b][0] <= P <= osc46.BANDS[b][1])
        self.assertEqual(n("full"), 72)
        self.assertEqual(n("W_6yr"), 10)
        self.assertEqual(n("T_20_30yr"), 9)
        self.assertEqual(n("Y_70yr"), 12)

    def test_reversal_invariance(self):
        rng = random.Random(1)
        for _ in range(200):
            evs = ["e%d" % i for i in range(rng.randint(3, 7))]
            times = dict((e, 1992.0 + 31.0 * rng.random()) for e in evs)
            items = [(e, rng.randint(0, 2)) for e in evs]
            P = rng.choice(osc46.PERIODS)
            tpk = 2000.0 + rng.random() * P / 2.0
            self.assertEqual(m2core.ordered(items, times, ("S", P, tpk)),
                             m2core.ordered(items, times, ("S", P, tpk + P / 2.0)))

    def test_long_period_matches_symmetric_fold(self):
        rng = random.Random(2)
        P = osc46.PERIODS[-1]
        for _ in range(200):
            evs = ["e%d" % i for i in range(rng.randint(3, 7))]
            times = dict((e, 2000.0 + 18.0 * rng.random()) for e in evs)
            items = [(e, rng.randint(0, 1)) for e in evs]
            self.assertEqual(m2core.ordered(items, times, ("S", P, 2009.0)),
                             m2core.ordered(items, times, (2009.0, 1.0)))

    def test_grade46(self):
        g = osc46.grade46
        self.assertEqual(g(2, True, 0.01, False, None), "untestable")
        self.assertEqual(g(3, False, 1.0, True, True), "broken")
        self.assertEqual(g(3, False, 1.0, True, False), "mixed")
        self.assertEqual(g(3, True, 0.05, False, False), "holds")
        self.assertEqual(g(3, True, 0.051, False, False), "fits-not-distinctive")
        self.assertEqual(g(3, False, 0.01, False, False), "mixed")

    def test_compare_gate(self):
        a = dict(grade="mixed", n_testable_units=11, n_testable_multiplets=7, I_fine_nonempty=False,
                 noturn_in_I=False, p_consist=0.042957, null_nonempty=42, drop_one_robust=False,
                 drop_one_breakers=["x", "y"], named_in_I={"w": False}, I_test={"n": 0})
        rows = [dict(array="YKA", mult="A", states="e:0@2000.000")]
        self.assertEqual(osc46.compare_gate(a, dict(a), rows, [dict(r) for r in rows]), [])
        b = dict(a, null_nonempty=41)
        self.assertEqual(osc46.compare_gate(a, b, rows, rows), ["null_nonempty"])
        rows2 = [dict(array="YKA", mult="A", states="e:1@2000.000")]
        self.assertEqual(osc46.compare_gate(a, a, rows, rows2), ["unit_states"])


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "syn_pairs.csv")
        write_syn(self.path)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_six_year_pattern(self):
        pairs, times, mev, cuts = osc46.load(self.path)
        tu = [u for u in m2core.build_units(pairs, cuts) if u["testable"]]
        self.assertEqual(sorted(u["mult"] for u in tu), ["X", "Y", "Z"])
        folds = m2core.grid_clocks(m2core.TEST_TURNS, m2core.TEST_RATIOS)
        self.assertEqual(m2core.intersection(tu, times, folds), [])       # no one-turn clock, no calendar
        self.assertTrue(osc46.any_fit(tu, times, [("S", 5.94, 2000.0)]))
        res, units, null, drops, fit_rows = osc46.analyse46(pairs, times, mev, cuts, n_shuffles=5)
        self.assertEqual(res["n_testable_multiplets"], 3)
        self.assertEqual(res["n_shuffles"], 5)
        w = res["bands"]["W_6yr"]
        self.assertTrue(w["I_test_n"] > 0)
        self.assertTrue(w["I_fine_nonempty"])
        self.assertEqual(w["grade"], "fits-not-distinctive")     # 5 shuffles: p >= 1/6
        self.assertEqual(res["bands"]["full"]["grade"], "fits-not-distinctive")
        self.assertTrue(any("W_6yr" in r["bands"] for r in fit_rows))
        for b, v in res["bands"].items():
            if not v["I_fine_nonempty"]:
                self.assertIn(v["grade"], ("broken", "mixed"))
        self.assertEqual(len(null), 5)


if __name__ == "__main__":
    unittest.main()
