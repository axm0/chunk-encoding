# Adaptive quantization off
Found in a review on 25 December 2026, after all planned results were known. It is not a planned test and has no pass rule.

**What it is.** x264 spends extra bits on flat areas by default (`aq-mode=1`), because the eye sees faults there. SSIM rewards that and VMAF hardly does. With `aq-mode=0`, x264 scores better at equal VMAF and worse at equal SSIM. None of the 20 zero-delay candidates of the planned tests had it.

**What was run** (`veryfast`, one thread, same builds, clips, bitrates and buffers as before)
- Unused clips, no cap, 1 s and 0.25 s: zero delay with `trellis=1:aq-mode=0` and `subme=3:ref=2:trellis=1:aq-mode=0`, and batches of 12, all fixes, with `trellis=1:aq-mode=0`.
- Main-test clips, 1 s and 0.25 s: the first and the last of these, for the comparison with the graphics card.
- NVENC on the main-test clips: preset p7, tune `ll`, one and two passes, `-spatial-aq 0`.

**Opponent.** `subme=3:ref=2:trellis=1:aq-mode=0`, the usual opponent of the planned test with AQ off. CPU time with AQ off has not been measured, so this comparison is not matched the way the planned one is. It is planned in `noreorder/RULE.md`.
