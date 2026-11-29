#!/usr/bin/env python3
# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""kz45 0.1.0 -- Pre-registration 45.

Does the raw-trace lean toward the inner-core turn-back clock at the Kazakh arrays survive a
signal-to-noise control, and is it more than one earthquake family?

Input: kzsim-v1's kzsim_pairs.csv (pairs of South Sandwich repeating earthquakes measured at
MKAR, BVAR, KKAR, ABKAR; D_raw = 1 - cc in the +3..+10 s PKIKP coda without response removal)
and arcsim-v1's arcsim_pairs.csv (one report-only check of D against D_raw at ARCES).
Pure Python 3, no third-party packages. Plan: findings/2026-11-29-prereg45-kazakh-snr-plan.md.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import random
import sys
import time
import urllib.request

VERSION = "0.1.0"
REPO_RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/"
PLAN_URL = REPO_RAW + "findings/2026-11-29-prereg45-kazakh-snr-plan.md"
PLAN_MARK = b"Pre-registration 45"
KZ_PAIRS_URL = REPO_RAW + "results/kzsim-v1/kzsim_pairs.csv"
ARC_PAIRS_URL = REPO_RAW + "results/arcsim-v1/arcsim_pairs.csv"
UA = "kz45/0.1.0 (MV2, Munim, Inc.; mv2@munimtech.com)"

TURN, RATIO = 2008.5, 2.5          # Wang et al. (2024) one-turn clock, as arcsim 0.1.0
N_BOOT = 2000
F_SIG = 0.95
MIN_PAIRS, MIN_MULTS = 20, 4       # arcsim's feasibility counts
PRIMARY = ("MKAR", "KKAR", "ABKAR")
ALL_ARRAYS = ("MKAR", "BVAR", "KKAR", "ABKAR")
SNR_GATE = 4.0                     # report only
ANCHOR = "718"
MID = ("734", "742")
LATE = ("848", "854", "859", "x2024")
# kzsim-v1 report-only values this job must reproduce (kzsim_summary.json, arrays.<A>.report_only.Q_D_raw)
KZSIM_Q_RAW = {"MKAR": (40, 0.1628517823639775, 0.804), "BVAR": (27, 0.46886446886446886, 1.0),
               "KKAR": (44, 0.08146582100070471, 0.823), "ABKAR": (33, 0.1517379679144385, 0.933)}
# kzsim-v1 pilot flags (arrays.<A>.pilot_feasibility.m0324_replication_feasible)
M0324_FEASIBLE = {"MKAR": True, "BVAR": True, "KKAR": True, "ABKAR": False}
NAN = float("nan")


# ----------------------------------------------------------------------------- statistics
def finite(x):
    return isinstance(x, float) and math.isfinite(x)


def clock(t, turn=TURN, ratio=RATIO):
    return t if t <= turn else turn - (t - turn) / ratio


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def pearson(x, y):
    n = len(x)
    if n < 3 or n != len(y):
        return NAN
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 0 or syy <= 0:
        return NAN
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sxx * syy)


def spearman(x, y):
    if len(x) < 3:
        return NAN
    return pearson(ranks(list(x)), ranks(list(y)))


def partial_r(a, b, z):
    """Pearson partial correlation of a and b given z (inputs already ranked -> partial Spearman)."""
    rab, raz, rbz = pearson(a, b), pearson(a, z), pearson(b, z)
    if not (finite(rab) and finite(raz) and finite(rbz)):
        return NAN
    den = (1.0 - raz * raz) * (1.0 - rbz * rbz)
    if den <= 0:
        return NAN
    return (rab - raz * rbz) / math.sqrt(den)


def cols(ps):
    d = [p["D"] for p in ps]
    dt = [abs(p["t2"] - p["t1"]) for p in ps]
    dc = [abs(clock(p["t2"]) - clock(p["t1"])) for p in ps]
    s = [min(p["snr1"], p["snr2"]) for p in ps]
    return d, dc, dt, s


def q_raw(ps):
    """arcsim's Q = rho(D, |dclock|) - rho(D, |dt|)."""
    if len(ps) < 3:
        return NAN, NAN, NAN
    d, dc, dt, _s = cols(ps)
    rc, rt = spearman(d, dc), spearman(d, dt)
    return rc - rt, rc, rt


def q_partial(ps):
    """Q with the smaller event SNR of each pair partialled out of both rank correlations."""
    if len(ps) < 4:
        return NAN
    d, dc, dt, s = cols(ps)
    rd, rc, rt, rs = ranks(d), ranks(dc), ranks(dt), ranks(s)
    pc, pt = partial_r(rd, rc, rs), partial_r(rd, rt, rs)
    return pc - pt if finite(pc) and finite(pt) else NAN


def rho_snr(ps):
    if len(ps) < 3:
        return NAN
    d, _dc, _dt, s = cols(ps)
    return spearman(d, s)


def group(ps):
    g = {}
    for p in ps:
        g.setdefault(p["mult"], []).append(p)
    return g


def shares(vals):
    f = [v for v in vals if finite(v)]
    if not f:
        return NAN, NAN, 0
    return sum(1 for v in f if v > 0) / len(f), sum(1 for v in f if v < 0) / len(f), len(f)


def single_boot(ps, func, n=N_BOOT, seed=0):
    """arcsim 0.1.0's whole-multiplet bootstrap, reproduced exactly."""
    g = group(ps)
    names = sorted(g)
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        pooled = []
        for _k in range(len(names)):
            pooled.extend(g[rng.choice(names)])
        out.append(func(pooled))
    return out


def mean_finite(vals):
    f = [v for v in vals if finite(v)]
    return sum(f) / len(f) if f else NAN


def mean_stat(by_arr, arrays, func, drop=None):
    return mean_finite([func([p for p in by_arr[a] if p["mult"] != drop]) for a in arrays])


def joint_boot(by_arr, arrays, func, n=N_BOOT, seed=0):
    """Resample multiplet names once per replicate and apply the same draw at every array
    (the arrays record the same earthquakes); statistic = mean over arrays of func."""
    groups = {a: group(by_arr[a]) for a in arrays}
    names = sorted(set().union(*[set(groups[a]) for a in arrays])) if arrays else []
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        draws = [rng.choice(names) for _k in range(len(names))]
        vals = []
        for a in arrays:
            pooled = []
            for nm in draws:
                pooled.extend(groups[a].get(nm, []))
            vals.append(func(pooled))
        out.append(mean_finite(vals))
    return out


def eligible(ps):
    return len(ps) >= MIN_PAIRS and len(group(ps)) >= MIN_MULTS


def headline(n_qual, mqp, fpp, fnp, mq, fpq):
    """Plan section 4."""
    if n_qual < 2 or not finite(mqp):
        return "untestable"
    if mqp > 0 and fpp >= F_SIG:
        return "survives SNR control"
    if mqp < 0 and fnp >= F_SIG:
        return "monotone"
    if finite(mq) and mq > 0 and fpq >= F_SIG:
        return "SNR-explained"
    return "unresolved"


def family_label(head, loo):
    """Plan section 5: only meaningful when the headline is 'survives SNR control'."""
    if head != "survives SNR control":
        return "not applicable"
    bad = sorted(k for k, v in loo.items() if not (finite(v) and v > 0))
    return "not one family" if not bad else "leans on " + ",".join(bad)


def grade_m0324(dmap, feasible):
    """arcsim 0.1.0 section 6 rule, applied to D_raw (report only)."""
    def key(a, b):
        return tuple(sorted((a, b)))
    late = [dmap[key(ANCHOR, e)] for e in LATE if finite(dmap.get(key(ANCHOR, e), NAN))]
    mid = [dmap[key(ANCHOR, e)] for e in MID if finite(dmap.get(key(ANCHOR, e), NAN))]
    if not feasible or len(late) < 2 or len(mid) < 1:
        return "untestable", late, mid
    if max(late) < min(mid):
        return "repeats", late, mid
    if min(late) > max(mid):
        return "reversed", late, mid
    return "mixed", late, mid


# ----------------------------------------------------------------------------- input
def fnum(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return NAN
    return v if math.isfinite(v) else NAN


def parse_pairs(text, dkey="D_raw"):
    """-> (general: {array: [pair]}, every row with finite dkey: {array: [pair]})."""
    gen, allp = {}, {}
    for r in csv.DictReader(io.StringIO(text)):
        p = {"array": r["array"], "mult": r["mult"], "ev1": r["ev1"], "ev2": r["ev2"],
             "t1": fnum(r["t1"]), "t2": fnum(r["t2"]), "D": fnum(r.get(dkey)),
             "D_corr": fnum(r.get("D")), "D_rawcol": fnum(r.get("D_raw")),
             "snr1": fnum(r["snr1"]), "snr2": fnum(r["snr2"]), "in_wang": r["in_wang"] == "True",
             "straddles": r.get("straddles_change") == "True"}
        if not (finite(p["D"]) and finite(p["t1"]) and finite(p["t2"])):
            continue
        allp.setdefault(p["array"], []).append(p)
        if p["in_wang"] and finite(p["snr1"]) and finite(p["snr2"]):
            gen.setdefault(p["array"], []).append(p)
    return gen, allp


def fetch(url, tries=4, wait=10):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                if r.status == 200:
                    return r.read()
        except Exception as ex:  # noqa: BLE001
            print("fetch error", url, repr(ex)[:200], flush=True)
        if k + 1 < tries:
            time.sleep(wait)
    return None


def jsonable(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    return o


# ----------------------------------------------------------------------------- analysis
def analyse(kz_text, arc_text=None, plan_public=True):
    gen, allp = parse_pairs(kz_text, "D_raw")
    for a in ALL_ARRAYS:
        gen.setdefault(a, [])
        allp.setdefault(a, [])
    s = {"version": VERSION, "plan_public": plan_public}

    # checks: reproduce kzsim-v1's report-only Q_D_raw and its bootstrap share
    checks, ok = {}, True
    for a in ALL_ARRAYS:
        n0, q0, f0 = KZSIM_Q_RAW[a]
        q = q_raw(gen[a])[0]
        fp = shares(single_boot(gen[a], lambda ps: q_raw(ps)[0], N_BOOT, 0))[0]
        good = len(gen[a]) == n0 and finite(q) and abs(q - q0) < 1e-6 and finite(fp) and abs(fp - f0) <= 0.002
        checks[a] = {"n": len(gen[a]), "Q_raw": q, "f_pos": fp, "expected": [n0, q0, f0], "ok": good}
        ok = ok and good
    s["checks"] = checks
    s["checks_ok"] = ok

    # primary (plan sections 3-5)
    qual = [a for a in PRIMARY if eligible(gen[a])]
    mqp = mean_stat(gen, qual, q_partial) if qual else NAN
    mq = mean_stat(gen, qual, lambda ps: q_raw(ps)[0]) if qual else NAN
    bqp = joint_boot(gen, qual, q_partial, N_BOOT, 0) if qual else []
    bq = joint_boot(gen, qual, lambda ps: q_raw(ps)[0], N_BOOT, 0) if qual else []
    fpp, fnp, nfp = shares(bqp)
    fpq, fnq, nfq = shares(bq)
    head = headline(len(qual), mqp, fpp, fnp, mq, fpq)
    fams = sorted(set().union(*[set(group(gen[a])) for a in qual])) if qual else []
    loo = {f: mean_stat(gen, qual, q_partial, drop=f) for f in fams}
    fam = family_label(head, loo)
    if not plan_public:
        head, fam = "not graded: plan not public at start", "not graded"
    if not ok and plan_public:
        head, fam = "not graded: checks failed", "not graded"
    s["primary"] = {"arrays_qualified": qual, "mean_Q_partial": mqp, "f_pos": fpp, "f_neg": fnp,
                    "n_boot_finite": nfp, "mean_Q_raw": mq, "f_pos_raw": fpq, "f_neg_raw": fnq,
                    "headline": head, "family": fam, "loo_mean_Q_partial": loo}

    # report only (plan section 6)
    rep = {}
    for a in ALL_ARRAYS:
        ps = gen[a]
        gate = [p for p in ps if min(p["snr1"], p["snr2"]) >= SNR_GATE]
        qr = q_raw(ps)
        dmap = {tuple(sorted((p["ev1"], p["ev2"]))): p["D"] for p in allp[a]}
        mg, late, mid = grade_m0324(dmap, M0324_FEASIBLE[a])
        fa = sorted(group(ps))
        rep[a] = {"n_pairs": len(ps), "n_multiplets": len(fa), "eligible": eligible(ps),
                  "Q_raw": qr[0], "rho_dclock": qr[1], "rho_dt": qr[2],
                  "Q_partial": q_partial(ps),
                  "Q_partial_boot": dict(zip(("f_pos", "f_neg", "n"),
                                             shares(single_boot(ps, q_partial, N_BOOT, 0)))),
                  "rho_D_minsnr": rho_snr(ps),
                  "snr_gate": {"min_snr": SNR_GATE, "n_pairs": len(gate), "n_multiplets": len(group(gate)),
                               "Q_raw": q_raw(gate)[0]},
                  "loo_Q_raw": {f: q_raw([p for p in ps if p["mult"] != f])[0] for f in fa},
                  "loo_Q_partial": {f: q_partial([p for p in ps if p["mult"] != f]) for f in fa},
                  "m0324_raw": {"grade": mg, "late_D": late, "mid_D": mid}}
    rep["all_four_mean"] = {"mean_Q_partial": mean_stat(gen, list(ALL_ARRAYS), q_partial),
                            "mean_Q_raw": mean_stat(gen, list(ALL_ARRAYS), lambda ps: q_raw(ps)[0])}
    b4 = joint_boot(gen, list(ALL_ARRAYS), q_partial, N_BOOT, 0)
    rep["all_four_mean"]["f_pos"], rep["all_four_mean"]["f_neg"], _ = shares(b4)
    if arc_text:
        _g, arc_all = parse_pairs(arc_text, "D_raw")
        both = [p for p in arc_all.get("ARCES", []) if finite(p["D_corr"]) and finite(p["D_rawcol"])]
        nost = [p for p in both if not p["straddles"]]
        rep["arces_D_vs_D_raw"] = {
            "n_all": len(both), "spearman_all": spearman([p["D_corr"] for p in both], [p["D_rawcol"] for p in both]),
            "n_no_change": len(nost),
            "spearman_no_change": spearman([p["D_corr"] for p in nost], [p["D_rawcol"] for p in nost])}
    s["report_only"] = rep
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="", help="local kzsim_pairs.csv (default: fetch from the repo)")
    ap.add_argument("--arces", default="", help="local arcsim_pairs.csv (default: fetch from the repo)")
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--assume-public", action="store_true", help="skip the plan check (local testing only)")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if a.assume_public:
        public = True
    else:
        public = False
        for _k in range(30):           # the plan is committed right after the run that wrote it
            body = fetch(PLAN_URL, tries=2, wait=5)
            public = bool(body) and PLAN_MARK in body
            if public:
                break
            time.sleep(60)
    print("plan public:", public, flush=True)
    kz = open(a.pairs, "rb").read() if a.pairs else fetch(KZ_PAIRS_URL)
    arc = open(a.arces, "rb").read() if a.arces else fetch(ARC_PAIRS_URL)
    if not kz:
        print("could not read kzsim_pairs.csv", flush=True)
        return 2
    s = analyse(kz.decode("utf-8"), arc.decode("utf-8") if arc else None, public)
    s["started"] = started
    s["inputs_sha256"] = {"kzsim_pairs.csv": hashlib.sha256(kz).hexdigest(),
                          "arcsim_pairs.csv": hashlib.sha256(arc).hexdigest() if arc else None}
    s["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(a.out_dir, "kz45_summary.json"), "w") as f:
        json.dump(jsonable(s), f, indent=1)
    for arr, c in s["checks"].items():
        print("check", arr, json.dumps(jsonable(c)), flush=True)
    print("checks_ok=%s" % s["checks_ok"], flush=True)
    for arr in ALL_ARRAYS:
        r = s["report_only"][arr]
        print("array %s n=%d Q_raw=%s Q_partial=%s rho_D_minsnr=%s m0324_raw=%s" % (
            arr, r["n_pairs"], r["Q_raw"], r["Q_partial"], r["rho_D_minsnr"], r["m0324_raw"]["grade"]), flush=True)
    print("PRIMARY", json.dumps(jsonable(s["primary"])), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
