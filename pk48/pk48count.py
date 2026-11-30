#!/usr/bin/env python3
# pk48count.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# COUNT ONLY (no waveform is measured, no core-coda value is computed). Step 0 of a planned prospective test
# (pre-registration 48 draft) of Wang et al.'s 2024 inner-core turn-back clock at the Kazakh arrays MKAR, KKAR,
# ABKAR and BVAR: every South Sandwich earthquake after the paper's publication date (2024-06-12) is out of sample.
# Before any design is frozen we count:
#   1. the ComCat location of every member of the 14 multiplets measured in m2-v1 (YKA status files), each family's
#      centroid and spread;
#   2. ComCat events (M >= 4.3) in the South Sandwich box from 2024-06-12 to the run date, the nearest family centroid
#      of each, and how many fall within 10 / 25 / 50 km;
#   3. for candidates within 25 km of a family centroid, whether EarthScope serves KZ array data (station wildcard per
#      array, SHZ or BHZ) in a window that holds PKIKP (origin + 17 to + 23 min). Only the HTTP status and byte count are
#      kept; the miniSEED is discarded unread.
# Standard library only.
import argparse
import csv
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

VERSION = "0.1.0"
COMCAT = "https://earthquake.usgs.gov/fdsnws/event/1/query"
DATASELECT = "https://service.earthscope.org/fdsnws/dataselect/1/query"
UA = "mv2-inner-core-repeaters/pk48count (Munim, Inc.; mv2@munimtech.com)"
WINDOW_START = "2024-06-12T00:00:00"     # Wang et al. 2024 (Nature 631, 340) published online 2024-06-12
BOX = dict(minlatitude=-62.0, maxlatitude=-54.0, minlongitude=-32.0, maxlongitude=-22.0)
MIN_MAG = 4.3
RADII_KM = (10.0, 25.0, 50.0)
AVAIL_RADIUS_KM = 25.0
# Station wildcards per array (element codes are not guessed one by one: a wrong element name would read as "no data").
# Channel SHZ or BHZ; only the HTTP status and byte count are kept, so wildcard matches never enter any result.
KZ_ELEMENTS = {"MKAR": "MK*", "KKAR": "KK*", "ABKAR": "AB*", "BVAR": "BV*"}
KZ_CHANNELS = "SHZ,BHZ"
PKIKP_WINDOW_MIN = (17.0, 23.0)

# Members of the 14 multiplets measured at YKA in m2-v1 (results/m2-v1, yka_runs/<family>/yka_z004_status.csv).
FAMILIES = {
    "A": ["usp0009aw9", "usp000bt5x", "usp000fz4d", "usp000hute", "us7000am0e", "us6000h2wz", "us6000ittv"],
    "B": ["usp0005hc3", "usp0008k0w", "usp000cqp2", "usp000h4ph", "us20009npn", "us7000j2tv"],
    "C": ["usp00065uk", "usp0008ct4", "usp000a8mp", "usp000jm37", "us6000c6sf"],
    "D": ["usp000bmza", "usp000d9p9", "usp000jg1n", "us10003609"],
    "E": ["usp000by62", "usp000dkyk", "usp000hhbu", "us10007tyy", "us7000hem5"],
    "F": ["usp0008t10", "usp000dsnt", "usp000jwcf", "us6000hm6g"],
    "G": ["usp00075p4", "usp000b3ys", "usb000kh8x", "us2000c537", "us6000j8es"],
    "H": ["usp000bz6u", "usp000jc8h", "us20006uah", "us7000f8lp"],
    "J": ["usp000b8b4", "usp000gwuv", "us7000g8fw"],
    "K": ["usp0007zxb", "usp000dr5u"],
    "L": ["usp0004qcq", "usp000djau", "us20006ugf"],
    "N": ["usp0008ds5", "usp000d3z7", "us10008rd4"],
    "O": ["usp000c3yx", "usp000gwse", "us70007pxg"],
    "P": ["usp00071k7", "usp000djxx", "us10004xsg"],
}


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def centroid(points):
    """Mean of (lat, lon) via unit vectors (safe near the dateline; the box is far from it anyway)."""
    x = y = z = 0.0
    for lat, lon in points:
        la, lo = math.radians(lat), math.radians(lon)
        x += math.cos(la) * math.cos(lo)
        y += math.cos(la) * math.sin(lo)
        z += math.sin(la)
    n = float(len(points))
    x, y, z = x / n, y / n, z / n
    return math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))


def parse_feature(obj):
    """ComCat geojson for one eventid: a Feature, or a FeatureCollection with one feature."""
    if obj.get("type") == "FeatureCollection":
        feats = obj.get("features") or []
        if not feats:
            return None
        obj = feats[0]
    props = obj.get("properties") or {}
    coords = (obj.get("geometry") or {}).get("coordinates") or [None, None, None]
    t_ms = props.get("time")
    t = (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=int(t_ms))) if t_ms is not None else None
    return {"id": obj.get("id"), "lat": coords[1], "lon": coords[0], "depth": coords[2],
            "mag": props.get("mag"), "magType": props.get("magType"),
            "time": t.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z" if t else None}


def parse_comcat_csv(text):
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            rows.append({"id": r["id"], "time": r["time"], "lat": float(r["latitude"]),
                         "lon": float(r["longitude"]),
                         "depth": float(r["depth"]) if r.get("depth") not in (None, "") else None,
                         "mag": float(r["mag"]) if r.get("mag") not in (None, "") else None,
                         "magType": r.get("magType", ""), "type": r.get("type", ""),
                         "status": r.get("status", "")})
        except (KeyError, ValueError):
            continue
    return rows


def nearest_family(lat, lon, cents):
    best = None
    for fam, (clat, clon) in sorted(cents.items()):
        d = haversine_km(lat, lon, clat, clon)
        if best is None or d < best[1]:
            best = (fam, d)
    return best


def parse_time(s):
    s = s.rstrip("Z")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    raise ValueError("bad time " + s)


def pkikp_window(origin_iso):
    t0 = parse_time(origin_iso)
    a = t0 + timedelta(minutes=PKIKP_WINDOW_MIN[0])
    b = t0 + timedelta(minutes=PKIKP_WINDOW_MIN[1])
    return a.strftime("%Y-%m-%dT%H:%M:%S"), b.strftime("%Y-%m-%dT%H:%M:%S")


def http_get(url, timeout=120, tries=3):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (204, 400, 404):
                return e.code, b""
            last = e
        except Exception as e:  # network hiccup: retry
            last = e
        time.sleep(3 * (k + 1))
    return -1, repr(last).encode()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--end", default=None, help="end of the search window (default: now, UTC)")
    a = ap.parse_args(argv)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = a.end or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

    # 1. members
    members = []
    for fam in sorted(FAMILIES):
        for eid in FAMILIES[fam]:
            st, body = http_get(COMCAT + "?" + urllib.parse.urlencode({"eventid": eid, "format": "geojson"}))
            rec = {"family": fam, "id": eid, "http": st}
            if st == 200:
                try:
                    f = parse_feature(json.loads(body.decode("utf-8")))
                    if f:
                        rec.update({k: f[k] for k in ("lat", "lon", "depth", "mag", "magType", "time")})
                        rec["comcat_id"] = f["id"]
                except ValueError:
                    rec["http"] = "badjson"
            members.append(rec)
            time.sleep(0.4)
    print("MEMBERS", sum(1 for m in members if m.get("lat") is not None), "of", len(members), flush=True)

    fams = {}
    for fam in sorted(FAMILIES):
        pts = [(m["lat"], m["lon"]) for m in members if m["family"] == fam and m.get("lat") is not None]
        if not pts:
            continue
        c = centroid(pts)
        spread = max(haversine_km(p[0], p[1], c[0], c[1]) for p in pts)
        mags = [m["mag"] for m in members if m["family"] == fam and m.get("mag") is not None]
        deps = [m["depth"] for m in members if m["family"] == fam and m.get("depth") is not None]
        fams[fam] = {"lat": c[0], "lon": c[1], "n_located": len(pts), "spread_km": spread,
                     "mag_min": min(mags) if mags else None, "mag_max": max(mags) if mags else None,
                     "depth_median": sorted(deps)[len(deps) // 2] if deps else None}
    cents = {f: (v["lat"], v["lon"]) for f, v in fams.items()}

    # 2. candidates
    q = dict(BOX, starttime=WINDOW_START, endtime=end, minmagnitude=MIN_MAG, format="csv",
             orderby="time-asc", eventtype="earthquake")
    st, body = http_get(COMCAT + "?" + urllib.parse.urlencode(q), timeout=300)
    cands = parse_comcat_csv(body.decode("utf-8", "replace")) if st == 200 else []
    print("CANDIDATES http", st, "n", len(cands), flush=True)
    member_ids = {m.get("comcat_id") for m in members} | {m["id"] for m in members}
    for c in cands:
        fam, d = nearest_family(c["lat"], c["lon"], cents) if cents else (None, None)
        c["nearest_family"], c["dist_km"] = fam, d
        c["is_known_member"] = c["id"] in member_ids

    # 3. KZ availability for candidates near a family
    avail = []
    near = [c for c in cands if c["dist_km"] is not None and c["dist_km"] <= AVAIL_RADIUS_KM]
    for c in near:
        s, e = pkikp_window(c["time"])
        for arr, sta in sorted(KZ_ELEMENTS.items()):
            url = DATASELECT + "?" + urllib.parse.urlencode(
                {"net": "KZ", "sta": sta, "loc": "*", "cha": KZ_CHANNELS, "start": s, "end": e, "nodata": "404"})
            stt, b = http_get(url, timeout=120)
            avail.append({"id": c["id"], "time": c["time"], "family": c["nearest_family"], "array": arr,
                          "element": sta, "http": stt, "bytes": len(b) if stt == 200 else 0})
            time.sleep(0.3)

    # outputs
    import os
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "pk48_members.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["family", "id", "comcat_id", "http", "time", "lat", "lon", "depth",
                                           "mag", "magType"], extrasaction="ignore")
        w.writeheader()
        w.writerows(members)
    with open(os.path.join(a.out_dir, "pk48_families.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "lat", "lon", "n_located", "spread_km", "mag_min", "mag_max", "depth_median"])
        for f, v in sorted(fams.items()):
            w.writerow([f, v["lat"], v["lon"], v["n_located"], v["spread_km"], v["mag_min"], v["mag_max"],
                        v["depth_median"]])
    with open(os.path.join(a.out_dir, "pk48_candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "time", "lat", "lon", "depth", "mag", "magType", "status",
                                           "nearest_family", "dist_km", "is_known_member"], extrasaction="ignore")
        w.writeheader()
        w.writerows(cands)
    with open(os.path.join(a.out_dir, "pk48_kz_availability.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "time", "family", "array", "element", "http", "bytes"])
        w.writeheader()
        w.writerows(avail)

    per_fam = {}
    for f in sorted(fams):
        cf = [c for c in cands if c["nearest_family"] == f]
        row = {f"within_{int(r)}km": sum(1 for c in cf if c["dist_km"] <= r) for r in RADII_KM}
        ids25 = {c["id"] for c in cf if c["dist_km"] <= AVAIL_RADIUS_KM}
        by_ev = {}
        for x in avail:
            if x["id"] in ids25 and x["http"] == 200 and x["bytes"] > 0:
                by_ev.setdefault(x["id"], set()).add(x["array"])
        row["within_25km_kz_ge2_arrays"] = sum(1 for v in by_ev.values() if len(v) >= 2)
        row["within_25km_kz_ge3_graded_arrays"] = sum(1 for v in by_ev.values()
                                                      if len(v & {"MKAR", "KKAR", "ABKAR"}) >= 2)
        per_fam[f] = row
    by_array = {arr: sum(1 for x in avail if x["array"] == arr and x["http"] == 200 and x["bytes"] > 0)
                for arr in KZ_ELEMENTS}
    summary = {"version": VERSION, "started": started, "finished": datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"), "window": [WINDOW_START, end], "box": BOX, "min_mag": MIN_MAG,
        "blind": "count only: no waveform is read; dataselect bodies are discarded after their length is taken",
        "n_members": len(members), "n_members_located": sum(1 for m in members if m.get("lat") is not None),
        "n_candidates": len(cands), "candidates_http": st,
        "n_candidates_within": {f"{int(r)}km": sum(1 for c in cands if c["dist_km"] is not None
                                                   and c["dist_km"] <= r) for r in RADII_KM},
        "n_avail_checked_events": len(near), "kz_events_with_data_by_array": by_array,
        "families": fams, "per_family": per_fam}
    with open(os.path.join(a.out_dir, "pk48_summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1, sort_keys=True)
    print("SUMMARY", json.dumps({k: summary[k] for k in ("n_members_located", "n_candidates",
                                                         "n_candidates_within", "kz_events_with_data_by_array")}),
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
