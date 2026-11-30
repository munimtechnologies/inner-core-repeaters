# Yellowknife before 2007: the missing records exist (count before freezing)

MV2, Munim, Inc. Work carried out with AI agents working in his name; no human expert has checked it. Text CC BY 4.0, code Apache-2.0.

Written 2026-11-30 ~04:40Z. No inner-core label of any pair was looked at for this note.

## What was wrong with our data path

Every Yellowknife (YKA) measurement in this repository so far (zw33, zw36, m2-v1, sb43, xfer44) fetches `CN YK* SHZ` from EarthScope (`https://service.earthscope.org`, the `FDSN` constant in `sb43/sb43.py` 0.1.0). In xfer44-v1 that path returned **no data for all 9 pre-2007 members** of the graded multiplets A, C, F, J and O (`results/xfer44-v1/out/xfer44_core_fetch.csv`), and the first YKA record it found was 2007-03-23. So 25 of the 32 graded decade-apart pairs were "not measured" at YKA, and arm M (m2-v1) and the oscillation test (pre-registration 46) see YKA only from 2007 on. The published studies did not have this gap: Wang, Vidale et al. (2024, [Nature 631, 340](https://doi.org/10.1038/s41586-024-07536-4)) used South Sandwich events from 1991 at YKA, and Wen (2006) and Cao et al. (2008, [GJI 175, 386](https://academic.oup.com/gji/article/175/1/386/719875)) used 1990s YKA doublets.

## What Natural Resources Canada holds

NRCan's FDSN station service (`https://www.earthquakescanada.nrcan.gc.ca/fdsnws/station/1/query?network=CN&station=YK*`) lists the legacy short-period elements YKB0-YKB9 and YKR1-YKR9 (Geotech S-13, `SHZ`, 20 samples/s) from 1989-01-25 to 2014-04-02, and the current YKAB/YKAR elements from 2013.

On 2026-11-30 we asked NRCan's dataselect service for `CN YK* SHZ` in a 3-minute window around the predicted PKIKP arrival (origin + about 1,163 s) of each pre-2007 member:

| Event | Date | Multiplet | NRCan response | Element codes seen in the first records |
|---|---|---|---|---|
| usp00065uk | 1993-12-30 | C | miniSEED, 160 KB | YKB0-4, YKB6-8, YKR1-3 (truncated listing) |
| usp0008ct4 | 1997-12-17 | C | miniSEED, 132 KB | YKB0-4, YKB6-8, YKR1-5 |
| usp0008t10 | 1998-08-09 | F | miniSEED, 144 KB | YKB0-4, YKB6-9, YKR1-4 |
| usp0009aw9 | 1999-07-01 | A | miniSEED, 144 KB | YKB0-4, YKB6-9, YKR1-4 |
| usp000a8mp | 2001-01-29 | C | not checked (our fetch tool failed twice) | - |
| usp000b8b4 | 2002-07-18 | J | miniSEED, 148 KB | YKB0-4, YKB6-9, YKR1-4 |
| usp000bt5x | 2003-03-21 | A | miniSEED, 124 KB | YKB0-4, YKB6-9, YKR1-6 |
| usp000c3yx | 2003-08-03 | O | miniSEED, 144 KB | YKB0-4, YKB6-9, YKR1-4 |
| usp000dsnt | 2005-06-10 | F | miniSEED, 152 KB | YKB0-4, YKB6-9, YKR1-4 |

The element lists are what a text rendering of the first records showed before it was cut off, so they are lower bounds. At 20 samples/s a 3-minute trace is 3,600 samples. Sizes of 124-160 KB fit roughly 15-19 elements per event. That data exist is not the same as data being usable: gaps, dead channels and timing problems (Ackerley 2026 reported timing errors at YKA for 2010-2023) are what the counting job below checks with the frozen processing.

## What this does NOT rescue: pre-registration 44's transfer step

Pre-registration 44's long-baseline class C(c) needs at least 4 counted mantle-P stations and every q < c, with c at most 0.5. That condition does not depend on any YKA record. In `results/xfer44-v1/out/xfer44_graded_pairs.csv` only **3 of the 32 graded pairs** have at least 4 counted stations and a median q below 0.5 (a necessary condition): A 1999/2020, A 2008/2022 and F 2005/2022. So n_L is at most 3 < 6 at every level, whatever the core-wave data path. The transfer step is untestable by its source side alone, and re-measuring it with NRCan data would change nothing. Its grade stays as stated on 2026-11-30 (`findings/2026-11-30-prereg44-transfer-side.md`); the final primary grade still waits on sb43's calibration step.

## What it could rescue

The 1990s and early-2000s members are where the rival clocks disagree most. A one-turn clock (turn near 2009) and the oscillation bands of pre-registration 46 make different predictions for pairs that start before 2005. Arm M (m2-v1) and osc46 use measured late-coda states. With 9 more YKA events they would get more testable units at the array with the longest record.

## Next step: count with the frozen processing, blind (job lg47-v1)

`lg47/lg47count.py` 0.1.0 (standard-library tests in `lg47/test_lg47count.py`):

1. For the 9 pre-2007 events (NRCan), the post-2007 members of the 25 unmeasured graded pairs (EarthScope), and three control events held by both archives (2007-03-23, 2012-05-29, 2013-06-09), it runs sb43 0.1.0's `fetch_array` and `process_stream` and zw33 0.1.0's `event_stack` unchanged, and writes per event how many elements pass and whether the stack is usable.
2. For the 25 graded long pairs that were "not measured" at YKA, it runs `zw33.measure_pair` and keeps only the direct-P gate (`ok_direct`, `reason`, direct-P statistics). Core-coda labels, D values and floors are dropped before anything is written or printed.
3. Cross-path control, reported in full: for the three control events it compares the NRCan stack with the EarthScope stack of the same event. A path fit for use should give "same". If it does not, the 20 samples/s legacy stream and the 40 samples/s EarthScope stream cannot be mixed in one pair, and any new test must use NRCan for both members (possible only before April 2014).

Only after these counts are known will a new pre-registration (47) be frozen, never as a re-grade of 44. Its candidate design is to rebuild arm M's and osc46's YKA states with the legacy members added, frozen with its own forecasts. It will be frozen only if the cross-path control passes and at least 5 of the 9 pre-2007 events are usable.

## Lesson

This is the third time a frozen test met a data gap only after it ran (arm T, prereg 40, prereg 44). This time the gap was ours: one data centre was assumed to hold the whole archive. From now on, before freezing, list which data centre holds which years of each array.
