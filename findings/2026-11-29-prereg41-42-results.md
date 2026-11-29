# Pre-registrations 41 and 42 graded: the Arctic and Kazakh array tests of inner-core backtracking

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

Jobs: `arcpilot-v1`, `kzpilot-v1`, `arcsim-v1`, `kzsim-v1`, all run on MV2's Linux machine (Inspiron) on 2026-11-29
between 10:40Z and 11:56Z, every step exit 0, every plan public on `main` at job start (`plan_public: true`).
Outputs: `results/arcpilot-v1/`, `results/kzpilot-v1/`, `results/arcsim-v1/`, `results/kzsim-v1/`.
Plans: `findings/2026-11-28-prereg41-arctic-similarity-plan.md`, `findings/2026-11-29-prereg42-central-asia-similarity-plan.md`.

## Pre-registration 41 (Arctic arrays, West African inner core), graded as frozen

| Array | Detected pairs (pilot) | General headline | Q | f_pos | Calibration set | M03-24 |
|---|---|---|---|---|---|---|
| SPITS | 0 | **untestable** | - | - | - | **untestable** |
| ARCES | 25 pairs, 7 multiplets | **unresolved** | 0.295 | 0.795 | 3 pairs, 1 multiplet (not enough) | **repeats** |

- SPITS detected none of the 121 events at 1-3 Hz (SNR >= 2 with >= 3 elements). Forecast: untestable 55%.
- ARCES: Q = rho(D, |dclock|) - rho(D, |dt|) = 0.301 - 0.006 = 0.295, so D follows Wang et al.'s turn-back clock
  better than the calendar, but the whole-multiplet bootstrap puts only 79.5% of replicates above 0 (bar 95%).
  Forecast: unresolved 25%.
- ARCES M03-24: late pairs with anchor 718 (848, 854, 859, x2024: D = 0.301, 0.377, 0.501, 0.768) are all below the
  only usable mid pair (718/734: D = 1.139; 742 was not detected). By the frozen rule: **repeats** (forecast 8%).
  **This grade is fragile.** It rests on one mid pair whose coda is anti-correlated (D > 1), and the anchor 718 has
  ARCES SNR 2.03, the weakest of all detected events; 718 is just as unlike the 1999 event 712 (D = 1.109), which sits
  before the turn. We do not read it as evidence for backtracking.
- Report only: D without response removal gives Q = 0.104 (f_pos 0.679); D over -2..+10 s gives 0.137 (f_pos 0.738);
  the 10 pairs that straddle no instrument change give Q = 0.121; Spearman(D, smaller SNR) = -0.26.

## Pre-registration 42 (Kazakh arrays, East African inner core), graded as frozen

**Path verdict: untestable. Every array is untestable, but not for the reason we forecast.** The blind pilot
(`kzpilot-v1`, verdict "freeze-similarity-plan") found all four arrays far above the detection gates: 40 usable pairs
from 10 multiplets at MKAR, 29/9 at BVAR, 44/9 at KKAR, 33/10 at ABKAR (we had forecast 80-90% untestable per array).
The measurement then failed in our code: the EarthScope StationXML for network KZ could not be evaluated (obspy/evalresp:
"check_channel; units mismatch between stages, skipping to next response now", 2,536 times in the job's stderr), so no element was
response-corrected (`n_resp = 0` for every event), D is empty for every pair, and the frozen rules give untestable.

That is a processing failure, recorded as such. It is not evidence about the inner core.

### Report-only measure (pre-specified in plan 41 section 7, adopted by plan 42 section 5)

D_raw is the same measurement without response removal: same elements, same >= 3 common-element rule, same
alignment, same +3..+10 s window. It exists for every pair. Each trace is divided by its own noise RMS, so the gain
cancels; the KZ metadata list one SHZ epoch per element with no end date, so both events of a pair pass through the
same instrument.

| Array | Pairs (Wang set) | Q on D_raw | f_pos | f_neg |
|---|---|---|---|---|
| MKAR | 40 | 0.163 | 0.804 | 0.196 |
| BVAR | 27 | 0.469 | 1.000 | 0.000 |
| KKAR | 44 | 0.081 | 0.823 | 0.177 |
| ABKAR | 33 | 0.152 | 0.933 | 0.065 |

All four lean toward the turn-back clock. Under the frozen rules applied to D_raw, BVAR alone would pass the
Bonferroni bar (f_pos >= 0.9875). **This is not a graded result.** D_raw was not the frozen measure, and a lean of this
kind can come from signal-to-noise differences rather than from the inner core.

### Exploratory hand check at BVAR (post hoc, by hand, not yet machine-checked)

Done in this run from the BVAR rows of `kzsim_pairs.csv`. These numbers come from hand-ranked Spearman formulas with
ties approximated; `kz45-v1` will recompute them exactly.

- **Not one family:** without multiplet A (10 of 27 pairs), Q on D_raw over the other 17 pairs is about **0.71**
  (rho with |dclock| about 0.51, with |dt| about -0.20). The BVAR lean does not come from multiplet A, unlike the
  by-eye grades at YKA and ILAR (pre-registration 38r).
- **SNR matters:** across those 17 pairs, D falls as the weaker event's SNR rises (Spearman about -0.57). The two
  largest values (multiplet G, both with event 860, SNR 2.97: D = 0.88 and 1.01) involve a low-SNR member of a family
  that our source census already flags as odd.
- **But SNR does not explain the lean there:** partialling the smaller SNR out of both rank correlations leaves Q at
  about **0.69**, because SNR is only weakly related to clock distance (about -0.17) or calendar distance (about 0.09)
  in this set.
- Raw M03-24 pattern (report only): BVAR late D with 718 (0.137, 0.096, 0.215, 0.304) are all above the mid pair
  718/742 (0.062), which is "reversed". MKAR is "mixed" (848 and 854 at 0.047 and 0.042, below both mid pairs at
  0.115 and 0.122; 859 and x2024 at 0.305 and 0.290, above). So the BVAR lean does not come from the M03-24 anchor
  pattern behind the 2024 claim.

Because the BVAR check suggested the hypothesis, we froze a partly blind follow-up on the other three arrays before
computing anything more: **pre-registration 45** (`findings/2026-11-29-prereg45-kazakh-snr-plan.md`, job `kz45-v1`).
It lists exactly what we had seen.

## What this changes

- The Arctic path gives no usable answer: SPITS hears nothing, and ARCES leans the right way without resolving it.
- The Kazakh arrays hear these small earthquakes well, which nobody had shown for an array test of these multiplets.
  Their raw coda similarity leans toward the turn-back clock at all four arrays, most strongly at BVAR, where the lean
  is not one family and not obviously SNR. If pre-registration 45 confirms it on MKAR, KKAR and ABKAR, it would be the
  first quantitative sign of the 2024 turn-back pattern beneath East Africa that does not rest on multiplet A.
- We will fix the KZ response handling for any future job (for example, fall back to removing the overall sensitivity,
  which gives exactly D_raw after noise normalisation). We will not re-grade pre-registration 42 with a fix chosen after
  seeing D_raw.

## Forecast scorecard

Pre-registration 41: SPITS untestable (forecast 55%), ARCES unresolved (25%), ARCES M03-24 repeats (8%).
Pre-registration 42: path untestable (forecast 72%), but through a code failure we did not foresee. The pilot's
detection outcome (all four arrays testable) was one we gave 10-20% per array.

## Lessons

- Test response removal on one real event per network before freezing a plan that requires it. A single local
  `remove_response` call on one KZ trace would have shown the StationXML problem.
- A report-only fallback measure that we wrote into the plan saved the run's information. Keep pre-specifying one.
