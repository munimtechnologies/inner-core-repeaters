#!/usr/bin/env bash
# run_nd49.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs ykand49-v1 (pre-registration 49, the Yellowknife noise-degradation test) of
# github.com/munimtechnologies/inner-core-repeaters on the Inspiron. Offline after the pinned-code
# download: it re-measures cached YKA beams of m2-v1 (read-only) and writes only inside $B.
# Uses the existing venv of icr-2026-11-29 read-only (obspy/numpy/scipy).
# Resumable: if $B/results/ykand49-v1/exit.txt exists the job is skipped.
set -u
B="$HOME/mv2-jobs/icr-nd49"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
M2="$HOME/mv2-jobs/icr-2026-11-29/results/m2-v1"
DATA="$M2/data"
REF="$M2/out/yka_runs"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_nd49.sh holds the lock; exiting"; exit 0; fi
log "run_nd49.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ] && "$OLDV/bin/python" -c "import obspy, numpy, scipy" 2>/dev/null; then
  PY="$OLDV/bin/python"; log "using existing venv python (read-only; obspy/numpy/scipy import OK)"
else
  log "SETUP FAILED: venv of icr-2026-11-29 missing or cannot import obspy/numpy/scipy"
  date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
if [ ! -d "$DATA/yka_proc_v1" ] || [ ! -s "$REF/C/yka_z004_pairs.csv" ]; then
  log "SETUP FAILED: m2-v1 YKA beam cache or reference rows not found"
  date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
log "m2-v1 cache: $(ls "$DATA/yka_proc_v1" | wc -l) beam files (read-only)"
"$PY" -V > "$B/python-version.txt" 2>&1
uname -srm > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

name="ykand49-v1"
R="$B/results/$name"
if [ -f "$R/exit.txt" ]; then
  log "skip $name (done, exit $(cat "$R/exit.txt"))"
else
  rm -rf "$R"; mkdir -p "$R/out"
  rm -rf "$B/work/$name"; mkdir -p "$B/work/$name"
  cp "$B/jobs/nd49/fetch_pinned.py" "$B/jobs/nd49/ykand49.py" "$B/jobs/nd49/test_ykand49.py" "$B/work/$name/"
  ( cd "$B/work/$name" && sha256sum *.py ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  rc=0; i=0
  for cmd in "\"$PY\" fetch_pinned.py" \
             "\"$PY\" -m unittest -v test_ykand49" \
             "\"$PY\" ykand49.py --data-dir \"$DATA\" --ref-dir \"$REF\" --out-dir \"$R/out\""; do
    i=$((i+1))
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && timeout 120m nice -n 19 bash -c "$cmd" ) \
      > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?; echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  ( cd "$B/work/$name" && sha256sum model.py phases.py xcorr.py yka.py yka_repick.py m2measure.py plan_seen.md ) >> "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/finished.txt"; echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
fi
( cd "$B/results" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
