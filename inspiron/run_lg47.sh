#!/usr/bin/env bash
# run_lg47.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs lg47-v1 of github.com/munimtechnologies/inner-core-repeaters (blind count of usable Yellowknife
# legacy records, NRCan 1989-2014 + EarthScope 2007+, with a cross-path control) on the Inspiron, with
# exactly the commands of its compete job.json (the compete queue has not started it). /out -> $R/out,
# /data -> $R/data. Labels are dropped inside lg47count.py before anything is written.
# One thread, CPUWeight=1 (set by the systemd-run that starts this script), nice 19. Writes only inside $B.
# Resumable: if $B/results/lg47-v1/exit.txt exists the job is skipped.
set -u
B="$HOME/mv2-jobs/icr-lg47"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_lg47.sh holds the lock; exiting"; exit 0; fi
log "run_lg47.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ] && "$OLDV/bin/python" -c "import obspy, numpy, scipy" 2>/dev/null; then
  VB="$OLDV/bin"; log "using existing venv python $OLDV (read-only; obspy/numpy/scipy import OK)"
else
  log "existing venv missing or lacks obspy; building $B/venv with user-level tools"
  P3="$(command -v python3.12 || command -v python3)"
  if [ ! -x "$B/venv/bin/python" ]; then
    if command -v uv >/dev/null 2>&1; then uv venv --python 3.12 "$B/venv" >> "$LOG" 2>&1
    else "$P3" -m venv "$B/venv" >> "$LOG" 2>&1; fi
  fi
  if command -v uv >/dev/null 2>&1; then
    VIRTUAL_ENV="$B/venv" uv pip install -r "$B/jobs/lg47/requirements.txt" >> "$LOG" 2>&1
  else
    "$B/venv/bin/python" -m pip install -q -r "$B/jobs/lg47/requirements.txt" >> "$LOG" 2>&1
  fi
  if ! "$B/venv/bin/python" -c "import obspy, numpy, scipy" 2>/dev/null; then
    log "SETUP FAILED: no python with obspy/numpy/scipy; stopping"; date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
  fi
  VB="$B/venv/bin"
fi
"$VB/python" -V > "$B/python-version.txt" 2>&1
uname -a > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

run_job() {  # name dir timeout_min cmd...
  local name="$1" dir="$2" tmo="$3"; shift 3
  local R="$B/results/$name"
  if [ -f "$R/exit.txt" ]; then log "skip $name (done, exit $(cat "$R/exit.txt"))"; return 0; fi
  rm -rf "$R"; mkdir -p "$R/out" "$R/data"
  rm -rf "$B/work/$name"; mkdir -p "$B/work"; cp -r "$B/jobs/$dir" "$B/work/$name"
  ( cd "$B/work/$name" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  local i=0 rc=0 cmd
  for cmd in "$@"; do
    i=$((i+1)); cmd="${cmd//@OUT@/$R/out}"; cmd="${cmd//@DATA@/$R/data}"
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && PATH="$VB:$PATH" timeout "${tmo}m" nice -n 19 bash -c "$cmd" ) \
      > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?; echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  date -u +%FT%TZ > "$R/finished.txt"; echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
}

run_job lg47-v1 lg47 180 \
  "python -m unittest -v test_lg47count" \
  "python lg47count.py --data-dir @DATA@ --out-dir @OUT@"

( cd "$B/results" && find . -type f -not -path '*/data/*' | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
