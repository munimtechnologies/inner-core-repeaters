# Pre-registration 49 results: the Yellowknife clock breaker in multiplet C is not noise

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-02 from run ykand49-v1 (Inspiron, 2026-12-02 06:50-06:53Z).
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0, code Apache-2.0.

Plan (frozen 2026-11-30, public before the run; the run logged sha256 d27522a4...aad0a of the copy it saw):
[findings/2026-11-30-prereg49-yka-noise-degradation-plan.md](2026-11-30-prereg49-yka-noise-degradation-plan.md).
Results: `results/ykand49-v1/` (`out/nd49_summary.json` is the main file). Code: `nd49/ykand49.py` 0.1.0, unchanged.

## Headline (frozen rule)

**Primary, multiplet C, us6000c6sf (2020-10-08): "not noise", F = 0.201.**
The four clean mates of C, degraded to the 2020 event's SNR with that event's own real pre-event Yellowknife noise and
re-measured with the unchanged yka.py 0.2.0 pipeline, reproduce only a fifth of its late-coda excess.

| quantity (D_c310 = 1 - cc, 3-10 s after PKIKP, 1-2 Hz, `ok` pairs) | n | median |
|---|---|---|
| obs: 2020 event with each mate | 4 | 0.11215 |
| base: mates with each other | 6 | 0.05680 |
| pred: real member with a degraded mate, 9 noise realizations | 108 of 108 possible | 0.06792 |

F = (pred - base) / (obs - base) = 0.01112 / 0.05535 = 0.2009 (< 0.25: "not noise").

- **Gate:** passed for all 14 multiplets: every m2-v1 pair row reproduced with max |D difference| 0.0 and the same `ok` flag (C: 10 of 10). Every target's frame (alignment) was reproduced.
- **Per realization:** F = -0.115, 0.313, 0.039, 0.036, 0.146, 0.196, 0.214, 0.346, 0.547 (median 0.196). 6 of 9 are in the "not noise" band and 3 of 9 in "noise explains part". **None reaches "noise explains" (0.75).**
- **Noise factor and corrected values:** rho = 0.9898. The noise-corrected obs values are 0.1219, 0.1501, 0.0841, 0.0616 (median 0.1030), still well above base 0.0568.
- **Forecast (frozen):** noise explains 45%, part 35%, not noise 20%. The 20% branch happened.
- **Secondary (multiplet A, us6000ittv, 2022-10-15):** "no excess to explain", as predicted (obs 0.0934 below base 0.1123). Noise-corrected values have median -0.093: its noise adds about 0.13 to its pair D (pred 0.242 vs base 0.112), so any clock fit that uses A's 2022-10 event at YKA reads mostly noise.

## Report-only checks (not part of the frozen grade)

These were not pre-registered as decisions. We report them because they bound how far the frozen grade can be read.

1. **SNR in the measured window (limit fixed in advance).** Scaling matched the beam SNR in -1..+6 s (target 13.65; degraded copies median 14.09).
   In the 3-10 s window the target's SNR is 3.70 (`nd49_members.csv`). From each mate's clean 3-10 s SNR and its scale factor k, the degraded copies' signal-only SNR there is about 4.20, 3.56, 4.18 and 4.13, against 3.57 for the target.
   So three of four copies are slightly cleaner in the window than the target.
   If the noise increment scales as 1/SNR^2, matching the window would raise pred - base by a factor of about 1.27, to about 0.0142, and F to **about 0.26**, just across the 0.25 line.
   The robust reading is therefore: **noise accounts for roughly a fifth to a quarter of the excess, not most of it.**
2. **The 2013 Yellowknife hardware change.** C's 2020 event is its only member recorded by the current YKA system. All four mates are legacy (pre-2013) recordings, so every obs pair is cross-system and every base pair is same-system.
   Our hw18-v1 side-by-side test (37 events recorded by both systems, 2013-2014) measured the hardware term in this same window: D_c310 median 0.0120, p95 0.0136 (`results/hw18-v1/hw18_summary.json`).
   Adding it to the window-corrected noise increment gives (0.0142 + 0.0120) / 0.0554 = 0.47 explained (0.50 with the conservative term).
   **About half of the 2020 event's late-coda excess is left after noise and hardware are both allowed for.**
3. **Source.** The frozen limit says a source difference would also read as "not noise". Prereg 39's census graded C **unresolved**: its only testable pair was inconclusive. So a small source difference of the 2020 event is not ruled out, and this result does not prove a change in the core.
4. **Other low-SNR members (report only):**

| family | target (year, YKA system) | grade | F | obs | base | pred |
|---|---|---|---|---|---|---|
| D | us10003609 (2015, current; mates legacy) | not noise (9 of 9 realizations) | 0.134 | 0.0890 | 0.0147 | 0.0247 |
| E | usp000hhbu (2010, legacy) | noise explains | 1.47 | 0.0924 | 0.0835 | 0.0966 |
| H | us20006uah (2016, current) | noise explains | 2.51 | 0.0541 | 0.0524 | 0.0565 |
| B, F, G | usp0005hc3, usp0008t10, usb000kh8x | no excess to explain | - | - | - | - |
| N, O, P | usp000d3z7, usp000c3yx, usp00071k7 | untestable | - | - | - | - |

   D's 2015 event shows the same pattern as C's (excess 0.074, far above noise and the 0.012 hardware term), but prereg 39 graded D **odd** at the source, so D's excess is most simply a source difference.
   H's 2016 event, also cross-system, has almost no excess, so the hardware change alone does not make every cross-system pair look changed.

## What it means

- Arm M's MIXED grade at YKA (prereg 38) hinged on C's 2020 event: dropping it frees a one-turn clock. That event's difference from its family in the late PKIKP coda is **not a noise artefact**, and after both noise and the hardware term are allowed for, about half of it remains.
- What remains is either a change on the inner-core path that only the late coda shows, or a source difference that prereg 39 could not test for C. It is not evidence for or against Wang et al.'s (2024) clock on its own.
- It agrees in kind with Vidale et al. (2025, Nat. Geosci., [10.1038/s41561-025-01642-2](https://doi.org/10.1038/s41561-025-01642-2)), who report non-rotational changes in YKA PKIKP waveforms that they attribute to the shallow inner core. We do not test their model here.
- What it rules out: reading C's YKA clock break as noise and discarding it. A one-clock model has to explain (or a source study has to remove) this event.

## Next (not frozen)

- A combined test: degrade the legacy mates with the 2020 event's noise **and** pass them through the measured legacy-to-current transfer of hw18-v1, then re-measure. Only a new, separately frozen pre-registration (50) may do this.
- A source test for C's 2020 event with more mantle-P stations than prereg 39 had.
