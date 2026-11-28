#!/usr/bin/env python3
# arcpilot 0.1.0 -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
"""Blind PKIKP detection pilot at the ARCES (northern Norway) and SPITS (Svalbard)
arrays for the South Sandwich Islands repeating earthquakes of Wang et al. (2024).

For every event and array it reports only: whether open data exist, how many
vertical elements cover the window, and the signal-to-noise ratio of a
delay-and-sum beam around the predicted ak135 PKIKP time. It never compares the
waveforms of two events, never cross-correlates, and never writes a waveform or
a beam, so a later pre-registered similarity test on these arrays stays blind.

Pre-registration: findings/2026-11-28-arctic-arrays-pilot-plan.md (repo
munimtechnologies/inner-core-repeaters).
"""
import argparse
import csv
import io
import json
import math
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import numpy as np

VERSION = "0.1.0"
FDSN = "https://eida.geo.uib.no/fdsnws"
ARRAYS = {"ARCES": {"pattern": "AR*", "ref": "ARA0"},
          "SPITS": {"pattern": "SP*", "ref": "SPA0"}}
CHANNEL_PRIORITY = ["HHZ", "BHZ", "SHZ"]
PRIMARY_BAND = (1.0, 3.0)
SECOND_BAND = (0.7, 2.0)
SIG_WIN = (-2.0, 8.0)      # s relative to predicted PKIKP
NOISE_WIN = (-62.0, -12.0)  # s relative to predicted PKIKP
PRE = 90.0                  # s of data requested before predicted PKIKP
POST = 40.0                 # s of data requested after predicted PKIKP
FS_OUT = 40.0               # Hz, common beam grid
DETECT_SNR = 2.0            # primary: beam RMS ratio, 1-3 Hz
MIN_ELEMENTS = 3
KM_PER_DEG = 111.195
R_EARTH_KM = 6371.0
ERA_SPLITS = (2008.5, 2020.2678)  # 2020.2678 = 2020-04-08 (YKA firmware fix; prereg 40)

# Multiplet A of Wang et al. (2024) = M03-24 of Zhang & Wen (2026); Wang's printed
# 724 is corrected to 734 (prereg 39 amendment 1). x2024 = us6000mk65, the
# 2024-03-21 member used by Zhang & Wen (2026), not in Wang et al.'s catalogue.
M0324 = ["712", "718", "734", "742", "848", "854", "859", "x2024"]
DISPUTED = ("848", "854")  # 2020-07-11 / 2022-03-07
LATE_M0324 = ("848", "854", "859", "x2024")
# Wang et al. (2024) Supplementary Table 3 memberships (A corrected as above).
MULTIPLETS = {
    "A": ["712", "718", "734", "742", "848", "854", "859"],
    "B": ["702", "708", "723", "739", "757", "862"],
    "C": ["704", "706", "713", "827", "849"],
    "D": ["807", "810", "825", "833"],
    "E": ["719", "754", "811", "822", "857"],
    "F": ["709", "730", "744", "856"],
    "G": ["802", "715", "830", "758", "860"],
    "H": ["808", "824", "837", "851"],
    "I": ["733", "745", "853", "861"],
    "J": ["716", "737", "852"],
    "K": ["705", "711", "729"],
    "L": ["701", "726", "753"],
    "M": ["812", "823", "842"],
    "N": ["809", "707", "756"],
    "O": ["720", "736", "845"],
    "P": ["727", "752", "801"],
}
EXCLUDED_MULTIPLETS = ("I", "M")  # Wang et al.: "not good repeaters", "too noisy"
FEAS_MIN_PAIRS = 20
FEAS_MIN_MULTIPLETS = 4
FEAS_MIN_M0324 = 5


def parse_time(s):
    s = s.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def decimal_year(epoch):
    dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
    y0 = datetime(dt.year, 1, 1, tzinfo=timezone.utc).timestamp()
    y1 = datetime(dt.year + 1, 1, 1, tzinfo=timezone.utc).timestamp()
    return dt.year + (epoch - y0) / (y1 - y0)


def fdsn_time(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")


def read_events(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("lat", "lon", "depth", "mag"):
            r[k] = float(r[k])
        r["epoch"] = parse_time(r["time"])
    return rows


def gc_dist_az(lat1, lon1, lat2, lon2):
    """Great-circle distance (deg) and azimuth (deg, from point 1 to point 2) on a sphere."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    d = math.degrees(math.acos(max(-1.0, min(1.0, c))))
    az = math.degrees(math.atan2(math.sin(dl) * math.cos(p2),
                                 math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))
    return d, az % 360.0


def offsets_km(lat0, lon0, lat, lon):
    east = R_EARTH_KM * math.radians(lon - lon0) * math.cos(math.radians(lat0))
    north = R_EARTH_KM * math.radians(lat - lat0)
    return east, north


def plane_wave_delays(east, north, baz_deg, slow_s_per_km):
    """Arrival-time offset of each element relative to the reference for a plane wave
    coming from back-azimuth baz: elements displaced toward the source arrive earlier."""
    b = math.radians(baz_deg)
    return -slow_s_per_km * (np.asarray(east, float) * math.sin(b) + np.asarray(north, float) * math.cos(b))


def bandpass(x, fs, band):
    from scipy.signal import butter, sosfiltfilt
    x = np.asarray(x, float)
    x = x - x.mean()
    sos = butter(4, list(band), btype="bandpass", fs=fs, output="sos")
    return sosfiltfilt(sos, x)


def rms(x):
    x = np.asarray(x, float)
    return float(np.sqrt(np.mean(x * x))) if x.size else float("nan")


def snr(x, t, sig_win=SIG_WIN, noise_win=NOISE_WIN):
    x = np.asarray(x, float)
    t = np.asarray(t, float)
    sig = (t >= sig_win[0]) & (t <= sig_win[1])
    noi = (t >= noise_win[0]) & (t <= noise_win[1])
    n = rms(x[noi])
    if not np.isfinite(n) or n <= 0 or not sig.any():
        return float("nan"), float("nan")
    return rms(x[sig]) / n, float(np.max(np.abs(x[sig]))) / n


def beam(series, times, delays, tgrid):
    """Delay-and-sum: element i is read at t + delay_i, so arrivals line up at the reference time."""
    out = np.zeros(len(tgrid))
    for x, tt, tau in zip(series, times, delays):
        out += np.interp(np.asarray(tgrid) + tau, tt, x)
    return out / max(1, len(series))


def parse_station_text(text):
    coords = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("|")
        if len(f) < 4:
            continue
        coords[f[1].strip()] = (float(f[2]), float(f[3]))
    return coords


def choose_traces(traces):
    """One gap-free vertical trace per station, preferring HHZ > BHZ > SHZ, then the longest."""
    best = {}
    for tr in traces:
        ch = tr.stats.channel
        if ch not in CHANNEL_PRIORITY:
            continue
        d = tr.data
        if np.ma.isMaskedArray(d) and np.ma.getmaskarray(d).any():
            continue
        sta = tr.stats.station
        cur = best.get(sta)
        rank = CHANNEL_PRIORITY.index(ch)
        if cur is None:
            best[sta] = tr
            continue
        crank = CHANNEL_PRIORITY.index(cur.stats.channel)
        if rank < crank or (rank == crank and tr.stats.npts > cur.stats.npts):
            best[sta] = tr
    return best


def multiplet_pairs(detected):
    pairs, mults = 0, 0
    for name, evs in MULTIPLETS.items():
        if name in EXCLUDED_MULTIPLETS:
            continue
        k = len([e for e in evs if e in detected])
        n = k * (k - 1) // 2
        pairs += n
        if n > 0:
            mults += 1
    return pairs, mults


def feasibility(detected):
    """Pre-registered testability rules (plan section 4). detected: set of wang_no strings."""
    det = set(detected)
    m_det = [e for e in M0324 if e in det]
    pairs, mults = multiplet_pairs(det)
    return {
        "m0324_detected": m_det,
        "disputed_pair_usable": all(e in det for e in DISPUTED),
        "m0324_replication_feasible": (len(m_det) >= FEAS_MIN_M0324 and "718" in det
                                       and any(e in det for e in LATE_M0324)),
        "usable_pairs": pairs,
        "multiplets_with_pairs": mults,
        "general_test_feasible": pairs >= FEAS_MIN_PAIRS and mults >= FEAS_MIN_MULTIPLETS,
    }


def fetch(url, timeout=90, tries=3):
    last = ""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "arcpilot/" + VERSION + " (open research)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status == 204:
                    return b"", 204
                return r.read(), r.status
        except urllib.error.HTTPError as e:
            if e.code in (204, 404):
                return b"", e.code
            last = "HTTP %d" % e.code
        except Exception as e:  # network trouble: retry
            last = type(e).__name__ + ": " + str(e)[:120]
        time.sleep(5 * (k + 1))
    raise IOError(last)


def process(ev, arr, coords, model, stream_reader):
    spec = ARRAYS[arr]
    row = {"wang_no": ev["wang_no"], "comcat_id": ev["comcat_id"], "time": ev["time"], "mag": ev["mag"],
           "array": arr, "status": "", "n_elements": 0, "channels": "", "fs": ""}
    ref = coords.get(spec["ref"])
    if ref is None:
        lat0 = float(np.mean([c[0] for c in coords.values()]))
        lon0 = float(np.mean([c[1] for c in coords.values()]))
    else:
        lat0, lon0 = ref
    dist, baz = gc_dist_az(lat0, lon0, ev["lat"], ev["lon"])
    row["dist_deg"] = round(dist, 3)
    row["baz_deg"] = round(baz, 2)
    arrivals = model.get_travel_times(source_depth_in_km=max(0.0, ev["depth"]), distance_in_degree=dist,
                                      phase_list=["PKIKP", "PKiKP"])
    pk = [a for a in arrivals if a.name == "PKIKP"]
    pki = [a for a in arrivals if a.name == "PKiKP"]
    if not pk:
        row["status"] = "no_pkikp"
        return row
    t_p = pk[0].time
    p_deg = pk[0].ray_param_sec_degree
    row["t_pkikp_s"] = round(t_p, 2)
    row["p_s_per_deg"] = round(p_deg, 4)
    row["pkikp_refl_minus_df_s"] = round(pki[0].time - t_p, 2) if pki else ""
    t_arr = ev["epoch"] + t_p
    url = ("%s/dataselect/1/query?network=NO&station=%s&channel=%%3FHZ&starttime=%s&endtime=%s&nodata=404"
           % (FDSN, spec["pattern"], fdsn_time(t_arr - PRE), fdsn_time(t_arr + POST)))
    data, code = fetch(url)
    if not data:
        row["status"] = "nodata_%d" % code
        return row
    st = stream_reader(data)
    try:
        st.merge(method=1, fill_value=None)
    except Exception:
        pass
    chosen = choose_traces(list(st))
    series = {PRIMARY_BAND: [], SECOND_BAND: []}
    times, east, north, chans, rates = [], [], [], set(), set()
    single = []
    for sta, tr in sorted(chosen.items()):
        if sta not in coords:
            continue
        fs = float(tr.stats.sampling_rate)
        tt = (tr.stats.starttime.timestamp - t_arr) + np.arange(tr.stats.npts) / fs
        if tt.size == 0 or tt[0] > NOISE_WIN[0] - 5 or tt[-1] < SIG_WIN[1] + 5:
            continue
        x = np.asarray(tr.data, float)
        ok = True
        filt = {}
        for band in (PRIMARY_BAND, SECOND_BAND):
            y = bandpass(x, fs, band)
            noi = (tt >= NOISE_WIN[0]) & (tt <= NOISE_WIN[1])
            n = rms(y[noi])
            if not np.isfinite(n) or n <= 0:
                ok = False
                break
            filt[band] = y / n
        if not ok:
            continue
        for band in filt:
            series[band].append(filt[band])
        single.append(snr(filt[PRIMARY_BAND], tt)[0])
        times.append(tt)
        e, nn = offsets_km(lat0, lon0, coords[sta][0], coords[sta][1])
        east.append(e)
        north.append(nn)
        chans.add(tr.stats.channel)
        rates.add("%g" % fs)
    row["n_elements"] = len(times)
    row["channels"] = "+".join(sorted(chans))
    row["fs"] = "+".join(sorted(rates))
    if len(times) < MIN_ELEMENTS:
        row["status"] = "too_few_elements"
        return row
    delays = plane_wave_delays(east, north, baz, p_deg / KM_PER_DEG)
    tgrid = np.arange(NOISE_WIN[0] - 2.0, SIG_WIN[1] + 2.0, 1.0 / FS_OUT)
    for band, tag in ((PRIMARY_BAND, "1_3"), (SECOND_BAND, "07_2")):
        b = beam(series[band], times, delays, tgrid)
        r, pk_ = snr(b, tgrid)
        row["snr_rms_" + tag] = round(r, 3)
        row["snr_peak_" + tag] = round(pk_, 3)
    row["single_med_snr_rms_1_3"] = round(float(np.nanmedian(single)), 3)
    row["max_abs_delay_s"] = round(float(np.max(np.abs(delays))), 4)
    row["status"] = "ok"
    return row


def is_detected(row):
    return row.get("status") == "ok" and float(row.get("snr_rms_1_3", 0) or 0) >= DETECT_SNR


def summarize(rows, events):
    epoch_of = {e["wang_no"]: e["epoch"] for e in events}
    out = {"version": VERSION, "detect_rule": "beam RMS SNR (1-3 Hz, -2..+8 s vs -62..-12 s around ak135 PKIKP) >= %g with >= %d elements" % (DETECT_SNR, MIN_ELEMENTS),
           "arrays": {}}
    bins = [(0, 4.8), (4.8, 5.0), (5.0, 5.2), (5.2, 5.4), (5.4, 9.9)]
    for arr in ARRAYS:
        rs = [r for r in rows if r["array"] == arr]
        ok = [r for r in rs if r["status"] == "ok"]
        det = {r["wang_no"] for r in rs if is_detected(r)}
        statuses = {}
        for r in rs:
            statuses[r["status"]] = statuses.get(r["status"], 0) + 1
        by_mag = []
        for lo, hi in bins:
            v = [float(r["snr_rms_1_3"]) for r in ok if lo <= float(r["mag"]) < hi]
            by_mag.append({"mag_lo": lo, "mag_hi": hi, "n_ok": len(v),
                           "median_snr_rms_1_3": round(float(np.median(v)), 3) if v else None,
                           "n_detected": sum(1 for x in v if x >= DETECT_SNR)})
        eras = []
        edges = (-1e9, ERA_SPLITS[0], ERA_SPLITS[1], 1e9)
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = [r for r in rs if lo <= decimal_year(epoch_of[r["wang_no"]]) < hi]
            eras.append({"from": lo if lo > -1e8 else None, "to": hi if hi < 1e8 else None,
                         "n_events": len(sel), "n_ok": sum(1 for r in sel if r["status"] == "ok"),
                         "n_detected": sum(1 for r in sel if is_detected(r))})
        m = []
        for w in M0324:
            r = next((x for x in rs if x["wang_no"] == w), None)
            if r is not None:
                m.append({"wang_no": w, "comcat_id": r["comcat_id"], "status": r["status"],
                          "n_elements": r["n_elements"], "snr_rms_1_3": r.get("snr_rms_1_3"),
                          "detected": is_detected(r)})
        out["arrays"][arr] = {"n_events": len(rs), "statuses": statuses, "n_ok": len(ok),
                              "n_detected": len(det), "by_magnitude": by_mag, "by_era": eras,
                              "m0324": m, "feasibility": feasibility(det)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default="events.csv")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--sleep", type=float, default=0.5)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    import os
    from obspy import read
    from obspy.taup import TauPyModel
    os.makedirs(a.out_dir, exist_ok=True)
    events = read_events(a.events)
    if a.limit:
        events = events[:a.limit]
    model = TauPyModel("ak135")
    coords = {}
    for arr, spec in ARRAYS.items():
        txt, code = fetch("%s/station/1/query?network=NO&station=%s&level=station&format=text" % (FDSN, spec["pattern"]))
        coords[arr] = parse_station_text(txt.decode("utf-8", "replace"))
        print(arr, "elements in metadata:", len(coords[arr]), flush=True)
    reader = lambda b: read(io.BytesIO(b), format="MSEED")
    rows = []
    for ev in events:
        for arr in ARRAYS:
            try:
                row = process(ev, arr, coords[arr], model, reader)
            except Exception as e:
                row = {"wang_no": ev["wang_no"], "comcat_id": ev["comcat_id"], "time": ev["time"],
                       "mag": ev["mag"], "array": arr, "n_elements": 0,
                       "status": "error: " + (type(e).__name__ + " " + str(e))[:100].replace(",", ";")}
            rows.append(row)
            print(row["wang_no"], arr, row["status"], row.get("n_elements"), row.get("snr_rms_1_3", ""), flush=True)
            time.sleep(a.sleep)
    cols = ["wang_no", "comcat_id", "time", "mag", "array", "status", "dist_deg", "baz_deg", "t_pkikp_s",
            "p_s_per_deg", "pkikp_refl_minus_df_s", "n_elements", "channels", "fs", "max_abs_delay_s",
            "snr_rms_1_3", "snr_peak_1_3", "snr_rms_07_2", "snr_peak_07_2", "single_med_snr_rms_1_3"]
    with open(os.path.join(a.out_dir, "arcpilot_events.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    summ = summarize(rows, events)
    with open(os.path.join(a.out_dir, "arcpilot_summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    for arr, s in summ["arrays"].items():
        print(arr, "ok", s["n_ok"], "detected", s["n_detected"], "feasibility", json.dumps(s["feasibility"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
