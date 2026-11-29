#!/usr/bin/env python3
# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name.
"""snr39.py - exploratory noise check of the pre-registration 39 source census (wsc39-v2).

NOT pre-registered. Written on 2026-11-29 after the census was graded (v0.48.0) and after a hand look
at the late-window SNRs of the 17 pairs graded S (findings/2026-11-29-prereg39-snr-check.md). The rules
below were fixed before this job ran; the graded result of pre-registration 39 is not changed by it.

Why: D = 1 - ncc of the 3-10 s mantle-P coda. Additive noise lowers a correlation even when the two
sources are identical, so a member pair recorded with lower SNR than the M03-24 yardstick events at a
station can score a "hit" without any source difference. At IU.LCO the M03-24 events have late SNR
11.6-17.1 while multiplet B's have 2.4-3.8; at GT.LPAZ it is the other way round.

What it does, using only the three public wsc39-v2 tables (pinned commit, no waveforms):
  * rule "graded": the frozen pre-registration 39 station score, re-implemented. It must reproduce
    decision, n_stations, hits, stations and q of every row of wsc39_pairs.csv (checks_ok).
  * rule "floor": a station score counts only if both members' late_snr (multiplet pass) is at least
    the LOWEST late_snr of the station's gated M03-24 reference events.
  * rule "median": the same with the MEDIAN reference late_snr (no member noisier than a typical
    yardstick event).
  * rule "corrected": every D (reference and member pairs) is corrected for additive independent noise:
    late_snr s = rms(signal+noise)/rms(noise) in the D window (mantlep2.py 0.13.0), so the expected
    signal-to-noise power ratio is s^2 - 1 and noise multiplies a correlation by sqrt((s^2-1)/s^2).
    D_c = 1 - (1 - D) * sqrt(f(s1) f(s2)), f(s) = s^2 / (s^2 - 1). q and hits are then computed on D_c.
  Pair decision, multiplet verdict and census headline use the frozen pre-registration 39 rules.
  Report only, per station: median observed reference D vs the median D that noise alone predicts.

Standard library only.
"""

import argparse
import csv
import io
import json
import math
import os
import statistics
import sys
import time
import urllib.request

VERSION = "0.1.0"

REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/"
COMMIT = "eb9411207bf73091b05746dcb04c2ee8bb1ee3dd"   # v0.49.0; results/wsc39-v2/ as graded
SRC = REPO_RAW + COMMIT + "/results/wsc39-v2/"
EVENTS_CSV = "wsc39_events.csv"
MP_CSV = "wsc39_mantlep_pairs.csv"
PAIRS_CSV = "wsc39_pairs.csv"

EVENTS_HEADER = ["station", "event", "date", "dist_deg", "status", "loc", "response_removed",
                 "raw_snr", "snr", "late_snr", "align_lag_s", "align_cc", "gated", "pass"]
MP_HEADER = ["station", "ev1", "ev2", "cc_direct", "D_early", "D_late", "group1", "group2",
             "gated_ok", "pass"]
PAIRS_HEADER = ["multiplet", "wang_1", "wang_2", "id_1", "id_2", "date_1", "date_2", "decision",
                "n_stations", "hits", "cat_sep_km", "cat_ddepth_km", "graded", "stations", "q"]

HIT_Q = 0.93
MIN_REF_PAIRS = 10
MIN_STATIONS = 3
REF = "ref"
GRADED = ("A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "N", "O", "P")
CONTROL = "I"
RULES = ("graded", "floor", "median", "corrected")
EXPECTED_GRADED_ODD = ["B", "D", "E", "F", "G", "K", "N"]   # prereg 39 as graded (v0.48.0)
# zw35g2-v1 / prereg 39 replication of multiplet F: 2005-06-10, 2012-12-03, 2022-05-19
F_PAIRS = {("usp000dsnt", "usp000jwcf"): "S", ("us6000hm6g", "usp000dsnt"): "N",
           ("us6000hm6g", "usp000jwcf"): "S"}
NAN = float("nan")


# ----------------------------------------------------------------------------- helpers
def isf(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def key(a, b):
    return (a, b) if a <= b else (b, a)


def read_csv_text(text, header, name):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("%s: empty" % name)
    got = [h.strip() for h in rows[0]]
    if got != header:
        raise ValueError("%s: header %r does not match %r" % (name, got, header))
    out = []
    for r in rows[1:]:
        if not r:
            continue
        out.append(dict(zip(header, [c.strip() for c in r])))
    return out


def noise_factor(s):
    """f(s) = s^2 / (s^2 - 1) for late_snr s = rms(signal+noise)/rms(noise); nan if s <= 1."""
    if not isf(s):
        return NAN
    s = float(s)
    if s <= 1.0:
        return NAN
    return s * s / (s * s - 1.0)


def corrected_D(d, s1, s2):
    f1, f2 = noise_factor(s1), noise_factor(s2)
    if not (isf(d) and isf(f1) and isf(f2)):
        return NAN
    return 1.0 - (1.0 - float(d)) * math.sqrt(f1 * f2)


def noise_only_D(s1, s2):
    """D expected for two identical sources recorded with late SNRs s1 and s2."""
    f1, f2 = noise_factor(s1), noise_factor(s2)
    if not (isf(f1) and isf(f2)):
        return NAN
    return 1.0 - 1.0 / math.sqrt(f1 * f2)


def median_or_nan(xs):
    xs = [float(x) for x in xs if isf(x)]
    return statistics.median(xs) if xs else NAN


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs, ys):
    pts = [(float(x), float(y)) for x, y in zip(xs, ys) if isf(x) and isf(y)]
    if len(pts) < 3:
        return NAN
    rx, ry = ranks([p[0] for p in pts]), ranks([p[1] for p in pts])
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 0 else NAN


# ----------------------------------------------------------------------------- frozen prereg 39 rules
def decide(hits, n_min=MIN_STATIONS):
    n = len(hits)
    h = sum(1 for x in hits if x)
    if n < n_min:
        return "untestable", h
    if h >= int(math.ceil(n / 2.0)):
        return "S", h
    if h <= max(1, int(math.floor(0.2 * n))):
        return "N", h
    return "inconclusive", h


def multiplet_verdict(decisions):
    vals = list(decisions.values())
    testable = [d for d in vals if d != "untestable"]
    if any(d == "S" for d in vals):
        return "odd"
    if not testable:
        return "untestable"
    n_n = sum(1 for d in testable if d == "N")
    if 3 * n_n >= 2 * len(testable):
        return "clean"
    return "unresolved"


def census(verdicts, graded=GRADED):
    v = [verdicts.get(k, "untestable") for k in graded]
    counts = {x: sum(1 for y in v if y == x) for x in ("odd", "clean", "unresolved", "untestable")}
    testable = counts["odd"] + counts["clean"] + counts["unresolved"]
    if testable < 5:
        head = "untestable"
    elif counts["odd"] <= 1:
        head = "source-clean"
    elif counts["odd"] >= 3 and 4 * counts["odd"] >= testable:
        head = "source problems common"
    else:
        head = "some source problems"
    return head, counts, testable


def control_status(verdict):
    return {"odd": "passed", "clean": "failed"}.get(verdict, "inconclusive")


# ----------------------------------------------------------------------------- indexing and scoring
def index_events(ev_rows):
    """{(station, pass): {event: (gated, late_snr)}}"""
    out = {}
    for r in ev_rows:
        ls = float(r["late_snr"]) if isf(r["late_snr"]) else NAN
        out.setdefault((r["station"], r["pass"]), {})[r["event"]] = (r["gated"] == "True", ls)
    return out


def index_pair_D(mp_rows):
    """{(station, pass): {(ev1, ev2) sorted: D_late}}"""
    out = {}
    for r in mp_rows:
        if isf(r["D_late"]):
            out.setdefault((r["station"], r["pass"]), {})[key(r["ev1"], r["ev2"])] = float(r["D_late"])
    return out


def reference(station, ev_idx, d_idx):
    evs = ev_idx.get((station, REF), {})
    gated = sorted(e for e, (g, _) in evs.items() if g)
    D = d_idx.get((station, REF), {})
    pairs = []
    for i in range(len(gated)):
        for j in range(i + 1, len(gated)):
            k = key(gated[i], gated[j])
            if k in D:
                pairs.append((D[k], evs[gated[i]][1], evs[gated[j]][1]))
    snrs = [evs[e][1] for e in gated if isf(evs[e][1])]
    return dict(pairs=pairs, n_events=len(gated),
                snr_min=min(snrs) if snrs else NAN, snr_median=median_or_nan(snrs))


def score(rule, ref, evs, D, a, c):
    """One station score of member pair (a, c) under a rule; None if not counted."""
    ga, sa = evs.get(a, (False, NAN))
    gc, sc = evs.get(c, (False, NAN))
    if not (ga and gc):
        return None
    k = key(a, c)
    if k not in D:
        return None
    d = D[k]
    if len(ref["pairs"]) < MIN_REF_PAIRS:
        return None
    if rule == "graded":
        vals = [v for v, _, _ in ref["pairs"]]
    elif rule in ("floor", "median"):
        thr = ref["snr_min"] if rule == "floor" else ref["snr_median"]
        if not (isf(sa) and isf(sc) and isf(thr)):
            return None
        if sa < thr or sc < thr:
            return None
        vals = [v for v, _, _ in ref["pairs"]]
    elif rule == "corrected":
        vals = [corrected_D(v, s1, s2) for v, s1, s2 in ref["pairs"]]
        vals = [v for v in vals if isf(v)]
        if len(vals) < MIN_REF_PAIRS:
            return None
        d = corrected_D(d, sa, sc)
        if not isf(d):
            return None
    else:
        raise ValueError("unknown rule %r" % rule)
    q = sum(1 for v in vals if v < d) / float(len(vals))
    return dict(q=q, hit=bool(q >= HIT_Q - 1e-12), d=d)


def grade_all(ev_rows, mp_rows, pair_rows):
    ev_idx = index_events(ev_rows)
    d_idx = index_pair_D(mp_rows)
    stations = sorted({r["station"] for r in ev_rows})
    refs = {st: reference(st, ev_idx, d_idx) for st in stations}
    results = {rule: [] for rule in RULES}
    for pr in pair_rows:
        m, a, c = pr["multiplet"], pr["id_1"], pr["id_2"]
        for rule in RULES:
            sts, qs, hits = [], [], []
            for st in stations:
                sc = score(rule, refs[st], ev_idx.get((st, m), {}), d_idx.get((st, m), {}), a, c)
                if sc is None:
                    continue
                sts.append(st)
                qs.append(round(sc["q"], 4))
                hits.append(sc["hit"])
            dec, h = decide(hits)
            results[rule].append(dict(multiplet=m, id_1=a, id_2=c, date_1=pr["date_1"],
                                      date_2=pr["date_2"], decision=dec, n_stations=len(hits),
                                      hits=h, stations=sts, q=qs))
    return refs, results


def reproduction(pair_rows, graded_rows):
    bad = []
    for pr, g in zip(pair_rows, graded_rows):
        want_st = pr["stations"].split() if pr["stations"] else []
        want_q = [float(x) for x in pr["q"].split()] if pr["q"] else []
        ok = (g["decision"] == pr["decision"]
              and g["n_stations"] == int(pr["n_stations"] or 0)
              and g["hits"] == int(pr["hits"] or 0)
              and g["stations"] == want_st
              and len(g["q"]) == len(want_q)
              and all(abs(x - y) <= 1.5e-4 for x, y in zip(g["q"], want_q)))
        if not ok:
            bad.append(dict(multiplet=pr["multiplet"], pair="%s-%s" % (pr["id_1"], pr["id_2"]),
                            want=[pr["decision"], pr["n_stations"], pr["hits"], pr["stations"]],
                            got=[g["decision"], g["n_stations"], g["hits"], " ".join(g["stations"])]))
    if len(pair_rows) != len(graded_rows):
        bad.append(dict(error="row count %d vs %d" % (len(pair_rows), len(graded_rows))))
    return bad


def summarise_rule(rows):
    by = {}
    for r in rows:
        by.setdefault(r["multiplet"], {})[key(r["id_1"], r["id_2"])] = r["decision"]
    verdicts = {m: multiplet_verdict(d) for m, d in sorted(by.items())}
    head, counts, testable = census(verdicts)
    ctrl = control_status(verdicts.get(CONTROL, "untestable"))
    graded_rows = [r for r in rows if r["multiplet"] in GRADED]
    pair_counts = {x: sum(1 for r in graded_rows if r["decision"] == x)
                   for x in ("S", "N", "inconclusive", "untestable")}
    s_pairs = ["%s %s/%s" % (r["multiplet"], r["date_1"], r["date_2"])
               for r in graded_rows if r["decision"] == "S"]
    f_rep = {}
    for k, want in F_PAIRS.items():
        got = by.get("F", {}).get(key(*k))
        f_rep["%s-%s" % k] = dict(zw35g2=want, here=got, agree=(got == want))
    return dict(headline=head + (" [positive control failed]" if ctrl == "failed" else ""),
                counts=counts, n_testable=testable,
                odd=[m for m in GRADED if verdicts.get(m) == "odd"],
                clean=[m for m in GRADED if verdicts.get(m) == "clean"],
                verdicts=verdicts, positive_control=dict(multiplet=CONTROL,
                verdict=verdicts.get(CONTROL), status=ctrl),
                pair_counts_graded=pair_counts, s_pairs=s_pairs, f_replication=f_rep)


def station_noise(refs):
    rows = []
    for st, ref in sorted(refs.items()):
        if len(ref["pairs"]) < MIN_REF_PAIRS:
            continue
        obs = [v for v, _, _ in ref["pairs"]]
        pred = [noise_only_D(s1, s2) for _, s1, s2 in ref["pairs"]]
        corr = [corrected_D(v, s1, s2) for v, s1, s2 in ref["pairs"]]
        corr_f = [x for x in corr if isf(x)]
        rows.append(dict(station=st, n_ref_events=ref["n_events"], n_ref_pairs=len(obs),
                         late_snr_min=ref["snr_min"], late_snr_median=ref["snr_median"],
                         median_D_obs=median_or_nan(obs), median_D_noise_only=median_or_nan(pred),
                         median_D_corrected=median_or_nan(corr_f),
                         share_corrected_below_0=(sum(1 for x in corr_f if x < 0) / float(len(corr_f))
                                                  if corr_f else NAN)))
    return rows


def clean(o):
    if isinstance(o, float):
        return round(o, 6) if math.isfinite(o) else None
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


# ----------------------------------------------------------------------------- I/O
def fetch(url, tries=4, wait=10):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # network errors are retried, then reported
            last = e
            time.sleep(wait * (i + 1))
    raise RuntimeError("fetch failed: %s: %s" % (url, last))


def load(name, data_dir):
    if data_dir:
        p = os.path.join(data_dir, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                return fh.read()
    return fetch(SRC + name)


def run(args):
    os.makedirs(args.out_dir, exist_ok=True)
    ev_rows = read_csv_text(load(EVENTS_CSV, args.data_dir), EVENTS_HEADER, EVENTS_CSV)
    mp_rows = read_csv_text(load(MP_CSV, args.data_dir), MP_HEADER, MP_CSV)
    pair_rows = read_csv_text(load(PAIRS_CSV, args.data_dir), PAIRS_HEADER, PAIRS_CSV)
    refs, results = grade_all(ev_rows, mp_rows, pair_rows)
    bad = reproduction(pair_rows, results["graded"])
    rules = {rule: summarise_rule(results[rule]) for rule in RULES}
    graded_odd_ok = rules["graded"]["odd"] == EXPECTED_GRADED_ODD
    noise = station_noise(refs)
    rho = spearman([r["median_D_obs"] for r in noise], [r["median_D_noise_only"] for r in noise])
    checks_ok = bool(pair_rows) and not bad and graded_odd_ok
    summary = dict(
        what="Exploratory noise check of the pre-registration 39 source census (wsc39-v2). Not "
             "pre-registered; the graded result is unchanged. Made by AI agents working in MV2's name "
             "(MV2, Munim, Inc.); not checked by a human expert. Code Apache-2.0, data CC BY 4.0.",
        version=VERSION, source_commit=COMMIT, checks_ok=checks_ok,
        reproduction=dict(rows=len(pair_rows), mismatches=len(bad), first_mismatches=bad[:10],
                          graded_odd_matches_v0_48_0=graded_odd_ok),
        rules=rules,
        station_noise_report_only=dict(
            spearman_median_D_obs_vs_noise_only=rho, stations=noise,
            note="median_D_noise_only = median over the station's gated M03-24 reference pairs of "
                 "1 - 1/sqrt(f(s1) f(s2)), the D two identical sources would show from noise alone."))
    with open(os.path.join(args.out_dir, "snr39_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(clean(summary), fh, indent=1)
    with open(os.path.join(args.out_dir, "snr39_pair_rules.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rule", "multiplet", "id_1", "id_2", "date_1", "date_2", "decision",
                    "n_stations", "hits", "stations", "q"])
        for rule in RULES:
            for r in results[rule]:
                w.writerow([rule, r["multiplet"], r["id_1"], r["id_2"], r["date_1"], r["date_2"],
                            r["decision"], r["n_stations"], r["hits"], " ".join(r["stations"]),
                            " ".join("%.4f" % x for x in r["q"])])
    with open(os.path.join(args.out_dir, "snr39_station_noise.csv"), "w", newline="",
              encoding="utf-8") as fh:
        cols = ["station", "n_ref_events", "n_ref_pairs", "late_snr_min", "late_snr_median",
                "median_D_obs", "median_D_noise_only", "median_D_corrected", "share_corrected_below_0"]
        w = csv.writer(fh)
        w.writerow(cols)
        for r in noise:
            w.writerow([r[c] if not isinstance(r[c], float) else
                        ("%.6f" % r[c] if math.isfinite(r[c]) else "") for c in cols])
    for rule in RULES:
        s = rules[rule]
        print("%-9s headline=%s odd=%s counts=%s control=%s" % (rule, s["headline"], "".join(s["odd"]),
              s["counts"], s["positive_control"]["status"]))
    print("checks_ok=%s mismatches=%d spearman=%s" % (checks_ok, len(bad), rho))
    return 0 if checks_ok else 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--data-dir", default="")
    args = ap.parse_args(argv)
    try:
        return run(args)
    except Exception as e:
        os.makedirs(args.out_dir, exist_ok=True)
        with open(os.path.join(args.out_dir, "snr39_summary.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(checks_ok=False, error="%s: %s" % (type(e).__name__, e), version=VERSION), fh)
        raise


if __name__ == "__main__":
    sys.exit(main())
