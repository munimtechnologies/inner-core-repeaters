#!/usr/bin/env python3
# fetch_pinned.py (pk48screen) -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Download the pieces pk48screen reuses UNCHANGED, each from its own pinned commit of
munimtechnologies/inner-core-repeaters, next to this file. Same pins as kzsim 0.1.0:

- arcpilot 0.1.0 + events.csv   (commit bc8eddb: detection, Wang et al. event list, multiplets)
- arcsim 0.1.0                  (commit c4d6642: beam building and alignment)
- kzpilot 0.1.0                 (commit 6ec8db2: Kazakh network, data centre, element lists)
"""
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/"
PINS = [
    ("bc8eddb2cbbb6af43ef6892da99c673e94d2991b", "arcpilot/arcpilot.py", "arcpilot.py", 'VERSION = "0.1.0"'),
    ("bc8eddb2cbbb6af43ef6892da99c673e94d2991b", "arcpilot/events.csv", "events.csv",
     "wang_no,comcat_id,time,lat,lon,depth,mag"),
    ("c4d66421394be84d400fa049d3fa6784b0f3235f", "arcsim/arcsim.py", "arcsim.py", 'VERSION = "0.1.0"'),
    ("6ec8db22522845f9a65e5f06aee9345475fe0f8e", "kzpilot/kzpilot.py", "kzpilot.py", 'VERSION = "0.1.0"'),
]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    for sha, path, name, marker in PINS:
        body = None
        for k in range(5):
            try:
                req = urllib.request.Request(RAW + sha + "/" + path,
                                             headers={"User-Agent": "pk48screen (MV2, Munim, Inc.)"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = r.read().decode("utf-8")
                break
            except Exception as e:  # noqa: BLE001
                print("retry", path, repr(e)[:120], flush=True)
                time.sleep(10 * (k + 1))
        if not body or marker not in body:
            print("FAILED to fetch pinned", path, "at", sha, flush=True)
            return 1
        with open(os.path.join(here, name), "w", newline="") as f:
            f.write(body)
        print("fetched", path, "at", sha[:7], len(body), "bytes", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
