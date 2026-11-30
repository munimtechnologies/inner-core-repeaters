# Pre-registration 44, transfer side: no decade-apart family pair can enter the test (2026-11-30)

MV2, Munim, Inc. Work carried out with AI agents working in his name; no human expert has checked it. Text CC BY 4.0.

Plan: [findings/2026-11-29-prereg44-calibrated-transfer-plan.md](2026-11-29-prereg44-calibrated-transfer-plan.md) (frozen 2026-11-29 ~17:30Z).
Measurement: job xfer44-v1 (xfer44 0.1.0, sb43 pinned at c0cc13b2), run on the Inspiron (Ubuntu, CPython 3.12.16) 2026-11-29 19:55-20:16Z, unit tests 11/11 OK, step 2 exit 0. Outputs in [results/xfer44-v1/](../results/xfer44-v1/).

The calibration half (sb43-v1) finished on the Inspiron at 23:20Z with exit 0, but its outputs are not yet back on a machine that can commit them. So the **primary grade is not given here**. This note only records what the long-baseline half already fixes, because those numbers decide what the primary grade can be.

## What the long-baseline measurement found

32 graded long-baseline member pairs (origin times at least 730 days apart; 2.3 to 26.8 years; multiplets A 10, C 10, F 6, J 3, O 3) and 5 report-only pairs (I), as the plan specified (`xfer44_graded_pairs.csv`).

| Array | same | changed | nd | not measured |
|---|---|---|---|---|
| YKA (all 37 pairs) | 0 | 4 | 8 | 25 |
| ILAR (all 37 pairs) | 0 | 0 | 21 | 16 |

- Of the four YKA *changed* labels, three are report-only multiplet-I pairs. Only **one graded pair is measured at YKA**: F 2012-12-03 / 2022-05-19, *changed* (D_c310 = 0.278, floor 0.011).
- That pair's mantle-P vote is S (4 hits of 7 stations, median q = 1.0). Class C(c) needs every counted q < c <= 0.5, so it is outside C(c) at every level on the menu.
- No graded pair is measured at ILAR.
- YKA returned no waveforms for the 9 member events before 2007 (1993-12-30 to 2005-06-10) through the data path pinned in zw33 0.1.0, so every pair with a pre-2007 member is *not measured* there. ILAR returned data for every event from 2001 on.

## What this fixes about the grade

For every level c on the menu, n_L(c) = 0 at YKA and at ILAR. The plan's transfer grades all need n_L >= 6. So, whatever sb43 shows:

- if a calibrated level c\* exists at YKA, the primary grade is **untestable** (n_L < 6);
- otherwise it is sb43's step-1 status, **no calibrated level** or **calibration untestable**.

The three informative transfer grades (change beyond the short-baseline level, no excess change, inconclusive), forecast together at 20%, can no longer happen. The forecast gave the three remaining outcomes 80% (no calibrated level 40%, calibration untestable 15%, untestable at transfer 25%). The same holds for ILAR's secondary grade. Secondary outcome 2 (unconditional comparison at YKA) has a long-baseline side of one pair (1 of 1 changed), so it will say almost nothing.

## Why it matters

Pre-registration 44 was the plan's route to crediting a decadal coda change to the path once source differences are controlled. With the archive path pinned in our code, that route is closed for the Wang et al. (2024) multiplets in the M03-24 area. The YKA pairs that can be measured are few, and the one graded pair that is measured fails the source test. What sb43 can still decide is the calibration question on its own: whether any mantle-P level makes South Sandwich quakes months apart look the same in YKA core waves.

## Limits and next steps

- "nd" and "not measured" are zw33 0.1.0's own labels. They are applied unchanged, not re-derived here.
- Earthquakes Canada's National WaveForm Archive holds continuous YKA data from August 1989 (legacy YKB/YKR element codes), served by its FDSN web service. An earlier job in this repository read those elements. Adding that path would bring the pre-2007 members back, but only as a **new** pre-registration. Pre-registration 44 is graded with the code it froze.
- sb43-v1's outputs will be committed under results/sb43-v1/ and graded in full when they are copied back (pre-registration 43, then 44's step 1 at YKA and ILAR).
