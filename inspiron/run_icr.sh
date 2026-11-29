#!/usr/bin/env bash
# run_icr.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs MV2's ten queued inner-core-repeaters compete jobs UNCHANGED on the Inspiron
# (Ubuntu), because the shared compete queue has held them 0.5-4 days for free memory.
# Same files (copied from the queued job workdirs), same commands, same unpinned pip
# packages, CPython 3.12 (as the python:3.12 image), 1 thread each, nice 19.
# Only /out and /data are replaced by per-job folders under $B/results/<name>/.
#
# Order: snr39-v1 (exploratory, not pre-registered) runs at once. Every other job
# (pre-registered or grading a pre-registration) waits until the execution addendum
# findings/2026-11-29-execution-addendum-inspiron.md is public on GitHub main.
# Resumable: a job whose results/<name>/exit.txt exists is skipped; re-launching after a
# reboot re-runs only unfinished jobs from scratch (an interrupted job is never graded).
set -u
B="$HOME/mv2-jobs/icr-2026-11-29"
V="$B/venv312"
PY="$V/bin/python"
ADD_URL="https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/findings/2026-11-29-execution-addendum-inspiron.md"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
# one runner at a time (a second launch while the first still runs exits at once)
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_icr.sh holds the lock; exiting"; exit 0; fi
[ -f "$B/STARTED.txt" ] || date -u +%FT%TZ > "$B/STARTED.txt"
log "run_icr.sh start (pid $$)"

# fetch URL to stdout with curl, wget or python3 (whichever exists)
get() {
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$1"
  elif command -v wget >/dev/null 2>&1; then wget -qO- "$1"
  else python3 -c 'import sys,urllib.request;sys.stdout.write(urllib.request.urlopen(sys.argv[1],timeout=60).read().decode())' "$1"
  fi
}

# ---------------------------------------------------------------- environment (idempotent)
UV="$(command -v uv 2>/dev/null || true)"
[ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ] && UV="$HOME/.local/bin/uv"
if [ -z "$UV" ]; then
  log "installing uv (user-level, no sudo)"
  get https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >> "$LOG" 2>&1
  UV="$HOME/.local/bin/uv"
fi
[ -x "$UV" ] || { log "uv install FAILED"; echo "uv install failed" > "$B/SETUP-FAILED.txt"; exit 2; }
if [ ! -x "$PY" ]; then
  log "creating venv (CPython 3.12)"
  "$UV" venv --python 3.12 "$V" >> "$LOG" 2>&1 || { log "venv FAILED"; echo "venv failed" > "$B/SETUP-FAILED.txt"; exit 2; }
fi
if [ ! -f "$B/pip-freeze.txt" ]; then
  log "installing packages"
  "$UV" pip install --python "$PY" numpy scipy matplotlib obspy requests openpyxl >> "$LOG" 2>&1 \
    || { log "pip FAILED"; echo "pip failed" > "$B/SETUP-FAILED.txt"; exit 2; }
  "$UV" pip freeze --python "$PY" > "$B/pip-freeze.txt" 2>&1
  "$PY" -V > "$B/python-version.txt" 2>&1
  uname -a > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"
fi

# ---------------------------------------------------------------- one job
# run_job <name> <jobdir under $B/jobs> <timeout minutes> <cmd>...   (@OUT@ and @DATA@ are replaced)
run_job() {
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
    i=$((i+1))
    cmd="${cmd//@OUT@/$R/out}"; cmd="${cmd//@DATA@/$R/data}"
    echo "[$i] $cmd" >> "$R/steps.txt"
    ( cd "$B/work/$name" && PATH="$V/bin:$PATH" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
        timeout "${tmo}m" nice -n 19 bash -c "$cmd" ) > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?
    echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  date -u +%FT%TZ > "$R/finished.txt"
  echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
}

wait_addendum() {
  local n=0
  until get "$ADD_URL" 2>/dev/null | grep -q "Execution addendum"; do
    n=$((n+1)); [ "$n" -gt 288 ] && { log "addendum never appeared (24 h); stopping"; return 1; }
    sleep 300
  done
  log "addendum is public"; date -u +%FT%TZ > "$B/ADDENDUM-SEEN.txt"; return 0
}

# ---------------------------------------------------------------- the jobs (timeouts = 3x compete limit, slow CPU)
run_job snr39-v1 snr39 90 \
  "python -m unittest -v test_snr39" \
  "python snr39.py --out-dir @OUT@"

wait_addendum || exit 3

lane_a() {
  run_job gradeq40-v2 gradeq40 180 \
    "python -m unittest -v test_gradeq40" \
    "python gradeq40.py --out-dir @OUT@"
  run_job gradeclock38s-v1 gradeclock38s 360 \
    "python -m unittest -v test_gradeclock38s" \
    "python gradeclock38s.py --data-dir @DATA@ --out-dir @OUT@"
  run_job gradeclock38r-v1 gradeclock38r 360 \
    "python -m unittest -v test_gradeclock38r" \
    "python gradeclock38r.py --data-dir @DATA@ --out-dir @OUT@"
  run_job m2-v1 m2measure 780 \
    "python -m unittest -v test_get_frozen" \
    "python get_frozen.py --dest ." \
    "python -m unittest -v test_m2measure" \
    "python fetch_pinned.py --dest v080" \
    "python m2measure.py --mods v080 --data-dir @DATA@ --out-dir @OUT@ --time-budget-min 200"
  run_job zw36-v1 zw36 900 \
    "python -m unittest -v test_zw36" \
    "python zw36.py --data-dir @DATA@ --out-dir @OUT@ --time-budget-min 200"
}
lane_b() {
  run_job arcpilot-v1 arcpilot 360 \
    "python -m unittest -v test_arcpilot" \
    "python arcpilot.py --events events.csv --out-dir @OUT@"
  run_job kzpilot-v1 kzpilot 450 \
    "python fetch_pinned.py" \
    "python -m unittest -v test_kzpilot" \
    "python kzpilot.py --events events.csv --out-dir @OUT@"
  run_job arcsim-v1 arcsim 450 \
    "python fetch_pinned.py" \
    "python -m unittest -v test_arcsim" \
    "python arcsim.py --events events.csv --data-dir @DATA@ --out-dir @OUT@"
  run_job kzsim-v1 kzsim 720 \
    "python fetch_pinned.py" \
    "python -m unittest -v test_kzsim" \
    "python kzsim.py --events events.csv --data-dir @DATA@ --out-dir @OUT@"
}
lane_a & PA=$!
lane_b & PB=$!
wait "$PA" "$PB"
( cd "$B/results" && find . -type f -not -path "*/data/*" | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
