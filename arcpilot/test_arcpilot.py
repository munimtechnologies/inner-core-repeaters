# arcpilot tests -- Apache-2.0 -- MV2, Munim, Inc. Made with AI agents working in MV2's name.
import math
import os
import unittest

import numpy as np

import arcpilot as ap

HERE = os.path.dirname(os.path.abspath(__file__))


class Stats:
    def __init__(self, station, channel, npts):
        self.station, self.channel, self.npts = station, channel, npts


class FakeTrace:
    def __init__(self, station, channel, data):
        self.stats = Stats(station, channel, len(data))
        self.data = data


class TestGeometry(unittest.TestCase):
    def test_simple_cases(self):
        d, az = ap.gc_dist_az(0, 0, 0, 90)
        self.assertAlmostEqual(d, 90, places=6)
        self.assertAlmostEqual(az, 90, places=6)
        d, az = ap.gc_dist_az(0, 0, 90, 0)
        self.assertAlmostEqual(d, 90, places=6)
        self.assertAlmostEqual(az, 0, places=6)
        d, az = ap.gc_dist_az(0, 0, 0, -90)
        self.assertAlmostEqual(az, 270, places=6)

    def test_arctic_distances(self):
        # M03-24 centroid to SPA0 ~139.6 deg, to ARA0 ~133.7 deg (hand computed)
        d_sp, baz_sp = ap.gc_dist_az(78.177711, 16.36998, -59.08, -25.72)
        d_ar, baz_ar = ap.gc_dist_az(69.534859, 25.505779, -59.08, -25.72)
        self.assertTrue(138.5 < d_sp < 140.5, d_sp)
        self.assertTrue(132.5 < d_ar < 135.0, d_ar)
        # the source lies roughly south (back-azimuth between 180 and 260 deg)
        self.assertTrue(180 < baz_sp < 260, baz_sp)
        self.assertTrue(180 < baz_ar < 260, baz_ar)

    def test_offsets(self):
        e, n = ap.offsets_km(60.0, 10.0, 60.0 + 1 / 111.195, 10.0)
        self.assertAlmostEqual(n, 1.0, delta=0.01)
        self.assertAlmostEqual(e, 0.0, places=9)
        e, n = ap.offsets_km(60.0, 10.0, 60.0, 10.0 + 2 / 111.195)
        self.assertAlmostEqual(e, 1.0, delta=0.01)  # cos(60) = 0.5

    def test_delay_sign(self):
        # element 1 km toward the source arrives earlier (negative delay)
        self.assertAlmostEqual(float(ap.plane_wave_delays([0.0], [1.0], 0.0, 0.1)[0]), -0.1)
        self.assertAlmostEqual(float(ap.plane_wave_delays([1.0], [0.0], 90.0, 0.1)[0]), -0.1)
        self.assertAlmostEqual(float(ap.plane_wave_delays([0.0], [1.0], 180.0, 0.1)[0]), 0.1)


class TestSignal(unittest.TestCase):
    def test_beam_aligns(self):
        tt = np.arange(-10, 10, 0.025)
        taus = [0.3, -0.3, 0.0]
        xs = [np.exp(-((tt - tau) / 0.2) ** 2) for tau in taus]
        tgrid = np.arange(-5, 5, 0.025)
        b = ap.beam(xs, [tt] * 3, taus, tgrid)
        self.assertGreater(b.max(), 0.99)
        self.assertLess(abs(tgrid[int(np.argmax(b))]), 0.03)
        wrong = ap.beam(xs, [tt] * 3, [-t for t in taus], tgrid)
        self.assertLess(wrong.max(), 0.5)

    def test_snr(self):
        t = np.arange(-70, 20, 0.025)
        x = np.sin(2 * math.pi * 2.0 * t)
        sig = (t >= -2) & (t <= 8)
        x[sig] *= 4.0
        r, pk = ap.snr(x, t)
        self.assertAlmostEqual(r, 4.0, delta=0.1)
        self.assertAlmostEqual(pk, 4.0 * math.sqrt(2), delta=0.1)

    def test_snr_zero_noise(self):
        t = np.arange(-70, 20, 0.025)
        r, pk = ap.snr(np.zeros_like(t), t)
        self.assertTrue(math.isnan(r) and math.isnan(pk))

    def test_bandpass(self):
        fs = 40.0
        t = np.arange(0, 60, 1 / fs)
        mid = (t > 15) & (t < 45)
        y = ap.bandpass(np.sin(2 * math.pi * 2.0 * t), fs, (1.0, 3.0))
        self.assertGreater(ap.rms(y[mid]) / (1 / math.sqrt(2)), 0.9)
        y = ap.bandpass(np.sin(2 * math.pi * 0.1 * t), fs, (1.0, 3.0))
        self.assertLess(ap.rms(y[mid]), 0.05)


class TestParsing(unittest.TestCase):
    def test_station_text(self):
        txt = ("#Network | Station | Latitude | Longitude | Elevation | SiteName | StartTime | EndTime\n"
               "NO|SPA0|78.177711|16.36998|323.0|SPA0|1992-11-06T00:00:00|\n"
               "NO|SPB4|78.178909|16.34819|340.0|SPB4|1992-11-06T00:00:00|\n")
        c = ap.parse_station_text(txt)
        self.assertEqual(sorted(c), ["SPA0", "SPB4"])
        self.assertAlmostEqual(c["SPB4"][1], 16.34819)

    def test_choose_traces(self):
        good = np.arange(10.0)
        longer = np.arange(20.0)
        gappy = np.ma.masked_array(np.arange(30.0), mask=[False] * 29 + [True])
        trs = [FakeTrace("ARA0", "SHZ", longer), FakeTrace("ARA0", "BHZ", good),
               FakeTrace("ARB1", "BHZ", gappy), FakeTrace("ARB1", "SHZ", good),
               FakeTrace("ARC1", "BHN", good), FakeTrace("ARC2", "SHZ", good), FakeTrace("ARC2", "SHZ", longer)]
        c = ap.choose_traces(trs)
        self.assertEqual(c["ARA0"].stats.channel, "BHZ")
        self.assertEqual(c["ARB1"].stats.channel, "SHZ")
        self.assertNotIn("ARC1", c)
        self.assertEqual(c["ARC2"].stats.npts, 20)

    def test_times(self):
        e = ap.parse_time("2020-07-11T18:58:06.501")
        self.assertAlmostEqual(e, ap.parse_time("2020-07-11T18:58:06.501Z"))
        self.assertEqual(ap.fdsn_time(e), "2020-07-11T18:58:06.501000")
        self.assertAlmostEqual(ap.decimal_year(ap.parse_time("2020-04-08T00:00:00")), 2020.2678, delta=0.0002)

    def test_events_file(self):
        ev = ap.read_events(os.path.join(HERE, "events.csv"))
        self.assertEqual(len(ev), 121)
        ids = [e["wang_no"] for e in ev]
        self.assertEqual(len(set(ids)), 121)
        for w in ap.M0324:
            self.assertIn(w, ids)
        members = {m for k, v in ap.MULTIPLETS.items() for m in v}
        self.assertEqual(sorted(members - set(ids)), ["711"])  # 711 has no ComCat match
        for e in ev:
            self.assertTrue(-60.5 < e["lat"] < -54.5 and -30.5 < e["lon"] < -24.5, e)
        a = {e["wang_no"]: e for e in ev}
        self.assertEqual(a["848"]["comcat_id"], "us7000am0e")
        self.assertEqual(a["854"]["comcat_id"], "us6000h2wz")
        self.assertEqual(a["734"]["time"][:10], "2008-02-17")


class TestFeasibility(unittest.TestCase):
    def test_all_detected(self):
        allev = {m for v in ap.MULTIPLETS.values() for m in v} | {"x2024"}
        f = ap.feasibility(allev)
        # pairs over A-P without I and M: 21+15+10+6+10+6+10+6+3*6 = 102
        self.assertEqual(f["usable_pairs"], 102)
        self.assertEqual(f["multiplets_with_pairs"], 14)
        self.assertTrue(f["general_test_feasible"])
        self.assertTrue(f["disputed_pair_usable"])
        self.assertTrue(f["m0324_replication_feasible"])
        self.assertEqual(len(f["m0324_detected"]), 8)

    def test_few_detected(self):
        f = ap.feasibility({"712", "718", "733", "745"})
        self.assertEqual(f["usable_pairs"], 1)  # I is excluded
        self.assertEqual(f["multiplets_with_pairs"], 1)
        self.assertFalse(f["general_test_feasible"])
        self.assertFalse(f["disputed_pair_usable"])
        self.assertFalse(f["m0324_replication_feasible"])

    def test_m0324_rule(self):
        f = ap.feasibility({"718", "734", "742", "848", "854"})
        self.assertTrue(f["m0324_replication_feasible"])
        f = ap.feasibility({"712", "734", "742", "848", "854"})  # no 2003 event
        self.assertFalse(f["m0324_replication_feasible"])


if __name__ == "__main__":
    unittest.main()
