#!/usr/bin/env python3
"""lg47count: count legacy Yellowknife (YKA) waveforms for the pre-2007 inner-core multiplet members.

MV2, Munim, Inc. Apache-2.0. Written with AI agents working in his name; no human expert has
checked it yet. Part of https://github.com/munimtechnologies/inner-core-repeaters .

Why: every YKA measurement in this repository so far (zw33, zw36, m2-v1, sb43, xfer44) fetched
CN YK* from EarthScope, which holds the array's 40 Hz stream only from 2007. xfer44-v1 therefore
found "no data" at YKA for all 9 pre-2007 members of the graded multiplets (A, C, F, J, O), so
25 of the 32 graded decade-apart pairs were never measured at YKA. Natural Resources Canada's own
FDSN service lists the legacy short-period elements (YKB0-9, YKR1-9, SHZ, 20 Hz) from 1989-01-25 to
2014-04, and on 2026-11-30 it returned waveforms for 8 of the 9 events (one not checked).

This job COUNTS before anything is frozen. It is blind to the inner-core labels:
  1. For each event it fetches YKA from NRCan (pre-2014) and EarthScope (2007+), runs the frozen
     sb43 0.1.0 / zw33 0.1.0 processing unchanged, and writes how many elements pass and whether
     the event stack is usable (zw33.MIN_COMMON).
  2. For each of the 25 graded long pairs that were "not measured" at YKA in xfer44-v1 it runs
     zw33.measure_pair and keeps ONLY the direct-P gate (ok_direct, reason and gate statistics);
     every core-coda label, D value and floor is dropped before anything is written or printed.
  3. Cross-path check (report in full): for three events held by both archives (2007, 2012, 2013),
     the NRCan stack is compared with the EarthScope stack of the SAME event. A data path that is
     fit for use should come out "same" there.
Nothing here grades a hypothesis. A later, separate pre-registration may use the counts.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import traceback
import urllib.parse
import urllib.request

VERSION = "0.1.0"
UA = "inner-core-repeaters lg47count (MV2, Munim, Inc.)"
SB43_URL = ("https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/"
            "sb43/sb43.py")
NRCAN = "https://www.earthquakescanada.nrcan.gc.ca"
EARTHSCOPE = "https://service.earthscope.org"
COMCAT = "https://earthquake.usgs.gov/fdsnws/event/1/query"
NRCAN_END = "2014-04-01"      # legacy YKB/YKR epochs end 2014-04-02 in NRCan station metadata
EARTHSCOPE_START = "2007-01-01"  # first YKA data via EarthScope in xfer44-v1 (2007-03-23)

# The 9 pre-2007 members of the graded multiplets (xfer44-v1 xfer44_core_fetch.csv: YKA "no data").
PRE2007 = ("usp00065uk", "usp0008ct4", "usp0008t10", "usp0009aw9", "usp000a8mp", "usp000b8b4",
           "usp000bt5x", "usp000c3yx", "usp000dsnt")
# Events held by both archives, for the cross-path check.
CONTROLS = ("usp000f787", "usp000jm37", "usc000hjka")
# The 25 graded long pairs with YKA label "not measured" in xfer44-v1 (a, b, multiplet).
LONG_PAIRS = (
    ("usp0009aw9", "usp000bt5x", "A"), ("usp0009aw9", "usp000fz4d", "A"),
    ("usp0009aw9", "usp000hute", "A"), ("usp0009aw9", "us7000am0e", "A"),
    ("usp0009aw9", "us6000h2wz", "A"), ("usp0009aw9", "us6000ittv", "A"),
    ("usp000bt5x", "us6000ittv", "A"),
    ("usp00065uk", "usp0008ct4", "C"), ("usp00065uk", "usp000a8mp", "C"),
    ("usp00065uk", "usp000jm37", "C"), ("usp00065uk", "us6000c6sf", "C"),
    ("usp0008ct4", "usp000a8mp", "C"), ("usp0008ct4", "usp000jm37", "C"),
    ("usp0008ct4", "us6000c6sf", "C"), ("usp000a8mp", "usp000jm37", "C"),
    ("usp000a8mp", "us6000c6sf", "C"),
    ("usp0008t10", "usp000dsnt", "F"), ("usp0008t10", "usp000jwcf", "F"),
    ("usp0008t10", "us6000hm6g", "F"), ("usp000dsnt", "usp000jwcf", "F"),
    ("usp000dsnt", "us6000hm6g", "F"),
    ("usp000b8b4", "usp000gwuv", "J"), ("usp000b8b4", "us7000g8fw", "J"),
    ("usp000c3yx", "usp000gwse", "O"), ("usp000c3yx", "us70007pxg", "O"),
)
# Keys of zw33.measure_pair output that may be written in the blind count. Everything else
# (core labels, D values, floors, coda statistics) is dropped.
GATE_KEYS = ("ok_direct", "reason")


def gate_only(r):
    """Keep only the direct-P gate of a measure_pair result (blind to core-coda outcomes)."""
    out = {}
    for k, v in r.items():
        lk = k.lower()
        if k in GATE_KEYS or (lk.startswith("direct") or lk.startswith("n_common")):
            if "coda" in lk or lk.startswith("label") or lk.startswith("d_"):
                continue
            out[k] = v
    return out


def needed_events():
    ids = set(CONTROLS)
    for a, b, _m in LONG_PAIRS:
        ids.update((a, b))
    return sorted(ids)


def sources_for(date):
    """Archives that should hold YKA for an event on this date (ISO yyyy-mm-dd)."""
    out = []
    if date < NRCAN_END:
        out.append("nrcan")
    if date >= EARTHSCOPE_START:
        out.append("earthscope")
    return out


def pair_sources(date_a, date_b):
    """Source used for each member in the blind gate count: NRCan before 2007, else EarthScope."""
    return tuple("nrcan" if d < EARTHSCOPE_START else "earthscope" for d in (date_a, date_b))


def http_get(url, tries=4, wait=15):
    last = ""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as ex:  # noqa: BLE001
            last = repr(ex)[:200]
            time.sleep(wait * (k + 1))
    print("GET failed", url, last, flush=True)
    return None


def load_sb43(pin):
    os.makedirs(pin, exist_ok=True)
    body = http_get(SB43_URL)
    if not body or 'VERSION = "0.1.0"' not in body:
        return None, None
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    with open(os.path.join(pin, "sb43.py"), "w", encoding="utf-8") as f:
        f.write(body)
    if pin not in sys.path:
        sys.path.insert(0, pin)
    import sb43  # noqa: E402
    return sb43, sha


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default="/data")
    ap.add_argument("--out-dir", default="/out")
    args = ap.parse_args(argv)
    os.makedirs(args.out_dir, exist_ok=True)
    s = dict(version=VERSION, started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             blind="core-coda labels, D values and floors of the long pairs are never written")
    spath = os.path.join(args.out_dir, "lg47_summary.json")
    pin = os.path.join("/tmp", "lg47_pinned")
    sb, sha = load_sb43(pin)
    if sb is None:
        s["error"] = "sb43.py 0.1.0 could not be loaded"
        sb_dump(spath, s)
        return 2
    s["sb43_sha256"] = sha
    zw = sb.load_pinned(pin, "zw33", sb.ZW33_COMMIT, "0.1.0")
    if zw is None:
        s["error"] = "zw33 0.1.0 could not be loaded"
        sb_dump(spath, s)
        return 2
    s["pins"] = dict(zw33=sb.ZW33_COMMIT)
    from obspy.clients.fdsn import Client
    from obspy.taup import TauPyModel
    model = TauPyModel("ak135")
    clients = {
        "nrcan": Client(base_url=NRCAN, _discover_services=False, user_agent=UA, timeout=120),
        "earthscope": Client(base_url=EARTHSCOPE, _discover_services=False, user_agent=UA,
                             timeout=120),
    }
    # ---- events from ComCat
    events = {}
    for eid in needed_events():
        text = http_get(COMCAT + "?" + urllib.parse.urlencode(dict(format="csv", eventid=eid)))
        rows = sb.parse_comcat_csv(text) if text else []
        if rows:
            events[eid] = sb.event_dict(rows[0])
        else:
            print("EVENT missing", eid, flush=True)
        time.sleep(1)
    s["n_events"] = len(events)
    # ---- fetch + process per event and source
    stacks = {"nrcan": {}, "earthscope": {}}
    ev_rows = []
    for eid in sorted(events, key=lambda k: str(events[k]["origin"])):
        ev = events[eid]
        for src in sources_for(ev["date"]):
            cache = os.path.join(args.data_dir, "lg47", src)
            os.makedirs(cache, exist_ok=True)
            row = dict(source=src, event=eid, date=ev["date"], pre2007=eid in PRE2007)
            try:
                st, inv, how = sb.fetch_array(clients[src], zw, model, "YKA", ev, cache)
            except Exception as ex:  # noqa: BLE001
                st, inv, how = None, None, "fetch exception " + repr(ex)[:120]
            row.update(how=how, n_traces=len(st) if st is not None else 0)
            if st is not None:
                row["stations"] = ";".join(sorted({tr.stats.station for tr in st}))
                row["sampling_rates"] = ";".join(
                    "%g" % x for x in sorted({float(tr.stats.sampling_rate) for tr in st}))
                try:
                    tr, meta = sb.process_stream(zw, st, inv, ev, "YKA", zw.BAND, model)
                    stk, info = zw.event_stack(tr)
                    row.update(info)
                    row["n_processed_ok"] = len(tr)
                    row["usable"] = len(stk) >= zw.MIN_COMMON
                    row["element_notes"] = " | ".join(
                        "%s: %s" % (k, v.split(" loc=")[0]) for k, v in sorted(meta.items()))
                    if stk:
                        stacks[src][eid] = stk
                except Exception as ex:  # noqa: BLE001
                    traceback.print_exc()
                    row.update(usable=False, error=repr(ex)[:160])
            else:
                row["usable"] = False
            print("EVENT", src, eid, ev["date"], row["how"], row["n_traces"], row.get("usable"),
                  flush=True)
            ev_rows.append(row)
            time.sleep(5 if src == "nrcan" else 1)
    sb.write_csv(os.path.join(args.out_dir, "lg47_events.csv"), ev_rows)
    # ---- blind gate count on the 25 long pairs
    pair_rows = []
    for a, b, m in LONG_PAIRS:
        if a not in events or b not in events:
            pair_rows.append(dict(a=a, b=b, multiplet=m, both_stacks=False, ok_direct=False,
                                  reason="event missing in ComCat"))
            continue
        sa, sb_ = pair_sources(events[a]["date"], events[b]["date"])
        row = dict(a=a, b=b, multiplet=m, date_a=events[a]["date"], date_b=events[b]["date"],
                   source_a=sa, source_b=sb_)
        xa, xb = stacks[sa].get(a), stacks[sb_].get(b)
        row["both_stacks"] = xa is not None and xb is not None
        if row["both_stacks"]:
            try:
                row.update(gate_only(zw.measure_pair(xa, xb)))
            except Exception as ex:  # noqa: BLE001
                row.update(ok_direct=False, reason="exception " + repr(ex)[:120])
        else:
            row.update(ok_direct=False, reason="no stack")
        print("GATE", a, b, m, row["both_stacks"], row.get("ok_direct"), flush=True)
        pair_rows.append(row)
    sb.write_csv(os.path.join(args.out_dir, "lg47_pairs_gate.csv"), pair_rows)
    # ---- cross-path check (same event, two archives): reported in full
    cross = []
    for eid in CONTROLS:
        xa, xb = stacks["nrcan"].get(eid), stacks["earthscope"].get(eid)
        row = dict(event=eid, date=events.get(eid, {}).get("date"),
                   nrcan_stack=xa is not None, earthscope_stack=xb is not None)
        if xa is not None and xb is not None:
            try:
                r = zw.measure_pair(xa, xb)
                row.update({k: v for k, v in r.items() if not isinstance(v, (list, dict))})
            except Exception as ex:  # noqa: BLE001
                row["error"] = repr(ex)[:160]
        print("CROSS", row, flush=True)
        cross.append(row)
    sb.write_csv(os.path.join(args.out_dir, "lg47_crosspath.csv"), cross)
    # ---- summary
    pre = [r for r in ev_rows if r["source"] == "nrcan" and r["pre2007"]]
    s.update(
        pre2007_events_nrcan_fetched=sum(1 for r in pre if r["how"] in ("fetched", "cache")),
        pre2007_events_nrcan_usable=sum(1 for r in pre if r.get("usable")),
        pre2007_usable_ids=sorted(r["event"] for r in pre if r.get("usable")),
        long_pairs=len(pair_rows),
        long_pairs_both_stacks=sum(1 for r in pair_rows if r.get("both_stacks")),
        long_pairs_ok_direct=sum(1 for r in pair_rows if r.get("ok_direct") is True),
        ok_direct_by_multiplet={m: sum(1 for r in pair_rows if r["multiplet"] == m and
                                       r.get("ok_direct") is True) for m in "ACFJO"},
        crosspath_labels={r["event"]: r.get("label_" + zw.PRIMARY) for r in cross},
        finished=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    sb_dump(spath, s)
    print("SUMMARY", json.dumps(s, default=str), flush=True)
    return 0


def sb_dump(path, s):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1, default=str)


if __name__ == "__main__":
    sys.exit(main())
