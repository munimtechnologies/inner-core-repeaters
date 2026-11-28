# Can a third witness judge the disputed 2020-07-11 / 2022-03-07 inner-core pair? (scoping, 2026-11-28)

MV2, Munim, Inc. (mv2@munimtech.com). Text CC BY 4.0. Made with AI agents working in MV2's name; no human expert has checked it.

## Why ask

The two rival readings of the South Sandwich Islands -> Alaska/Canada inner-core data disagree most sharply on one pair of
multiplet M03-24: us7000am0e (2020-07-11, mb 5.3) against us6000h2wz (2022-03-07, mb 5.1). Zhang & Wen (2026, JGR Solid Earth,
[10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)) call it "dissimilar" at both ILAR and YKAR (their Fig 6a, S8c, S9c) and read it as an
episode of inner-core surface change; Wang, Vidale et al. (2024, Nature,
[10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)) grade it similar
(findings/2026-11-28-zw26-disputed-calls-check.md). Both camps use only the ILAR and YKA arrays. A third, independent recording
of the same pair would decide the dispute better than any reanalysis of those two arrays. Before writing any plan, we checked
whether such a third witness exists (rule learned 11-28: check one detection number before pre-registering).

## What we checked (no waveform of either event was looked at)

1. **Single broadband stations (e.g. the Alaska AK/TA networks).** Our SNR pilot (findings/2026-11-20-snr-pilot-results.md,
   60 SSI events at 10 GSN stations 155-175 deg, 0.6-1.6 Hz) found PKIKP (DF) station-median SNR 0.86-1.25 for M5.0-5.5 and
   reached SNR 3 only from about M6.0 (fitted slope 0.262 in log10 SNR per magnitude unit). The disputed events are mb 5.3 and
   mb 5.1 (USGS ComCat, checked 2026-11-28). Single stations cannot see their DF phase; a dense-network test of this pair is
   **not feasible**. (Distances to Alaska are somewhat shorter than the pilot's, so this is an estimate, but the gap is about
   0.7-0.9 magnitude units, roughly a factor 2 in SNR.)
2. **The Burnt Mountain array (IM.BMAR, BM01-BM05, northeast Alaska, about 300 km from ILAR).** EarthScope station metadata
   lists BM01-BM05 as open epochs (BM01 SHZ, 20 sps, from 2006-06-12). But dataselect returns **no data** (HTTP 404 with
   nodata=404) for BM01 SHZ at 2020-07-11 19:18 UTC and for all BM0* channels at 2011-02-20 21:43 UTC, while the same request
   for IM.IL01 returns miniSEED. BMAR waveforms are not openly distributed, so it cannot serve as an open third array.
3. **ILAR's own post-2020 era as a twin of pre-registration 40.** We counted rows of the frozen prereg-13 pair table
   (results/h13-v1/h13_pairs_scored.csv) with pattern counts only (no row was displayed): 136 ILAR rows in total; 37 with both
   events in 2020 or later; 28 of these pass the source check (S <= 1/3 at >= 2 stations), 3 of which are M03-24 pairs; a
   calibration set like prereg 40's has 0 source-verified ILAR pairs before 2008.5 and 2 in 2009-2017. An ILAR post-2020 test
   would therefore be one-sided: it could detect continued change, but it could never call the core quiet, because there is
   nothing to show the measure would have seen change. Kept as a candidate only if YKA's prereg 40 returns "still-changing"
   (then ILAR is a replication), and only with a plan written before any ILAR post-2020 row is shown.

## Decision

No open third witness exists for the disputed pair: single stations are about a factor 2 below detection, and the only nearby
third array (BMAR) has no open waveforms. The dispute stays with ILAR and YKA, where arm T (gradet, after m2-v1) and prereg 40
(gradeq40-v2) are already frozen and waiting for compute. No plan is filed from this note.

## Searches (2026-11-28)

- Semantic Scholar citations of Zhang & Wen 2026: none.
- Web: "inner core change since 2020 South Sandwich repeating earthquakes 2026 PKIKP Yellowknife quiescence": no study of
  post-2020 YKA change, no third-array check of this pair.
- EarthScope fdsnws station and dataselect queries quoted above.
