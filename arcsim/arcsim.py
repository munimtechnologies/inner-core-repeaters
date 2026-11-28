#!/usr/bin/env python3
# arcsim 0.1.0 -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Pre-registration 41: do South Sandwich repeating-earthquake pairs recorded at the
Arctic arrays SPITS (Svalbard) and ARCES (northern Norway) change and come back the
way a rigid inner core that turned around about 2008.5 predicts?

Plan (frozen before any waveform comparison at these arrays):
findings/2026-11-28-prereg41-arctic-similarity-plan.md in
github.com/munimtechnologies/inner-core-repeaters.

Detection and the testability rules are arcpilot 0.1.0's, imported unchanged from the
pinned commit (fetch_pinned.py). For each detected event, every vertical element is
corrected to ground velocity (station response from the same FDSN node), band-passed
1-3 Hz, divided by its own noise RMS, and shifted by plane-wave PKIKP delays onto a
common time grid. For each within-multiplet pair, the two beams are built from the
elements both events share (>= 3), aligned by the best correlation in -2..+3 s around
predicted PKIKP (lag <= 3 s), and D_late = 1 - cc in +3..+10 s at that lag.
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

import numpy as np

import arcpilot as ap

VERSION = "0.1.0"
PLAN_URL = ("https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/findings/"
            "2026-11-28-prereg41-arctic-similarity-plan.md")
NAN = float("nan")

TURN, RATIO = 2008.5, 2.5          # Wang, Vidale et al. (2024): turn ~2008.5, return ~2.5x slower
GRID_FS = 40.0
GRID = (-66.0, 16.0)               # s relative to predicted ak135 PKIKP
NOISE_WIN = ap.NOISE_WIN           # (-62, -12), as the pilot
ALIGN_WIN = (-2.0, 3.0)
MAX_LAG_S = 3.0
LATE_WIN = (3.0, 10.0)
FULL_WIN = (-2.0, 10.0)
BAND = ap.PRIMARY_BAND             # (1, 3) Hz
PRE_FILT = (0.2, 0.5, 8.0, 12.0)
MIN_COMMON = 3
MIN_PAIRS, MIN_MULTS = 20, 4       # measured usable pairs needed for the general test
CAL_MIN_PAIRS, CAL_MIN_MULTS = 10, 3
N_BOOT = 2000
F_SIG = 0.95
ANCHOR = "718"                     # 2003-03-21
MID = ("734", "742")               # 2008-02-17, 2011-02-20
LATE = ("848", "854", "859", "x2024")  # 2020-07-11, 2022-03-07, 2022-10-15, 2024-03-21
CHANGE_DATES = {"SPITS": ("2004-08-11T00:00:00", "2015-05-05T00:00:00"),
                "ARCES": ("2014-09-17T00:00:00",)}


# ----------------------------------------------------------------------------- pure helpers
def clock(t, turn=TURN, ratio=RATIO):
    """Wang et al.'s one-turn clock: forward until the turn, then back `ratio` times slower."""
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


def q_stat(pairs, key="D"):
    """Q = rho(D, |dclock|) - rho(D, |dt|) over a list of pair dicts with t1, t2 and key."""
    ps = [p for p in pairs if isinstance(p.get(key), float) and math.isfinite(p[key])]
    d = [p[key] for p in ps]
    dt = [abs(p["t2"] - p["t1"]) for p in ps]
    dc = [abs(clock(p["t2"]) - clock(p["t1"])) for p in ps]
    rc, rt = spearman(d, dc), spearman(d, dt)
    return rc - rt, rc, rt


def rho_dt(pairs, key="D"):
    ps = [p for p in pairs if isinstance(p.get(key), float) and math.isfinite(p[key])]
    return spearman([p[key] for p in ps], [abs(p["t2"] - p["t1"]) for p in ps])


def group(pairs):
    g = {}
    for p in pairs:
        g.setdefault(p["mult"], []).append(p)
    return g


def bootstrap(pairs, func, n=N_BOOT, seed=0):
    """Whole-multiplet bootstrap: resample multiplets with replacement, pool their pairs."""
    g = group(pairs)
    names = sorted(g)
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        pooled = []
        for _k in range(len(names)):
            pooled.extend(g[rng.choice(names)])
        out.append(func(pooled))
    return out


def shares(vals):
    f = [v for v in vals if math.isfinite(v)]
    if not f:
        return NAN, NAN, 0
    return sum(1 for v in f if v > 0) / len(f), sum(1 for v in f if v < 0) / len(f), len(f)


def counts(pairs):
    g = group(pairs)
    return len(pairs), len(g)


def grade_general(feasible, q, f_pos, f_neg, cal_enough, cal_ok):
    """Pre-registered headline for one array (plan section 5)."""
    if not feasible or not math.isfinite(q):
        return "untestable"
    if q > 0 and f_pos >= F_SIG:
        return "backtracking"
    if q < 0 and f_neg >= F_SIG:
        return "monotone"
    if cal_enough and not cal_ok:
        return "flat"
    return "unresolved"


def pkey(a, b):
    return tuple(sorted((a, b)))


def grade_m0324(dmap, feasible):
    """dmap: {pkey: D_late}. Plan section 6."""
    if not feasible:
        return "untestable", [], []
    late = [dmap[pkey(ANCHOR, e)] for e in LATE if math.isfinite(dmap.get(pkey(ANCHOR, e), NAN))]
    mid = [dmap[pkey(ANCHOR, e)] for e in MID if math.isfinite(dmap.get(pkey(ANCHOR, e), NAN))]
    if len(late) < 2 or len(mid) < 1:
        return "untestable", late, mid
    if max(late) < min(mid):
        return "repeats", late, mid
    if min(late) > max(mid):
        return "reversed", late, mid
    return "mixed", late, mid


def straddles(t1, t2, dates):
    lo, hi = min(t1, t2), max(t1, t2)
    return any(lo < d <= hi for d in dates)


def grid_times():
    n = int(round((GRID[1] - GRID[0]) * GRID_FS))
    return GRID[0] + np.arange(n) / GRID_FS


def idx(t):
    return int(round((t - GRID[0]) * GRID_FS))


def cc_at(a, b, win, lag):
    i0, i1 = idx(win[0]), idx(win[1])
    if i0 + lag < 0 or i1 + lag > len(b) or i0 < 0 or i1 > len(a):
        return NAN
    x = np.asarray(a[i0:i1], float)
    y = np.asarray(b[i0 + lag:i1 + lag], float)
    x = x - x.mean()
    y = y - y.mean()
    den = math.sqrt(float(np.dot(x, x)) * float(np.dot(y, y)))
    return float(np.dot(x, y)) / den if den > 0 else NAN


def align(a, b, win=ALIGN_WIN, max_lag_s=MAX_LAG_S):
    """Lag (samples, b relative to a; positive = b later) maximising cc in win."""
    L = int(round(max_lag_s * GRID_FS))
    best, best_k = -2.0, 0
    for k in range(-L, L + 1):
        c = cc_at(a, b, win, k)
        if math.isfinite(c) and c > best:
            best, best_k = c, k
    return best_k, (best if best > -2.0 else NAN)


def pair_measure(A, B, min_common=MIN_COMMON):
    """A, B: {element: series on the common grid}. None if fewer than min_common shared elements."""
    common = sorted(set(A) & set(B))
    if len(common) < min_common:
        return None
    a = np.mean([np.asarray(A[s], float) for s in common], axis=0)
    b = np.mean([np.asarray(B[s], float) for s in common], axis=0)
    lag, cca = align(a, b)
    return {"n_common": len(common), "lag_s": lag / GRID_FS, "cc_align": cca,
            "D_late": 1.0 - cc_at(a, b, LATE_WIN, lag), "D_full": 1.0 - cc_at(a, b, FULL_WIN, lag)}


def norm_trace(x, tt, fs, band=BAND):
    y = ap.bandpass(x, fs, band)
    noi = (tt >= NOISE_WIN[0]) & (tt <= NOISE_WIN[1])
    n = ap.rms(y[noi])
    if not np.isfinite(n) or n <= 0:
        return None
    return y / n


def quantile_rank(v, ref):
    """Share of finite reference values strictly below v."""
    r = [x for x in ref if math.isfinite(x)]
    if not r or not math.isfinite(v):
        return NAN
    return sum(1 for x in r if x < v) / len(r)


def fnum(x):
    return x if isinstance(x, float) and math.isfinite(x) else None


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            return jsonable(o.item())
        except Exception:  # noqa: BLE001
            return str(o)
    return o


# ----------------------------------------------------------------------------- data
def make_cached_fetch(orig, folder):
    os.makedirs(folder, exist_ok=True)

    def f(url, *a, **k):
        h = os.path.join(folder, hashlib.sha1(url.encode("utf-8")).hexdigest())
        if os.path.exists(h + ".bin"):
            with open(h + ".bin", "rb") as fh:
                return fh.read(), 200
        if os.path.exists(h + ".empty"):
            with open(h + ".empty") as fh:
                return b"", int((fh.read().strip() or "0"))
        data, code = orig(url, *a, **k)
        if data:
            with open(h + ".bin", "wb") as fh:
                fh.write(data)
        elif code in (204, 404):
            with open(h + ".empty", "w") as fh:
                fh.write(str(code))
        time.sleep(0.3)
        return data, code
    return f


def event_setup(ev, arr, coords, model):
    """Same geometry, timing and request URL as arcpilot.process."""
    spec = ap.ARRAYS[arr]
    ref = coords.get(spec["ref"])
    if ref is None:
        lat0 = float(np.mean([c[0] for c in coords.values()]))
        lon0 = float(np.mean([c[1] for c in coords.values()]))
    else:
        lat0, lon0 = ref
    dist, baz = ap.gc_dist_az(lat0, lon0, ev["lat"], ev["lon"])
    arrivals = model.get_travel_times(source_depth_in_km=max(0.0, ev["depth"]), distance_in_degree=dist,
                                      phase_list=["PKIKP", "PKiKP"])
    pk = [a for a in arrivals if a.name == "PKIKP"]
    if not pk:
        return None
    t_arr = ev["epoch"] + pk[0].time
    url = ("%s/dataselect/1/query?network=NO&station=%s&channel=%%3FHZ&starttime=%s&endtime=%s&nodata=404"
           % (ap.FDSN, spec["pattern"], ap.fdsn_time(t_arr - ap.PRE), ap.fdsn_time(t_arr + ap.POST)))
    return {"lat0": lat0, "lon0": lon0, "baz": baz, "p": pk[0].ray_param_sec_degree, "t_arr": t_arr, "url": url}


def event_traces(setup, coords, data, reader, inv):
    """-> ({element: velocity series}, {element: raw-count series}, {element: channel})."""
    st = reader(data)
    try:
        st.merge(method=1, fill_value=None)
    except Exception:  # noqa: BLE001
        pass
    chosen = ap.choose_traces(list(st))
    tgrid = grid_times()
    resp, raw, chans = {}, {}, {}
    for sta, tr in sorted(chosen.items()):
        if sta not in coords:
            continue
        fs = float(tr.stats.sampling_rate)
        tt = (tr.stats.starttime.timestamp - setup["t_arr"]) + np.arange(tr.stats.npts) / fs
        if tt.size == 0 or tt[0] > GRID[0] - 1.0 or tt[-1] < GRID[1] + 1.0:
            continue
        e, n = ap.offsets_km(setup["lat0"], setup["lon0"], coords[sta][0], coords[sta][1])
        tau = float(ap.plane_wave_delays([e], [n], setup["baz"], setup["p"] / ap.KM_PER_DEG)[0])
        y = norm_trace(np.asarray(np.ma.filled(tr.data, 0), float), tt, fs)
        if y is not None:
            raw[sta] = np.interp(tgrid + tau, tt, y).astype(np.float32)
        if inv is not None:
            try:
                t2 = tr.copy()
                t2.data = np.asarray(np.ma.filled(t2.data, 0), dtype=float)
                t2.detrend("demean")
                t2.remove_response(inventory=inv, output="VEL", pre_filt=PRE_FILT, water_level=60.0)
                tt2 = (t2.stats.starttime.timestamp - setup["t_arr"]) + np.arange(t2.stats.npts) / fs
                y2 = norm_trace(np.asarray(t2.data, float), tt2, fs)
                if y2 is not None:
                    resp[sta] = np.interp(tgrid + tau, tt2, y2).astype(np.float32)
            except Exception:  # noqa: BLE001
                pass
        chans[sta] = tr.stats.channel
    return resp, raw, chans


def dominant(chans, common):
    c = [chans.get(s, "") for s in common]
    return max(sorted(set(c)), key=c.count) if c else ""


# ----------------------------------------------------------------------------- grading
def grade_array(arr, pairs, detected, years):
    """pairs: list of dicts (mult, ev1, ev2, t1, t2, D, D_raw, D_full, in_wang, same_channel, ...)."""
    feas = ap.feasibility(detected)
    gen = [p for p in pairs if p["in_wang"] and isinstance(p.get("D"), float) and math.isfinite(p["D"])]
    n, m = counts(gen)
    feasible = bool(feas["general_test_feasible"] and n >= MIN_PAIRS and m >= MIN_MULTS)
    q, rc, rt = q_stat(gen) if gen else (NAN, NAN, NAN)
    qb = bootstrap(gen, lambda ps: q_stat(ps)[0], N_BOOT, 0) if gen else []
    f_pos, f_neg, n_fin = shares(qb)
    cal = [p for p in gen if p["t1"] < TURN and p["t2"] < TURN]
    nc, mc = counts(cal)
    rho_c = rho_dt(cal) if cal else NAN
    cb = bootstrap(cal, rho_dt, N_BOOT, 1) if cal else []
    fc_pos, _fc_neg, _ = shares(cb)
    cal_enough = nc >= CAL_MIN_PAIRS and mc >= CAL_MIN_MULTS
    cal_ok = bool(cal_enough and math.isfinite(rho_c) and rho_c > 0 and fc_pos >= F_SIG)
    head = grade_general(feasible, q, f_pos, f_neg, cal_enough, cal_ok)

    dmap = {pkey(p["ev1"], p["ev2"]): p["D"] for p in pairs
            if isinstance(p.get("D"), float) and math.isfinite(p["D"])}
    m_grade, late, mid = grade_m0324(dmap, feas["m0324_replication_feasible"])

    report = {}
    for key in ("D_raw", "D_full"):
        ps = [p for p in pairs if p["in_wang"] and isinstance(p.get(key), float) and math.isfinite(p[key])]
        qq = q_stat(ps, key)[0] if ps else NAN
        bb = bootstrap(ps, lambda x, k=key: q_stat(x, k)[0], N_BOOT, 0) if ps else []
        report["Q_" + key] = {"n_pairs": len(ps), "Q": qq, "f_pos": shares(bb)[0], "f_neg": shares(bb)[1]}
    same = [p for p in gen if p["same_channel"]]
    report["Q_same_channel"] = {"n_pairs": len(same), "Q": q_stat(same)[0] if same else NAN}
    nostr = [p for p in gen if not p["straddles_change"]]
    report["Q_no_instrument_change"] = {"n_pairs": len(nostr), "Q": q_stat(nostr)[0] if nostr else NAN}
    report["rho_D_minsnr"] = spearman([p["D"] for p in gen], [min(p["snr1"], p["snr2"]) for p in gen]) if gen else NAN
    short = [p["D"] for p in gen if abs(p["t2"] - p["t1"]) <= 2.0]
    dd = dmap.get(pkey("848", "854"), NAN)
    report["disputed_848_854"] = {"D_late": dd, "share_of_short_pairs_below": quantile_rank(dd, short),
                                  "n_short_pairs": len(short)}
    m_all = [p for p in pairs if p["mult"] == "A" and isinstance(p.get("D"), float) and math.isfinite(p["D"])]
    report["m0324_all_pairs"] = {"n_pairs": len(m_all), "Q": q_stat(m_all)[0] if m_all else NAN,
                                 "rho_dclock": q_stat(m_all)[1] if m_all else NAN,
                                 "rho_dt": q_stat(m_all)[2] if m_all else NAN}
    medians = {}
    for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 40)):
        v = [p["D"] for p in gen if lo <= abs(p["t2"] - p["t1"]) < hi]
        medians["%d-%d" % (lo, hi)] = {"n": len(v), "median_D": float(np.median(v)) if v else NAN}
    report["median_D_by_years_apart"] = medians
    return {"array": arr, "pilot_feasibility": feas, "n_usable_pairs": n, "n_multiplets": m,
            "general": {"headline": head, "Q": q, "rho_dclock": rc, "rho_dt": rt, "f_pos": f_pos, "f_neg": f_neg,
                        "n_boot_finite": n_fin, "calibration": {"n_pairs": nc, "n_multiplets": mc, "rho": rho_c,
                                                                "f_pos": fc_pos, "enough": cal_enough,
                                                                "calibrated": cal_ok}},
            "m0324": {"grade": m_grade, "late_D": late, "mid_D": mid},
            "report_only": report}


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--events", default="events.csv")
    ap_.add_argument("--data-dir", default="/data")
    ap_.add_argument("--out-dir", default="/out")
    ap_.add_argument("--limit", type=int, default=0)
    a = ap_.parse_args(argv)
    from obspy import read, read_inventory
    from obspy.taup import TauPyModel
    os.makedirs(a.out_dir, exist_ok=True)
    s = {"version": VERSION, "arcpilot_version": ap.VERSION,
         "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    try:
        with urllib.request.urlopen(urllib.request.Request(PLAN_URL, headers={"User-Agent": "arcsim"}),
                                    timeout=60) as r:
            s["plan_public"] = r.status == 200 and b"Pre-registration 41" in r.read()
    except Exception:  # noqa: BLE001
        s["plan_public"] = False
    ap.fetch = make_cached_fetch(ap.fetch, os.path.join(a.data_dir, "arcsim_cache"))
    events = ap.read_events(a.events)
    if a.limit:
        events = events[:a.limit]
    years = {e["wang_no"]: ap.decimal_year(e["epoch"]) for e in events}
    model = TauPyModel("ak135")
    reader = lambda b: read(io.BytesIO(b), format="MSEED")  # noqa: E731
    ev_rows, pair_rows, arrays = [], [], {}
    for arr, spec in ap.ARRAYS.items():
        txt, _ = ap.fetch("%s/station/1/query?network=NO&station=%s&level=station&format=text" % (ap.FDSN, spec["pattern"]))
        coords = ap.parse_station_text(txt.decode("utf-8", "replace"))
        inv = None
        try:
            xml, _ = ap.fetch("%s/station/1/query?network=NO&station=%s&channel=%%3FHZ&level=response&format=xml"
                              % (ap.FDSN, spec["pattern"]))
            inv = read_inventory(io.BytesIO(xml), format="STATIONXML") if xml else None
        except Exception as e:  # noqa: BLE001
            print(arr, "inventory failed", repr(e)[:150], flush=True)
        traces, detected, snr = {}, set(), {}
        for ev in events:
            w = ev["wang_no"]
            try:
                row = ap.process(ev, arr, coords, model, reader)
            except Exception as e:  # noqa: BLE001
                row = {"wang_no": w, "array": arr, "status": "error: " + (type(e).__name__ + " " + str(e))[:100]}
            row["n_resp"] = row["n_raw"] = 0
            if ap.is_detected(row):
                detected.add(w)
                snr[w] = float(row["snr_rms_1_3"])
                try:
                    setup = event_setup(ev, arr, coords, model)
                    data, _ = ap.fetch(setup["url"])
                    rs, rw, ch = event_traces(setup, coords, data, reader, inv)
                    traces[w] = (rs, rw, ch)
                    row["n_resp"], row["n_raw"] = len(rs), len(rw)
                except Exception as e:  # noqa: BLE001
                    row["trace_error"] = (type(e).__name__ + " " + str(e))[:100]
            ev_rows.append(row)
            print(w, arr, row.get("status"), row.get("snr_rms_1_3", ""), row["n_resp"], flush=True)
        dates = [ap.decimal_year(ap.parse_time(d)) for d in CHANGE_DATES[arr]]
        pairs = []
        for name, members in ap.MULTIPLETS.items():
            if name in ap.EXCLUDED_MULTIPLETS:
                continue
            mem = list(members) + (["x2024"] if name == "A" else [])
            mem = sorted([e for e in mem if e in traces], key=lambda e: years[e])
            for i in range(len(mem)):
                for j in range(i + 1, len(mem)):
                    e1, e2 = mem[i], mem[j]
                    r1, w1, c1 = traces[e1]
                    r2, w2, c2 = traces[e2]
                    mr = pair_measure(r1, r2)
                    mw = pair_measure(w1, w2)
                    common = sorted(set(r1) & set(r2)) if mr else []
                    p = {"array": arr, "mult": name, "ev1": e1, "ev2": e2, "t1": years[e1], "t2": years[e2],
                         "in_wang": e1 != "x2024" and e2 != "x2024",
                         "D": mr["D_late"] if mr else NAN, "D_full": mr["D_full"] if mr else NAN,
                         "D_raw": mw["D_late"] if mw else NAN,
                         "n_common": mr["n_common"] if mr else 0, "lag_s": mr["lag_s"] if mr else NAN,
                         "cc_align": mr["cc_align"] if mr else NAN,
                         "same_channel": bool(mr) and dominant(c1, common) == dominant(c2, common),
                         "straddles_change": straddles(years[e1], years[e2], dates),
                         "snr1": snr[e1], "snr2": snr[e2]}
                    pairs.append(p)
        arrays[arr] = grade_array(arr, pairs, detected, years)
        pair_rows.extend(pairs)
        traces.clear()
        print(arr, json.dumps(jsonable(arrays[arr]["general"]))[:600], arrays[arr]["m0324"]["grade"], flush=True)
    if not s["plan_public"]:
        for arr in arrays:
            arrays[arr]["general"]["headline"] = "not graded: plan not public at start"
            arrays[arr]["m0324"]["grade"] = "not graded: plan not public at start"
    s["arrays"] = arrays
    s["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    cols = ["array", "mult", "ev1", "ev2", "t1", "t2", "in_wang", "D", "D_full", "D_raw", "n_common", "lag_s",
            "cc_align", "same_channel", "straddles_change", "snr1", "snr2"]
    with open(os.path.join(a.out_dir, "arcsim_pairs.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for p in pair_rows:
            wr.writerow({c: (round(p[c], 6) if isinstance(p[c], float) and math.isfinite(p[c]) else
                             ("" if isinstance(p[c], float) else p[c])) for c in cols})
    ecols = ["wang_no", "comcat_id", "time", "mag", "array", "status", "n_elements", "channels", "snr_rms_1_3",
             "n_resp", "n_raw", "trace_error"]
    with open(os.path.join(a.out_dir, "arcsim_events.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=ecols, extrasaction="ignore")
        wr.writeheader()
        for r in ev_rows:
            wr.writerow({c: r.get(c, "") for c in ecols})
    with open(os.path.join(a.out_dir, "arcsim_summary.json"), "w") as f:
        json.dump(jsonable(s), f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
