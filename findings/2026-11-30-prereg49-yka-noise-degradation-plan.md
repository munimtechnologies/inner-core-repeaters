# Pre-registration 49: is the Yellowknife clock breaker in multiplet C just noise?

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2026-11-30, before any synthetic beam was made or measured.
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0, code Apache-2.0.

Code: `nd49/ykand49.py` 0.1.0, `nd49/test_ykand49.py`, `nd49/fetch_pinned.py`, runner `inspiron/run_nd49.sh`
(this commit). The run refuses to start until this file is public on GitHub, and it keeps the copy it saw.

## Why

Pre-registration 38 arm M graded our one-clock test of Wang et al. (2024, Nature 631:340,
[10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)) at the Yellowknife array (YKA) as MIXED.
Multiplet C breaks the clock there. Its 2020-10-08 member (us6000c6sf) is the noisiest member of the family by far.
Its beam SNR is 13.65, against 78.75-119.33 for its four mates (results/m2-v1, `yka_z004_status.csv`).
In the 3-10 s PKIKP coda window that m2-v1 measures (D_c310 = 1 - cc), it differs from its mates more than they differ from each other:

| pairs (m2-v1, all `ok`) | n | D_c310 values | median |
|---|---|---|---|
| us6000c6sf with each mate | 4 | 0.1308, 0.1588, 0.0935, 0.0711 | 0.1122 |
| mates with each other | 6 | 0.0285, 0.0437, 0.0452, 0.0684, 0.0690, 0.0878 | 0.0568 |

Its direct-pulse and early-coda differences are small (D_c13 0.006-0.031), so the excess sits in the late coda.
The late coda is also where a weak event is closest to the noise.
So there are two readings. Either the inner core changed between these events in a way only the late coda shows, or noise alone produces this excess.
This test separates them with the family's own data.
It uses no model of the noise and no new waveform download.

## What is done (fixed here)

All measurements use yka.py 0.2.0's `analyze_multiplet`, exactly as m2measure 0.1.0 used it for m2-v1, on m2-v1's cached YKA beams (read-only).
That means the same windows, the same alignment, the same `ok` rules (direct cc_ref >= 0.90, snr_dir >= 5, snr_coda >= 2) and the same 1-2 Hz beams.
Pinned code: model/phases/xcorr at 7067d4f, yka.py at 314a42d, yka_repick 0.9.2 at e17dab8, m2measure 0.1.0 at a7b58bd.

1. **Gate.** Every multiplet is re-measured clean, with the same constrained (+/-2 s) onset picker as m2-v1.
   Every m2-v1 row must be reproduced: same pairs, |D_c310 difference| <= 1e-6 and the same `ok` flag.
   A multiplet that fails the gate is not graded. Its reason is recorded.
2. **Degrade.** Each mate m whose SNR is at least 5% above the target b's is degraded to b's SNR with b's own real noise.
   Beams are in units of their own pre-event noise RMS, so:
   \[ y = k\,\mathrm{beam}_m + n_r, \qquad k^2 = \frac{\mathrm{snr}_b^2 - 1}{\mathrm{snr}_m^2 - \mathrm{snr}_b^2}, \]
   then y is renormalised to unit noise RMS as yka.py does.
   The noise n_r comes from b's beam in its -35..-5 s pre-PKIKP window (1200 samples, 40 sps).
   Realization r = 0..8 takes the 800 samples starting at 50 r and places them at -6..+14 s around the predicted PKIKP.
   That span covers the direct pulse, the alignment search and the whole 3-10 s window.
   The rest of the trace is filled by mirror reflection, so there are no jumps.
3. **Measure.** In each realization the degraded copies m~r join the multiplet as extra members.
   The onset is held at the clean run's onset.
   The real members' alignments are recomputed and must equal the clean ones; otherwise the target is "not graded: frame not reproduced".
   For each pair (a, m~r) with a real, a != b and a != m, D_c310 and `ok` are recorded.
   Pairs between two degraded copies are ignored.
4. **Grade** (only `ok` pairs): obs = median D_c310(a, b); base = median D_c310 over the mates' pairs; pred = median D_c310(a, m~r) over all realizations.
   \[ F = \frac{\mathrm{pred} - \mathrm{base}}{\mathrm{obs} - \mathrm{base}} \]
   - **F >= 0.75: "noise explains"** the target's excess.
   - **0.25 <= F < 0.75: "noise explains part".**
   - **F < 0.25: "not noise"**: degrading the mates to the same SNR with the same real noise does not reproduce the excess.
   - "untestable" if there are fewer than 2 obs or base pairs, or if fewer than half (or fewer than 2) of the possible degraded pairs are `ok`.
   - "no excess to explain" if obs <= base.

   Also reported: F per realization and the share of realizations in the same band.
   We also report the noise factor rho = median (1 - D(a, m~r)) / (1 - D(a, m)) and the noise-corrected target values 1 - (1 - D(a, b)) / rho.
   Finally, each member's own SNR in the 3-10 s window.

## Targets

- **Primary (graded): multiplet C, us6000c6sf.** The grade above is the result of this pre-registration.
- **Secondary (reported, not graded): multiplet A, us6000ittv (2022-10-15, SNR 6.24; mates 43.07-115.13).**
  Its m2-v1 values already show no excess: the median with mates is 0.0934, below the mates' own 0.1123.
  So its grade can only be "no excess to explain".
  What is new for A is the noise increment and the noise-corrected D. They say how much of A's 2022-10 values is noise, which matters for any clock fit that uses them.
- **Report only:** the lowest-SNR member of every other measured multiplet with at least 3 members, if its SNR is at most half the median of its mates'.

## Forecast (written before running)

- C: "noise explains" 45%, "noise explains part" 35%, "not noise" 20%.
- Reasoning: for a clean trace against one with signal-to-noise s in the window, cc falls by about \(1/\sqrt{1 + 1/s^2}\).
  An excess of 0.055 needs s near 3 in the 3-10 s window.
  The 2020 member has coda SNR 14.7 in 1-6 s, and the late coda is weaker, so s near 3 is plausible but not certain.

## What each outcome means

- **Noise explains:** C's clock break at YKA is a noise artefact.
  YKA's late-coda D cannot be read for members this weak, and arm M's MIXED grade at YKA partly reflects noise rather than the core.
  We will then propose (as a new, separate pre-registration, never as a change to 38) an SNR floor derived from this curve.
- **Not noise:** the 2020 member really differs from its mates in the late PKIKP coda, beyond what its noise can make.
  That is a real waveform change inside one family that a one-clock model cannot fit. It is worth a source check (prereg 39 style) next.
- **Part:** both are at work. We report the corrected values and do not round them toward either story.

## Limits fixed in advance

- The degraded mates keep their own source and path. If C-2020's source differs slightly from its mates', noise cannot reproduce that difference, and the test will read it as "not noise".
  Prereg 39's source census is the check for that, and its result for C will be quoted next to this grade.
- The noise sample is one 30 s window of one event, and the nine realizations overlap. The realization spread is reported, but it is not an independent-noise error bar.
- Scaling matches the beam SNR in -1..+6 s, not the SNR in the 3-10 s window. Each member's SNR in the 3-10 s window is reported, so a mismatch is visible.
