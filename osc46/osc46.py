# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0.
# Made with AI agents working in MV2's name.
"""osc46 0.1.0 -- pre-registration 46 of inner-core-repeaters.

Question: do periodic (oscillating) inner-core clocks put the measured late-coda states of the
2024 backtracking multiplets in order at both arrays, when no one-turn clock does (prereg 38, arm M)?

Everything except the clock family is m2core 0.1.0, unchanged and imported (pairs, cuts, states,
testability, the within-multiplet date shuffle, drop-one). A periodic clock (P, tpk) puts an event
of decimal-year date t at position cos(2 pi (t - tpk) / P). A unit is ordered by a clock if, sorted by
position (ties by date), each state is one contiguous run (m2core.ordered). Reversing the order keeps
contiguity, and tpk + P/2 reverses it, so tpk in [2000, 2000 + P/2) covers every distinct clock.

Plan: findings/2026-11-29-prereg46-oscillation-plan.md (frozen before any periodic clock was evaluated
on the m2-v1 states). To run from a clone, put m2core/m2core.py next to this file.

Gate: with this module imported, m2core.analyse must reproduce the committed m2-v1 M2a numbers and
every unit's states exactly; otherwise nothing is graded (exit 5)."""
import argparse
import csv
import json
import math
import os
import random
import sys

import m2core

VERSION = "0.1.0"
SEED = 4613
N_SHUFFLES = 1000
P_HOLDS = 0.05
TPK0 = 2000.0
PERIODS = [round(3.0 * 1.05 ** k, 4) for k in range(72)]       # 3.0 .. 95.84 years
FINE_STEP = 0.05                                               # max phase step, fine grid (years)
TEST_STEP = 0.25                                               # max phase step, test grid (years)
BANDS = {                                                      # inclusive period ranges (years)
    "full": (0.0, 1.0e9),
    "W_6yr": (5.0, 8.0),          # Wang & Vidale 2022 six-year oscillation
    "T_20_30yr": (20.0, 30.0),    # Tkalcic et al. 2024 GRL, 20-30 yr alternative period
    "Y_70yr": (55.0, 100.0),      # Yang & Song 2023 multidecadal (~70 yr) oscillation
}
VARIANTS = {                                                   # report-only
    "yka_only": dict(arrays=("YKA",)),
    "ilar_only": dict(arrays=("ILAR",)),
    "without_A": dict(skip_mults=("A",)),
    "without_C": dict(skip_mults=("C",)),
}
GATE_KEYS = ("grade", "n_testable_units", "n_testable_multiplets", "I_fine_nonempty", "noturn_in_I",
             "p_consist", "null_nonempty", "drop_one_robust", "drop_one_breakers", "named_in_I")

_FOLD_POSITION = m2core.position


def position(t, clock):
    """Periodic clocks are ("S", P, tpk); everything else goes to m2core's own position."""
    if clock is not None and len(clock) == 3 and clock[0] == "S":
        return math.cos(2.0 * math.pi * (t - clock[2]) / clock[1])
    return _FOLD_POSITION(t, clock)


m2core.position = position          # m2core.ordered looks position up in its own module globals


def phases(P, step):
    n = int(math.ceil((P / 2.0) / step - 1e-9))
    return [round(TPK0 + j * (P / 2.0) / n, 4) for j in range(n)]


def periodic_clocks(periods, step):
    return [("S", P, tpk) for P in periods for tpk in phases(P, step)]


TEST_CLOCKS = periodic_clocks(PERIODS[::2], TEST_STEP)
FINE_CLOCKS = list(dict.fromkeys(periodic_clocks(PERIODS, FINE_STEP) + TEST_CLOCKS))  # contains the test set


def in_band(clock, band):
    lo, hi = BANDS[band]
    return lo <= clock[1] <= hi


def band_clocks(clocks, band):
    return [c for c in clocks if in_band(c, band)]


def fits(units, times, clocks):
    return [c for c in clocks if all(m2core.ordered(u["items"], times, c) for u in units)]


def any_fit(units, times, clocks):
    for c in clocks:
        if all(m2core.ordered(u["items"], times, c) for u in units):
            return True
    return False


def grade46(n_mult, test_nonempty, p, fine_empty, drop_robust):
    if n_mult < m2core.MIN_MULTIPLETS:
        return "untestable"
    if fine_empty and drop_robust:
        return "broken"
    if test_nonempty and p <= P_HOLDS:
        return "holds"
    if test_nonempty:
        return "fits-not-distinctive"
    return "mixed"


def summarise_periods(clocks):
    by = {}
    for c in clocks:
        by.setdefault(c[1], []).append(c[2])
    return [[P, len(v), min(v), max(v)] for P, v in sorted(by.items())]


def compare_gate(m2a, committed_m2a, unit_rows, committed_rows):
    diffs = [k for k in GATE_KEYS if m2a.get(k) != committed_m2a.get(k)]
    if (m2a.get("I_test") or {}).get("n") != (committed_m2a.get("I_test") or {}).get("n"):
        diffs.append("I_test.n")
    mine = dict(((r["array"], r["mult"]), r["states"]) for r in unit_rows)
    theirs = dict(((r["array"], r["mult"]), r["states"]) for r in committed_rows)
    if mine != theirs:
        diffs.append("unit_states")
    return diffs


def load(pairs_path):
    pairs = m2core.read_pairs(pairs_path)
    times = m2core.event_times(pairs)
    mev = m2core.multiplet_events(pairs)
    cut_i, n_short = m2core.ilar_cut(pairs)
    cuts = {"YKA": m2core.CUT_YKA, "ILAR": cut_i}
    return pairs, times, mev, cuts


def analyse46(pairs, times, mev, cuts, n_shuffles=N_SHUFFLES, seed=SEED,
              test_clocks=None, fine_clocks=None, variants=True):
    test_clocks = test_clocks or TEST_CLOCKS
    fine_clocks = fine_clocks or FINE_CLOCKS
    units = m2core.build_units(pairs, cuts)
    tu = [u for u in units if u["testable"]]
    n_mult = len(set(u["mult"] for u in tu))
    events = sorted(set(e for u in tu for e, _ in u["items"]))
    bt = dict((b, band_clocks(test_clocks, b)) for b in BANDS)
    bf = dict((b, band_clocks(fine_clocks, b)) for b in BANDS)

    i_test = dict((b, fits(tu, times, bt[b])) for b in BANDS)
    i_fine = dict((b, fits(tu, times, bf[b])) for b in BANDS)

    rng = random.Random(seed)
    null_rows, nonempty = [], dict((b, 0) for b in BANDS)
    if tu:
        for k in range(n_shuffles):
            sh = m2core.shuffle_times(times, mev, rng)
            row = {"k": k}
            for b in BANDS:
                row[b] = 1 if any_fit(tu, sh, bt[b]) else 0
                nonempty[b] += row[b]
            null_rows.append(row)
    n_null = len(null_rows)

    bands, drop_rows = {}, []
    for b in BANDS:
        p = (1 + nonempty[b]) / (1.0 + n_null) if n_null else 1.0
        robust, breakers = None, []
        if n_mult >= m2core.MIN_MULTIPLETS and not i_fine[b]:
            drops = m2core.drop_one(pairs, cuts, times, bf[b], events)
            robust = all(d["result"] == "empty" for d in drops)
            breakers = [d["dropped"] for d in drops if d["result"] != "empty"]
            for d in drops:
                drop_rows.append(dict(band=b, dropped=d["dropped"], result=d["result"]))
        bands[b] = dict(
            period_range=list(BANDS[b]), n_test_clocks=len(bt[b]), n_fine_clocks=len(bf[b]),
            I_test_n=len(i_test[b]), I_test_share=round(len(i_test[b]) / float(len(bt[b])), 6) if bt[b] else None,
            I_fine_n=len(i_fine[b]), I_fine_nonempty=bool(i_fine[b]),
            periods_in_I_fine=summarise_periods(i_fine[b]),
            null_nonempty=nonempty[b], null_rate=round(nonempty[b] / float(n_null), 6) if n_null else None,
            p=round(p, 6), drop_one_robust=robust, drop_one_breakers=breakers,
            grade=grade46(n_mult, bool(i_test[b]), p, not i_fine[b], bool(robust)))

    unit_rows = []
    for u in units:
        row = dict(array=u["array"], mult=u["mult"], n_members=u["n_members"], n_states=u["n_states"],
                   testable=u["testable"])
        if u["testable"]:
            for b in BANDS:
                row["share_fine_" + b] = round(len(fits([u], times, bf[b])) / float(len(bf[b])), 6)
        unit_rows.append(row)

    fit_rows = [dict(P=c[1], tpk=c[2], bands=" ".join(b for b in BANDS if b != "full" and in_band(c, b)))
                for c in i_fine["full"]]

    rep = {}
    if variants:
        for name, kw in VARIANTS.items():
            vu = [u for u in m2core.build_units(pairs, cuts, **kw) if u["testable"]]
            vr = dict(n_testable_units=len(vu), n_testable_multiplets=len(set(u["mult"] for u in vu)))
            for b in BANDS:
                it = fits(vu, times, bt[b]) if vu else []
                vr[b] = dict(I_test_share=round(len(it) / float(len(bt[b])), 6) if bt[b] else None,
                             I_fine_nonempty=any_fit(vu, times, bf[b]) if vu else False)
            rep[name] = vr

    res = dict(version=VERSION, m2core_version=m2core.VERSION, seed=seed, n_shuffles=n_null, cuts=cuts,
               n_test_clocks=len(test_clocks), n_fine_clocks=len(fine_clocks),
               n_testable_units=len(tu), n_testable_multiplets=n_mult, bands=bands,
               report_only_variants=rep)
    return res, unit_rows, null_rows, drop_rows, fit_rows


def write_csv(path, rows):
    if not rows:
        with open(path, "w") as f:
            f.write("")
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True, help="results/m2-v1/m2_pairs.csv")
    ap.add_argument("--committed-summary", required=True, help="results/m2-v1/m2core/m2_summary.json")
    ap.add_argument("--committed-units", required=True, help="results/m2-v1/m2core/m2_units.csv")
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--shuffles", type=int, default=N_SHUFFLES)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)

    pairs, times, mev, cuts = load(a.pairs)
    with open(a.committed_summary) as f:
        committed = json.load(f)
    committed_rows = read_csv(a.committed_units)
    g_res, g_units, _, _, _ = m2core.analyse(pairs, n_shuffles=N_SHUFFLES, variants=False)
    diffs = compare_gate(g_res["M2a"], committed["M2a"], g_units, committed_rows)
    if m2core.VERSION != "0.1.0":
        diffs.append("m2core_version")
    gate = dict(passed=not diffs, diffs=diffs, m2core_version=m2core.VERSION,
                one_turn_M2a=dict((k, g_res["M2a"].get(k)) for k in GATE_KEYS))
    print("GATE", json.dumps(gate), flush=True)
    if diffs:
        with open(os.path.join(a.out_dir, "osc46_summary.json"), "w") as f:
            json.dump(dict(version=VERSION, gate=gate, grade="untestable (gate failed)"), f, indent=1)
        return 5

    res, unit_rows, null_rows, drop_rows, fit_rows = analyse46(pairs, times, mev, cuts, n_shuffles=a.shuffles)
    res["gate"] = gate
    with open(os.path.join(a.out_dir, "osc46_summary.json"), "w") as f:
        json.dump(res, f, indent=1)
    write_csv(os.path.join(a.out_dir, "osc46_units.csv"), unit_rows)
    write_csv(os.path.join(a.out_dir, "osc46_null.csv"), null_rows)
    write_csv(os.path.join(a.out_dir, "osc46_drop_one.csv"), drop_rows)
    write_csv(os.path.join(a.out_dir, "osc46_fits.csv"), fit_rows)
    print(json.dumps(dict((b, dict(grade=v["grade"], I_test_n=v["I_test_n"], I_fine_n=v["I_fine_n"], p=v["p"],
                                   null_rate=v["null_rate"], breakers=v["drop_one_breakers"]))
                          for b, v in res["bands"].items())), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
