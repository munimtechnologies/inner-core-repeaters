#!/usr/bin/env python3
# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name; not checked by a human expert.
"""xfer44.py - pre-registration 44: calibrate the source rule on short-baseline pairs, apply it blind.

Plan: findings/2026-11-29-prereg44-calibrated-transfer-plan.md, frozen before sb43-v1 produced any
output and before any long-baseline pair below was measured with sb43's code path.

Two modes.
  measure (default, network): sb43.py 0.1.0 (pinned commit c0cc13b2) core_step + source_step,
          unchanged, on the long-baseline member pairs of Wang et al. (2024) multiplets in the
          M03-24 cluster (graded A C F J O; report-only I), origin times >= 730 days apart, not
          both M03-24 reference events. Writes xfer44_graded_pairs.csv and
          xfer44_source_decisions.csv in sb43's formats.
  --grade (standard library only): reads sb43-v1's out dir (short-baseline set) and this job's
          out dir (long-baseline set), runs the calibration and the transfer test of the plan,
          writes xfer44_grade.json.

Top-level imports are stdlib only (the tests run without numpy/obspy).
"""

import argparse
import csv
import json
import math
import os
import sys
import time
import traceback
import urllib.request
from datetime import datetime, timezone

VERSION = "0.1.0"

REPO = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/"
SB43_COMMIT = "c0cc13b2b366b4a14c827e629f41dc77cef8ba38"      # sb43.py 0.1.0
ZW33_COMMIT = "7f928523dbdb5c1e5006110cbea1cdc3c2334e20"      # zw33.py 0.1.0 (as sb43)
MANTLEP2_COMMIT = "b4712f0ebbc70b896231620c905ff53a4b8270fe"  # mantlep2.py 0.13.0 (as sb43)
PREREG_URL = REPO + "main/findings/2026-11-29-prereg44-calibrated-transfer-plan.md"
UA = "inner-core-repeaters (MV2, Munim, Inc.)"

OLD8 = ("usp000bt5x", "usp000fz4d", "usp000hute", "usc000t4wj", "us7000am0e", "us6000h2wz",
        "us6000mk65", "us6000runq")

# Wang et al. 2024 Supplementary Data Table 1 -> ComCat, copied from wsc39.py 0.2.0 (M03-24 cluster).
WANG_EVENTS = {
    704: ("usp00065uk", "1993-12-30T17:45:00.390", -58.956, -25.356, 10.0, 5.0),
    706: ("usp0008ct4", "1997-12-17T15:09:36.940", -58.962, -25.677, 50.0, 4.6),
    709: ("usp0008t10", "1998-08-09T20:03:30.790", -58.767, -25.349, 33.0, 4.9),
    712: ("usp0009aw9", "1999-07-01T18:56:04.000", -59.05, -25.718, 33.0, 4.8),
    713: ("usp000a8mp", "2001-01-29T09:14:29.820", -58.909, -25.473, 33.0, 4.8),
    716: ("usp000b8b4", "2002-07-18T14:26:51.630", -58.688, -25.275, 33.0, 5.0),
    718: ("usp000bt5x", "2003-03-21T10:47:47.620", -59.071, -25.47, 33.0, 4.8),
    720: ("usp000c3yx", "2003-08-03T05:38:57.550", -58.915, -25.561, 33.0, 5.0),
    730: ("usp000dsnt", "2005-06-10T13:08:12.920", -58.706, -25.207, 9.8, 4.7),
    733: ("usp000f787", "2007-03-23T17:12:51.620", -58.653, -25.181, 20.5, 5.0),
    734: ("usp000fz4d", "2008-02-17T19:32:09.100", -58.986, -25.697, 66.5, 4.9),
    736: ("usp000gwse", "2009-05-02T22:27:07.920", -58.966, -25.591, 48.6, 4.7),
    737: ("usp000gwuv", "2009-05-05T06:16:07.350", -58.704, -25.115, 36.2, 5.1),
    742: ("usp000hute", "2011-02-20T17:37:37.320", -58.979, -25.857, 10.0, 5.0),
    744: ("usp000jwcf", "2012-12-03T03:11:10.790", -58.864, -25.565, 41.2, 4.9),
    745: ("usc000hjka", "2013-06-09T00:21:34.640", -58.724, -25.362, 33.0, 5.2),
    827: ("usp000jm37", "2012-05-29T15:14:58.940", -58.881, -25.563, 83.7, 4.9),
    845: ("us70007pxg", "2020-02-14T09:55:28.590", -58.905, -25.5422, 35.0, 5.1),
    848: ("us7000am0e", "2020-07-11T18:58:06.501", -59.0899, -25.7164, 57.13, 5.3),
    849: ("us6000c6sf", "2020-10-08T15:48:26.691", -58.9366, -25.5815, 77.2, 5.2),
    852: ("us7000g8fw", "2022-01-02T08:30:46.266", -58.7064, -25.2481, 35.0, 4.8),
    853: ("us7000ga77", "2022-01-08T15:56:06.741", -58.8471, -25.1434, 10.0, 4.9),
    854: ("us6000h2wz", "2022-03-07T23:25:40.208", -59.0811, -25.7858, 35.0, 5.1),
    856: ("us6000hm6g", "2022-05-19T02:24:53.021", -58.796, -25.3186, 35.0, 5.1),
    859: ("us6000ittv", "2022-10-15T00:12:35.059", -59.1057, -25.595, 38.897, 5.2),
    861: ("us6000j9pd", "2022-12-16T10:47:50.125", -58.7849, -25.2723, 35.0, 5.0),
}
MULTIPLETS = {
    "A": (712, 718, 734, 742, 848, 854, 859),   # Table 3 prints 724; prereg 39 amendment 1: 734
    "C": (704, 706, 713, 827, 849),
    "F": (709, 730, 744, 856),
    "I": (733, 745, 853, 861),                  # "not good repeaters": report only
    "J": (716, 737, 852),
    "O": (720, 736, 845),
}
GRADED = ("A", "C", "F", "J", "O")
REPORT_ONLY = ("I",)

DAY = 86400.0
MIN_LONG_DAYS = 730.0
CUTS = (0.5, 0.4, 0.3, 0.2, 0.1)
MIN_CLASS_STATIONS = 4
N_MIN_CAL = 8
R_CAL = 0.2
N_MIN_LONG = 6
P_ALPHA = 0.05
R_HIGH_LONG = 0.5
NO_EXCESS_MARGIN = 0.1
ARRAYS = ("YKA", "ILAR")


# ----------------------------------------------------------------------------- pure helpers
def isf(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def epoch(t):
    t = t.strip().rstrip("Z")
    fmt = "%Y-%m-%dT%H:%M:%S.%f" if "." in t else "%Y-%m-%dT%H:%M:%S"
    return datetime.strptime(t, fmt).replace(tzinfo=timezone.utc).timestamp()


def long_pairs():
    """Long-baseline member pairs: list of dicts (a, b, date_a, date_b, sep_days, multiplet,
    wang_a, wang_b, graded), earlier event first, in multiplet then time order."""
    out = []
    for m in sorted(MULTIPLETS):
        ms = sorted((w for w in MULTIPLETS[m] if WANG_EVENTS.get(w)), key=lambda w: WANG_EVENTS[w][1])
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):
                ea, eb = WANG_EVENTS[ms[i]], WANG_EVENTS[ms[j]]
                if ea[0] in OLD8 and eb[0] in OLD8:
                    continue
                sep = (epoch(eb[1]) - epoch(ea[1])) / DAY
                if sep < MIN_LONG_DAYS:
                    continue
                out.append(dict(a=ea[0], b=eb[0], date_a=ea[1][:10], date_b=eb[1][:10],
                                sep_days=round(sep, 4), multiplet=m, wang_a=ms[i], wang_b=ms[j],
                                graded=m in GRADED))
    return out


def pair_events(pairs):
    """All events used by the pairs (ComCat tuples), time order; and those not in OLD8."""
    ids = set([p["a"] for p in pairs] + [p["b"] for p in pairs])
    evs = sorted((e for e in WANG_EVENTS.values() if e[0] in ids), key=lambda e: (e[1], e[0]))
    return evs, [e for e in evs if e[0] not in OLD8]


def parse_q(v):
    """q list as written by sb43.write_csv (JSON text) -> list of floats."""
    if v is None or v == "":
        return []
    if isinstance(v, (list, tuple)):
        xs = v
    else:
        try:
            xs = json.loads(v)
        except (TypeError, ValueError):
            return []
    return [float(x) for x in xs if isf(x)]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_set(graded_csv, decisions_csv):
    """Join graded pairs (labels per array) with source decisions (q list) on (a, b)."""
    dec = {}
    for r in read_csv(decisions_csv):
        k = (r["a"], r["b"]) if r["a"] <= r["b"] else (r["b"], r["a"])
        dec[k] = r
    out = []
    for r in read_csv(graded_csv):
        k = (r["a"], r["b"]) if r["a"] <= r["b"] else (r["b"], r["a"])
        d = dec.get(k, {})
        row = dict(a=r["a"], b=r["b"], sep_days=float(r["sep_days"]) if isf(r.get("sep_days")) else None,
                   multiplet=r.get("multiplet", ""), graded=str(r.get("graded", "True")) == "True",
                   source=r.get("source", ""), q=parse_q(d.get("q")))
        for arr in ARRAYS:
            row["label_" + arr] = r.get("label_" + arr, "not measured") or "not measured"
            row["D_" + arr] = float(r["D_" + arr]) if isf(r.get("D_" + arr)) else None
        out.append(row)
    return out


def in_class(row, c):
    q = row["q"]
    return len(q) >= MIN_CLASS_STATIONS and max(q) < c


def tally(rows, arr):
    lab = [r["label_" + arr] for r in rows if r["label_" + arr] in ("same", "changed")]
    return len(lab), lab.count("changed")


def fisher_greater(k1, n1, k0, n0):
    """One-sided Fisher exact p: P(X >= k1), X hypergeometric with n1 draws from n1 + n0 items
    of which k1 + k0 are successes."""
    N, K = n1 + n0, k1 + k0
    if n1 <= 0 or N <= 0:
        return None
    den = math.comb(N, n1)
    num = sum(math.comb(K, x) * math.comb(N - K, n1 - x) for x in range(k1, min(n1, K) + 1))
    return num / float(den)


def calibrate(short_rows, arr):
    table, any_big = [], False
    c_star = None
    for c in CUTS:
        n, k = tally([r for r in short_rows if in_class(r, c)], arr)
        R = k / float(n) if n else None
        usable = n >= N_MIN_CAL and R <= R_CAL + 1e-12
        any_big = any_big or n >= N_MIN_CAL
        table.append(dict(c=c, n=n, changed=k, R=R, usable=usable))
        if usable and c_star is None:
            c_star = c
    if c_star is not None:
        status = "calibrated"
    elif any_big:
        status = "no calibrated level"
    else:
        status = "calibration untestable"
    return dict(status=status, c_star=c_star, table=table)


def transfer(long_rows, short_rows, arr):
    cal = calibrate(short_rows, arr)
    out = dict(array=arr, calibration=cal)
    if cal["c_star"] is None:
        out.update(grade=cal["status"])
        return out
    c = cal["c_star"]
    nS, kS = tally([r for r in short_rows if in_class(r, c)], arr)
    sel = [r for r in long_rows if r["graded"] and in_class(r, c)]
    nL, kL = tally(sel, arr)
    RS = kS / float(nS)
    RL = kL / float(nL) if nL else None
    p = fisher_greater(kL, nL, kS, nS) if nL else None
    if nL < N_MIN_LONG:
        g = "untestable"
    elif p < P_ALPHA and RL >= R_HIGH_LONG - 1e-12:
        g = "change beyond the short-baseline level"
    elif RL <= RS + NO_EXCESS_MARGIN + 1e-12:
        g = "no excess change"
    else:
        g = "inconclusive"
    out.update(grade=g, c_star=c, n_short=nS, changed_short=kS, R_short=RS, n_long=nL,
               changed_long=kL, R_long=RL, p_fisher_one_sided=p,
               long_pairs_in_class=[dict(a=r["a"], b=r["b"], multiplet=r["multiplet"],
                                         label=r["label_" + arr], D=r["D_" + arr]) for r in sel])
    return out


def unconditional(long_rows, short_rows, arr):
    nS, kS = tally(short_rows, arr)
    nL, kL = tally([r for r in long_rows if r["graded"]], arr)
    return dict(array=arr, n_short=nS, changed_short=kS, R_short=(kS / float(nS)) if nS else None,
                n_long=nL, changed_long=kL, R_long=(kL / float(nL)) if nL else None,
                p_fisher_one_sided=fisher_greater(kL, nL, kS, nS) if (nL and nS) else None)


def grade(short_dir, long_dir):
    short = load_set(os.path.join(short_dir, "sb43_graded_pairs.csv"),
                     os.path.join(short_dir, "sb43_source_decisions.csv"))
    long_ = load_set(os.path.join(long_dir, "xfer44_graded_pairs.csv"),
                     os.path.join(long_dir, "xfer44_source_decisions.csv"))
    res = {arr: transfer(long_, short, arr) for arr in ARRAYS}
    rep = [dict(a=r["a"], b=r["b"], multiplet=r["multiplet"], graded=r["graded"],
                sep_days=r["sep_days"], source=r["source"], q=r["q"],
                in_class={str(c): in_class(r, c) for c in CUTS},
                **{"label_" + a: r["label_" + a] for a in ARRAYS},
                **{"D_" + a: r["D_" + a] for a in ARRAYS}) for r in long_]
    return dict(version=VERSION, plan="findings/2026-11-29-prereg44-calibrated-transfer-plan.md",
                n_short_rows=len(short), n_long_rows=len(long_),
                primary=dict(array="YKA", grade=res["YKA"]["grade"]),
                YKA=res["YKA"], ILAR=res["ILAR"],
                unconditional={a: unconditional(long_, short, a) for a in ARRAYS},
                long_pairs_report=rep)


# ----------------------------------------------------------------------------- measure (network)
def fetch(url, tries=4, wait=10):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status == 200:
                    return r.read().decode("utf-8", "replace")
        except Exception as ex:  # noqa: BLE001
            print("fetch error", url, repr(ex)[:200], flush=True)
        time.sleep(wait * (k + 1))
    return None


def load_sb43(dest):
    os.makedirs(dest, exist_ok=True)
    p = os.path.join(dest, "sb43.py")
    if not os.path.exists(p):
        body = fetch(REPO + SB43_COMMIT + "/sb43/sb43.py")
        if not body or 'VERSION = "0.1.0"' not in body:
            return None
        compile(body, "sb43.py", "exec")
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
    if dest not in sys.path:
        sys.path.insert(0, dest)
    import importlib
    return importlib.import_module("sb43")


def measure(args):
    t0 = time.time()
    os.makedirs(args.out_dir, exist_ok=True)
    spath = os.path.join(args.out_dir, "xfer44_summary.json")
    s = dict(version=VERSION, started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             pins=dict(sb43=SB43_COMMIT, zw33=ZW33_COMMIT, mantlep2=MANTLEP2_COMMIT))
    s["prereg_public_at_start"] = bool(fetch(PREREG_URL, tries=2, wait=5))
    pin = "/tmp/xfer44_pinned"
    sb = load_sb43(pin)
    if sb is None or sb.ZW33_COMMIT != ZW33_COMMIT or sb.MANTLEP2_COMMIT != MANTLEP2_COMMIT:
        s["error"] = "pinned sb43 could not be loaded or differs"
        sb43_dump(spath, s)
        return 2
    zw = sb.load_pinned(pin, "zw33", ZW33_COMMIT, "0.1.0")
    mp = sb.load_pinned(pin, "mantlep2", MANTLEP2_COMMIT, "0.13.0")
    if zw is None or mp is None or [e[0] for e in mp.EVENTS] != list(OLD8):
        s["error"] = "pinned code could not be loaded or differs"
        sb.dump(spath, s)
        return 2
    pairs = long_pairs()
    ev_all, ev_new = pair_events(pairs)
    sb.write_csv(os.path.join(args.out_dir, "xfer44_pairs.csv"), pairs)
    s.update(n_pairs=len(pairs), n_graded_pairs=sum(1 for p in pairs if p["graded"]),
             n_events=len(ev_all), n_new_events=len(ev_new))
    print("PAIRS total=%d graded=%d events=%d new=%d" % (len(pairs), s["n_graded_pairs"],
                                                         len(ev_all), len(ev_new)), flush=True)
    sb.dump(spath, s)
    if args.list_only:
        return 0
    from obspy.taup import TauPyModel
    model = TauPyModel("ak135")
    wcache = os.path.join(args.data_dir, "xfer44", "core")
    os.makedirs(wcache, exist_ok=True)
    pair_rows, event_rows = [], []
    try:
        pair_rows, event_rows, fetch_rows = sb.core_step(zw, model, wcache, ev_all, pairs, s)
        sb.write_csv(os.path.join(args.out_dir, "xfer44_core_fetch.csv"), fetch_rows)
    except Exception as ex:  # noqa: BLE001
        traceback.print_exc()
        s["core_error"] = repr(ex)[:400]
    sb.write_csv(os.path.join(args.out_dir, "xfer44_core_pairs.csv"), pair_rows)
    sb.write_csv(os.path.join(args.out_dir, "xfer44_core_events.csv"), event_rows)
    sb.dump(spath, s)
    scache = os.path.join(args.data_dir, "xfer44", "mantlep")
    plots = os.path.join(args.out_dir, "plots")
    os.makedirs(scache, exist_ok=True)
    os.makedirs(plots, exist_ok=True)
    scores, sev, spr = {}, [], []
    try:
        scores, sev, spr = sb.source_step(mp, scache, plots, args.time_budget_min, t0, ev_new,
                                          pairs, s)
    except Exception as ex:  # noqa: BLE001
        traceback.print_exc()
        s["source_error"] = repr(ex)[:400]
    sb.write_csv(os.path.join(args.out_dir, "xfer44_source_events.csv"), sev)
    sb.write_csv(os.path.join(args.out_dir, "xfer44_source_pairs.csv"), spr)
    rows = []
    for st, sc in sorted(scores.items()):
        for (a, b), v in sorted(sc.items()):
            r = dict(station=st, a=a, b=b)
            r.update({k: v.get(k) for k in ("counted", "q", "hit", "d_pair", "n_ref", "reason")})
            rows.append(r)
    sb.write_csv(os.path.join(args.out_dir, "xfer44_source_station_scores.csv"), rows)
    src = sb.source_decisions(scores, [(p["a"], p["b"]) for p in pairs])
    sb.write_csv(os.path.join(args.out_dir, "xfer44_source_decisions.csv"),
                 [dict(a=a, b=b, **v) for (a, b), v in sorted(src.items())])
    prim = "%.1f-%.1f" % zw.BAND
    core = {(r["array"], sb.key(r["a"], r["b"])): r for r in pair_rows if r["band"] == prim}
    table = []
    for p in pairs:
        k = sb.key(p["a"], p["b"])
        row = dict(p)
        for arr in ARRAYS:
            c = core.get((arr, k), {})
            row["label_" + arr] = c.get("label_" + zw.PRIMARY, "not measured")
            row["D_" + arr] = c.get(zw.PRIMARY)
            row["floor_" + arr] = c.get("floor_" + zw.PRIMARY)
        d = src.get(k, {})
        row.update(source=d.get("decision", "untestable"), strict=d.get("strict"),
                   n_stations=d.get("n_stations"), hits=d.get("hits"), median_q=d.get("median_q"))
        table.append(row)
    sb.write_csv(os.path.join(args.out_dir, "xfer44_graded_pairs.csv"), table)
    counts = {}
    for arr in ARRAYS:
        counts[arr] = {lab: sum(1 for r in table if r["label_" + arr] == lab)
                       for lab in ("same", "changed", "nd", "not measured")}
    s.update(window=zw.PRIMARY, band=prim, label_counts=counts,
             source_counts={d: sum(1 for r in table if r["source"] == d)
                            for d in ("S", "N", "inconclusive", "untestable")},
             n_source_stations=len(scores), minutes=round((time.time() - t0) / 60.0, 1),
             finished=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    sb.dump(spath, s)
    print(json.dumps(dict(label_counts=counts, source_counts=s["source_counts"])), flush=True)
    return 0


def sb43_dump(path, s):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default="/data")
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--time-budget-min", type=float, default=300.0)
    ap.add_argument("--list-only", action="store_true")
    ap.add_argument("--grade", action="store_true")
    ap.add_argument("--short-dir", default="")
    ap.add_argument("--long-dir", default="")
    args = ap.parse_args(argv)
    if args.grade:
        g = grade(args.short_dir, args.long_dir)
        os.makedirs(args.out_dir, exist_ok=True)
        with open(os.path.join(args.out_dir, "xfer44_grade.json"), "w", encoding="utf-8") as f:
            json.dump(g, f, indent=1)
        print("PRIMARY", g["primary"]["grade"], flush=True)
        for arr in ARRAYS:
            print(arr, json.dumps({k: v for k, v in g[arr].items() if k != "long_pairs_in_class"}),
                  flush=True)
        return 0
    return measure(args)


if __name__ == "__main__":
    sys.exit(main())
