**Neither batch version passed at one second or at a quarter second.**

# AV1 on the RTX 4060 Ti

For live playback I'd keep zero-delay NVENC. The biggest apparent win came
with three B-frames on AI clips. At a one-second buffer it saved a median
6.5% at equal VMAF, but the worst 5% of frames lost 0.61 VMAF points.
On uncompressed clips the corresponding saving was 2.2% with a 95%
interval from −2.4% to 6.4%. The worst frames lost 1.60 points.

## Where the averages hide losses

Positive savings mean fewer bits at equal quality. The last two columns
show the worst source at equal VMAF and the change in VMAF for the worst
5% of frames at the same target bitrate. The reference is the strongest
of 20 zero-delay settings per group and buffer. Each AI source gets one
vote after averaging its three offsets.

| Buffer | Sources | B-frames | VMAF saving | SSIM saving | Worst source | Worst frames |
|---|---|---:|---:|---:|---|---:|
| 1 s | 30 AI | 1 | 4.5% | 9.1% | AI 25 −4.7% | −0.02 |
| 1 s | 30 AI | 3 | 6.5% | 15.5% | AI 25 −8.3% | −0.61 |
| 1 s | 20 uncompressed | 1 | 2.3% | 7.4% | Jockey −13.4% | −0.13 |
| 1 s | 20 uncompressed | 3 | 2.2% | 14.5% | Jockey −34.4% | −1.60 |
| 0.25 s | 30 AI | 1 | 4.1% | 8.8% | AI 02 −3.2% | −0.32 |
| 0.25 s | 30 AI | 3 | 3.9% | 11.0% | AI 25 −10.8% | −2.35 |
| 0.25 s | 20 uncompressed | 1 | 0.7% | 6.9% | Jockey −11.4% | −1.41 |
| 0.25 s | 20 uncompressed | 3 | −0.9% | 10.1% | Jockey −29.3% | −3.57 |

The earlier Sintel trailer pilot needed 18% more bits with three B-frames.
Jockey needed 34.4% more in the main run. At 0.25 s on uncompressed
sources, three B-frames used only 87.3% of the requested bits on average
and still missed 4.89% of frame deadlines versus 1.45% for zero delay.
The encoder can underspend overall and still send individual frames too late.

The [original rules](RULE.md) require both quality metrics, no loss on
worst frames and acceptable bitrate, deadlines and playback. A loss of
0.02 counts as level and still misses the quality requirement. The AI clips
had already been compressed. These measurements cannot establish results
for raw output from a video model.

## Software comparison

None of the 16 SVT-AV1 configurations fit the 15.9 ms budget per 12 frames.
The [separate timing run](results/av1/speed.txt) used two clips and three
rounds. One B-frame took 15.9 ms and three took 15.2 ms per batch.
The fastest software setting, preset 13 with RTC, took 50.3 ms. Against
that fallback at 1 s, three B-frames saved 52.8% at equal VMAF on AI
and 48.4% on uncompressed clips. The AI SSIM comparison is unavailable
because offset 3 of source 09 had no shared quality range. No offset
was dropped and no curve was extrapolated.

With no speed limit, preset 6 with RTC ranked highest on AI at both
buffers. It took 221.2 ms per batch. At 1 s the median savings against
it were 14.5% for one B-frame and 15.2% for three at equal VMAF.
At 0.25 s on the 20 uncompressed clips that preset also ranked highest,
with savings of 6.4% and 4.5% respectively. At 1 s the unrestricted
ranking for those 20 clips is unavailable. Presets 6, 7 and 8 without
RTC lacked VMAF overlap with the fastest reference on Mobcal or Shields.

## Playback

In the [Chrome replay](PLAYBACK.md), the median extra time stayed under
40 ms. Each AV1 stream including zero delay showed 25 of 300 frames after
the next scheduled arrival in each player. This misses the absolute target.

## Can we recover the worst frames?

Three exploratory settings used the same 110 inputs and four bitrates.
These measurements came after the main run and cannot change its verdict.
The table gives the change in worst-frame VMAF against zero delay.

| Setting | 1 s AI | 1 s uncompressed | 0.25 s AI | 0.25 s uncompressed |
|---|---:|---:|---:|---:|
| One B-frame, original | −0.02 | −0.13 | −0.32 | −1.41 |
| One, adjusted first frame and 3% higher rate request | +0.05 | −0.02 | −0.61 | −1.51 |
| Same, with adaptive B-frame placement | −0.18 | +0.42 | −0.82 | −0.83 |
| Three B-frames, original | −0.61 | −1.60 | −2.35 | −3.57 |
| Three, extra bits for the first frame | −0.50 | −1.23 | −0.93 | −2.57 |

The adjusted one-frame setting saved 5.2% at equal VMAF on AI at 1 s,
using 108.0% of target versus 108.2% for zero delay. It saved only 2.6%
on uncompressed clips and needed 12.9% more bits on Jockey. At 0.25 s
it missed 3.13% of deadlines on uncompressed clips versus 1.45% for zero
delay. Adaptive placement helped uncompressed clips at 1 s but the median
saving there fell to 1.4%. No single setting resolved both problems.

The adaptive test followed a diagnostic on four difficult inputs selected
after seeing the results. Those 96 diagnostic encodes are excluded from
the tables. The exploratory playback delay and speed are unknown.

[Full capped results](results/av1/capped.txt) include the seven new and
13 previously used sources separately, the no-lookahead control,
confidence intervals and worst sources. See also the
[uncapped results](results/av1/uncapped.txt), [exploratory results](results/av1/explore.txt)
and [reproduction instructions](RESUME.md).
