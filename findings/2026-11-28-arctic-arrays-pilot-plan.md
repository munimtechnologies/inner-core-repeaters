# Do the Arctic arrays ARCES and SPITS see the South Sandwich repeaters' inner-core waves? Blind detection pilot, pre-registered (2026-11-28)

MV2, Munim, Inc. (mv2@munimtech.com). Text CC BY 4.0; code (arcpilot/) Apache-2.0. Made with AI agents working in MV2's name; no human expert has checked it.

## Why ask

Every waveform-doublet test of the claimed inner-core changes from the South Sandwich Islands (SSI) repeating earthquakes uses the
same few paths. Wang, Vidale et al. (2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4)),
Vidale et al. (2025, Nature Geoscience, [10.1038/s41561-025-01642-2](https://doi.org/10.1038/s41561-025-01642-2)) and Zhang & Wen
(2026, JGR Solid Earth, [10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595)) use the ILAR (Alaska) and YKA (Canada) arrays;
Pang & Koper (2022, EPSL, [10.1016/j.epsl.2022.117504](https://doi.org/10.1016/j.epsl.2022.117504)) used ILAR (150-153 deg), and
their SnT2025 talk ([slides](https://conferences.ctbto.org/event/30/contributions/5521/)) names ILAR, YKA, WRA, TXAR and PDAR;
Yao et al. (2015, JGR, [10.1002/2015JB012339](https://doi.org/10.1002/2015JB012339)) used single stations OBN, AAK and ARU;
Yang & Song (2022, GRL) used AAK and KZA. The two rival readings (one inner core rotating and turning back vs. local, episodic
changes of its surface) are argued almost entirely from ILAR and YKA. Our third-witness scoping earlier today
(findings/2026-11-28-third-witness-scoping.md) found no open third array on those paths.

Two open arrays on a different path were missed in that scoping: **ARCES** (northern Norway, 25 elements, since 1987) and
**SPITS** (Svalbard, 9 elements, since 1992), both run by NORSAR and served openly by the UiB-NORSAR EIDA node
(eida.geo.uib.no, network NO). From the M03-24 source area (59.1 S, 25.7 W), SPITS is about 139.6 deg away (YKA is about
137 deg), and ARCES is about 133.7 deg away. The approximate turning points of their PKIKP (DF) rays (path midpoints) lie beneath
West Africa (about 10 N 14 W for SPITS, 6 N 5 W for ARCES), roughly 55-60 deg of longitude east of the YKA path's (about 2 N 67 W).

**Why this could matter (the wow):** rotation and local surface change make different predictions for a new path. A rigid
inner core that turned and then came back (Wang et al. 2024) returns *all* of its structure to the old position at the same
time, so on any path that shows the 2003 to 2008-2011 change, the same event pairs should match again in 2020-2024. Local surface
episodes beneath the Americas (Zhang & Wen 2026) predict nothing for a path beneath West Africa. The first doublet test on a
third, independent inner-core region with the same repeating earthquakes would be a direct, path-independent check of the
backtracking claim.

## Detection numbers checked before this plan (no waveform was looked at)

- Station metadata (fdsnws/station, 2026-11-28): ARCES ARA0-ARD9 open from 1987 (SHZ 40 Hz to 2014-09-17, then BHZ 40 Hz); SPITS
  SPA0-SPB5 open from 1992 (SHZ 40 Hz to 2004-08-10, BHZ 80 Hz to 2015-05-05, then HHZ 80 Hz).
- Dataselect probes with nodata=404, each a 150 s window around the predicted PKIKP time, all returned miniSEED: SPA0 2003-03-21
  (SHZ, 18 records), SPA0 2020-07-11 (HHZ, 45 records), SPB4 2022-03-07 (HHZ, 32 records), ARA0 2003-03-21 (SHZ, 15 records), ARA0
  2022-03-07 (BHZ, 20 records). Unlike BMAR, these arrays really serve waveforms.
- Not yet known: whether PKIKP from mb 4.5-5.8 events rises above noise on a 9- or 25-element beam. Single stations need about
  M6 (our 2026-11-20 SNR pilot), so this is the open question, and the only one this pilot answers.

## 1. What the pilot does (arcpilot 0.1.0, job arcpilot-v1)

For each of 121 events (the 120 Wang et al. 2024 events with a USGS ComCat match, plus us6000mk65, the 2024-03-21 M03-24 member
that Zhang & Wen use) and each array: predict ak135 PKIKP time and ray parameter (ObsPy TauP) at the reference element (ARA0, SPA0),
request all vertical channels (?HZ) from 90 s before to 40 s after, keep one gap-free trace per element (HHZ > BHZ > SHZ), band-pass
1-3 Hz (primary) and 0.7-2 Hz (report only), normalise each element by its own noise RMS, delay-and-sum with plane-wave delays for
the PKIKP slowness and back-azimuth, and measure **beam SNR = RMS(-2..+8 s) / RMS(-62..-12 s)** around predicted PKIKP.

**Blindness.** The pilot writes only availability, element counts, geometry and SNR numbers. It never cross-correlates, never
compares two events and never saves a waveform or beam. No waveform similarity on these arrays will be computed before a
similarity plan is frozen in the repo.

## 2. Detection rule (fixed now)

An event is **detected** at an array if the 1-3 Hz beam RMS SNR >= 2.0 with >= 3 elements.

## 3. Pair counting (fixed now)

A pair is **usable** at an array if both events are detected there. Multiplets are Wang et al.'s Supplementary Table 3, with
multiplet A's printed 724 read as 734 (prereg 39 amendment 1); multiplets I ("not good repeaters") and M ("too noisy") are left out;
event 711 has no ComCat location and is never detected.

## 4. Testability rules (fixed now, before any data are measured)

Per array:
- **T1, M03-24 replication feasible:** >= 5 of the 8 M03-24 events (712, 718, 734, 742, 848, 854, 859, x2024) detected, including
  718 (2003-03-21) and at least one of 848, 854, 859, x2024.
- **T2, disputed pair usable:** both 848 (2020-07-11) and 854 (2022-03-07) detected.
- **T3, general test feasible:** >= 20 usable within-multiplet pairs from >= 4 multiplets.

Decision: if T1 or T3 holds at either array, the next step is a frozen similarity plan (prereg 41) for that array, written and
committed before any waveform comparison. If neither holds at either array, the Arctic-array line is closed with a dated note
(no article). T2 alone does not make a test; it is reported.

## 5. Forecast (ours, before the run)

T3 feasible at SPITS 35%, at ARCES 45%; T1 at either array 25%; neither array feasible 40%. The events are small (median mb about
4.9), and the arrays are smaller than YKA (SPITS) or similar in size (ARCES), but they sit at quiet Arctic sites.

## 6. Limits known now

At ARCES (130.7-134.4 deg) PKIKP and the inner-core reflection PKiKP arrive close together, so a later test there measures a
blend; SPITS (136-140 deg) is the closer analogue of YKA. Instruments changed (SPITS 2004 and 2015, ARCES 2014), which a later
similarity plan must treat as possible artifacts, as we did for YKA's 2014-2020 timing errors (Ackerley 2026). Catalogue
locations and ak135 times are used for the windows; the signal window is wide (10 s) to absorb this.

## Searches for prior work (2026-11-28)

1. Web: "South Sandwich Islands repeating earthquakes PKIKP ARCES OR SPITS OR NORSAR inner core temporal change": no study of SSI
   doublets at ARCES or SPITS.
2. Web: "ARCES" OR "Spitsbergen array" PKIKP inner core temporal change doublet: none; closest is Pang et al.'s SnT2025 IMS-array
   talk, whose slides name ILAR, YKA, WRA, TXAR, PDAR only.
3. Web: inner core differential rotation doublets European stations South Sandwich Norway Finland Svalbard: none (the hits, e.g.
   Lindner et al. 2010 and Yang & Song 2022, use Alaska or Kyrgyzstan paths).
4. Web: Pang & Koper 2022 arrays: ILAR at 150-153 deg.
5. Web: "South Sandwich" doublet PKIKP KEV / KBS / Kevo / Kings Bay: none.
6. Semantic Scholar citations of Zhang & Wen 2026: none (2026-11-28 17:45Z).
