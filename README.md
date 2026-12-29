# chunk-encoding

Some video generators deliver 12 frames at once. Can a live encoder use
those frames to compress video more efficiently without making the viewer
wait? I patched x264 to look ahead within each batch and compared it with
encoding one frame at a time.

**The patch saved bits, but playback exposed a delay.** On 30 held-out AI
clips, it used 11.4% fewer bits at equal VMAF without a bitrate cap. The
decoder held the last two frames until the next batch arrived. At 16 fps
that adds 125 ms when generation runs at playback speed.

## Reproduce the results

The saved measurements are included. No video downloads or GPU are needed
to check the tables and the original pass criteria.

```sh
uv sync --locked
uv run pytest -q
uv run python aq/report.py
uv run python rules.py
```

## Compression versus playback

These results compare x264 with adaptive quantization (AQ) off on both
sides. Savings are median percentages at equal quality, with 95% intervals.
The last column shows mean VMAF for the worst 5% of frames before and after
the patch at matched target bitrates.

| Clips | Buffer | AQ | Saved, equal VMAF | Saved, equal SSIM | Worst frames |
|---|---|---|---:|---:|---:|
| AI | none | off | 11.4 [8.4, 14.2] | 19.7 [16.9, 23.7] | not comparable |
| AI | 1 s | off | 8.7 [6.5, 13.4] | 21.1 [17.5, 25.0] | 89.13 to 88.33 |
| AI | 0.25 s | off | 6.8 [5.4, 9.4] | 16.8 [13.6, 18.7] | 84.56 to 81.76 |

- With a one-second buffer the worst frames lost 0.8 VMAF, exceeding the
  planned limit of 0.5. The shorter buffer made that tradeoff worse.
- This comparison was added after the original experiment. The planned
  runs used AQ on both sides. Turning it off improved the baseline, so the
  [full table](REPORT.md#the-numbers) includes both settings.
- The AI clips had already been compressed. On clean footage with AQ off,
  the intervals included zero. The savings may depend on the source.

## Why the decoder waits

B-frames can arrive out of display order. The encoder finished on time,
but the decoder needed more input before releasing the last frames.
[Frame-by-frame measurements](REPORT.md#where-the-wait-comes-from) trace
the delay through x264 and FFmpeg. The [browser test](better/PLAYBACK.md)
separates that dependency from the player's own scheduling.

On the tested NVIDIA hardware, the built-in encoder delivered similar
quality per bit without the extra wait. I'd use that for live playback
where it's available. In a [separate AV1 test](better/AV1.md), batching
hurt the worst frames even when it saved bits on average.

## Explore the experiment

- [Full report](REPORT.md) covers the GPU comparison, limitations and commands.
- [Encoder patches](patches/) · [Build and timing details](DETAILS.md) · [Clip sources](CLIPS.md)
- [Measurement audit](better/audit_run.py) checks run completeness before scoring.
