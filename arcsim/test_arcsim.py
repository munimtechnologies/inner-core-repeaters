# arcsim tests -- Apache-2.0 -- MV2, Munim, Inc. Made with AI agents working in MV2's name.
# Expected values derived by hand (see comments).
import math
import os
import unittest

import numpy as np

import arcpilot as ap
import arcsim as s

HERE = os.path.dirname(os.path.abspath(__file__))


def wav(t):
    return (np.exp(-(t / 0.3) ** 2) * np.sin(2 * math.pi * 2.0 * t)
            + 0.5 * np.exp(-((t - 6.0) / 1.0) ** 2) * np.sin(2 * math.pi * 1.5 * t))


# the 4-pair example: D = |dclock| + 0.1
EX = [(2000.0, 2005.0), (2003.0, 2022.25), (2005.0, 2008.0), (2003.0, 2011.0)]


def ex_pairs(mult="A"):
    out = []
    for t1, t2 in EX:
        d = abs(s.clock(t2) - s.clock(t1)) + 0.1
        out.append({"mult": mult, "t1": t1, "t2": t2, "D": d})
    return out


class TestPinned(unittest.TestCase):
    def test_pilot_version(self):
        self.assertEqual(ap.VERSION, "0.1.0")
        self.assertEqual(ap.DETECT_SNR, 2.0)
        self.assertEqual(ap.MIN_ELEMENTS, 3)

    def test_events(self):
        ev = ap.read_events(os.path.join(HERE, "events.csv"))
        self.assertEqual(len(ev), 121)
        ids = {e["wang_no"] for e in ev}
        for w in (s.ANCHOR,) + s.MID + s.LATE:
            self.assertIn(w, ids)


class TestClockAndRanks(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(s.clock(2000.0), 2000.0)
        self.assertEqual(s.clock(2008.5), 2008.5)
        self.assertAlmostEqual(s.clock(2021.0), 2003.5)      # 2008.5 - 12.5 / 2.5
        self.assertAlmostEqual(s.clock(2022.25), 2003.0)     # 2008.5 - 13.75 / 2.5

    def test_ranks(self):
        self.assertEqual(s.ranks([10, 20, 20, 30]), [1.0, 2.5, 2.5, 4.0])
        self.assertEqual(s.ranks([3, 1, 2]), [3.0, 1.0, 2.0])

    def test_spearman(self):
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)
        self.assertTrue(math.isnan(s.spearman([1, 2, 3], [5, 5, 5])))
        self.assertTrue(math.isnan(s.spearman([1, 2], [1, 2])))

    def test_q_example(self):
        # D = [5.1, 0.1, 3.1, 4.6], dclock = [5, 0, 3, 4.5] -> rho_c = 1
        # dt = [5, 19.25, 3, 8] ranks [2, 4, 1, 3]; D ranks [4, 1, 2, 3] -> rho_t = -2 / 5 = -0.4
        q, rc, rt = s.q_stat(ex_pairs())
        self.assertAlmostEqual(rc, 1.0)
        self.assertAlmostEqual(rt, -0.4)
        self.assertAlmostEqual(q, 1.4)

    def test_q_skips_nan(self):
        ps = ex_pairs() + [{"mult": "A", "t1": 2000.0, "t2": 2001.0, "D": float("nan")}]
        self.assertAlmostEqual(s.q_stat(ps)[0], 1.4)


class TestBootstrap(unittest.TestCase):
    def test_identical_multiplets(self):
        # every multiplet holds the same 4 pairs, so every resample is those pairs repeated
        # equally often: ranks are an affine map of the originals and Q stays 1.4
        ps = ex_pairs("A") + ex_pairs("B") + ex_pairs("C")
        vals = s.bootstrap(ps, lambda x: s.q_stat(x)[0], n=50, seed=0)
        self.assertEqual(len(vals), 50)
        for v in vals:
            self.assertAlmostEqual(v, 1.4)
        f_pos, f_neg, n = s.shares(vals)
        self.assertEqual((f_pos, f_neg, n), (1.0, 0.0, 50))

    def test_deterministic(self):
        ps = ex_pairs("A") + [{"mult": "B", "t1": 2001.0, "t2": 2003.0, "D": 0.3},
                              {"mult": "B", "t1": 2001.0, "t2": 2020.0, "D": 0.2},
                              {"mult": "B", "t1": 2003.0, "t2": 2020.0, "D": 0.5}]
        f = lambda x: s.q_stat(x)[0]  # noqa: E731
        a = s.bootstrap(ps, f, n=30, seed=0)
        b = s.bootstrap(ps, f, n=30, seed=0)
        self.assertEqual([round(x, 12) if math.isfinite(x) else None for x in a],
                         [round(x, 12) if math.isfinite(x) else None for x in b])

    def test_shares_empty(self):
        f_pos, f_neg, n = s.shares([float("nan")])
        self.assertTrue(math.isnan(f_pos) and math.isnan(f_neg))
        self.assertEqual(n, 0)


class TestGrades(unittest.TestCase):
    def test_general(self):
        g = s.grade_general
        self.assertEqual(g(False, 1.0, 1.0, 0.0, True, True), "untestable")
        self.assertEqual(g(True, float("nan"), 1.0, 0.0, True, True), "untestable")
        self.assertEqual(g(True, 0.3, 0.96, 0.04, True, False), "backtracking")
        self.assertEqual(g(True, -0.3, 0.02, 0.98, True, True), "monotone")
        self.assertEqual(g(True, 0.3, 0.90, 0.10, True, False), "flat")
        self.assertEqual(g(True, 0.3, 0.90, 0.10, True, True), "unresolved")
        self.assertEqual(g(True, 0.3, 0.90, 0.10, False, False), "unresolved")
        self.assertEqual(g(True, -0.3, 0.90, 0.10, True, True), "unresolved")  # sign and share disagree

    def test_m0324(self):
        k = s.pkey
        d = {k("718", "848"): 0.1, k("718", "854"): 0.2, k("x2024", "718"): 0.15,
             k("718", "734"): 0.5, k("718", "742"): 0.4}
        self.assertEqual(s.grade_m0324(d, True)[0], "repeats")
        self.assertEqual(s.grade_m0324(d, False)[0], "untestable")
        d2 = dict(d)
        d2[k("718", "742")] = 0.12
        self.assertEqual(s.grade_m0324(d2, True)[0], "mixed")
        d3 = {k("718", "854"): 0.6, k("718", "859"): 0.7, k("718", "734"): 0.5}
        self.assertEqual(s.grade_m0324(d3, True)[0], "reversed")
        d4 = {k("718", "854"): 0.1, k("718", "734"): 0.5}            # only one late pair
        self.assertEqual(s.grade_m0324(d4, True)[0], "untestable")
        d5 = {k("718", "854"): 0.1, k("718", "859"): float("nan"), k("718", "848"): 0.2}  # no mid pair
        self.assertEqual(s.grade_m0324(d5, True)[0], "untestable")

    def test_straddles(self):
        self.assertTrue(s.straddles(2003.0, 2010.0, [2004.6]))
        self.assertTrue(s.straddles(2010.0, 2003.0, [2004.6]))
        self.assertFalse(s.straddles(2005.0, 2010.0, [2004.6, 2015.3]))
        self.assertTrue(s.straddles(2005.0, 2015.3, [2004.6, 2015.3]))

    def test_change_dates(self):
        d = [ap.decimal_year(ap.parse_time(x)) for x in s.CHANGE_DATES["SPITS"]]
        self.assertAlmostEqual(d[0], 2004 + 223 / 366, places=4)
        self.assertAlmostEqual(d[1], 2015 + 124 / 365, places=4)
        d = ap.decimal_year(ap.parse_time(s.CHANGE_DATES["ARCES"][0]))
        self.assertAlmostEqual(d, 2014 + 259 / 365, places=4)

    def test_quantile_rank(self):
        self.assertAlmostEqual(s.quantile_rank(0.5, [0.1, 0.2, 0.6, 0.9]), 0.5)
        self.assertTrue(math.isnan(s.quantile_rank(float("nan"), [0.1])))


class TestMeasure(unittest.TestCase):
    def setUp(self):
        self.t = s.grid_times()

    def test_grid(self):
        self.assertEqual(len(self.t), 3280)       # 82 s at 40 Hz
        self.assertAlmostEqual(self.t[0], -66.0)
        self.assertEqual(s.idx(-66.0), 0)
        self.assertEqual(s.idx(3.0), 2760)        # 69 s * 40
        self.assertEqual(s.idx(10.0), 3040)

    def test_align_later(self):
        a = wav(self.t)
        b = wav(self.t - 0.5)                     # b arrives 0.5 s later -> lag +20 samples
        lag, cc = s.align(a, b)
        self.assertEqual(lag, 20)
        self.assertGreater(cc, 0.999999)
        self.assertLess(1.0 - s.cc_at(a, b, s.LATE_WIN, lag), 1e-9)

    def test_align_earlier(self):
        a = wav(self.t)
        b = wav(self.t + 0.25)                    # b earlier -> lag -10
        lag, cc = s.align(a, b)
        self.assertEqual(lag, -10)

    def test_pair_measure(self):
        a = wav(self.t)
        b = wav(self.t - 0.5)
        A = {"X": a, "Y": a, "Z": a, "W": a}
        B = {"X": b, "Y": b, "Z": b}
        m = s.pair_measure(A, B)
        self.assertEqual(m["n_common"], 3)
        self.assertAlmostEqual(m["lag_s"], 0.5)
        self.assertLess(m["D_late"], 1e-9)
        self.assertLess(m["D_full"], 1e-9)
        self.assertIsNone(s.pair_measure(A, {"X": b, "Y": b}))

    def test_changed_coda(self):
        # same onset, coda flipped in sign -> D_late near 2, alignment unaffected
        a = wav(self.t)
        b = np.exp(-(self.t / 0.3) ** 2) * np.sin(2 * math.pi * 2.0 * self.t) \
            - 0.5 * np.exp(-((self.t - 6.0) / 1.0) ** 2) * np.sin(2 * math.pi * 1.5 * self.t)
        m = s.pair_measure({"X": a, "Y": a, "Z": a}, {"X": b, "Y": b, "Z": b})
        self.assertEqual(m["lag_s"], 0.0)
        self.assertGreater(m["D_late"], 1.9)

    def test_norm_trace(self):
        fs = 40.0
        tt = np.arange(-90, 40, 1 / fs)
        x = np.sin(2 * math.pi * 2.0 * tt)
        y = s.norm_trace(x, tt, fs)
        noi = (tt >= -62) & (tt <= -12)
        self.assertAlmostEqual(ap.rms(y[noi]), 1.0, places=6)
        self.assertIsNone(s.norm_trace(np.zeros_like(tt), tt, fs))


if __name__ == "__main__":
    unittest.main()
