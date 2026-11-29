# Pre-registration 42: does the inner core "turn back" beneath East Africa? A blind similarity test at four Kazakh arrays

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29. Text CC BY 4.0, code (`kzsim/`) Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

**Status: FROZEN** at 2026-11-29 ~04:30Z. At that time we had not compared any waveform of a South Sandwich event at the
Kazakh arrays with another, and the blind detection pilot (`kzpilot-v1`, pre-registered in
`findings/2026-11-29-central-asia-arrays-pilot-plan.md`, v0.51.0) had **not returned**. It was still queued for compute.
We have seen none of its output. Like Pre-registration 41 for the Arctic arrays, this plan is written before we know
whether these arrays detect the events at all.

## Question

Wang, Vidale et al. (2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)) read the
South Sandwich Islands (SSI) repeating earthquakes recorded at ILAR (Alaska) and YKA (Canada) as an inner core that rotated
forward until about 2008.5 and then went back about 2.5 times more slowly. Zhang & Wen (2026, JGR Solid Earth,
[10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)) read the same kind of data as local, episodic changes of the
inner-core surface. On the Central Asian path the two camps have already disagreed, but only from single stations: Yang & Song
(2022, GRL, [10.1029/2022GL098393](https://doi.org/10.1029/2022GL098393)) read SSI doublets at AAK and KZA as rotation, while
Tian & Wen (2023, GRL, [10.1029/2023GL103173](https://doi.org/10.1029/2023GL103173)) read them as surface change. Single
stations cannot see the small (mostly mb 4.8-5.3) multiplet events behind the 2024 backtracking claim.

A rigid inner core that turned back returns all of its structure to earlier positions at the same time. On the paths from the
SSI to the Kazakh arrays, whose PKIKP rays turn beneath central and East Africa (approximate path midpoints 5-12 S, 23-39 E),
pairs of repeating events should then look more alike the closer they are on the turn-back clock than on the calendar.

**The wow, if it works:** the first array test of inner-core backtracking beneath East Africa with the same small repeating
earthquakes, on the path where the rotation and surface-change camps have argued from single stations.

## Data

- Events, multiplets and detection: exactly as Pre-registration 41 (`arcpilot/events.csv` and arcpilot 0.1.0 at commit
  `bc8eddb2cbbb6af43ef6892da99c673e94d2991b`; multiplets from Wang et al.'s Supplementary Table 3 with A's 724 read as 734,
  I and M left out; x2024 = us6000mk65 joins multiplet A only for the M03-24 test).
- Arrays, data centre and element lists: exactly as the Kazakh pilot (kzpilot 0.1.0 at commit
  `6ec8db22522845f9a65e5f06aee9345475fe0f8e`): network KZ at service.earthscope.org; Makanchi MKAR (MK01-09, open from
  2000-08-28), Borovoye BVAR (BVA1-9, 2002-07-15), Karatau KKAR (KK01-09, 2001-12-11), Akbulak ABKAR (AB01-09, 2003-12-28);
  short-period vertical SHZ elements only (Geotech GS-21, 40 Hz).

## 1-3. Detection, measurement, clock and statistic (Pre-registration 41, unchanged)

kzsim 0.1.0 runs **arcsim 0.1.0 unchanged** (commit `c4d66421394be84d400fa049d3fa6784b0f3235f`), routed to the Kazakh arrays the
way kzpilot routes arcpilot. Everything below is arcsim's, as frozen in
`findings/2026-11-28-prereg41-arctic-similarity-plan.md`:

- Detected: 1-3 Hz beam RMS SNR >= 2.0 with >= 3 elements. T1 (M03-24) and T3 (>= 20 usable pairs from >= 4 multiplets) per
  array, as the pilots.
- Each element corrected to ground velocity with its FDSN response, band-passed 1-3 Hz, divided by its noise RMS (-62 to -12 s
  before predicted ak135 PKIKP), shifted by its plane-wave PKIKP delay onto a 40 Hz grid. Pair beams use the elements both events
  share (>= 3), aligned by the best correlation in -2..+3 s (lag <= 3 s). **D = 1 - cc in +3..+10 s** at that lag.
- Clock c(t) = t for t <= 2008.5, else 2008.5 - (t - 2008.5)/2.5.
  \( Q = \rho_S(D, |\Delta c|) - \rho_S(D, |\Delta t|) \) per array; whole-multiplet bootstrap (2,000, seed 0) gives f_pos and
  f_neg; calibration set C = pairs with both events before 2008.5 (enough: >= 10 pairs from >= 3 multiplets; calibrated:
  rho_C > 0 with f_pos_C >= 0.95, seed 1).

## 4. Headlines

**Per array** (MKAR, BVAR, KKAR, ABKAR graded separately), Pre-registration 41 section 5: untestable / backtracking
(Q > 0, f_pos >= 0.95) / monotone (Q < 0, f_neg >= 0.95) / flat (C enough but not calibrated) / unresolved. M03-24 test per
array, section 6: repeats / reversed / mixed / untestable (anchor 718 = 2003-03-21; late 848, 854, 859, x2024; mid 734, 742).
ABKAR opened after 718, so its M03-24 test is untestable by construction.

**Path verdict (new in this plan, because four arrays are tested at once):** over the arrays with a graded headline
(backtracking, monotone, flat or unresolved):

1. none graded: **untestable**;
2. at least one backtracking and at least one monotone: **conflicting**;
3. backtracking at one array with f_pos >= 0.9875 (= 1 - 0.05/4, a Bonferroni bar for four arrays), or at two or more arrays:
   **backtracking on the Central Asian path**;
4. the same rule for monotone with f_neg: **monotone**;
5. every graded array flat: **flat**;
6. otherwise **unresolved**.

A single array at 0.95 <= f_pos < 0.9875 is reported as that array's headline but does not carry the path verdict.

## 5. Report only (never changes a headline)

Everything Pre-registration 41 section 7 reports. Instrument-change dates: the KZ station metadata (EarthScope, 2026-11-29)
lists one SHZ epoch per element with no end time, so no instrument change is listed. The "no instrument change" Q equals the
full Q here, which we say plainly rather than invent dates. **KZ timing check:** per array, over usable pairs, the median
|alignment lag|, the share of pairs with |lag| > 1 s, Spearman(lag, t2 - t1) and Spearman(cc_align, |t2 - t1|). A clock that
drifts with calendar time would show as a lag trend. We had to check this kind of error at YKA (Ackerley 2026, SRL,
[10.1785/0220260111](https://doi.org/10.1785/0220260111)). Catalogue location errors also move the lag, so this is a flag for
the write-up, not a test.

## 6. What each reading predicts

- Rigid one-turn backtracking (Wang et al. 2024) or a multidecadal oscillation turning near 2009 (Yang & Song 2023):
  backtracking (and repeats at MKAR, BVAR or KKAR), if the East African inner core has structure that a rotation of a few tenths
  of a degree changes at 1-3 Hz; otherwise flat.
- Local, episodic surface change confined to the regions beneath the American paths: flat or unresolved. Tian & Wen (2023)
  argue that the AAK/KZA region also changes locally. That would allow change here without a clock pattern, so it predicts
  unresolved or monotone rather than backtracking.
- Instrument, timing or processing artifacts that grow with calendar time: monotone, with a lag trend in section 5.

## 7. Forecast (ours, before any data)

Path verdict: untestable 72%, backtracking 6%, monotone 5%, conflicting 2%, flat 5%, unresolved 10%.
Per array untestable: MKAR 80%, BVAR 85%, KKAR 90%, ABKAR 90% (the pilot forecast's T3 failure rates).
M03-24 at any array: untestable 88%, repeats 4%, mixed 6%, reversed 2%.

## 8. Job

`kzsim-v1`: python:3.12; setup `pip install numpy scipy obspy` and `python fetch_pinned.py` (arcpilot.py + events.csv,
arcsim.py and kzpilot.py from their pinned commits); run `python -m unittest -v test_kzsim` and
`python kzsim.py --events events.csv --data-dir /data --out-dir /out`. Network on, 1 CPU, 1 GB, 240 min. The job records whether
this plan (containing "Pre-registration 42") is public on `main` when it starts, and grades nothing if it is not. Outputs:
`kzsim_summary.json` (arcsim's per-array grades plus a `kzsim` block with the path verdict and timing report),
`kzsim_pairs.csv`, `kzsim_events.csv`.

**If the pilot closes the line** (kzpilot-v1 finds no array testable), this job still runs; every array will then come out
untestable by the same rules, and that is recorded with the pilot's dated note. If kzpilot-v1 fails for a code reason and is
fixed, this plan stands; kzsim pins kzpilot 0.1.0 and would be re-filed against the fixed version with an addendum.

## 9. Limits fixed now

- The events are small; most likely nothing is graded (section 7).
- At KKAR and ABKAR (about 128.7 deg) PKIKP and PKiKP arrive close together, so D there measures a blend. MKAR and BVAR (about
  136-137 deg) are the cleaner analogues of YKA.
- One clock is tested (Wang et al.'s turn and ratio); no clock is fitted.
- The four arrays sit along about 2,000 km of nearly the same path, so their headlines are not independent. The path rule's
  Bonferroni bar is for multiplicity, not independence.
- Pairs share events, so the bootstrap resamples whole multiplets. Catalogue locations and ak135 times set the windows.
- A rotation of a few tenths of a degree may change nothing visible where lateral structure is weak, so "flat" does not refute
  rotation by itself.

## Searches for prior work (2026-11-29, 03:50-04:20Z)

1. Semantic Scholar, citations of Wang et al. 2024 (15 papers dated 2026): none is a South Sandwich doublet test at Kazakh
   arrays. The newest, Wang, Pang & Vidale (2026, EPSL 692, 120274, "Waveform fingerprints of moving scatterers: application to
   temporal changes in Earth's inner core"), is closed access with no abstract in Crossref or Semantic Scholar. Its title
   describes modelling of moving scatterers, and its arrays are not known to us.
2. Web: "inner core temporal change repeating earthquakes 2026 South Sandwich PKIKP new study": nothing after Zhang & Wen 2026.
3. Web: "'inner core' rotation OR 'inner core boundary' seismic paper November 2026": no new study. Wu et al. (2026, GRL,
   [10.1029/2025GL119295](https://doi.org/10.1029/2025GL119295)) use SSI to Alaska and Kuril to Argentina, with no Kazakh arrays.
4. Web: Ruoyan Wang's AGU25 talk "Nonharmonic Oscillation of Inner Core Differential Rotation in Recent Decades": the
   abstract text could not be retrieved, and no published version was found.
5. The pilot plan's four searches (same day): only single-station work on this path (Wen 2006; Yang & Song 2022; Tian & Wen
   2023). The only Makanchi inner-core study is on structure, not temporal change
   ([10.1038/s41467-023-42177-7](https://doi.org/10.1038/s41467-023-42177-7)).
