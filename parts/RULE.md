# Which part saves the bits, at the same CPU time, on clean footage?
Written 2026-12-24, before the runs. Earlier tests on the 30 AI clips had been seen; nothing had been run on the uncompressed clips.

**Versions, on the same clips and bitrates.** Zero-delay baseline; batching only (x264 plus the resume change); batching plus planner fix 1, 2 or 3 alone; batching plus all three. Batches of 4 and 12. No cap (CRF 20 to 35), and 400 to 2,000 kbit/s capped with a 1 s and a 0.25 s buffer. `veryfast`, one thread.
**Clips.** The 30 AI clips, and 21 uncompressed or intra-only ones (`parts/prep.py`) cut to the same shape. The two sets are never averaged together.
**Measures.** Bits saved at equal VMAF, SSIM, PSNR, and at equal VMAF of the worst 5% of frames; bitrate reached; overflows; frames held back; CPU time (user plus system).

**Rules**
1. *Whose gain is it?* A part gets credit if its median saving over clips is at least 1% and the 95% interval (resampling clips) is above zero. Otherwise the README says it adds nothing measurable. The planner fixes must change nothing without a cap.
2. *Matched CPU.* The baseline gets slower options (`subme`, `ref`, `trellis`, `weightp`, `me`, and presets) until its measured CPU time is within 3% of the batched version's, summed over all clips, in three separate timing runs. Several candidates are tried and the one with the best quality is used, so the choice favours the baseline. Batches of 12 pass with a median of at least 5% at equal VMAF and at equal SSIM, interval above zero. The same bar applies to each buffer on its own.
3. *Clean footage.* The idea stands only if rule 2 also passes on the uncompressed clips alone.
4. The worst 5% of frames is reported every time. More than 0.5 VMAF below the baseline counts as a failure on worst frames, even if the average passes.

## Added 2026-12-24, after seeing the baselines on the AI clips
`trellis=1` alone saves the zero-delay baseline about 15% at equal VMAF (4% at equal SSIM) for 1.17x CPU. Interpolating between `veryfast` and `faster` had hidden that. Rule 2 stays and is reported as written.

Batches may use the same option, so a second comparison gives both sides their best: batches of 12 with `trellis=1`, and with `subme=3:trellis=1`, against the best baseline within 3% of the same measured CPU time. No batch had been run with trellis when this was written. Same bar: a median of at least 5% at equal VMAF and at equal SSIM, interval above zero, and the worst 5% of frames at most 0.5 VMAF lower.

**Tightened on partial results.** "Within 3%" could pick a poor baseline that happens to match, such as `ref=3` at 1.25x, while `trellis=1` at 1.12x is both cheaper and much better. So the baseline is now the best candidate that costs *at most* 3% more than the batched version in every timing run. This can only make the test harder for batching. The baseline's own CPU time is printed next to each result.

**Timing runs that count.** Run 1 (24 December 23:46 to 25 December 00:24) finished before the PC was split between projects and is a pilot. A first try at run 2 began at 00:31 and was moved to threads 0-17 at 00:32, so it was stopped and thrown away. Runs 2, 3 and 4 are done after 03:30, one after another, with none of my other jobs running.

**Regrouped 25 December, after seeing results, at the coordinator's request.** Clips cut from one film now count as one source (Big Buck Bunny and Elephants Dream gave three each). The four NTIA sources were compressed frame by frame when they were recorded, so they are out of the main clean number and shown separately. They did worse than the others, so leaving them out raises the clean result. Both numbers are in the README.

**Timing cut down on 25 December at 03:55, before the runs.** The PC had to be free by 06:00, so the three timing runs cover only what the README claims: batches of 12 with and without `trellis`, batching only and all fixes; the three first-frame ideas with `trellis`; and eight baselines, the same list as in `confirm/RULE.md`. The other 12 baselines were timed once, in the pilot, and were never the best at their cost. Batches of 4, `subme=3:trellis=1` batches and the first-frame ideas without `trellis` were timed only in the pilot, so the README makes no matched-CPU claim about them. Runs are pinned to threads 18, 20 and 22, one per core, which were reserved for this. The load is logged.
