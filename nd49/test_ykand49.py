# test_ykand49.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
# Offline tests of the pure parts of ykand49.py (numpy only; no waveforms, no network).
import math
import unittest

import numpy as np

import ykand49 as nd


class TestConstants(unittest.TestCase):
    def test_windows_match_yka(self):
        self.assertEqual(nd.N, 3200)
        self.assertEqual((nd.N0, nd.N1), (200, 1400))
        self.assertEqual(nd.SNR_W, (1560, 1840))
        self.assertEqual(nd.KEY, (1360, 2160))
        self.assertEqual(nd.SUB_LEN, 800)
        # the last realization must still fit inside the 1200-sample noise window
        self.assertLessEqual((nd.N_REAL - 1) * nd.REAL_STEP + nd.SUB_LEN, nd.N1 - nd.N0)


class TestNoise(unittest.TestCase):
    def test_sym_extend(self):
        sub = np.array([1.0, 2.0, 3.0, 4.0])
        y = nd.sym_extend(sub, 5, 17)
        self.assertEqual(len(y), 17)
        self.assertTrue(np.array_equal(y[5:9], sub))
        self.assertEqual(y[4], 1.0)   # mirror on the left
        self.assertEqual(y[9], 4.0)   # mirror on the right
        self.assertEqual(y[10], 3.0)
        self.assertEqual(y[3], 2.0)

    def test_realization_placement(self):
        beam = np.arange(nd.N, dtype=float)
        for r in (0, 3, nd.N_REAL - 1):
            nz = nd.noise_realization(beam, r)
            self.assertEqual(len(nz), nd.N)
            start = nd.N0 + r * nd.REAL_STEP
            self.assertTrue(np.array_equal(nz[nd.KEY[0]:nd.KEY[1]], beam[start:start + nd.SUB_LEN]))
        with self.assertRaises(ValueError):
            nd.noise_realization(beam, nd.N_REAL)

    def test_scale_factor(self):
        k = nd.scale_factor(10.0, 3.0)
        self.assertAlmostEqual(k * k, 8.0 / 91.0)
        self.assertIsNone(nd.scale_factor(3.0, 3.0))
        self.assertIsNone(nd.scale_factor(3.0, 5.0))
        self.assertIsNone(nd.scale_factor(10.0, 1.0))

    def test_degrade_hits_target_snr(self):
        rng = np.random.default_rng(49)
        t = np.arange(nd.N) / nd.FS
        sig = np.zeros(nd.N)
        sl = slice(nd.SNR_W[0], nd.SNR_W[1] + 200)
        sig[sl] = 40.0 * np.sin(2 * np.pi * 1.5 * t[sl])
        beam = sig + rng.standard_normal(nd.N)
        beam = beam / nd.rms(beam[nd.N0:nd.N1])
        snr_m = nd.rms(beam[nd.SNR_W[0]:nd.SNR_W[1]])
        self.assertGreater(snr_m, 20)
        for target in (13.65, 6.24):
            nz = rng.standard_normal(nd.N)
            y, snr_y, k = nd.degrade(beam, snr_m, nz, target)
            self.assertIsNotNone(y)
            self.assertAlmostEqual(nd.rms(y[nd.N0:nd.N1]), 1.0, places=9)
            self.assertLess(abs(snr_y - target) / target, 0.10)

    def test_window_snr(self):
        b = np.ones(nd.N)
        b[1700:1800] = 3.0
        self.assertAlmostEqual(nd.window_snr(b, 0.0, 1700, (0.0, 2.5)), 3.0)
        self.assertAlmostEqual(nd.window_snr(b, 100.0, 1600, (0.0, 2.5)), 3.0)
        self.assertTrue(math.isnan(nd.window_snr(b, 0.0, 3190, (0.0, 2.5))))


def crow(a, b, D, ok=True):
    return dict(ev1=a, ev2=b, D=D, ok=ok)


def srow(r, a, mate, D, ok=True):
    return dict(r=r, a=a, mate=mate, D=D, ok=ok)


CLEAN = [crow("a1", "a2", 0.05), crow("a1", "a3", 0.06), crow("a2", "a3", 0.04),
         crow("a1", "b", 0.15), crow("a2", "b", 0.13), crow("a3", "b", 0.11),
         crow("a1", "x", 0.9, ok=False)]


class TestGrade(unittest.TestCase):
    def syn(self, val, n_real=2):
        out = []
        for r in range(n_real):
            for a, m in (("a1", "a2"), ("a2", "a1"), ("a1", "a3"), ("a3", "a1"), ("a2", "a3"), ("a3", "a2")):
                out.append(srow(r, a, m, val))
            out.append(srow(r, "b", "a1", 0.99))   # pairs with the target itself are excluded
            out.append(srow(r, "a1", "a1", 0.99))  # a == mate is excluded
        return out

    def test_bands(self):
        # medians: base 0.05, obs 0.13
        g = nd.grade_target(CLEAN, self.syn(0.12), "b", n_real=2)
        self.assertEqual((g["n_obs"], g["n_base"], g["n_pred"], g["n_pred_possible"]), (3, 3, 12, 12))
        self.assertAlmostEqual(g["med_base"], 0.05)
        self.assertAlmostEqual(g["med_obs"], 0.13)
        self.assertAlmostEqual(g["F"], 0.875)
        self.assertEqual(g["grade"], "noise explains")
        self.assertEqual(g["frac_same_band"], 1.0)
        self.assertEqual(nd.grade_target(CLEAN, self.syn(0.08), "b", 2)["grade"], "noise explains part")
        self.assertEqual(nd.grade_target(CLEAN, self.syn(0.055), "b", 2)["grade"], "not noise")

    def test_rho_and_correction(self):
        g = nd.grade_target(CLEAN, self.syn(0.12), "b", n_real=2)
        # rho for (a1,a2): 0.88/0.95, (a1,a3): 0.88/0.94, (a2,a3): 0.88/0.96 -> median 0.88/0.95
        self.assertAlmostEqual(g["rho_med"], 0.88 / 0.95)
        self.assertAlmostEqual(g["med_obs_corrected"], 1.0 - 0.87 / (0.88 / 0.95))

    def test_no_excess_and_untestable(self):
        clean = [crow("a1", "a2", 0.20), crow("a1", "a3", 0.20), crow("a2", "a3", 0.20),
                 crow("a1", "b", 0.10), crow("a2", "b", 0.10)]
        self.assertEqual(nd.grade_target(clean, self.syn(0.3), "b", 2)["grade"], "no excess to explain")
        failed = [dict(s, ok=False) for s in self.syn(0.12)]
        self.assertEqual(nd.grade_target(CLEAN, failed, "b", 2)["grade"], "untestable")
        self.assertEqual(nd.grade_target(CLEAN[:3] + CLEAN[4:5], self.syn(0.12), "b", 2)["grade"], "untestable")

    def test_band_edges(self):
        self.assertEqual(nd.band(0.75), "noise explains")
        self.assertEqual(nd.band(0.25), "noise explains part")
        self.assertEqual(nd.band(0.2499), "not noise")
        self.assertIsNone(nd.band(None))


class TestPlumbing(unittest.TestCase):
    def test_targets(self):
        snr = {"p": 100.0, "q": 80.0, "r": 10.0}
        self.assertEqual(nd.pick_targets("C", ["us6000c6sf", "p"], dict(snr, us6000c6sf=1.0)),
                         [("us6000c6sf", "primary")])
        self.assertEqual(nd.pick_targets("A", ["p", "q"], snr), [])
        self.assertEqual(nd.pick_targets("D", ["p", "q", "r"], snr), [("r", "report")])
        self.assertEqual(nd.pick_targets("D", ["p", "q"], snr), [])
        self.assertEqual(nd.pick_targets("D", ["p", "q", "r"], dict(snr, r=60.0)), [])

    def test_syn_records(self):
        rows = [dict(ev1="a1", ev2="m~r3", D_c310=0.2, ok=True, cc_ref=0.95, snr_dir1=50, snr_dir2=12,
                     snr_coda1=60, snr_coda2=14),
                dict(ev1="m~r3", ev2="n~r3", D_c310=0.1, ok=True, cc_ref=0.9, snr_dir1=1, snr_dir2=1,
                     snr_coda1=1, snr_coda2=1),
                dict(ev1="a1", ev2="a2", D_c310=0.1, ok=True, cc_ref=0.9, snr_dir1=1, snr_dir2=1,
                     snr_coda1=1, snr_coda2=1)]
        out = nd.syn_records(rows, "b", "C")
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0]["a"], out[0]["mate"], out[0]["r"], out[0]["snr_dir_syn"]), ("a1", "m", 3, 12))

    def test_gate_compare(self):
        ours = [dict(ev1="a", ev2="b", D_c310=0.1, ok=True), dict(ev1="a", ev2="c", D_c310=0.2, ok=False)]
        ref = [dict(ev1="b", ev2="a", D_c310="0.1000000001", ok="True"),
               dict(ev1="a", ev2="c", D_c310="0.2", ok="False")]
        self.assertTrue(nd.gate_compare(ours, ref)["passed"])
        ref[0]["D_c310"] = "0.1001"
        self.assertFalse(nd.gate_compare(ours, ref)["passed"])
        self.assertFalse(nd.gate_compare(ours[:1], ref[1:])["passed"])


if __name__ == "__main__":
    unittest.main()
