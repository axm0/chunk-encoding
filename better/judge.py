"""Judges RULE.md from the saved results: judge.py capped.jsonl [svt.jsonl]"""

import gzip
import json
import statistics as st
import sys
from pathlib import Path

from audit_run import SVT_PRESETS, audit, grid, sources
from m2 import interval, saving


class NoOverlap(ValueError):
    """An entire metric is unavailable if any cut lacks a shared range."""


def unit(clip):
    return "ai/" + clip.split("/")[1] if clip.startswith("k") else clip


GROUPS = [
    ("AI (3 cuts)", lambda c: c.startswith("k"), 90),
    ("uncompressed, all 20", lambda c: not c.startswith("k"), 20),
    ("7 new clips", lambda c: c.startswith("tum/"), 7),
    ("13 confirm clips", lambda c: c.startswith("clean/"), 13),
]


def units(v):
    d = {}
    for c, x in v.items():
        d.setdefault(unit(c), []).append(x)
    return {k: st.mean(x) for k, x in d.items()}


def save(R, X, C, q):
    # Never average just the favorable subset of offsets or sources.
    comparisons = {}
    for c in C:
        for side in (R, X):
            if (
                c not in side
                or len(side[c]) != 4
                or len({r["rate"] for r in side[c]}) != 4
            ):
                raise ValueError(f"{c}: expected four distinct rate points per encoder")
        value = saving(
            [(r["bytes"], r[q]) for r in R[c]], [(r["bytes"], r[q]) for r in X[c]]
        )
        if value is None:
            raise NoOverlap(
                f"{c}: no shared {q} range for {R[c][0]['name']} and {X[c][0]['name']}"
            )
        comparisons[c] = value
    return units(comparisons)


def mean(X, C, f):
    return st.mean(units({c: st.mean(f(r) for r in X[c]) for c in C}).values())


def used(r):
    return 100 * r["bytes"] * 8 / (r["n"] / 16) / 1000 / r["rate"]


def quality_line(R, X, clips, metric, new_only=False):
    try:
        scores = save(R, X, clips, metric)
    except NoOverlap as exc:
        return f" | {metric} unavailable ({exc})", False
    values = list(scores.values())
    lo, hi = interval(values)
    median = st.median(values)
    passed = median > 0 if new_only else median >= 5 and lo > 0
    worst = min(scores, key=scores.get)
    return (
        f" | {metric} {median:.1f} [{lo:.1f}, {hi:.1f}], worst {worst} {scores[worst]:.1f}",
        passed,
    )


def late(X, clips):
    rows = [r for c in clips for r in X[c]]
    return 100 * sum(r["late"] for r in rows) / sum(r["n"] for r in rows)


def rank(data, names, baseline, clips):
    # A fixed reference makes the ranking independent of input file order.
    scores = {}
    for name in sorted(names):
        try:
            scores[name] = st.median(
                save(data[baseline], data[name], clips, "vmaf").values()
            )
        except NoOverlap as exc:
            print("  unavailable ranking:", exc)
    if len(scores) != len(names):
        return None
    best = max(scores, key=scores.get)
    print(
        "  ranking vs",
        baseline,
        ", ".join(
            f"{n} {scores[n]:.2f}" for n in sorted(scores, key=scores.get, reverse=True)
        ),
    )
    return best


def compare(data, clips, buf, new_only):
    # RULE.md fallback for the recorded timings. No preset met the budget.
    fast = "svt p13 rtc=1"
    opponents = [rank(data, [n for n in data if n.startswith("z ")], "z plain", clips)]
    svt = [n for n in data if n.startswith("svt ")]
    if svt:
        if fast not in svt:
            raise ValueError(f"missing software fallback {fast}")
        opponents.append(fast)
        if len(svt) > 1:
            best = rank(data, svt, fast, clips)
            print("  unrestricted best:", best or "unavailable")
            if best and best != fast:
                opponents.append(best)

    for v in sorted(n for n in data if n.startswith(("b ", "x "))):
        for o in opponents:
            if o is None:
                print(v, "opponent ranking unavailable")
                continue
            R, X = data[o], data[v]
            line = f"{v:22} against {o:16}"
            ok = True
            for metric in ("vmaf", "ssim"):
                detail, passed = quality_line(R, X, clips, metric, new_only)
                line += detail
                ok &= passed
            a, b = (mean(side, clips, lambda r: r["worst5"]) for side in (R, X))
            line += f" | worst frames {a:.2f} to {b:.2f} ({b - a:+.2f})"
            if buf:
                ua, ub = (mean(side, clips, used) for side in (R, X))
                la, lb = (late(side, clips) for side in (R, X))
                line += (
                    f" | bits used {ua:.1f} to {ub:.1f}% | late {la:.2f} to {lb:.2f}%"
                )
                if (
                    v in ("b one", "b three")
                    and len(clips) != 13
                    and o in (opponents[0], fast)
                ):
                    line += f" || average {'PASS' if ok else 'not proven'}"
                    if o == opponents[0] and not new_only:
                        line += f", worst {'PASS' if b >= a else 'level' if b >= a - 0.25 else 'fail'}"
                        line += f", bits {'PASS' if ub <= ua * 1.01 and lb <= la + 0.2 else 'fail'}"
            print(line)


def checked_rows(path, clips):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as stream:
        rows = list(map(json.loads, stream))
    if not rows:
        raise ValueError(f"empty file: {path}")
    names = {row["name"] for row in rows}
    if any(name.startswith("svt ") for name in names):
        kind = "svt"
    elif any(name.startswith("x ") for name in names):
        kind = "explore"
    else:
        kind = "uncapped" if rows[0]["buf"] == 0 else "capped"
    presets = "13+rtc=1" if names == {"svt p13 rtc=1"} else SVT_PRESETS
    audit(rows, grid(kind, clips, presets), clips)
    return rows


def main(paths):
    if not paths:
        raise SystemExit("Supply one complete grid per file. See RESUME.md.")
    clips = sources(Path(__file__).parent / "results/av1/manifest.txt")
    runs = {}
    for path in paths:
        rows = checked_rows(path, clips)
        for row in rows:
            data = runs.setdefault(row["buf"], {})
            group = data.setdefault(row["name"], {}).setdefault(row["clip"], [])
            if len(group) == 4:
                raise ValueError(f"duplicate input grid: {path}")
            group.append(row)
    if any("z plain" not in data for data in runs.values()):
        raise ValueError("include the matching NVENC reference grid")
    for buf, data in sorted(runs.items(), reverse=True):
        for group, include, size in GROUPS:
            clips = sorted(c for c in data["z plain"] if include(c))
            if len(clips) != size:
                raise ValueError(f"expected {size} files for {group}, run audit_run.py")
            print(f"\n=== buffer {buf} s, {group}, {size} files")
            compare(data, clips, buf, size == 7)


if __name__ == "__main__":
    main(sys.argv[1:])
