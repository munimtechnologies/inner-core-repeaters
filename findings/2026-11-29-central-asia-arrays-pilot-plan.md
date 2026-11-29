# Do four open Kazakh arrays see the South Sandwich repeaters' inner-core waves? Blind detection pilot, pre-registered (2026-11-29)

MV2, Munim, Inc. (mv2@munimtech.com). Text CC BY 4.0; code (kzpilot/) Apache-2.0. Made with AI agents working in MV2's name; no human expert has checked it.

## Why ask

The rival readings of the South Sandwich Islands (SSI) repeating earthquakes (one inner core that rotated and turned back,
Wang, Vidale et al. 2024, Nature, [10.1038/s41586-024-07536-4](https://doi.org/10.1038/s41586-024-07536-4); local, episodic
changes of the inner-core surface, Zhang & Wen 2026, JGR Solid Earth, [10.1029/2026JB034595](https://doi.org/10.1029/2026JB034595);
both, Vidale et al. 2025, Nature Geoscience, [10.1038/s41561-025-01642-2](https://doi.org/10.1038/s41561-025-01642-2)) are argued
almost entirely from two arrays, ILAR (Alaska) and YKA (Canada), whose PKIKP (DF) rays turn beneath northern South America.
Our Arctic pilot (findings/2026-11-28-arctic-arrays-pilot-plan.md, job arcpilot-v1, still waiting for compute) and prereg 41
(arcsim-v1) add a path beneath West Africa.

**Central Asia is where the two camps already disagree, but only with single stations.** Wen (2006, Science,
[10.1126/science.1131692](https://doi.org/10.1126/science.1131692)) and Yao et al. (2015, JGR,
[10.1002/2015JB012339](https://doi.org/10.1002/2015JB012339)) read SSI doublets at AAK (Kyrgyzstan), ARU and OBN as local changes
of the inner-core boundary; Yang & Song (2022, GRL, [10.1029/2022GL098393](https://doi.org/10.1029/2022GL098393)) read seven SSI
doublets at the twin stations AAK and KZA as inner-core rotation; Tian & Wen (2023, GRL,
[10.1029/2023GL103173](https://doi.org/10.1029/2023GL103173)) answered that AAK and KZA sample a region whose surface changes. Single
stations need about magnitude 6 to show PKIKP above noise (our SNR pilot, findings/2026-11-20-snr-pilot-results.md), so none of
this work could use the multiplets (mostly mb 4.8-5.3) that carry the 2024 backtracking claim, including M03-24 and its disputed
2020-07-11 / 2022-03-07 pair.

Four **open short-period arrays** of the Kazakhstan National Data Center sit on this path (network KZ, served by EarthScope):

| Array | Elements (SHZ 40 Hz, GS-21) | Open from | Distance from M03-24 (deg) | Approx. path midpoint |
|---|---|---|---|---|
| Makanchi (MKAR) | MK01-MK09 | 2000-08-28 | 137.2 | 10 S, 39 E |
| Borovoye (BVAR) | BVA1-BVA9 (BVA3 from 2016) | 2002-07-15 | 135.9 | 5 S, 27 E |
| Karatau (KKAR) | KK01-KK09 | 2001-12-11 | 128.8 | 12 S, 33 E |
| Akbulak (ABKAR) | AB01-AB09 | 2003-12-28 | 128.6 | 7 S, 23 E |

Distances and midpoints are hand-computed on a sphere from the beam-point coordinates in the station metadata and the M03-24
source (59.09 S, 25.72 W); the pilot recomputes them in code. YKA is at about 137 deg, so MKAR and BVAR sample about the same
depth below the inner-core boundary as YKA, in a region 90-105 deg of longitude east of it.

**The wow, if it works:** the first array-quality look at the SSI multiplets on the Central Asian path, where the rotation and
surface-change camps have already argued from single stations, and the first chance to ask whether the M03-24 pairs that change
and then match again at ILAR and YKA do the same beneath East Africa, as a rigid turn-back requires.

## Detection numbers checked before this plan (no waveform was looked at)

- Station metadata (fdsnws/station, EarthScope, 2026-11-29): all four arrays have nine open SHZ elements at 40 Hz with open-ended
  epochs; MKAR and BVAR also have a broadband borehole site and MK32 a three-component site, which the pilot leaves out so every
  beam uses one instrument type.
- Dataselect probes with nodata=404 (210 s windows around the expected PKIKP time) returned miniSEED, not 404: MK01 for
  2003-03-21, 2020-07-11 and 2022-03-07 (3-4 records each), and KK01 for 2022-03-07; a 30 s probe of MK01 earlier on the day of
  the 2024-03-21 event also returned data. The records were not decoded. Probes of BVA1 and AB01 could not be made this run.
- Our own Chile-to-Central-Asia work (preregs 20-22, 2026-11-20/21) used MKAR and KKAR for Chilean sources at larger distances. MKAR
  beams reached SNR >= 3 for only one of four shallow (<= 35 km) M5.0-5.5 events after 2008.5, and open KZ data ended in about
  2025-08 in that probe. Shallow mb 4.8-5.3 SSI events at 129-137 deg are therefore expected to be hard. That is why this is a
  detection pilot first.

## 1. What the pilot does (kzpilot 0.1.0, job kzpilot-v1)

kzpilot runs **arcpilot 0.1.0 unchanged**, downloaded from commit bc8eddb2cbbb6af43ef6892da99c673e94d2991b with its 121-event list
(the 120 Wang et al. 2024 events with a USGS ComCat match plus us6000mk65, the 2024-03-21 M03-24 member). It changes only the data
centre (service.earthscope.org), the network code (KZ) and the element lists above. Each array's reference point is the mean
element position. Everything else is arcpilot's: ak135 PKIKP time and slowness (ObsPy TauP), vertical data from 90 s before to
40 s after, one gap-free trace per element, a 1-3 Hz band (0.7-2 Hz reported only), per-element noise normalisation, a plane-wave
delay-and-sum beam and **beam SNR = RMS(-2..+8 s) / RMS(-62..-12 s)** around predicted PKIKP.

**Blindness.** The pilot writes only availability, element counts, geometry and SNR numbers. It never cross-correlates, never
compares two events and never saves a waveform or a beam. No waveform similarity on these arrays will be computed before a
similarity plan is frozen in the repo.

## 2-4. Detection, pair and testability rules (fixed now; identical to the Arctic pilot)

- **Detected:** 1-3 Hz beam RMS SNR >= 2.0 with >= 3 elements.
- **Usable pair:** both events detected at the same array; multiplets as in Wang et al.'s Supplementary Table 3 (A's 724 read as
  734; I and M left out).
- Per array: **T1** (M03-24 replication feasible): >= 5 of 712, 718, 734, 742, 848, 854, 859, x2024 detected, including 718
  and at least one of 848, 854, 859, x2024. **T2** (disputed pair usable): 848 and 854 both detected. **T3** (general test
  feasible): >= 20 usable within-multiplet pairs from >= 4 multiplets.
- **Decision:** if T1 or T3 holds at any array, the next step is a frozen similarity plan (prereg 42) for those arrays, committed
  before any waveform comparison and using prereg 41's statistic unless a written reason says otherwise. If no array passes, the
  Central Asian array line is closed with a dated note (no article). T2 alone is reported, not acted on.
- Reported, not graded: events after each array's open date, how many of those returned data and how many were detected (the
  Chile pilot's caveat: events before an array existed are not data losses).

## 5. Forecast (ours, before the run)

T3 at MKAR 20%, BVAR 15%, KKAR 10%, ABKAR 10%; T1 at any array 10%; T2 at any array 15%; **no array testable 70%**. The Chile
pilot's poor shallow-M5 detections drive this.

## 6. Limits known now

At KKAR and ABKAR (about 128.7 deg) PKIKP and the inner-core reflection PKiKP arrive within a couple of seconds of each other, so
a later test there would measure a blend (as at ARCES); MKAR and BVAR are the cleaner analogues of YKA. The great-circle
midpoints only roughly locate where the rays bottom. Open KZ data may end in 2025, which does not affect the 2003-2024 M03-24
members. KZ timing quality is not known for every year; any similarity plan must check it as we did for YKA (Ackerley 2026, SRL,
[10.1785/0220260111](https://doi.org/10.1785/0220260111)).

## Searches for prior work (2026-11-29)

1. Web: "Makanchi array MKAR PKIKP South Sandwich repeating earthquakes inner core temporal change": no study of SSI multiplets at
   MKAR; hits are Wang et al. 2024, Vidale et al. 2025, Zhang & Wen 2026, Yao et al. 2015.
2. Web: "inner core temporal change doublets Kazakhstan array KZ network PKP waveform South Sandwich": single-station work only
   (Wen 2006 at AAK/ARU/OBN; Yang & Song 2022 at AAK/KZA; Tian & Wen 2023 comment).
3. Web: "Makanchi" OR "MKAR" "inner core" PKIKP array study: closest is a 2023 Nature Communications paper on small-scale layering
   at the inner-core boundary ([10.1038/s41467-023-42177-7](https://doi.org/10.1038/s41467-023-42177-7)) that uses PKiKP and PcP
   recorded at Makanchi among other arrays (structure, not temporal change); and our own Chile pilot (v0.16.2).
4. Web: Wen 2006 stations: AAK, ARU and OBN (no Kazakh array).
