# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
import math
import unittest

import kz45 as k


def pair(mult, t1, t2, d, s1=10.0, s2=10.0, arr="MKAR", e1="a", e2="b", wang=True):
    return {"array": arr, "mult": mult, "ev1": e1, "ev2": e2, "t1": t1, "t2": t2, "D": d,
            "snr1": s1, "snr2": s2, "in_wang": wang}


class TestStats(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(k.clock(2000.0), 2000.0)
        self.assertAlmostEqual(k.clock(2013.5), 2008.5 - 5.0 / 2.5)

    def test_ranks_ties(self):
        self.assertEqual(k.ranks([3.0, 1.0, 3.0, 2.0]), [3.5, 1.0, 3.5, 2.0])

    def test_spearman(self):
        self.assertAlmostEqual(k.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(k.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertTrue(math.isnan(k.spearman([1, 2], [1, 2])))

    def test_partial_identical(self):
        a = [1.0, 2.0, 3.0, 4.0, 5.0]
        z = [2.0, 1.0, 4.0, 3.0, 5.0]
        self.assertAlmostEqual(k.partial_r(a, a, z), 1.0)

    def test_partial_matches_formula(self):
        a = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        b = [2.0, 1.0, 4.0, 3.0, 6.0, 5.0]
        z = [1.0, 3.0, 2.0, 5.0, 4.0, 6.0]
        rab, raz, rbz = k.pearson(a, b), k.pearson(a, z), k.pearson(b, z)
        want = (rab - raz * rbz) / math.sqrt((1 - raz ** 2) * (1 - rbz ** 2))
        self.assertAlmostEqual(k.partial_r(a, b, z), want)

    def test_q_raw_sign(self):
        # D small when the clock gap is small, though calendar gaps are large -> Q > 0
        ps = [pair("A", 2003.0, 2022.0, 0.05), pair("A", 2003.0, 2008.0, 0.40),
              pair("A", 2008.0, 2022.0, 0.30), pair("A", 2003.0, 2004.0, 0.10)]
        q, rc, rt = k.q_raw(ps)
        self.assertGreater(q, 0)
        self.assertAlmostEqual(q, rc - rt)

    def test_q_partial_short(self):
        self.assertTrue(math.isnan(k.q_partial([pair("A", 2000, 2001, 0.1)] * 3)))

    def test_shares(self):
        fp, fn, n = k.shares([1.0, -1.0, 2.0, float("nan")])
        self.assertAlmostEqual(fp, 2 / 3)
        self.assertAlmostEqual(fn, 1 / 3)
        self.assertEqual(n, 3)


class TestBootstrap(unittest.TestCase):
    def ps(self, arr):
        out = []
        for m, base in (("A", 2003.0), ("B", 2004.0), ("C", 2005.0), ("D", 2006.0)):
            for j in range(3):
                out.append(pair(m, base, base + 3 + 5 * j, 0.1 + 0.07 * j + 0.01 * (ord(m) - 65), arr=arr))
        return out

    def test_single_boot_deterministic(self):
        ps = self.ps("MKAR")
        a = k.single_boot(ps, lambda x: k.q_raw(x)[0], 50, 0)
        b = k.single_boot(ps, lambda x: k.q_raw(x)[0], 50, 0)
        self.assertEqual(len(a), 50)
        self.assertEqual([round(v, 12) if math.isfinite(v) else None for v in a],
                         [round(v, 12) if math.isfinite(v) else None for v in b])

    def test_joint_boot_length_and_mean(self):
        by = {"MKAR": self.ps("MKAR"), "KKAR": self.ps("KKAR")}
        out = k.joint_boot(by, ["MKAR", "KKAR"], lambda x: k.q_raw(x)[0], 30, 0)
        self.assertEqual(len(out), 30)
        # identical arrays -> mean equals the single-array value for every draw
        single = k.joint_boot({"MKAR": by["MKAR"]}, ["MKAR"], lambda x: k.q_raw(x)[0], 30, 0)
        for x, y in zip(out, single):
            if math.isfinite(x):
                self.assertAlmostEqual(x, y)

    def test_eligible(self):
        self.assertFalse(k.eligible(self.ps("MKAR")))          # 12 pairs
        many = self.ps("MKAR") + self.ps("MKAR")
        self.assertTrue(k.eligible(many))                       # 24 pairs, 4 multiplets


class TestRules(unittest.TestCase):
    def test_headline(self):
        self.assertEqual(k.headline(1, 0.3, 1.0, 0.0, 0.3, 1.0), "untestable")
        self.assertEqual(k.headline(3, float("nan"), 1.0, 0.0, 0.3, 1.0), "untestable")
        self.assertEqual(k.headline(3, 0.2, 0.96, 0.04, 0.3, 1.0), "survives SNR control")
        self.assertEqual(k.headline(3, -0.2, 0.02, 0.98, 0.3, 1.0), "monotone")
        self.assertEqual(k.headline(3, 0.05, 0.70, 0.30, 0.3, 0.97), "SNR-explained")
        self.assertEqual(k.headline(3, 0.05, 0.70, 0.30, 0.3, 0.90), "unresolved")
        self.assertEqual(k.headline(2, 0.05, float("nan"), float("nan"), 0.1, float("nan")), "unresolved")

    def test_family_label(self):
        self.assertEqual(k.family_label("unresolved", {"A": -1.0}), "not applicable")
        self.assertEqual(k.family_label("survives SNR control", {"A": 0.1, "B": 0.2}), "not one family")
        self.assertEqual(k.family_label("survives SNR control", {"A": -0.1, "B": float("nan")}), "leans on A,B")

    def test_m0324(self):
        dm = {("718", "848"): 0.1, ("718", "854"): 0.2, ("718", "734"): 0.5}
        self.assertEqual(k.grade_m0324(dm, True)[0], "repeats")
        self.assertEqual(k.grade_m0324(dm, False)[0], "untestable")
        dm2 = {("718", "848"): 0.6, ("718", "854"): 0.7, ("718", "742"): 0.5}
        self.assertEqual(k.grade_m0324(dm2, True)[0], "reversed")
        dm3 = {("718", "848"): 0.1, ("718", "854"): 0.7, ("718", "742"): 0.5}
        self.assertEqual(k.grade_m0324(dm3, True)[0], "mixed")


class TestParse(unittest.TestCase):
    CSV = ("array,mult,ev1,ev2,t1,t2,in_wang,D,D_full,D_raw,n_common,lag_s,cc_align,same_channel,"
           "straddles_change,snr1,snr2\n"
           "BVAR,A,718,742,2003.217671,2011.138999,True,,,0.061771,0,,,False,False,5.584,7.964\n"
           "BVAR,A,718,x2024,2003.217671,2024.218897,False,,,0.303743,0,,,False,False,5.584,9.243\n"
           "BVAR,B,723,862,2004.224765,2023.018301,True,,,,0,,,False,False,3.675,2.596\n")

    def test_parse(self):
        gen, allp = k.parse_pairs(self.CSV)
        self.assertEqual(len(gen["BVAR"]), 1)        # x2024 is not in Wang's set; empty D_raw dropped
        self.assertEqual(len(allp["BVAR"]), 2)       # x2024 kept for the M03-24 report
        self.assertAlmostEqual(gen["BVAR"][0]["D"], 0.061771)

    def test_analyse_runs_and_flags_checks(self):
        s = k.analyse(self.CSV, None, True)
        self.assertFalse(s["checks_ok"])            # toy input cannot reproduce kzsim-v1
        self.assertEqual(s["primary"]["headline"], "not graded: checks failed")


if __name__ == "__main__":
    unittest.main()
