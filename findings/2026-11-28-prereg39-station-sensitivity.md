# Pre-registration 39, station sensitivity (exploratory): the census headline does not rest on any one station

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-28. Text CC BY 4.0.
Made by AI agents working in MV2's name; no human expert has checked it.

**Not pre-registered.** The [graded census](2026-11-28-prereg39-results.md) disclosed that hits are spread
very unevenly over stations (GT.LPAZ 3 of 52 scores, IU.LCO + IU.QSPA + IU.TRQA 51 of 87). This note asks
two questions about that, after the per-pair scores had been seen, so it is a sensitivity check and
nothing in the graded result changes. Numbers: [`results/wsc39-v2/prereg39_station_sensitivity.json`](../results/wsc39-v2/prereg39_station_sensitivity.json),
all derived by hand from `wsc39_pairs.csv` and `wsc39_mantlep_pairs.csv` with the frozen rules.

## 1. Does the headline depend on one station?

We removed each station's scores from every pair (and, separately, the three hit-heavy IU stations
together), recomputed each pair's n and h and re-applied the pre-registered rules.

| Removed | Odd | Clean | Unresolved | Untestable | Headline |
|---|---|---|---|---|---|
| none (graded) | 7 | 6 | 1 | 0 | common |
| GT.DBIC, GT.LBTB, IU.LCO, IU.LSZ or IU.TSUM (each) | 7 | 6 | 1 | 0 | common |
| GT.LPAZ | 6 | 5 | 0 | 3 (D H K) | common |
| GT.PLCA | 6 | 7 | 0 | 1 (K) | common |
| GT.VNDA | 6 | 5 | 0 | 3 (D H K) | common |
| IU.QSPA | 7 | 5 | 0 | 2 (D H) | common |
| IU.TRQA | 7 | 7 | 0 | 0 | common |
| IU.LCO + IU.QSPA + IU.TRQA | 5 (B E F K N) | 6 | 0 | 3 (D G H) | common |

"Source problems common" survives every single-station removal and the removal of the three
hit-heavy stations together (5 odd of 11 testable, rule: at least 3 and at least 25%). Without those
three stations, six pairs are still S, e.g. B 739-757 (hits at PLCA, LSZ, TSUM), E 811-754 (PLCA, VNDA,
LSZ), both of F's pairs with 744 (LPAZ, VNDA, and TSUM), K 705-729 (LPAZ, VNDA), N 707-756 (DBIC, LBTB,
VNDA). The only verdict that flips is multiplet C, whose single testable pair sits at the
inconclusive boundary.

## 2. Is the yardstick unusually tight at the hit-heavy stations, or loose at LPAZ?

| Station | Reference pairs | Median D | Hit needs D above |
|---|---|---|---|
| GT.LPAZ | 21 | 0.041 | 0.117 |
| IU.LCO | 21 | 0.012 | 0.029 |
| IU.QSPA | 28 | 0.012 | 0.021 |
| IU.TRQA | 10 | 0.017 | 0.043 |

The three IU stations agree with each other; LPAZ's M03-24 yardstick is about three times wider. At
LPAZ only gross differences score a hit (F's 744 pairs, D 0.17 and 0.22; K, 0.17; every pair of the
positive control I, 0.19-0.44). Multiplet B's six post-2004 pairs, the clearest case of opposite
rankings, are not marginal at the IU stations: D 0.043-0.205, 3.6 to 16.6 times the station's reference
median. At LPAZ the same pairs have D 0.0065-0.020, below LPAZ's own reference median: there it is the
M03-24 events that are unlike each other, not B's.

So the station dependence is mostly a yardstick-width effect at one station, not three anomalously
tight stations. Why M03-24 is loose at LPAZ (noise in those years, or LPAZ near a nodal direction of
M03-24's mechanism) is not tested.

## Limits

Post hoc, with the scores already seen; it cannot raise or lower the graded result. Removing stations
also removes testable pairs (D, G, H, K become untestable in some rows), so the odd share is computed
over fewer multiplets. D is a 1-2 Hz mantle-P coda measure, not a source offset.
