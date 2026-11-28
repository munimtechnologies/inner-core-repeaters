# Pre-registration 41: does the inner core "turn back" on a third path? A blind similarity test at the Arctic arrays SPITS and ARCES

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-28. Text CC BY 4.0, code (`arcsim/`) Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

**Status: FROZEN** at 2026-11-28 ~20:45Z. At that time, no waveform of any South Sandwich event at ARCES or SPITS had
been compared with another by us, and the blind detection pilot (`arcpilot-v1`, pre-registered in
`findings/2026-11-28-arctic-arrays-pilot-plan.md`, v0.46.0) had **not yet returned**. Nothing of its output has been
seen. This plan is therefore written before we know whether the arrays detect the events at all.

## Question

Wang, Vidale et al. (2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)) read the
South Sandwich Islands (SSI) repeating earthquakes, recorded at ILAR (Alaska) and YKA (Canada), as an inner core that
rotated forward until about 2008.5 and then went back about 2.5 times more slowly, so that late events "match again"
early ones. Zhang & Wen (2026, JGR Solid Earth, [10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)) read the
same kind of data as local, episodic changes of the inner-core surface beneath those paths, with quiescence and
recovery. Every published doublet test of these claims uses inner-core regions sampled by paths to North America or
Central Asia.

A rigid inner core that turned back returns **all** of its structure to earlier positions at the same time. On any
other path with enough lateral structure to change at all, pairs of repeating events should then look more alike the
closer they are on the *turn-back clock*, not on the calendar. The PKIKP rays from the SSI to SPITS (Svalbard, about
139.6 deg) and ARCES (northern Norway, about 133.7 deg) turn beneath West Africa, roughly 55-60 deg of longitude from
the YKA path. Local surface episodes beneath the Americas predict nothing for this path.

**The wow, if it works:** the first doublet test of inner-core backtracking on a third, independent inner-core region
with the same repeating earthquakes.

## Data

- Events: the 121 events of `arcpilot/events.csv` (Wang et al.'s events with a USGS ComCat match plus us6000mk65,
  the 2024-03-21 M03-24 member), as pinned at commit `bc8eddb2cbbb6af43ef6892da99c673e94d2991b`.
- Multiplets: Wang et al.'s Supplementary Table 3 as coded in arcpilot 0.1.0 (A with 734 for the misprinted 724;
  I and M excluded). x2024 joins multiplet A only for the M03-24 test (section 6), never for the general test.
- Waveforms and station responses: NORSAR arrays ARCES (AR*) and SPITS (SP*), network NO, open at
  eida.geo.uib.no (fdsnws dataselect and station), vertical channels only.

## 1. Detection and testability (unchanged from the pilot)

The job imports arcpilot 0.1.0 unchanged from the pinned commit and recomputes each event's detection row with it
(1-3 Hz beam RMS SNR >= 2.0 with >= 3 elements). The pilot's testability rules apply per array: T3 (>= 20 usable
within-multiplet pairs from >= 4 multiplets) gates the general test; T1 (>= 5 of 8 M03-24 events including 718 and
at least one of 848/854/859/x2024) gates the M03-24 test. The pilot's own grading follows its plan and is unaffected.

## 2. Measurement (arcsim 0.1.0)

For every detected event: each vertical element's trace (one per element, HHZ > BHZ > SHZ, gap-free, as the pilot)
is corrected to ground velocity with its FDSN station response (pre-filter 0.2-0.5-8-12 Hz, water level 60),
band-passed 1-3 Hz, divided by its own noise RMS (-62 to -12 s before predicted ak135 PKIKP), and shifted by the
plane-wave PKIKP delay onto a common 40 Hz grid from -66 to +16 s.

For every within-multiplet pair at an array, the two beams are the means over the elements **both** events have
(at least 3; otherwise the pair is not usable). The second beam is aligned to the first by the lag (at most 3 s) that
maximises the correlation in -2 to +3 s around predicted PKIKP. Then

- **D = D_late = 1 - cc** in +3 to +10 s at that lag (the late PKIKP coda, as D_c310 at YKA);
- D_full = 1 - cc in -2 to +10 s (report only); D_raw = D_late without response correction (report only).

## 3. Clock and statistic

Decimal years t. The turn-back clock is Wang et al.'s: c(t) = t for t <= 2008.5, else 2008.5 - (t - 2008.5)/2.5.

\( Q = \rho_S(D, |\Delta c|) - \rho_S(D, |\Delta t|) \) over the usable pairs of an array, where \(\rho_S\) is the
Spearman rank correlation (average ranks for ties). Q > 0 means D follows the turn-back clock better than the
calendar. Spread: whole-multiplet bootstrap, 2,000 resamples with replacement, seed 0; f_pos and f_neg are the shares
of finite resampled Q above and below 0.

Calibration set C: usable pairs with both events before 2008.5, where both clocks agree. rho_C = Spearman(D, |dt|),
bootstrap as above with seed 1. C is **enough** with >= 10 pairs from >= 3 multiplets, and **calibrated** if also
rho_C > 0 and f_pos_C >= 0.95.

## 4. What counts as usable

The general test is **feasible** at an array if pilot rule T3 holds there and at least 20 usable pairs (finite D)
from at least 4 multiplets remain after the >= 3 common-element rule.

## 5. Headline per array (SPITS and ARCES graded separately)

1. Not feasible: **untestable**.
2. Q > 0 and f_pos >= 0.95: **backtracking**. Waveform change on this third path follows the turn-back clock.
3. Q < 0 and f_neg >= 0.95: **monotone**. Change follows the calendar better than the turn-back clock.
4. Otherwise, if C is enough but not calibrated: **flat**. No resolvable change with time apart even before 2008.5;
   this path shows no measurable inner-core change at these magnitudes.
5. Otherwise: **unresolved**.

## 6. M03-24 test (needs T1 at the array)

Anchor 718 (2003-03-21). Late events 848, 854, 859, x2024 (2020-2024; on Wang et al.'s clock all at about 2002-2004);
mid events 734, 742 (2008, 2011). With at least 2 usable late pairs and 1 usable mid pair with the anchor:

- every late D below every mid D: **repeats** (the YKA/ILAR pattern of change and return is seen on the new path);
- every late D above every mid D: **reversed**;
- otherwise **mixed**. Too few pairs or T1 failing: **untestable**.

## 7. Report only (never changes a headline)

Q with D_raw and with D_full (bootstrap shares); Q over pairs whose dominant channel code is the same for both
events; Q over pairs that straddle no instrument change (SPITS 2004-08-11 and 2015-05-05, ARCES 2014-09-17);
Spearman of D with the smaller event SNR; D of the disputed pair 848/854 and its rank among usable pairs at most
2 years apart; Q and both rho over all M03-24 pairs including x2024; median D by years apart (0-2, 2-5, 5-10, 10+).

## 8. What each reading predicts

- Rigid one-turn backtracking (Wang et al. 2024) or the multidecadal oscillation with a turn near 2009 (Yang & Song
  2023): backtracking (and repeats), if the West African inner core has structure that a rotation of a few tenths of
  a degree can change at 1-3 Hz; otherwise flat.
- Local, episodic surface change beneath the American paths only (Zhang & Wen 2026): flat or unresolved.
- Instrument or processing artifacts, which grow with calendar time: monotone (the response correction and the
  report-only controls are there to expose this).

## 9. Forecast (ours, before any data)

SPITS: untestable 55%, backtracking 8%, monotone 5%, flat 12%, unresolved 20%.
ARCES: untestable 50%, backtracking 8%, monotone 5%, flat 12%, unresolved 25%.
M03-24 at either array: untestable 75%, repeats 8%, mixed 12%, reversed 5%.

## 10. Job

`arcsim-v1`: python:3.12; setup `pip install numpy scipy obspy` and `python fetch_pinned.py` (arcpilot.py and
events.csv from the pinned commit); run `python -m unittest -v test_arcsim` and
`python arcsim.py --events events.csv --data-dir /data --out-dir /out`. Network on, 1 CPU, 1 GB, 150 min. The job
records whether this plan is public on `main` when it starts and grades nothing if it is not. Outputs:
`arcsim_summary.json`, `arcsim_pairs.csv`, `arcsim_events.csv`.

## 11. Limits fixed now

- The events are small (median mb about 4.9); the pilot may find too few detections, and then nothing is graded.
- At ARCES, PKIKP and the inner-core reflection PKiKP arrive close together, so D there measures a blend.
- One clock (Wang et al.'s turn and ratio) is tested; no clock is fitted. A different turn date or rate could fit
  better; that is not this test.
- Pairs share events; the bootstrap resamples whole multiplets for that reason, not single pairs.
- Catalogue locations and ak135 times set the windows; the 3 s lag search absorbs catalogue timing errors.
- A rotation of a few tenths of a degree may change nothing visible on a path with weak lateral structure, so "flat"
  does not refute rotation by itself.

## Searches for prior work (2026-11-28)

1-6: as listed in the pilot plan (same day): no SSI doublet study uses ARCES or SPITS; Pang & Koper's SnT2025 slides
name ILAR, YKA, WRA, TXAR and PDAR only. 7. Web, 20:20Z: "inner core temporal change South Sandwich doublets ARCES SPITS
NORSAR array PKIKP 2026": none (the only NORSAR inner-core temporal work uses Mururoa nuclear tests at the NORSAR
array in southern Norway, a different source and path). 8. Semantic Scholar citations of Zhang & Wen 2026, 20:20Z:
none.
