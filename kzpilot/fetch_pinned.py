#!/usr/bin/env python3
# fetch_pinned.py -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Download arcpilot 0.1.0 and its events.csv from the pinned commit of
munimtechnologies/inner-core-repeaters (bc8eddb, 2026-11-28) next to this file, so
kzpilot uses exactly the Arctic pilot's detection code and event list, unchanged."""
import os
import sys
import time
import urllib.request

PIN = "bc8eddb2cbbb6af43ef6892da99c673e94d2991b"
BASE = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/%s/arcpilot/" % PIN
FILES = {"arcpilot.py": 'VERSION = "0.1.0"', "events.csv": "wang_no,comcat_id,time,lat,lon,depth,mag"}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for name, marker in FILES.items():
        body = None
        for k in range(5):
            try:
                req = urllib.request.Request(BASE + name, headers={"User-Agent": "kzpilot (MV2, Munim, Inc.)"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = r.read().decode("utf-8")
                break
            except Exception as e:  # noqa: BLE001
                print("retry", name, repr(e)[:120], flush=True)
                time.sleep(10 * (k + 1))
        if not body or marker not in body:
            print("FAILED to fetch pinned", name, flush=True)
            return 1
        with open(os.path.join(here, name), "w", newline="") as f:
            f.write(body)
        print("fetched", name, len(body), "bytes", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
