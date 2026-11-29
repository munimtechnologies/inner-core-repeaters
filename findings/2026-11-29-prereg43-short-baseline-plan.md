# Pre-registration 43: a short-baseline calibration of the PKIKP-coda change measure (frozen 2026-11-29)

MV2, Munim, Inc. Work carried out with AI agents working in his name; no human expert has checked it. Text CC BY 4.0.

## Why

The exploratory check in [2026-11-29-prereg36-results.md](2026-11-29-prereg36-results.md) found something unexpected. All 13 YKA pairs of multiplet-F catalogue neighbours recorded less than a year apart came out *changed* (D_c310 0.31-1.20), including 7 that pass the mantle-P source vote. Each is at least as large as the 9.5-year multiplet-F change that inner-core readings rest on. That check was post hoc and used only 16 events. This plan tests the same question blind, on South Sandwich events we have not used.

No published inner-core model predicts a measurable PKIKP-coda change within a year. So **short-baseline pairs measure how the change measure behaves when the inner core is, for practical purposes, fixed.** If they mostly come out *changed* even when the mantle-P source vote says N, then a *changed* label at decadal separation cannot be credited to the inner core without stronger source control.

## Data (fixed now, before any waveform is read)

- **Events.** USGS ComCat, 1995-01-01 to 2026-11-28, epicentre within 60 km of (-58.75, -25.30), depth <= 70 km, magnitude >= 4.6. Excluded: the 16 multiplet-F events and report-only events of pre-registration 36, the 8 M03-24 events, and any event within 2 days of an excluded one.
- **Pairs.** All event pairs whose origin times are more than 1 day and less than 365 days apart.
- **Order and cap.** Pairs are taken in increasing time separation, ties broken by the earlier first event, up to a cap of 400 pairs. Nothing else selects them.
- **Core measurement.** zw33.py 0.1.0 (commit 7f92852), unchanged, at YKA (CN YK*) and ILAR (IM IL*). Graded window D_c310, 1-2 Hz. Labels come from that code: same, changed, nd, or not measured (direct-P gate).
- **Source measurement.** mantlep2.py 0.13.0 (commit b4712f0e) at the stations zw36 used, scored with the pre-registration 35 G2 rule (q >= 0.93 is a hit; reference pairs are the 8 M03-24 events; network vote). The vote gives S, N, inconclusive or untestable.
- **Strict source class (new).** N with at least 4 counted stations and every counted station q < 0.5.

## Primary outcome (YKA)

Let \(R_N\) be the share of *changed* among measured (same or changed) YKA short-baseline pairs with source vote N.

| Grade | Rule |
|---|---|
| **source-dominated** | at least 8 measured N pairs and \(R_N \ge 0.5\) |
| **source rule adequate** | at least 8 measured N pairs and \(R_N \le 0.2\) |
| **intermediate** | at least 8 measured N pairs, otherwise |
| **untestable** | fewer than 8 measured N pairs |

## Secondary outcomes (reported, each graded the same way)

1. \(R_{strict}\) at YKA: the strict source class in place of N, with threshold 5 measured pairs.
2. \(R_N\) at ILAR.
3. \(R_{all}\) at YKA: every measured short-baseline pair, whatever its source vote.
4. Monotonicity: Spearman rank correlation between D_c310 and the median station q over all measured YKA pairs. Reported with a 1,000-shuffle permutation p-value (seed 43).
5. D_c310 against time separation within the 1-year window, as a Spearman correlation. Under any inner-core reading it should be near zero.

## How it will be used

- If YKA is **source-dominated**, the next step is to ask whether any mantle-P similarity level (the strict class, or a stricter q cut chosen on the short-baseline pairs only) brings short-baseline pairs down to \(R \le 0.2\). Only then would that level be applied to the decadal Wang et al. (2024) and Zhang & Wen (2026) pairs, in a separate pre-registration.
- If the source rule is **adequate**, the zw36 short-baseline result was a property of the F neighbours (low SNR, few stations), and the prereg 36 exploratory reading is withdrawn in a dated note.

## Forecast (written before any data)

source-dominated 50%, intermediate 15%, source rule adequate 10%, untestable 25%. The forecast is informed by the post-hoc zw36 result, which is why it is not higher.

## Execution

- A new job, sb43, reuses the pinned zw33 and mantlep2 code exactly as zw36.py 0.1.0 does. Only the event list and pair rule change.
- It runs where room exists first: the Inspiron runner, or the compete queue as fallback.
- Every outcome is reported, including untestable.
- The job prints the event list and pair count before it fetches any waveform. If ComCat returns more than 400 qualifying pairs, the cap above applies unchanged.
