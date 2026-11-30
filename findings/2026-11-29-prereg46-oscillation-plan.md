# Pre-registration 46: do oscillating inner-core clocks order the measured multiplet states?

MV2, Munim, Inc. (mv2@munimtech.com), frozen 2026-11-29 (UTC) before any periodic clock was evaluated on
the m2-v1 states. Text CC BY 4.0, code Apache-2.0. Made with AI agents working in MV2's name; no human
expert has checked it.

Code: [osc46/osc46.py](../osc46/osc46.py) 0.1.0, tests [osc46/test_osc46.py](../osc46/test_osc46.py),
fetcher [osc46/fetch_osc46.py](../osc46/fetch_osc46.py). Job: osc46-v1 (compete lane, 1 CPU, 0.5 GB). The
fetcher waits until this plan is public, then runs the public copies of the code against the committed
inputs. Outputs will be committed unchanged under `results/osc46-v1/`.

## Question

Three readings of the same South Sandwich repeating earthquakes compete:

- one turn: the inner core moved ahead until about 2008, then drifted back about 2.5 times more slowly
  ([Wang et al. 2024, Nature](https://doi.org/10.1038/s41586-024-07536-4));
- a periodic oscillation: about six years ([Wang & Vidale 2022, Science Advances](https://doi.org/10.1126/sciadv.abm9916),
  linked there to the six-year length-of-day signal), 20-30 years
  ([Tkalčić et al. 2024, GRL](https://doi.org/10.1029/2023GL107043), from a re-inversion of doublet times),
  or about 70 years ([Yang & Song 2023, Nature Geoscience](https://doi.org/10.1038/s41561-022-01112-z));
- no rotation clock at all: local change of the inner-core surface
  ([Zhang & Wen 2026, JGR](https://doi.org/10.1029/2026JB034595); non-rotational change at YKA,
  [Vidale et al. 2025, Nature Geoscience](https://doi.org/10.1038/s41561-025-01642-2)).

Our pre-registration 38 arm M ([results](2026-11-29-prereg38-armM-results.md)) measured the late inner-core coda
of 14 of Wang et al.'s multiplets at YKA and ILAR and found that **no one-turn clock** (43,710 clocks, turn
2000-2020, 109 return speeds, plus the calendar) puts the states of all 11 testable family-array units in
order (grade mixed: dropping either late event of multiplet C frees one). Question 46: **does any periodic
clock do so, and does it do so more often than with shuffled dates?**

## What we already know (disclosure)

We have seen the m2-v1 unit states (`results/m2-v1/m2core/m2_units.csv`), the one-turn result above, that
ILAR alone admits Yang & Song's symmetric turns near 2009, and which events break the one-turn conflict
(C 2012-05-29, C 2020-10-08). We have **not** evaluated any periodic clock on these states. A long-period
cosine is, within a short window around its peak, the same ordering as a symmetric one-turn clock (unit
test `test_long_period_matches_symmetric_fold`); periodic clocks also allow two or more turns and turns
outside 2000-2020, which the one-turn search did not.

## Data and states (unchanged from m2-v1)

Inputs: `results/m2-v1/m2_pairs.csv` (200 rows, 112 usable). States, cuts (YKA 0.098, ILAR fallback 0.098),
YKA timing-error eras, testability (at least 3 members, 2 states, members on both sides of 2009.0) and the
within-multiplet date shuffle are m2core 0.1.0, imported unchanged. Expected: 11 testable units in 7
multiplets (counted from m2-v1 before freezing).

**Gate.** With osc46 imported, `m2core.analyse` must reproduce the committed m2-v1 M2a values exactly (grade,
counts, p_consist 0.042957, null_nonempty 42, drop-one breakers, named clocks, I_test size) and every unit's
state string. If not, nothing is graded (exit 5, grade "untestable (gate failed)").

## Clock family

A periodic clock \((P, t_{pk})\) places an event of date \(t\) at \(\cos(2\pi (t - t_{pk})/P)\). A unit is
ordered if, sorted by position (ties by date), each state forms one contiguous run (m2core's rule). Order
reversal keeps contiguity, so \(t_{pk} \in [2000, 2000 + P/2)\) covers every distinct clock.

- Periods: \(P_k = 3 \cdot 1.05^k\), \(k = 0..71\) (3.0 to 95.8 years).
- Test grid: every second period, phase steps at most 0.25 yr (about 1,900 clocks).
- Fine grid: all periods, phase steps at most 0.05 yr, plus the test grid (about 21,000 clocks).
- Bands (inclusive, named from the literature): **full** (all), **W** 5-8 yr (Wang & Vidale 2022; 10 periods),
  **T** 20-30 yr (Tkalčić et al. 2024; 9 periods), **Y** 55-100 yr (Yang & Song 2023; 12 periods).

## Test and grades (each band separately)

\(I_{test}\), \(I_{fine}\): clocks in the band that order all testable units. Null: 1,000 shuffles of dates
within each multiplet (seed 4613; states fixed), scored on the band's test grid;
\(p = (1 + \#\{\text{shuffles with } I_{test} \neq \emptyset\}) / 1001\). Drop-one: if \(I_{fine}\) is empty,
remove each event of a testable unit in turn, rebuild states, and re-check (m2core.drop_one).

| grade | rule |
|---|---|
| untestable | fewer than 3 testable multiplets |
| broken | \(I_{fine}\) empty, and still empty after every single-event drop |
| holds | \(I_{test}\) non-empty and \(p \le 0.05\) |
| fits-not-distinctive | \(I_{test}\) non-empty and \(p > 0.05\) |
| mixed | anything else |

**Forecasts (MV2, before computing; conditional on the gate passing, which we put at 95%):**

| band | holds | fits-not-distinctive | mixed | broken |
|---|---|---|---|---|
| full | 10% | 55% | 20% | 15% |
| W (6 yr) | 10% | 35% | 30% | 25% |
| T (20-30 yr) | 8% | 22% | 35% | 35% |
| Y (70 yr) | 3% | 7% | 50% | 40% |

**Power, stated now.** Periodic clocks are more flexible than one-turn clocks (random dates admitted a one-turn
clock 4.2% of the time). If a band's null rate (share of shuffles with a fit) is 0.5 or more, a fit in that
band says little, and only *broken* is informative there; we will say so with the result.

## What each outcome would mean

- **W or T holds**: the measured states are ordered by a periodic clock beyond chance where no one-turn clock
  orders them. That would be the first support from these multiplets' own waveforms for an oscillating
  inner core, against the one-turn reading built from the same events.
- **Every band broken**: neither one turn nor any single periodic rotation orders the measured states, which
  favours non-rotational (surface or local) change.
- **fits-not-distinctive**: these states cannot tell periodic clocks from chance; the one-turn failure stands
  alone.
- **mixed**: as in arm M, a few events (we expect multiplet C) decide; we report them.

## Report-only (pre-specified, not graded)

Per-unit shares of fitting clocks per band; the periods and phase ranges in \(I_{fine}\); null rates; drop-one
breakers; variants YKA only, ILAR only, without A, without C (C carries the one-turn conflict). No other
bands, grids or variants will be graded on these states; anything later is exploratory and labelled so.

## Limits

States come from one fixed cut on noisy similarities; units share events; several units have 3-4 members;
YKA's timing-error years remove information; a pure cosine ignores any steady drift between turns; we saw the
one-turn results and the unit states before choosing this test.
