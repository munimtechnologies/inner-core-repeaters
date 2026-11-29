# Pre-registration 38, arms M and T: results

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

Plans (frozen before any arm-M waveform outside M03-24 was fetched):
[arm M plan](2026-11-27-prereg38-armM-plan.md), [frozen front end](2026-11-27-prereg38-armM-m2measure-frozen.md),
[filing addendum](2026-11-28-prereg38-armM-filing-addendum.md), [arm T plan](2026-11-28-prereg38-armT-plan.md).
Outputs: [results/m2-v1/](../results/m2-v1/) (run on the Inspiron, 2026-11-29 10:15-10:27Z, all five steps exit 0;
m2measure 0.1.0 and m2core 0.1.0 fetched at their frozen commits and checked by git blob SHA-1).

## Gate

The frozen code first re-measured our published M03-24 rows: 36 of 36 at ILAR (max |difference| 1.0e-15) and
36 of 36 at YKA (5.6e-16). Gate passed, so both arms are graded.

## Data

200 pair rows over 14 multiplets of Wang et al. (2024) (I and M excluded by plan); 112 usable
(YKA 83, ILAR 29). Only 2 usable ILAR pairs are under 2 years apart (fewer than 8), so the ILAR cut is the
pre-registered fallback 0.098, the same as YKA. 11 multiplet x array units are testable, in 7 multiplets
(YKA: A, B, C, E, F, G; ILAR: A, B, C, E, O), so the "at least 3 testable multiplets" condition holds
(forecast 60%: yes).

## M2a (one clock orders every family at both arrays): **mixed**

| quantity | value |
|---|---|
| I_test (2,269 clocks incl. no-turn) | empty |
| I_fine (43,710 clocks incl. no-turn) | empty |
| no-turn clock in I | no |
| p_consist (date shuffles with non-empty I_test) | 0.043 (42 of 1,000) |
| drop-one | not robust: dropping C's 2012-05-29 event (usp000jm37) or C's 2020-10-08 event (us6000c6sf) leaves a non-empty I; the other 31 single drops leave it empty |
| named clocks in I | none (Wang 2008.5/r 2.5; Yang & Song 2009.0 and 2009.5, r 1) |

By the frozen rules: not *holds* (I_test empty), not *monotone* (no-turn not in I), not *broken* (I_fine
empty but not after every single drop), so **mixed**. Forecast: holds 20%, monotone 10%, broken 25%,
**mixed 30%**, untestable 15%.

What blocks every clock, per unit (from `m2core/m2_units.csv`): the plain calendar (no turn) orders 6 of the
11 units (YKA B, C, E; ILAR B, C, E) and fails 5 (YKA A, F, G; ILAR A, O), which need a turn. Wang et al.'s
clock orders 8 of 11 and fails YKA C, YKA E and ILAR E. At YKA, multiplet C's 2020 event is the only member in
its own state while its 2012 member still matches 1994-2001 (D 0.044-0.069). Multiplet A at YKA needs its
2020 and 2022 events to sit back before 2008 on the clock, so C's 2020 event can only reach the edge of its
family by going back past 1994; checked by hand, no turn date and return speed that does this also orders
multiplet E at YKA (its 2003 event differs from 2005, 2010 and 2022). Removing either of C's two late events
frees a clock, which is why the grade is mixed and not broken.

Report-only variants (pre-specified): YKA only (6 multiplets), era pairs kept (9), without multiplet A (6),
cut x0.8 and x1.2 (7 each): I_test and I_fine empty in every one. **ILAR only (5 multiplets): I_test share
0.236, I_fine non-empty, contains both Yang & Song r = 1 clocks (turn 2009.0 and 2009.5) but not Wang et al.'s
(2008.5, r 2.5), and not no-turn.**

## M2b (cross-array closure): **mixed**

Pool: within-multiplet pairs usable at both arrays, outside YKA's timing-error eras. ILAR-same pairs n = 5
(A 2003/2020; D 2003/2005, 2003/2012, 2005/2012; E 2003/2005). YKA-changed among them v = 1:
E 2003-05-26 / 2005-04-01, ILAR D 0.028, YKA D 0.1075 (cut 0.098). Not broken (needs v >= 2), not holds
(needs v = 0): **mixed**. Forecast: broken 35%, holds 20%, **mixed 15%**, untestable 30%.

Report-only: era pairs, 5 ILAR-same with 2 YKA-changed (D 2003/2015, YKA 0.112; G 2013/2017, YKA 0.117).
YKA-same but ILAR-changed: 3 pairs, all multiplet C (ILAR 0.17-0.40, YKA 0.044-0.093); rotation allows this
because ILAR decorrelates faster.

## Arm T (are the three disputed M03-24 YKA pairs beyond short-repeat scatter?): **untestable** (hand grade)

The yardstick is YKA pairs outside multiplet A, under 2 years apart, neither event in an era. m2-v1 has two:
D 2003-01-03 / 2004-11-30 (D 0.0147) and E 2003-05-26 / 2005-04-01 (D 0.1075). The plan needs at least 8, so
arm T is **untestable** (forecast 20%). The disputed values in m2-v1 equal the published ones (0.017939,
0.020867, 0.022813). The frozen grader gradet 0.1.0 is filed as job gradet-v1 to confirm this mechanically;
its output will be committed unchanged under results/gradet-v1/.

## Reading

Wang et al.'s (2024) one-turn reading predicts that a single clock orders the late-coda states of every
family at both arrays. Measured quantitatively, with one fixed cut and the same code that reproduces our
published M03-24 rows exactly, no clock does, including Wang et al.'s and the plain calendar. The conflict
sits mainly in multiplet C at YKA, and one event's removal frees a clock, so this does not refute rigid
one-turn rotation. The test is also weak: even random dates admit a clock only 4.2% of the time, so an empty
set is what most patterns give. The clearest new fact is that ILAR on its own admits the slower, symmetric
Yang & Song turn near 2009 and not Wang et al.'s faster-forward, slower-return clock. Arm W (published grades)
said the turn signal rests on multiplet A; arm M (measured waves) says the measured states of all families
together fit no one-turn clock.

## Limits

One fixed cut turns noisy D values into states; several units have only 3-4 members; some members have low
SNR (YKA 2022-10-15 SNR 6.2; YKA 2013-10-19 SNR 5.4); only one-turn clocks were tested; units share events and
are not independent; YKA's 2014-2020 and 2021-22 timing-error years remove information. We had seen Wang et
al.'s grade table and our own M03-24 values before freezing (hence the without-A variant). Not peer reviewed.
