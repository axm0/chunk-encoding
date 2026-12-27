"""How many frames were presented before we let the next batch leave the server?

This isolates dependence on the next batch. It does not relax RULE.md's
wall-clock requirement. Compare the H.264 B-frame control in each player.
"""

import json
import sys
from statistics import median


def leads(row):
    holds = row["held"]
    if set(holds) != {"3", "8", "13", "18", "23"}:
        raise ValueError("missing hold")
    if any(isinstance(e, str) for e in row["events"]):
        raise ValueError("unexpected playback error")
    data = []
    for key, released in holds.items():
        k = int(key)
        if row["arrive"][k] - row["arrive"][k - 1] < 1149:
            raise ValueError("no extra 400 ms hold")
        end = 9 + 12 * (k - 1)
        for i in (end - 2, end - 1):
            shown = row["shown"].get(str(i))
            data.append(None if shown is None else released - shown)
    return data


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        rows = json.load(f)
    for row in sorted(rows, key=lambda r: (r["mode"], r["name"])):
        times = leads(row)
        observed = [x for x in times if x is not None]
        print(
            row["mode"],
            row["name"],
            "frames before release",
            sum(x > 0 for x in observed),
            "/",
            len(times),
            "missing",
            len(times) - len(observed),
            "median lead (ms)",
            round(median(observed), 1) if observed else "unknown",
        )
