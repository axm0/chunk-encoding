# Is a graphics card's encoder already better?
Written before the full run. Before this I had only encoded one clip at one setting, to check that the command works.

**Question.** The people who would want this probably run the video model on an NVIDIA card, which has its own H.264 encoder. If that encoder is better in its low-delay modes, the software idea is not worth using there.

**Test.** RTX 4060 Ti, driver 621.47. The same 51 clips, bitrates and buffers (1 s and 0.25 s). Eight modes: tune `ull` or `ll`, preset p4 or p7, one or two passes. No B-frames, no lookahead, spatial AQ on, CBR. That is 51 x 8 x 2 x 4 = 3,264 encodes. Each one locks the card for well under a second. No speed is reported, because the card is shared.

**Rule.** For each clip set and buffer, take the NVENC mode that is best at equal VMAF.
- The idea is worth using next to NVENC if batches of 12 with all fixes and `trellis=1` save at least 5% (median) against it at equal VMAF and also at equal SSIM, and the worst 5% of frames are not more than 1 VMAF point lower.
- If NVENC is level or better at equal VMAF, the README says so in its first lines.
- The bitrate each encoder really used is printed, and so is any frame that misses its buffer.

**Known limits.** One card generation. CPU time against card time is not a fair trade, so none is claimed. NVENC gets one frame at a time, so its delay is the zero-delay kind.
