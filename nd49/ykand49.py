#!/usr/bin/env python3
# ykand49.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""ykand49.py: pre-registration 49 of inner-core-repeaters, the Yellowknife noise-degradation test.

Plan (frozen before this code is run): findings/2026-11-30-prereg49-yka-noise-degradation-plan.md.

Question. At the Yellowknife array (YKA), the 2020-10-08 member of Wang et al.'s (2024) multiplet C
(us6000c6sf, beam SNR 13.65) differs from its four mates in the 3-10 s PKIKP coda (D_c310, median 0.112)
about twice as much as the mates differ from each other (median 0.056), and the mates are 6-9 times
less noisy (beam SNR 78.75-119.33). Is that excess a change in the Earth, or what noise alone does?

Method. Everything is measured by yka.py 0.2.0's analyze_multiplet exactly as in m2measure 0.1.0
(pre-registration 38 arm M, results m2-v1), on the same cached YKA beams, read-only.
 1. Clean rerun of every multiplet; gate: every D_c310 and ok flag of m2-v1 is reproduced (|diff| <= 1e-6).
 2. For a target member b (the noisiest), each higher-SNR mate m is degraded to b's SNR:
        y = k * beam_m + n_r,   k^2 = (snr_b^2 - 1) / (snr_m^2 - snr_b^2),  then y /= rms(y[noise window])
    where n_r is REAL pre-event noise of b's own beam (its -35..-5 s window, 1200 samples): 800-sample
    piece r (start 50 r, r = 0..8) placed over -6..+14 s around the predicted PKIKP and extended by
    mirror reflection. The degraded copy m~r is added to the multiplet as an extra member and measured
    against every real member a (a != b, a != m) in the clean run's frame (same onset; the real members'
    alignments are recomputed and must equal the clean ones).
 3. F = (median D(a, m~) - median D(clean mates)) / (median D(a, b) - median D(clean mates)).
    F >= 0.75 "noise explains"; 0.25 <= F < 0.75 "noise explains part"; F < 0.25 "not noise".
    Primary: multiplet C, target us6000c6sf. Secondary (reported, not graded): A, us6000ittv.
    Report only: the noisiest member of every other multiplet with >= 3 members whose SNR is at most
    half the median SNR of its mates.

Top-level imports are numpy and the standard library; the pinned modules (fetch_pinned.py) are
imported inside run().
"""
import argparse
import csv
import json
import math
import os
import sys
import time
from types import SimpleNamespace

import numpy as np

VERSION = "0.1.0"
FS = 40.0
PRE = 40.0
N = int(round(80.0 * FS))                       # yka.py: (PRE + POST) * FS = 3200
N0, N1 = int((PRE - 35) * FS), int((PRE - 5) * FS)   # yka.py noise window: 200, 1400
SNR_W = (int((PRE - 1) * FS), int((PRE + 6) * FS))   # yka.py process_event snr window: 1560, 1840
KEY = (int((PRE - 6) * FS), int((PRE + 14) * FS))    # where the noise piece sits: 1360, 2160
SUB_LEN = KEY[1] - KEY[0]                        # 800 samples = 20 s
N_REAL = 9
REAL_STEP = 50
C310 = (3.0, 10.0)
GATE_TOL = 1e-6
F_HI, F_LO = 0.75, 0.25
MIN_SNR_RATIO = 1.05                             # a mate must be at least 5% above the target's SNR
REPORT_SNR_FRAC = 0.5                            # report-only targets: SNR <= half the mates' median
PRIMARY = {"C": "us6000c6sf"}
SECONDARY = {"A": "us6000ittv"}
NAN = float("nan")


# ----------------------------------------------------------------------------- pure helpers
def isf(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def truthy(x):
    return x is True or str(x).strip().lower() in ("true", "1", "yes")


def median(v):
    v = sorted(float(x) for x in v)
    n = len(v)
    if n == 0:
        return NAN
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def rms(x):
    x = np.asarray(x, dtype=float)
    return float(np.sqrt(np.mean(x * x))) if len(x) else NAN


def pair_key(a, b):
    return tuple(sorted((str(a), str(b))))


def sym_extend(sub, left, total):
    """Place `sub` at [left, left + len(sub)) of a length-`total` trace and fill the rest by mirror
    reflection (period 2 len(sub)), so the trace has no jumps."""
    sub = np.asarray(sub, dtype=float)
    period = np.concatenate([sub, sub[::-1]])
    idx = (np.arange(total) - left) % len(period)
    return period[idx]


def noise_realization(noise_beam, r):
    """Realization r of real pre-event noise from a beam (its N0:N1 window), length N."""
    seg = np.asarray(noise_beam, dtype=float)[N0:N1]
    start = r * REAL_STEP
    if r < 0 or start + SUB_LEN > len(seg):
        raise ValueError("realization %d does not fit in the %d-sample noise window" % (r, len(seg)))
    return sym_extend(seg[start:start + SUB_LEN], KEY[0], N)


def scale_factor(snr_m, snr_t):
    """k with k^2 = (snr_t^2 - 1) / (snr_m^2 - snr_t^2): scaling a beam of SNR snr_m by k and adding
    unit-RMS noise gives SNR snr_t (beams are in units of their own noise RMS). None if impossible."""
    p_m, p_t = float(snr_m) ** 2 - 1.0, float(snr_t) ** 2 - 1.0
    if not (p_t > 0 and p_m > p_t):
        return None
    return math.sqrt(p_t / (p_m - p_t))


def degrade(beam_m, snr_m, nz, snr_t):
    """-> (y, snr_y, k): beam_m degraded to SNR snr_t with noise trace nz, renormalised as yka.py does."""
    k = scale_factor(snr_m, snr_t)
    if k is None:
        return None, NAN, None
    y = k * np.asarray(beam_m, dtype=float) + np.asarray(nz, dtype=float)
    nb = rms(y[N0:N1])
    if not nb > 0:
        return None, NAN, k
    y = y / nb
    return y, rms(y[SNR_W[0]:SNR_W[1]]), k


def window_snr(beam, off, onset, w, fs=FS):
    """RMS of beam in [onset + w0, onset + w1) s (shifted by round(off) samples) over its noise RMS."""
    b = np.asarray(beam, dtype=float)
    s = int(round(off))
    a, c = onset + int(round(w[0] * fs)) + s, onset + int(round(w[1] * fs)) + s
    if a < 0 or c > len(b) or c <= a:
        return NAN
    nb = rms(b[N0:N1])
    return rms(b[a:c]) / nb if nb > 0 else NAN


def band(F):
    if F is None or not isf(F):
        return None
    if F >= F_HI:
        return "noise explains"
    if F >= F_LO:
        return "noise explains part"
    return "not noise"


def grade_target(clean, syn, b, n_real=N_REAL):
    """clean: [{ev1, ev2, D, ok}] (D = D_c310); syn: [{r, a, mate, D, ok}]. Frozen rule of prereg 49."""
    ok_clean = [r for r in clean if truthy(r["ok"]) and isf(r["D"])]
    obs = [float(r["D"]) for r in ok_clean if b in (r["ev1"], r["ev2"])]
    base = [float(r["D"]) for r in ok_clean if b not in (r["ev1"], r["ev2"])]
    cl = {pair_key(r["ev1"], r["ev2"]): float(r["D"]) for r in ok_clean}
    use = [s for s in syn if s["a"] not in (b, s["mate"]) and s["mate"] != b]
    oks = [s for s in use if truthy(s["ok"]) and isf(s["D"])]
    pred = [float(s["D"]) for s in oks]
    rho = []
    for s in oks:
        k = pair_key(s["a"], s["mate"])
        if k in cl and cl[k] < 1.0:
            rho.append((1.0 - float(s["D"])) / (1.0 - cl[k]))
    out = dict(target=b, n_obs=len(obs), n_base=len(base), n_pred=len(pred), n_pred_possible=len(use),
               med_obs=median(obs), med_base=median(base), med_pred=median(pred), rho_med=median(rho),
               n_rho=len(rho), F=None, grade=None, per_realization=[], frac_same_band=None,
               D_obs_corrected=[], med_obs_corrected=NAN)
    if len(obs) < 2 or len(base) < 2 or len(pred) < max(2, 0.5 * len(use)):
        out["grade"] = "untestable"
        return out
    if isf(out["rho_med"]) and out["rho_med"] > 0:
        out["D_obs_corrected"] = [1.0 - (1.0 - d) / out["rho_med"] for d in obs]
        out["med_obs_corrected"] = median(out["D_obs_corrected"])
    if not out["med_obs"] > out["med_base"]:
        out["grade"] = "no excess to explain"
        return out
    den = out["med_obs"] - out["med_base"]
    out["F"] = (out["med_pred"] - out["med_base"]) / den
    out["grade"] = band(out["F"])
    same = 0
    for r in range(n_real):
        pr = [float(s["D"]) for s in oks if s["r"] == r]
        Fr = (median(pr) - out["med_base"]) / den if len(pr) >= 2 else None
        out["per_realization"].append(dict(r=r, n=len(pr), med_pred=median(pr), F=Fr, band=band(Fr)))
        same += int(band(Fr) == out["grade"])
    out["frac_same_band"] = same / float(n_real)
    return out


def pick_targets(letter, members, snr):
    """[(target, role)] for one multiplet: primary/secondary by name, else report-only rule."""
    if letter in PRIMARY:
        return [(PRIMARY[letter], "primary")] if PRIMARY[letter] in members else []
    if letter in SECONDARY:
        return [(SECONDARY[letter], "secondary")] if SECONDARY[letter] in members else []
    if len(members) < 3:
        return []
    b = min(members, key=lambda m: (snr[m], m))
    others = [snr[m] for m in members if m != b]
    if snr[b] <= REPORT_SNR_FRAC * median(others):
        return [(b, "report")]
    return []


def syn_id(m, r):
    return "%s~r%d" % (m, r)


def split_syn(sid):
    m, r = sid.rsplit("~r", 1)
    return m, int(r)


def syn_records(rows, b, letter):
    """Rows of analyze_multiplet with exactly one synthetic member -> syn records."""
    out = []
    for row in rows:
        e1, e2 = str(row["ev1"]), str(row["ev2"])
        s1, s2 = "~r" in e1, "~r" in e2
        if s1 == s2:
            continue
        sid, a = (e1, e2) if s1 else (e2, e1)
        mate, r = split_syn(sid)
        out.append(dict(mult=letter, target=b, r=r, a=a, mate=mate, D=float(row.get("D_c310", NAN)),
                        ok=bool(truthy(row.get("ok"))), cc_ref=row.get("cc_ref"),
                        snr_dir_syn=row["snr_dir2"] if s2 else row["snr_dir1"],
                        snr_coda_syn=row["snr_coda2"] if s2 else row["snr_coda1"]))
    return out


def read_rows(path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    return []


def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(float(o)) else None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def gate_compare(rows, ref):
    """Clean rows vs m2-v1 rows: every reference pair present, |D_c310 diff| <= GATE_TOL, same ok."""
    ours = {pair_key(r["ev1"], r["ev2"]): r for r in rows}
    n_ref, n_match, worst, bad = 0, 0, 0.0, []
    for r in ref:
        k = pair_key(r["ev1"], r["ev2"])
        n_ref += 1
        o = ours.get(k)
        if o is None:
            bad.append("missing " + "/".join(k))
            continue
        a, b = float(o.get("D_c310", NAN)), float(r.get("D_c310", "nan") or "nan")
        if isf(a) and isf(b):
            d = abs(a - b)
            worst = max(worst, d)
            if d > GATE_TOL:
                bad.append("diff %s %.3g" % ("/".join(k), d))
                continue
        elif isf(a) != isf(b):
            bad.append("finite mismatch " + "/".join(k))
            continue
        if bool(truthy(o.get("ok"))) != bool(truthy(r.get("ok"))):
            bad.append("ok mismatch " + "/".join(k))
            continue
        n_match += 1
    return dict(n_ref=n_ref, n_ours=len(rows), n_match=n_match, max_abs_diff=worst, problems=bad[:20],
                passed=(n_ref == len(rows) and n_match == n_ref))


# ----------------------------------------------------------------------------- run
def run(args):
    t0 = time.time()
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import m2measure as m2  # noqa: E402  pinned a7b58bd (0.1.0)
    import xcorr  # noqa: E402            pinned 7067d4f (v0.8.0)
    import yka  # noqa: E402              pinned 314a42d (0.2.0)
    import yka_repick as rp  # noqa: E402 pinned e17dab8 (0.9.2)
    vers = dict(m2measure=m2.VERSION, yka=yka.VERSION, yka_repick=rp.VERSION, ykand49=VERSION)
    if (m2.VERSION, yka.VERSION, rp.VERSION) != ("0.1.0", "0.2.0", "0.9.2"):
        raise RuntimeError("pinned versions differ: %r" % vers)
    os.makedirs(args.out_dir, exist_ok=True)
    proc_dir = os.path.join(args.data_dir, yka.PROC_TAG)
    base_pick = yka.pick_onset
    s = dict(version=VERSION, versions=vers, started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             proc_dir_exists=os.path.isdir(proc_dir), n_real=N_REAL, real_step=REAL_STEP, sub_len=SUB_LEN,
             f_hi=F_HI, f_lo=F_LO, multiplets={}, gate={}, grades={})
    clean_all, syn_all, mem_rows = [], [], []
    args40 = SimpleNamespace(pair_thr=0.90, min_snr_direct=5.0, min_snr_coda=2.0, max_station_level=40)
    args0 = SimpleNamespace(pair_thr=0.90, min_snr_direct=5.0, min_snr_coda=2.0, max_station_level=0)

    for letter in m2.MEASURED:
        evs = m2.multiplet_events(letter)
        data, missing = {}, []
        for m in sorted(evs, key=lambda i: evs[i]["t"]):
            pp = os.path.join(proc_dir, m + ".npz")
            if os.path.exists(pp):
                data[m] = yka.load_proc(pp)
            else:
                missing.append(m)
        rec = dict(n_members=len(evs), n_cached=len(data), missing=missing)
        # ---- 1. clean rerun, exactly as m2measure's Yka.measure / m0324_check.run_yka
        yka.pick_onset = rp.constrained_picker(xcorr.pick_onset, rp.REPICK_S, record=[])
        try:
            rows, info, fr = yka.analyze_multiplet("Z004", list(data), evs, data, proc_dir, args40)
        except Exception as ex:  # noqa: BLE001  (recorded; the gate then fails for this multiplet)
            rows, info, fr = [], dict(status="exception:" + repr(ex)[:200]), None
        finally:
            yka.pick_onset = base_pick
        ref = read_rows(os.path.join(args.ref_dir, letter, "yka_z004_pairs.csv"))
        g = gate_compare(rows, ref)
        s["gate"][letter] = g
        rec["info"] = {k: v for k, v in info.items()}
        for r in rows:
            clean_all.append(dict(mult=letter, ev1=r["ev1"], ev2=r["ev2"], t1=r["t1"], t2=r["t2"],
                                  D=r.get("D_c310"), ok=bool(r["ok"]), snr_dir1=r["snr_dir1"],
                                  snr_dir2=r["snr_dir2"], snr_coda1=r["snr_coda1"], snr_coda2=r["snr_coda2"]))
        if fr is None:
            rec["status"] = "no frame"
            s["multiplets"][letter] = rec
            continue
        off, flips, onset, mem = fr
        snr = {m: float(data[m]["snr"]) for m in mem}
        for m in mem:
            mem_rows.append(dict(mult=letter, id=m, t=evs[m]["t"], gen=data[m]["gen"], snr=snr[m],
                                 snr_c310=window_snr(data[m]["beam"], off[m], onset, C310),
                                 snr_coda=window_snr(data[m]["beam"], off[m], onset, (1.0, 6.0))))
        rec.update(onset=int(onset), members=list(mem))
        targets = pick_targets(letter, mem, snr)
        rec["targets"] = targets
        clean_rows = [dict(ev1=r["ev1"], ev2=r["ev2"], D=r.get("D_c310"), ok=r["ok"]) for r in rows]
        for b, role in targets:
            syn, frame_ok, achieved = [], True, []
            for r in range(N_REAL):
                nz = noise_realization(data[b]["beam"], r)
                sdata, sevs, sids = dict(data), dict(evs), []
                for m in mem:
                    if m == b or snr[m] < MIN_SNR_RATIO * snr[b]:
                        continue
                    y, snr_y, k = degrade(data[m]["beam"], snr[m], nz, snr[b])
                    if y is None:
                        continue
                    sid = syn_id(m, r)
                    sdata[sid] = dict(data[m], beam=y, snr=snr_y)
                    sevs[sid] = dict(evs[m], id=sid)
                    sids.append(sid)
                    achieved.append(dict(mult=letter, target=b, r=r, mate=m, k=k, snr_target=snr[b], snr_syn=snr_y))
                if not sids:
                    continue
                yka.pick_onset = lambda x, fs, center=None, **kw: onset   # the clean frame's onset
                try:
                    srows, sinfo, sfr = yka.analyze_multiplet("Z004", list(data) + sids, sevs, sdata, proc_dir, args0)
                finally:
                    yka.pick_onset = base_pick
                if sfr is None:
                    frame_ok = False
                    continue
                soff = sfr[0]
                for m in mem:
                    if m not in soff or abs(float(soff[m]) - float(off[m])) > 1e-9:
                        frame_ok = False
                creal = {pair_key(x["ev1"], x["ev2"]): x for x in rows}
                for x in srows:
                    if "~r" in str(x["ev1"]) or "~r" in str(x["ev2"]):
                        continue
                    c = creal.get(pair_key(x["ev1"], x["ev2"]))
                    if c is None or abs(float(x["D_c310"]) - float(c["D_c310"])) > 1e-9:
                        frame_ok = False
                syn += syn_records(srows, b, letter)
            gr = grade_target(clean_rows, syn, b)
            gr.update(role=role, mult=letter, frame_reproduced=frame_ok,
                      snr_target=snr[b], snr_syn_median=median([a["snr_syn"] for a in achieved]),
                      n_mates_degraded=len({a["mate"] for a in achieved}))
            if not g["passed"] or not frame_ok:
                gr["grade_raw"] = gr["grade"]
                gr["grade"] = "not graded: gate failed" if not g["passed"] else "not graded: frame not reproduced"
            s["grades"]["%s:%s" % (letter, b)] = gr
            syn_all += syn
            s.setdefault("achieved", []).extend(achieved)
            print("TARGET", letter, b, role, json.dumps(jsonable(dict(grade=gr["grade"], F=gr["F"],
                  med_obs=gr["med_obs"], med_base=gr["med_base"], med_pred=gr["med_pred"]))), flush=True)
        s["multiplets"][letter] = rec

    s["gate_passed_all"] = all(g["passed"] for g in s["gate"].values())
    prim = s["grades"].get("C:%s" % PRIMARY["C"], {})
    s["decision"] = dict(primary=prim.get("grade"), F=prim.get("F"), frac_same_band=prim.get("frac_same_band"),
                         secondary={k: v.get("grade") for k, v in s["grades"].items() if v.get("role") == "secondary"})
    write_csv(os.path.join(args.out_dir, "nd49_clean_pairs.csv"), clean_all)
    write_csv(os.path.join(args.out_dir, "nd49_syn_pairs.csv"), syn_all)
    write_csv(os.path.join(args.out_dir, "nd49_members.csv"), mem_rows)
    write_csv(os.path.join(args.out_dir, "nd49_achieved_snr.csv"), s.pop("achieved", []))
    s["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    s["minutes"] = round((time.time() - t0) / 60.0, 2)
    with open(os.path.join(args.out_dir, "nd49_summary.json"), "w") as f:
        json.dump(jsonable(s), f, indent=1)
    print("SUMMARY", json.dumps(jsonable(dict(gate_passed_all=s["gate_passed_all"], decision=s["decision"]))),
          flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", required=True, help="m2-v1 data folder (holds yka_proc_v1/), read-only")
    ap.add_argument("--ref-dir", required=True, help="m2-v1 out/yka_runs folder (gate reference), read-only")
    ap.add_argument("--out-dir", required=True)
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
