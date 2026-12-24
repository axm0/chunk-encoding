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

## Limits
- CPU time was not matched. B-frames and lookahead cost more, so part of the gain may be paid for in CPU.
- The source clips were already compressed with B-frames. Uncompressed output from the model is needed.
- The dataset states no licence: private testing only, do not publish the clips.
- FFmpeg's built-in VMAF was used, not VMAF v1.

## Next pass rule
With real flushing at batch edges and matched CPU time: at least 15% median at 12 frames and 8% at 4 frames, with at most one frame of added delay.
