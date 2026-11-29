# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name.
"""Unit tests for snr39.py (offline; the real tables are checked at run time by the reproduction check)."""

import math
import unittest

import snr39 as s


def ev_row(station, event, late, gated, pas):
    return dict(station=station, event=event, date="", dist_deg="", status="ok", loc="00",
                response_removed="True", raw_snr="", snr="", late_snr=str(late), align_lag_s="",
                align_cc="", gated="True" if gated else "False", **{"pass": pas})


def mp_row(station, e1, e2, d, pas):
    return dict(station=station, ev1=e1, ev2=e2, cc_direct="", D_early="", D_late=str(d),
                group1="X", group2="X", gated_ok="True", **{"pass": pas})


class TestNoise(unittest.TestCase):
    def test_noise_factor(self):
        self.assertAlmostEqual(s.noise_factor(2.0), 4.0 / 3.0, places=12)
        self.assertTrue(math.isnan(s.noise_factor(1.0)))
        self.assertTrue(math.isnan(s.noise_factor("")))

    def test_noise_only_D(self):
        self.assertAlmostEqual(s.noise_only_D(2.0, 2.0), 0.25, places=12)

    def test_corrected_D_hand_values(self):
        # IU.LCO, multiplet B, hand-computed on 2026-11-29 from wsc39-v2 tables
        self.assertAlmostEqual(s.corrected_D(0.19375, 2.56, 3.79), 0.0920, delta=5e-4)   # 723-757
        self.assertAlmostEqual(s.corrected_D(0.05716, 2.41, 3.79), -0.0743, delta=5e-4)  # 739-757
        self.assertAlmostEqual(s.corrected_D(0.0, 1e9, 1e9), 0.0, places=9)


class TestFrozenRules(unittest.TestCase):
    def test_decide(self):
        self.assertEqual(s.decide([True, True, False, False]), ("S", 2))
        self.assertEqual(s.decide([True, False, False, False, False]), ("N", 1))
        self.assertEqual(s.decide([True, True, False, False, False]), ("inconclusive", 2))
        self.assertEqual(s.decide([True, True]), ("untestable", 2))

    def test_verdict_and_census(self):
        self.assertEqual(s.multiplet_verdict({1: "N", 2: "S"}), "odd")
        self.assertEqual(s.multiplet_verdict({1: "N", 2: "N", 3: "inconclusive"}), "clean")
        self.assertEqual(s.multiplet_verdict({1: "N", 2: "inconclusive"}), "unresolved")
        self.assertEqual(s.multiplet_verdict({1: "untestable"}), "untestable")
        v = {k: "odd" for k in "BDEFGKN"}
        v.update({k: "clean" for k in "AHJLOP"})
        v["C"] = "unresolved"
        head, counts, testable = s.census(v)
        self.assertEqual((head, counts["odd"], testable), ("source problems common", 7, 14))
        v2 = {k: "clean" for k in s.GRADED}
        v2["F"] = v2["N"] = "odd"
        self.assertEqual(s.census(v2)[0], "some source problems")


class TestHeaders(unittest.TestCase):
    def test_exact_headers(self):
        txt = ",".join(s.PAIRS_HEADER) + "\r\nA,712,718,a,b,d1,d2,N,3,0,1,0,True,X Y Z,0.1 0.2 0.3\r\n"
        rows = s.read_csv_text(txt, s.PAIRS_HEADER, "pairs")
        self.assertEqual(rows[0]["stations"], "X Y Z")
        self.assertEqual(rows[0]["q"], "0.1 0.2 0.3")
        with self.assertRaises(ValueError):
            s.read_csv_text("station,event\r\n", s.EVENTS_HEADER, "events")
        self.assertEqual(s.MP_HEADER[5], "D_late")
        self.assertEqual(s.EVENTS_HEADER[9], "late_snr")


class TestScoring(unittest.TestCase):
    def setUp(self):
        # one station: 5 gated reference events (10 pairs, D = 0.01 .. 0.10, late SNR 10)
        self.ev, self.mp = [], []
        refs = ["r%d" % i for i in range(5)]
        for e in refs:
            self.ev.append(ev_row("ST", e, 10.0, True, "ref"))
        k = 0
        for i in range(5):
            for j in range(i + 1, 5):
                k += 1
                self.mp.append(mp_row("ST", refs[i], refs[j], 0.01 * k, "ref"))

    def ref(self):
        ev_idx, d_idx = s.index_events(self.ev), s.index_pair_D(self.mp)
        return s.reference("ST", ev_idx, d_idx)

    def test_reference(self):
        r = self.ref()
        self.assertEqual(len(r["pairs"]), 10)
        self.assertEqual(r["snr_min"], 10.0)
        self.assertEqual(r["snr_median"], 10.0)

    def test_rules(self):
        r = self.ref()
        clean_evs = {"a": (True, 10.0), "c": (True, 10.0)}
        noisy_evs = {"a": (True, 2.0), "c": (True, 2.0)}
        D = {s.key("a", "c"): 0.105}
        for rule in ("graded", "floor", "median", "corrected"):
            sc = s.score(rule, r, clean_evs, D, "a", "c")
            self.assertTrue(sc["hit"], rule)
            self.assertAlmostEqual(sc["q"], 1.0, places=12)
        self.assertTrue(s.score("graded", r, noisy_evs, D, "a", "c")["hit"])
        self.assertIsNone(s.score("floor", r, noisy_evs, D, "a", "c"))
        self.assertIsNone(s.score("median", r, noisy_evs, D, "a", "c"))
        sc = s.score("corrected", r, noisy_evs, D, "a", "c")
        self.assertFalse(sc["hit"])          # D_c = 1 - 0.895 * 4/3 < 0
        self.assertAlmostEqual(sc["q"], 0.0, places=12)
        self.assertIsNone(s.score("graded", r, {"a": (False, 10.0), "c": (True, 10.0)}, D, "a", "c"))

    def test_grade_all_and_reproduction(self):
        ev, mp = [], []
        for st in ("S1", "S2", "S3"):
            for row in self.ev:
                ev.append(dict(row, station=st))
            for row in self.mp:
                mp.append(dict(row, station=st))
            ev.append(ev_row(st, "a", 10.0, True, "B"))
            ev.append(ev_row(st, "c", 10.0 if st != "S3" else 2.0, True, "B"))
            mp.append(mp_row(st, "a", "c", 0.105, "B"))
        pr = dict(multiplet="B", wang_1="1", wang_2="2", id_1="a", id_2="c", date_1="d1",
                  date_2="d2", decision="S", n_stations="3", hits="3", cat_sep_km="",
                  cat_ddepth_km="", graded="True", stations="S1 S2 S3", q="1.0 1.0 1.0")
        refs, res = s.grade_all(ev, mp, [pr])
        self.assertEqual(s.reproduction([pr], res["graded"]), [])
        self.assertEqual(res["floor"][0]["decision"], "untestable")      # S3 dropped -> n = 2
        self.assertEqual(res["corrected"][0]["n_stations"], 3)
        self.assertEqual(res["corrected"][0]["hits"], 2)                 # S3 no longer a hit
        self.assertEqual(res["corrected"][0]["decision"], "S")
        bad = s.reproduction([dict(pr, decision="N")], res["graded"])
        self.assertEqual(len(bad), 1)
        summ = s.summarise_rule(res["graded"])
        self.assertEqual(summ["odd"], ["B"])
        rows = s.station_noise(refs)
        self.assertEqual(len(rows), 3)
        self.assertAlmostEqual(rows[0]["median_D_noise_only"], s.noise_only_D(10.0, 10.0), places=12)

    def test_spearman(self):
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0, places=12)
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0, places=12)
        self.assertTrue(math.isnan(s.spearman([1, 2], [1, 2])))

    def test_clean_json(self):
        self.assertEqual(s.clean({"x": float("nan"), "y": [1.23456789]}), {"x": None, "y": [1.234568]})


if __name__ == "__main__":
    unittest.main()
