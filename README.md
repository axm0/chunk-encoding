# chunk-encoding

An AI video model such as Self Forcing makes 12 frames at a time. Can a live H.264 encoder save bits by looking ahead inside each batch, without adding delay?

**Not finished: read `STATUS.md` first.** The matched-CPU timing has only a one-run pilot, and the graphics card test is incomplete.

What holds so far:
- **Batching saves the bits.** Without matching CPU time, batches of 12 save a median of 13 to 22% on AI clips and 12 to 15% on clean clips at equal VMAF. The planner fixes change nothing without a bitrate cap. With one they add a median of 0 to 6 points. Fix 2 on its own shows nothing.
- **With a small buffer the worst frames get worse**, by about 2 to 5 VMAF points at 0.25 s.
- **The first plan, without `trellis` in the batches, failed with a cap** once the baseline got the same CPU time (pilot timing).
- **Clean clips with a cap were not confirmed** on unused clips so far. AI clips look confirmed on average.

## What was compared
x264 `veryfast`, one thread, 832x480, 81 frames, encoded as 16 fps.
- **Baseline:** zero delay, no B-frames, no lookahead.
- **Batching only:** 9 frames, then 12 at a time, with B-frames and lookahead inside the batch. Every frame leaves before the next batch arrives. This needs a small x264 change, because stock x264 can't go on after it has been emptied.
- **Planner fixes**, three small changes to how x264 plans for a bitrate cap: (1) the plan leaves out the last group of frames; (2) B-frames are priced against the outer frames and not the nearer middle one; (3) the row-by-row control lowers quality too early.

"Saved" is bits saved at equal quality (BD-rate with the sign flipped), as a median over sources with [95% interval] and (lowest to highest source). Clips cut from one film count as one source. "Worst frames" is the mean VMAF of the worst 5% of frames at the same bitrate targets.

## 1. Which part saves the bits?
CPU time is **not** matched in this table. Batches of 12, equal VMAF, 6,732 encodes, no buffer overflows.

| Clips | Buffer | Batching only | With all three fixes | The fixes add | Worst frames: baseline, batching only, all fixes |
|---|---|---:|---:|---:|---|
| AI | none | 21.9 [18.8, 30.0] (9.8 to 43.4) | same | 0, same bytes | bitrates differ |
| AI | 1 s | 15.7 [12.0, 17.3] (2.6 to 30.6) | 18.9 [14.9, 21.9] (2.7 to 34.0) | 5.5 [2.3, 6.7] | 82.6, 81.5, 84.3 |
| AI | 0.25 s | 12.9 [11.2, 15.8] (4.3 to 28.9) | 14.2 [12.6, 16.1] (5.5 to 26.0) | 0.2 [-0.4, 1.1] | 78.0, 74.6, 75.6 |
| Clean | none | 12.5 [12.1, 21.2] (3.8 to 24.3) | same | 0, same bytes | bitrates differ |
| Clean | 1 s | 14.5 [6.8, 17.1] (0.4 to 38.9) | 16.2 [12.6, 20.5] (-3.6 to 48.5) | 4.9 [0.9, 7.6] | 80.1, 77.0, 79.7 |
| Clean | 0.25 s | 12.4 [8.9, 15.1] (-3.7 to 32.2) | 12.4 [10.6, 15.6] (-5.8 to 34.6) | 1.7 [0.2, 2.2] | 75.9, 71.8, 72.4 |

Without a cap the fixes change no bytes. Fix 2 on its own shows nothing in either set. Batches of 4 gain much less.
Full table: `uv run python parts/report.py`. Rules: `parts/RULE.md`.

## 2. At the same measured CPU time
**Pilot only.** One timing run of three is done (`match/match-time1-pilot.jsonl`), so none of this counts yet as "same measured CPU time". The opponent is the best zero-delay baseline that costs at most 3% more CPU time than the batches.

| Clips | Buffer | Saved, VMAF, trellis on both sides | Saved, SSIM | Worst frames, opponent to batches | Saved, VMAF, no trellis in batches |
|---|---|---:|---:|---:|---:|
| AI | none | 18.6 [13.3, 26.4] (5.7 to 37.9) | 27.3 | bitrates differ | 8.5 |
| AI | 1 s | 12.8 [8.7, 17.7] (-4.8 to 27.4) | 26.8 | 85.0 to 85.5 | 3.3 |
| AI | 0.25 s | 10.1 [7.7, 11.7] (-1.9 to 21.0) | 19.2 | 80.6 to 77.5 | 0.0 |
| Clean | none | 11.7 [5.7, 18.8] (2.5 to 21.6) | 16.4 | bitrates differ | 0.0 |
| Clean | 1 s | 11.4 [9.5, 18.7] (-6.0 to 39.8) | 26.9 | 82.6 to 81.1 | -0.3 |
| Clean | 0.25 s | 8.2 [4.8, 13.4] (-7.8 to 24.8) | 19.5 | 78.3 to 74.3 | -3.9 |

**Two choices here were made after seeing results.** The first plan had no `trellis` in the batches, and with a cap it failed. `trellis=1` was then allowed on both sides, after the baselines had been seen but before any batch was run with it. The rule "at most 3% more CPU" replaced "within 3%" after partial results; it can only make the test harder for batching. That is why there is a confirmation run.

An earlier version of this README interpolated CPU time between two presets. That was too kind to batching: `trellis=1` alone gives the baseline about 15% at equal VMAF for about 1.2x CPU, and interpolation hid it. VMAF NEG, which ignores gains from sharpening, shows the same picture (`match/neg_report.py`).

## 3. Confirmation on unused clips
Rules, versions and clips were frozen in `confirm/RULE.md` and committed before any clip was downloaded: 30 more AI clips and 13 new clean sources.

The encodes are done (6,192). The timing that picks the opponent is **not**. Against one fixed opponent, `subme=3:ref=2:trellis=1`, which the pilot picked most often:

| Clips | Buffer | Saved, VMAF | Saved, SSIM | Worst frames, opponent to batches |
|---|---|---:|---:|---:|
| AI | none | 16.2 [11.7, 19.6] | 23.3 | bitrates differ |
| AI | 1 s | 12.8 [10.1, 14.9] | 23.5 | 87.4 to 87.0 |
| AI | 0.25 s | 9.7 [7.2, 12.3] | 18.7 | 83.1 to 80.1 |
| Clean | none | 11.3 [3.0, 16.6] | 15.1 | bitrates differ |
| Clean | 1 s | 2.2 [-2.7, 10.4] | 13.4 | 78.8 to 73.9 |
| Clean | 0.25 s | 6.3 [-1.8, 10.9] | 13.1 | 71.7 to 66.6 |

On clean clips with a cap the interval includes zero, so those savings are not confirmed.

## 4. Do planner faults 1 and 2 cost ordinary x264 users anything?
1,632 encodes with unpatched settings: 11 clips, `medium` and `veryfast`, three buffers, one and four threads.
- Fix 2: nothing. Median change at equal VMAF between -0.2% and 0.2% everywhere.
- Fix 1: nothing on `medium` (0.1%). On `veryfast` with a cap, 1.6% [0.1, 2.5] on the short clips, all 9 clips at or above zero, and worst frames 1.0 VMAF better.
- The rule asked for a gain on both presets and no clip more than 1% worse. Fix 1 fails both: with CRF 23 and a cap one clip got 2.0% worse. **So no upstream patch.** Whether a short lookahead makes fix 1 worth it is a new question for new clips.

No earlier work on either fault turned up in x264's 206 merge requests or 247 months of its mailing list (keyword search, 24 December 2026).

## 5. Against the graphics card's encoder
Not measured. The run was stopped at 1,550 of 3,264 encodes, so there is no result (`nvenc/nvenc-partial.jsonl`, does not count).

## 6. A cheaper first frame for the 0.25 s buffer
Three ideas, one round, then stop (`first/RULE.md`). None passed: the worst frames had to be within 0.5 VMAF of the baseline.
At 0.25 s with `trellis`, the best idea (shorter groups) reached 79.7 against 80.6 on AI clips and stayed about 2 points behind on clean clips. Its CPU time still needs the timing runs.

## Limits
- One encoder, one model's clips, 832x480, one thread. The AI clips were already compressed once with B-frames; a test on uncompressed model output is only planned (`PLAN-model-output.md`).
- Four government clips (NTIA) were compressed frame by frame when recorded, so they are not in the clean number. **Batching did badly on them:** with trellis on both sides, -7% at equal VMAF with a 1 s buffer (pilot timing). They also have fast motion, so compression may not be the reason.
- No frame waits for a later batch, but the delay a viewer sees was not measured. Encoding takes about 9 ms a frame on one busy core, so a batch of 12 is about 0.1 s of work.
- No person has watched the clips side by side. All quality numbers are computed.
- The PC was shared. CPU time still moves a little with load, so versions were timed next to each other in random order.

## Run it
The tables and graphs come from the saved results:
```
uv sync
uv run pytest -q
uv run python parts/report.py      # table 1
uv run python match/report.py      # table 2, needs timing runs 2 to 4
uv run python confirm/report.py    # table 3, needs its three timing runs
uv run python ordinary/report.py   # section 4
uv run python nvenc/report.py      # section 5, needs the full run
uv run python first/report.py      # section 6, needs timing runs 2 to 4
uv run python figures.py
```
To encode again (Linux, gcc, nasm, git, uv), give `setup.sh` the folder with the FFmpeg build below. It builds x264 and puts everything in `work/`.
```
bash setup.sh /path/to/ffmpeg/bin && cd work
bash parts-fetch-ai.sh && bash ordinary-fetch.sh && bash parts-fetch.sh && .venv/bin/python parts-prep.py
.venv/bin/python check.py 60       # encodes 60 saved results again and compares size and VMAF
.venv/bin/python parts-run.py; .venv/bin/python match.py quality; .venv/bin/python match.py time 2   # and 3, 4
cd confirm && bash fetch.sh && ../.venv/bin/python run.py quality && ../.venv/bin/python run.py time 1   # and 2, 3
```
**Versions.** x264 master `0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee`, gcc 13.3.0, NASM 2.16.01. FFmpeg `N-130659-g2e805fa820-20261224` (BtbN static GPL build, `ffmpeg` sha256 `8da002828aa7...`), VMAF model `vmaf_v0.6.1`. Ryzen 9 7900X, WSL2 kernel 6.18.58.1. RTX 4060 Ti, driver 621.47. Python packages are pinned in `uv.lock`.

**Clips.** Sources and terms are in `CLIPS.md`. No clip or frame is in this repo. The AI clips have no stated licence: private testing only.

**Files.** `patches/` the x264 changes, `measure.py` and `tests/` the measuring code, `*/RULE.md` each pass rule, written before its run, `*/*.jsonl` raw results, `early/` the first four tests.
