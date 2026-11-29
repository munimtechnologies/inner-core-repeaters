# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name.
"""Stdlib unit tests for sb43.py (no network, no numpy/obspy)."""

import unittest

import sb43


def ev(i, t):
    return ("e%03d" % i, t, -58.75, -25.3, 30.0, 4.8)


class TestTimes(unittest.TestCase):
    def test_epoch_z_and_fraction(self):
        self.assertAlmostEqual(sb43.epoch("2005-06-10T13:08:12.920Z") -
                               sb43.epoch("2005-06-10T13:08:12"), 0.92, places=6)

    def test_parse_comcat(self):
        text = ("time,latitude,longitude,depth,mag,magType,nst,gap,dmin,rms,net,id\n"
                "2010-01-02T00:00:00.000Z,-58.7,-25.2,35,4.9,mb,,,,,us,b\n"
                "2010-01-01T00:00:00.000Z,-58.8,-25.3,30,5.0,mb,,,,,us,a\n"
                "bad,row\n")
        out = sb43.parse_comcat_csv(text)
        self.assertEqual([e[0] for e in out], ["a", "b"])
        self.assertEqual(out[0][1], "2010-01-01T00:00:00.000")
        self.assertEqual(out[1][5], 4.9)


class TestExclusion(unittest.TestCase):
    def test_ids_and_two_day_window(self):
        events = [ev(1, "2020-01-01T00:00:00"), ev(2, "2020-01-02T23:00:00"),
                  ev(3, "2020-01-03T00:00:00"), ev(4, "2020-01-03T00:00:01"),
                  ev(5, "2019-12-29T23:59:59")]
        kept, dropped = sb43.apply_exclusions(events, [("e001", "2020-01-01T00:00:00")])
        self.assertEqual([e[0] for e in kept], ["e004", "e005"])
        self.assertEqual(len(dropped), 3)
        self.assertEqual(dropped[0]["why"], "excluded event")

    def test_frozen_lists(self):
        self.assertEqual(len(sb43.F16), 16)
        self.assertEqual(len(set(e[0] for e in sb43.F16)), 16)
        self.assertEqual(len(sb43.OLD8), 8)
        self.assertFalse(set(sb43.OLD8) & set(e[0] for e in sb43.F16))


class TestPairs(unittest.TestCase):
    def test_window_bounds(self):
        events = [ev(1, "2020-01-01T00:00:00"), ev(2, "2020-01-02T00:00:00"),
                  ev(3, "2020-01-02T00:00:01"), ev(4, "2020-12-30T00:00:00"),
                  ev(5, "2020-12-31T00:00:00")]
        pairs, n = sb43.select_pairs(events)
        got = [(p["a"], p["b"]) for p in pairs]
        self.assertNotIn(("e001", "e002"), got)   # exactly 1 day: not more than 1 day
        self.assertIn(("e001", "e003"), got)
        self.assertIn(("e001", "e004"), got)      # 364 days (2020 is a leap year)
        self.assertNotIn(("e001", "e005"), got)   # exactly 365 days: not less than 365
        self.assertEqual(n, len(pairs))

    def test_order_ties_and_cap(self):
        events = [ev(1, "2020-01-01T00:00:00"), ev(2, "2020-01-03T00:00:00"),
                  ev(3, "2020-01-05T00:00:00"), ev(4, "2020-01-06T00:00:00")]
        pairs, n = sb43.select_pairs(events, cap=3)
        self.assertEqual(n, 5)  # (3,4) is exactly 1 day: excluded
        self.assertEqual([(p["a"], p["b"]) for p in pairs],
                         [("e001", "e002"), ("e002", "e003"), ("e002", "e004")])
        self.assertEqual(pairs[0]["sep_days"], 2.0)

    def test_cap_400(self):
        events = [ev(i, "2020-01-01T00:00:00") for i in range(0)]
        base = sb43.epoch("2020-01-01T00:00:00")
        import datetime
        for i in range(60):
            t = datetime.datetime.utcfromtimestamp(base + i * 2.5 * 86400).strftime(
                "%Y-%m-%dT%H:%M:%S")
            events.append(ev(i, t))
        pairs, n = sb43.select_pairs(events)
        self.assertGreater(n, 400)
        self.assertEqual(len(pairs), 400)
        seps = [p["sep_days"] for p in pairs]
        self.assertEqual(seps, sorted(seps))


class TestSource(unittest.TestCase):
    def test_decide(self):
        self.assertEqual(sb43.decide([True, True]), ("untestable", 2))
        self.assertEqual(sb43.decide([True, True, False, False]), ("S", 2))
        self.assertEqual(sb43.decide([True, False, False, False, False]), ("N", 1))
        self.assertEqual(sb43.decide([True, True, False, False, False]), ("inconclusive", 2))

    def test_station_score(self):
        ref = sb43.OLD8
        D, gated = {}, {e: True for e in ref}
        vals = iter([0.01 * k for k in range(1, 29)])
        for i in range(8):
            for j in range(i + 1, 8):
                D[sb43.key(ref[i], ref[j])] = next(vals)
        gated.update(x=True, y=True)
        D[sb43.key("x", "y")] = 0.275
        sc = sb43.station_pair_score(D, gated, ref, "x", "y")
        self.assertTrue(sc["counted"])
        self.assertAlmostEqual(sc["q"], 27 / 28.0)
        self.assertTrue(sc["hit"])
        gated["y"] = False
        self.assertFalse(sb43.station_pair_score(D, gated, ref, "x", "y")["counted"])

    def test_strict_class(self):
        def sc(q):
            return dict(counted=True, q=q, hit=q >= 0.93)
        scores = {"s%d" % i: {("a", "b"): sc(q)} for i, q in enumerate([0.1, 0.2, 0.3, 0.4])}
        d = sb43.source_decisions(scores, [("a", "b")])[("a", "b")]
        self.assertEqual(d["decision"], "N")
        self.assertTrue(d["strict"])
        self.assertAlmostEqual(d["median_q"], 0.25)
        scores["s3"][("a", "b")] = sc(0.6)
        self.assertFalse(sb43.source_decisions(scores, [("a", "b")])[("a", "b")]["strict"])
        three = {k: v for k, v in list(scores.items())[:3]}
        d3 = sb43.source_decisions(three, [("a", "b")])[("a", "b")]
        self.assertEqual(d3["decision"], "N")
        self.assertFalse(d3["strict"])


class TestGrades(unittest.TestCase):
    def test_thresholds(self):
        g = sb43.grade_share
        self.assertEqual(g(["changed"] * 7, 8)["grade"], "untestable")
        self.assertEqual(g(["changed"] * 4 + ["same"] * 4, 8)["grade"], "source-dominated")
        self.assertEqual(g(["changed"] * 2 + ["same"] * 8, 8)["grade"], "source rule adequate")
        self.assertEqual(g(["changed"] * 3 + ["same"] * 7, 8)["grade"], "intermediate")
        self.assertEqual(g(["changed"] * 5 + ["nd", "not measured"] * 5, 5)["n_measured"], 5)
        self.assertEqual(g(["same"] * 5, 5)["grade"], "source rule adequate")

    def test_spearman(self):
        self.assertAlmostEqual(sb43.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(sb43.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertIsNone(sb43.spearman([1, 2], [1, 2]))
        self.assertEqual(sb43.ranks([3, 1, 3, 2]), [3.5, 1.0, 3.5, 2.0])
        rho, p = sb43.perm_p(list(range(20)), list(range(20)))
        self.assertAlmostEqual(rho, 1.0)
        self.assertLess(p, 0.01)
        rho2, p2 = sb43.perm_p(list(range(20)), list(range(20)))
        self.assertEqual(p, p2)  # seeded

    def test_grade_all(self):
        W = "D_c310"
        pairs, core, src = [], {}, {}
        for i in range(10):
            a, b = "a%d" % i, "b%d" % i
            pairs.append(dict(a=a, b=b, date_a="2020-01-01", date_b="2020-02-01",
                              sep_days=float(i + 2)))
            k = sb43.key(a, b)
            core[("YKA", k)] = {"label_" + W: "changed" if i < 6 else "same", W: 0.1 * (i + 1)}
            core[("ILAR", k)] = {"label_" + W: "nd", W: None}
            src[k] = dict(decision="N" if i < 9 else "S", strict=i < 5, median_q=0.05 * i)
        g = sb43.grade_all(pairs, core, src, W)
        self.assertEqual(g["primary_R_N_YKA"]["n_measured"], 9)
        self.assertEqual(g["primary_R_N_YKA"]["grade"], "source-dominated")
        self.assertEqual(g["R_strict_YKA"]["grade"], "source-dominated")
        self.assertEqual(g["R_N_ILAR"]["grade"], "untestable")
        self.assertEqual(g["R_all_YKA"]["n_measured"], 10)
        self.assertEqual(g["spearman_D_vs_median_q_YKA"]["n"], 10)
        self.assertAlmostEqual(g["spearman_D_vs_separation_YKA"]["rho"], 1.0)
        self.assertEqual(g["source_counts"]["N"], 9)


if __name__ == "__main__":
    unittest.main()
