# Pre-registration 40 graded: insensitive (post-2020 coda flat, calibration set too small)

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29 ~19:45Z. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

Job `gradeq40-v2` (gradeq40.py 0.1.1) ran unchanged on the Inspiron under the execution addendum
(`findings/2026-11-29-execution-addendum-inspiron.md`) on 2026-11-29 09:50Z, exit 0. Plan and addendum 2
were public at start; the input `results/h13-v1/h13_pairs_scored.csv` at 4c44a95 matched its blob hash
(3bc1eac...); `checks_ok: true`; 1,786 rows, 1,650 at YKA. Outputs: `results/gradeq40-v2/`.

## Grade (rules: `findings/2026-11-28-prereg40-post2020-plan.md`)

| Set | pairs | families | pairs >= 2 yr apart | Spearman rho (D_c310 vs time apart) | share of family bootstraps with rho > 0 | bootstrap 5-95% |
|---|---|---|---|---|---|---|
| P (both events after 2020-04-08, no timing-error era) | 64 | 23 | 38 | -0.081 | 0.24 | -0.278 to 0.087 |
| C (both 1990-2008.5, <= 2.65 yr apart) | 4 | 3 | 1 | 1.0 | 0.93 | - |

P is testable (>= 20 pairs, >= 4 families, >= 5 long pairs). It is not still-changing (rho_P < 0).
C needs >= 20 pairs and >= 4 families to be calibrated and has 4 and 3. **Headline: insensitive.**
As the plan fixed it: our measure is not shown to resolve the agreed pre-2008 change at these time spans
on this table, so a flat P means nothing about whether the inner core went quiet.
Forecast was still-changing 35%, quiet-since-2020 20%, unresolved 25%, insensitive 10%, untestable 10%.

Report only (never changes the headline): full-window D, rho_P = 0.004; with M03-24, rho_P = -0.115
(70 pairs); permutation p (rho >= observed) 0.46 for P. Median D_c310 in P by time apart: 0-1 yr 0.111 (7),
1-2 yr 0.073 (19), 2-4 yr 0.108 (29), 4-7 yr 0.051 (9).

## What follows

We failed to foresee that the h13 table holds almost no pre-2008 short-span YKA pairs with a passing S score
(we have not yet checked whether few such pairs exist or few pass the mantle-P check). The lesson: count the
calibration set before freezing a calibrated test. Pre-registration 43 (short-baseline pairs, job sb43)
and 44 (calibrated transfer, xfer44) take the other route: they calibrate on pairs months apart, where the
inner core has no time to move. Any new test on the post-2020 YKA rows is exploratory (addendum 1).
No article: an insensitive grade is not a result about the inner core.
