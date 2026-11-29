# Pre-registration 44: calibrate the source rule on quakes months apart, then apply it blind to decade-apart pairs (frozen 2026-11-29)

MV2, Munim, Inc. Work carried out with AI agents working in his name; no human expert has checked it. Text CC BY 4.0.

Frozen at about 17:30Z on 2026-11-29. At that time sb43-v1 (pre-registration 43) had not started anywhere and no output of it existed. None of the long-baseline waveform pairs below had been measured with sb43's code path. The code that grades this plan (xfer44 0.1.0) is committed with it.

## Why

Pre-registration 43 asks whether South Sandwich quakes less than a year apart (time in which no published model moves the inner core measurably) come out *changed* on our YKA core-coda measure, D_c310 at 1-2 Hz. Its "How it will be used" section promised a separate pre-registration if they do. This is that pre-registration. It is frozen now, before sb43 returns, so that neither the calibration level nor the transfer test can be tuned to the result.

The question: **is there a mantle-P similarity level at which quakes months apart reliably look the same in the core waves? And if so, do decade-apart pairs of the Wang et al. (2024) multiplets that meet the same level change more often than that?** If they do, the change can be credited to the path (the inner core being the leading candidate). If no level makes short-baseline pairs look the same, the measure cannot tell a source offset from a core change at the levels the field uses. That is a finding about every decadal "change" read from this kind of data.

## Data

**Short-baseline set (calibration):** sb43-v1's own outputs, unchanged: `sb43_graded_pairs.csv` (YKA and ILAR labels) joined to `sb43_source_decisions.csv` (per-station q values) on (a, b). Whichever copy of sb43-v1 finishes first with exit 0 is used (Inspiron or compete queue). A second copy is a reproduction check only.

**Long-baseline set (transfer):** member pairs of Wang et al. (2024, Supplementary Data Table 3) multiplets that lie in the M03-24 cluster, the same area as sb43's 60 km circle: A (Table 3 prints 724; 734 per our amendment 1 of pre-registration 39), C, F, J and O are **graded**; I ("not good repeaters") is **report only**. ComCat matches are those of wsc39.py 0.2.0 (event 711 has none). A pair is included if both members are located, their origin times are at least 730 days apart, and they are not both among the 8 M03-24 reference events. That gives 32 graded pairs (A 10, C 10, F 6, J 3, O 3) and 5 report-only pairs (I).

**Measurement of the long set:** sb43.py 0.1.0 (commit c0cc13b2, pinned) with its own functions unchanged: `core_step` (zw33.py 0.1.0 at YKA and ILAR, D_c310, 1-2 Hz) and `source_step` (mantlep2.py 0.13.0, G2 scoring against the 8 M03-24 events). Only the event list and the pair list differ. The 21 non-reference events are added to the mantle-P pass, as in sb43.

## Definitions

- *Measured* at an array: core label `same` or `changed`.
- q values of a pair: the per-station q of its counted stations (as written by sb43's `source_decisions`).
- **Class C(c):** at least 4 counted stations and every counted q < c. (Such a pair is always N under the network vote, since a hit needs q >= 0.93.) C(0.5) is pre-registration 43's strict class.
- Menu of levels, loosest first: **c = 0.5, 0.4, 0.3, 0.2, 0.1.**

## Step 1: calibration (short-baseline set only)

For each c on the menu: n_S(c) = measured YKA short-baseline pairs in C(c), k_S(c) = how many are *changed*, R_S(c) = k_S / n_S.

- A level is **usable** if n_S(c) >= 8 and R_S(c) <= 0.2.
- **c\*** = the loosest usable level.
- If no level has n_S >= 8: **calibration untestable**.
- If some level has n_S >= 8 but none is usable: **no calibrated level**.

## Step 2: transfer (long-baseline set, graded multiplets)

Only if c\* exists. n_L = measured YKA long-baseline graded pairs in C(c\*), k_L = how many are *changed*, R_L = k_L / n_L. p = one-sided Fisher exact test (hypergeometric upper tail) of k_L out of n_L against k_S(c\*) out of n_S(c\*).

| Grade | Rule |
|---|---|
| **change beyond the short-baseline level** | n_L >= 6, p < 0.05 and R_L >= 0.5 |
| **no excess change** | n_L >= 6 and R_L <= R_S(c\*) + 0.1 |
| **inconclusive** | n_L >= 6, otherwise |
| **untestable** | n_L < 6 |

**Primary outcome:** the grade at YKA (step 2 if c\* exists, otherwise the step-1 status).

## Secondary outcomes (reported, each graded the same way)

1. The same two steps at ILAR, with ILAR's own calibration.
2. Unconditional comparison at YKA: all measured short-baseline pairs against all measured long-baseline graded pairs, whatever their source vote (R and one-sided Fisher p, report only).
3. The YKA calibration table for every level on the menu (n, k, R).
4. Report only: the multiplet-I pairs and every long-baseline pair's label, D_c310, class membership and q values.

## Forecast (written before any data)

Primary: no calibrated level 40%, calibration untestable 15%, untestable at transfer (n_L < 6) 25%, no excess change 8%, inconclusive 5%, change beyond the short-baseline level 7%. The forecast leans on the post-hoc zw36 result (13 of 13 short-baseline YKA pairs changed, 7 of them with source vote N) and on how few YKA long-baseline pairs passed the direct-P gate in earlier jobs.

## How it will be used

- **No calibrated level:** with mantle-P checks at the levels on this menu, the YKA coda measure cannot separate a source difference from a path change in South Sandwich pairs. Decadal *changed* labels from this measure (ours, and readings that rest on similar source checks) cannot be credited to the inner core without a stronger source control, such as relocation of every member pair.
- **Change beyond the short-baseline level:** decade-apart pairs that pass the calibrated source level still change more than months-apart pairs. That is a source-controlled time effect, which an inner-core reading needs.
- **No excess change:** decade-apart pairs change no more than months-apart pairs at the same source level, so a time effect is not seen at that level.
- Every outcome is reported, including untestable.

## Execution

- Job xfer44 (measure) runs now, unchanged, wherever room exists first (the Inspiron through MV2's own runner, or the compete queue). Measuring the long set before sb43 returns is allowed: every rule above is fixed and mechanical.
- Grading is `python xfer44.py --grade --short-dir <sb43 out> --long-dir <xfer44 out> --out-dir <dir>`, standard library only, and is run once both outputs exist (by a later job, or on any machine with Python 3.12).
- What we already know about the long set (stated so the plan is not read as fully blind): the census (wsc39-v2, snr39-v1) gave mantle-P source votes for these member pairs from per-multiplet alignment passes. Multiplet F's 2012 member is odd there. Earlier jobs (zw33-v1, zw36-v1) gave YKA D_c310 for the three F pairs 2005/2012/2022. The levels, thresholds and pair list above were not tuned to those numbers, and xfer44 re-measures every pair in one new pass.
- Limits known now: the long set's mantle-P pass contains different events from sb43's, so q values come from different alignment passes. Catalogue neighbours are not relocated. YKA is the only array with a useful pass rate so far, and pre-1995 events have few usable records.
