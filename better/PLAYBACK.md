# Browser measurement correction

The previous WebCodecs callback drew every queued frame on the same canvas
in one callback. The saved WebCodecs timestamps describe burst submission.
They cannot establish that individual frames were visible. Treat the old
WebCodecs delay verdict as unverified. The HTML video path is separate.

The revised page submits at most one frame per animation callback and paces
by presentation time at 16 fps. It applies the configured start delay and
waits for the decoder and canvas queues to drain. The clock records canvas
submission. Physical display timing remains unmeasured.

Run `bun test pace.test.js` for deterministic tests, then
`python3 chrome_smoke.py` on macOS with Chrome and FFmpeg with libsvtav1.
This sends 33 synthetic frames in three batches. Repeat the main comparison
and H.264 controls with the original real streams before judging the frozen rule.

## First real-stream replay

On December 26, with the original PC-encoded files and Chrome 159 on the
MacBook, one zero-start-buffer round tested each stream in both players.
The interior 25 batches contain 300 frames per stream and player. Every AV1
stream, including plain, had exactly 25 presentations after the next batch's
scheduled arrival. The absolute zero-late criterion remains unmet.

| Player | AV1 plain median | AV1 one | AV1 three |
|---|---:|---:|---:|
| WebCodecs canvas | 444.8 ms | 434.8 ms | 441.7 ms |
| HTML video | 437.1 ms | 447.9 ms | 428.4 ms |

In a separate diagnostic run the server withheld the next batch for an extra
400 ms at five boundaries. For each AV1 stream, all ten final frames under
test were presented before release in each player. The H.264 stream with
B-frames showed zero of ten before release in either player. Plain H.264
showed all ten. This tests dependence on future input. The player can still
show a frame late on its own. No timing threshold has been changed.

Reproduce with private elementary streams and their matching encoder logs,
using the same input directory in both runs. Run from this folder. The
directory needs to allow temporary MP4 output. Do not redistribute clips.

```sh
uv run --no-project --with av python delay.py "$STREAMS" timed.json 1 wc,mse 0
python3 playback_check.py timed.json
HOLD_NEXT=1 uv run --no-project --with av python delay.py "$STREAMS" held.json 1 wc,mse 0
python3 withheld_check.py held.json
```

The withholding run overlapped a local HTTP experiment. Repeat in isolation
before quoting performance. The values are player callbacks, not measured
monitor scanout. The withholding diagnostic is excluded from the main score.
