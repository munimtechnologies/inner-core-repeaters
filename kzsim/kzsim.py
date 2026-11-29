#!/usr/bin/env python3
# kzsim 0.1.0 -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Pre-registration 42: do South Sandwich repeating-earthquake pairs recorded at four open
Kazakh arrays (network KZ: Makanchi, Borovoye, Karatau, Akbulak), whose PKIKP rays turn
beneath central/East Africa, change and come back the way a rigid inner core that turned
around about 2008.5 predicts?

Plan (frozen before the detection pilot kzpilot-v1 returned and before any waveform
comparison at these arrays): findings/2026-11-29-prereg42-central-asia-similarity-plan.md
in github.com/munimtechnologies/inner-core-repeaters.

Nothing here is new method. It runs pre-registration 41's code (arcsim 0.1.0) UNCHANGED on
the Kazakh arrays, routed the way the Kazakh pilot (kzpilot 0.1.0) routes the Arctic pilot,
all three pinned by commit (fetch_pinned.py). It swaps only: the plan it checks, the
instrument-change dates (none in the KZ metadata), and the output file names. It adds one
pre-registered path-level verdict over the four per-array headlines (plan section 4).
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import urllib.request

import arcpilot as ap
import arcsim as asim
import kzpilot as kz

VERSION = "0.1.0"
PINS = {"arcpilot": "bc8eddb2cbbb6af43ef6892da99c673e94d2991b",
        "arcsim": "c4d66421394be84d400fa049d3fa6784b0f3235f",
        "kzpilot": "6ec8db22522845f9a65e5f06aee9345475fe0f8e"}
PLAN_URL = ("https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/findings/"
            "2026-11-29-prereg42-central-asia-similarity-plan.md")
PLAN_MARK = b"Pre-registration 42"
# Station metadata (EarthScope, KZ, 2026-11-29): one SHZ epoch per element, from the open date
# to now, no end time, so no instrument change is listed. Empty -> no pair straddles a change.
CHANGE_DATES = {"MKAR": (), "BVAR": (), "KKAR": (), "ABKAR": ()}
N_ARRAYS = 4
STRONG = 1.0 - 0.05 / N_ARRAYS     # 0.9875: one array alone carries the path verdict
GRADED = ("backtracking", "monotone", "flat", "unresolved")
NOT_PUBLIC = "not graded: plan not public at start"


def install():
    kz.install()
    asim.CHANGE_DATES = dict(CHANGE_DATES)
    asim.PLAN_URL = PLAN_URL


def num(x):
    return float(x) if isinstance(x, (int, float)) and math.isfinite(float(x)) else float("nan")


def path_verdict(arrays):
    """Plan section 4: one verdict for the Central Asian path from the per-array headlines."""
    heads = {a: v.get("general", {}).get("headline", "untestable") for a, v in arrays.items()}
    graded = [a for a in sorted(heads) if heads[a] in GRADED]
    if not graded:
        return {"verdict": "untestable", "graded_arrays": [], "headlines": heads}
    bt = [a for a in graded if heads[a] == "backtracking"]
    mono = [a for a in graded if heads[a] == "monotone"]
    strong_bt = [a for a in bt if num(arrays[a]["general"].get("f_pos")) >= STRONG]
    strong_mono = [a for a in mono if num(arrays[a]["general"].get("f_neg")) >= STRONG]
    if bt and mono:
        v = "conflicting"
    elif bt and (strong_bt or len(bt) >= 2):
        v = "backtracking"
    elif mono and (strong_mono or len(mono) >= 2):
        v = "monotone"
    elif all(heads[a] == "flat" for a in graded):
        v = "flat"
    else:
        v = "unresolved"
    return {"verdict": v, "graded_arrays": graded, "headlines": heads, "backtracking_arrays": bt,
            "monotone_arrays": mono, "strong_backtracking": strong_bt, "strong_monotone": strong_mono,
            "strong_threshold": STRONG}


def fval(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def timing_report(rows):
    """Plan section 5 (report only): per array, does the alignment lag drift with calendar time?
    rows: dicts from kzsim_pairs.csv (array, t1, t2, lag_s, cc_align, D, in_wang)."""
    out = {}
    for arr in sorted({r["array"] for r in rows}):
        ps = [r for r in rows if r["array"] == arr and str(r.get("in_wang")) == "True"
              and math.isfinite(fval(r.get("D"))) and math.isfinite(fval(r.get("lag_s")))]
        dt = [fval(r["t2"]) - fval(r["t1"]) for r in ps]
        lag = [fval(r["lag_s"]) for r in ps]
        cca = [fval(r.get("cc_align")) for r in ps]
        absl = sorted(abs(v) for v in lag)
        med = (absl[len(absl) // 2] if len(absl) % 2 else 0.5 * (absl[len(absl) // 2 - 1] + absl[len(absl) // 2])) \
            if absl else float("nan")
        ok = [i for i in range(len(ps)) if math.isfinite(cca[i])]
        out[arr] = {"n_pairs": len(ps), "median_abs_lag_s": med,
                    "share_abs_lag_over_1s": (sum(1 for v in absl if v > 1.0) / len(absl)) if absl else float("nan"),
                    "rho_lag_vs_dt": asim.spearman(lag, dt) if len(ps) >= 3 else float("nan"),
                    "rho_ccalign_vs_absdt": asim.spearman([cca[i] for i in ok], [abs(dt[i]) for i in ok])
                    if len(ok) >= 3 else float("nan")}
    return out


def plan_public(url=PLAN_URL, mark=PLAN_MARK):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "kzsim"}), timeout=60) as r:
            return r.status == 200 and mark in r.read()
    except Exception:  # noqa: BLE001
        return False


def finish(out_dir, public, started):
    """Rename arcsim's outputs, add the kzsim block, and withhold grades if the plan was not public."""
    for stem in ("pairs.csv", "events.csv"):
        src = os.path.join(out_dir, "arcsim_" + stem)
        if os.path.exists(src):
            os.replace(src, os.path.join(out_dir, "kzsim_" + stem))
    js = os.path.join(out_dir, "arcsim_summary.json")
    with open(js) as f:
        s = json.load(f)
    os.remove(js)
    arrays = s.get("arrays", {})
    if not public:
        for arr in arrays:
            arrays[arr]["general"]["headline"] = NOT_PUBLIC
            arrays[arr]["m0324"]["grade"] = NOT_PUBLIC
    pv = path_verdict(arrays) if public else {"verdict": NOT_PUBLIC}
    rows = []
    pcsv = os.path.join(out_dir, "kzsim_pairs.csv")
    if os.path.exists(pcsv):
        with open(pcsv, newline="") as f:
            rows = list(csv.DictReader(f))
    timing = asim.jsonable(timing_report([r for r in rows if "array" in r]))
    s["kzsim"] = {"version": VERSION, "started": started, "plan_url": PLAN_URL, "plan_public": public,
                  "reuses": {k: "%s 0.1.0 at commit %s (unchanged)" % (k, v) for k, v in PINS.items()},
                  "fdsn": ap.FDSN, "network": kz.NETWORK,
                  "elements": {k: v["pattern"] for k, v in kz.ARRAYS.items()},
                  "open_from": kz.OPEN_FROM, "change_dates": {k: list(v) for k, v in CHANGE_DATES.items()},
                  "path": pv, "timing_report_only": timing}
    with open(os.path.join(out_dir, "kzsim_summary.json"), "w") as f:
        json.dump(s, f, indent=1)
    print("path verdict", json.dumps(pv)[:600], flush=True)
    return s


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--events", default="events.csv")
    p.add_argument("--data-dir", default="/data")
    p.add_argument("--out-dir", default="/out")
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args(argv)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    public = plan_public()
    print("plan public:", public, flush=True)
    install()
    os.makedirs(a.out_dir, exist_ok=True)
    rc = asim.main(["--events", a.events, "--data-dir", a.data_dir, "--out-dir", a.out_dir,
                    "--limit", str(a.limit)])
    finish(a.out_dir, public, started)
    return rc


if __name__ == "__main__":
    sys.exit(main())
