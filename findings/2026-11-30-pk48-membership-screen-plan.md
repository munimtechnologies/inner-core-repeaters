# Pre-registration 48, step 1: which post-2024 South Sandwich earthquakes repeat Wang et al.'s multiplets? (a coda-blind screen at the Kazakh arrays)

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-30 ~19:00Z. Text CC BY 4.0, code (`pk48s/`) Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

**Status: FROZEN before `pk48screen-v1` has run.** No waveform of any event after 2024-06-12 has been compared with
any other waveform by us at any Kazakh array. What we have seen is listed below.

## Why

Pre-registration 45 found that at the Kazakh arrays MKAR, KKAR and ABKAR, South Sandwich repeating earthquakes
from Wang et al.'s (2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4))
multiplets look more alike in the PKIKP coda the closer they sit on Wang et al.'s turn-back clock than on the
calendar, and that this lean survives a signal-to-noise control and is not carried by one family (mean partial
Q 0.235, bootstrap share above zero 0.968; `results/kz45-v1/kz45_summary.json`). Every one of those earthquakes was
known when the clock was proposed. The strongest possible check is **out of sample**: earthquakes that happened
after the paper was published, which nobody could have used to build the clock.

The clock, \( c(t) = t \) for \( t \le 2008.5 \), else \( 2008.5 - (t - 2008.5)/2.5 \), puts an earthquake in
mid-2024 to late 2025 at \( c \approx 2001.6 \)-\(2002.1\). So it predicts that a new repeat should look most like
its family's 2001-2004 members (21-24 years earlier) and its 2020s members, and least like its 1990s and
2008-2012 members. The calendar predicts the 2020s members first and the 2001-2004 members among the last.

**The wow, if it works:** the first out-of-sample confirmation of inner-core backtracking, from earthquakes that
happened after the claim was published, on a path beneath East Africa far from the North American arrays the claim
was built on. If it fails, it is the first prospective failure of the clock.

## What we had seen before freezing

1. pk48count-v1 (`results/pk48count-v1/`, count only, no waveform read): 634 ComCat events (M >= 4.3) in the South
   Sandwich box from 2024-06-12 to 2026-11-30; 161 lie within 25 km of a measured multiplet's ComCat centroid.
   EarthScope serves KZ data in the PKIKP window for 82 of the 161 (MKAR 82, KKAR 82, ABKAR 81, BVAR 82), every one
   from 2024-06-16 to 2025-09-29; every event from 2025-10-11 on returns "no data" at all four arrays (presumably
   a data-release delay, not checked). Per family, events with data at >= 2 of MKAR/KKAR/ABKAR: A 4, B 15, C 3, D 1,
   E 1, F 8, G 3, H 1, J 9, K 12, L 3, N 7, O 4, P 11 (each event counted once, at its nearest centroid; they sum to 82).
2. Everything in `results/kz45-v1/` and `results/kzsim-v1/` (old-event pairs only).
3. Nothing about any post-2024 waveform.

## The screen (step 1, this job)

A ComCat location within 25 km does not make an earthquake a repeat. Wang et al. chose members by waveform
similarity. We judge membership by the **main PKIKP pulse only**, with the coda the clock test needs left unread.

Code: `pk48s/pk48screen.py` 0.1.0. It builds the raw (no response removal) Kazakh beams exactly as kzsim 0.1.0 /
arcsim 0.1.0 do, from the same pinned code (`pk48s/fetch_pinned.py`: arcpilot bc8eddb with its events.csv, arcsim
c4d6642, kzpilot 6ec8db2). Detection is arcpilot's (beam SNR >= 2, >= 3 elements). For each pair it runs
arcsim's `align` on the shared-element beams: the best correlation, cc_align, in -2..+3 s around predicted PKIKP
with lag <= 3 s. **It keeps cc_align, the lag and the element count, and never evaluates the +3..+10 s coda
window** (a unit test checks that only the alignment window is ever correlated).

Pair sets per array (multiplets I and M excluded as in arcsim; x2024 not used):
- *within*: two old members of the same multiplet;
- *cross*: an old member e and each old member of every other multiplet whose ComCat centroid is within 25 km of e;
- *new*: a candidate (ComCat event after 2024-06-12 within 25 km of a multiplet centroid, not a known member) and
  each old member of every such multiplet.

**Membership rule (fixed here).** Per graded array (MKAR, KKAR, ABKAR) the threshold T is the 95th percentile
(nearest rank) of the unordered *cross* cc_align values; undefined with fewer than 30. Event x *matches* multiplet G
at an array if the median cc_align of x with G's detected old members (x left out) is >= T. x is a **member** of G
if it matches at >= 2 graded arrays. A candidate that qualifies for several multiplets goes to the one with the
highest mean of its per-array medians. BVAR is computed and reported, never used.

**Calibration (same rule on old events):** recovery = share of old members that are members of their own multiplet;
false-member rate = share of (old member, neighbouring multiplet) cases that pass. Both are counted only where >= 2
graded arrays are measured. Report only: pair-level AUC of within vs cross cc_align per array; member counts at
fixed thresholds 0.8 and 0.9.

## Decision (step 2), fixed here

Pre-registration 48 proper (the coda test on new members) is frozen **only if** the false-member rate is <= 0.10,
recovery is >= 0.50, and at >= 2 graded arrays there are >= 20 new-old member pairs from >= 4 multiplets (the
qualification rule of pre-registration 45). Otherwise it is **parked**: we say so publicly and wait for KZ data
from late 2025 on to be released, rather than loosen the rule.

If it goes ahead, the plan for pre-registration 48 (to be frozen before any coda is computed) reuses
pre-registration 45 unchanged: D = D_raw at +3..+10 s from arcsim's pair code, Q_p = partial Spearman
rho(D, |dc| . s) - rho(D, |dt| . s) with s = min SNR, mean over qualifying MKAR/KKAR/ABKAR, joint whole-multiplet
bootstrap, computed **only on new-old pairs**.

## Forecast (ours)

Screen verdict: freeze 30%, park 70% (we expect most nearby events not to repeat, and the main-pulse correlation
may not separate neighbouring multiplets well). If frozen, our prior for the eventual prereg-48 headline
"survives SNR control" is about 25%, the same as for pre-registration 45.

## Limits fixed now

- cc_align and the coda D come from the same beams, so a noisy event tends to have both low cc_align and high D.
  The gate uses only the -2..+3 s window, but with a lag of up to 3 s the shifted window of the second event can
  reach +6 s. The clock test's SNR partial control addresses the shared-noise part, not all of it.
- Membership by the main pulse at three neighbouring arrays is weaker than Wang et al.'s multi-station criteria.
  The calibration measures how weak.
- KZ data stop at 2025-09-29 at EarthScope today; later events cannot enter until they are released.
- The arrays lie along nearly the same path, so they are not independent witnesses.

## Searches for prior work (2026-11-30, ~18:40Z)

1. Web: "inner core rotation 2025 repeating earthquakes South Sandwich new doublets after 2024 prediction test":
   no published test of the 2024 clock on post-publication doublets. Closest: Vidale et al. 2025 (Nat. Geosci.,
   [10.1038/s41561-025-01642-2](https://doi.org/10.1038/s41561-025-01642-2)), extended pairs, data to 2024; and a
   2026 preprint mapping inner-core surface change with one cluster 2003-2024. Our own ILAR forecast tests (P2, P3)
   were untestable at M >= 5.0.
2. Web: "inner core backtracking prospective test 2025 2026 Kazakhstan array PKIKP coda": only our repository; a 2023
   study used Kazakh arrays for inner-core-boundary structure, not for temporal change.
3. Earlier this week (11-29/11-30): Semantic Scholar's 34 citers of Wang et al. 2024; Zhang & Wen 2026 JGR
   ([10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)) uses a 2024-03-21 member, not later events at
   Kazakh arrays.

## Job

Inspiron, `inspiron/run_pk48s.sh`: venv python 3.12 (obspy, numpy, scipy), `python fetch_pinned.py`, `python -m
unittest -v test_pk48screen`, `python pk48screen.py --events events.csv --candidates pk48_candidates.csv`
(the pk48count-v1 list, copied unchanged), reading the kzsim-v1 waveform cache read-only. Outputs
`pk48s_summary.json`, `pk48s_events.csv`, `pk48s_pairs.csv` (cc_align only), `pk48s_calibration.csv`,
`pk48s_members.csv`.
