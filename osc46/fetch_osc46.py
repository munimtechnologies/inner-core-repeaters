# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0.
# Made with AI agents working in MV2's name.
"""Fetch the frozen pre-registration 46 job (osc46 0.1.0), m2core 0.1.0 and the committed m2-v1 inputs
from the public repository into --dest, after waiting until the plan is public (so nothing is
computed before the plan is frozen in the open).

Writes fetch_report.json with git blob SHA-1s of everything fetched, and whether the local copy of
osc46.py (the job's workdir) matches the public one. The job runs the PUBLIC copies."""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/"
UA = {"User-Agent": "inner-core-repeaters-osc46-fetch/0.1 (open research job)"}
PLAN = "findings/2026-11-29-prereg46-oscillation-plan.md"
FILES = {
    "osc46/osc46.py": "osc46.py",
    "osc46/test_osc46.py": "test_osc46.py",
    "m2core/m2core.py": "m2core.py",
    "results/m2-v1/m2_pairs.csv": "m2_pairs.csv",
    "results/m2-v1/m2core/m2_summary.json": "m2_summary.json",
    "results/m2-v1/m2core/m2_units.csv": "m2_units.csv",
}


def get(path, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(RAW + path + "?t=%d" % int(time.time()), headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            time.sleep(5 * (i + 1))
    return None


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="frozen")
    ap.add_argument("--wait-min", type=float, default=120.0)
    a = ap.parse_args(argv)
    os.makedirs(a.dest, exist_ok=True)
    deadline = time.time() + a.wait_min * 60
    while True:
        plan = get(PLAN)
        code = get("osc46/osc46.py")
        if plan and len(plan) > 500 and code and len(code) > 500:
            break
        if time.time() > deadline:
            print("PLAN OR CODE NOT PUBLIC after %.0f min; stopping" % a.wait_min)
            return 2
        print("waiting for the prereg 46 plan and osc46.py on main ...", flush=True)
        time.sleep(60)
    report = {"plan": {"path": PLAN, "bytes": len(plan), "blob_sha1": blob_sha1(plan)}, "files": {}}
    for path, name in FILES.items():
        d = get(path)
        if not d or len(d) < 100:
            print("could not fetch", path)
            return 3
        with open(os.path.join(a.dest, name), "wb") as f:
            f.write(d)
        report["files"][path] = {"bytes": len(d), "blob_sha1": blob_sha1(d)}
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osc46.py")
    if os.path.exists(here):
        with open(here, "rb") as f:
            local = f.read()
        report["local_osc46_blob_sha1"] = blob_sha1(local)
        report["local_matches_public"] = blob_sha1(local) == report["files"]["osc46/osc46.py"]["blob_sha1"]
    with open(os.path.join(a.dest, "fetch_report.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
