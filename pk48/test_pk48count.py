# test_pk48count.py -- Apache-2.0 -- MV2, Munim, Inc. Offline tests (no network).
import unittest

import pk48count as p


class T(unittest.TestCase):
    def test_haversine(self):
        self.assertAlmostEqual(p.haversine_km(0, 0, 0, 1), 111.195, places=2)
        self.assertAlmostEqual(p.haversine_km(-58, -26, -58, -26), 0.0, places=9)

    def test_centroid(self):
        lat, lon = p.centroid([(-58.0, -26.0), (-58.0, -25.0)])
        self.assertAlmostEqual(lon, -25.5, places=6)
        self.assertTrue(-58.01 < lat < -57.99)

    def test_parse_feature(self):
        f = p.parse_feature({"type": "Feature", "id": "us1", "properties": {"mag": 5.2, "magType": "mb",
                             "time": 1602172106691}, "geometry": {"coordinates": [-25.9, -58.4, 35.0]}})
        self.assertEqual(f["id"], "us1")
        self.assertEqual(f["lat"], -58.4)
        self.assertEqual(f["time"], "2020-10-08T15:48:26.691Z")
        fc = p.parse_feature({"type": "FeatureCollection", "features": []})
        self.assertIsNone(fc)

    def test_parse_csv(self):
        txt = ("time,latitude,longitude,depth,mag,magType,nst,gap,dmin,rms,net,id,updated,place,type,"
               "horizontalError,depthError,magError,magNst,status,locationSource,magSource\n"
               "2025-01-02T03:04:05.678Z,-58.1,-26.2,40.5,4.8,mb,,50,,0.7,us,us7000abcd,2025-03-01T00:00:00.000Z,"
               "\"South Sandwich Islands region, x\",earthquake,8,2,0.1,30,reviewed,us,us\n")
        rows = p.parse_comcat_csv(txt)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "us7000abcd")
        self.assertAlmostEqual(rows[0]["lon"], -26.2)

    def test_nearest(self):
        fam, d = p.nearest_family(-58.0, -26.0, {"X": (-58.0, -26.1), "Y": (-56.0, -27.0)})
        self.assertEqual(fam, "X")
        self.assertLess(d, 10)

    def test_window(self):
        s, e = p.pkikp_window("2025-01-02T03:04:05.678Z")
        self.assertEqual(s, "2025-01-02T03:21:05")
        self.assertEqual(e, "2025-01-02T03:27:05")

    def test_families(self):
        self.assertEqual(len(p.FAMILIES), 14)
        self.assertEqual(sum(len(v) for v in p.FAMILIES.values()), 57)
        ids = [i for v in p.FAMILIES.values() for i in v]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
