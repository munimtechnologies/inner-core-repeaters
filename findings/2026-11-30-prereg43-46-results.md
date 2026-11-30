# Graded: pre-registrations 45 (Kazakh SNR control), 46 (oscillating clocks), 43 and 44 (short-baseline calibration), arm T confirmation, and the lg47 legacy count

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-11-30 (UTC) from the jobs' own output files, exactly as the
frozen plans specify. Text CC BY 4.0, code Apache-2.0. Work carried out with AI agents working in MV2's name; no
human expert has checked it.

All five jobs ran on MV2's Inspiron machine with the commands of their compete `job.json` files, unchanged
(CPython 3.12, CPU weight 1). Their outputs are committed unchanged under `results/<job>/` (run logs that contain
machine paths are left out). Copies of the same jobs are still queued in the shared compete lane; they are
reproduction checks only.

| Job | Plan | Ran (UTC) | Exit |
|---|---|---|---|
| kz45-v1 | [pre-registration 45](2026-11-29-prereg45-kazakh-snr-plan.md) | 2026-11-30 09:04-09:07 | 0 |
| osc46-v1 | [pre-registration 46](2026-11-29-prereg46-oscillation-plan.md) | 2026-11-30 09:07-09:25 | 0 |
| gradet-v1 | pre-registration 38 arm T (confirmation of the hand grade) | 2026-11-30 09:04 | 0 |
| sb43-v1 | pre-registration 43 (and step 1 of [pre-registration 44](2026-11-29-prereg44-calibrated-transfer-plan.md)) | 2026-11-29 21:30-23:20 | 0 |
| lg47-v1 | [legacy-archive count](2026-11-30-yka-legacy-archive-count.md) (no grade; gate for the [47 draft](2026-11-30-prereg47-draft-design.md)) | 2026-11-30 08:58-09:07 | 0 |

## 1. Pre-registration 45: the Kazakh lean survives the SNR control (graded: **survives SNR control, not one family**)

Checks: the job first reproduced kzsim-v1's four raw Q values and bootstrap shares exactly (MKAR 40 pairs,
Q 0.1629, f_pos 0.804; BVAR 27, 0.4689, 1.000; KKAR 44, 0.0815, 0.823; ABKAR 33, 0.1517, 0.933); the plan was
public on `main` when it started. `checks_ok: true`.

**Primary** (MKAR, KKAR, ABKAR; BVAR excluded because the hypothesis came from it):

| statistic | value |
|---|---|
| arrays qualified | MKAR, KKAR, ABKAR |
| mean partial Q (SNR partialled out), \(Q_p\) | **0.2354** |
| joint whole-multiplet bootstrap, share > 0 / < 0 | **0.968** / 0.032 (2,000 replicates) |
| uncorrected mean Q (for comparison) | 0.1320 (f_pos 0.959) |
| headline (rule 2: mean > 0 and f_pos >= 0.95) | **survives SNR control** |

**Family rule:** leaving each of the 12 multiplets out of every qualifying array, the mean \(Q_p\) stays between
0.2016 (without L) and 0.3101 (without G); every value is > 0, so the grade is **not one family**. Removing A, the
family the published by-eye grades lean on (our pre-registration 38r), gives 0.2219.

Forecast (ours, before the job): survives 25%, SNR-explained 8%, unresolved 63%, monotone 2%, untestable 2%; if it
survives, not one family 55%. The less likely outcome happened.

**Report only (pre-specified, never changes the grade):**

| array | pairs / multiplets | Q raw | Q_p | Q_p bootstrap f_pos | Spearman(D, min SNR) | Q raw, both SNR >= 4 (pairs) | M03-24 rule |
|---|---|---|---|---|---|---|---|
| MKAR | 40 / 10 | 0.163 | 0.211 | 0.784 | -0.60 | 0.236 (29) | mixed |
| KKAR | 44 / 9 | 0.081 | 0.280 | 0.970 | -0.51 | -0.009 (14) | mixed |
| ABKAR | 33 / 10 | 0.152 | 0.216 | 0.977 | -0.58 | 0.233 (24) | untestable |
| BVAR (not graded) | 27 / 9 | 0.469 | 0.493 | 0.999 | -0.39 | -0.022 (14) | reversed |

Mean over all four arrays: \(Q_p\) 0.2997 (f_pos 0.9905). At ARCES, where both the response-corrected D and D_raw
exist, they rank pairs almost identically (Spearman 0.952 over 31 pairs; 0.989 over the 13 that straddle no
instrument change).

What it says: at three Kazakh arrays that were not used to form the hypothesis, the late inner-core coda of
Wang et al.'s South Sandwich multiplets is more alike for pairs that are close on Wang et al.'s (2024) turn-back
clock than for pairs close in calendar time, after the smaller event's signal-to-noise ratio is partialled out,
and no single family carries it. What it does not say: the hard SNR cut (both events SNR >= 4, report only) halves
the pairs and leaves KKAR and BVAR near zero, so the lean is carried by moderate-SNR pairs; the measure keeps the
instrument response (the frozen response-corrected measure failed in pre-registration 42); the three arrays lie
along nearly the same path; and only one clock (Wang et al.'s) was tested against the calendar, so this is
evidence for that clock over no change, not against other clocks.

## 2. Pre-registration 46: no periodic clock orders the measured states (graded: **mixed in every band**)

Gate: with osc46 imported, m2core reproduced the committed m2-v1 arm M values exactly (grade mixed, p_consist
0.042957, null_nonempty 42, breakers us6000c6sf and usp000jm37, no named clock in I); `gate.passed: true`,
no diffs. 11 testable units in 7 multiplets, as counted before freezing.

| band | test clocks | \(I_{test}\) | \(I_{fine}\) | null rate | p | drop-one breakers | grade | our forecast for mixed |
|---|---|---|---|---|---|---|---|---|
| full (3-96 yr) | 1,922 | 0 | 1 clock (P 3.47 yr, peak 2001.29) | 0.186 | 0.187 | (not run: \(I_{fine}\) non-empty) | **mixed** | 20% |
| W 5-8 yr | 68 | 0 | 0 | 0.033 | 0.034 | us6000ittv (A 2022-10-15) | **mixed** | 30% |
| T 20-30 yr | 199 | 0 | 0 | 0.036 | 0.037 | us6000c6sf, us7000hem5, usp000by62, usp000dkyk, usp000jm37 | **mixed** | 35% |
| Y 55-100 yr | 874 | 0 | 0 | 0.016 | 0.017 | us6000c6sf (C 2020-10-08), usp000jm37 (C 2012-05-29) | **mixed** | 50% |

No clock on any test grid orders all 11 units. In the full band a single fine-grid clock (period 3.47 yr) does; in
each literature band none does, but removing one event frees one, so no band is "broken". The null rates are all
far below 0.5, so the power rule does not apply: random dates rarely admit a clock, which is why "holds" would
have meant something. The Y band (Yang & Song's ~70 yr) fails on exactly the two multiplet-C events that break the
one-turn clocks; the six-year band fails on the 2022 member of multiplet A.

Report-only variants (share of test-grid clocks that order every unit):

| variant | units / multiplets | full | W | T | Y |
|---|---|---|---|---|---|
| YKA only | 6 / 6 | 0.0057 | 0 | 0 | 0 |
| ILAR only | 5 / 5 | 0.229 | 0.088 | 0.382 | 0.169 |
| without A | 9 / 6 | 0.0010 | 0 (fine grid non-empty) | 0 | 0 |
| without C | 9 / 6 | 0.040 | 0 | 0.035 | 0.040 |

What it says: the measured late-coda states of these multiplets are ordered neither by one turn (arm M) nor by any
single oscillation in the bands proposed in the literature. The conflict sits at Yellowknife (YKA): ILAR's states
alone admit many clocks in every band, YKA's admit almost none. Dropping multiplet C frees the 20-30 yr and ~70 yr
bands but not the 6-yr band.

## 3. Arm T confirmation (gradet-v1): **untestable**, as hand-graded

The job found 2 yardstick pairs where the plan needs at least 8 (`"reason": "fewer than 8 yardstick pairs"`), so
arm T of pre-registration 38 is untestable, confirming the hand grade of 2026-11-29.

## 4. Pre-registration 43 (sb43-v1): **untestable**; pre-registration 44 primary: **calibration untestable**

sb43 found 558 ComCat events in its 60 km circle (528 kept) and selected 400 short-baseline pairs among 133 events;
the longest separation selected was 1.32 days, so the set is dominated by aftershock-sequence neighbours. YKA data
were fetched for all 133 events and ILAR for 125, but only **3 pairs** were measured at YKA (all three "changed",
none with mantle-P source vote N) and none at ILAR. Source votes over the 400 pairs: S 35, N 39, inconclusive 10,
untestable 316.

- Pre-registration 43 primary (R_N at YKA, needs >= 8 measured N pairs): **untestable** (0 measured). Our forecast
  for untestable was 25%.
- Pre-registration 44, step 1: class C(c) pairs are always N, and no measured YKA pair is N, so n_S(c) = 0 at every
  level on the menu (0.5 to 0.1). Grade: **calibration untestable**; this is the primary outcome (no c\* exists).
  Forecast 15%. Its transfer side was already untestable from the source side alone (n_L <= 3; see
  `2026-11-30-prereg44-transfer-side.md`).

What it says: with this processing, months-apart South Sandwich neighbours almost never pass the YKA direct-P gate,
so this route cannot calibrate the coda measure against source differences. The question it asked (is a decadal
"changed" label at YKA distinguishable from a source offset?) stays open by this route.

## 5. lg47-v1: the legacy-archive gate passes, but only multiplet F gains Yellowknife pairs

- Pre-2007 events: NRCan returned and the frozen processing kept **9 of 9** (15-18 elements each, 20 samples/s).
- Cross-path control (same event, NRCan vs EarthScope): 2007-03-23 **same** (D_c310 1.9e-7, floor 0.013),
  2013-06-09 **same** (1.5e-4, floor 0.016), 2012-05-29 **nd** because the direct-P gate fails in both copies (direct
  SNR 3.3); its D is 7.4e-8. Both archives deliver the same 20 samples/s legacy elements for 2007-2013, so the two
  paths can be mixed (route X). Post-2013 EarthScope records come from the new YKAB/YKAR elements at 40 samples/s.
- Direct-P gate on the 25 long pairs that were not measured at YKA before: **5 pass, all in multiplet F**
  (A 0 of 7, C 0 of 9, F 5 of 5, J 0 of 2, O 0 of 2). Even pairs with both members from NRCan (A 1999/2003;
  C 1993/1997/2001) fail. Core-coda labels and D values of these pairs were dropped inside the job and have not
  been seen by us.

By the freeze rule of the 47 draft (cross-path not failed, >= 5 of 9 pre-2007 events usable) the gate passes. But
the count shows what 47 could do: it adds one new testable unit at most (YKA F, with members 1998, 2005, 2012,
2022). An added unit can only remove clocks, so 47a and 47b could only move from mixed to broken. Before freezing
a test that narrow, we will first learn **why** A, C, J and O fail the direct gate: low signal-to-noise in the
legacy short-period records, or direct P waves that are not alike (members that do not repeat at YKA). Job
`lg47diag-v1` re-runs the same count with the same cache and writes the direct-P gate statistics (correlations,
lags, SNRs), still dropping every core-coda value. Pre-registration 47 stays a draft until it returns.

## Overall

On the same multiplets, the clocks now look like this: at the Kazakh arrays, the raw-trace coda leans toward
Wang et al.'s turn-back clock after an SNR control and not through one family (pre-registered, positive); at YKA and
ILAR, the measured states are ordered by no single clock, one-turn or periodic, unless a member of multiplet C (or,
for the 6-yr band, A) is dropped (pre-registered, mixed). The two are compatible if the YKA conflict comes from
individual members of C rather than from the clock (our source census did not flag C; it flagged F), or if YKA's
path sees a change that is not a rigid rotation. They are not yet a confirmation of rotation.
