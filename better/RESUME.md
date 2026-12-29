# Reproduce the AV1 follow-up

Start in `better/` with the project environment. The saved observations
contain measurements only. The manifest records file sizes and source IDs.
It verifies the expected grid and frame counts, but cannot prove input
identity. The [report](AV1.md) explains the verdict.

## Replay the analysis

```sh
set -eu
r=results/av1
python judge.py "$r/capped.jsonl.gz" "$r/svt.jsonl.gz"
python judge.py "$r/uncapped.jsonl.gz"
python judge.py "$r/capped.jsonl.gz" "$r/explore.jsonl.gz"
python playback_check.py "$r/timed.json"
python withheld_check.py "$r/held.json"
```

Each scoring command validates the full grid against the saved manifest first.
The capped ranking compares zero-delay versions to plain and software
presets to the fastest preset. The fastest fallback is specific to the
recorded timing run. A different machine needs its own selection per
[RULE.md](RULE.md). The uncapped run uses quality targets, so its
worst-frame numbers compare equal settings rather than equal bitrates.

## Encode from scratch

Use Linux with NVENC, FFmpeg with libsvtav1 and libvmaf, and ffprobe.
The recorded run used WSL. Prepare 110 raw files under `rawt/` according
to RULE.md. See `fetch.sh` for the seven new sources. The two 81-frame
timing inputs go under `raw/`. AI clips are private. Use fresh output paths
after any change to the clips, encoder, driver or settings. The runner
resumes by name, buffer and rate. Audit every output before scoring.

```sh
mkdir -p tmp
gcc -O2 -Iinc nvb.c -o nvb.new -ldl  # nv-codec-headers f205307 in inc
python main_run.py capped capped.jsonl
python main_run.py uncapped uncapped.jsonl
# On an idle machine
presets=$(python -c 'from audit_run import SVT_PRESETS; print(SVT_PRESETS)')
python svt.py speed ai/01,std/park_joy "$presets" 8 3
grep -E '^b (one|three) [|]' versions.txt | python speed.py 3 ai/01,std/park_joy
python main_run.py svt svt.jsonl "$presets"
python main_run.py explore explore.jsonl
```

The software quality runs use one logical processor per encode. The
separate timing run allows eight. The exploratory and software quality
jobs overlapped, so ignore their elapsed times. Only the isolated speed
run is used to compare throughput. See [PLAYBACK.md](PLAYBACK.md) for
browser commands.
