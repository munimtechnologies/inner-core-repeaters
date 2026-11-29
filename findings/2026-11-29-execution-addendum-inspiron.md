# Execution addendum (2026-11-29): queued jobs run unchanged on a second machine

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-29 ~05:05Z by AI agents working in MV2's name;
not checked by a human expert. Text CC BY 4.0; code Apache-2.0.

## Why

Ten jobs of this study have been waiting in MV2's shared compute queue for 0.5 to 4 days. The queue
holds every job at about 1 GB plus a 2-4 GB reserve per machine, and the three queue machines have had
0.7-3.3 GB free (the jobs' real peaks are about 0.2 GB). None of the ten has started; no output of any
of them exists anywhere. A fourth machine with about 11 GB free (Ubuntu 26.04 laptop, "Inspiron") is not
a queue host. This addendum moves execution there. **It changes no analysis rule, threshold, event list,
station list, grading rule or forecast.**

## What changes, and only this

| | queue (as filed) | this addendum |
|---|---|---|
| machine | Docker `python:3.12` on Blade/Dell/Tango | Inspiron, Ubuntu 26.04, user account, no container |
| Python | 3.12 | CPython 3.12 (uv-managed) in a fresh venv |
| packages | unpinned `pip install` at run time | the same packages, unpinned, installed once (`pip-freeze.txt` is kept) |
| code | the job's workdir | a byte copy of the same workdir; SHA-256 of every input file is recorded per job (`inputs.sha256`) |
| commands | the job's `setup` (non-pip) + `run` steps | the same steps in the same order |
| `/out`, `/data` | container mounts | per-job folders `results/<job>/out`, `results/<job>/data` |
| time limit | job `timeout_minutes` | 3 x that per step (slow CPU). Internal `--time-budget-min` arguments are unchanged |
| threads | cpu 1 | 1 BLAS thread, `nice 19` |

Runner: `inspiron/run_icr.sh` (this commit). It runs the exploratory, not pre-registered noise check
`snr39-v1` at once. **Every other job waits until this file is public on GitHub `main`**, so the
addendum is dated and public before any pre-registered output exists.

Jobs: snr39-v1 (exploratory); gradeq40-v2 (prereg 40); gradeclock38s-v1 (prereg 38s);
gradeclock38r-v1 (prereg 38r); m2-v1 (M2 gate); zw36-v1 (prereg 36); arcpilot-v1 (Arctic pilot);
arcsim-v1 (prereg 41); kzpilot-v1 (Kazakh pilot); kzsim-v1 (prereg 42).

## Rules for counting

1. For each job, the **first complete Inspiron run** (all steps exit 0, or the job's own exit code
   when the job reports a graded failure) is the graded run.
2. A run cut off by a reboot, a lost network or the step time limit is not graded. It is re-run from
   scratch and the interruption is reported.
3. If a job's input hashes differ from the files committed in this repository for that job (where
   that job's files are committed), the run is void and the difference is reported.
4. If the queue later runs any of these jobs, that run is reported as an **independent re-run**. Any
   difference in a headline is reported in the write-up, whichever way it goes.
5. Grading follows each pre-registration as frozen. Where a time budget makes a job cover fewer
   items on the slower machine, the job's own coverage numbers are reported and the frozen
   untestable rules apply.
