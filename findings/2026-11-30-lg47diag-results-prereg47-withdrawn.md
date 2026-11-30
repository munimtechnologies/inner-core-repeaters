# lg47diag-v1: the legacy Yellowknife pairs fail on noise, not on shape; pre-registration 47 withdrawn; the YKA clock breakers are the noisiest members

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-30. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

## 1. What lg47diag-v1 measured

lg47-v1 (results/lg47-v1) found that 9 of 9 pre-2007 Yellowknife (YKA) members of the 2024 backtracking multiplets
are usable from NRCan, but that only 5 of 25 long pairs pass the frozen direct-P gate of zw33 (cc_ref >= 0.90 and
direct SNR >= 5 for both events), all in multiplet F. It kept only the reason "cc_ref or SNR". `lg47diag` re-ran the
same code unchanged on the same waveform cache and kept the gate statistics (still no core-coda value of any long pair
is written). Run on the Inspiron, CPython 3.12, 13 unit tests passed, exit 0, 2026-11-30 12:01-12:07Z. Outputs:
`results/lg47diag-v1/` (pairs file `lg47_pairs_gate.csv`). It reproduced lg47-v1's counts exactly (25 pairs, 5 pass,
A 0, C 0, F 5, J 0, O 0; cross-path labels same / nd / same).

## 2. Why the 20 pairs fail

| Multiplet | Long pairs | pass cc_ref >= 0.90 | pass both SNR >= 5 | pass gate |
|---|---|---|---|---|
| A | 7 | 3 | 0 | 0 |
| C | 9 | 8 | 0 | 0 |
| F | 5 | 5 | 5 | 5 |
| J | 2 | 2 | 0 | 0 |
| O | 2 | 0 | 0 | 0 |

**Every one of the 20 failing pairs fails the SNR part; 13 of them pass the waveform-likeness part.** Six of the seven
pairs that also fail cc_ref contain an event whose direct-P SNR in this measure is below 1.5 (A 1999-07-01, A
2022-10-15, O 2003-08-03); the seventh is C 1997/2012 (cc_ref 0.898, SNRs 2.27 and 2.79). Multiplet C's direct P is
alike across 27 years (cc_ref 0.925-0.991 for 8 of 9 pairs), but its events sit at direct SNR 2.3-4.7 (legacy) and
0.71-0.79 (2020) in this measure. F's events have direct SNR 9.4-31.8.

So the old records are not unlike; they are too noisy for zw33's direct window at the frozen threshold.

## 3. Pre-registration 47 is withdrawn

The draft (findings/2026-11-30-prereg47-legacy-yka-draft, commit bdccd0f) would have added the pre-2007 YKA events to
arm M and pre-registration 46. With the frozen gate it gains pairs in multiplet F only, which was already consistent
with every clock tested; it could only break a clock, never test the disputed families. Lowering the SNR threshold
after seeing these numbers is not allowed by our own rules, and we know of no lower-noise route fixed in advance.
**Pre-registration 47 is withdrawn without being frozen.** Nothing of it was graded.

A side note: the two pipelines' SNRs are not comparable. The same legacy events have direct SNR 0.8-4.7 in zw33's
direct window and 43-119 in m2-v1's event SNR (`results/m2-v1/yka_runs/*/yka_z004_status.csv`), which uses another
window, band and beam. Gate thresholds must never be carried from one pipeline to the other.

## 4. Report-only, post hoc: the two Yellowknife clock breakers are the noisiest members of their families

Pre-registration 38 arm M and pre-registration 46 found that no single one-turn or periodic clock orders the measured
YKA/ILAR states, and that dropping one event frees a clock: C 2020-10-08 (or C 2012) for one-turn clocks and the ~70-yr
band, A 2022-10-15 for the 6-yr band. We now looked (after those grades, so this is not a test) at m2-v1's own YKA
event SNRs, now committed in `results/m2-v1/yka_runs/`:

| Event | YKA event SNR (m2-v1) | Family mates | Ratio to family median | ComCat mag (event / mates) |
|---|---|---|---|---|
| C 2020-10-08 (us6000c6sf) | 13.65 | 78.75-119.33 | 0.14 | 5.2 / 4.6-5.0 |
| A 2022-10-15 (us6000ittv) | 6.24 | 43.07-115.13 | 0.11 | 5.2 / 4.8-5.3 |

Of the families whose status files we read for this note (A, C and O), these two have the lowest SNR relative to their
family's median; the next lowest is O 2003 (12.15 against 57-68 for its mates; ratio 0.21). We did not tabulate the
other families. Their late-coda SNRs (m2-v1 `snr_coda`) are
14.7 and 11.6 against 47-130 for their mates. C 2020 is the only member of C in a state of its own at YKA (state 0;
the four others share state 1), and its pairs have the highest late-coda dissimilarity D_c310 in the family (0.071-0.159
against 0.028-0.088 for the other six pairs, `results/m2-v1/yka_runs/C/yka_z004_pairs.csv`), while its early-coda
D_c13 (0.006-0.032, against 0.005-0.030 for the other six) is not raised. For A 2022-10-15 the picture is weaker: its
six pairs have D_c310 0.070-0.137, inside the range of the other A pairs (0.014-0.156), so only the low SNR, not a
raised late-coda dissimilarity, marks it. Both events are as large as or larger than their mates, so the low SNR is not a smaller
source; noise at YKA or a station effect in 2020-2022 is the obvious candidate. At ILAR, C 2020 is ordered by every
clock tested (m2-v1, ILAR C, share 1.0).

This does not show that noise made C 2020 look changed: a late-coda SNR of 14.7 alone would lower a correlation by far
less than 0.07 if the noise were white and independent. It does make noise the first thing to test before reading the
YKA conflict as a sign of non-rigid inner-core change (the reading of Zhang & Wen 2026, JGR,
[10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)).

**Next test (to be frozen before it runs):** degrade each high-SNR mate of C and A to the breaker's SNR by adding real
pre-event YKA noise from its own record (many noise draws), re-measure D_c310 with m2-v1's code unchanged, and ask how
often a degraded copy lands in a state of its own as C 2020 does. If it does so often, the YKA conflict is a noise
artefact and the one-turn clock is not broken at YKA; if never, the conflict is in the waves.

## 5. Also this run

`pk48count` (Apache-2.0, `pk48/`) and its Inspiron runner (`inspiron/run_pk48.sh`): the count step of a planned
prospective Kazakh-array test (pre-registration 48, not yet drafted). Every South Sandwich event after 2024-06-12, the
online date of Wang et al. 2024 (Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)), is
out of sample for their clock. The job counts ComCat events (M >= 4.3) near the 14 measured multiplets and whether
EarthScope serves KZ array data for them; it reads no waveform. ComCat's count service (checked 2026-11-30) lists 430 events of M >= 4.5 in
61.5-55 S, 30-24 W and 475 in the wider box the job searches (62-54 S, 32-22 W; the job itself uses M >= 4.3) from
2024-06-12 to 2026-11-30; how many sit near a measured family is the job's question, not these totals. Our separate
prospective YKA test (pre-registration 12) covers only events from 2026-11-19 on and only YKA, so the two do not overlap.
