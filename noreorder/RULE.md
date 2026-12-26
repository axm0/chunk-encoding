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

## Added 26 December 2026, 1:05 AM, before any run on shifted clips and before the planned runs
**Why.** The AI clips had been compressed with x264 before I got them, reportedly as IBBBP from the first frame: every fourth frame is a P-frame. My batches (9 frames, then 12, `bframes=3`) end on exactly those frames, so B-frames can land on frames that were B-frames before. A live encoder working on raw model output has no such help. Whoever finds a saving on these clips has to show that it survives when the two patterns don't line up.

The planned run above stays as written. The same comparison is then repeated with 0, 1, 2 and 3 frames cut from the start of each clip.

- **Length.** Every version of a clip has 69 frames, also with 0 cut: one batch of 9 and five of 12. So the cut is the only difference.
- **Main-test AI clips (30).** All versions and opponents above, with AQ on and off, no cap, 1 s and 0.25 s.
- **Unused clips (30 AI, 13 clean).** The README leads with these now: batches with pyramid against the three opponents, all with AQ off, no cap, 1 s and 0.25 s.
- **Main-test clean clips (13 sources, without NTIA).** The six AQ-off versions. Clean clips were never compressed, so they show how much cutting changes by itself.
- **Opponents.** The 3% CPU limit is judged with the planned timing runs, because cutting frames doesn't change the settings. For every cut, and for the average, the opponent is the allowed one with the best VMAF saving in that row. An opponent that the timing runs allow in no case may be left out.
- **Numbers.** Medians over sources with 95% intervals: one row for each cut, and one for the *shifted average*, which is each clip's mean over cuts 1, 2 and 3, each compared with the opponent on the same cut.

**What follows from it, decided now**
1. If the shifted average saves less than cut 0 at equal VMAF, without a cap or with the 1 s buffer, the README leads with the shifted average, for all its leading numbers. Otherwise it keeps the uncut numbers and shows the shifted ones beside them.
2. If it saves less than three quarters of what cut 0 saves in one of those cases, the first lines say that a part of the saving came from the earlier compression, and how much.
3. "No B-frames" becomes the recommended setting only if it also passes rule 4 on the shifted average of the main-test AI clips.

**Already seen.** Another test on main-test AI clips 01, 06, 11, 16, 21 and 26, with 69 frames, AQ off on both sides and `subme=3:ref=2:trellis=1` as the opponent, gave these median savings at equal VMAF for batches with pyramid. They are why this part exists, so I expect a smaller saving with a cap.

| Frames cut | 1 s buffer | No cap |
|---:|---:|---:|
| 0 | 16.0% | 19.2% |
| 1 | 8.7% | 19.3% |
| 2 | 12.0% | 18.3% |
| 3 | 6.6% | 17.3% |

The same test also covered three clean clips (Johnny, park_joy, in_to_tree) with 0 and 2 frames cut. I have not seen those results.

### Added 26 December 2026, 1:10 AM, still before any run on shifted clips
I have now read the frame types in the files of those six clips. All start with I and mostly repeat BBBP, but an encoder that adapts also puts in shorter groups, and after one the pattern moves. The last frames of my six batches (0 frames cut) fall on earlier P-frames in all six batches for clips 01, 06, 11 and 26, but only in one of six for 16 and 21. For those two, cutting one frame is what lines the patterns up (five and six of six). So "0 cut" isn't fully lined up and "1 cut" isn't fully out of line. "Every fourth frame is a P-frame" above is too simple.

The runs and the three decisions stay as written. One more table is added, which decides nothing: the saving by how many of the six batch ends fall on an earlier P-frame, over all clips and cuts. Frame types come from the files where I have them and from the pixels for the rest (P-frames come out sharper; on the six clips this finds 126 of 129 I- and P-frames, with 2 wrong).
