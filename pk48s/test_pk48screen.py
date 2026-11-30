# test_pk48screen.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
# Offline tests. Needs the pinned arcpilot.py / arcsim.py / kzpilot.py next to it (fetch_pinned.py) and numpy.
import math
import os
import tempfile
import unittest

import numpy as np

import arcsim as asim
import pk48screen as s


def series(seed, n=None):
    n = n or len(asim.grid_times())
    rng = np.random.default_rng(seed)
    return rng.standard_normal(n).astype(np.float32)


class Helpers(unittest.TestCase):
    def test_haversine_and_centroid(self):
        self.assertAlmostEqual(s.haversine_km(0, 0, 0, 1), 111.195, places=2)
        lat, lon = s.centroid([(-58.0, -25.0), (-58.0, -25.0)])
        self.assertAlmostEqual(lat, -58.0, places=6)
        self.assertAlmostEqual(lon, -25.0, places=6)

    def test_nearest_rank_and_median(self):
        v = [float(i) for i in range(1, 101)]
        self.assertEqual(s.nearest_rank(v, 0.95), 95.0)
        self.assertEqual(s.nearest_rank([1.0, float("nan"), 3.0], 0.95), 3.0)
        self.assertTrue(math.isnan(s.nearest_rank([], 0.95)))
        self.assertEqual(s.median([3.0, 1.0, 2.0]), 2.0)
        self.assertEqual(s.median([1.0, 2.0]), 1.5)

    def test_auc(self):
        self.assertEqual(s.auc([0.9, 0.95], [0.1, 0.2]), 1.0)
        self.assertEqual(s.auc([0.5], [0.5]), 0.5)

    def test_families_near(self):
        cents = {"A": (-59.05, -25.69), "P": (-55.97, -27.04)}
        self.assertEqual(s.families_near(-59.0, -25.7, cents), ["A"])
        self.assertEqual(s.families_near(-57.5, -26.0, cents), [])

    def test_family_centroids_skip_excluded(self):
        evs = [{"wang_no": "1", "lat": -58.0, "lon": -25.0}, {"wang_no": "2", "lat": -58.0, "lon": -25.0},
               {"wang_no": "3", "lat": -56.0, "lon": -27.0}]
        c = s.family_centroids(evs, {"A": ["1", "2"], "I": ["3"]}, ("I",))
        self.assertEqual(sorted(c), ["A"])


class BlindPair(unittest.TestCase):
    def test_identical_and_shifted(self):
        A = {k: series(i) for i, k in enumerate(("e1", "e2", "e3"))}
        m = s.blind_pair(A, A)
        self.assertEqual(m["n_common"], 3)
        self.assertAlmostEqual(m["cc_align"], 1.0, places=5)
        self.assertEqual(m["lag_s"], 0.0)
        B = {k: np.roll(v, 20) for k, v in A.items()}  # 0.5 s later
        m2 = s.blind_pair(A, B)
        self.assertAlmostEqual(m2["lag_s"], 0.5, places=6)
        self.assertGreater(m2["cc_align"], 0.99)

    def test_too_few_common(self):
        A = {"e1": series(1), "e2": series(2)}
        self.assertIsNone(s.blind_pair(A, A))

    def test_never_evaluates_coda(self):
        seen = []
        orig = asim.cc_at

        def spy(a, b, win, lag):
            seen.append(tuple(win))
            return orig(a, b, win, lag)
        asim.cc_at = spy
        try:
            A = {k: series(i) for i, k in enumerate(("e1", "e2", "e3"))}
            s.blind_pair(A, {k: series(i + 10) for i, k in enumerate(("e1", "e2", "e3"))})
        finally:
            asim.cc_at = orig
        self.assertTrue(seen)
        self.assertEqual(set(seen), {tuple(asim.ALIGN_WIN)})
        self.assertNotIn(tuple(asim.LATE_WIN), seen)


class Rules(unittest.TestCase):
    def test_index_and_stat(self):
        pairs = [{"array": "MKAR", "x": "c", "other": "1", "fam_other": "A", "cc_align": 0.9},
                 {"array": "MKAR", "x": "c", "other": "2", "fam_other": "A", "cc_align": 0.7},
                 {"array": "MKAR", "x": "c", "other": "3", "fam_other": "A", "cc_align": float("nan")},
                 {"array": "MKAR", "x": "c", "other": "c", "fam_other": "A", "cc_align": 1.0}]
        idx = s.build_index(pairs)
        m, n = s.event_family_stat(idx, "c", "A", "MKAR")
        self.assertEqual(n, 2)
        self.assertAlmostEqual(m, 0.8)
        self.assertEqual(s.event_family_stat(idx, "c", "B", "MKAR")[1], 0)

    def test_membership(self):
        thr = {"MKAR": 0.8, "KKAR": 0.8, "ABKAR": 0.8}
        st = {"MKAR": (0.85, 3), "KKAR": (0.81, 2), "ABKAR": (0.5, 3)}
        self.assertEqual(s.membership(st, thr), (True, 2, 3))
        st2 = {"MKAR": (0.85, 3), "KKAR": (float("nan"), 0), "ABKAR": (0.5, 3)}
        self.assertEqual(s.membership(st2, thr), (False, 1, 2))
        thr2 = {"MKAR": float("nan"), "KKAR": 0.8, "ABKAR": 0.8}
        self.assertEqual(s.membership(st, thr2), (False, 1, 2))

    def test_go_decision(self):
        good = {a: {"n_pairs": 25, "n_mults": 5} for a in s.GRADED}
        d = s.go_decision({"false_rate": 0.05, "recovery": 0.7}, good)
        self.assertEqual(d["verdict"], "freeze-prereg-48")
        d2 = s.go_decision({"false_rate": 0.2, "recovery": 0.7}, good)
        self.assertEqual(d2["verdict"], "park-prereg-48")
        few = {"MKAR": {"n_pairs": 25, "n_mults": 5}, "KKAR": {"n_pairs": 10, "n_mults": 5}}
        d3 = s.go_decision({"false_rate": 0.05, "recovery": 0.7}, few)
        self.assertEqual(d3["verdict"], "park-prereg-48")

    def test_read_candidates(self):
        cents = {"A": (-59.05, -25.69)}
        text = ("id,time,lat,lon,depth,mag,magType,status,nearest_family,dist_km,is_known_member\n"
                "n1,2024-07-24T02:43:38.628Z,-59.0,-25.7,35.0,4.8,mb,reviewed,A,5.0,False\n"
                "n2,2024-05-01T00:00:00.000Z,-59.0,-25.7,35.0,4.8,mb,reviewed,A,5.0,False\n"
                "n3,2024-08-01T00:00:00.000Z,-59.0,-25.7,35.0,4.8,mb,reviewed,A,5.0,True\n"
                "n4,2024-08-01T00:00:00.000Z,-56.0,-27.0,35.0,4.8,mb,reviewed,P,5.0,False\n"
                "n5,2024-08-01T00:00:00.000Z,-59.0,-25.7,,4.8,mb,reviewed,A,5.0,False\n")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.csv")
            with open(p, "w", newline="") as f:
                f.write(text)
            out = s.read_candidates(p, cents)
        self.assertEqual([e["wang_no"] for e in out], ["n1"])
        self.assertEqual(out[0]["near"], ["A"])

    def test_cache_ro_fallback(self):
        calls = []

        def orig(url, *a, **k):
            calls.append(url)
            return b"xyz", 200
        with tempfile.TemporaryDirectory() as own, tempfile.TemporaryDirectory() as ro:
            import hashlib
            h = hashlib.sha1(b"http://a.example/1").hexdigest()
            with open(os.path.join(ro, h + ".bin"), "wb") as f:
                f.write(b"cached")
            f_ = s.make_cached_fetch(orig, own, [ro])
            self.assertEqual(f_("http://a.example/1"), (b"cached", 200))
            self.assertEqual(calls, [])
            self.assertEqual(f_("http://a.example/2"), (b"xyz", 200))
            self.assertEqual(len(calls), 1)
            self.assertEqual(os.listdir(ro), [h + ".bin"])


if __name__ == "__main__":
    unittest.main()
