# test_kzpilot.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
# Offline tests: no network, no ObsPy model (fake travel times and fake traces).
import types
import unittest

import numpy as np

import arcpilot as ap
import kzpilot as kz


class FakeTime:
    def __init__(self, ts):
        self.timestamp = ts


class FakeTrace:
    def __init__(self, sta, ch, data, fs, t0):
        self.stats = types.SimpleNamespace(station=sta, channel=ch, sampling_rate=fs, npts=len(data),
                                           starttime=FakeTime(t0))
        self.data = data


class FakeStream(list):
    def merge(self, **kw):
        return self


class FakeArrival:
    def __init__(self, name, t, p):
        self.name, self.time, self.ray_param_sec_degree = name, t, p


class FakeModel:
    def get_travel_times(self, source_depth_in_km, distance_in_degree, phase_list):
        return [FakeArrival("PKIKP", 1180.0, 1.9), FakeArrival("PKiKP", 1181.5, 1.6)]


EV848 = {"wang_no": "848", "comcat_id": "us7000am0e", "time": "2020-07-11T18:58:06.501",
         "lat": -59.0899, "lon": -25.7164, "depth": 57.13, "mag": 5.3}
EV848["epoch"] = ap.parse_time(EV848["time"])
EV718 = {"wang_no": "718", "comcat_id": "usp000bt5x", "time": "2003-03-21T10:47:47.620",
         "lat": -59.071, "lon": -25.47, "depth": 33.0, "mag": 4.8}
EV718["epoch"] = ap.parse_time(EV718["time"])


class Base(unittest.TestCase):
    def setUp(self):
        self.saved = (ap.FDSN, ap.ARRAYS, ap.fetch, kz._ORIG_FETCH)
        self.seen = []

    def tearDown(self):
        ap.FDSN, ap.ARRAYS, ap.fetch, kz._ORIG_FETCH = self.saved

    def fake_fetch(self, body, code):
        def f(url, timeout=90, tries=3):
            self.seen.append(url)
            return body, code
        return f


class TestConfig(Base):
    def test_arrays(self):
        self.assertEqual(set(kz.ARRAYS), {"MKAR", "BVAR", "KKAR", "ABKAR"})
        self.assertEqual(kz.ARRAYS["MKAR"]["pattern"].split(","), ["MK0%d" % i for i in range(1, 10)])
        self.assertEqual(kz.ARRAYS["BVAR"]["pattern"].split(",")[-1], "BVA9")
        for spec in kz.ARRAYS.values():
            names = spec["pattern"].split(",")
            self.assertEqual(len(names), 9)
            self.assertEqual(len(set(names)), 9)
            self.assertEqual(spec["ref"], "")
        self.assertEqual(set(kz.OPEN_FROM), set(kz.ARRAYS))

    def test_pinned_code(self):
        self.assertEqual(ap.VERSION, "0.1.0")
        self.assertEqual(ap.DETECT_SNR, 2.0)
        self.assertEqual(ap.MIN_ELEMENTS, 3)


class TestRouting(Base):
    def test_url_rewrite(self):
        u = kz.kz_url("https://x/fdsnws/dataselect/1/query?network=NO&station=MK01&channel=%3FHZ")
        self.assertIn("network=KZ&station=MK01", u)
        self.assertNotIn("network=NO", u)

    def test_install_routes_fetch(self):
        kz._ORIG_FETCH = self.fake_fetch(b"", 404)
        kz.install()
        self.assertEqual(ap.FDSN, "https://service.earthscope.org/fdsnws")
        self.assertEqual(set(ap.ARRAYS), set(kz.ARRAYS))
        body, code = ap.fetch("https://h/station/1/query?network=NO&station=AB01&level=station")
        self.assertEqual((body, code), (b"", 404))
        self.assertIn("network=KZ&station=AB01", self.seen[0])


class TestGeometry(Base):
    def test_distances(self):
        d, _ = ap.gc_dist_az(46.7937, 82.2904, EV848["lat"], EV848["lon"])
        self.assertTrue(136.0 < d < 139.0, d)
        d, _ = ap.gc_dist_az(43.1034, 70.5115, EV848["lat"], EV848["lon"])
        self.assertTrue(127.0 < d < 130.0, d)

    def test_midpoint(self):
        la, lo = kz.midpoint(0.0, 0.0, 0.0, 90.0)
        self.assertAlmostEqual(la, 0.0, places=6)
        self.assertAlmostEqual(lo, 45.0, places=6)
        la, lo = kz.midpoint(EV848["lat"], EV848["lon"], 46.7937, 82.2904)
        self.assertTrue(-11.0 < la < -9.0, la)
        self.assertTrue(38.0 < lo < 41.0, lo)

    def test_geometry_block(self):
        g = kz.geometry({"MKAR": {"MK01": (46.7937, 82.2904)}, "BVAR": {}}, [EV848, EV718])
        self.assertEqual(g["MKAR"]["n_elements_metadata"], 1)
        self.assertTrue(136.0 < g["MKAR"]["dist_deg_from_718"] < 139.0)
        self.assertTrue(-11.0 < g["MKAR"]["path_midpoint_lat"] < -9.0)
        self.assertEqual(g["BVAR"], {"n_elements_metadata": 0})


class TestEndToEnd(Base):
    def test_process_detects_synthetic_arrival(self):
        kz._ORIG_FETCH = self.fake_fetch(b"mseed", 200)
        kz.install()
        lat0, lon0 = 46.7937, 82.2904
        coords = {"MK01": (lat0, lon0), "MK02": (lat0 + 0.01, lon0), "MK03": (lat0, lon0 + 0.015)}
        fs = 40.0
        t_arr = EV848["epoch"] + 1180.0
        n = int(130 * fs)
        t = -90.0 + np.arange(n) / fs
        burst = np.where((t >= 0.0) & (t <= 6.0), 5.0 * np.sin(2 * np.pi * 2.0 * t), 0.0)
        rng = np.random.default_rng(1)
        traces = FakeStream(FakeTrace(s, "SHZ", rng.normal(0.0, 1.0, n) + burst, fs, t_arr - 90.0)
                            for s in sorted(coords))
        row = ap.process(EV848, "MKAR", coords, FakeModel(), lambda b: traces)
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["n_elements"], 3)
        self.assertGreaterEqual(row["snr_rms_1_3"], 2.0)
        self.assertTrue(ap.is_detected(row))
        self.assertTrue(self.seen[0].startswith(
            "https://service.earthscope.org/fdsnws/dataselect/1/query?network=KZ&station=MK01,MK02,"), self.seen[0])
        self.assertIn("channel=%3FHZ", self.seen[0])

    def test_noise_only_not_detected(self):
        kz._ORIG_FETCH = self.fake_fetch(b"mseed", 200)
        kz.install()
        coords = {"KK01": (43.10, 70.51), "KK02": (43.11, 70.51), "KK03": (43.10, 70.52)}
        fs = 40.0
        t_arr = EV848["epoch"] + 1180.0
        n = int(130 * fs)
        rng = np.random.default_rng(7)
        traces = FakeStream(FakeTrace(s, "SHZ", rng.normal(0.0, 1.0, n), fs, t_arr - 90.0) for s in sorted(coords))
        row = ap.process(EV848, "KKAR", coords, FakeModel(), lambda b: traces)
        self.assertEqual(row["status"], "ok")
        self.assertLess(row["snr_rms_1_3"], 2.0)
        self.assertIn("network=KZ&station=KK01,", self.seen[0])

    def test_nodata(self):
        kz._ORIG_FETCH = self.fake_fetch(b"", 404)
        kz.install()
        row = ap.process(EV718, "ABKAR", {"AB01": (49.26, 59.94)}, FakeModel(), lambda b: FakeStream())
        self.assertEqual(row["status"], "nodata_404")


class TestDecision(Base):
    def test_summary_and_close(self):
        kz.install()
        rows = [{"wang_no": "848", "comcat_id": "x", "time": EV848["time"], "mag": 5.3, "array": a,
                 "status": "nodata_404", "n_elements": 0} for a in kz.ARRAYS]
        s = ap.summarize(rows, [EV848])
        self.assertEqual(set(s["arrays"]), set(kz.ARRAYS))
        d = kz.decide(s, rows)
        self.assertEqual(d["verdict"], "close-central-asia-line")
        self.assertEqual(d["per_array"]["MKAR"]["events_after_open"], 1)
        self.assertEqual(d["per_array"]["MKAR"]["detected_after_open"], 0)

    def test_open_date_filter_and_go(self):
        summ = {"arrays": {a: {"feasibility": {"m0324_replication_feasible": False, "disputed_pair_usable": False,
                                               "general_test_feasible": a == "MKAR"}} for a in kz.ARRAYS}}
        rows = [{"wang_no": "718", "time": EV718["time"], "array": "ABKAR", "status": "nodata_404"},
                {"wang_no": "848", "time": EV848["time"], "array": "ABKAR", "status": "ok", "snr_rms_1_3": "2.5"}]
        d = kz.decide(summ, rows)
        self.assertEqual(d["verdict"], "freeze-similarity-plan")
        self.assertEqual(d["arrays_for_similarity_plan"], ["MKAR"])
        self.assertEqual(d["per_array"]["ABKAR"]["events_after_open"], 1)  # 2003-03-21 is before 2003-12-28
        self.assertEqual(d["per_array"]["ABKAR"]["detected_after_open"], 1)


if __name__ == "__main__":
    unittest.main()
