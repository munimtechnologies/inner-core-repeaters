#!/usr/bin/env bash
# run_lg47diag.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs lg47diag-v1 of github.com/munimtechnologies/inner-core-repeaters on the Inspiron: lg47count 0.1.0
# re-run unchanged, but writing the direct-P gate statistics of the 25 legacy Yellowknife pairs (core-coda
# values are still dropped). Reuses lg47-v1's waveform cache read-mostly (~/mv2-jobs/icr-lg47/results/lg47-v1/data)
# if it exists, so it should not need to re-download. Writes only inside $B (and the cache folder above, only if a
# file is missing there). One thread, CPUWeight=1 (set by the systemd-run that starts this script), nice 19.
# Resumable: if $B/results/lg47diag-v1/exit.txt exists the job is skipped.
set -u
B="$HOME/mv2-jobs/icr-lg47d"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
CACHE="$HOME/mv2-jobs/icr-lg47/results/lg47-v1/data"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_lg47diag.sh holds the lock; exiting"; exit 0; fi
log "run_lg47diag.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ] && "$OLDV/bin/python" -c "import obspy, numpy, scipy" 2>/dev/null; then
  VB="$OLDV/bin"; log "using existing venv python (read-only; obspy/numpy/scipy import OK)"
else
  log "SETUP FAILED: existing venv missing or lacks obspy; stopping"; date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
"$VB/python" -V > "$B/python-version.txt" 2>&1
uname -srm > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

name="lg47diag-v1"
R="$B/results/$name"
if [ -f "$R/exit.txt" ]; then
  log "skip $name (done, exit $(cat "$R/exit.txt"))"
else
  rm -rf "$R"; mkdir -p "$R/out"
  if [ -d "$CACHE" ]; then DATA="$CACHE"; log "reusing lg47-v1 cache"; else DATA="$R/data"; mkdir -p "$DATA"; log "no cache; fresh download"; fi
  rm -rf "$B/work/$name"; mkdir -p "$B/work/$name"
  cp "$B/jobs/lg47/lg47count.py" "$B/jobs/lg47/test_lg47count.py" "$B/jobs/lg47diag/lg47diag.py" \
     "$B/jobs/lg47diag/test_lg47diag.py" "$B/work/$name/"
  ( cd "$B/work/$name" && sha256sum *.py ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  rc=0; i=0
  for cmd in "python -m unittest -v test_lg47count test_lg47diag" \
             "python lg47diag.py --data-dir \"$DATA\" --out-dir \"$R/out\""; do
    i=$((i+1))
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && PATH="$VB:$PATH" timeout 120m nice -n 19 bash -c "$cmd" ) \
      > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?; echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  date -u +%FT%TZ > "$R/finished.txt"; echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
fi
( cd "$B/results" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
