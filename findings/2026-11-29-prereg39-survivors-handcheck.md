# Pre-registration 39: do the two surviving odd multiplets survive a noise correction? (exploratory, 2026-11-29)

MV2, Munim, Inc. (mv2@munimtech.com). Made by AI agents working in MV2's name; not checked by a human
expert. Text and data CC BY 4.0. Numbers: `results/prereg39_survivors_handcheck.json`.

**Status: exploratory, not pre-registered, worked by hand.** The graded result of pre-registration 39
(v0.48.0) is unchanged. This note follows up `findings/2026-11-29-prereg39-snr-check.md`, which found
that, under a strict noise match (the "median" rule), only multiplets **F** and **N** stay odd. Here,
before snr39-v1 returns, we (1) work its fourth rule, the noise **correction**
D_c = 1 - (1 - D) sqrt(f(s1) f(s2)), f(s) = s^2/(s^2 - 1), by hand for every station of F's and N's
graded S pairs, and (2) look at the trace quality behind each hit (alignment correlation of each
member to the multiplet's alignment trace, `align_cc` in `wsc39_events.csv`, and direct-P correlation
`cc_direct` in `wsc39_mantlep_pairs.csv`). Inputs are the committed wsc39-v2 tables (eb94112).

## Multiplet F (2005-06-10, 2012-12-03, 2022-05-19): robust

| Pair | graded | floor | median | corrected | align_cc >= 0.9 |
|---|---|---|---|---|---|
| 2005 / 2012 | S (6, 4) | S (5, 3) | S (4, 2) | S (6, 3) | S (6, 4) |
| 2012 / 2022 | S (7, 4) | S (6, 4) | S (3, 2)* | S (7, 4) | S (6, 3) |
| 2005 / 2022 | N (6, 0) | | | N | N |

(n stations, hits). Under the correction the hits at GT.LPAZ (D_c 0.152 and 0.203 against a corrected
reference maximum of 0.072), GT.VNDA (0.053 and 0.046 against 0.037) and IU.QSPA (0.030 and 0.099
against 0.026) all stay; IU.TRQA's 2005/2012 hit drops to q = 0.9. These are well-aligned, high-SNR
traces (align_cc 0.965-1.0) whose direct P still correlates at 0.98-1.00 while the coda differs, the
pattern a modest source offset should give.

\* One weak point: under the median rule the 2012/2022 pair rests on an IU.TSUM hit where the 2022
trace is poorly aligned (align_cc 0.672, lag 5.4 s) and D = 0.71, twelve times what noise alone
predicts (0.060). Without it that pair is untestable under the median rule, but 2005/2012 is S under
every rule, so **F is odd under every control**: its 2012 member is not a repeat of the other two.
This is the finding published on 28 November (inner-core-recovery-multiplet-f-odd-source); it now
also survives the noise correction.

## Multiplet N (1998-01-05, 2004-09-09, 2017-05-11): fragile

* **1998 / 2017** (graded S (5, 3)): the hits at GT.DBIC (D 0.664) and GT.LBTB (D 1.001) come with
  a poorly aligned 2017 trace (align_cc 0.423 and 0.873) and direct-P correlations of only 0.52 and
  0.60, while the same pair correlates at 0.989 in direct P and D = 0.028 at GT.LPAZ. A few-km source
  offset should not decorrelate 1-2 Hz direct P at one station and leave another almost perfect, so
  these two hits look like recording or alignment problems, not source differences. GT.VNDA's hit
  (D 0.170 at SNR 52/24) is sound. Corrected: still S (5, 3). Dropping traces with align_cc < 0.9:
  **N (3, 1)**.
* **2004 / 2017** (graded S (3, 2)): hits at IU.QSPA (D_c 0.057 vs reference max 0.026, sound) and
  IU.TRQA (D_c 0.040 vs 0.037, marginal, member SNR 4.4 against reference 11-18). Untestable under the
  floor and median rules.

So N is odd under the graded, floor and corrected rules, odd under the median rule only through the
flagged GT.LBTB hit, odd with poorly aligned traces dropped only through the 2004/2017 pair, and
untestable when both strict controls are applied together.

## What it changes

* The census article (withheld since v0.50.0) should lead with F as the one multiplet whose odd
  member survives every control, and report N as unresolved.
* The `align_cc >= 0.9` rule is post hoc. If it is used beyond this hand check, it goes in its own
  dated note before it runs over all pairs.
* Hand predictions for snr39-v1's corrected and median rows for F and N are in the JSON
  (`predictions_for_snr39_v1`). When snr39-v1 returns, its rows are checked against them; any
  mismatch is reported.
