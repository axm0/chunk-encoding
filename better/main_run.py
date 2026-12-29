"""The real run of RULE.md. main_run.py capped|uncapped|svt|explore FILE.jsonl  - can continue where it stopped."""

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import threading
from pathlib import Path

from audit_run import SVT_PRESETS, audit, grid, options, sources
from m2 import H, W, buffer_misses, quality


def raw_path(clip):
    return f"rawt/{clip}.yuv"


def nvenc(a):
    clip, name, args, buf, r = a
    o = f"tmp/m{os.getpid()}-{threading.get_ident()}.ivf"
    p = subprocess.run(
        [
            "./nvb.new",
            raw_path(clip),
            o,
            *([f"rate={r}", f"buf={buf}"] if buf else ["rc=cq", f"q={r}"]),
            *args.split(),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if p.returncode:
        return {"name": name, "error": p.stderr[-200:]}
    with open(o + ".log") as log:
        sz = [int(line.split()[3]) for line in log if not line.startswith("B")]
    n = os.path.getsize(raw_path(clip)) // (W * H * 3 // 2)
    if len(sz) != n:
        raise ValueError(f"{clip}: expected {n} frame sizes")
    return dict(
        clip=clip,
        name=name,
        args=args,
        buf=buf,
        rate=r,
        n=n,
        bytes=sum(sz),
        late=buffer_misses(sz, r, buf) if buf else 0,
        ms=float(p.stdout.split()[2]),
        **quality(o, raw_path(clip), n),
    )


def software(job):
    import svt

    clip, name, _, buf, rate = job
    preset, _, extra = name.removeprefix("svt p").partition(" ")
    return svt.job((clip, preset, extra, buf, rate), source=raw_path)


def run(kind, output, clips, encode, presets=""):
    expected = grid(kind, clips, presets)
    existing = []
    if output.exists():
        with output.open() as stream:
            existing = list(map(json.loads, stream))
    done = {(r["clip"], r["name"], r["buf"], r["rate"]) for r in existing}
    # A software run can extend a previous run with more presets.
    allowed = grid("svt", clips, SVT_PRESETS) if kind == "svt" else expected
    if not done <= allowed:
        raise ValueError("output contains a different experiment")
    audit(existing, done, clips)
    settings = options()
    pending = sorted(expected - done, key=lambda row: (-row[2], row[1], row[0], row[3]))
    print(len(pending), "to do", flush=True)
    jobs = [(c, n, settings.get(n), b, r) for c, n, b, r in pending]
    failures = 0
    with cf.ThreadPoolExecutor(6) as pool, output.open("a") as stream:
        for key, row in zip(pending, pool.map(encode, jobs), strict=True):
            if "error" in row:
                print("FAILED", key, row["error"], flush=True)
                failures += 1
                continue
            audit([row], {key}, clips, settings)
            stream.write(json.dumps(row) + "\n")
            stream.flush()
    if failures:
        raise SystemExit(f"{failures} encodes failed. Correct the errors and resume.")
    print("RUN_DONE", kind)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["capped", "uncapped", "explore", "svt"])
    parser.add_argument("output", type=Path)
    parser.add_argument("presets", nargs="?", default="")
    args = parser.parse_args()
    os.environ["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib"
    if args.kind == "svt":
        if not set(args.presets.split(",")) <= set(SVT_PRESETS.split(",")):
            parser.error("supply comma-separated SVT presets from RULE.md")
    elif args.presets:
        parser.error("only svt accepts presets")
    run(
        args.kind,
        args.output,
        sources(),
        software if args.kind == "svt" else nvenc,
        args.presets,
    )
