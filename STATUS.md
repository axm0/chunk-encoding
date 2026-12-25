# Where it stands, 25 December 2026, 04:15 CST
Stopped for the night. Nothing is running.

**Done:** the parts test, clean clips, ordinary x264, the first-frame encodes, the confirmation encodes, a clean-copy check (100 of 100 saved results came out the same).

**Not done**
1. Timing. Runs 2 to 4 of the main test and runs 1 to 3 of the confirmation. Two tries at run 2 were cut off (one moved to other threads at 00:32, one stopped at 04:09). Neither counts. Only the pilot, run 1, is complete.
2. NVENC: 1,550 of 3,264 encodes. Does not count until it is complete.
3. After that: the tables in README sections 2, 3, 5 and 6, `figures.py`, and the @@ gaps in the private walkthrough.

**Next, in this order**
1. On the PC, in `~/Development/Projects/oss-work/chunk` (builds, clips and raw results are still there): ask for reserved threads 18-23, then `pc.py chunk 'bash timing.sh > timing.log 2>&1'`. About 75 minutes. It must end with TIMING_DONE.
2. `pc.py chunk '.venv/bin/python nvenc-run.py'`. It continues where it stopped.
3. Copy `match-time2..4.jsonl`, `confirm/confirm-time1..3.jsonl` and `nvenc.jsonl` into `match/`, `confirm/` and `nvenc/`. Run the reports and `figures.py`, and replace the pilot tables.
4. Report the confirmation whatever it shows. Then delete the PC folder.

No new experiments. Private: no remote, no push.
