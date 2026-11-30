#!/usr/bin/env bash
# run_trio.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs three small, standard-library-only jobs of github.com/munimtechnologies/inner-core-repeaters
# on the Inspiron, with exactly the commands of their compete job.json files (the compete queue has
# not started them since 2026-11-29). /out is replaced by $R/out. One thread, CPUWeight=1 (set by the
# systemd-run that starts this script), nice 19. Writes only inside $B.
#   gradet-v1  (pre-registration 38 arm T confirmation; fetches the public grader + m2-v1 outputs)
#   kz45-v1    (pre-registration 45, Kazakh arrays; fetches public kzsim/arcsim pairs)
#   osc46-v1   (pre-registration 46, oscillating clocks; fetches the public frozen code + m2-v1 outputs)
# Each fetcher refuses to run unless the plan/inputs are public on GitHub main.
# Resumable: a job with $B/results/<name>/exit.txt is skipped.
set -u
B="$HOME/mv2-jobs/icr-trio"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_trio.sh holds the lock; exiting"; exit 0; fi
log "run_trio.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ]; then VB="$OLDV/bin"; log "using existing venv python $OLDV (read-only)"
else
  P3="$(command -v python3.12 || command -v python3)"
  mkdir -p "$B/pybin"; ln -sf "$P3" "$B/pybin/python"; VB="$B/pybin"; log "using system $P3"
fi
"$VB/python" -V > "$B/python-version.txt" 2>&1
uname -a > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

run_job() {  # name dir timeout_min cmd...
  local name="$1" dir="$2" tmo="$3"; shift 3
  local R="$B/results/$name"
  if [ -f "$R/exit.txt" ]; then log "skip $name (done, exit $(cat "$R/exit.txt"))"; return 0; fi
  rm -rf "$R"; mkdir -p "$R/out"
  rm -rf "$B/work/$name"; mkdir -p "$B/work"; cp -r "$B/jobs/$dir" "$B/work/$name"
  ( cd "$B/work/$name" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  local i=0 rc=0 cmd
  for cmd in "$@"; do
    i=$((i+1)); cmd="${cmd//@OUT@/$R/out}"
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && PATH="$VB:$PATH" timeout "${tmo}m" nice -n 19 bash -c "$cmd" ) \
      > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?; echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  date -u +%FT%TZ > "$R/finished.txt"; echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
}

run_job gradet-v1 gradet_job 120 \
  "python fetch_gradet.py --dest . --wait-min 90" \
  "python -m unittest -v test_gradet" \
  "python gradet.py --out-dir @OUT@" \
  "cp fetch_report.json @OUT@/fetch_report.json"

run_job kz45-v1 kz45 60 \
  "python -m unittest -v test_kz45" \
  "python kz45.py --out-dir @OUT@"

run_job osc46-v1 osc46 240 \
  "python fetch_osc46.py --dest frozen --wait-min 150" \
  "python -m unittest discover -s frozen -p test_osc46.py -v" \
  "python frozen/osc46.py --pairs frozen/m2_pairs.csv --committed-summary frozen/m2_summary.json --committed-units frozen/m2_units.csv --out-dir @OUT@" \
  "cp frozen/fetch_report.json @OUT@/fetch_report.json"

( cd "$B/results" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
