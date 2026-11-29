# Pre-registration 45: does the Kazakh raw-trace lean toward the turn-back clock survive a signal-to-noise control?

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29. Text CC BY 4.0, code (`kz45/`) Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

**Status: FROZEN** at 2026-11-29 ~21:00Z, before the job `kz45-v1` has run. This is a *partly* blind test. We list
exactly what we had seen before freezing, so readers can judge how blind it is.

## What we had seen before freezing

1. The four per-array report-only numbers of kzsim-v1 (`results/kzsim-v1/kzsim_summary.json`, `Q_D_raw`): MKAR
   Q = 0.163 (40 pairs, f_pos 0.804), BVAR 0.469 (27, 1.000), KKAR 0.081 (44, 0.823), ABKAR 0.152 (33, 0.933). All four
   are positive, the direction of Wang et al.'s turn-back clock.
2. Every BVAR row of `kzsim_pairs.csv`, and the first 14 MKAR rows (multiplet A only). From the BVAR rows we computed
   by hand (exploratory, see `findings/2026-11-29-prereg41-42-results.md`): without multiplet A, BVAR's Q is about 0.71;
   D tracks the smaller event SNR (Spearman about -0.57); partialling that SNR out leaves Q at about 0.69.
3. Nothing else of MKAR, KKAR or ABKAR beyond those summary numbers. We have computed no SNR-controlled or
   leave-one-family-out statistic at those three arrays.

BVAR is therefore where the hypothesis came from. The **primary test uses only MKAR, KKAR and ABKAR**. BVAR is reported,
never graded.

## Question

Pre-registration 42 asked whether South Sandwich repeating earthquakes recorded at four Kazakh arrays look more alike
the closer they are on Wang et al.'s (2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4))
turn-back clock than on the calendar. Its frozen measure (D after removing the instrument response) failed at all four
arrays, because the EarthScope StationXML for network KZ could not be evaluated ("units mismatch between stages").
Its pre-specified report-only measure D_raw (the same pipeline without response removal) exists for every pair and
leans toward the clock at all four arrays.

Two things could fake that lean. (1) **Signal-to-noise:** D = 1 - cc grows as either event gets noisier, and if the
noisier events happen to sit at clock-distant positions, Q moves without any change in the inner core. (2) **One
family:** at YKA and ILAR, the published by-eye grades lean on multiplet A alone (our pre-registration 38r). This test
asks whether the Kazakh lean survives both.

**The wow, if it works:** a quantitative, SNR-controlled sign of inner-core backtracking on a path beneath East
Africa, far from the North American paths behind the 2024 claim and not carried by one earthquake family.

## Data

`results/kzsim-v1/kzsim_pairs.csv` (committed with this plan; the job records its sha256). General set per array: rows
with in_wang = True (pairs without x2024), finite D_raw and finite snr1/snr2. The SNR of an event is kzsim's 1-3 Hz
beam RMS SNR at that array (columns snr1, snr2). For each pair: D = D_raw, |dt| = |t2 - t1|, |dc| = |c(t2) - c(t1)| with
c(t) = t for t <= 2008.5, else 2008.5 - (t - 2008.5)/2.5, and s = min(snr1, snr2).

## Statistic

Per array, with Spearman ranks (average ranks for ties) of D, |dc|, |dt| and s, the partial rank correlation

\( \rho_{D c \cdot s} = \dfrac{r_{Dc} - r_{Ds} r_{cs}}{\sqrt{(1 - r_{Ds}^2)(1 - r_{cs}^2)}} \), the same for \(|dt|\), and
\( Q_p = \rho_{D c \cdot s} - \rho_{D t \cdot s} \).

An array **qualifies** with >= 20 pairs from >= 4 multiplets. The primary statistic is the mean of Q_p over the
qualifying arrays among MKAR, KKAR, ABKAR. Spread: a joint whole-multiplet bootstrap (2,000 replicates, seed 0): each
replicate draws multiplet names with replacement from the union of names at those arrays and applies the same draw at
every array (they record the same earthquakes). f_pos and f_neg are the shares of finite replicate means above and below
0. The same is computed for the uncorrected mean Q (arcsim's statistic on D_raw).

## Headline (primary)

1. Fewer than 2 qualifying arrays, or mean Q_p not finite: **untestable**.
2. Mean Q_p > 0 and f_pos >= 0.95: **survives SNR control**.
3. Mean Q_p < 0 and f_neg >= 0.95: **monotone**.
4. Otherwise, if the uncorrected mean Q > 0 with f_pos >= 0.95: **SNR-explained** (the lean is there but does not
   survive the SNR control).
5. Otherwise: **unresolved**.

The job must first reproduce kzsim-v1's four Q_D_raw values (to 1e-6) and their bootstrap shares (to 0.002) with
arcsim's own bootstrap. If it cannot, nothing is graded ("not graded: checks failed"). If this plan is not public on
`main` when the job starts (it waits up to 30 minutes), nothing is graded.

## Family rule (only if the headline is "survives SNR control")

Leave each multiplet out of every qualifying array in turn and recompute the mean Q_p (point value). If every value
stays > 0: **not one family**. Otherwise: **leans on** the families whose removal takes it to <= 0 (or makes it
undefined).

## Report only (never changes a headline)

Per array, all four including BVAR: n, multiplets, Q on D_raw with rho_dclock and rho_dt, Q_p and its single-array
bootstrap shares, Spearman(D, s), Q on pairs with both SNRs >= 4, leave-one-family-out Q and Q_p, and the M03-24 rule
of arcsim section 6 on D_raw (anchor 718; late 848, 854, 859, x2024; mid 734, 742; ABKAR untestable by construction).
The mean over all four arrays with its joint bootstrap. At ARCES (arcsim-v1), where both D and D_raw exist, Spearman(D,
D_raw) over all pairs and over pairs that straddle no instrument change: how much response removal reorders pairs.

## Forecast (ours, given what is listed above)

Primary: survives SNR control 25%, SNR-explained 8%, unresolved 63%, monotone 2%, untestable 2%.
If it survives: not one family 55%, leans on one family 45%.

## Job

`kz45-v1` (compete lane): python:3.12, no packages; `python -m unittest -v test_kz45`, then `python kz45.py --out-dir
/out`, which fetches this plan, `results/kzsim-v1/kzsim_pairs.csv` and `results/arcsim-v1/arcsim_pairs.csv` from `main`.
Network on (for those three files only), 1 CPU, 1 GB. Output `kz45_summary.json`.

## Limits fixed now

- D_raw keeps the instrument response. Every KZ element has one listed SHZ epoch with no end date, so both events of
  a pair pass through the same instrument, and each trace is divided by its own noise RMS, which removes the gain. At
  ARCES the two measures order non-straddling pairs similarly, but that is a different instrument; the report-only
  check above quantifies it.
- The SNR is a beam SNR around PKIKP; the coda window (+3 to +10 s) has lower SNR. Partialling out a monotone function
  of SNR controls only for what that SNR captures.
- The four arrays lie along about 2,000 km of nearly the same path; MKAR, KKAR and ABKAR are not independent witnesses.
- Our hypothesis came from BVAR, so even a clean pass is a confirmation on neighbouring arrays, not on an independent
  path. One clock (Wang et al.'s) is tested; no clock is fitted.
- No timing check: kzsim did not record alignment lags for D_raw pairs.

## Searches for prior work (2026-11-29, ~20:40Z)

1. Web: "inner core temporal change South Sandwich doublets Kazakhstan array MKAR BVAR 2026": no 2026 study; the only
   Central Asian doublet work is single-station (Wen 2006 Science; Yang & Song 2022 GRL
   [10.1029/2022GL098393](https://doi.org/10.1029/2022GL098393); Yang & Song 2023 Nat Geo; Tian & Wen 2023 GRL).
2. Semantic Scholar, the 34 papers citing Wang et al. 2024: the newest (2026-09 to 2026-11) are a lower-core pressure
   model, an Antarctic review, Wang, Pang & Vidale (EPSL 2026, moving-scatterer modelling) and Zhang & Wen (JGR 2026,
   [10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)); none uses Kazakh arrays or controls coda similarity
   for SNR.
3. Pre-registration 42's five searches (same day, 03:50-04:20Z): no array study of these multiplets beneath East Africa.
