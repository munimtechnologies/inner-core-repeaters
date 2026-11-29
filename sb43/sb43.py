#!/usr/bin/env python3
# Copyright 2026 MV2, Munim, Inc.
# Licensed under the Apache License, Version 2.0 (Apache-2.0). See LICENSE.
# Made with AI agents working in MV2's name; not checked by a human expert.
"""sb43.py - pre-registration 43: blind short-baseline calibration of the PKIKP-coda change measure.

Plan: findings/2026-11-29-prereg43-short-baseline-plan.md (committed 2e5686a, 2026-11-29 07:43Z),
frozen before this code was written and before any waveform of these events was fetched.

  Events  USGS ComCat, 1995-01-01 .. 2026-11-28, within 60 km of (-58.75, -25.30), depth <= 70 km,
          M >= 4.6; minus the 16 multiplet-F / prereg-36 events, the 8 M03-24 events, and any event
          within 2 days (172,800 s) of one of those 24.
  Pairs   origin times more than 1 day and less than 365 days apart; increasing separation, ties
          by the earlier first event, cap 400. Nothing else selects them. The list is printed and
          written before any waveform is fetched.
  Core    zw33.py 0.1.0 (pinned 7f92852) unchanged at YKA (CN YK*) and ILAR (IM IL*); graded window
          D_c310, 1-2 Hz; labels same / changed / nd / not measured. Code path copied from zw36.py
          0.1.0, with event IDs as keys (several events can share a date).
  Source  mantlep2.py 0.13.0 (pinned b4712f0e) on the 8 M03-24 reference events + the paired events,
          G2 rule (q >= 0.93 hit, >= 10 reference pairs, network vote of pre-registration 11).
  Grades  primary R_N at YKA; secondaries R_strict (YKA), R_N at ILAR, R_all (YKA), Spearman of
          D_c310 vs median q (1,000 shuffles, seed 43), Spearman of D_c310 vs separation.

Readings of the plan made in code, before any data (stated here so they are public):
  * "measured" = core label 'same' or 'changed' in the graded window and band.
  * R_N counts pairs whose source decision is N; R_strict pairs that are N with at least 4 counted
    stations and every counted station q < 0.5. Untestable/inconclusive pairs count only in R_all.
  * Thresholds: 0.5 / 0.2 inclusive as written (>= 0.5 source-dominated, <= 0.2 adequate).
  * Median q of a pair = median of its counted stations' q (pairs with no counted station are left
    out of the monotonicity test). Spearman uses average ranks; the permutation p-value is two-sided,
    (1 + #{|rho_perm| >= |rho_obs|}) / (1 + 1000), shuffling D against median q, random.Random(43).
  * The ComCat answer is written to the output as fetched (sb43_events.csv); if ComCat fails, the
    job stops with no grade.

Top-level imports are stdlib only (the tests run without numpy/obspy).
"""

import argparse
import csv
import io
import json
import math
import os
import random
import sys
import time
import traceback
import urllib.parse
import urllib.request
from datetime import datetime, timezone

VERSION = "0.1.0"
NAN = float("nan")

REPO = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/"
ZW33_COMMIT = "7f928523dbdb5c1e5006110cbea1cdc3c2334e20"       # zw33.py 0.1.0
MANTLEP2_COMMIT = "b4712f0ebbc70b896231620c905ff53a4b8270fe"   # mantlep2.py 0.13.0
PREREG_URL = REPO + "main/findings/2026-11-29-prereg43-short-baseline-plan.md"
UA = "inner-core-repeaters (MV2, Munim, Inc.)"
FDSN = "https://service.earthscope.org"
COMCAT = "https://earthquake.usgs.gov/fdsnws/event/1/query"
COMCAT_PARAMS = dict(format="csv", starttime="1995-01-01", endtime="2026-11-28",
                     latitude="-58.75", longitude="-25.30", maxradiuskm="60", maxdepth="70",
                     minmagnitude="4.6", orderby="time-asc")

OLD8 = ("usp000bt5x", "usp000fz4d", "usp000hute", "usc000t4wj", "us7000am0e", "us6000h2wz",
        "us6000mk65", "us6000runq")
# The 16 multiplet-F / pre-registration 36 events (zw36.py 0.1.0 F_OLD + F_NEW + F_REPORT).
F16 = [
    ("usp000dsnt", "2005-06-10T13:08:12.920"), ("usp000jwcf", "2012-12-03T03:11:10.790"),
    ("us6000hm6g", "2022-05-19T02:24:53.021"), ("us7000md2s", "2024-04-19T04:22:13.351"),
    ("us6000mt07", "2024-04-22T17:21:22.541"), ("us7000myv7", "2024-07-12T11:48:07.064"),
    ("us7000plsg", "2025-03-22T04:24:23.383"), ("us6000rc8b", "2025-09-23T05:36:33.685"),
    ("us6000rk5n", "2025-10-29T13:28:34.928"), ("us6000rtg8", "2025-12-08T18:41:15.496"),
    ("us7000rmeh", "2026-01-04T10:35:54.685"), ("us6000sg9g", "2026-03-14T08:34:34.421"),
    ("us7000shsi", "2026-05-02T10:31:45.258"), ("us6000tmzw", "2026-08-23T17:23:29.488"),
    ("us6000rvhe", "2025-12-17T17:05:57.315"), ("us7000t2ws", "2026-07-24T00:37:03.351"),
]

DAY = 86400.0
MIN_SEP_S = 1.0 * DAY
MAX_SEP_S = 365.0 * DAY
EXCL_WIN_S = 2.0 * DAY
CAP = 400

HIT_Q = 0.93
MIN_REF_PAIRS = 10
MIN_STATIONS = 3
STRICT_MIN_STATIONS = 4
STRICT_MAX_Q = 0.5
N_MIN_PRIMARY = 8
N_MIN_STRICT = 5
R_HIGH = 0.5
R_LOW = 0.2
N_SHUFFLE = 1000
SEED = 43
ARRAY_REQ = {"YKA": ("CN", "YK*"), "ILAR": ("IM", "IL*")}
FETCH_MARGIN_S = 90.0


# ----------------------------------------------------------------------------- pure helpers
def isf(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def key(a, b):
    return (a, b) if a <= b else (b, a)


def epoch(t):
    """ISO UTC time ('2005-06-10T13:08:12.920', optional Z) -> seconds since 1970."""
    t = t.strip().rstrip("Z")
    fmt = "%Y-%m-%dT%H:%M:%S.%f" if "." in t else "%Y-%m-%dT%H:%M:%S"
    return datetime.strptime(t, fmt).replace(tzinfo=timezone.utc).timestamp()


def parse_comcat_csv(text):
    """ComCat CSV -> [(id, origin ISO without Z, lat, lon, depth, mag)] sorted by time."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            out.append((r["id"], r["time"].rstrip("Z"), float(r["latitude"]),
                        float(r["longitude"]), float(r["depth"]), float(r["mag"])))
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    out.sort(key=lambda e: (epoch(e[1]), e[0]))
    return out


def apply_exclusions(events, excluded):
    """events: [(id, origin, ...)]; excluded: [(id, origin)]. Drops excluded IDs and any event
    within EXCL_WIN_S of an excluded origin. Returns (kept, dropped rows)."""
    ex_ids = set(e[0] for e in excluded)
    ex_t = [epoch(e[1]) for e in excluded]
    kept, dropped = [], []
    for e in events:
        if e[0] in ex_ids:
            dropped.append(dict(id=e[0], origin=e[1], why="excluded event"))
            continue
        t = epoch(e[1])
        near = [abs(t - x) for x in ex_t if abs(t - x) <= EXCL_WIN_S]
        if near:
            dropped.append(dict(id=e[0], origin=e[1], why="within 2 days of an excluded event"))
            continue
        kept.append(e)
    return kept, dropped


def select_pairs(events, cap=CAP, min_s=MIN_SEP_S, max_s=MAX_SEP_S):
    """All pairs with min_s < separation < max_s, in increasing separation, ties by the earlier
    first event (then the earlier second event, then IDs), first `cap` kept."""
    ev = sorted(events, key=lambda e: (epoch(e[1]), e[0]))
    t = [epoch(e[1]) for e in ev]
    cand = []
    for i in range(len(ev)):
        for j in range(i + 1, len(ev)):
            dt = t[j] - t[i]
            if dt >= max_s:
                break
            if dt > min_s:
                cand.append((dt, t[i], t[j], ev[i][0], ev[j][0], i, j))
    cand.sort()
    out = []
    for dt, _ti, _tj, a, b, i, j in cand[:cap]:
        out.append(dict(a=a, b=b, date_a=ev[i][1][:10], date_b=ev[j][1][:10],
                        sep_days=round(dt / DAY, 4)))
    return out, len(cand)


def station_pair_score(D, gated, ref_ids, a, c, hit_q=HIT_Q, min_ref=MIN_REF_PAIRS):
    """As zw36.station_pair_score 0.1.0 (= zw35g2 0.1.0)."""
    out = dict(counted=False, q=None, hit=None, d_pair=None, n_ref=0)
    ref = [e for e in ref_ids if gated.get(e)]
    vals = []
    for i in range(len(ref)):
        for j in range(i + 1, len(ref)):
            v = D.get(key(ref[i], ref[j]))
            if isf(v):
                vals.append(float(v))
    out["n_ref"] = len(vals)
    if not (gated.get(a) and gated.get(c)):
        out["reason"] = "event_not_gated"
        return out
    d = D.get(key(a, c))
    if not isf(d):
        out["reason"] = "no_pair_D"
        return out
    out["d_pair"] = float(d)
    if len(vals) < min_ref:
        out["reason"] = "too_few_reference_pairs"
        return out
    q = sum(1 for v in vals if v < float(d)) / float(len(vals))
    out.update(counted=True, q=q, hit=bool(q >= hit_q - 1e-12))
    return out


def decide(hits, n_min=MIN_STATIONS):
    """Pre-registration 11's network vote on per-station hit flags."""
    n = len(hits)
    h = sum(1 for x in hits if x)
    if n < n_min:
        return "untestable", h
    if h >= int(math.ceil(n / 2.0)):
        return "S", h
    if h <= max(1, int(math.floor(0.2 * n))):
        return "N", h
    return "inconclusive", h


def source_decisions(scores, pairs):
    """scores: {station: {(id_a, id_b): score}}; pairs: [(id_a, id_b)] -> {key: dict}."""
    out = {}
    for a, b in pairs:
        p = key(a, b)
        rows = [(st, sc[p]) for st, sc in sorted(scores.items()) if sc.get(p, {}).get("counted")]
        dec, h = decide([r["hit"] for _, r in rows])
        qs = [r["q"] for _, r in rows]
        strict = (dec == "N" and len(rows) >= STRICT_MIN_STATIONS
                  and all(q < STRICT_MAX_Q for q in qs))
        out[p] = dict(decision=dec, n_stations=len(rows), hits=h, strict=bool(strict),
                      stations=[st for st, _ in rows], q=[round(q, 4) for q in qs],
                      median_q=median(qs))
    return out


def median(xs):
    xs = sorted(float(x) for x in xs if isf(x))
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def grade_share(labels, n_min, high=R_HIGH, low=R_LOW):
    """labels: list of 'same'/'changed' -> dict(grade, n, changed, R)."""
    lab = [l for l in labels if l in ("same", "changed")]
    n, c = len(lab), lab.count("changed")
    R = (c / float(n)) if n else None
    if n < n_min:
        g = "untestable"
    elif R >= high - 1e-12:
        g = "source-dominated"
    elif R <= low + 1e-12:
        g = "source rule adequate"
    else:
        g = "intermediate"
    return dict(grade=g, n_measured=n, changed=c, R=R, n_min=n_min)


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


def spearman(x, y):
    if len(x) != len(y) or len(x) < 3:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def perm_p(x, y, n=N_SHUFFLE, seed=SEED):
    rho = spearman(x, y)
    if rho is None:
        return None, None
    rng = random.Random(seed)
    yy = list(y)
    k = 0
    for _ in range(n):
        rng.shuffle(yy)
        r = spearman(x, yy)
        if r is not None and abs(r) >= abs(rho) - 1e-12:
            k += 1
    return rho, (1 + k) / float(1 + n)


def grade_all(pairs, core, src, window):
    """pairs: selected pair dicts; core: {(array, key): row}; src: {key: source dict}.
    Returns the graded block."""
    def lab(arr, p):
        return core.get((arr, key(p["a"], p["b"])), {}).get("label_" + window, "not measured")

    def dec(p):
        return src.get(key(p["a"], p["b"]), {}).get("decision", "untestable")

    def strict(p):
        return bool(src.get(key(p["a"], p["b"]), {}).get("strict"))

    yka_N = [lab("YKA", p) for p in pairs if dec(p) == "N"]
    yka_strict = [lab("YKA", p) for p in pairs if strict(p)]
    ilar_N = [lab("ILAR", p) for p in pairs if dec(p) == "N"]
    yka_all = [lab("YKA", p) for p in pairs]
    out = dict(primary_R_N_YKA=grade_share(yka_N, N_MIN_PRIMARY),
               R_strict_YKA=grade_share(yka_strict, N_MIN_STRICT),
               R_N_ILAR=grade_share(ilar_N, N_MIN_PRIMARY),
               R_all_YKA=grade_share(yka_all, N_MIN_PRIMARY))
    xs_q, ys_q, xs_t, ys_t = [], [], [], []
    for p in pairs:
        r = core.get(("YKA", key(p["a"], p["b"])), {})
        if r.get("label_" + window) not in ("same", "changed") or not isf(r.get(window)):
            continue
        d = float(r[window])
        xs_t.append(float(p["sep_days"]))
        ys_t.append(d)
        mq = src.get(key(p["a"], p["b"]), {}).get("median_q")
        if isf(mq):
            xs_q.append(float(mq))
            ys_q.append(d)
    rho_q, p_q = perm_p(xs_q, ys_q)
    rho_t, p_t = perm_p(xs_t, ys_t)
    out["spearman_D_vs_median_q_YKA"] = dict(n=len(xs_q), rho=rho_q, p_perm=p_q,
                                             shuffles=N_SHUFFLE, seed=SEED)
    out["spearman_D_vs_separation_YKA"] = dict(n=len(xs_t), rho=rho_t, p_perm=p_t)
    out["source_counts"] = {d: sum(1 for p in pairs if dec(p) == d)
                            for d in ("S", "N", "inconclusive", "untestable")}
    out["source_strict"] = sum(1 for p in pairs if strict(p))
    return out


def jsonable(o):
    if isinstance(o, dict):
        return {(str(k) if not isinstance(k, tuple) else "|".join(map(str, k))): jsonable(v)
                for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [jsonable(v) for v in (sorted(o) if isinstance(o, set) else o)]
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            return jsonable(o.item())
        except Exception:  # noqa: BLE001
            return str(o)
    return o


def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(jsonable(v)) if isinstance(v, (list, dict, set)) else
                            jsonable(v)) for k, v in r.items()})


# ----------------------------------------------------------------------------- I/O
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


def load_pinned(dest, name, commit, version):
    os.makedirs(dest, exist_ok=True)
    p = os.path.join(dest, name + ".py")
    if not os.path.exists(p):
        body = fetch(REPO + commit + "/" + name + ".py")
        if not body or ('VERSION = "%s"' % version) not in body:
            return None
        compile(body, name + ".py", "exec")
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
    if dest not in sys.path:
        sys.path.insert(0, dest)
    return __import__(name)


def event_dict(e):
    from obspy import UTCDateTime
    return dict(id=e[0], date=e[1][:10], origin=UTCDateTime(e[1]), lat=e[2], lon=e[3],
                depth=e[4], mag=e[5])


def fetch_array(client, zw, model, array, ev, cache):
    """As zw36.fetch_array 0.1.0."""
    from obspy import read, read_inventory
    from obspy.geodetics import locations2degrees
    mpath = os.path.join(cache, "%s_%s.mseed" % (array, ev["id"]))
    ipath = os.path.join(cache, "%s_%s.xml" % (array, ev["id"]))
    if os.path.exists(mpath) and os.path.exists(ipath):
        return read(mpath), read_inventory(ipath), "cache"
    if os.path.exists(mpath + ".none"):
        return None, None, "no data (cached)"
    clat, clon = zw.ARRAY_CENTER[array]
    dist = locations2degrees(ev["lat"], ev["lon"], clat, clon)
    tt, _ph = zw.pkikp_time(model, ev["depth"], dist)
    if tt is None:
        return None, None, "no PKIKP"
    t1 = ev["origin"] + tt - zw.PRE - FETCH_MARGIN_S
    t2 = ev["origin"] + tt + zw.POST + FETCH_MARGIN_S
    net, sta = ARRAY_REQ[array]
    last = ""
    for k in range(3):
        try:
            st = client.get_waveforms(net, sta, "*", "SHZ", t1, t2)
            inv = client.get_stations(network=net, station=sta, channel="SHZ", starttime=t1,
                                      endtime=t2, level="channel")
            st.write(mpath, format="MSEED")
            inv.write(ipath, format="STATIONXML")
            return st, inv, "fetched"
        except Exception as ex:  # noqa: BLE001
            last = repr(ex)[:160]
            if "No data" in last or "204" in last:
                open(mpath + ".none", "w").close()
                return None, None, "no data"
            time.sleep(20 * (k + 1))
    return None, None, "fetch failed " + last


def process_stream(zw, st, inv, ev, array, band, model):
    """As zw36.process_stream 0.1.0 (zw33.process_folder on an EarthScope stream)."""
    from obspy import Stream
    from obspy.geodetics import locations2degrees
    import numpy as np
    traces, meta, by_el = {}, {}, {}
    for tr in st:
        el = zw.canonical_element(tr.stats.station)
        if el is None or zw.element_array(el) != array or not tr.stats.channel.upper().startswith("SH"):
            continue
        by_el.setdefault(el, []).append(tr)
    for el in sorted(by_el):
        locs = sorted({t.stats.location for t in by_el[el]})
        sub = Stream([t.copy() for t in by_el[el] if t.stats.location == locs[0]])
        try:
            sub.merge(method=0)
        except Exception as ex:  # noqa: BLE001
            meta[el] = "merge_error " + repr(ex)[:60]
            continue
        if len(sub) != 1:
            meta[el] = "merge left %d traces" % len(sub)
            continue
        tr = sub[0]
        if np.ma.isMaskedArray(tr.data):
            if np.ma.getmaskarray(tr.data).any():
                meta[el] = "gap"
                continue
            tr.data = np.asarray(tr.data)
        try:
            c = inv.get_coordinates(tr.id, ev["origin"])
            stla, stlo = c["latitude"], c["longitude"]
        except Exception:  # noqa: BLE001
            stla, stlo = zw.ARRAY_CENTER[array]
        dist = locations2degrees(ev["lat"], ev["lon"], stla, stlo)
        tt, ph = zw.pkikp_time(model, ev["depth"], dist)
        if tt is None:
            meta[el] = "no PKIKP"
            continue
        t0 = ev["origin"] + tt - zw.PRE
        if tr.stats.starttime > t0 - 2.0 or tr.stats.endtime < t0 + zw.PRE + zw.POST + 2.0:
            meta[el] = "record does not cover the window"
            continue
        try:
            tr.data = tr.data.astype("float64")
            tr.detrend("demean")
            tr.detrend("linear")
            tr.taper(0.05)
            tr.filter("bandpass", freqmin=band[0], freqmax=band[1], corners=4, zerophase=False)
            tr.interpolate(sampling_rate=zw.FS, method="lanczos", a=12, starttime=t0, npts=zw.N)
        except Exception as ex:  # noqa: BLE001
            meta[el] = "processing_error " + repr(ex)[:80]
            continue
        x = np.asarray(tr.data, dtype=float)
        if len(x) != zw.N or not np.all(np.isfinite(x)) or float(np.std(x)) == 0.0:
            meta[el] = "bad samples"
            continue
        traces[el] = x
        meta[el] = "ok %s loc=%s %.3f deg %s %.2f s fs=%.1f" % (tr.stats.station, locs[0], dist,
                                                                ph, tt, tr.stats.sampling_rate)
    return traces, meta


# ----------------------------------------------------------------------------- steps
def core_step(zw, model, cache, events, pairs, s):
    """Graded band only (zw33.BAND); measures only the selected pairs."""
    from obspy.clients.fdsn import Client
    client = Client(base_url=FDSN, _discover_services=False, user_agent=UA, timeout=120)
    evd = {e[0]: event_dict(e) for e in events}
    band = zw.BAND
    bl = "%.1f-%.1f" % band
    pair_rows, event_rows, fetch_rows = [], [], []
    for arr in ("YKA", "ILAR"):
        stacks = {}
        for eid in sorted(evd, key=lambda k: (str(evd[k]["origin"]), k)):
            ev = evd[eid]
            st, inv, how = fetch_array(client, zw, model, arr, ev, cache)
            fetch_rows.append(dict(array=arr, event=eid, date=ev["date"], how=how,
                                   n_traces=len(st) if st is not None else 0))
            print("FETCH", arr, eid, ev["date"], how, len(st) if st is not None else 0, flush=True)
            row = dict(band=bl, array=arr, event=eid, date=ev["date"])
            if st is None:
                row.update(usable=False, n_read=0)
                event_rows.append(row)
                continue
            tr, meta = process_stream(zw, st, inv, ev, arr, band, model)
            stk, info = zw.event_stack(tr)
            row.update(info)
            row["usable"] = len(stk) >= zw.MIN_COMMON
            row["element_notes"] = " | ".join("%s: %s" % kv for kv in sorted(meta.items()))
            event_rows.append(row)
            if stk:
                stacks[eid] = stk
            del st, inv
        for p in pairs:
            a, b = p["a"], p["b"]
            row = dict(band=bl, array=arr, a=a, b=b, date_a=p["date_a"], date_b=p["date_b"],
                       sep_days=p["sep_days"])
            if a not in stacks or b not in stacks:
                r = dict(ok_direct=False, reason="no stack for %s" % (
                    " and ".join(x for x in (a, b) if x not in stacks)))
            else:
                try:
                    r = zw.measure_pair(stacks[a], stacks[b])
                except Exception as ex:  # noqa: BLE001
                    traceback.print_exc()
                    r = dict(ok_direct=False, reason="exception " + repr(ex)[:120])
            for k2, _w in zw.WINDOWS:
                r.setdefault("label_" + k2, "nd" if r.get("ok_direct") else "not measured")
            row.update(r)
            pair_rows.append(row)
            print("PAIR", arr, a, b, r.get("label_" + zw.PRIMARY), flush=True)
    s["fetch_summary"] = {arr: {h: sum(1 for r in fetch_rows if r["array"] == arr and
                                       r["how"].split(" ")[0] == h)
                                for h in sorted(set(r["how"].split(" ")[0] for r in fetch_rows))}
                          for arr in ("YKA", "ILAR")}
    return pair_rows, event_rows, fetch_rows


def source_step(mp, cache, plots, budget_min, t0, events, pairs, s):
    """As zw36.source_step 0.1.0, with event IDs as keys and only the selected pairs scored."""
    import requests
    from obspy.taup import TauPyModel
    mp.EVENTS = list(mp.EVENTS) + [tuple(e) for e in events]
    mp.IDS = [e[0] for e in mp.EVENTS]
    mp.DATES = {e[0]: e[1][:10] for e in mp.EVENTS}
    session = requests.Session()
    session.headers["User-Agent"] = UA
    found = None
    for _ in range(3):
        found = mp.discover(session)
        if found:
            break
        time.sleep(30)
    source = "station-service"
    if not found:
        found, source = mp.FALLBACK_STATIONS, "fallback"
    cand = []
    for net, sta, lat, lon in found:
        d = mp.gc_deg(mp.SRC_LAT, mp.SRC_LON, lat, lon)
        if mp.DIST_RANGE[0] <= d <= mp.DIST_RANGE[1]:
            cand.append((d, net, sta, lat, lon))
    cand.sort()
    cand = cand[:mp.MAX_STATIONS]
    s.update(station_source=source, n_candidate_stations=len(cand))
    model = TauPyModel("ak135")
    scores, stations, skipped, ev_all, pr_keep = {}, [], [], [], []
    want = set(key(p["a"], p["b"]) for p in pairs)
    for d, net, sta, lat, lon in cand:
        name = "%s.%s" % (net, sta)
        if (time.time() - t0) / 60.0 > budget_min:
            skipped.append(name)
            continue
        ev_rows, pair_rows = [], []
        try:
            res = mp.run_station(session, model, net, sta, lat, lon, cache, plots, ev_rows,
                                 pair_rows, {})
        except Exception as ex:  # noqa: BLE001
            traceback.print_exc()
            res = dict(status="exception", error=repr(ex)[:300])
        gated = {r["event"]: str(r.get("gated")) == "True" for r in ev_rows}
        D = {key(r["ev1"], r["ev2"]): float(r["D_late"]) for r in pair_rows if isf(r.get("D_late"))}
        sc = {}
        for p in want:
            sc[p] = station_pair_score(D, gated, OLD8, p[0], p[1])
        scores[name] = sc
        stations.append(dict(station=name, dist_deg=round(d, 2), status=res.get("status"),
                             n_gated_old=sum(1 for e in OLD8 if gated.get(e)),
                             n_gated_paired=sum(1 for e in events if gated.get(e[0]))))
        ev_all.extend(ev_rows)
        old = set(OLD8)
        pr_keep.extend(r for r in pair_rows
                       if key(r["ev1"], r["ev2"]) in want or (r["ev1"] in old and r["ev2"] in old))
        print("STATION", name, res.get("status"), flush=True)
    s.update(source_stations=stations, source_skipped_time_budget=skipped)
    return scores, ev_all, pr_keep


# ----------------------------------------------------------------------------- main
def dump(path, s):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(jsonable(s), f, indent=1)


def run(args):
    t0 = time.time()
    os.makedirs(args.out_dir, exist_ok=True)
    spath = os.path.join(args.out_dir, "sb43_summary.json")
    s = dict(version=VERSION, started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             pins=dict(zw33=ZW33_COMMIT, mantlep2=MANTLEP2_COMMIT),
             comcat_query=COMCAT + "?" + urllib.parse.urlencode(COMCAT_PARAMS))
    s["prereg_public_at_start"] = bool(fetch(PREREG_URL, tries=2, wait=5))
    pin = "/tmp/sb43_pinned"
    zw = load_pinned(pin, "zw33", ZW33_COMMIT, "0.1.0")
    mp = load_pinned(pin, "mantlep2", MANTLEP2_COMMIT, "0.13.0")
    if zw is None or mp is None or [e[0] for e in mp.EVENTS] != list(OLD8):
        s["error"] = "pinned code could not be loaded or differs"
        dump(spath, s)
        return 2
    # ---- events and pairs (before any waveform)
    text = fetch(s["comcat_query"], tries=5, wait=20)
    if not text:
        s["error"] = "ComCat query failed"
        dump(spath, s)
        return 3
    with open(os.path.join(args.out_dir, "sb43_comcat_raw.csv"), "w", encoding="utf-8") as f:
        f.write(text)
    allev = parse_comcat_csv(text)
    excluded = list(F16) + [(e[0], e[1]) for e in mp.EVENTS[:8]]
    kept, dropped = apply_exclusions(allev, excluded)
    pairs, n_cand = select_pairs(kept)
    used = sorted(set([p["a"] for p in pairs] + [p["b"] for p in pairs]))
    events = [e for e in kept if e[0] in used]
    write_csv(os.path.join(args.out_dir, "sb43_events.csv"),
              [dict(id=e[0], origin=e[1], lat=e[2], lon=e[3], depth=e[4], mag=e[5],
                    paired=e[0] in used) for e in kept])
    write_csv(os.path.join(args.out_dir, "sb43_dropped.csv"), dropped)
    write_csv(os.path.join(args.out_dir, "sb43_selected_pairs.csv"), pairs)
    s.update(n_comcat=len(allev), n_dropped=len(dropped), n_kept=len(kept),
             n_candidate_pairs=n_cand, n_selected_pairs=len(pairs),
             n_paired_events=len(events),
             max_sep_days_selected=(pairs[-1]["sep_days"] if pairs else None))
    print("EVENTS comcat=%d kept=%d dropped=%d paired=%d" % (len(allev), len(kept), len(dropped),
                                                           len(events)), flush=True)
    print("PAIRS candidates=%d selected=%d max_sep_days=%s" % (n_cand, len(pairs),
                                                            s["max_sep_days_selected"]), flush=True)
    for p in pairs:
        print("SELECT", p["a"], p["b"], p["date_a"], p["date_b"], p["sep_days"], flush=True)
    dump(spath, s)
    if args.list_only:
        return 0
    # ---- core
    from obspy.taup import TauPyModel
    model = TauPyModel("ak135")
    wcache = os.path.join(args.data_dir, "sb43", "core")
    os.makedirs(wcache, exist_ok=True)
    pair_rows, event_rows = [], []
    try:
        pair_rows, event_rows, fetch_rows = core_step(zw, model, wcache, events, pairs, s)
        write_csv(os.path.join(args.out_dir, "sb43_core_fetch.csv"), fetch_rows)
    except Exception as ex:  # noqa: BLE001
        traceback.print_exc()
        s["core_error"] = repr(ex)[:400]
    write_csv(os.path.join(args.out_dir, "sb43_core_pairs.csv"), pair_rows)
    write_csv(os.path.join(args.out_dir, "sb43_core_events.csv"), event_rows)
    dump(spath, s)
    # ---- source
    scache = os.path.join(args.data_dir, "sb43", "mantlep")
    plots = os.path.join(args.out_dir, "plots")
    os.makedirs(scache, exist_ok=True)
    os.makedirs(plots, exist_ok=True)
    scores, sev, spr = {}, [], []
    try:
        scores, sev, spr = source_step(mp, scache, plots, args.time_budget_min, t0, events,
                                       pairs, s)
    except Exception as ex:  # noqa: BLE001
        traceback.print_exc()
        s["source_error"] = repr(ex)[:400]
    write_csv(os.path.join(args.out_dir, "sb43_source_events.csv"), sev)
    write_csv(os.path.join(args.out_dir, "sb43_source_pairs.csv"), spr)
    rows = []
    for st, sc in sorted(scores.items()):
        for (a, b), v in sorted(sc.items()):
            r = dict(station=st, a=a, b=b)
            r.update({k: v.get(k) for k in ("counted", "q", "hit", "d_pair", "n_ref", "reason")})
            rows.append(r)
    write_csv(os.path.join(args.out_dir, "sb43_source_station_scores.csv"), rows)
    src = source_decisions(scores, [(p["a"], p["b"]) for p in pairs])
    write_csv(os.path.join(args.out_dir, "sb43_source_decisions.csv"),
              [dict(a=a, b=b, **v) for (a, b), v in sorted(src.items())])
    # ---- grade
    prim = "%.1f-%.1f" % zw.BAND
    core = {(r["array"], key(r["a"], r["b"])): r for r in pair_rows if r["band"] == prim}
    graded = grade_all(pairs, core, src, zw.PRIMARY)
    table = []
    for p in pairs:
        k = key(p["a"], p["b"])
        row = dict(p)
        for arr in ("YKA", "ILAR"):
            c = core.get((arr, k), {})
            row["label_" + arr] = c.get("label_" + zw.PRIMARY, "not measured")
            row["D_" + arr] = c.get(zw.PRIMARY)
            row["floor_" + arr] = c.get("floor_" + zw.PRIMARY)
        d = src.get(k, {})
        row.update(source=d.get("decision", "untestable"), strict=d.get("strict"),
                   n_stations=d.get("n_stations"), hits=d.get("hits"), median_q=d.get("median_q"))
        table.append(row)
    write_csv(os.path.join(args.out_dir, "sb43_graded_pairs.csv"), table)
    s.update(window=zw.PRIMARY, band=prim, graded=graded,
             headline=graded["primary_R_N_YKA"]["grade"],
             n_source_stations=len(scores), minutes=round((time.time() - t0) / 60.0, 1),
             finished=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    dump(spath, s)
    print(json.dumps(jsonable(dict(headline=s["headline"], graded=graded))), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default="/data")
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--time-budget-min", type=float, default=420.0)
    ap.add_argument("--list-only", action="store_true",
                    help="query ComCat, write the event and pair lists, and stop")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
