#!/usr/bin/env python3
# pk48screen 0.1.0 -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Step 1 of a planned PROSPECTIVE test (pre-registration 48) of Wang et al.'s (2024) inner-core
turn-back clock at the Kazakh arrays: which South Sandwich earthquakes that happened AFTER the paper
was published (2024-06-12) repeat one of its multiplets, judged only by the main PKIKP pulse?

Plan (written before this job ran): findings/2026-11-30-pk48-membership-screen-plan.md in
github.com/munimtechnologies/inner-core-repeaters.

BLIND ON THE CODA. For every event the Kazakh beams are built exactly as kzsim 0.1.0 / arcsim 0.1.0 build
their raw (no response removal) beams, from the same pinned code (fetch_pinned.py), and every pair is
aligned with arcsim's own `align` (best correlation in -2..+3 s around predicted PKIKP, lag <= 3 s). This
job keeps ONLY that alignment correlation (cc_align), the lag and the number of shared elements. It never
evaluates the coda window (+3..+10 s) that the clock test uses, and writes no waveform and no beam.

Three pair sets per array (raw beams, >= 3 shared elements):
  within : two members of the same Wang et al. multiplet (I and M excluded, as in arcsim);
  cross  : an old member e and an old member of ANOTHER multiplet whose ComCat centroid lies within 25 km of e;
  new    : a post-2024-06-12 ComCat event c and every old member of each multiplet whose centroid lies within
           25 km of c.
The membership rule (fixed in the plan): per array the threshold is the 95th percentile (nearest rank) of the
cross cc_align values (needs >= 30). An event x 'matches' multiplet G at an array if the median cc_align of x
with G's detected old members (x itself left out) reaches that threshold. x is a MEMBER of G if it matches at
>= 2 of MKAR, KKAR, ABKAR. The same rule applied to old events against their own multiplet (recovery) and
against neighbouring multiplets (false members) calibrates it. BVAR is computed and reported, never used.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import time

import arcpilot as ap
import arcsim as asim
import kzpilot as kz

VERSION = "0.1.0"
PINS = {"arcpilot": "bc8eddb2cbbb6af43ef6892da99c673e94d2991b",
        "arcsim": "c4d66421394be84d400fa049d3fa6784b0f3235f",
        "kzpilot": "6ec8db22522845f9a65e5f06aee9345475fe0f8e"}
WINDOW_START = "2024-06-12T00:00:00"
RADIUS_KM = 25.0
GRADED = ("MKAR", "KKAR", "ABKAR")
REPORT_ARRAYS = ("BVAR",)
QUANT = 0.95
MIN_CROSS = 30
MIN_MATCH_ARRAYS = 2
FIXED_REPORT_THRESHOLDS = (0.8, 0.9)
# Prereg 48 may be frozen only if (plan section 5): event-level false-member rate <= 0.10, recovery >= 0.50,
# and >= 20 new-old pairs from >= 4 multiplets at each of >= 2 graded arrays.
GO_MAX_FALSE, GO_MIN_RECOVERY, GO_MIN_PAIRS, GO_MIN_MULTS, GO_MIN_ARRAYS = 0.10, 0.50, 20, 4, 2
NAN = float("nan")


# ----------------------------------------------------------------------------- pure helpers
def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def centroid(points):
    x = y = z = 0.0
    for lat, lon in points:
        la, lo = math.radians(lat), math.radians(lon)
        x += math.cos(la) * math.cos(lo)
        y += math.cos(la) * math.sin(lo)
        z += math.sin(la)
    n = float(len(points))
    x, y, z = x / n, y / n, z / n
    return math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))


def nearest_rank(vals, q):
    v = sorted(x for x in vals if isinstance(x, float) and math.isfinite(x))
    if not v:
        return NAN
    k = max(1, int(math.ceil(q * len(v))))
    return v[k - 1]


def median(vals):
    v = sorted(x for x in vals if isinstance(x, float) and math.isfinite(x))
    if not v:
        return NAN
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def auc(pos, neg):
    """P(pos > neg) + 0.5 P(tie) over finite values."""
    p = [x for x in pos if math.isfinite(x)]
    n = [x for x in neg if math.isfinite(x)]
    if not p or not n:
        return NAN
    s = 0.0
    for a in p:
        for b in n:
            s += 1.0 if a > b else (0.5 if a == b else 0.0)
    return s / (len(p) * len(n))


def family_centroids(events, multiplets, excluded):
    by_no = {e["wang_no"]: e for e in events}
    out = {}
    for name, mem in multiplets.items():
        if name in excluded:
            continue
        pts = [(by_no[w]["lat"], by_no[w]["lon"]) for w in mem if w in by_no]
        if pts:
            out[name] = centroid(pts)
    return out


def families_near(lat, lon, cents, radius=RADIUS_KM):
    return sorted(f for f, (a, b) in cents.items() if haversine_km(lat, lon, a, b) <= radius)


def blind_pair(A, B, min_common=asim.MIN_COMMON):
    """arcsim.pair_measure up to and including the alignment, and nothing after it: the coda window is never
    evaluated. A, B: {element: series on arcsim's grid}."""
    common = sorted(set(A) & set(B))
    if len(common) < min_common:
        return None
    import numpy as np
    a = np.mean([np.asarray(A[s], float) for s in common], axis=0)
    b = np.mean([np.asarray(B[s], float) for s in common], axis=0)
    lag, cca = asim.align(a, b)
    return {"n_common": len(common), "lag_s": lag / asim.GRID_FS, "cc_align": cca}


def build_index(pairs):
    idx = {}
    for p in pairs:
        if p["other"] != p["x"]:
            idx.setdefault((p["array"], p["x"], p["fam_other"]), []).append(p["cc_align"])
    return idx


def event_family_stat(index, x, fam, arr):
    """Median cc_align of event x with the old members of `fam` at `arr` (x itself left out)."""
    v = [c for c in index.get((arr, x, fam), []) if isinstance(c, float) and math.isfinite(c)]
    return median(v), len(v)


def membership(stats, thresholds, graded=GRADED, k=MIN_MATCH_ARRAYS):
    """stats: {array: (median_cc, n)}. -> (is_member, n_arrays_matched, n_arrays_measured)."""
    matched = measured = 0
    for arr in graded:
        thr = thresholds.get(arr, NAN)
        m, n = stats.get(arr, (NAN, 0))
        if n >= 1 and math.isfinite(m) and math.isfinite(thr):
            measured += 1
            if m >= thr:
                matched += 1
    return matched >= k, matched, measured


def go_decision(calib, new_counts):
    """Plan section 5. calib: {'false_rate', 'recovery'}; new_counts: {array: {'n_pairs', 'n_mults'}}."""
    ok_arrays = [a for a in GRADED if new_counts.get(a, {}).get("n_pairs", 0) >= GO_MIN_PAIRS
                 and new_counts.get(a, {}).get("n_mults", 0) >= GO_MIN_MULTS]
    fr, rc = calib.get("false_rate", NAN), calib.get("recovery", NAN)
    reasons = []
    if not (math.isfinite(fr) and fr <= GO_MAX_FALSE):
        reasons.append("false-member rate %s > %.2f" % (fr, GO_MAX_FALSE))
    if not (math.isfinite(rc) and rc >= GO_MIN_RECOVERY):
        reasons.append("recovery %s < %.2f" % (rc, GO_MIN_RECOVERY))
    if len(ok_arrays) < GO_MIN_ARRAYS:
        reasons.append("only %d graded arrays with >= %d new-old pairs from >= %d multiplets"
                       % (len(ok_arrays), GO_MIN_PAIRS, GO_MIN_MULTS))
    return {"verdict": "freeze-prereg-48" if not reasons else "park-prereg-48", "reasons": reasons,
            "arrays_enough_pairs": ok_arrays}


# ----------------------------------------------------------------------------- data
def make_cached_fetch(orig, folder, ro_folders=()):
    """arcsim's cache (same key: sha1 of the URL), plus read-only fallback folders (earlier jobs' caches)."""
    os.makedirs(folder, exist_ok=True)

    def f(url, *a, **k):
        h = hashlib.sha1(url.encode("utf-8")).hexdigest()
        for d in (folder,) + tuple(ro_folders):
            if os.path.exists(os.path.join(d, h + ".bin")):
                with open(os.path.join(d, h + ".bin"), "rb") as fh:
                    return fh.read(), 200
            if os.path.exists(os.path.join(d, h + ".empty")):
                with open(os.path.join(d, h + ".empty")) as fh:
                    return b"", int((fh.read().strip() or "0"))
        data, code = orig(url, *a, **k)
        if data:
            with open(os.path.join(folder, h + ".bin"), "wb") as fh:
                fh.write(data)
        elif code in (204, 404):
            with open(os.path.join(folder, h + ".empty"), "w") as fh:
                fh.write(str(code))
        time.sleep(0.3)
        return data, code
    return f


def read_candidates(path, cents, start=WINDOW_START):
    t0 = ap.parse_time(start)
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            try:
                ev = {"wang_no": r["id"], "comcat_id": r["id"], "time": r["time"], "lat": float(r["lat"]),
                      "lon": float(r["lon"]), "depth": float(r["depth"]), "mag": float(r["mag"])}
                ev["epoch"] = ap.parse_time(r["time"])
            except (KeyError, ValueError):
                continue
            if ev["epoch"] < t0 or str(r.get("is_known_member")) == "True":
                continue
            fams = families_near(ev["lat"], ev["lon"], cents)
            if fams:
                ev["near"] = fams
                out.append(ev)
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--events", default="events.csv")
    p.add_argument("--candidates", default="pk48_candidates.csv")
    p.add_argument("--data-dir", default="/data")
    p.add_argument("--ro-cache", action="append", default=[])
    p.add_argument("--out-dir", default="/out")
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args(argv)
    from obspy import read
    from obspy.taup import TauPyModel
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    os.makedirs(a.out_dir, exist_ok=True)
    kz.install()
    ro = [d for d in a.ro_cache if os.path.isdir(d)]
    ap.fetch = make_cached_fetch(ap.fetch, os.path.join(a.data_dir, "pk48s_cache"), ro)

    olds_all = ap.read_events(a.events)
    fam_of = {w: name for name, mem in ap.MULTIPLETS.items() if name not in ap.EXCLUDED_MULTIPLETS for w in mem}
    olds = [e for e in olds_all if e["wang_no"] in fam_of]
    cents = family_centroids(olds, ap.MULTIPLETS, ap.EXCLUDED_MULTIPLETS)
    news = read_candidates(a.candidates, cents)
    if a.limit:
        olds, news = olds[:a.limit], news[:a.limit]
    print("old members", len(olds), "new candidates", len(news), "ro caches", len(ro), flush=True)
    for e in olds:
        e["near"] = [f for f in families_near(e["lat"], e["lon"], cents) if f != fam_of[e["wang_no"]]]
    years = {e["wang_no"]: ap.decimal_year(e["epoch"]) for e in olds + news}
    model = TauPyModel("ak135")
    reader = lambda b: read(io.BytesIO(b), format="MSEED")  # noqa: E731

    ev_rows, pair_rows = [], []
    for arr, spec in ap.ARRAYS.items():
        txt, _ = ap.fetch("%s/station/1/query?network=NO&station=%s&level=station&format=text"
                          % (ap.FDSN, spec["pattern"]))
        coords = ap.parse_station_text(txt.decode("utf-8", "replace"))
        traces, snr = {}, {}
        for kind, evs in (("old", olds), ("new", news)):
            for ev in evs:
                w = ev["wang_no"]
                try:
                    row = ap.process(ev, arr, coords, model, reader)
                except Exception as e:  # noqa: BLE001
                    row = {"status": "error: " + (type(e).__name__ + " " + str(e))[:100]}
                row.update({"kind": kind, "id": w, "comcat_id": ev["comcat_id"], "time": ev["time"],
                            "mag": ev["mag"], "array": arr, "n_raw": 0,
                            "family": fam_of.get(w, ""), "near": "+".join(ev.get("near", []))})
                if ap.is_detected(row):
                    snr[w] = float(row["snr_rms_1_3"])
                    try:
                        setup = asim.event_setup(ev, arr, coords, model)
                        data, _ = ap.fetch(setup["url"])
                        _rs, rw, _ch = asim.event_traces(setup, coords, data, reader, None)
                        if rw:
                            traces[w] = rw
                        row["n_raw"] = len(rw)
                    except Exception as e:  # noqa: BLE001
                        row["trace_error"] = (type(e).__name__ + " " + str(e))[:100]
                row["detected"] = w in traces
                ev_rows.append(row)
        print(arr, "events with raw beams:", len(traces), flush=True)

        members = {}
        for e in olds:
            if e["wang_no"] in traces:
                members.setdefault(fam_of[e["wang_no"]], []).append(e["wang_no"])

        def add(kind, x, other, fam_x, fam_other):
            m = blind_pair(traces[x], traces[other])
            if m is None:
                return
            pair_rows.append({"set": kind, "array": arr, "x": x, "other": other, "fam_x": fam_x,
                              "fam_other": fam_other, "t_x": years[x], "t_other": years[other],
                              "n_common": m["n_common"], "lag_s": m["lag_s"], "cc_align": m["cc_align"],
                              "snr_x": snr[x], "snr_other": snr[other]})

        for e in olds:
            x = e["wang_no"]
            if x not in traces:
                continue
            for o in members.get(fam_of[x], []):
                if o != x:
                    add("within", x, o, fam_of[x], fam_of[x])
            for g in e["near"]:
                for o in members.get(g, []):
                    add("cross", x, o, fam_of[x], g)
        for c in news:
            x = c["wang_no"]
            if x not in traces:
                continue
            for g in c["near"]:
                for o in members.get(g, []):
                    add("new", x, o, "", g)
        traces.clear()

    # ------------------------------------------------------------------ grading of the screen
    thresholds, per_array = {}, {}
    for arr in list(GRADED) + list(REPORT_ARRAYS):
        within = [p["cc_align"] for p in pair_rows if p["array"] == arr and p["set"] == "within"
                  and p["x"] < p["other"]]
        cross_u = {}
        for p in pair_rows:
            if p["array"] == arr and p["set"] == "cross":
                cross_u.setdefault(tuple(sorted((p["x"], p["other"]))), p["cc_align"])
        cross = list(cross_u.values())
        thr = nearest_rank(cross, QUANT) if len([v for v in cross if math.isfinite(v)]) >= MIN_CROSS else NAN
        if arr in GRADED:
            thresholds[arr] = thr
        per_array[arr] = {"n_within_pairs": len(within), "n_cross_pairs_unordered": len(cross_u),
                          "median_cc_within": median(within), "median_cc_cross": median(list(cross_u.values())),
                          "threshold_q95_cross": thr, "auc_within_vs_cross": auc(within, list(cross_u.values())),
                          "graded": arr in GRADED}

    index = build_index(pair_rows)

    def stats_for(x, fam):
        return {arr: event_family_stat(index, x, fam, arr) for arr in GRADED}

    own_pass = own_n = cross_pass = cross_n = 0
    calib_rows = []
    for e in olds:
        x = e["wang_no"]
        for fam, kind in [(fam_of[x], "own")] + [(g, "neighbour") for g in e["near"]]:
            ok, k, n = membership(stats_for(x, fam), thresholds)
            if n < MIN_MATCH_ARRAYS:
                continue
            calib_rows.append({"id": x, "family": fam_of[x], "tested_family": fam, "kind": kind,
                               "matched_arrays": k, "measured_arrays": n, "member": ok})
            if kind == "own":
                own_n += 1
                own_pass += ok
            else:
                cross_n += 1
                cross_pass += ok
    calib = {"recovery": own_pass / own_n if own_n else NAN, "n_own": own_n,
             "false_rate": cross_pass / cross_n if cross_n else NAN, "n_neighbour": cross_n}

    member_rows, assigned = [], {}
    for c in news:
        x = c["wang_no"]
        best = None
        for g in c["near"]:
            st = stats_for(x, g)
            ok, k, n = membership(st, thresholds)
            row = {"id": x, "time": c["time"], "mag": c["mag"], "tested_family": g, "matched_arrays": k,
                   "measured_arrays": n, "member": ok}
            for arr in GRADED:
                row["median_cc_" + arr], row["n_" + arr] = st[arr]
            member_rows.append(row)
            if ok:
                score = sum(st[arr][0] for arr in GRADED if math.isfinite(st[arr][0])) / max(1, n)
                if best is None or score > best[1]:
                    best = (g, score)
        if best:
            assigned[x] = best[0]
    new_counts = {}
    for arr in GRADED:
        ps = [p for p in pair_rows if p["array"] == arr and p["set"] == "new" and assigned.get(p["x"]) == p["fam_other"]]
        new_counts[arr] = {"n_pairs": len(ps), "n_mults": len({p["fam_other"] for p in ps}),
                           "n_new_events": len({p["x"] for p in ps})}
    fixed = {}
    for t in FIXED_REPORT_THRESHOLDS:
        thr = {arr: t for arr in GRADED}
        n_mem = 0
        for c in news:
            if any(membership(stats_for(c["wang_no"], g), thr)[0] for g in c["near"]):
                n_mem += 1
        fixed["%.2f" % t] = {"n_new_members": n_mem}

    by_fam = {}
    for x, g in assigned.items():
        by_fam.setdefault(g, []).append(x)
    summary = {"version": VERSION, "started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "blind": "cc_align (-2..+3 s, lag <= 3 s) only; the +3..+10 s coda window is never evaluated",
               "reuses": {k: "%s 0.1.0 at commit %s (unchanged)" % (k, v) for k, v in PINS.items()},
               "n_old_members": len(olds), "n_candidates_within_25km": len(news),
               "n_candidates_detected": len({r["id"] for r in ev_rows if r["kind"] == "new" and r["detected"]}),
               "per_array": per_array, "thresholds": thresholds, "calibration": calib,
               "new_members": {g: sorted(v) for g, v in sorted(by_fam.items())},
               "n_new_members": len(assigned), "new_old_pairs": new_counts,
               "report_only_fixed_thresholds": fixed,
               "decision": go_decision(calib, new_counts)}
    with open(os.path.join(a.out_dir, "pk48s_summary.json"), "w") as f:
        json.dump(asim.jsonable(summary), f, indent=1, sort_keys=True)

    def wcsv(name, rows, cols):
        with open(os.path.join(a.out_dir, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({c: (round(r[c], 6) if isinstance(r.get(c), float) and math.isfinite(r[c]) else
                                ("" if isinstance(r.get(c), float) else r.get(c, ""))) for c in cols})
    wcsv("pk48s_events.csv", ev_rows, ["kind", "id", "comcat_id", "time", "mag", "array", "family", "near", "status",
                                        "n_elements", "snr_rms_1_3", "n_raw", "detected", "trace_error"])
    wcsv("pk48s_pairs.csv", pair_rows, ["set", "array", "x", "other", "fam_x", "fam_other", "t_x", "t_other",
                                         "n_common", "lag_s", "cc_align", "snr_x", "snr_other"])
    wcsv("pk48s_calibration.csv", calib_rows, ["id", "family", "tested_family", "kind", "matched_arrays",
                                                "measured_arrays", "member"])
    wcsv("pk48s_members.csv", member_rows, ["id", "time", "mag", "tested_family", "matched_arrays",
                                             "measured_arrays", "member"]
         + [k + arr for arr in GRADED for k in ("median_cc_", "n_")])
    print("SUMMARY", json.dumps(asim.jsonable({k: summary[k] for k in ("thresholds", "calibration", "n_new_members",
                                                                       "new_old_pairs", "decision")})), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
