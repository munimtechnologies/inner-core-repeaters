#!/usr/bin/env python3
# kzpilot 0.1.0 -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Blind PKIKP detection pilot at four open Kazakh seismic arrays (network KZ, served by
EarthScope): Makanchi (MK01-09), Borovoye (BVA1-9), Karatau (KK01-09) and Akbulak
(AB01-09), for the South Sandwich Islands repeating earthquakes of Wang et al. (2024).

It reuses arcpilot 0.1.0 (the Arctic-array pilot) UNCHANGED, downloaded by fetch_pinned.py
from commit bc8eddb2cbbb6af43ef6892da99c673e94d2991b, and swaps only three things: the data
centre (EarthScope), the network code (KZ instead of NO) and the element lists. Detection
rule, bands, windows, beamforming, pair counting and testability rules are arcpilot's.

Like arcpilot it writes only availability, element counts, geometry and SNR numbers: it
never compares two events, never cross-correlates and never saves a waveform or a beam.

Pre-registration: findings/2026-11-29-central-asia-arrays-pilot-plan.md (repo
munimtechnologies/inner-core-repeaters).
"""
import argparse
import csv
import json
import math
import os
import sys

import arcpilot as ap

VERSION = "0.1.0"
PIN = "bc8eddb2cbbb6af43ef6892da99c673e94d2991b"
FDSN = "https://service.earthscope.org/fdsnws"
NETWORK = "KZ"
# Short-period vertical elements only (Geotech GS-21, SHZ 40 Hz in the station metadata).
# The broadband borehole sites (MKAR, BVAR) and MK32 are left out so every beam uses one
# instrument type.
ARRAYS = {
    "MKAR": {"pattern": ",".join("MK0%d" % i for i in range(1, 10)), "ref": ""},
    "BVAR": {"pattern": ",".join("BVA%d" % i for i in range(1, 10)), "ref": ""},
    "KKAR": {"pattern": ",".join("KK0%d" % i for i in range(1, 10)), "ref": ""},
    "ABKAR": {"pattern": ",".join("AB0%d" % i for i in range(1, 10)), "ref": ""},
}
# First day of the element epochs in the station metadata (2026-11-29); for reporting only.
OPEN_FROM = {"MKAR": "2000-08-28", "BVAR": "2002-07-15", "KKAR": "2001-12-11", "ABKAR": "2003-12-28"}

_ORIG_FETCH = ap.fetch


def kz_url(url):
    """arcpilot builds every URL with network=NO; point it at the KZ network instead."""
    return url.replace("network=NO&", "network=%s&" % NETWORK)


def kz_fetch(url, timeout=90, tries=3):
    return _ORIG_FETCH(kz_url(url), timeout=timeout, tries=tries)


def install():
    ap.FDSN = FDSN
    ap.ARRAYS = {k: dict(v) for k, v in ARRAYS.items()}
    ap.fetch = kz_fetch


def midpoint(lat1, lon1, lat2, lon2):
    """Great-circle midpoint (deg), a rough proxy for where a PKIKP ray bottoms."""
    def vec(la, lo):
        la, lo = math.radians(la), math.radians(lo)
        return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    a, b = vec(lat1, lon1), vec(lat2, lon2)
    s = [a[i] + b[i] for i in range(3)]
    n = math.sqrt(sum(c * c for c in s))
    if n == 0:
        return float("nan"), float("nan")
    return math.degrees(math.asin(s[2] / n)), math.degrees(math.atan2(s[1], s[0]))


def geometry(coords_by_array, events):
    """Array centre (mean element position), distance and path midpoint from event 718."""
    src = next((e for e in events if e["wang_no"] == "718"), events[0] if events else None)
    out = {}
    for arr, coords in coords_by_array.items():
        if not coords or src is None:
            out[arr] = {"n_elements_metadata": len(coords)}
            continue
        lat0 = sum(c[0] for c in coords.values()) / len(coords)
        lon0 = sum(c[1] for c in coords.values()) / len(coords)
        d, _ = ap.gc_dist_az(lat0, lon0, src["lat"], src["lon"])
        mlat, mlon = midpoint(src["lat"], src["lon"], lat0, lon0)
        out[arr] = {"n_elements_metadata": len(coords), "centre_lat": round(lat0, 4), "centre_lon": round(lon0, 4),
                    "dist_deg_from_718": round(d, 2), "path_midpoint_lat": round(mlat, 1),
                    "path_midpoint_lon": round(mlon, 1)}
    return out


def decide(summ, rows):
    """Pre-registered decision (plan section 4, identical to the Arctic pilot's rules)."""
    per = {}
    go = []
    for arr in ARRAYS:
        f = summ["arrays"].get(arr, {}).get("feasibility", {})
        t1 = bool(f.get("m0324_replication_feasible"))
        t2 = bool(f.get("disputed_pair_usable"))
        t3 = bool(f.get("general_test_feasible"))
        t_open = ap.parse_time(OPEN_FROM[arr] + "T00:00:00")
        rs = [r for r in rows if r["array"] == arr and ap.parse_time(r["time"]) >= t_open]
        per[arr] = {"T1_m0324_replication": t1, "T2_disputed_pair": t2, "T3_general": t3,
                    "events_after_open": len(rs),
                    "ok_after_open": sum(1 for r in rs if r.get("status") == "ok"),
                    "detected_after_open": sum(1 for r in rs if ap.is_detected(r))}
        if t1 or t3:
            go.append(arr)
    return {"per_array": per, "arrays_for_similarity_plan": go,
            "verdict": "freeze-similarity-plan" if go else "close-central-asia-line"}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--events", default="events.csv")
    p.add_argument("--out-dir", default="out")
    p.add_argument("--sleep", type=float, default=0.5)
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args(argv)
    install()
    os.makedirs(a.out_dir, exist_ok=True)
    rc = ap.main(["--events", a.events, "--out-dir", a.out_dir, "--sleep", str(a.sleep), "--limit", str(a.limit)])
    os.replace(os.path.join(a.out_dir, "arcpilot_events.csv"), os.path.join(a.out_dir, "kzpilot_events.csv"))
    js = os.path.join(a.out_dir, "arcpilot_summary.json")
    with open(js) as f:
        summ = json.load(f)
    os.remove(js)
    with open(os.path.join(a.out_dir, "kzpilot_events.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    events = ap.read_events(a.events)
    if a.limit:
        events = events[:a.limit]
    coords = {}
    for arr, spec in ap.ARRAYS.items():
        txt, _ = ap.fetch("%s/station/1/query?network=NO&station=%s&level=station&format=text"
                          % (ap.FDSN, spec["pattern"]))
        coords[arr] = ap.parse_station_text(txt.decode("utf-8", "replace"))
    summ["kzpilot"] = {"version": VERSION, "reuses": "arcpilot %s at commit %s (unchanged)" % (ap.VERSION, PIN),
                       "fdsn": FDSN, "network": NETWORK, "elements": {k: v["pattern"] for k, v in ARRAYS.items()},
                       "open_from": OPEN_FROM, "geometry": geometry(coords, events), "decision": decide(summ, rows)}
    with open(os.path.join(a.out_dir, "kzpilot_summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    print("decision", json.dumps(summ["kzpilot"]["decision"]), flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
