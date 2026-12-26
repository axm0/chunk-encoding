# Details of the planned tests
Everything here has x264's adaptive quantization (AQ) on, its default, on both sides. The README leads with a comparison that has it off, because that makes the zero-delay side stronger at equal VMAF. Why is in `aq/NOTE.md`.

## Setup
x264 `veryfast`, one thread, 832x480, 81 frames at 16 fps, with no bitrate cap or a cap with a 1 s or 0.25 s buffer.
- **Batches:** 9 frames, then 12 at a time, with B-frames and lookahead inside the batch. The encoder is emptied after every batch. Stock x264 refuses frames after that, so a small patch lets it go on.
- **Opponent:** the best of eight zero-delay settings that costs at most 3% more CPU time than the batches in each of three timing runs. Both sides may use `trellis=1`.

"Saved" means fewer bits at equal quality (BD-rate with the sign flipped): the median over sources with its [95% interval]. Clips cut from one film count as one source. "Worst frames" is the mean VMAF of the worst 5% of frames at the same target bitrates.

Each pass rule was written before its run (`*/RULE.md`). A saving passes with a median of at least 5% at equal VMAF and at equal SSIM, and both intervals above zero. Worst frames pass if they are at most 0.5 VMAF lower.

## Results at the same CPU time
Batches of 12 with all fixes. The main test has 30 AI clips and 13 clean sources. The unused set has 30 other AI clips and 13 other clean sources; its rules and versions were committed before any of its clips was downloaded.

| Clips | Buffer | Main test, VMAF | Main test, SSIM | Unused, VMAF | Unused, SSIM | Saving confirmed? |
|---|---|---:|---:|---:|---:|---|
| AI | none | 18.6 [13.3, 26.4] | 27.3 [25.7, 33.3] | 17.3 [14.6, 20.3] | 23.9 [22.6, 28.0] | yes |
| AI | 1 s | 12.8 [8.7, 17.7] | 26.8 [21.2, 30.0] | 12.8 [10.1, 14.9] | 23.5 [21.1, 26.7] | yes |
| AI | 0.25 s | 10.1 [7.7, 11.7] | 19.2 [17.4, 23.2] | 9.7 [7.2, 12.3] | 18.7 [16.4, 21.1] | yes |
| Clean | none | 11.7 [5.7, 18.8] | 16.4 [13.2, 18.5] | 9.8 [2.1, 16.3] | 14.8 [1.9, 23.5] | yes |
| Clean | 1 s | 11.4 [9.5, 18.7] | 26.9 [16.7, 32.1] | 2.2 [-2.7, 10.4] | 13.4 [1.4, 27.8] | **no** |
| Clean | 0.25 s | 9.2 [6.3, 14.5] | 20.1 [15.4, 22.6] | 6.3 [-1.8, 10.9] | 13.1 [3.0, 22.4] | **no** |

![Bits saved on unused clips, AQ on](figures/confirm-saving.png)

Worst frames, opponent to batches:

| Clips | Buffer | Main test | Unused clips | Rule |
|---|---|---:|---:|---|
| AI | 1 s | 84.98 to 85.46 | 87.39 to 86.99 | passes on both |
| AI | 0.25 s | 80.63 to 77.48 | 83.09 to 80.10 | fails on both |
| Clean | 1 s | 82.55 to 81.06 | 78.81 to 73.93 | fails on both |
| Clean | 0.25 s | 78.28 to 74.33 | 71.73 to 66.56 | fails on both |

Without a cap the batched files are smaller at the same setting, so their worst frames can't be compared this way. The main test's rule did not spell out that exception; the rule for the unused clips did.

**Two choices were made after seeing results**, which is why there is an unused set. The first plan had no `trellis` in the batches. It passed only on AI clips without a cap (8.5%); with a cap it reached 3.3, 0.0, -0.3 and -4.4% at equal VMAF. `trellis=1` was then allowed on both sides. The opponent's CPU limit was also tightened from "within 3%" to "at most 3% more".

**How the timing was protected.** Each timed encode was pinned to one of three reserved cores, all versions of a clip ran one after another in random order, and only CPU time was counted, because the rest of the PC was busy. The second thread of each core was mostly idle until the last main run, when one was up to 61% busy. The unused run right after it began with up to 36%. The CPU ratios of the three runs differ by a median of 2.2% (main) and 2.8% (unused), and by 8.6% at most. Leaving out any one run changes no pass or fail. The largest change in the table is clean clips at 0.25 s in the main test, 9.2 to 8.2%.

**The clean result with the NTIA clips.** Four government clips (NTIA) were compressed when they were recorded. They were taken out of the clean group after the results were seen, so here is the main test with them, 17 sources, same opponent. At 1 s it no longer passes.

| Buffer | VMAF, without NTIA | VMAF, with NTIA | SSIM, with NTIA |
|---|---:|---:|---:|
| none | 11.7 [5.7, 18.8] | 11.2 [5.1, 17.1] | 14.3 [13.1, 18.4] |
| 1 s | 11.4 [9.5, 18.7] | 10.9 [-4.0, 16.6] | 20.9 [13.9, 30.2] |
| 0.25 s | 9.2 [6.3, 14.5] | 7.0 [3.9, 14.5] | 19.1 [13.8, 22.3] |

On the NTIA clips alone, batching does badly: -7.1% [-14.3, 13.0] at equal VMAF with a 1 s buffer.

**The project's own condition isn't met with a cap.** Rule 3 in `parts/RULE.md` says that the idea stands only if clean clips pass too. The unused clean clips pass without a cap and fail with one.

## Which part saves the bits?
Against plain zero-delay `veryfast` at equal VMAF. CPU time is not matched in the first two columns. The last two show what the fixes add to batching with `trellis=1`.

| Clips | Buffer | Batching only | Batching and all fixes | Fixes add, main | Fixes add, unused |
|---|---|---:|---:|---:|---:|
| AI | none | 21.9 [18.8, 30.0] | same bytes | 0 | 0 |
| AI | 1 s | 15.7 [12.0, 17.3] | 18.9 [14.9, 21.9] | 4.6 [1.9, 6.9] | 4.1 [2.5, 5.3] |
| AI | 0.25 s | 12.9 [11.2, 15.8] | 14.2 [12.6, 16.1] | 0.6 [0.1, 1.2] | 0.3 [-0.5, 0.9] |
| Clean | none | 12.5 [12.1, 21.2] | same bytes | 0 | 0 |
| Clean | 1 s | 14.5 [6.8, 17.1] | 16.2 [12.6, 20.5] | 5.9 [1.1, 8.8] | 0.6 [-0.0, 3.7] |
| Clean | 0.25 s | 12.4 [8.9, 15.1] | 12.4 [10.6, 15.6] | 0.9 [-0.0, 1.7] | 0.6 [0.0, 1.9] |

The fixes: (1) the plan leaves out the last group of frames; (2) B-frames are priced against the outer frames and not the nearer middle one; (3) the row-by-row control lowers quality too early. Fix 2 alone adds nothing. Fix 1 alone costs 0.7% on AI clips with a 0.25 s buffer.

## Against the graphics card's encoder, AQ on
RTX 4060 Ti, H.264, low-delay modes without B-frames, main test clips, same target bitrates and buffers, 3,264 encodes. The table uses the NVENC mode that is hardest to beat at equal VMAF. No speed is compared.

| Clips | Buffer | NVENC mode | Batches save, VMAF | Batches save, SSIM | Worst frames, NVENC to batches |
|---|---|---|---:|---:|---:|
| AI | 1 s | p7 | 5.5 [0.5, 10.4] | 19.4 [11.2, 21.6] | 86.88 to 85.46 |
| AI | 0.25 s | p7, two passes | 0.5 [-2.4, 4.1] | 12.4 [8.5, 18.2] | 81.66 to 77.48 |
| Clean | 1 s | p7, two passes | 0.1 [-3.3, 11.3] | 14.4 [12.6, 17.3] | 81.09 to 81.06 |
| Clean | 0.25 s | p7, two passes | -6.2 [-9.8, -0.9] | 7.2 [0.1, 11.6] | 79.72 to 74.33 |

The rule asked for at least 5% on both measures and worst frames at most 1 VMAF lower. **It fails in all four rows.** AI clips with a 1 s buffer pass on the average and miss on the worst frames. At equal SSIM, batching is ahead everywhere.

## Two smaller questions
- **Do faults 1 and 2 cost ordinary x264 users anything?** Too little for a patch. In 1,632 encodes with stock settings, fix 2 changed nothing. Fix 1 did nothing on `medium` and saved 1.63% [0.07, 2.50] on `veryfast` with a constant bitrate. The rule asked for a gain on both presets and no clip more than 1% worse; one clip got 2.03% worse.
- **Can a cheaper first frame save the 0.25 s buffer?** Not with the three ideas tried. All miss the worst-frame rule. Shorter groups came closest: 80.55 to 79.65 on AI clips and 78.03 to 76.71 on clean clips.

## Encode again
To encode again (Linux, gcc, nasm, git, uv), give `setup.sh` the folder with the FFmpeg build below. It builds x264 and puts everything in `work/`.
```
bash setup.sh /path/to/ffmpeg/bin && cd work
bash parts-fetch-ai.sh && bash ordinary-fetch.sh && bash parts-fetch.sh && .venv/bin/python parts-prep.py
.venv/bin/python check.py 60       # encodes 60 saved results again and compares size and VMAF
.venv/bin/python parts-run.py && .venv/bin/python match.py quality && .venv/bin/python match.py time 2   # and 3, 4
cp ../aq/run.py aq-run.py && cp ../aq/run.py confirm/aq-run.py
.venv/bin/python first-run.py && .venv/bin/python nvenc-run.py    # nvenc-run.py needs an NVIDIA card
cd confirm && bash fetch.sh && ../.venv/bin/python run.py quality && ../.venv/bin/python run.py time 1   # and 2, 3
```
AQ off: `.venv/bin/python aq-run.py x264` and `aq-run.py nvenc` in `work/`, and `../.venv/bin/python aq-run.py x264` in `work/confirm/`.

The other reports: `match/report.py` (main test), `parts/report.py`, `nvenc/report.py`, `ordinary/report.py`, `first/report.py`, and `match/neg_report.py` (the main test with VMAF NEG, which ignores sharpening).

## Versions
x264 master `0480cb05fa188d37ae87e8f4fd8f1aea3711f7ee`, gcc 13.3.0, NASM 2.16.01. FFmpeg `N-130659-g2e805fa820-20261224` (BtbN static GPL build, `ffmpeg` sha256 `8da002828aa7...`), VMAF model `vmaf_v0.6.1`. Ryzen 9 7900X, WSL2 kernel 6.18.58.1. RTX 4060 Ti, driver 621.47. Python packages are pinned in `uv.lock`.

`match/match-time1-pilot.jsonl` is a trial run that supports one choice only: 12 of the first 20 baselines were never the best at their cost, so they were not timed again. `early/` holds the first four tests.
