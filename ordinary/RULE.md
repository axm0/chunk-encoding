# Do planner faults 1 and 2 cost ordinary x264 users anything?
Written 2026-12-24, before the runs below. An unfinished earlier try (2,736 short encodes and 432 long ones, SSIM and PSNR only) had been seen: it hinted at a change of about 0.5% in bitrate and 0.02 dB. It isn't counted here.

**Builds.** x264 master 0480cb0: untouched, fix A (plan includes the last group of frames), fix B (B-frames priced against the nearest references), both.
**Clips.** 9 of 300 frames and 2 of 2,000 frames with real cuts, from media.xiph.org: FourPeople, KristenAndSara, vidyo1, vidyo4 (public domain); in_to_tree, park_joy, old_town_cross, ducks_take_off (SVT, for testing); Sintel trailer, Big Buck Bunny, Elephants Dream (CC BY). All 720p except Sintel, 480p.
**Settings.** Presets medium and veryfast, x264 defaults otherwise. Target bitrate = cap, four bitrates a clip, buffer of 0.5, 1 and 2 s, plus CRF 23 with a cap and a 2 s buffer. One thread, then the 1 s buffer again with four threads. Long clips: 1 and 2 s buffers.
**Measures.** Bitrate reached against target, VMAF, SSIM, PSNR, mean VMAF of the worst 5% of frames, the single worst frame, buffer overflows, CPU time (user plus system).

**Pass, for a build, needs all of:**
1. A real gain, in both presets: median over clips of at least 1% fewer bits at equal VMAF, with SSIM and PSNR also positive and the 95% interval over clips above zero; or the average miss from the target bitrate smaller by at least 1 percentage point.
2. No losses: no new buffer overflows, no clip worse by more than 1% at equal VMAF, worst 5% of frames not lower by more than 0.1 VMAF on average, no more than 1% extra CPU time.
3. It repeats with four threads and on the long clips.

Anything less: no upstream patch.

Changed before any run: the Big Buck Bunny download, cut at 750 MB, held 1,478 frames instead of 2,000, so that clip is shorter.

**CPU times.** Stock and B ran before 00:32 on 25 December, A and both after it on fewer threads. So the CPU seconds in `res.jsonl` must not be compared between builds. If a build passes on quality, its CPU time gets its own paired test.
