# chunk-encoding

Can a live encoder save bits by looking ahead inside each batch of frames an AI video model produces?

## First test, 2026-12-24: upper bound
30 clips, 832x480, 81 frames, from `krishagarwal/self_forcing_metric_videos` (seed 0). x264 `veryfast`, one thread, four quality levels.
Baseline is the zero-delay setup without sliced threads. Rolling lookahead sees more future than a batch allows, so these are ceilings.

| Lookahead | Median saving, VMAF | Middle half | Worst clip | Median saving, SSIM |
|---|---:|---:|---:|---:|
| 3 frames | 13.3% | 9.4 to 21.9% | 5.6% | 18.9% |
| 11 frames | 24.2% | 17.8 to 34.4% | 9.5% | 30.8% |

Stop rule, set before the test: under 10% median at 11 frames. Not met, so the idea continues.

## Second test, 2026-12-24: whole batches
Same clips and settings. The encoder may look ahead only inside a batch and must output every frame before the next batch arrives. Batches follow the model: 9 frames then 12 each, or 1 then 4 each.
Stock x264 stops accepting frames once drained, so this uses `x264-resume-after-drain.patch` (x264 0480cb0, lookahead thread off).

| Setup | CPU time | Median saving, VMAF | Middle half | Worst clip | Median saving, SSIM |
|---|---:|---:|---:|---:|---:|
| Baseline, `veryfast`, zero delay | 1.00x | 0% | | | 0% |
| `faster`, zero delay | 1.64x | 16.6% | 15.4 to 17.7% | 7.0% | 8.8% |
| Batches of 4 | 1.01x | 12.5% | 8.1 to 18.3% | 4.3% | 15.0% |
| Batches of 12 | 1.09x | 21.7% | 15.3 to 32.1% | 9.5% | 28.8% |

At equal CPU time the VMAF savings are about 12% and 19%. That is an estimate, interpolated between the two baseline presets.
No frame was held back after its batch ended. Encoding took about 3 ms a frame, so a batch of 12 needs about 36 ms, less than one frame at 16 fps.
Pass rule, set before the test: at least 15% at 12 frames and 8% at 4 frames with matched CPU time, and at most one frame of added delay. Met.

## Third test, 2026-12-24: bitrate cap
Same batches with a target bitrate of 400 to 2000 kbit/s, a matching cap, and a small buffer. The baseline has the same cap.

| Buffer | Batch | Median saving, VMAF | Middle half | Worst clip | Median saving, SSIM | Worst 5% of frames, VMAF (baseline) |
|---|---|---:|---:|---:|---:|---:|
| 1 s | 4 | 5.9% | 3.8 to 7.8% | -2.3% | 12.7% | 83.3 (84.7) |
| 1 s | 12 | 15.6% | 10.9 to 19.3% | 2.3% | 28.2% | 82.8 (84.7) |
| 0.25 s | 4 | 2.1% | -0.8 to 4.7% | -3.0% | 7.7% | 76.9 (81.2) |
| 0.25 s | 12 | 13.4% | 10.0 to 18.2% | 5.6% | 22.7% | 76.0 (81.2) |

A cap removes most of the gain for batches of 4 and about a third for batches of 12. The worst frames also look worse than the baseline's. With the 0.25 s buffer, batches of 12 used only 81% of the target bitrate, so rate control is leaving bits unused; fix that before trusting the worst-frame numbers.

## Limits
- The source clips were already compressed with B-frames. Uncompressed output from the model is needed.
- The dataset states no licence: private testing only, do not publish the clips.
- FFmpeg's built-in VMAF was used, not VMAF v1.
- One pair of buffer sizes was tried for the bitrate cap, and CPU time was not matched there.

## Next
1. Make rate control plan a whole batch at a time, so it uses the full bitrate and protects the worst frames.
2. Repeat on uncompressed model output.
3. Compare with a hardware encoder's own low-delay mode.

## Files
`bd.py` first test, `cpu.py` CPU time against slower presets, `flush.py` and `enc.c` batch test, `cap.py` bitrate cap, `res-*.json` raw results.
