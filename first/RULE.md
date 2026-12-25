# A cheaper first frame for small buffers
Written 2026-12-24, before any run of these ideas. With a 0.25 s buffer the first frame of a batch of 12 takes about three frames' worth of bits, and the buffer holds four.

Three ideas, each on the build with all planner fixes, no more after these:
1. **First frame as P.** The batch's first frame is coded first and predicts from the frame just before it, instead of one three or four frames away.
2. **Weaker MB-tree** (`qcomp=0.8`), so frames that others refer to get less extra quality.
3. **Shorter groups** (`bframes=1`), so the buffer swings less.

Pass: against the baseline with the same measured CPU time (within 3%, three timing runs) at 0.25 s, the worst 5% of frames are at most 0.5 VMAF lower on average, and the median saving is still at least 5% at equal VMAF and equal SSIM with the 95% interval above zero. It must hold on the AI clips and on the clean clips.

**Added after the first run.** None of the three passed without `trellis`. The matched-CPU test had by then shown that batches should use `trellis=1` too, so the same three ideas are run once more on top of it, with the same rule. No new ideas.
