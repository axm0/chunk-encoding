"""Run before judge.py. Verify the full grid even when the encoder printed RUN_DONE.
Usage: python audit_run.py capped capped.jsonl [--manifest clips.txt]
       python audit_run.py svt svt.jsonl --settings 8,10+rtc=1
The optional manifest contains lines like 'k1/01.yuv 41333760' (path and bytes).
"""

import argparse
import gzip
import json
import math
from itertools import product
from pathlib import Path


def sources(manifest=None):
    if manifest:
        entries = [
            line.split()
            for line in Path(manifest).read_text().splitlines()
            if line.strip()
        ]
    else:
        entries = [
            (str(p.relative_to("rawt")), p.stat().st_size)
            for p in Path("rawt").glob("*/*.yuv")
        ]
    clips = {path.removesuffix(".yuv"): int(size) for path, size in entries}
    ai = {f"k{k}/{i:02d}" for k in (1, 2, 3) for i in range(1, 31)}
    tum = {
        "tum/" + s
        for s in [
            "blue_sky",
            "pedestrian_area",
            "riverbed",
            "rush_hour",
            "station2",
            "sunflower",
            "tractor",
        ]
    }
    clean = {c for c in clips if c.startswith("clean/")}
    if len(entries) != 110 or len(clean) != 13 or clips.keys() != ai | tum | clean:
        raise ValueError(
            "expected 30 AI sources at three offsets, 7 new and 13 clean clips"
        )
    frames = {c: 69 if c in ai else 81 for c in clips}
    for c, n in frames.items():
        if clips[c] != n * 832 * 480 * 3 // 2:
            raise ValueError(f"wrong size for {c}")
    return frames


SVT_PRESETS = ",".join(
    f"{p}{suffix}" for suffix in ("", "+rtc=1") for p in range(6, 14)
)


def grid(kind, clips, settings=""):
    versions = Path(__file__).with_name("versions.txt").read_text().splitlines()
    names = [v.split("|")[0].strip() for v in versions]
    if len(names) != 23 or len(set(names)) != 23:
        raise ValueError("check versions.txt")
    if kind == "explore":
        names = [
            v.split("|")[0].strip()
            for v in Path(__file__).with_name("explore.txt").read_text().splitlines()
        ]
    if kind == "uncapped":
        names = ["z plain", "z first-20", "z first-40", "b three", "b one"]
        return set(product(clips, names, [0], [80, 110, 140, 170]))
    if kind == "svt":
        if not settings:
            raise ValueError("supply the time-matched SVT settings")
        names = ["svt p" + s.replace("+", " ", 1) for s in settings.split(",")]
    return set(product(clips, names, [1, 0.25], [400, 700, 1200, 2000]))


def options():
    return dict(
        line.strip().split(" | ")
        for file in ("versions.txt", "explore.txt")
        for line in Path(__file__).with_name(file).read_text().splitlines()
    )


def audit(rows, expected, clips, settings=None):
    if settings is None:
        settings = options()
    missing = expected.copy()
    for i, r in enumerate(rows, 1):
        key = r["clip"], r["name"], r["buf"], r["rate"]
        if key not in missing:
            raise ValueError(f"row {i} duplicate or unexpected {key}")
        missing.remove(key)
        if r["name"] in settings and r.get("args") != settings[r["name"]]:
            raise ValueError(f"row {i} encoder options differ for {key}")
        if (
            r["n"] != clips[r["clip"]]
            or type(r["late"]) is not int
            or not 0 <= r["late"] <= r["n"]
            or (r["name"].startswith("svt ") and r.get("tus") != r["n"])
            or type(r["bytes"]) is not int
            or r["bytes"] <= 0
            or any(not math.isfinite(r[q]) for q in ("vmaf", "ssim", "worst5"))
        ):
            raise ValueError(f"row {i} invalid measurement {key}")
    if missing:
        raise ValueError(f"{len(missing)} missing, including {min(missing)}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["capped", "uncapped", "svt", "explore"])
    p.add_argument("file")
    p.add_argument("--settings", default="")
    p.add_argument("--manifest")
    args = p.parse_args()
    clips = sources(args.manifest)
    expected = grid(args.kind, clips, args.settings)
    opener = gzip.open if args.file.endswith(".gz") else open
    with opener(args.file, "rt") as f:
        audit(map(json.loads, f), expected, clips)
    print(
        len(expected),
        "unique measurements present. Quality overlap and pass criteria still need review.",
    )
