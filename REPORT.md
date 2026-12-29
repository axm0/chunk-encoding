# chunk-encoding

AI video models such as Self Forcing make 12 frames at a time. All 12 exist before the encoder starts, so a live H.264 encoder can look ahead inside each batch. I patched x264 to do that and compared it with x264 settings that take one frame at a time and never wait.

On 30 AI clips that the planned tests had not used:

- **Bits:** 11.4% fewer at equal VMAF without a bitrate cap, and 8.7% with a 1 s buffer. At equal SSIM it is 19.7 and 21.1%. Both sides have adaptive quantization (AQ) off here. Part of the saving with a cap may come from how the clips were compressed before I got them. The test for that is written down but hasn't run yet (`noreorder/RULE.md`, last parts).
- **Wait:** the last two frames of each batch reach the screen late. The encoder finishes every batch in time, but an ordinary decoder shows those two only when the next batch arrives. That is 0.125 s at 16 fps if frames are made exactly as fast as they are played. The one-frame-at-a-time settings don't have this wait.
- **Worst frames:** with a 1 s buffer the worst 5% of frames are 0.8 VMAF lower. My planned limit was 0.5, so with AQ off this case doesn't pass that rule either. It did with AQ on, at 0.4 lower. With a 0.25 s buffer they are 2.8 lower, for a 6.8% saving, and that fails with AQ on too.
- **Graphics card:** NVIDIA's own encoder is about level at equal VMAF and has no such wait. On a machine with an NVIDIA card this isn't worth using.

**These are not the numbers I planned to report.** My planned test had AQ on everywhere, because that is x264's default, and it showed 17.3 and 12.8% at equal VMAF. A review after the results found that turning AQ off makes the one-frame-at-a-time side about 10% better at equal VMAF, and I had not tried that. Against this stronger opponent, my batches as planned save almost nothing at equal VMAF: 3.3 and 0.9%. The fair comparison gives both sides the same choice, and that is what the list shows. It is an extra test made after the fact, and its CPU time hasn't been measured yet.

![Bits saved on unused clips, with AQ off and on](figures/aq-saving.png)

## The numbers
x264 `veryfast`, one thread, 832x480, clips of 81 frames. "Saved" is the median over sources with its 95% interval (BD-rate with the sign flipped). "Clean" clips are footage that was never compressed: 13 sources. "Worst frames" is the mean VMAF of the worst 5%, opponent to batches, at the same target bitrates.

| Clips | Buffer | AQ | Saved, equal VMAF | Saved, equal SSIM | Worst frames |
|---|---|---|---:|---:|---:|
| AI | none | off | 11.4 [8.4, 14.2] | 19.7 [16.9, 23.7] | not comparable |
| AI | none | on | 17.3 [14.6, 20.3] | 23.9 [22.6, 28.0] | not comparable |
| AI | 1 s | off | 8.7 [6.5, 13.4] | 21.1 [17.5, 25.0] | 89.13 to 88.33 |
| AI | 1 s | on | 12.8 [10.1, 14.9] | 23.5 [21.1, 26.7] | 87.39 to 86.99 |
| AI | 0.25 s | off | 6.8 [5.4, 9.4] | 16.8 [13.6, 18.7] | 84.56 to 81.76 |
| AI | 0.25 s | on | 9.7 [7.2, 12.3] | 18.7 [16.4, 21.1] | 83.09 to 80.10 |
| Clean | none | off | 6.6 [-2.7, 20.8] | 13.8 [1.3, 29.4] | not comparable |
| Clean | none | on | 9.8 [2.1, 16.3] | 14.8 [1.9, 23.5] | not comparable |
| Clean | 1 s | off | 0.1 [-5.1, 6.7] | 14.0 [-0.5, 28.7] | 80.09 to 75.97 |
| Clean | 1 s | on | 2.2 [-2.7, 10.4] | 13.4 [1.4, 27.8] | 78.81 to 73.93 |
| Clean | 0.25 s | off | 6.2 [-4.0, 8.9] | 10.0 [0.1, 24.0] | 73.49 to 68.02 |
| Clean | 0.25 s | on | 6.3 [-1.8, 10.9] | 13.1 [3.0, 22.4] | 71.73 to 66.56 |

- **On clean clips the saving at equal VMAF isn't shown.** With AQ off, every interval includes zero. With AQ on, only the case without a cap passes. My own rule said that the idea stands only if clean clips pass too, so with a cap that condition isn't met.
- **Why VMAF and SSIM disagree about AQ.** AQ spends bits on flat areas. SSIM rewards that and VMAF hardly does. Nobody has compared the clips by eye.
- **CPU time.** With AQ on, the opponent is the best of eight settings that cost at most 3% more measured CPU time than the batches. With AQ off it is the most common winner of that test, `subme=3:ref=2:trellis=1`.
- Without a cap the batched files are smaller at the same setting, so their worst frames can't be compared this way.

## Where the wait comes from
Batches use B-frames, which are sent out of display order. The stream tells the decoder to keep up to two frames back until it is sure that nothing earlier is coming. I logged every x264 call and fed the streams to FFmpeg's decoder one frame at a time, on four clips and three buffer settings. All 12 streams of each kind gave the same counts:

| After batches 1, 2 and 3 | One frame at a time | Batches of 12 |
|---|---:|---:|
| Frames that x264 has returned | 9, 21, 33 | 9, 21, 33 |
| Frames that decode if the stream is cut there | 9, 21, 33 | 9, 21, 33 |
| Frames shown while the stream goes on | 9, 21, 33 | **7, 19, 31** |

A player that is told where a batch ends could show all 12 at once, but I haven't built one. The first frame of a batch also comes out later, 63 ms after the batch arrives against 8 ms on a busy PC, because x264 looks at all 12 first.

## Against the graphics card
RTX 4060 Ti, H.264, low-delay modes without B-frames, main-test clips. Each row uses the NVENC mode that is hardest to beat. Speed isn't compared.

| Clips | Buffer | AQ on both sides, VMAF | AQ off on both sides, VMAF | AQ off, SSIM | AQ off, worst frames |
|---|---|---:|---:|---:|---:|
| AI | 1 s | 5.5 [0.5, 10.4] | 6.9 [3.1, 13.2] | 16.1 [11.5, 18.7] | 87.95 to 86.70 |
| AI | 0.25 s | 0.5 [-2.4, 4.1] | 1.9 [-2.2, 4.0] | 8.2 [5.8, 15.7] | 82.77 to 78.87 |
| Clean | 1 s | 0.1 [-3.3, 11.3] | 5.2 [-0.0, 6.8] | 8.5 [7.1, 11.3] | 84.61 to 82.41 |
| Clean | 0.25 s | -6.2 [-9.8, -0.9] | -8.1 [-14.1, 1.4] | -0.1 [-3.1, 7.8] | 80.85 to 75.42 |

My rule asked for 5% on both measures and worst frames at most 1 VMAF lower. No row passes, with AQ on or off.

## Limits
- The AI clips come from one model and were already compressed once with B-frames. Uncompressed model output is the real test (`PLAN-model-output.md`).
- Delay was measured in decoders, not in a player or over a network. Batches without B-frames would not have the wait. That test hasn't run yet. Its rules are in `noreorder/RULE.md`.
- Everything is 5 seconds long, one resolution, one preset, one thread.

## Run it
The tables and graphs come from saved results and take seconds:
```
uv sync
uv run pytest -q
uv run python aq/report.py         # the tables above
uv run python rules.py             # every planned rule, pass or fail
uv run python confirm/report.py    # planned test, unused clips
uv run python figures.py
```
To encode again (Linux, gcc, nasm, git, uv), `setup.sh` needs a folder with an FFmpeg build. `DETAILS.md` has the commands and versions, the planned tests in full, how the timing was protected, which part of the patch saves the bits, and two smaller questions. Clip sources and terms are in `CLIPS.md`. No clip or frame is in this repo.

## Checking browser playback

The [browser diagnostic](better/PLAYBACK.md) separates dependence on the next
batch from time spent waiting in the player. The WebCodecs harness now draws
one frame per animation callback. Earlier burst measurements cannot establish
per-frame playback timing. The [AV1 follow-up](better/AV1.md) missed the absolute
timing target and lost quality on the worst frames. Run the [measurement audit](better/audit_run.py) before scoring
a GPU run to catch missing clips, duplicated rows and invalid measurements.
