# How much is saved without the two-frame wait?
Written and committed on 25 December 2026, before the runs described here. This is an extra result, not a confirmation: see "Already seen".

**Question.** Batches of 12 use B-frames in a pyramid. x264 finishes each batch in time, but an ordinary decoder shows the last two frames of a batch only when the next batch arrives. Zero-delay x264 doesn't have that wait. How much of the saving is left if the wait goes away?

**Versions.** `veryfast`, one thread, `trellis=1`, 9 frames and then 12 at a time, the same encoder files as before. All start with `sliced-threads=0:sync-lookahead=0:keyint=infinite:scenecut=0:force-cfr=1`.

| Name | Options added | Build | Expected wait |
|---|---|---|---:|
| with pyramid (as before) | `bframes=3:rc-lookahead=11:mbtree=1:b-adapt=1` | all fixes | 2 frames |
| no pyramid | the same, with `b-pyramid=none` | all fixes | 1 frame |
| no B-frames | `bframes=0:rc-lookahead=11:mbtree=1` | all fixes | 0 frames |
| no B-frames, batching only | the same | only the resume patch | reported, not judged |

**Clips.** The main-test clips (30 AI clips, 13 clean sources, NTIA apart) decide. The unused set of `confirm/` is reported next to them and decides nothing.
No cap (CRF 20 to 35), and 400 to 2,000 kbit/s capped with a 1 s and a 0.25 s buffer.

**Opponent and CPU time.** As in `confirm/RULE.md`: the same eight zero-delay baselines. For each version, clip group and buffer, the opponent is the one with the best VMAF saving among those that cost at most 3% more CPU time in each of three new timing runs. All versions of a clip run one after another in random order, pinned to reserved cores. The opponents' sizes and scores are the saved ones; 80 of 80 saved results came out the same when encoded again.

**Rules**, for each clip group and each buffer on its own:
1. *Wait.* On four clips and three buffers, FFmpeg's decoder is fed one frame at a time. "No B-frames" must have shown 9, 21, 33 and so on frames at the batch ends, "no pyramid" at least 8, 20, 32. All frames must also decode when the stream is cut there. A version that fails this isn't called wait-free or one-frame.
2. *Average.* At least 5% saved (median over sources) at equal VMAF and at equal SSIM, with both 95% intervals above zero.
3. *Worst frames.* With a cap, the worst 5% of frames are at most 0.5 VMAF lower than the opponent's.
4. *What the README leads with.* "No B-frames" becomes the recommended setting if it passes rule 1, and if on AI clips, for all three buffers, it passes rule 2 and keeps at least half of the VMAF saving that the version with pyramid has against its own opponent. The number in the first lines then comes from the main-test clips. If it doesn't, the first lines say how little is left.

Everything is reported whichever way it comes out.

## Already seen when this was written
During a review, these versions were run on the unused clips, with timing on a busy PC without reserved cores:
- "No B-frames", all fixes and batching only: seen on 28 of the 43 clips. Medians at equal VMAF were roughly 5 to 16% on AI clips and 4 to 8% on clean ones. At equal SSIM they were roughly 6 to 13% on AI clips and 4 to 7% on clean ones. With a cap its worst frames were level or better than the opponent's.
- "No B-frames" with `subme=3:ref=2:trellis=1` was seen on the same 28 clips, and on all 43 clips for two cases: 6.0% at 0.25 s on AI clips and 8.5% without a cap on clean ones, at equal VMAF.
- `bframes=1`, another way to a one-frame wait, was seen on the same 28 clips, and is in `first/` on the main clips. It isn't used here.

Nobody had run "no B-frames" on the main-test clips, and nobody had run "no pyramid" anywhere. That is why the main-test clips decide. From what was seen, "no B-frames" will probably pass rule 2 on AI clips and miss 5% at equal SSIM on clean clips.

## Added 26 December 2026, before any of these runs
The review found that `aq-mode=0` (adaptive quantization off) saves the zero-delay baseline about 10% at equal VMAF and costs it about 7% at equal SSIM on the unused AI clips. No earlier test had it. So the same comparison is made a second time with `aq-mode=0` on both sides. It is reported and not judged, and the rules above don't change.
- Batches: with pyramid, no pyramid and no B-frames, all fixes, `trellis=1:aq-mode=0`.
- Opponents: `trellis=1`, `ref=2:trellis=1` and `subme=3:ref=2:trellis=1`, each with `aq-mode=0`, picked by the same 3% limit.

Already seen with AQ off: the version with pyramid, on both clip sets. "No B-frames" with AQ off was encoded on the unused clips, but its results have not been looked at.
