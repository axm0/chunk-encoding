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
