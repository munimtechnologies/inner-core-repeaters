# Apache-2.0. MV2, Munim, Inc. Tests for lg47diag (standard library only).
import unittest

import lg47count as L
import lg47diag as G


class TestBlind(unittest.TestCase):
    def full_row(self):
        # Every key zw33.measure_pair wrote in results/lg47-v1/out/lg47_crosspath.csv.
        keys = ("n_common,ok_direct,reason,lag_s,cc_env,cc_fine,cc_ref,onset_s,onset_triggered,"
                "snr_direct_a,snr_direct_b,D_c310,floor_D_c310,half_a_D_c310,half_b_D_c310,"
                "snr_a_D_c310,snr_b_D_c310,ok_D_c310,label_D_c310,D_c16,floor_D_c16,half_a_D_c16,"
                "half_b_D_c16,snr_a_D_c16,snr_b_D_c16,ok_D_c16,label_D_c16,D_c13,floor_D_c13,"
                "half_a_D_c13,half_b_D_c13,snr_a_D_c13,snr_b_D_c13,ok_D_c13,label_D_c13").split(",")
        return {k: 1 for k in keys}

    def test_keeps_only_direct_keys(self):
        g = G.gate_stats(self.full_row())
        self.assertEqual(set(g), set(G.DIRECT_KEYS))

    def test_no_coda_outcome_survives(self):
        for k in G.gate_stats(self.full_row()):
            lk = k.lower()
            self.assertFalse(lk.startswith("label"), k)
            self.assertFalse(lk.startswith("d_"), k)
            self.assertFalse(lk.startswith("floor"), k)
            self.assertFalse(lk.startswith("half"), k)
            self.assertNotIn("_d_c", lk, k)

    def test_empty(self):
        self.assertEqual(G.gate_stats({}), {})

    def test_patch_points_lg47count_at_gate_stats(self):
        old_fn, old_v = L.gate_only, L.VERSION
        try:
            G.patch()
            self.assertIs(L.gate_only, G.gate_stats)
            self.assertIn("lg47diag", L.VERSION)
            self.assertEqual(len(L.LONG_PAIRS), 25)
        finally:
            L.gate_only, L.VERSION = old_fn, old_v


if __name__ == "__main__":
    unittest.main()
