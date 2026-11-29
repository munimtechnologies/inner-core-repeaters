# Pre-registration 36 results: untestable, plus a short-baseline check of the YKA measure (2026-11-29)

MV2, Munim, Inc. Work carried out with AI agents working in his name; no human expert has checked it. Text CC BY 4.0, code Apache-2.0.

## What was frozen

[Pre-registration 36](2026-11-24-prereg36-multiplet-f-forward-closure-plan.md) asked two questions about multiplet F (South Sandwich Islands: 2005-06-10, 2012-12-03, 2022-05-19) and the 11 ComCat neighbours recorded in 2024-2026. Both were fixed before any of the new waveforms was read.

- **P36a, forward closure.** If only the inner core's orientation changes between repeats, a full recovery at one array must be matched at the other. The test uses qualifying triples only: at least one new event, and source decision N on both arms.
- **P36b, forward quiescence at YKA.** Both rotation readings predict YKA same(2022, n) for every new member n that has source decision N with 2022.

The job, zw36-v1 (zw36.py 0.1.0), ran on the Blade on 2026-11-29 from 05:24Z to 05:40Z, and every step exited 0. All outputs are in [results/zw36-v1/](../results/zw36-v1/).

## Graded result (as frozen)

| Test | Grade | Why |
|---|---|---|
| P36a | **untestable** | Only 2 recovery triples formed, both YKA-led; neither has N on both arms, and all their ILAR arms are nd. 0 qualifying, 0 measured. |
| P36b | **untestable** | Only 1 new event (2025-09-23) has source N with 2022. Its YKA label is *changed* (D_c310 1.081 vs floor 0.023), but the plan needs at least 2 measured. |

- Frozen forecasts: P36a untestable 50%; P36b testable 55%. Both came out untestable.
- The 2005/2012 source pair is *inconclusive* in this run (6 stations, 2 hits). Under the frozen combine rule it stays inconclusive whatever zw35g2-v1 said.
- Coverage limited what could be measured. At YKA, 35 of 91 pairs at 1-2 Hz passed the direct-P gate (34 *changed*, 1 *same*). At ILAR only 1 of 105 passed, and it was not decided. There was no data for YKA 2005-06-10, YKA 2026-01-04 or ILAR 2026-03-14.

## Exploratory: a short-baseline check of the YKA measure

This section is post hoc: the rule below was chosen after the zw36-v1 output was read. The numbers are in [results/zw36-v1/prereg36_shortbaseline_handcheck.json](../results/zw36-v1/prereg36_shortbaseline_handcheck.json).

No published inner-core model predicts a measurable change in PKIKP coda within weeks or months. So pairs recorded less than a year apart form a natural null for the core-coda measure: whatever they show comes from the source, the noise or the method. We took every YKA pair that zw36-v1 measured at 1-2 Hz with dates less than 365 days apart.

- **All 13 are *changed*.** D_c310 runs from 0.31 to 1.20 (median 0.89), 7 to 134 times the noise floor. The shortest pair, 2025-09-23 / 2025-10-29, is 36 days apart (D 0.86, 16 times its floor).
- **Every one is at least as large as the decadal multiplet-F change at YKA.** The 9.5-year pair 2012 / 2022 has D 0.28 (EarthScope records, zw36-v1) or 0.30 (the authors' Zenodo records, zw33-v1).
- **7 of the 13 have source decision N** under the pre-registration 35 G2 mantle-P rule. An N vote from 3-4 stations therefore does not guarantee a source close enough for this measure, and such votes cannot carry an inner-core reading on their own. This also limits the N side of our own source census (pre-registration 39).
- **Yardsticks at the same array, band and window:**

| Pair | Years apart | D_c310 | Label |
|---|---|---|---|
| M03-24 2022-03-07 / 2024-03-21 (relocated repeat) | 2.0 | 0.004 | same |
| F 2005-06-10 / 2022-05-19 | 17.0 | 0.035 | nd |
| F 2012-12-03 / 2022-05-19 | 9.5 | 0.28-0.30 | changed |
| F 2005-06-10 / 2012-12-03 | 7.5 | 0.37 | changed |
| 13 catalogue neighbours < 1 yr apart | 0.1-0.9 | 0.31-1.20 | all changed |

**Reading.** The two F pairs that include the 2012 member fall inside the short-baseline range, while the 17-year pair 2005/2022 is 8-10 times smaller. This change-then-recovery at YKA is what [Zhang & Wen (2026, JGR Solid Earth)](https://doi.org/10.1029/2026JB034595) read as an episode of inner-core surface change, Sec. 3.2.2. In size, it matches what a source offset produces within months. That fits our [v0.53.0 hand check](2026-11-29-prereg39-survivors-handcheck.md), which found 2012 the odd F source at several mantle-P stations (VNDA flags both 2012 pairs with q = 1.0 here too). It does **not** exclude a real 2005-2012 inner-core change of similar size; it only shows that, at this array and band, a change of that size is not by itself evidence for one.

**Limits.**
- The catalogue neighbours are not relocated (ComCat epicentres differ by roughly 5-25 km).
- One array and one band.
- The source votes rest on 3-4 stations.
- The analysis is post hoc.

## Prior work

- [Wang, Vidale et al. (2024, Nature)](https://doi.org/10.1038/s41586-024-07536-4) used waveform change rather than travel times, partly to avoid needing relative locations.
- [Vidale et al. (2025, Nature Geoscience)](https://doi.org/10.1038/s41561-025-01642-2) note one case where a small difference "might be a source difference".
- [Yao et al. (2015, JGR)](http://geophysics.geo.sunysb.edu/wen/Reprints/Yao_et_al-2015-Journal_of_Geophysical_Research__Solid_Earth.pdf) and Zhang & Wen (2026) argue from relocations that location cannot explain their doublet changes.
- The 2026 Communications Earth & Environment evaluation ([10.1038/s43247-026-03961-7](https://doi.org/10.1038/s43247-026-03961-7)) attributes many reported deep-Earth changes to imperfect source repeatability and station issues.

We found no published short-baseline calibration of a PKIKP-coda change measure. Checked 2026-11-29: web searches on short-separation controls and source-location effects; the Semantic Scholar list of the 15 papers citing Wang et al. (2024) in 2026; and a search on Ackerley (2026, SRL).

## Next

Pre-registration 43 (to be frozen before any new data is read): a short-baseline calibration on South Sandwich events not used here. It will ask what mantle-P similarity makes YKA and ILAR pairs less than a year apart come out *same*, and whether the decadal pairs that meet that bar still change.
