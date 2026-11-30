#!/usr/bin/env bash
# run_pk48s.sh -- Apache-2.0 -- MV2, Munim, Inc. (mv2@munimtech.com)
# Made with AI agents working in MV2's name; not checked by a human expert.
#
# Runs pk48screen-v1 of github.com/munimtechnologies/inner-core-repeaters on the Inspiron: a coda-blind
# membership screen of post-2024-06-12 South Sandwich earthquakes against Wang et al.'s (2024) multiplets at the
# Kazakh arrays (public EarthScope data). Uses the existing venv of icr-2026-11-29 read-only (obspy/numpy/scipy),
# reads the kzsim-v1 waveform cache and the pk48count-v1 candidate list read-only, and writes only inside $B.
# Resumable: if $B/results/pk48screen-v1/exit.txt exists the job is skipped.
set -u
B="$HOME/mv2-jobs/icr-pk48s"
OLDV="$HOME/mv2-jobs/icr-2026-11-29/venv312"
RO_CACHE="$HOME/mv2-jobs/icr-2026-11-29/results/kzsim-v1/data/arcsim_cache"
CANDS="$HOME/mv2-jobs/icr-pk48/results/pk48count-v1/out/pk48_candidates.csv"
LOG="$B/run.log"
mkdir -p "$B/results"
cd "$B" || exit 1
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }
exec 9>"$B/run.lock"
if ! flock -n 9; then log "another run_pk48s.sh holds the lock; exiting"; exit 0; fi
log "run_pk48s.sh start (pid $$)"

if [ -x "$OLDV/bin/python" ] && "$OLDV/bin/python" -c "import obspy, numpy, scipy" 2>/dev/null; then
  PY="$OLDV/bin/python"; log "using existing venv python (read-only; obspy/numpy/scipy import OK)"
else
  log "SETUP FAILED: venv of icr-2026-11-29 missing or cannot import obspy/numpy/scipy"
  date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
if [ ! -s "$CANDS" ]; then
  log "SETUP FAILED: pk48count-v1 candidate list not found"; date -u +%FT%TZ > "$B/SETUP-FAILED.txt"; exit 2
fi
if [ -d "$RO_CACHE" ]; then log "kzsim-v1 cache present (read-only)"; else log "kzsim-v1 cache absent; downloading all"; fi
"$PY" -V > "$B/python-version.txt" 2>&1
uname -srm > "$B/host.txt"; nproc >> "$B/host.txt"; free -g >> "$B/host.txt"

name="pk48screen-v1"
R="$B/results/$name"
if [ -f "$R/exit.txt" ]; then
  log "skip $name (done, exit $(cat "$R/exit.txt"))"
else
  rm -rf "$R"; mkdir -p "$R/out" "$R/data"
  rm -rf "$B/work/$name"; mkdir -p "$B/work/$name"
  cp "$B/jobs/pk48s/fetch_pinned.py" "$B/jobs/pk48s/pk48screen.py" "$B/jobs/pk48s/test_pk48screen.py" "$B/work/$name/"
  cp "$CANDS" "$B/work/$name/pk48_candidates.csv"
  ( cd "$B/work/$name" && sha256sum *.py pk48_candidates.csv ) > "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/started.txt"
  log "start $name"
  rc=0; i=0
  for cmd in "\"$PY\" fetch_pinned.py" \
             "\"$PY\" -m unittest -v test_pk48screen" \
             "\"$PY\" pk48screen.py --events events.csv --candidates pk48_candidates.csv --data-dir \"$R/data\" --ro-cache \"$RO_CACHE\" --out-dir \"$R/out\""; do
    i=$((i+1))
    echo "[$i] ${cmd//"$HOME"/"~"}" >> "$R/steps.txt"
    ( cd "$B/work/$name" && timeout 180m nice -n 19 bash -c "$cmd" ) \
      > "$R/step$i.stdout.txt" 2> "$R/step$i.stderr.txt"
    rc=$?; echo "$rc" > "$R/step$i.exit.txt"
    [ "$rc" -ne 0 ] && break
  done
  ( cd "$B/work/$name" && sha256sum arcpilot.py arcsim.py kzpilot.py events.csv ) >> "$R/inputs.sha256" 2>&1
  date -u +%FT%TZ > "$R/finished.txt"; echo "$rc" > "$R/exit.txt"
  log "end $name rc=$rc"
fi
( cd "$B/results" && find . -type f -not -path "*/data/*" | sort | xargs -d '\n' sha256sum ) > "$B/SHA256SUMS.txt" 2>&1
date -u +%FT%TZ > "$B/DONE.txt"
log "all done"
