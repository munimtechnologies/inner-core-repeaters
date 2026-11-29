# Pre-registration 38, arm W follow-ups graded: robustness (38r) and source gate (38s)

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-29 ~19:45Z. Text CC BY 4.0, code Apache-2.0.
Made with AI agents working in MV2's name; no human expert has checked it.

Both jobs ran unchanged on the Inspiron under the public execution addendum
(`findings/2026-11-29-execution-addendum-inspiron.md`), exit 0, and both first reproduced arm W exactly
(143 rows; 193 and 141 comparisons; s* 0.124352 and 0.120567; `checks_ok: true`). Grades below are read
from `results/gradeclock38r-v1/gradeclock38r_summary.json` and
`results/gradeclock38s-v1/gradeclock38s_summary.json`, applying the rules frozen in
`findings/2026-11-27-prereg38r-robustness-plan.md` and `findings/2026-11-27-prereg38s-source-gated-plan.md`.
Both are labelled follow-ups of a graded result (arm W), not new confirmatory tests.
W1 = any clock beats date-shuffled grades (p < 0.05); W2 = a turn beats the plain calendar by more than
shuffles allow (p < 0.05). Comparisons share events, so only the shuffle null carries p (500 shuffles,
seed 38; 0.002 is the floor).

## 38r: robustness

| Check | YKA | ILAR | Forecast |
|---|---|---|---|
| R1 drop multiplet A: W1 | structure (p 0.012; 121 comparisons) | no-structure (p 0.299; 67) | structure YKA 55%, ILAR 35% |
| R1 drop multiplet A: W2 | not-needed (p 0.228) | turn-needed (p 0.046) | turn-needed YKA 40%, ILAR 25% |
| R2 YKA without timing-error eras (W1/W2/W3) | structure (0.006) / turn-needed (0.012) / top5 (Wang 0.13%) | - | 85% / 70% / 55% |
| R3 A's best clocks scored on the other families | transfers (1.0% of clocks better) | transfers (3.4%) | YKA 40%, ILAR 30% |

R1 numbers. YKA without A: calendar s = 0.421; best fine clock 0.174 (turn 2010.4-2010.8, return 1.46-1.61x
slower); Wang et al.'s clock 0.190; best clock on shuffled dates 0.231 (5th pct), 0.322 (median), 0.421 (95th).
ILAR without A: calendar 0.597; best 0.224 (turn 2013.2-2014.7, ratio 0.61-0.94, i.e. a faster return);
Wang 0.313; shuffles 0.164 / 0.284 / 0.403.
R2: 48 YKA pairs masked; 65 comparisons remain; calendar 0.538, best 0.077 (turn 2008.6-2010.8), Wang 0.092.
R3: YKA, A alone picks 15 tied clocks (turn 2008.85-2009.3, return 2.27-2.50x slower; Wang's is 2008.5, 2.5x);
on the other families their upper-median score 0.207 is beaten by 1.0% of clocks. ILAR, A alone picks 696
tied clocks (turn 2004.25-2008.75, ratio 2.6-19.4); upper median on the others 0.313, beaten by 3.4%.

**Reading, as the plan fixed it.** R1 is *no-structure or not-needed at both arrays* (YKA not-needed, ILAR
no-structure), so **the arm-W result is essentially one family, multiplet A, and we say so wherever arm W is
cited** (the published article is updated today). R2 turn-needed: the YKA signal survives removing the
bad-clock years. R3 transfers at both arrays: a clock learned on A alone orders the other families better
than 97-99% of candidate clocks, which one rigid rotation predicts.
Together (our reading, not a graded quantity): the other families agree with A's clock but are too few,
on their own, to demand a turn against the shuffle null.
Forecast record: R1 at YKA came out as forecast-favoured for structure but against for the turn; R3
transfers at both arrays, which we had given 40% and 30%.

## 38s: source gate (flags from the frozen census wsc39 v0.2.0)

12 odd members (Wang numbers 719 723 739 744 754 757 758 811 825 833 857 862).

| Set | YKA | ILAR |
|---|---|---|
| WS1 (primary): drop pairs with an odd member or flagged S | survives: 56 pairs, 96 comparisons; W1 p 0.002, W2 p 0.006; Wang top 0.46% | survives: 35 pairs, 91 comparisons; W1 p 0.010, W2 p 0.026; Wang top 2.0% |
| WS2 (strict): keep only same-source (N) and yardstick pairs | survives: 26 pairs, 74 comparisons; W1 p 0.010, W2 p 0.004 | lost: 23 pairs, 67 comparisons; W1 p 0.026, W2 not-needed p 0.232 |
| W4 (same clock at both arrays) | consistent (WS1 and WS2) | |

**Headline (WS1): survives** (forecast: survives 60%, mixed 25%, lost 10%, unchanged 5%).
As the plan says: the turn signal in the published grades does not come from earthquakes that fail the
mantle-P source test; it does not make the grades independent, they remain by-eye grades.
WS2 was testable at both arrays (forecast 50% and 35%); survives at YKA, lost at ILAR.

## What this changes

Arm W ("backtracking grades pass a shuffle test at both arrays") stands as graded, with two qualifications
now attached to every citation: it is carried by multiplet A, and the ILAR half does not survive the strict
same-source set. It survives YKA's timing-error years and the census's suspect sources.
