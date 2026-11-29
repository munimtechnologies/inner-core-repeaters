#!/usr/bin/env bash
# run_xfer44.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs pre-registration 44's measuring job xfer44-v1 on the Inspiron (Ubuntu), as the plan allows
# (the Inspiron runner, or the compete queue as fallback). Same files and commands as the compete
# job, CPython 3.12, 1 thread, nice 19. Writes only inside $B.
# It waits until xfer44/xfer44.py and the pre-registration 44 plan are public on GitHub main.
# Resumable: if $B/results/xfer44-v1/exit.txt exists it does nothing.
set -u
B="$HOME/mv2-jobs/icr-xfer44"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
V="$B/venv312"
CODE_URL="https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/xfer44/xfer44.py"
PLAN_URL="https://raw.githubusercontent.com/munimtechnologies/inner-core-repeaters/main/findings/2026-11-29-prereg44-calibrated-transfer-plan.md"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_xfer44.sh holds the lock; exiting"; exit 0; fi
log "run_xfer44.sh start (pid $$)"
get() {
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$1"
  elif command -v wget >/dev/null 2>&1; then wget -qO- "$1"
  else python3 -c 'import sys,urllib.request;sys.stdout.write(urllib.request.urlopen(sys.argv[1],timeout=60).read().decode())' "$1"
  fi
}

# ---------------------------------------------------------------- environment
PY=""
if [ -x "$OLDV/bin/python" ] && "$OLDV/bin/python" -c "import obspy, numpy, scipy, requests" 2>/dev/null; then
  PY="$OLDV/bin/python"; VB="$OLDV/bin"; log "using existing venv $OLDV"
else
  UV="$(command -v uv 2>/dev/null || true)"
  [ -z "$UV" ] && [ -x "$HOME/.local/bin/uv" ] && UV="$HOME/.local/bin/uv"
  if [ -z "$UV" ]; then
    log "installing uv (user-level, no sudo)"
    get https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >> "$LOG" 2>&1
    UV="$HOME/.local/bin/uv"
  fi
  [ -x "$UV" ] || { log "uv install FAILED"; echo "uv install failed" > "$B/SETUP-FAILED.txt"; exit 2; }
  [ -x "$V/bin/python" ] || "$UV" venv --python 3.12 "$V" >> "$LOG" 2>&1 \
    || { log "venv FAILED"; echo "venv failed" > "$B/SETUP-FAILED.txt"; exit 2; }
  "$UV" pip install --python "$V/bin/python" numpy scipy matplotlib obspy requests >> "$LOG" 2>&1 \
    || { log "pip FAILED"; echo "pip failed" > "$B/SETUP-FAILED.txt"; exit 2; }
  PY="$V/bin/python"; VB="$V/bin"
fi
"$VB/python" -m pip freeze > "$B/pip-freeze.txt" 2>/dev/null || "$VB/python" -c "import obspy,numpy;print('obspy',obspy.__version__,'numpy',numpy.__version__)" > "$B/pip-freeze.txt"
"$PY" -V > "$B/python-version.txt" 2>&1
uname -a > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

# ---------------------------------------------------------------- wait for the code and plan to be public
n=0
until get "$CODE_URL" 2>/dev/null | grep -q 'VERSION = "0.1.0"' && get "$PLAN_URL" 2>/dev/null | grep -q 'Pre-registration 44'; do
  n=$((n+1)); [ "$n" -gt 288 ] && { log "xfer44.py or the plan never appeared on GitHub (24 h); stopping"; exit 3; }
  sleep 300
done
log "xfer44.py and plan are public"; date -u +%FT%TZ > "$B/CODE-PUBLIC-SEEN.txt"

# ---------------------------------------------------------------- the job (timeout 600 min, slow CPU)
name="xfer44-v1"; R="$B/results/$name"
if [ -f "$R/exit.txt" ]; then log "skip $name (done, exit $(cat "$R/exit.txt"))"; exit 0; fi
rm -rf "$R"; mkdir -p "$R/out" "$R/data"
rm -rf "$B/work/$name"; mkdir -p "$B/work"; cp -r "$B/jobs/xfer44" "$B/work/$name"
( cd "$B/work/$name" && find . -type f | sort | xargs -d '\n' sha256sum ) > "$R/inputs.sha256" 2>&1
date -u +%FT%TZ > "$R/started.txt"
log "start $name"
i=0; rc=0
for cmd in "python -m unittest -v test_xfer44" \
           "python xfer44.py --data-dir $R/data --out-dir $R/out --time-budget-min 420"; do
  i=$((i+1))
  echo "[$i] $cmd" >> "$R/steps.txt"
  ( cd "$B/work/$name" && PATH="$VB:$PATH" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
      timeout 600m nice -n 19 bash -c "$cmd" ) > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
  rc=$?
  echo "$rc" > "$R/step$i.exit.txt"
  [ "$rc" -ne 0 ] && break
done
date -u +%FT%TZ > "$R/finished.txt"
echo "$rc" > "$R/exit.txt"
log "end $name rc=$rc"
( cd "$B/results" && find . -type f -not -path "*/data/*" | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
