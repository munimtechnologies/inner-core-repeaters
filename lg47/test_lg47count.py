# Apache-2.0. MV2, Munim, Inc. Tests for lg47count (standard library only).
import unittest

import lg47count as L


class TestLists(unittest.TestCase):
    def test_pairs_are_the_25_unmeasured_graded_pairs(self):
        self.assertEqual(len(L.LONG_PAIRS), 25)
        self.assertEqual(len({(a, b) for a, b, _ in L.LONG_PAIRS}), 25)
        counts = {}
        for _a, _b, m in L.LONG_PAIRS:
            counts[m] = counts.get(m, 0) + 1
        self.assertEqual(counts, {"A": 7, "C": 9, "F": 5, "J": 2, "O": 2})

    def test_every_pair_has_a_pre2007_member(self):
        for a, b, _m in L.LONG_PAIRS:
            self.assertTrue(a in L.PRE2007 or b in L.PRE2007, (a, b))

    def test_all_pre2007_members_used(self):
        used = {x for a, b, _ in L.LONG_PAIRS for x in (a, b)}
        self.assertTrue(set(L.PRE2007) <= used)
        self.assertEqual(len(L.PRE2007), 9)

    def test_needed_events_includes_controls(self):
        ev = L.needed_events()
        for c in L.CONTROLS:
            self.assertIn(c, ev)
        self.assertEqual(len(ev), len(set(ev)))


class TestSources(unittest.TestCase):
    def test_sources_for(self):
        self.assertEqual(L.sources_for("1993-12-30"), ["nrcan"])
        self.assertEqual(L.sources_for("2012-05-29"), ["nrcan", "earthscope"])
        self.assertEqual(L.sources_for("2020-10-08"), ["earthscope"])

    def test_controls_in_both_archives(self):
        # control dates: 2007-03-23, 2012-05-29, 2013-06-09
        for d in ("2007-03-23", "2012-05-29", "2013-06-09"):
            self.assertEqual(L.sources_for(d), ["nrcan", "earthscope"])

    def test_pair_sources(self):
        self.assertEqual(L.pair_sources("1999-07-01", "2022-10-15"), ("nrcan", "earthscope"))
        self.assertEqual(L.pair_sources("1993-12-30", "1997-12-17"), ("nrcan", "nrcan"))
        self.assertEqual(L.pair_sources("2009-05-02", "2020-02-14"),
                         ("earthscope", "earthscope"))


class TestBlind(unittest.TestCase):
    def test_gate_only_drops_core_outcomes(self):
        r = {"ok_direct": True, "reason": "", "direct_cc": 0.97, "n_common": 15,
             "label_c310": "changed", "D_c310": 0.3, "floor_c310": 0.01,
             "label_direct": "same", "coda_ratio": 2.0, "direct_coda_x": 1.0, "lag": 0.1}
        g = L.gate_only(r)
        self.assertEqual(set(g), {"ok_direct", "reason", "direct_cc", "n_common"})
        for k in g:
            self.assertFalse(k.lower().startswith("label"))
            self.assertFalse(k.lower().startswith("d_"))

    def test_gate_only_empty(self):
        self.assertEqual(L.gate_only({}), {})


if __name__ == "__main__":
    unittest.main()
