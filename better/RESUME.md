# State on 26 December 2026, 4:40 AM
The PC was closed at 3:06 AM. No clip judged by `RULE.md` has been encoded, so the rule is still unseen. Wait until the main agent says the PC is back.

On the PC, in `~/Development/Projects/oss-work/chunkbetter`: `nvb.new` (built from `nvb.c`), `versions.txt`, `main_run.py`, `judge.py`, `svt.py`, `m2.py`, and the 110 files in `rawt/`. If the folder is gone: `gcc -O2 -w -Iinc nvb.c -o nvb.new -ldl` with nv-codec-headers (f205307) in `inc`, `fetch.sh` for the new clips, `clips/SHA256.txt` to check them, and `../chunk/confirm/raw` for the rest.

Run in this order. `PC` is `python3 /Users/main/Development/Claude-Work/open-source/try/pc.py`, `PY` is `../chunk/.venv/bin/python`. `main_run.py` skips what is already saved.
1. `PC --gpu chunkbetter 'PY main_run.py capped capped.jsonl'` (20,240 encodes, 90 to 120 minutes estimated)
2. `PC --gpu chunkbetter 'PY main_run.py uncapped uncapped.jsonl'` (2,200 encodes)
3. `PC chunkbetter 'PY svt.py speed ai/01,std/park_joy 6,7,8,9,10,11,12,13,6+rtc=1,7+rtc=1,8+rtc=1,9+rtc=1,10+rtc=1,11+rtc=1,12+rtc=1,13+rtc=1 8 3'`, on a quiet PC, and `speed.py` for the two batch versions right after it
4. `PC chunkbetter 'PY main_run.py svt svt.jsonl LIST'`, LIST being the settings of step 3 that fit the time of the slower judged version, written like `8,10+rtc=1`
5. `PC --quick chunkbetter 'PY judge.py capped.jsonl svt.jsonl'`, then the same with `uncapped.jsonl`

`pilot/p4.jsonl` here has 4,320 rows. The PC's copy has 432 more, for the four versions in `pilot/p6.txt`.
