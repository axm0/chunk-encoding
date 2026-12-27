# Do whole batches help on the graphics card, without a wait at the viewer?
Written and committed on 26 December 2026, after the pilots in `pilot/` and before any clip judged here was downloaded or encoded with these versions. Nothing below changes after this commit; corrections are added at the end with their time.

**Question.** AI video models such as Self Forcing deliver 12 frames at once. NVIDIA's encoder can take a whole batch, look ahead inside it, use B-frames, be flushed, and go on without a key frame. In AV1 a B-frame's anchor is sent as a hidden frame, so an ordinary live decoder should not wait. Is that better than the strongest way to give the same encoder one frame at a time?

## Versions
RTX 4060 Ti, driver 621.47, AV1, preset p7, CBR, 832x480 at 16 fps, no key frame after the first, through the NVENC API (`nvb.c`). Batches are 9 frames, then 12 at a time, with a flush after each.

| Name | Options | Role |
|---|---|---|
| **three** | `tune=hq first=9 n=12 la=11 bf=3 boost=1.1` | judged. `boost` asks for 10% more than the target, because a flushed encoder leaves bits unused |
| **one** | `tune=hq first=9 n=12 la=11 bf=1 dq0=-20` | judged. One B-frame, better first frame |
| three, no lookahead | `tune=hq first=9 n=12 la=0 bf=3` | reported: costs the same as zero delay |

**First opponent: NVENC at zero delay.** Same codec, preset, bitrates and buffers, no B-frames, no lookahead, one frame in and one out. For each clip group and buffer the opponent is the setting that saves most at equal VMAF, picked on the judged clips themselves, which favours it. The list is in `versions.txt`: plain; the first frame better by 12, 20, 30 and 40 steps; spatial AQ at three strengths; temporal AQ; both; two-pass at quarter and at full size; UHQ; two references; long-term references; a repeating QP pattern; and combinations of the best with these.
- Tunes `ll`, `ull` and `hq` give the same bytes at these settings, as do non-reference P-frames, weighted prediction and VBR, so they appear once.
- UHQ refuses to start without B-frames until its temporal filter is off. It then gives the same bytes as preset p6. It is in the list anyway.
- All of them cost less card time than the batches except AQ and two-pass, which cost about the same.

**Second opponent: SVT-AV1 low delay** (v4.3.0-152, `pred-struct=1`, no lookahead, CBR). Same time budget: from presets 6 to 13, each with and without `rtc=1`, every setting whose measured time for 12 frames is at most that of the slower judged version, with up to 8 threads. The one with the best VMAF saving is the opponent. If none fits, the fastest is used and that is said. The best preset regardless of time is reported next to it and not judged.

## Clips
None was used in the pilots.
- **AI, 30 clips:** the 30 of `confirm/ai-names.txt`. They were compressed once with x264 in groups of four frames that start at frame 0, which favours batches. So each clip is used three times, with 1, 2 and 3 frames cut from the start, 69 frames each, and the three savings are averaged. The uncut clips aren't used at all. No stated licence: private testing only.
- **Uncompressed, new, 7 clips:** blue_sky, pedestrian_area, riverbed, rush_hour, station2, sunflower, tractor, from https://media.xiph.org/video/derf/, TU Munich 2001, "Restrictions of use: No restrictions. Copyright: No Copyright". 1080p25 from HDCam tape, which compresses every frame on its own. Frames 0, 2, 4 to 160, so 12.5 frames of real time per second, which is harder than 25. Scaled and cropped to 832x480 as in `confirm/fetch.sh`. 81 frames.
- **Uncompressed, used by the project before, 13 clips:** the clean clips of `confirm/`. Never encoded with NVENC or AV1.
The two uncompressed sets are judged together, 20 sources, and shown apart. A file that can't be read or is too short is dropped and named, not replaced.

Bitrates 400, 700, 1,200 and 2,000 kbit/s, with a 1 s and a 0.25 s buffer. Without a cap (quality 80, 110, 140, 170) only the plain, first-frame and judged versions run, reported and not judged.

## Measures
Bits saved at equal VMAF and at equal SSIM (BD-rate with the sign flipped), median over sources with a 95% interval from resampling sources. VMAF `v0.6.1`. Worst frames: mean VMAF of the worst 5% at the same target bitrate, averaged over bitrates and sources. The buffer check is `buffer_misses` in `measure.py`, which starts 90% full.

## Pass marks
Each judged version gets its own verdict, for each buffer and for AI and uncompressed clips apart. It passes a buffer only if all of these hold in **both** clip groups:
1. *Average.* At least 5% saved at equal VMAF and at equal SSIM against the first opponent, both intervals above zero. On the 7 new clips alone both medians must be above zero.
2. *Worst frames.* Not lower than the first opponent's. Between 0 and 0.25 lower is called "level" and is not a pass.
3. *Honest bits.* Real bitrate at most 1% above the opponent's on average, and frames that miss the buffer at most 0.2 percentage points more than the opponent's.
4. *Second opponent.* Rule 1's average also holds against SVT-AV1 at the same time budget.
5. *Delay.* In a real browser, with frames sent in real time, no frame waits for the next batch, and the median time from the batch's arrival to the picture on screen, encoding included, is at most 40 ms longer than with zero delay. The browser is Chrome, both as an ordinary `<video>` fed with fragments and with its frame decoder (WebCodecs). H.264 batches with B-frames run as a control and must show the two-frame wait; if they don't, the test is broken and doesn't count.

**What counts as failing.** If neither version passes at 1 s, the idea fails and the report says so in its first line. If one passes at 1 s only, the claim is limited to a 1 s buffer. A pass here still doesn't settle the matter for AI video: that needs output that was never compressed.

**Shown as prominently as the median, whatever they are:** worst frames, the 0.25 s buffer, the worst single clip of each group, and the Sintel trailer from the pilot, where version *three* needed 18% more bits.

## Already seen
On 6 other AI clips (cut) and 9 other uncompressed ones, against the best zero-delay setting of the pilot:

| Version, 1 s | AI: VMAF, SSIM, worst frames | Uncompressed: VMAF, SSIM, worst frames |
|---|---|---|
| three | 9.9, 25.4, 0.1 lower | 9.4, 20.6, 0.9 higher |
| one | 7.4, 15.9, 0.6 higher | 7.7, 14.3, 0.9 higher |

At 0.25 s *three* loses on worst frames of AI clips by 3 VMAF and *one* by 0.4. So I expect *one* to pass at 1 s, *three* to be close on worst frames, and both to fail at 0.25 s.
