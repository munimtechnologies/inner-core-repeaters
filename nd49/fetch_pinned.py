#!/usr/bin/env python3
# fetch_pinned.py (ykand49) -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Download the code ykand49 reuses UNCHANGED, each from its own pinned commit of
munimtechnologies/inner-core-repeaters, next to this file. These are the exact pieces that produced
m2-v1's YKA rows (m2measure 0.1.0 with --mods v080):

- model.py, phases.py, xcorr.py   (commit 7067d4f, v0.8.0)
- yka.py 0.2.0                    (commit 314a42d, the pin inside m0324_check v0.8.0)
- yka_repick.py 0.9.2             (commit e17dab8)
- m2measure.py 0.1.0              (commit a7b58bd: Wang event list and multiplets)

Then it checks that the frozen plan of pre-registration 49 is public on GitHub (waiting up to 40
minutes for it), and saves the copy it saw next to this file, so the run provably started after
the plan was public.
"""
import hashlib
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/"
V080 = "7067d4fc2b0a2fdb1378a1c406dd680c8d0b69b1"
PINS = [
    (V080, "model.py", "model.py", "def "),
    (V080, "phases.py", "phases.py", "class Phases"),
    (V080, "xcorr.py", "xcorr.py", "def measure_pair"),
    ("314a42d1b609d30d35a5aa51e001cf48b11948c6", "yka.py", "yka.py", 'VERSION = "0.2.0"'),
    ("e17dab8133dbcc8dc71b3042f445f16ade0faf10", "yka_repick.py", "yka_repick.py", 'VERSION = "0.9.2"'),
    ("a7b58bdb1d27cfe0fce09fd54ced519d557e5346", "m2measure/m2measure.py", "m2measure.py", 'VERSION = "0.1.0"'),
]
PLAN = "findings/2026-11-30-prereg49-yka-noise-degradation-plan.md"
PLAN_MARKER = "Pre-registration 49"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ykand49 (MV2, Munim, Inc.)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for sha, path, name, marker in PINS:
        body = None
        for k in range(5):
            try:
                body = get(RAW + sha + "/" + path)
                break
            except Exception as e:  # noqa: BLE001
                print("retry", path, repr(e)[:120], flush=True)
                time.sleep(10 * (k + 1))
        if not body or marker not in body:
            print("FAILED to fetch pinned", path, "at", sha, flush=True)
            return 1
        compile(body, name, "exec")
        with open(os.path.join(here, name), "w", newline="") as f:
            f.write(body)
        print("fetched", path, "at", sha[:7], len(body), "bytes", flush=True)
    for k in range(40):
        try:
            body = get(RAW + "main/" + PLAN)
            if PLAN_MARKER in body:
                with open(os.path.join(here, "plan_seen.md"), "w", newline="") as f:
                    f.write(body)
                print("plan public:", PLAN, "sha256", hashlib.sha256(body.encode("utf-8")).hexdigest(),
                      time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), flush=True)
                return 0
        except Exception as e:  # noqa: BLE001
            print("plan not public yet", repr(e)[:120], flush=True)
        time.sleep(60)
    print("FAILED: the frozen plan is not public; not running", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
