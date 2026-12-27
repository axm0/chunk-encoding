"""Audit saved playback traces against the timing rule, with no dropped observations."""

import json
from math import isfinite
import sys
from collections import defaultdict
from statistics import median


def measure(row):
    if row.get("held"):
        raise ValueError("withholding trials are diagnostic only")
    arrival = row["arrive"]
    if len(arrival) < 27 or not all(map(isfinite, arrival)) or any(a >= b for a, b in zip(arrival, arrival[1:])):
        raise ValueError("missing or out-of-order batch arrivals")
    if any(isinstance(e, str) and e.startswith(("error", "fatal")) for e in row["events"]):
        raise ValueError("playback error")
    shown = row["shown"]
    timestamps = [shown.get(str(i)) for i in range(9, 309)]
    known = [t for t in timestamps if t is not None]
    if not known or not all(map(isfinite, known)) or any(a >= b for a, b in zip(known, known[1:])):
        raise ValueError("duplicate or unordered presentation timestamps")
    late = [0] * 12
    samples = []
    for n, t in enumerate(timestamps):
        if t is None:
            continue
        batch = n // 12 + 1
        late[n % 12] += int(t >= arrival[batch + 1])
        samples.append(t - arrival[batch])
    return samples, late, 300 - len(samples)


def audit(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["name"]].append(measure(row))
    expected = {
        (m, n)
        for m in ("wc", "mse")
        for n in ("plain.ivf", "one.ivf", "three.ivf", "plain.264", "b.264")
    }
    if set(groups) != expected or len({len(v) for v in groups.values()}) != 1:
        raise ValueError("incomplete or unbalanced playback matrix")
    for mode in ("wc", "mse"):

        def stats(name):
            trials = groups[mode, name]
            med = median(x for samples, _, _ in trials for x in samples)
            slots = [sum(t[1][i] for t in trials) for i in range(12)]
            return med, slots, sum(t[2] for t in trials)

        # Report the H.264 signal separately. Presentation crosses a batch
        # boundary for other reasons too, including the player's start buffer.
        print(
            mode,
            "H.264 last two slots past next arrival, plain / B",
            stats("plain.264")[1][-2:],
            stats("b.264")[1][-2:],
        )
        baseline = stats("plain.ivf")
        for name in ("plain.ivf", "one.ivf", "three.ivf"):
            med, slots, miss = stats(name)
            diff = med - baseline[0]
            print(
                f"{mode} {name}: median {med:.1f} ms, delta {diff:+.1f} ms, "
                f"late {sum(slots)}, missing {miss}, last slots {slots[-2:]}"
            )
            if name != "plain.ivf" and (miss or sum(slots) or diff > 40 or baseline[2]):
                print("Timing requirement not demonstrated")


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        audit(json.load(f))
