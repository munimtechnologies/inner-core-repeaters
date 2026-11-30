#!/usr/bin/env python3
"""lg47diag: why do the legacy Yellowknife pairs fail the direct-P gate? (blind to core-coda outcomes)

MV2, Munim, Inc. Apache-2.0. Written with AI agents working in his name; no human expert has
checked it yet. Part of https://github.com/munimtechnologies/inner-core-repeaters .

lg47-v1 (lg47count 0.1.0) found that only 5 of the 25 graded decade-apart pairs with a pre-2007
Yellowknife (YKA) member pass zw33 0.1.0's direct-P gate, all in multiplet F (A 0/7, C 0/9, J 0/2,
O 0/2), but it kept only `ok_direct` and `reason` ("cc_ref or SNR"). This wrapper re-runs
lg47count 0.1.0 UNCHANGED (same events, same archives, same cache, same frozen processing) with
one difference: for the long pairs it also writes the direct-P gate statistics (alignment lag,
envelope / fine / reference correlations, onset, direct-P SNR of each member). Core-coda labels,
D values, floors, half-window values and coda SNRs are still dropped before anything is written.

Nothing here grades a hypothesis. It decides whether pre-registration 47 (draft) is worth freezing.
"""
import sys

import lg47count as L

VERSION = "0.2.0"
# Direct-P keys of zw33.measure_pair (names as written in results/lg47-v1/out/lg47_crosspath.csv).
DIRECT_KEYS = ("ok_direct", "reason", "n_common", "lag_s", "cc_env", "cc_fine", "cc_ref",
               "onset_s", "onset_triggered", "snr_direct_a", "snr_direct_b")


def gate_stats(r):
    """Keep only direct-P gate statistics of a measure_pair result (blind to core-coda outcomes)."""
    return {k: r[k] for k in DIRECT_KEYS if k in r}


def patch():
    """Point lg47count at gate_stats and mark the version; returns the patched module."""
    L.gate_only = gate_stats
    L.VERSION = "%s (lg47diag %s: direct-P statistics kept)" % (L.VERSION, VERSION)
    return L


def main(argv=None):
    patch()
    return L.main(argv)


if __name__ == "__main__":
    sys.exit(main())
