#!/usr/bin/env bash
# run_pk48.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs pk48count-v1 of github.com/munimtechnologies/inner-core-repeaters on the Inspiron: a COUNT of ComCat
# South Sandwich events after 2024-06-12 near the 14 measured multiplets, and whether EarthScope serves KZ array
# data for them (HTTP status and byte counts only; no waveform is read). Standard-library Python only; uses the
# existing venv python of icr-2026-11-29 read-only (or system python3 >= 3.10). Writes only inside $B.
# Resumable: if $B/results/pk48count-v1/exit.txt exists the job is skipped.
set -u
B="$HOME/mv2-jobs/icr-pk48"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_pk48.sh holds the lock; exiting"; exit 0; fi
log "run_pk48.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ]; then
  VB="$OLDV/bin"; log "using existing venv python (read-only)"
elif python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>/dev/null; then
  VB="$(dirname "$(command -v python3)")"; log "using system python3"
else
  log "SETUP FAILED: no python >= 3.10"; date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
"$VB/python" -V > "$B/python-version.txt" 2>&1 || "$VB/python3" -V > "$B/python-version.txt" 2>&1
PY="$VB/python"; [ -x "$PY" ] || PY="$VB/python3"
uname -srm > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

name="pk48count-v1"
R="$B/results/$name"
if [ -f "$R/exit.txt" ]; then
  log "skip $name (done, exit $(cat "$R/exit.txt"))"
else
  rm -rf "$R"; mkdir -p "$R/out"
  rm -rf "$B/work/$name"; mkdir -p "$B/work/$name"
  cp "$B/jobs/pk48/pk48count.py" "$B/jobs/pk48/test_pk48count.py" "$B/work/$name/"
  ( cd "$B/work/$name" && sha256sum *.py ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  rc=0; i=0
  for cmd in "\"$PY\" -m unittest -v test_pk48count" \
             "\"$PY\" pk48count.py --out-dir \"$R/out\""; do
    i=$((i+1))
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && timeout 90m nice -n 19 bash -c "$cmd" ) \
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
