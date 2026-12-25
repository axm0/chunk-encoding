# Does it hold on clips that were never used?
Written and committed 25 December 2026, before any of these clips was downloaded. The coordinator of this project asked for it, because two choices in the main test were made after seeing results: letting both sides use `trellis=1` (added after seeing the baselines), and taking the best baseline that costs at most 3% more (tightened after partial results). The numbers from this run are reported whatever they show. Nothing below changes after this commit.

**Clips.** Picked by the rules here, not by looking.
- *Clean, 14 sources, one clip each, all recorded or rendered without compression:* `mobcal`, `parkrun`, `shields`, `stockholm` (SVT 2001, 720p, "no restrictions, no copyright"; start at frame 20 to skip the grey lead-in; every 3rd frame, as before). `crowd_run` (SVT 2004 film scan, for developing and testing standards; every 3rd frame). `tears_of_steel` and `cosmos_laundromat` (Blender Foundation, CC BY; PNG frames from number 5000, every 2nd). All seven UVG sequences offered at 1080p: `beauty`, `bosphorus`, `honeybee`, `jockey`, `readysetgo`, `shakendry`, `yachtride` (CC BY-NC, 120 fps, every 7th frame).
- *AI, 30 clips:* drawn with `random.Random(1).sample` from the 70 clips of `metrics_self_forcing_vbench_videos` that were not used before. No stated licence, private testing only.
- Same shape as before: 832x480, 81 frames, encoded as 16 fps. A clip that turns out unreadable is dropped and named; it isn't replaced.

**Versions.** `veryfast`, one thread, the same encoder files as in the main test.
- Batches of 12: batching only and all fixes, each without extras and with `trellis=1`.
- Baselines, zero delay: plain, `trellis=1`, `ref=2:trellis=1`, `subme=3:trellis=1`, `subme=3:ref=2:trellis=1`, `subme=4:trellis=1`, `subme=3:ref=3:trellis=1`, `subme=4:ref=2:trellis=1`. In the main test the other 12 candidates were never the best at their cost.
- No cap (CRF 20 to 35), and 400 to 2,000 kbit/s capped with a 1 s and a 0.25 s buffer.

**Opponent.** For each clip set and buffer: the baseline with the best VMAF saving among those that cost at most 3% more CPU time (user plus system) than the batched version in each of three separate timing runs on these clips. It is picked on these same clips, which favours the baseline.

**Rules.** Medians are over sources, with a 95% interval from resampling sources, and the range from the worst to the best source. AI and clean clips are never averaged together.
1. *Average.* Batches of 12 with all fixes and `trellis=1` save at least 5% at equal VMAF and at equal SSIM, with both intervals above zero.
2. *Worst frames.* Their worst 5% of frames are at most 0.5 VMAF lower than the opponent's at the same bitrates. Only judged with a cap.
3. *Planner fixes.* Without a cap they change no bytes. With a cap they add something if the median extra saving against batching only (both with `trellis=1`) is at least 1% with the interval above zero.

**What the main test predicts.** Rule 1 passes everywhere. Rule 2 passes only on AI clips with the 1 s buffer, and fails on clean clips with both buffers and on AI clips at 0.25 s. Without `trellis`, batches fail rule 1 with a cap.
The result counts as confirmed only where main and new clips give the same pass or fail.

## What happened to the clips (added after the freeze, before any result)
`shakendry` was dropped: its file has 300 frames and every 7th frame needs 561. That leaves 13 clean sources. Two download scripts were repaired for connections that hang. Nothing else changed.
