# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0.
# Made with AI agents working in MV2's name.
"""Fetch the frozen arm-T grader (gradet 0.1.0) from the public repository and wait until the
m2-v1 outputs it reads are public, so gradet-v1 grades exactly the committed files.

Writes gradet.py and test_gradet.py into --dest and fetch_report.json with their git blob SHA-1s.
Exits non-zero if the inputs never appear (the grader would otherwise read an empty file)."""
import argparse
import hashlib
import json
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/"
UA = {"User-Agent": "inner-core-repeaters-gradet-fetch/0.1 (open research job)"}
CODE = ("gradet/gradet.py", "gradet/test_gradet.py")
NEEDED = ("results/m2-v1/m2_pairs.csv", "results/m2-v1/m2measure_summary.json")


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
    ap.add_argument("--dest", default=".")
    ap.add_argument("--wait-min", type=float, default=90.0)
    a = ap.parse_args(argv)
    deadline = time.time() + a.wait_min * 60
    report = {"inputs": {}, "code": {}}
    while True:
        ok = True
        for p in NEEDED:
            d = get(p)
            if not d or len(d) < 100:
                ok = False
                break
            report["inputs"][p] = {"bytes": len(d), "blob_sha1": blob_sha1(d)}
        if ok:
            break
        if time.time() > deadline:
            print("INPUTS NOT PUBLIC after %.0f min; stopping" % a.wait_min)
            return 2
        print("waiting for m2-v1 outputs on main ...", flush=True)
        time.sleep(60)
    for p in CODE:
        d = get(p)
        if not d:
            print("could not fetch", p)
            return 3
        name = p.split("/")[-1]
        with open("%s/%s" % (a.dest, name), "wb") as f:
            f.write(d)
        report["code"][p] = {"bytes": len(d), "blob_sha1": blob_sha1(d)}
    with open("%s/fetch_report.json" % a.dest, "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
