# test_kzsim.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
# Offline tests: no network (fake fetch), temporary folders only.
import json
import os
import shutil
import tempfile
import unittest

import arcpilot as ap
import arcsim as asim
import kzpilot as kz
import kzsim as ks


def arr(head, f_pos=None, f_neg=None):
    return {"general": {"headline": head, "f_pos": f_pos, "f_neg": f_neg}, "m0324": {"grade": "untestable"}}


def four(**kw):
    out = {a: arr("untestable") for a in ("MKAR", "BVAR", "KKAR", "ABKAR")}
    out.update(kw)
    return out


class Base(unittest.TestCase):
    def setUp(self):
        self.saved = (ap.FDSN, ap.ARRAYS, ap.fetch, kz._ORIG_FETCH, asim.CHANGE_DATES, asim.PLAN_URL)
        self.seen = []
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        ap.FDSN, ap.ARRAYS, ap.fetch, kz._ORIG_FETCH, asim.CHANGE_DATES, asim.PLAN_URL = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fake(self, body, code):
        def f(url, timeout=90, tries=3):
            self.seen.append(url)
            return body, code
        return f


class TestPins(Base):
    def test_versions(self):
        self.assertEqual(ap.VERSION, "0.1.0")
        self.assertEqual(asim.VERSION, "0.1.0")
        self.assertEqual(kz.VERSION, "0.1.0")
        self.assertEqual(kz.PIN, ks.PINS["arcpilot"])

    def test_prereg41_rules_unchanged(self):
        self.assertEqual((asim.TURN, asim.RATIO), (2008.5, 2.5))
        self.assertEqual(asim.LATE_WIN, (3.0, 10.0))
        self.assertEqual((asim.MIN_PAIRS, asim.MIN_MULTS, asim.F_SIG, asim.N_BOOT), (20, 4, 0.95, 2000))

    def test_change_dates_cover_arrays(self):
        self.assertEqual(set(ks.CHANGE_DATES), set(kz.ARRAYS))
        self.assertTrue(all(v == () for v in ks.CHANGE_DATES.values()))


class TestRouting(Base):
    def test_install(self):
        kz._ORIG_FETCH = self.fake(b"", 404)
        ks.install()
        self.assertEqual(ap.FDSN, "https://service.earthscope.org/fdsnws")
        self.assertEqual(set(ap.ARRAYS), {"MKAR", "BVAR", "KKAR", "ABKAR"})
        self.assertEqual(asim.PLAN_URL, ks.PLAN_URL)
        self.assertIn("prereg42", asim.PLAN_URL)
        self.assertEqual(asim.CHANGE_DATES["MKAR"], ())
        self.assertFalse(asim.straddles(2003.2, 2022.2, []))

    def test_cached_fetch_still_routes_to_kz(self):
        kz._ORIG_FETCH = self.fake(b"abc", 200)
        ks.install()
        f = asim.make_cached_fetch(ap.fetch, os.path.join(self.tmp, "cache"))
        url = "%s/dataselect/1/query?network=NO&station=%s&channel=%%3FHZ&starttime=x&endtime=y&nodata=404" % (
            ap.FDSN, ap.ARRAYS["BVAR"]["pattern"])
        self.assertEqual(f(url), (b"abc", 200))
        self.assertIn("network=KZ&station=BVA1,BVA2,", self.seen[0])
        self.assertEqual(f(url), (b"abc", 200))      # second call served from the cache
        self.assertEqual(len(self.seen), 1)


class TestPathVerdict(Base):
    def test_untestable(self):
        self.assertEqual(ks.path_verdict(four())["verdict"], "untestable")

    def test_one_strong_array(self):
        v = ks.path_verdict(four(MKAR=arr("backtracking", 0.99, 0.01)))
        self.assertEqual(v["verdict"], "backtracking")
        self.assertEqual(v["strong_backtracking"], ["MKAR"])

    def test_one_weak_array_is_unresolved(self):
        self.assertEqual(ks.path_verdict(four(MKAR=arr("backtracking", 0.96, 0.04)))["verdict"], "unresolved")

    def test_two_weak_arrays(self):
        v = ks.path_verdict(four(MKAR=arr("backtracking", 0.96, 0.04), BVAR=arr("backtracking", 0.955, 0.045)))
        self.assertEqual(v["verdict"], "backtracking")

    def test_conflict(self):
        v = ks.path_verdict(four(MKAR=arr("backtracking", 0.999, 0.0), KKAR=arr("monotone", 0.0, 0.999)))
        self.assertEqual(v["verdict"], "conflicting")

    def test_monotone_strong(self):
        self.assertEqual(ks.path_verdict(four(BVAR=arr("monotone", 0.005, 0.995)))["verdict"], "monotone")

    def test_flat_and_unresolved(self):
        self.assertEqual(ks.path_verdict(four(MKAR=arr("flat", 0.6, 0.4)))["verdict"], "flat")
        self.assertEqual(ks.path_verdict(four(MKAR=arr("flat"), BVAR=arr("unresolved")))["verdict"], "unresolved")

    def test_missing_f_is_not_strong(self):
        self.assertEqual(ks.path_verdict(four(MKAR=arr("backtracking", None, None)))["verdict"], "unresolved")


class TestTiming(Base):
    def test_report(self):
        def row(t1, t2, lag, cc, d="0.2", w="True", a="MKAR"):
            return {"array": a, "t1": str(t1), "t2": str(t2), "lag_s": str(lag), "cc_align": str(cc), "D": d,
                    "in_wang": w}
        rows = [row(2003.0, 2004.0, 0.1, 0.9), row(2003.0, 2008.0, -0.5, 0.8), row(2003.0, 2013.0, 1.5, 0.7),
                row(2003.0, 2020.0, 9.0, 0.1, w="False"), row(2003.0, 2021.0, 9.0, 0.1, d=""),
                row(2003.0, 2004.0, 0.0, 0.5, a="BVAR")]
        t = ks.timing_report(rows)
        m = t["MKAR"]
        self.assertEqual(m["n_pairs"], 3)
        self.assertAlmostEqual(m["median_abs_lag_s"], 0.5)
        self.assertAlmostEqual(m["share_abs_lag_over_1s"], 1.0 / 3.0)
        self.assertAlmostEqual(m["rho_lag_vs_dt"], 0.5)
        self.assertAlmostEqual(m["rho_ccalign_vs_absdt"], -1.0)
        self.assertEqual(t["BVAR"]["n_pairs"], 1)
        self.assertTrue(t["BVAR"]["rho_lag_vs_dt"] != t["BVAR"]["rho_lag_vs_dt"])  # NaN with < 3 pairs


class TestFinish(Base):
    def write(self, arrays):
        with open(os.path.join(self.tmp, "arcsim_summary.json"), "w") as f:
            json.dump({"version": "0.1.0", "arrays": arrays}, f)
        for stem in ("pairs.csv", "events.csv"):
            with open(os.path.join(self.tmp, "arcsim_" + stem), "w") as f:
                f.write("h\n")

    def test_not_public_withholds_grades(self):
        self.write(four(MKAR=arr("backtracking", 0.99, 0.01)))
        s = ks.finish(self.tmp, False, "t0")
        self.assertEqual(s["arrays"]["MKAR"]["general"]["headline"], ks.NOT_PUBLIC)
        self.assertEqual(s["arrays"]["MKAR"]["m0324"]["grade"], ks.NOT_PUBLIC)
        self.assertEqual(s["kzsim"]["path"]["verdict"], ks.NOT_PUBLIC)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["kzsim_events.csv", "kzsim_pairs.csv", "kzsim_summary.json"])

    def test_public_grades_path(self):
        self.write(four(MKAR=arr("backtracking", 0.99, 0.01)))
        s = ks.finish(self.tmp, True, "t0")
        self.assertEqual(s["kzsim"]["path"]["verdict"], "backtracking")
        self.assertTrue(s["kzsim"]["plan_public"])
        with open(os.path.join(self.tmp, "kzsim_summary.json")) as f:
            self.assertEqual(json.load(f)["kzsim"]["version"], "0.1.0")


if __name__ == "__main__":
    unittest.main()
